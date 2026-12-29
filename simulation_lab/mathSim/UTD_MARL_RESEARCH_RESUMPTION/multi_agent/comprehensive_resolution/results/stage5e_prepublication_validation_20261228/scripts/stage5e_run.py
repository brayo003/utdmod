"""Stage 5E runner.

Smoke validates the mechanism on a few worlds. Full mode is the frozen campaign
for the second engineer. This process does not retune thresholds.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
STAGE5D_SCRIPTS = SCRIPT_DIR.parent.parent / "stage5d_replication_stigmergy_chain_20261228" / "scripts"
for entry in (str(SCRIPT_DIR), str(STAGE5D_SCRIPTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from stage5d_core import (  # noqa: E402
    BONFERRONI_ALPHA, CONDITIONS, EPOCHS, PRIMARY_CONTRASTS, ScalarField, compare_paired,
    seed_means,
)
from stage5d_world import load_policy, load_snap, rollout_receiver, save_policy  # noqa: E402
from stage5e_core import (  # noqa: E402
    C2_ALPHA, D2_ALPHA, D3_ALPHA, INVALID_STOP_FRACTION, RATE_MARGIN,
    TRAINING_SEEDS, build_d2_specs, build_specs, mechanism_flags, protocol_dict,
    seed_rate, write_json,
)
from stage5e_world import (  # noqa: E402
    _side_cell, apply_transform, c2_step, make_env, metrics_from_snap, prepare_d2,
    prepare_world, save_episode, save_snap, scripted_rollout, train_receiver,
)

ROOT = SCRIPT_DIR.parent
CACHE = ROOT / "cache"
OUT = ROOT / "raw_results"
CHECKPOINT = ROOT / "checkpoints"
PROTOCOL_PATH = ROOT / "PROTOCOL_FROZEN.json"


def _freeze_protocol() -> None:
    current = protocol_dict()
    if PROTOCOL_PATH.exists():
        existing = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
        if existing != current:
            raise SystemExit(
                "PROTOCOL_FROZEN.json does not match the code constants. "
                "The campaign will not start."
            )
        return
    write_json(PROTOCOL_PATH, current)


def _session():
    env = make_env(0)
    return env, ScalarField(), ScalarField()


def _cache_worlds(env, field_e, field_f, specs: Sequence[Dict[str, Any]], cache: Path,
                  builder, rebuild: bool) -> List[Dict[str, Any]]:
    cache.mkdir(parents=True, exist_ok=True)
    snaps = []
    for spec in specs:
        path = cache / f"{spec['layout_id']}.npz"
        if path.exists() and not rebuild:
            snaps.append(load_snap(path))
            continue
        snap = builder(env, field_e, field_f, spec)
        save_snap(path, snap)
        snaps.append(snap)
        print(f"deposited {spec['layout_id']} valid={snap['meta']['valid']}", flush=True)
    _stop_if_blocked(snaps, cache.name)
    return snaps


def _stop_if_blocked(snaps: Sequence[Dict[str, Any]], label: str) -> None:
    invalid = [s for s in snaps if not s["meta"].get("valid")]
    fraction = len(invalid) / max(1, len(snaps))
    if fraction > INVALID_STOP_FRACTION:
        reasons = sorted({s["meta"].get("exclusion_reason") for s in invalid})
        raise SystemExit(
            f"{label} invalid fraction {fraction:.2f} exceeds {INVALID_STOP_FRACTION}. "
            f"Reasons: {reasons}. Campaign stopped. Thresholds were not changed."
        )


def _evaluate(env, field_e, field_f, snaps, policy, condition: str, seed: int,
              experiment: str, require_valid: bool = True) -> List[Dict[str, Any]]:
    rng = np.random.RandomState(seed + 17)
    rows = []
    out_dir = OUT / experiment / "episodes"
    for snap in snaps:
        meta = snap["meta"]
        if meta["split"] != "test":
            continue
        if require_valid and not meta.get("valid"):
            continue
        episode = rollout_receiver(
            env, field_e, field_f, snap, policy, condition, agent=1,
            greedy=True, rng=rng,
        )
        row = {
            "seed": int(seed),
            "condition": condition,
            "split": "test",
            "return": float(episode["return"]),
            "correct_choice": bool(episode["correct_choice"]),
            "recovery": float(episode["recovery"]),
            "layout_id": episode["layout_id"],
            "true_dir": episode["true_dir"],
            "direction": int(episode["direction"]),
        }
        rows.append(row)
        save_episode(
            out_dir / f"{experiment}_seed{seed}_{meta['layout_id']}_{condition}.npz",
            episode, {"seed": seed, "experiment": experiment, "tag": "heldout"},
        )
    return rows


def _policy_path(experiment: str, seed: int, condition: str) -> Path:
    return CHECKPOINT / experiment / f"receiver_seed{seed}_{condition}.npz"


def _contrasts(rows: Sequence[Dict[str, Any]], alpha: float = BONFERRONI_ALPHA) -> List[Dict[str, Any]]:
    return [
        compare_paired(
            f"{left}-{right}",
            seed_means(rows, left, TRAINING_SEEDS),
            seed_means(rows, right, TRAINING_SEEDS),
            alpha,
        )
        for left, right in PRIMARY_CONTRASTS
    ]


def _train_all(env, field_e, field_f, train, experiment: str) -> Dict[int, Dict[str, Any]]:
    """Train one policy per seed and condition and keep those exact weights."""
    policies: Dict[int, Dict[str, Any]] = {}
    for seed in TRAINING_SEEDS:
        policies[seed] = {}
        for condition in CONDITIONS:
            policy = train_receiver(env, field_e, field_f, train, condition, EPOCHS, seed)
            save_policy(_policy_path(experiment, seed, condition), policy)
            policies[seed][condition] = policy
            print(f"{experiment} trained seed {seed} condition {condition}", flush=True)
    return policies


def _load_policies(experiment: str) -> Dict[int, Dict[str, Any]]:
    policies: Dict[int, Dict[str, Any]] = {}
    for seed in TRAINING_SEEDS:
        policies[seed] = {}
        for condition in CONDITIONS:
            path = _policy_path(experiment, seed, condition)
            if not path.exists():
                raise SystemExit(f"missing saved policy {path}. The campaign was not finished.")
            policies[seed][condition] = load_policy(path)
    return policies


def _eval_policies(env, field_e, field_f, policies, snaps, experiment: str,
                   require_valid: bool) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for seed in TRAINING_SEEDS:
        for condition in CONDITIONS:
            rows.extend(_evaluate(
                env, field_e, field_f, snaps, policies[seed][condition],
                condition, seed, experiment, require_valid,
            ))
    return rows


def _campaign(env, field_e, field_f, train, test, experiment: str) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    for seed in TRAINING_SEEDS:
        for condition in CONDITIONS:
            policy = train_receiver(env, field_e, field_f, train, condition, EPOCHS, seed)
            save_policy(_policy_path(experiment, seed, condition), policy)
            rows.extend(_evaluate(env, field_e, field_f, test, policy, condition, seed, experiment))
            print(f"{experiment} seed {seed} condition {condition}", flush=True)
    contrasts = _contrasts(rows, BONFERRONI_ALPHA)
    summary = {"experiment": experiment, "contrasts": contrasts, "n_rows": len(rows)}
    write_json(OUT / experiment / "summary.json", summary)
    return summary


def smoke() -> Dict[str, Any]:
    """Mechanism checks. Not a confirmatory sample and not a trained result."""
    _freeze_protocol()
    env, field_e, field_f = _session()
    specs = build_specs("train")
    chosen = [
        next(s for s in specs if s["target"] == "N" and s["slot"] == 0),
        next(s for s in specs if s["target"] == "E" and s["slot"] == 0),
        next(s for s in specs if s["target"] == "N" and s["slot"] == 3),
    ]
    worlds = []
    for spec in chosen:
        spec = dict(spec)
        spec["observer_request"] = True
        snap = prepare_world(env, field_e, field_f, spec, observer=True)
        worlds.append(snap)
        save_snap(OUT / "smoke" / f"{spec['layout_id']}.npz", snap)
    base = worlds[0]
    before = metrics_from_snap(base)
    transforms = {}
    flags = {}
    for kind, steps in (("readonly", 8), ("destroy", 40), ("distant", 40), ("compete", 40)):
        transformed = apply_transform(env, field_e, field_f, base, kind, steps=steps)
        transforms[kind] = metrics_from_snap(transformed)
        flags[kind] = mechanism_flags(before, transforms[kind])
        save_snap(OUT / "smoke" / f"transform_{kind}.npz", transformed)
    d2_spec = next(s for s in build_d2_specs("train") if s["target"] == "N" and s["distractor"] == "S")
    d2 = prepare_d2(env, field_e, field_f, d2_spec)
    save_snap(OUT / "smoke" / "d2.npz", d2)
    good = scripted_rollout(env, field_e, field_f, base, base["meta"]["true_dir_index"], 1)
    bad = scripted_rollout(env, field_e, field_f, base, (base["meta"]["true_dir_index"] + 1) % 4, 1)
    save_episode(OUT / "smoke" / "oracle_correct.npz", good, {"seed": 0, "experiment": "smoke", "tag": "oracle"})
    save_episode(OUT / "smoke" / "oracle_wrong.npz", bad, {"seed": 0, "experiment": "smoke", "tag": "oracle"})
    side = _side_cell(base["meta"]["true_cell"], base["meta"]["entry"])
    both = c2_step(env, field_e, field_f, base, base["meta"]["true_dir_index"], side["dir_index"], exploit=1)
    one = c2_step(env, field_e, field_f, base, base["meta"]["true_dir_index"], (side["dir_index"] + 1) % 4, exploit=1)
    memory_gap_ok = all(_memory_identifies(s) for s in worlds)
    pheromone_recency_ok = all(_pheromone_marks_last(s) for s in worlds)
    resources_flat = all(
        abs(s["meta"]["resource_min"] - s["meta"]["resource_max"]) < 1e-9 for s in worlds
    )
    report = {
        "confirmatory": False,
        "worlds": [_public_world(s) for s in worlds],
        "trace_before": before,
        "transforms": transforms,
        "mechanism_flags": flags,
        "d2": _public_world(d2),
        "oracle_correct_return": good["return"],
        "oracle_wrong_return": bad["return"],
        "oracle_correct_arrived": good["arrived"],
        "oracle_gap": good["return"] - bad["return"],
        "c2_both_correct": both,
        "c2_one_correct": one,
        "checks": {
            "all_smoke_worlds_valid": all(s["meta"]["valid"] for s in worlds),
            "memory_identifies_target": memory_gap_ok,
            "pheromone_marks_last_harvest": pheromone_recency_ok,
            "resources_equalized": resources_flat,
            "oracle_arrived": bool(good["arrived"]),
            "oracle_gap_positive": bool(good["return"] > bad["return"] + 0.3),
            "destroy_overwrites": bool(flags["destroy"]["overwrite"]),
            "readonly_keeps_unique": bool(transforms["readonly"]["unique_original_eligible"]),
            "distant_keeps_unique": bool(transforms["distant"]["unique_original_eligible"]),
            "d2_valid": bool(d2["meta"]["valid"]),
            "d2_pheromone_prefers_distractor": bool(
                d2["meta"]["pheromone_e"][d2["meta"]["distractor"]]
                > d2["meta"]["pheromone_e"][d2["meta"]["target"]]
            ),
            "c2_double_approach_collides": bool(both["collided"]),
            "c2_single_approach_does_not": bool(not one["collided"] and one["return_1"] > one["return_2"]),
        },
    }
    report["mechanism_ok"] = all(report["checks"].values())
    write_json(OUT / "smoke" / "checks.json", report)
    print(json.dumps({"mechanism_ok": report["mechanism_ok"], "checks": report["checks"]}, indent=2))
    if not report["mechanism_ok"]:
        raise SystemExit(2)
    return report


def _memory_identifies(snap: Dict[str, Any]) -> bool:
    memory = snap["meta"]["neighbor_memory"]
    target = snap["meta"]["target"]
    others = [value for name, value in memory.items() if name != target]
    return memory[target] > max(others) + 0.2


def _pheromone_marks_last(snap: Dict[str, Any]) -> bool:
    last = snap["meta"]["order"][-1]
    pher = snap["meta"]["pheromone_e"]
    return pher[last] >= max(pher.values()) - 1e-9


def _public_world(snap: Dict[str, Any]) -> Dict[str, Any]:
    meta = snap["meta"]
    keep = (
        "layout_id", "target", "slot", "order", "valid", "exclusion_reason", "waited",
        "eligible", "pheromone_e", "pheromone_f", "neighbor_memory", "resource_min",
        "resource_max", "distractor",
    )
    return {key: meta.get(key) for key in keep if key in meta}


def experiment_a(rebuild: bool) -> Dict[str, Any]:
    _freeze_protocol()
    env, field_e, field_f = _session()
    train = _cache_worlds(env, field_e, field_f, build_specs("train"), CACHE / "A_train", prepare_world, rebuild)
    test = _cache_worlds(env, field_e, field_f, build_specs("test"), CACHE / "A_test", prepare_world, rebuild)
    return _campaign(env, field_e, field_f, train, test, "A")


def experiment_b(rebuild: bool) -> Dict[str, Any]:
    """Scripted chain measurements, then a fresh receiver at each saved depth.

    Depth 0 is the Experiment A snapshot. Later depths are scripted, not a
    reload of the previous receiver's weights.
    """
    _freeze_protocol()
    env, field_e, field_f = _session()
    base_train = _cache_worlds(
        env, field_e, field_f, build_specs("train"), CACHE / "A_train", prepare_world, rebuild,
    )
    base_test = _cache_worlds(
        env, field_e, field_f, build_specs("test"), CACHE / "A_test", prepare_world, rebuild,
    )
    kinds = ("readonly", "destroy", "compete", "distant")
    measured = []
    for snap in base_test:
        if not snap["meta"].get("valid"):
            continue
        before = metrics_from_snap(snap)
        for kind in kinds:
            after_snap = apply_transform(env, field_e, field_f, snap, kind)
            after = metrics_from_snap(after_snap)
            measured.append({
                "layout_id": snap["meta"]["layout_id"],
                "kind": kind,
                "before": before,
                "after": after,
                "flags": mechanism_flags(before, after),
            })
    write_json(OUT / "B" / "mechanism.json", {"n": len(measured), "rows": measured})
    # Only the read-only chain still has a recoverable target to train on.
    # Destroyed worlds are a zero-shot causal probe of those same weights.
    readonly_train = [apply_transform(env, field_e, field_f, s, "readonly") for s in base_train]
    readonly_test = [apply_transform(env, field_e, field_f, s, "readonly") for s in base_test]
    destroy_test = [apply_transform(env, field_e, field_f, s, "destroy") for s in base_test]
    policies = _train_all(env, field_e, field_f, readonly_train, "B_readonly")
    read_rows = _eval_policies(env, field_e, field_f, policies, readonly_test, "B_readonly", True)
    gone_rows = _eval_policies(env, field_e, field_f, policies, destroy_test, "B_destroy", False)
    summaries = {
        "depth0_uses": "experiment A campaign; run A first and do not reinterpret it here",
        "readonly": _contrasts(read_rows),
        "destroy_zeroshot": _contrasts(gone_rows),
        "causal_readonly_minus_destroy_B": compare_paired(
            "readonly-destroy",
            seed_means(read_rows, "B", TRAINING_SEEDS),
            seed_means(gone_rows, "B", TRAINING_SEEDS),
            0.05,
        ),
    }
    write_json(OUT / "B" / "summary.json", summaries)
    return summaries


def experiment_c(rebuild: bool) -> Dict[str, Any]:
    """C1 is Experiment A. C2 scores those saved directions; it does not retrain.

    C2 is the simultaneous two-receiver probe. Its primary is identification,
    not joint return and not the absence of collisions.
    """
    _freeze_protocol()
    a_summary = OUT / "A" / "summary.json"
    a_episodes = OUT / "A" / "episodes"
    have_a = a_summary.exists() and any(a_episodes.glob("*.npz"))
    if rebuild or not have_a:
        c1 = experiment_a(rebuild)
        reused = False
    else:
        c1 = json.loads(a_summary.read_text(encoding="utf-8"))
        reused = True
    summary = {
        "C1_reused_experiment_A": reused,
        "C1": c1,
        "C2": _experiment_c2(rebuild),
    }
    write_json(OUT / "C" / "summary.json", summary)
    return summary


def _experiment_c2(rebuild: bool) -> Dict[str, Any]:
    env, field_e, field_f = _session()
    test = _cache_worlds(env, field_e, field_f, build_specs("test"), CACHE / "A_test", prepare_world, rebuild)
    # Identification policies are the Experiment A policies only if A was trained.
    # C2 does not train a separate collision policy. It scores the already
    # required A policies' held-out directions, which experiment A stored.
    rows = _load_rows(OUT / "A" / "episodes")
    if not rows:
        raise SystemExit("C2 requires Experiment A episode files. Run A first.")
    by_key = {(r["seed"], r["layout_id"], r["condition"]): r for r in rows}
    scored = []
    for seed in TRAINING_SEEDS:
        for condition in CONDITIONS:
            for snap in test:
                if not snap["meta"].get("valid"):
                    continue
                key = (seed, snap["meta"]["layout_id"], condition)
                if key not in by_key:
                    continue
                choice = int(by_key[key]["direction"])
                side = _side_cell(snap["meta"]["true_cell"], snap["meta"]["entry"])
                probe = c2_step(env, field_e, field_f, snap, choice, side["dir_index"], exploit=1)
                scored.append({
                    "seed": seed,
                    "condition": condition,
                    "split": "test",
                    "return": float(by_key[key]["return"]),
                    "correct_choice": bool(by_key[key]["correct_choice"]),
                    "collided": bool(probe["collided"]),
                    "layout_id": snap["meta"]["layout_id"],
                })
    contrasts = []
    for left, right in (("B", "A"), ("B", "E")):
        contrasts.append(compare_paired(
            f"identify_{left}-{right}",
            seed_rate(scored, left, TRAINING_SEEDS),
            seed_rate(scored, right, TRAINING_SEEDS),
            C2_ALPHA,
        ))
        contrasts[-1]["margin"] = RATE_MARGIN
        diff = contrasts[-1]["mean_difference"]
        contrasts[-1]["meets_margin_and_alpha"] = bool(
            diff > RATE_MARGIN and contrasts[-1]["signflip_p_greater"] < C2_ALPHA
        )
    summary = {"contrasts": contrasts, "n_rows": len(scored)}
    write_json(OUT / "C2" / "summary.json", summary)
    return summary


def _load_rows(directory: Path) -> List[Dict[str, Any]]:
    rows = []
    if not directory.exists():
        return rows
    for path in sorted(directory.glob("*.npz")):
        with np.load(path, allow_pickle=False) as data:
            record = json.loads(str(data["record"][0]))
            rows.append({
                "seed": int(record["seed"]),
                "condition": record["condition"],
                "split": record["split"],
                "layout_id": record["layout_id"],
                "return": float(data["ret"][0]),
                "correct_choice": bool(int(data["correct_choice"][0])),
                "direction": int(data["direction"][0]),
            })
    return rows


def experiment_d(rebuild: bool) -> Dict[str, Any]:
    _freeze_protocol()
    env, field_e, field_f = _session()
    d2_train = _cache_worlds(
        env, field_e, field_f, build_d2_specs("train"), CACHE / "D2_train", prepare_d2, rebuild,
    )
    d2_test = _cache_worlds(
        env, field_e, field_f, build_d2_specs("test"), CACHE / "D2_test", prepare_d2, rebuild,
    )
    d2 = _campaign(env, field_e, field_f, d2_train, d2_test, "D2")
    # D2's pre-registered primary is the rate gap versus the recency pheromone.
    rows = _load_rows(OUT / "D2" / "episodes")
    d2["rate_contrasts"] = [
        compare_paired(
            "rate_B-E", seed_rate(rows, "B", TRAINING_SEEDS),
            seed_rate(rows, "E", TRAINING_SEEDS), D2_ALPHA,
        )
    ]
    d2["rate_contrasts"][0]["margin"] = RATE_MARGIN
    d2["rate_contrasts"][0]["meets_margin_and_alpha"] = bool(
        d2["rate_contrasts"][0]["mean_difference"] > RATE_MARGIN
        and d2["rate_contrasts"][0]["signflip_p_greater"] < D2_ALPHA
    )
    write_json(OUT / "D2" / "summary.json", d2)
    base_train = _cache_worlds(
        env, field_e, field_f, build_specs("train"), CACHE / "A_train", prepare_world, rebuild,
    )
    base_test = _cache_worlds(
        env, field_e, field_f, build_specs("test"), CACHE / "A_test", prepare_world, rebuild,
    )
    d3 = {}
    for kind in ("decay_200", "decay_600", "distant"):
        train = [apply_transform(env, field_e, field_f, s, kind) for s in base_train]
        test = [apply_transform(env, field_e, field_f, s, kind) for s in base_test]
        d3[kind] = _campaign(env, field_e, field_f, train, test, f"D3_{kind}")
    # Removal is a zero-shot probe of the distant-trained weights already saved
    # by the D3_distant campaign. Retraining would be a different sample.
    distant_policies = _load_policies("D3_distant")
    removal_test = [apply_transform(env, field_e, field_f, s, "removal") for s in base_test]
    removal_rows = _eval_policies(
        env, field_e, field_f, distant_policies, removal_test, "D3_removal", False,
    )
    distant_rows = _load_rows(OUT / "D3_distant" / "episodes")
    d3["pre_registered"] = [
        compare_paired(
            "distant_B-A", seed_means(distant_rows, "B", TRAINING_SEEDS),
            seed_means(distant_rows, "A", TRAINING_SEEDS), D3_ALPHA,
        ),
        compare_paired(
            "distant_minus_removal_B", seed_means(distant_rows, "B", TRAINING_SEEDS),
            seed_means(removal_rows, "B", TRAINING_SEEDS), D3_ALPHA,
        ),
    ]
    write_json(OUT / "D3" / "summary.json", d3)
    return {"D2": d2, "D3": d3}


def recompute(experiment: str) -> Dict[str, Any]:
    rows = _load_rows(OUT / experiment / "episodes")
    summary = {"experiment": experiment, "n_rows": len(rows), "source": "episode_npz"}
    if rows:
        summary["contrasts"] = _contrasts(rows, BONFERRONI_ALPHA)
    write_json(OUT / experiment / "recompute.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", required=True, choices=("smoke", "A", "B", "C", "D", "recompute"))
    parser.add_argument("--mode", default="full", choices=("smoke", "full"))
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--recompute-name", default="A")
    args = parser.parse_args()
    if args.experiment == "smoke" or args.mode == "smoke":
        smoke()
        return
    if args.experiment == "A":
        experiment_a(args.rebuild)
    elif args.experiment == "B":
        experiment_b(args.rebuild)
    elif args.experiment == "C":
        experiment_c(args.rebuild)
    elif args.experiment == "D":
        experiment_d(args.rebuild)
    elif args.experiment == "recompute":
        recompute(args.recompute_name)
    else:
        raise SystemExit(args.experiment)


if __name__ == "__main__":
    main()
