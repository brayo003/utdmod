"""Stage 5D execution entry point.

Full runs are for the second agent. This process writes checkpoints so a
stopped run resumes at the next unfinished seed. Epochs, seeds, dwell, and
contrasts are the frozen constants in stage5d_core.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from stage5d_core import (  # noqa: E402
    BONFERRONI_ALPHA, CAUSAL_ALPHA, CHAIN_ALPHA, CONDITIONS, DEPOSITOR_EPOCHS,
    DWELL, EPOCHS, EXPERIMENT_DIR, PRACTICAL_MARGIN, PRIMARY_CONTRASTS,
    TRAINING_SEEDS, TwoHeadPolicy, build_layouts, compare_paired, git_state, seed_means, write_json,
)
from stage5d_world import (  # noqa: E402
    apply_intervention, capture_after_actor, concurrent_episode, learned_depositor_episode,
    load_backend, load_policy, load_snap, make_env, prepare_scheduled, reward_coefficients,
    rollout_receiver, save_episode, save_policy, save_snap, train_concurrent, train_depositor,
    train_receiver,
)

ROOT = EXPERIMENT_DIR
CACHE = ROOT / "cache" / "scheduled"
OUT = ROOT / "raw_results"
CKPT = ROOT / "checkpoints"
INTERVENTIONS = ("rest_k", "rest_long", "harvest_k", "harvest_long", "reinforce", "conflict", "recover")


def repo_root() -> Path:
    for candidate in Path(__file__).resolve().parents:
        if (candidate / ".git").exists():
            return candidate
    raise RuntimeError("git root not found")


def session():
    env = make_env(0)
    from stage5d_core import ScalarField
    return env, ScalarField(env.h, env.w), ScalarField(env.h, env.w)


def ensure_worlds(env, field_e, field_f, layouts: Sequence[Dict[str, Any]], rebuild: bool,
                  deposit: bool = True) -> List[Dict[str, Any]]:
    snaps = []
    for layout in layouts:
        path = CACHE / f"{layout['layout_id']}.npz"
        if path.exists() and not rebuild:
            snap = load_snap(path)
        else:
            print(f"deposit {layout['layout_id']}", flush=True)
            snap = prepare_scheduled(env, field_e, field_f, layout, deposit=deposit, dwell_steps=DWELL)
            save_snap(path, snap)
        snaps.append(snap)
    return snaps


def recompute_episodes(directory: Path) -> List[Dict[str, Any]]:
    rows = []
    mismatches = []
    for path in sorted(directory.glob("*.npz")):
        with np.load(path, allow_pickle=False) as data:
            summed = float(np.asarray(data["rewards"], dtype=np.float64).sum())
            stored = float(data["ret"][0])
            if abs(summed - stored) > 1e-6:
                mismatches.append(path.name)
            record = json.loads(str(data["record"][0]))
            record.update({
                "return": summed,
                "recovery": float(data["recovery"][0]),
                "correct_choice": int(data["correct_choice"][0]),
                "arrived": int(data["arrived"][0]),
                "file": path.name,
            })
            rows.append(record)
    if mismatches:
        raise RuntimeError(f"reward sums disagree with stored returns: {mismatches[:5]}")
    return rows


def _eval_rows(env, field_e, field_f, snaps, policy, condition: str, seed: int,
               split: str, experiment: str, tag: str) -> List[Dict[str, Any]]:
    rng = np.random.RandomState(seed + 17)
    rows = []
    episode_dir = OUT / experiment / "episodes"
    for snap in snaps:
        meta = snap["meta"]
        if meta["split"] != split:
            continue
        if not meta.get("valid"):
            rows.append({
                "layout_id": meta["layout_id"], "split": split, "condition": condition,
                "seed": seed, "excluded": True, "reason": meta.get("exclusion_reason"),
                "return": None,
            })
            continue
        episode = rollout_receiver(
            env, field_e, field_f, snap, policy, condition, agent=1, greedy=True, rng=rng,
        )
        name = f"{tag}_seed{seed}_{meta['layout_id']}_{condition}.npz"
        save_episode(episode_dir / name, episode, {"seed": seed, "experiment": experiment, "tag": tag})
        rows.append({
            "layout_id": meta["layout_id"], "split": split, "condition": condition,
            "seed": int(seed), "return": episode["return"], "recovery": episode["recovery"],
            "correct_choice": episode["correct_choice"], "arrived": episode["arrived"],
            "direction": episode["direction"], "true_dir": episode["true_dir"],
            "excluded": False, "file": name,
        })
    return rows


def _contrasts(rows: Sequence[Dict[str, Any]], pairs, alpha: float) -> List[Dict[str, Any]]:
    out = []
    seeds = sorted({int(r["seed"]) for r in rows if r.get("return") is not None})
    for left, right in pairs:
        a = seed_means(rows, left, seeds)
        b = seed_means(rows, right, seeds)
        out.append(compare_paired(f"{left}-{right}", a, b, alpha))
    return out


def write_protocol(path: Path) -> None:
    if path.exists():
        return
    write_json(path, {
        "experiment": "stage5d_replication_stigmergy_chain_20261228",
        "status": "pre_evaluation",
        "statistical_unit": "training_seed",
        "seeds": list(TRAINING_SEEDS),
        "epochs": EPOCHS,
        "depositor_epochs": DEPOSITOR_EPOCHS,
        "dwell": DWELL,
        "exploit_steps": 8,
        "margin": PRACTICAL_MARGIN,
        "primary_family": [f"{a}-{b}" for a, b in PRIMARY_CONTRASTS],
        "bonferroni_alpha": BONFERRONI_ALPHA,
        "chain_alpha": CHAIN_ALPHA,
        "causal_alpha": CAUSAL_ALPHA,
        "conditions": {
            "A": "32-d production observation with five substrate fields zeroed",
            "B": "production 32-d UTD observation",
            "C": "same observation transform as A, independent weights",
            "D": "per-layout permutation of the five spatial substrate blocks",
            "E": "Stage 5C scalar pheromone in the memory slot; deposit on every HARVEST",
            "F": "same transport as E; deposit only when harvest yield >= 0.05, weight = yield/harvest_yield; no UTD read",
        },
        "layouts": build_layouts(),
        "resource_equalization": "initial_resource written after an actor leaves and before the next actor's observation; substrate arrays are not edited",
        "depositor_scheduled": "HARVEST dwell 400 on the true cell with impulse, then the false cell with impulse suppressed",
        "depositor_learned": "4-direction move plus HARVEST-versus-REST repeated for 400 steps; own environmental reward only; suppress is never used",
        "not_gate_c": "Stage 5D does not replace Gate C or the December 23 amendment",
        "git": git_state(repo_root()),
    })


def experiment_1(rebuild: bool) -> Dict[str, Any]:
    write_protocol(ROOT / "PROTOCOL_FROZEN.json")
    env, field_e, field_f = session()
    layouts = build_layouts()
    snaps = ensure_worlds(env, field_e, field_f, layouts, rebuild)
    invalid = [s["meta"]["layout_id"] for s in snaps if not s["meta"].get("valid")]
    write_json(OUT / "exp1" / "mechanism.json", {
        "coefficients": reward_coefficients(env),
        "n_layouts": len(snaps),
        "invalid": invalid,
        "true_eligible": sum(1 for s in snaps if s["meta"].get("true_eligible")),
        "false_eligible": sum(1 for s in snaps if s["meta"].get("false_eligible")),
        "mean_memory_true": float(np.mean([s["meta"]["true_after"]["memory"] for s in snaps])),
        "mean_memory_false": float(np.mean([s["meta"]["false_after"]["memory"] for s in snaps])),
        "mean_e_true": float(np.mean([s["meta"]["pheromone_e_true"] for s in snaps])),
        "mean_e_false": float(np.mean([s["meta"]["pheromone_e_false"] for s in snaps])),
        "mean_f_true": float(np.mean([s["meta"]["pheromone_f_true"] for s in snaps])),
        "mean_f_false": float(np.mean([s["meta"]["pheromone_f_false"] for s in snaps])),
    })
    if len(invalid) > 2:
        raise RuntimeError(f"too many invalid layouts: {invalid}")
    all_rows: List[Dict[str, Any]] = []
    for seed in TRAINING_SEEDS:
        done = OUT / "exp1" / f"seed_{seed}.json"
        if done.exists() and not rebuild:
            print(f"exp1 seed {seed} already complete", flush=True)
            all_rows.extend(json.loads(done.read_text())["rows"])
            continue
        print(f"exp1 train seed {seed}", flush=True)
        policies = {}
        for index, condition in enumerate(CONDITIONS):
            policy = train_receiver(
                env, field_e, field_f, snaps, condition, EPOCHS, seed + index * 17,
            )
            save_policy(CKPT / "exp1" / f"seed{seed}_{condition}.npz", policy)
            policies[condition] = policy
        rows = []
        for condition, policy in policies.items():
            rows.extend(_eval_rows(
                env, field_e, field_f, snaps, policy, condition, seed, "test", "exp1", "exp1",
            ))
        write_json(done, {"seed": seed, "rows": rows})
        all_rows.extend(rows)
    usable = [r for r in all_rows if r.get("return") is not None]
    summary = {
        "experiment": 1,
        "contrasts": _contrasts(usable, PRIMARY_CONTRASTS, BONFERRONI_ALPHA),
        "descriptive_B_minus_D": _contrasts(usable, [("B", "D")], 1.0)[0],
        "recomputed_files": len(recompute_episodes(OUT / "exp1" / "episodes")),
        "excluded": [r for r in all_rows if r.get("excluded")],
    }
    write_json(OUT / "exp1" / "summary.json", summary)
    return summary


def experiment_2() -> Dict[str, Any]:
    mechanism_path = OUT / "exp1" / "mechanism.json"
    summary_path = OUT / "exp1" / "summary.json"
    if not mechanism_path.exists() or not summary_path.exists():
        raise RuntimeError("experiment 2 requires a finished experiment 1 (mechanism.json and summary.json)")
    mechanism = json.loads(mechanism_path.read_text())
    summary = json.loads(summary_path.read_text())
    report = {
        "experiment": 2,
        "depends_on": "exp1",
        "representation": {
            "UTD": "five substrate fields in each of five local blocks",
            "E": "one scalar, Stage 5C deposit-on-every-HARVEST",
            "F": "one scalar, deposit iff yield >= 0.05, weight = yield/harvest_yield",
        },
        "transport": {"diffusion": 0.0006723946508132617, "decay": 0.9998, "shared_by": ["E", "F"]},
        "reward_coupling": "recovery reads UTD activation and memory only; E and F are not reward inputs",
        "observation_dimension": 32,
        "empirical_means": {
            "memory_true": mechanism["mean_memory_true"],
            "memory_false": mechanism["mean_memory_false"],
            "E_true": mechanism["mean_e_true"],
            "E_false": mechanism["mean_e_false"],
            "F_true": mechanism["mean_f_true"],
            "F_false": mechanism["mean_f_false"],
        },
        "return_contrasts": [c for c in summary["contrasts"] if c["contrast"] in ("B-E", "B-F", "B-A")],
        "interpretation_rule": (
            "A return advantage is an advantage on this scheduled impulse-versus-harvest task. "
            "It is not a general stigmergy-superiority claim."
        ),
    }
    write_json(OUT / "exp2" / "stigmergy_comparison.json", report)
    return report


def experiment_3(rebuild: bool) -> Dict[str, Any]:
    needed = CKPT / "exp1" / f"seed{TRAINING_SEEDS[0]}_B.npz"
    if not needed.exists():
        raise RuntimeError("experiment 3 zero-shot arm needs experiment 1 checkpoints")
    env, field_e, field_f = session()
    layouts = build_layouts()
    all_rows = []
    competence = []
    for seed in TRAINING_SEEDS:
        done = OUT / "exp3" / f"seed_{seed}.json"
        if done.exists() and not rebuild:
            payload = json.loads(done.read_text())
            all_rows.extend(payload["rows"])
            competence.append(payload["competence"])
            continue
        print(f"exp3 depositor seed {seed}", flush=True)
        depositor = train_depositor(env, field_e, field_f, layouts, DEPOSITOR_EPOCHS, seed)
        save_policy(CKPT / "exp3" / f"depositor_seed{seed}.npz", depositor)
        rng = np.random.RandomState(seed + 5)
        snaps = []
        returns = []
        for layout in layouts:
            episode = learned_depositor_episode(
                env, field_e, field_f, layout, depositor, greedy=True, rng=rng, dwell_steps=DWELL,
            )
            path = ROOT / "cache" / "learned" / f"seed{seed}_{layout['layout_id']}.npz"
            save_snap(path, episode["snap"])
            snaps.append(episode["snap"])
            returns.append(episode["return"])
        valid = [s for s in snaps if s["meta"].get("valid")]
        competence.append({
            "seed": seed,
            "mean_depositor_return": float(np.mean(returns)),
            "valid_snapshots": len(valid),
            "n_layouts": len(snaps),
        })
        rows = []
        train_ok = any(s["meta"].get("valid") and s["meta"]["split"] == "train" for s in snaps)
        if valid and not train_ok:
            competence[-1]["blocker"] = "valid snapshots were only on the held-out split"
        elif train_ok:
            trained = {}
            for condition in ("A", "B", "E", "F"):
                trained[condition] = train_receiver(
                    env, field_e, field_f, snaps, condition, EPOCHS, seed + 200 + ord(condition),
                )
                save_policy(CKPT / "exp3" / f"receiver_seed{seed}_{condition}.npz", trained[condition])
                rows.extend(_eval_rows(
                    env, field_e, field_f, snaps, trained[condition], condition, seed,
                    "test", "exp3", "exp3trained",
                ))
        zero_shot = load_policy(CKPT / "exp1" / f"seed{seed}_B.npz")
        rows.extend(_eval_rows(
            env, field_e, field_f, snaps, zero_shot, "B", seed, "test", "exp3", "exp3zeroshot",
        ))
        for row in rows:
            if str(row.get("file", "")).startswith("exp3zeroshot"):
                row["condition"] = "B_zeroshot"
        write_json(done, {"seed": seed, "rows": rows, "competence": competence[-1]})
        all_rows.extend(rows)
    summary = {"experiment": 3, "competence": competence, "rows": len(all_rows)}
    usable = [r for r in all_rows if r.get("return") is not None and r["condition"] in ("A", "B", "E", "F")]
    if usable and len({r["seed"] for r in usable if r["condition"] == "B"}) == len(TRAINING_SEEDS):
        summary["contrasts"] = _contrasts(usable, (("B", "A"), ("B", "E"), ("B", "F")), BONFERRONI_ALPHA)
    else:
        summary["contrasts"] = []
        summary["blocker"] = "at least one seed produced no valid learned-depositor test return"
    write_json(OUT / "exp3" / "summary.json", summary)
    return summary


def experiment_4(rebuild: bool) -> Dict[str, Any]:
    """R1 reuses experiment 1 weights. R2 and R3 are new policies on the leftover substrate."""
    if not (CKPT / "exp1" / f"seed{TRAINING_SEEDS[0]}_B.npz").exists():
        raise RuntimeError("experiment 4 requires experiment 1 checkpoints")
    env, field_e, field_f = session()
    base = ensure_worlds(env, field_e, field_f, build_layouts(), rebuild=False)
    collected = []
    for seed in TRAINING_SEEDS:
        done = OUT / "exp4" / f"seed_{seed}.json"
        if done.exists() and not rebuild:
            collected.extend(json.loads(done.read_text())["rows"])
            continue
        print(f"exp4 chain seed {seed}", flush=True)
        rows = []
        current = {"A": base, "B": base}
        policies = {
            "A": load_policy(CKPT / "exp1" / f"seed{seed}_A.npz"),
            "B": load_policy(CKPT / "exp1" / f"seed{seed}_B.npz"),
        }
        for depth in (1, 2, 3):
            nxt = {}
            for condition in ("A", "B"):
                if depth > 1:
                    policies[condition] = train_receiver(
                        env, field_e, field_f, current[condition], condition, EPOCHS,
                        seed + depth * 100 + ord(condition),
                    )
                    save_policy(CKPT / "exp4" / f"seed{seed}_R{depth}_{condition}.npz", policies[condition])
                if np.shares_memory(policies["A"].Wd, policies["B"].Wd):
                    raise RuntimeError("chain policies share weights")
                rng = np.random.RandomState(seed + depth)
                posts = []
                for snap in current[condition]:
                    if not snap["meta"].get("valid") and depth == 1:
                        continue
                    episode = rollout_receiver(
                        env, field_e, field_f, snap, policies[condition], condition,
                        agent=1, greedy=True, rng=rng,
                    )
                    if snap["meta"]["split"] == "test":
                        name = f"exp4_R{depth}_seed{seed}_{snap['meta']['layout_id']}_{condition}.npz"
                        save_episode(
                            OUT / "exp4" / "episodes" / name, episode,
                            {"seed": seed, "experiment": "exp4", "tag": f"R{depth}"},
                        )
                        rows.append({
                            "layout_id": snap["meta"]["layout_id"], "split": "test",
                            "condition": condition, "seed": int(seed), "depth": depth,
                            "agent": f"R{depth}", "return": episode["return"],
                            "recovery": episode["recovery"],
                            "correct_choice": episode["correct_choice"],
                            "arrived": episode["arrived"], "excluded": False, "file": name,
                        })
                    meta = dict(snap["meta"])
                    meta["predecessor_return"] = episode["return"]
                    meta["predecessor_correct"] = bool(episode["correct_choice"])
                    meta["chain_depth_completed"] = depth
                    posts.append(capture_after_actor(env, field_e, field_f, meta))
                nxt[condition] = posts
            current = nxt
        write_json(done, {"seed": seed, "rows": rows})
        collected.extend(rows)
    test_rows = [r for r in collected if r.get("split") == "test" and r.get("return") is not None]
    contrasts = {}
    counts = {}
    for depth in (1, 2, 3):
        depth_rows = [r for r in test_rows if r.get("depth") == depth]
        counts[str(depth)] = len(depth_rows)
        seeds = sorted({int(r["seed"]) for r in depth_rows})
        if len(seeds) == len(TRAINING_SEEDS):
            contrasts[f"R{depth}"] = compare_paired(
                f"R{depth} B-A",
                seed_means(depth_rows, "B", seeds),
                seed_means(depth_rows, "A", seeds),
                CHAIN_ALPHA if depth > 1 else BONFERRONI_ALPHA,
            )
    summary = {
        "experiment": 4,
        "test_rows_by_depth": counts,
        "contrasts": contrasts,
        "note": "R2 and R3 are new weights trained on predecessor snapshots. They do not load R1 weights.",
    }
    write_json(OUT / "exp4" / "summary.json", summary)
    return summary


def experiment_5(rebuild: bool) -> Dict[str, Any]:
    if not (CKPT / "exp1" / f"seed{TRAINING_SEEDS[0]}_B.npz").exists():
        raise RuntimeError("experiment 5 requires experiment 1 checkpoints")
    env, field_e, field_f = session()
    base = [s for s in ensure_worlds(env, field_e, field_f, build_layouts(), rebuild=False)
            if s["meta"]["split"] == "test" and s["meta"].get("valid")]
    altered: Dict[str, List[Dict[str, Any]]] = {}
    for kind in INTERVENTIONS:
        altered[kind] = []
        for snap in base:
            path = ROOT / "cache" / "intervention" / f"{kind}_{snap['meta']['layout_id']}.npz"
            if path.exists() and not rebuild:
                altered[kind].append(load_snap(path))
            else:
                print(f"intervention {kind} {snap['meta']['layout_id']}", flush=True)
                made = apply_intervention(env, field_e, field_f, snap, kind)
                save_snap(path, made)
                altered[kind].append(made)
    rows = []
    for seed in TRAINING_SEEDS:
        done = OUT / "exp5" / f"seed_{seed}.json"
        if done.exists() and not rebuild:
            rows.extend(json.loads(done.read_text())["rows"])
            continue
        print(f"exp5 eval seed {seed}", flush=True)
        policy_b = load_policy(CKPT / "exp1" / f"seed{seed}_B.npz")
        seed_rows = []
        for kind, snaps in altered.items():
            for snap in snaps:
                episode = rollout_receiver(
                    env, field_e, field_f, snap, policy_b, "B", agent=1, greedy=True,
                    rng=np.random.RandomState(0),
                )
                name = f"exp5_seed{seed}_{kind}_{snap['meta']['layout_id']}_B.npz"
                save_episode(
                    OUT / "exp5" / "episodes" / name, episode,
                    {"seed": seed, "experiment": "exp5", "tag": kind},
                )
                seed_rows.append({
                    "seed": seed, "kind": kind, "layout_id": snap["meta"]["layout_id"],
                    "split": "test", "condition": "B", "return": episode["return"],
                    "recovery": episode["recovery"], "correct_choice": episode["correct_choice"],
                    "true_eligible": snap["meta"].get("true_eligible"),
                })
        write_json(done, {"seed": seed, "rows": seed_rows})
        rows.extend(seed_rows)
    rest = []
    harvest = []
    for seed in TRAINING_SEEDS:
        rest_vals = [r["return"] for r in rows if r["seed"] == seed and r["kind"] == "rest_k"]
        harv_vals = [r["return"] for r in rows if r["seed"] == seed and r["kind"] == "harvest_long"]
        rest.append(float(np.mean(rest_vals)))
        harvest.append(float(np.mean(harv_vals)))
    summary = {
        "experiment": 5,
        "contrast_rest_k_minus_harvest_long": compare_paired(
            "rest_k-harvest_long", rest, harvest, CAUSAL_ALPHA,
        ),
        "mean_return_by_kind": {
            kind: float(np.mean([r["return"] for r in rows if r["kind"] == kind]))
            for kind in INTERVENTIONS
        },
    }
    write_json(OUT / "exp5" / "summary.json", summary)
    return summary


def experiment_6(rebuild: bool) -> Dict[str, Any]:
    env, field_e, field_f = session()
    snaps = ensure_worlds(env, field_e, field_f, build_layouts(), rebuild=False)
    per_seed = []
    for seed in TRAINING_SEEDS:
        done = OUT / "exp6" / f"seed_{seed}.json"
        if done.exists() and not rebuild:
            per_seed.append(json.loads(done.read_text()))
            continue
        print(f"exp6 concurrent seed {seed}", flush=True)
        entry_b, flank_b = train_concurrent(env, field_e, field_f, snaps, EPOCHS, seed, "B")
        entry_a, flank_a = train_concurrent(env, field_e, field_f, snaps, EPOCHS, seed + 333, "A")
        save_policy(CKPT / "exp6" / f"seed{seed}_entry_B.npz", entry_b)
        save_policy(CKPT / "exp6" / f"seed{seed}_flank_B.npz", flank_b)
        rng = np.random.RandomState(seed)
        learned = []
        baseline = []
        collisions = []
        no_channel = []
        for snap in snaps:
            if snap["meta"]["split"] != "test" or not snap["meta"].get("valid"):
                continue
            got = concurrent_episode(
                env, field_e, field_f, snap, entry_b, flank_b, "B", True, rng,
            )
            base = concurrent_episode(
                env, field_e, field_f, snap, entry_b, flank_b, "B", True, rng,
                force_both_correct=True,
            )
            blind = concurrent_episode(
                env, field_e, field_f, snap, entry_a, flank_a, "A", True, rng,
            )
            learned.append(got["joint_return"])
            baseline.append(base["joint_return"])
            collisions.append(1.0 if got["collided"] else 0.0)
            no_channel.append(blind["joint_return"])
            record = {
                "layout_id": snap["meta"]["layout_id"], "split": "test", "condition": "B",
                "joint_return": got["joint_return"], "baseline_joint": base["joint_return"],
                "collided": got["collided"], "blind_joint": blind["joint_return"], "seed": seed,
            }
            path = OUT / "exp6" / "episodes" / f"seed{seed}_{snap['meta']['layout_id']}.json"
            write_json(path, record)
        payload = {
            "seed": seed,
            "mean_joint": float(np.mean(learned)),
            "mean_forced_collision_baseline": float(np.mean(baseline)),
            "mean_A": float(np.mean(no_channel)),
            "collision_rate": float(np.mean(collisions)),
        }
        write_json(done, payload)
        per_seed.append(payload)
    summary = {
        "experiment": 6,
        "per_seed": per_seed,
        "contrast_learned_minus_forced": compare_paired(
            "concurrent-learned-minus-forced",
            [p["mean_joint"] for p in per_seed],
            [p["mean_forced_collision_baseline"] for p in per_seed],
            CAUSAL_ALPHA,
        ),
        "coordination_rule": (
            "Coordination is established only if this contrast meets the margin and alpha "
            "and the mean collision rate is below 0.5. Sequential success is not evidence."
        ),
        "mean_collision_rate": float(np.mean([p["collision_rate"] for p in per_seed])),
    }
    summary["coordination_established"] = bool(
        summary["contrast_learned_minus_forced"]["meets_margin_and_alpha"]
        and summary["mean_collision_rate"] < 0.5
    )
    write_json(OUT / "exp6" / "summary.json", summary)
    return summary


def experiment_smoke() -> Dict[str, Any]:
    """One real scheduled world plus interface checks. Not a confirmatory result."""
    env, field_e, field_f = session()
    coeffs = reward_coefficients(env)
    layout = build_layouts()[0]
    print(f"smoke deposit {layout['layout_id']}", flush=True)
    snap = prepare_scheduled(env, field_e, field_f, layout, deposit=True, dwell_steps=DWELL)
    save_snap(CACHE / f"{layout['layout_id']}.npz", snap)
    meta = snap["meta"]
    checks = {
        "grid_type": coeffs["grid_type"],
        "accelerated": "Accel" in coeffs["grid_type"],
        "obs_dim": meta["obs_dim"] == 32,
        "true_eligible": bool(meta["true_eligible"]),
        "false_not_eligible": not bool(meta["false_eligible"]),
        "impulse_true": meta["impulse_steps_true"] == DWELL,
        "impulse_false": meta["impulse_steps_false"] == 0,
        "resource_gap": abs(meta["true_after"]["resource"] - meta["false_after"]["resource"]),
        "e_true": meta["pheromone_e_true"],
        "e_false": meta["pheromone_e_false"],
        "f_true": meta["pheromone_f_true"],
        "f_false": meta["pheromone_f_false"],
    }
    rng = np.random.RandomState(0)
    probe = TwoHeadPolicy(seed=1)
    raw_b = rollout_receiver(env, field_e, field_f, snap, probe, "B", 1, True, rng)
    raw_a = rollout_receiver(env, field_e, field_f, snap, probe, "A", 1, True, rng)
    raw_c = rollout_receiver(env, field_e, field_f, snap, probe, "C", 1, True, rng)
    checks["A_matches_C_obs"] = bool(np.allclose(raw_a["obs_d"], raw_c["obs_d"]))
    checks["A_substrate_zero"] = bool(np.allclose(raw_a["obs_d"][:30].reshape(5, 6)[:, :5], 0.0))
    checks["B_obs_shape"] = list(raw_b["obs_d"].shape) == [32]
    oracle = rollout_receiver(
        env, field_e, field_f, snap, probe, "B", 1, True, rng,
        forced_direction=int(layout["true_dir_index"]), forced_exploit=1,
    )
    post = capture_after_actor(env, field_e, field_f, dict(meta))
    wrong = rollout_receiver(
        env, field_e, field_f, snap, probe, "B", 1, True, rng,
        forced_direction=int(layout["false_dir_index"]), forced_exploit=1,
    )
    checks["oracle_return"] = oracle["return"]
    checks["wrong_return"] = wrong["return"]
    checks["oracle_beats_wrong"] = bool(oracle["return"] > wrong["return"] + 0.2)
    checks["resource_equal"] = checks["resource_gap"] == 0.0
    other = TwoHeadPolicy(seed=2)
    checks["weights_independent"] = not np.shares_memory(probe.Wd, other.Wd)
    later = rollout_receiver(
        env, field_e, field_f, post, other, "B", 2, True, rng,
        forced_direction=int(post["meta"]["true_dir_index"]), forced_exploit=1,
    )
    checks["later_agent_return"] = later["return"]
    checks["later_true_eligible"] = bool(post["meta"].get("true_eligible"))
    both = concurrent_episode(
        env, field_e, field_f, snap, probe, other, "B", True, rng, force_both_correct=True,
    )
    checks["forced_concurrent_collided"] = bool(both["collided"])
    checks["forced_concurrent_joint"] = both["joint_return"]
    episode = learned_depositor_episode(
        env, field_e, field_f, layout, probe, greedy=False, rng=np.random.RandomState(4),
        dwell_steps=DWELL,
    )
    checks["learned_depositor_return"] = episode["return"]
    checks["learned_depositor_valid"] = bool(episode["snap"]["meta"].get("valid"))
    save_episode(
        OUT / "smoke" / "episodes" / "smoke_oracle.npz", oracle,
        {"seed": 0, "experiment": "smoke", "tag": "oracle"},
    )
    recomputed = recompute_episodes(OUT / "smoke" / "episodes")
    checks["recompute_matches"] = abs(recomputed[0]["return"] - oracle["return"]) < 1e-6
    checks["confirmatory"] = False
    failures = [key for key in (
        "accelerated", "obs_dim", "true_eligible", "false_not_eligible",
        "oracle_beats_wrong", "A_matches_C_obs", "A_substrate_zero", "resource_equal",
        "weights_independent", "forced_concurrent_collided", "recompute_matches",
    ) if not checks[key]]
    checks["failures"] = failures
    checks["coefficients"] = coeffs
    write_json(OUT / "smoke" / "checks.json", checks)
    if failures:
        raise RuntimeError(f"smoke checks failed: {failures}")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 5D runner")
    parser.add_argument("--experiment", required=True,
                        choices=["smoke", "1", "2", "3", "4", "5", "6", "all"])
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    load_backend()
    if args.experiment == "smoke":
        result = experiment_smoke()
    elif args.experiment == "1":
        result = experiment_1(args.rebuild)
    elif args.experiment == "2":
        result = experiment_2()
    elif args.experiment == "3":
        result = experiment_3(args.rebuild)
    elif args.experiment == "4":
        result = experiment_4(args.rebuild)
    elif args.experiment == "5":
        result = experiment_5(args.rebuild)
    elif args.experiment == "6":
        result = experiment_6(args.rebuild)
    else:
        result = {
            "exp1": experiment_1(args.rebuild),
            "exp2": experiment_2(),
            "exp3": experiment_3(args.rebuild),
            "exp4": experiment_4(args.rebuild),
            "exp5": experiment_5(args.rebuild),
            "exp6": experiment_6(args.rebuild),
        }
    print(json.dumps({"ok": True, "experiment": args.experiment}, sort_keys=True), flush=True)
    write_json(OUT / f"last_command_{args.experiment}.json", {"ok": True, "preview_keys": list(result)[:12]})


if __name__ == "__main__":
    main()
