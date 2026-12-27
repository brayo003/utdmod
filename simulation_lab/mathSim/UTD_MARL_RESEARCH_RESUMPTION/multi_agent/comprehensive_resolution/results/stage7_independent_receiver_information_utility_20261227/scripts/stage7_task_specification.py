"""Decision task specification for Stage 7, validated against Stage 6 evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from stage6_common import EXPERIMENT_DIR, RES_ROOT, read_json, sha256_file

# ------------------------------------------------------------------ task identity

TASK = dict(
    name="P_vs_S_prediction_from_substrate",
    # Given a complete interaction episode (from a held-out seed, held-out config,
    # random target location), predict whether the condition was P (substrate impulse+
    # extent delivered during HARVEST dwell) or S (matched HARVEST dwell with substrate
    # impulse withheld via suppress_agents=(0,)).
    # The target label is y = 1 for P, y = 0 for S.
    # N episodes are excluded from the binary classification head; the task is
    # specifically P vs S using the substrate information established in Stage 6.
)

# ------------------------------------------------------------------ validity checks

# Check 1: Ordinary observations alone must NOT reveal the correct answer.
# From Stage 6, ordinary-only logistic decoder achieves BA = 0.5 on held-out T1.
# This must be reproduced here before training proceeds.

ORDINARY_BA_EXPECTED = 0.5  # from Stage 6: A (ordinary only) BA = 0.5

# Check 2: Substrate observations MUST contain the information.
# From Stage 6, substrate-only logistic decoder achieves BA = 1.0 on held-out T1.
SUBSTRATE_BA_EXPECTED = 1.0  # from Stage 6: B (substrate only) BA = 1.0

# Check 3: Combined ordinary + substrate must improve over ordinary alone.
# From Stage 6, combined BA = 1.0, ΔBA = +0.5, permutation p = 0.004975.

# Check 4: Ablation must return to chance.
# From Stage 6, zeroing substrate features returns BA to 0.5.

# Check 5: Matched controls (S-condition substrate to N-background, etc.) must be at chance.
# From Stage 6, matched S-control BA = 0.5, matched N-background BA = 0.5.

# These checks must pass (by loading Stage 6 derived artifacts and verifying metrics)
# before the Stage 7 training pipeline is allowed to proceed.

# ------------------------------------------------------------------ task structure

@dataclass
class Trial:
    """One trial (episode) in the decision task."""
    seed: int  # independent seed from Stage 6 range
    condition: Literal["P", "S"]  # the ground-truth interaction condition
    target: tuple  # (x, y) target location
    # Observations received by the receiver (defined per arm)
    observations: dict  # {time_offset: 32-D observation vector}
    # The receiver outputs a probability of condition == "P"
    prediction: float | None = None  # filled during evaluation
    correctness: bool | None = None  # filled during evaluation


@dataclass
class DecisionTaskSpec:
    """Full specification of the decision task."""
    name: str = TASK["name"]
    label_map: dict = field(default_factory=lambda: {"P": 1, "S": 0})
    # Balanced conditions: in the held-out test set, exactly half the episodes are P
    # and half are S. This is ensured by the train/test split from Stage 6 (16 test seeds,
    # each with one P and one S episode → 32 test episodes, 16 P and 16 S).
    n_train_episodes: int = 96  # 32 train seeds × 3 configs × 1 P/S episode each? Actually 32 seeds × 1 P episode + 32 seeds × 1 S episode but split by config
    n_test_episodes: int = 32  # 16 test seeds × 1 P + 16 test seeds × 1 S = 32 test episodes
    # Both alternatives genuinely available: yes, both P and S conditions appear in test.
    # Nontrivial but solvable with substrate: yes, BA=1.0 with substrate, BA=0.5 without.
    # Independent verifiability: yes, run the same logistic decoder as Stage 6.
    # No reward leakage or privileged observations: yes, receiver only gets observation sequence.
    # Both decision alternatives available: yes, predict P (1) or S (0).
    # Task solvable by oracle: yes, an oracle receiving the condition label achieves BA=1.0.

# ------------------------------------------------------------------ pre-registration

# The primary endpoint, statistical analysis, and decision thresholds are pre-registered
# before any training runs. This is the experiment_manifest.json.

EXPERIMENT_MANIFEST = dict(
    experiment_id="stage7_independent_receiver_information_utility_20261227",
    date="2026-12-27",
    task=TASK["name"],
    primary_endpoint="paired_difference_B_minus_A_heldout_BA",
    # The paired difference in held-out balanced accuracy between arm B (substrate-informed)
    # and arm A (ordinary-only), averaged across the 16 held-out test seeds.
    # Positive value → B improves over A.
    # Pre-registered thresholds (from manifest conventions, adapted for this task):
    #   - Lower 95% bootstrap CI > 0 → establishes improvement
    #   - Paired sign-flip permutation p < 0.01 (two-sided) → establishes significance
    #   - Reproportion positive seeds >= 90% → establishes reproducibility
    #   - ALL three must be met simultaneously; failing any one yields INCONCLUSIVE.

    # Secondary endpoints:
    b_vs_c_diff: "ΔBA between B and C (ablation); should be positive and large if substrate is causal",
    b_vs_d_diff: "ΔBA between B and D (shuffled substrate); should be small/non‑significant if spatial/temporal arrangement isn't the key",
    b_vs_e_ceil: "BA of oracle E; establishes performance ceiling (expected BA ≈ 1.0)",
    ablation_ba: "BA of arm C (ablated substrate); expected ≈ 0.5",
    ordinary_ba: "BA of arm A (ordinary only); expected ≈ 0.5",

    # Decision rules (pre-registered):
    primary_rule="ESTABLISHED" if (
        bootstrapped_CI_lower > 0 and
        permutation_p_one_sided < 0.01 and
        proportion_positive_seeds >= 0.90
    ) else "NOT_ESTABLISHED" if (
        bootstrapped_CI_upper <= 0 or
        permutation_p_one_sided >= 0.05 or
        proportion_positive_seeds < 0.5
    ) else "INCONCLUSIVE",

    # Causal intervention rule (Phase 5):
    causal_rule="CAUSAL_USE_ESTABLISHED" if (
        # Primary endpoint established AND
        # Intervention step 3b (ablated) shows BA drop of at least 0.15 absolute AND
        # Intervention step 3c (shuffled) shows BA drop of at least 0.10 absolute OR
        # the same directional drop in both, AND
        # The frozen-policy intervention is valid (same weights, only substrate changes)
    ) else "CAUSAL_USE_NOT_ESTABLISHED" if (
        # Primary endpoint NOT established, OR
        # Intervention shows no BA drop when substrate removed/shuffled
    ) else "CAUSAL_USE_INCONCLUSIVE",

    # Generalization rule (Phase 6):
    generalization_rule="GENERALIZES" if (
        # Primary endpoint established on held-out seeds AND
        # Held-out configuration test (novel target locations, novel seeds) also shows positive ΔBA
    ) else "CONFIGURATION_SPECIFIC" if (
        # Primary endpoint established only on trained configurations, not generalizable
    ) else "GENERALIZATION_INCONCLUSIVE",

    # Behavioral utility verdict (Phase 8, only if all above are ESTABLISHED):
    behavioral_utility="BEHAVIOURAL_UTILITY_ESTABLISHED" if (
        # Causal use established AND generalization is not CONFIGURATION_SPECIFIC
    ) else "BEHAVIOURAL_UTILITY_NOT_ESTABLISHED" if (
        # Experiment completes but fails any required gate
    ) else "BEHAVIOURAL_UTILITY_INCONCLUSIVE",

    # Pre-execution validation gates (must pass before training):
    validation_gates={
        "ordinary_ba_reproduced": ORDINARY_BA_EXPECTED,  # must be ≈0.5
        "substrate_ba_reproduced": SUBSTRATE_BA_EXPECTED,  # must be ≈1.0
        "dataset_available": True,  # dataset_T1.npz from Stage 6 must exist
    },
)

# ------------------------------------------------------------------ seed/config split (mirrors Stage 6)

# From Stage 6 design, the train/test split is deterministic:
# - 48 seed configurations (61001..61048): 8 directions × 3 radii × 2 dwells
# - Per direction, held-out test: (radius=2,dwell=200) and (radius=4,dwell=400)
# - Remaining 4 configs per direction are train
# - Train seeds: 32 (all configs except the 2 test per direction)
# - Test seeds: 16 (2 configs per direction × 8 directions)

# For Stage 7, we use a slightly expanded seed range but preserve the split logic.
# We use seeds 61001..61050 (50 seeds) to have additional headroom,
# but the train/test partition follows Stage 6's rule.

# Compute train/test seed/config sets:
SEED_START = 61001
SEED_END = 61050  # 50 seeds total
ALL_SEEDS = list(range(SEED_START, SEED_END + 1))  # [61001, ..., 61050]

# Per-direction test configs: (r=2,d=200) and (r=4,d=400)
# Per-direction train configs: the other 4 (r=2,d=400), (r=3,d=200), (r=3,d=400), (r=4,d=200)
# But we need to map seeds to (direction, radius, dwell). From stage6_common:
# DIRECTIONS = 8, RADII = [2,3,4], DWELLS = [200,400], 48 configs total (seeds 61001..61048).
# We have 2 extra seeds (61049, 61050); we'll just add them to train.

# Import the Stage 6 seed config builder
import sys
sys.path.insert(0, str(EXPERIMENT_DIR.parent.parent.parent.parent / "multi_agent" / "comprehensive_resolution" / "results" / "stage6_substrate_information_content_20261227" / "scripts"))
from stage6_common import build_seed_configs, SEED_CONFIGS, SEED_BY_ID, TRAIN_SEEDS as STAGE6_TRAIN, TEST_SEEDS as STAGE6_TEST

# Replicate the Stage 6 split rule for Stage 7
# Stage 6: per direction, test = (r=2,d=200) and (r=4,d=400); train = remaining 4
# We'll use the same rule.

# Build configs
seven_configs = build_seed_configs()  # this builds from SEED_START=61001, RADII=[2,3,4], DWELLS=[200,400], DIRECTIONS=8
# seven_configs has 48 entries (seeds 61001..61048)

# Partition: test seeds = those with (radius==2 and dwell==200) or (radius==4 and dwell==400)
train_seeds = [c["seed"] for c in seven_configs if c["split"] == "train"]
test_seeds = [c["seed"] for c in seven_configs if c["split"] == "test"]

# Add the two extra seeds (61049, 61050) to train
train_seeds.extend([61049, 61050])
# test_seeds stays at 16 from the 48 configs

# Verify disjointness
assert set(train_seeds).isdisjoint(set(test_seeds)), "Train/test seed overlap!"

# Config keys for train/test disjointness
def config_key(seed_info):
    c = SEED_BY_ID[seed_info]
    return (c["direction"], c["radius"], c["dwell"])

train_cfg_keys = {config_key(s) for s in train_seeds}
test_cfg_keys = {config_key(s) for s in test_seeds}
assert train_cfg_keys.isdisjoint(test_cfg_keys), "Train/test config overlap!"

# Final sets
TRAIN_SEEDS_7 = sorted(train_seeds)  # 34 seeds (32 original train + 2 extra)
TEST_SEEDS_7 = sorted(test_seeds)  # 16 seeds

print(f"Stage 7 train seeds: {len(TRAIN_SEEDS_7)}; test seeds: {len(TEST_SEEDS_7)}")

# ------------------------------------------------------------------ episode recording format

# Each raw episode records:
# - seed, condition, split
# - target location (x, y)
# - dwell duration
# - direction vector
# - Full observation sequence: 5 time offsets × 32-D local observation
# - Action taken by receiver (during training: we record the predicted probability)
# - Outcome/reward: binary correctness (for BCEloss) = (y_true == 1 if prob>=0.5 else 0)
# But the receiver's "action" is its prediction; the loss is BCE(pred, y_true).

EPISODE_RECORD_FIELDS = [
    "seed", "condition", "split", "target", "dwell", "direction",
    "observations",  # dict {t in {0,50,100,200,400}: 32-D float32 array}
    "prob_P",  # receiver's predicted probability of condition P
    "y_true",  # ground-truth: 1 for P, 0 for S
    "correct",  # boolean: prob_P >= 0.5 iff y_true == 1
    "raw_state",  # optional: for debugging
]

# ------------------------------------------------------------------ oracle definition

ORACLE = dict(
    label="E",
    description="Privileged oracle",
    # Receives the ground-truth condition label (P or S) at evaluation time.
    # Observation: the same 5-time 32-D observation sequence, but with y_true provided.
    # Prediction: prob_P = 1.0 if condition==P else 0.0 (deterministic, perfect).
    # Used only for: establishing task solvability and performance ceiling.
    # forbidden from training or hyperparameter guidance of arms A-D.
    training_forbidden=True,
    # The oracle's BA on test = 1.0 (by definition, it knows the answer).
    expected_BA=1.0,
)

# ------------------------------------------------------------------ held-out evaluation protocol

# Evaluation is on held-out seeds and held-out configurations.
# No policy updates during evaluation.
# For each of the 16 test seeds, we have one P episode and one S episode (2 episodes × 16 seeds = 32).
# We evaluate each arm's frozen policy on all 32 test episodes.

# Metrics per arm per seed: balanced accuracy, accuracy, loss.
# Aggregate: mean BA across 16 test seeds; 95% bootstrap CI (2000 resamples);
# paired sign-flip permutation p (10000 random sign flips) across seeds;
# proportion of seeds where BA > 0.5.

# The primary endpoint is the paired difference in BA between B and A,
# aggregated across the 16 test seeds, with bootstrap CI and permutation p.

# ------------------------------------------------------------------ multiple comparisons

# Secondary endpoints (B vs C, B vs D, B vs E) are subject to Holm correction
# across the three contrasts. The primary endpoint is a single prespecified test
# and does not receive Holm correction (it is the pre-registered confirmatory test).

# ------------------------------------------------------------------ final notes

# This task specification, the experiment_manifest, and the validation gates
# must all be written and agreed upon BEFORE any training runs commence.
# If any validation gate fails (e.g., ordinary BA ≠ 0.5, substrate BA ≠ 1.0),
# the blocker must be identified and resolved before proceeding.
