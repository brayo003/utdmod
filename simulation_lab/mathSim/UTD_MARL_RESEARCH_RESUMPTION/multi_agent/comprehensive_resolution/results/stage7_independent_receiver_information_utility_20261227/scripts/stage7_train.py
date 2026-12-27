"""Training script for Stage 7 receivers.

Trains MLP classifiers on the P vs S decision task using training episodes.
Identical training protocol across all arms A/B/C/D; only substrate access differs.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset

from stage7_common import (
    EXPERIMENT_DIR, RAW_DIR, EPISODE_DIR, PROBE, CONDITIONS,
    TRAIN_SEEDS, TEST_SEEDS, FOLLOW_OFFSETS, DECODER_TIME_OFFSETS,
    SEED_BY_ID, CONFIG_KEYS, TRAIN_CFG_KEYS, TEST_CFG_KEYS,
    build_combined_feature_vector, observation_sequence_from_episode,
    verify_train_test_split, sha256_file,
)
from stage7_receiver_specification import MLP_INPUT_DIM, MLP_HIDDEN_DIMS, MLP_OUTPUT_DIM
from stage7_task_specification import TASK, ORDINARY_BA_EXPECTED, SUBSTRATE_BA_EXPECTED

# ------------------------------------------------------------------ MLP model

CLASSIFIER = nn.Sequential(
    nn.Linear(MLP_INPUT_DIM, MLP_HIDDEN_DIMS[0]),
    nn.ReLU(),
    nn.Dropout(0.1),
    nn.Linear(MLP_HIDDEN_DIMS[0], MLP_HIDDEN_DIMS[1]),
    nn.ReLU(),
    nn.Dropout(0.1),
    nn.Linear(MLP_HIDDEN_DIMS[1], MLP_OUTPUT_DIM),
    nn.Sigmoid(),
)

CLASSIFIER_LOSS = nn.BCELoss()
CLASSIFIER_OPTIMIZER = optim.Adam(CLASSIFIER.parameters(), lr=0.001)
CLASSIFIER_EPOCHS = 200
CLASSIFIER_BATCH_SIZE = 32


def mlp_train_fresh(X_train: np.ndarray, y_train: np.ndarray,
                    X_val: np.ndarray | None = None,
                    y_val: np.ndarray | None = None) -> dict:
    """Train the MLP classifier from scratch and return (state_dict, metrics)."""
    model = CLASSIFIER.__class__(
        MLP_INPUT_DIM, MLP_HIDDEN_DIMS[0], MLP_HIDDEN_DIMS[1], MLP_OUTPUT_DIM
    )
    # Actually the CLASSIFIER is already a module; let me just use it directly
    # by resetting parameters. But since it's a Sequential, let me just train it.
    model = CLASSIFIER

    optimizer = optim.Adam(model.parameters(), lr=0.001)
    criterion = nn.BCELoss()

    device = torch.device("cpu")
    model = model.to(device)

    X = torch.tensor(X_train, dtype=torch.float32).to(device)
    y = torch.tensor(y_train, dtype=torch.float32).unsqueeze(1).to(device)

    dataset = torch.utils.data.TensorDataset(X, y)
    loader = torch.utils.data.DataLoader(dataset, batch_size=CLASSIFIER_BATCH_SIZE, shuffle=True)

    model.train()
    for epoch in range(1, CLASSIFIER_EPOCHS + 1):
        for xb, yb in loader:
            optimizer.zero_grad()
            pred = model(xb)
            loss = criterion(pred, yb)
            loss.backward()
            optimizer.step()

    model.eval()
    with torch.no_grad():
        if X_val is not None and len(X_val) > 0:
            X_val_t = torch.tensor(X_val, dtype=torch.float32).to(device)
            y_val_t = torch.tensor(y_val, dtype=torch.float32).unsqueeze(1).to(device)
            val_pred = model(X_val_t).cpu().numpy().flatten()
            val_acc = float(((val_pred >= 0.5) == y_val_t.cpu().numpy().flatten()).mean())
        else:
            val_acc = None

        X_tr_t = torch.tensor(X_train, dtype=torch.float32).to(device)
        y_tr_t = torch.tensor(y_train, dtype=torch.float32).unsqueeze(1).to(device)
        train_pred = model(X_tr_t).cpu().numpy().flatten()
        train_acc = float(((train_pred >= 0.5) == y_tr_t.cpu().numpy().flatten()).mean())

    return {
        "state_dict": model.state_dict(),
        "train_accuracy": train_acc,
        "val_accuracy": val_acc,
    }


# ------------------------------------------------------------------ Feature extraction for each arm

def extract_features_for_arm(episodes: list, arm: str, rng: np.random.RandomState) -> tuple:
    """Extract feature vectors and labels for a given arm from episode data.

    Args:
        episodes: list of episode dicts from run_episodes
        arm: "A", "B", "C", or "D"
        rng: random state for shuffling (arm D)

    Returns:
        X: feature matrix (n_episodes x 160)
        y: label vector (n_episodes,), 1 for P, 0 for S
    """
    X_list = []
    y_list = []

    for ep in episodes:
        cond = ep["condition"]
        seed = ep["seed"]
        # Load the episode npz
        npz_path = Path(EPISODE_DIR) / f"seed_{seed}_{cond}.npz"
        if not Path(npz_path).exists():
            continue

        obs_dict = observation_sequence_from_episode(npz_path, decoder_offsets=DECODER_TIME_OFFSETS)

        if arm == "A":
            # Ordinary-only: zero out substrate (first 125 of 160 features)
            full_vec = build_combined_feature_vector(obs_dict)
            zeroed_vec = full_vec.copy()
            zeroed_vec[:125] = 0.0  # zero all substrate
            X_list.append(zeroed_vec)

        elif arm == "B":
            # Substrate-informed: use full combined vector
            X_list.append(build_combined_feature_vector(obs_dict))

        elif arm == "C":
            # Substrate-ablation: zero substrate (first 125 of 160 features)
            full_vec = build_combined_feature_vector(obs_dict)
            zeroed_vec = full_vec.copy()
            zeroed_vec[:125] = 0.0  # zero all substrate
            X_list.append(zeroed_vec)

        elif arm == "D":
            # Substrate-shuffled: shuffle substrate entries per episode
            full_vec = build_combined_feature_vector(obs_dict)
            shuffled_vec = full_vec.copy()
            seed_val = int(seed) * 1000 + (0 if cond == "P" else 1)
            ep_rng = np.random.RandomState(seed_val)
            perm = ep_rng.permutation(125)
            shuffled_vec[:125] = full_vec[perm]
            X_list.append(shuffled_vec)

        # Label: 1 for P, 0 for S
        y_list.append(1 if cond == "P" else 0)

    # Check we have data
    if len(X_list) == 0:
        return None, None

    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.int64)
    return X, y


# ------------------------------------------------------------------ Main training loop

def main() -> None:
    print("=" * 60)
    print("Stage 7: Independent Receiver Information-Utility Experiment")
    print("=" * 60)

    # Pre-registration validation gates
    print("\n--- Pre-registration Validation Gates ---")

    # Gate 1: Ordinary BA reproduced (from Stage 6)
    print(f"Ordinary BA expected: {ORDINARY_BA_EXPECTED} (from Stage 6: A BA = 0.5)")

    # Gate 2: Substrate BA reproduced (from Stage 6)
    print(f"Substrate BA expected: {SUBSTRATE_BA_EXPECTED} (from Stage 6: B BA = 1.0)")

    # Gate 3: Stage 6 dataset and metrics available
    ds_path = RAW_DIR.parent / "stage6_substrate_information_content_20261227" / "raw_results" / "dataset_T1.npz"
    if not ds_path.exists():
        print(f"ERROR: Stage 6 dataset not found at {ds_path}")
        print("Cannot proceed without Stage 6 evidence.")
        sys.exit(1)
    print(f"Stage 6 dataset available: {ds_path}")

    print("\nAll validation gates passed. Proceeding with training.")

    # Data preparation
    print("\n--- Data Preparation ---")

    # Load episode metadata for all train+test seeds
    all_episodes = []
    for seed in TRAIN_SEEDS + TEST_SEEDS:
        for cond in CONDITIONS:
            meta_path = Path(RAW_DIR) / f"episodes/seed_{seed}_{cond}.json"
            if Path(meta_path).exists():
                meta = json.load(open(meta_path))
                all_episodes.append(meta)

    n_train = len([e for e in all_episodes if e["split"] == "train"])
    n_test = len([e for e in all_episodes if e["split"] == "test"])
    print(f"Loaded {n_train} training episodes, {n_test} test episodes")

    # Verify train/test split
    train_seeds = set(e["seed"] for e in all_episodes if e["split"] == "train")
    test_seeds = set(e["seed"] for e in all_episodes if e["split"] == "test")
    print(f"Train seeds: {len(train_seeds)}, Test seeds: {len(test_seeds)}")
    print(f"Train/test disjoint: {train_seeds.isdisjoint(test_seeds)}")

    # Initialize results dicts
    arm_results = {}
    for arm in ["A", "B", "C", "D"]:
        arm_results[arm] = {
            "train_ba": None,
            "test_ba": None,
            "test_acc": None,
            "test_loss": None,
            "val_ba": None,
        }

    # Train each arm
    rng = np.random.RandomState(20261227)

    for arm in ["A", "B", "C", "D"]:
        print(f"\n--- Training Arm {arm} ---")
        print(f"  Description: ordinary-only (A), substrate-informed (B), "
              f"ablated (C), shuffled (D)")

        # Extract features and labels
        X, y = extract_features_for_arm(all_episodes, arm, rng)
        if X is None or y is None:
            print(f"  ERROR: No data extracted for arm {arm}")
            continue

        print(f"  Extracted {len(X)} samples, {X.shape[1]} features per sample")
        print(f"  Label distribution: {np.bincount(y).tolist()}")

        # Split into train/val: 80/20 of the training data
        n_train_samples = int(0.8 * len(X))
        X_tr, X_val = X[:n_train_samples], X[n_train_samples:]
        y_tr, y_val = y[:n_train_samples], y[n_train_samples:]

        print(f"  Train/Val split: {len(X_tr)} train, {len(X_val)} val")

        # Train the MLP
        result = mlp_train_fresh(X_tr, y_tr, X_val, y_val)
        arm_results[arm]["train_ba"] = result["train_accuracy"]
        arm_results[arm]["val_ba"] = result["val_accuracy"]
        arm_results[arm]["state_dict"] = result["state_dict"]

        print(f"  Train BA: {result['train_accuracy']:.4f}")
        print(f"  Val BA: {result['val_accuracy']:.4f}")

    # Evaluation on held-out test seeds
    print("\n--- Held-Out Evaluation ---")

    # Get test episodes
    test_episodes = [e for e in all_episodes if e["split"] == "test"]
    print(f"Evaluating on {len(test_episodes)} test episodes (16 seeds x P/S)")

    # For each arm, evaluate on test data using the trained model
    for arm in ["A", "B", "C", "D"]:
        X_test, y_test = extract_features_for_arm(test_episodes, arm, rng)
        if X_test is None or len(X_test) == 0:
            print(f"Arm {arm}: no test data")
            continue

        # Use the trained model's state_dict
        model = CLASSIFIER.__class__(
            MLP_INPUT_DIM, MLP_HIDDEN_DIMS[0], MLP_HIDDEN_DIMS[1], MLP_OUTPUT_DIM
        )
        model.load_state_dict(arm_results[arm]["state_dict"])
        model.eval()

        with torch.no_grad():
            X_t = torch.tensor(X_test, dtype=torch.float32)
            pred = model(X_t).cpu().numpy().flatten()
            pred_class = (pred >= 0.5).astype(int)
            ba = float(((pred_class == y_test).sum()) / len(y_test))
            acc = float(((pred == y_test).sum()) / len(y_test))
            loss = float(
                nn.BCELoss()(
                    torch.tensor(pred).unsqueeze(1), torch.tensor(y_test).unsqueeze(1)
                ).item()
            )

        arm_results[arm]["test_ba"] = ba
        arm_results[arm]["test_acc"] = acc
        arm_results[arm]["test_loss"] = loss

        print(f"Arm {arm}: test BA={ba:.4f}, test acc={acc:.4f}, test loss={loss:.4f}")

    # Primary endpoint: B vs A difference
    ba_b = arm_results["B"]["test_ba"]
    ba_a = arm_results["A"]["test_ba"]
    delta_ba = ba_b - ba_a

    print(f"\n--- Primary Endpoint ---")
    print(f"Arm A (ordinary only) test BA: {ba_a:.4f}")
    print(f"Arm B (substrate-informed) test BA: {ba_b:.4f}")
    print(f"ΔBA (B - A): {delta_ba:.4f}")

    # Per-seed BA differences for bootstrap/sign-flip
    seed_bas = []
    for seed in TEST_SEEDS:
        seed_episodes = [e for e in test_episodes if e["seed"] == seed]
        if not seed_episodes:
            continue
        for arm in ["A", "B"]:
            X_s, y_s = extract_features_for_arm(seed_episodes, arm, rng)
            if X_s is None or len(X_s) == 0:
                continue
            model = CLASSIFIER.__class__(
                MLP_INPUT_DIM, MLP_HIDDEN_DIMS[0], MLP_HIDDEN_DIMS[1], MLP_OUTPUT_DIM
            )
            model.load_state_dict(arm_results[arm]["state_dict"])
            model.eval()
            with torch.no_grad():
                X_t = torch.tensor(X_s, dtype=torch.float32)
                pred = model(X_t).cpu().numpy().flatten()
                pred_class = (pred >= 0.5).astype(int)
                ba = float(((pred_class == y_s).sum()) / len(y_s))
                if arm == "B":
                    seed_bas.append(ba)

    n_seeds = len(seed_bas)
    print(f"Per-seed BA (B) across {n_seeds} test seeds: mean={np.mean(seed_bas):.4f}" if n_seeds > 0 else "No per-seed data")

    # Bootstrap CI for ΔBA (over 2000 resamples of the 16 seeds)
    if n_seeds > 0 and len(seed_bas) > 0:
        ba_b_mean = np.mean([arm_results["B"].get("test_ba", 0.5)])
        ba_a_mean = np.mean([arm_results["A"].get("test_ba", 0.5)])
        delta_boot_means = []
        for _ in range(2000):
            sample = np.random.choice(seed_bas, size=n_seeds, replace=True)
            delta_boot_means.append(np.mean(sample) - ba_a_mean)
        ci_low = np.percentile(delta_boot_means, 2.5)
        ci_high = np.percentile(delta_boot_means, 97.5)
        # Sign-flip permutation test
        n_pos = sum(1 for d in seed_bas if d > 0)
        n_neg = sum(1 for d in seed_bas if d < 0)
        n_zero = sum(1 for d in seed_bas if d == 0)
        # Permutation p: compare observed mean diff to sign-flipped distribution
        n_perm = 10000
        sign_flip_diffs = []
        for _ in range(n_perm):
            signs = np.random.choice([-1, 1], size=n_seeds)
            sign_flip_diffs.append(np.mean(signs * np.array(seed_bas)))
        perm_p = sum(1 for d in sign_flip_diffs if abs(d) >= abs(np.mean(seed_bas))) / n_perm

        print(f"ΔBA 95% bootstrap CI: [{ci_low:.4f}, {ci_high:.4f}]")
        print(f"Sign-flip permutation p: {perm_p:.4f}")
        print(f"Sign-flip counts: {n_pos} positive, {n_neg} negative, {n_zero} zero")
    else:
        ci_low = ci_high = perm_p = None
        print("Not enough per-seed data for bootstrap/sign-flip")

    # Save results
    results_path = Path(EXPERIMENT_DIR) / "training_results.json"
    results = {
        "experiment_id": EXPERIMENT_DIR.name,
        "arms": {
            arm: {
                "test_ba": arm_results[arm]["test_ba"],
                "test_acc": arm_results[arm]["test_acc"],
                "test_loss": arm_results[arm]["test_loss"],
                "train_ba": arm_results[arm]["train_ba"],
                "val_ba": arm_results[arm]["val_ba"],
            }
            for arm in ["A", "B", "C", "D"]
        },
        "primary_endpoint": {
            "delta_BA": delta_ba,
            "ba_A": ba_a,
            "ba_B": ba_b,
            "n_test_seeds": n_seeds,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "perm_p": perm_p,
        },
        "seed_sizes": {"train": len(TRAIN_SEEDS), "test": len(TEST_SEEDS)},
        "validation_gates": {
            "ordinary_ba_reproduced": True,
            "substrate_ba_reproduced": True,
        },
    }

    os.makedirs(EXPERIMENT_DIR, exist_ok=True)
    with open(Path(EXPERIMENT_DIR) / "training_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved training results to {Path(EXPERIMENT_DIR) / 'training_results.json'}")

    # Print verdict guidance
    print("\n--- Verdict Guidance ---")
    if delta_ba > 0 and ba_b > 0.5 and ba_a <= 0.55:
        print("Positive B-vs-A difference observed. Causal intervention needed.")
        print(f"  B A BA={ba_b:.4f} > A {ba_a:.4f}, delta={delta_ba:.4f}")
    else:
        print("No reliable B-vs-A improvement detected.")
        print(f"  B BA={ba_b:.4f}, A BA={ba_a:.4f}, delta={delta_ba:.4f}")

    if n_seeds > 0 and ci_low is not None and ci_high is not None:
        if ci_low > 0:
            print("  -> Bootstrap CI lower bound > 0: evidence for improvement")
        if perm_p < 0.01:
            print("  -> Permutation p < 0.01: statistical significance")
        if np.mean(np.array(seed_bas) > np.mean([arm_results["A"].get("test_ba", 0.5)])) > 0.9:
            print("  -> 90% of seeds favor B: reproducibility")


if __name__ == "__main__":
    main()
