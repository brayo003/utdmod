"""
field_ablation_integrity.py
===========================

Isolated integrity / assertion module for the Stage 2b-D **Per-Field Evaluation-Time Ablation**.

It answers, mechanically and with explicit machine-readable results:

  A. Observation intervention  — for every condition, the intended substrate block-fields are
     zeroed in the policy observation, all other indices are byte-identical to BASE, and the
     resource (block index 5) and position (30,31) observations are never touched.  For
     SPATIAL_SHAM the registered joint-permutation marginal preservation is checked instead.

  B. Substrate invariance      — the underlying substrate-state hash and resource hash are
     identical across every condition at the same geometry (the adapter never mutates the grid).

  C. Reward integrity          — a fixed action sequence applied from the same geometry produces
     byte-identical substrate hashes and reward components under every condition (the adapter
     never touches ``step``, the reward function, or the resource bookkeeping).

  D. Protected-artifact hashes — SHA-256 of the frozen sources, the registered harnesses and the
     B/C checkpoints, for the pre-run / post-run byte-identity comparison.

Nothing here is modified in any frozen source.  Output is a JSON dict; the orchestrator composes
the final ``FIELD_ABLATION_INTEGRITY.json`` from these results plus run coverage.
"""
from __future__ import annotations

import hashlib
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_DIAG = os.path.dirname(_HERE)
for _p in (_HERE, _DIAG):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import field_ablation_lib as L  # noqa: E402

# Import the two remaining registered drivers purely so their on-disk SHA-256 can be audited.
# Both have ``if __name__ == "__main__"`` guards, so importing has no side effects.
try:
    import stage2b_d_gate2_runner  # noqa: E402,F401
    import stage2b_d_gate2_campaign  # noqa: E402,F401
except Exception as _exc:  # pragma: no cover
    print(f"[integrity] warning: could not import a driver module for hashing: {_exc}")

# Protected frozen sources / registered harnesses and their expected SHA-256 (audit anchors).
PROTECTED = {
    "java_faithful_substrate": ("java_faithful_substrate.py",
                                "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5"),
    "faithful_marl_env": ("faithful_marl_env.py",
                          "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377"),
    "stagec_env": ("stagec_env.py",
                   "6b795dbe3dc7add01624be1174f2ea554a064e9abc7ff22a809803768e8a4840"),
    "ppo_architecture": ("ppo_architecture.py",
                         "24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9"),
    "accelerated_substrate": ("accelerated_substrate.py",
                              "3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13"),
    "stage2b_b_ppo": ("stage2b_b_ppo.py",
                      "50e3cb735504a873626f1037f2f2651d19f7ada5586958cee8f86e31291dd0da"),
    "stage2b_d_gate2_common": ("stage2b_d_gate2_common.py",
                               "db573d6492b1eff5b61f64ba42de066baf81e663ea137a888843f746e85ceb54"),
    "stage2b_d_gate2_eval": ("stage2b_d_gate2_eval.py",
                             "d7724ed1589fb85c1ff71883eea06137387c277db19276bbb02921ed8f655fd5"),
    "stage2b_d_gate2_stats": ("stage2b_d_gate2_stats.py",
                              "56fcf5dcb39b81bcff161f907da37669644a42b6a6064c1f2230a5be0978fa31"),
    "stage2b_d_ckpt": ("stage2b_d_ckpt.py",
                       "b75bfaf4032c2bbe138daf2309393db3072fe26d108b2f6991472e7dd369de32"),
    "stage2b_d_gate2_runner": ("stage2b_d_gate2_runner.py",
                               "736a1b0926981aeb79b5f32a1ac020cc51d673b6602480249fe980aefeb36609"),
    "stage2b_d_gate2_campaign": ("stage2b_d_gate2_campaign.py",
                                 "c24251a51ca48b3ac5e14822d1793a6919aededef3b5368fe95e6294a0747fe0"),
}

_HARNESS_MODULES = ("stage2b_b_ppo", "stage2b_d_gate2_common", "stage2b_d_gate2_eval",
                    "stage2b_d_gate2_stats", "stage2b_d_ckpt", "stage2b_d_gate2_runner",
                    "stage2b_d_gate2_campaign", "faithful_marl_env", "stagec_env",
                    "java_faithful_substrate", "accelerated_substrate", "ppo_architecture")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _module_file(name):
    mod = sys.modules.get(name)
    fp = getattr(mod, "__file__", None) if mod is not None else None
    return fp


def protected_source_hashes():
    out = {}
    for name, (fname, expected) in PROTECTED.items():
        fp = _module_file(name)
        if fp is None or not os.path.exists(fp):
            out[name] = {"path": None, "sha256": None, "expected": expected,
                         "match": None, "reason": "module not imported"}
            continue
        h = sha256_file(fp)
        out[name] = {"path": fp, "sha256": h, "expected": expected,
                     "match": bool(h == expected)}
    return out


def checkpoint_hashes(seeds=(0, 1, 2, 3, 4, 5)):
    out = {}
    for seed in seeds:
        for arm, fn in (("B", L.b_ckpt_path), ("C", L.c_ckpt_path)):
            p = fn(seed)
            out[f"arm{arm}_seed{seed}"] = {
                "path": p, "sha256": (sha256_file(p) if os.path.exists(p) else None),
                "exists": os.path.exists(p),
            }
    return out


# ------------------------------------------------------------------ adapter assertions
def _vec(obs_list):
    return np.asarray(obs_list, dtype=np.float64)


def adapter_assertions(snap, seed=0):
    """Run the observation / substrate / reward assertions across every condition."""
    probes = {}
    reward_probes = {}
    for cond in L.CONDITIONS:
        env = L.make_condition_env(cond, seed)
        probes[cond] = L._probe_obs(env, cond, seed, snap)
        reward_probes[cond] = L.forced_action_reward_probe(env, cond, seed, snap)

    base = _vec(probes["BASE"]["obs_agent1"])
    obs_checks = {}
    all_obs_ok = True
    for cond in L.CONDITIONS:
        v = _vec(probes[cond]["obs_agent1"])
        exp = L.zeroed_abs_indices(cond)          # None for SPATIAL_SHAM
        rec = {"expected_zero_indices": (list(exp) if exp is not None else "SHAM"),
               "len_ok": bool(len(v) == len(base) == 32)}
        if cond == "SPATIAL_SHAM":
            # res + pos must be identical to BASE; substrate fields permuted (checked via env marginals)
            res_pos_ok = bool(np.array_equal(v[list(L.ABS_RESOURCE_IDX) + list(L.ABS_POS_IDX)],
                                             base[list(L.ABS_RESOURCE_IDX) + list(L.ABS_POS_IDX)]))
            env = L.make_condition_env(cond, seed)
            truth = env.field_maps(permuted=False)
            sham = env.field_maps(permuted=True)
            margins_ok = bool(all(np.array_equal(np.sort(truth[k].ravel()), np.sort(sham[k].ravel()))
                                  for k in range(5)))
            rec.update({"res_pos_identical_to_base": res_pos_ok,
                        "sham_marginals_exact": margins_ok})
            rec["pass"] = bool(rec["len_ok"] and res_pos_ok and margins_ok)
        else:
            exp_set = set(exp)
            zeroed_ok = bool(all(abs(v[i]) == 0.0 for i in exp_set))
            others = [i for i in range(32) if i not in exp_set]
            others_ok = bool(np.array_equal(v[others], base[others]))
            rec.update({"intended_indices_zeroed": zeroed_ok,
                        "all_other_indices_identical_to_base": others_ok,
                        "base_is_identity": (cond == "BASE"),
                        "pass": bool(rec["len_ok"] and zeroed_ok and others_ok)})
        obs_checks[cond] = rec
        all_obs_ok = all_obs_ok and rec["pass"]

    # B. substrate invariance
    ghashes = {c: probes[c]["grid_state_hash"] for c in L.CONDITIONS}
    rhashes = {c: probes[c]["resource_hash"] for c in L.CONDITIONS}
    cells = {c: probes[c]["agent_cell_fields"] for c in L.CONDITIONS}
    grid_ok = len(set(ghashes.values())) == 1
    res_ok = len(set(rhashes.values())) == 1
    cell_ok = all(cells[c] == cells["BASE"] for c in L.CONDITIONS)
    substrate_ok = bool(grid_ok and res_ok and cell_ok)

    # C. reward integrity (forced-action identical dynamics across conditions)
    rw_hashes = {c: reward_probes[c]["state_hash_after"] for c in L.CONDITIONS}
    rw_rhash = {c: reward_probes[c]["resource_hash_after"] for c in L.CONDITIONS}
    rw_comp = {c: reward_probes[c]["reward_components"] for c in L.CONDITIONS}
    reward_ok = bool(len(set(rw_hashes.values())) == 1
                     and len(set(rw_rhash.values())) == 1
                     and all(rw_comp[c] == rw_comp["BASE"] for c in L.CONDITIONS))

    return {
        "observation_intervention": {"per_condition": obs_checks, "all_pass": bool(all_obs_ok)},
        "substrate_invariance": {
            "grid_state_hash": ghashes, "resource_hash": rhashes,
            "grid_hash_identical_all_conditions": bool(grid_ok),
            "resource_hash_identical_all_conditions": bool(res_ok),
            "agent_cell_fields_identical_all_conditions": bool(cell_ok),
            "all_pass": substrate_ok,
        },
        "reward_integrity": {
            "forced_action_state_hash_after": rw_hashes,
            "forced_action_resource_hash_after": rw_rhash,
            "forced_action_reward_components": rw_comp,
            "state_hash_identical_all_conditions": bool(len(set(rw_hashes.values())) == 1),
            "resource_hash_identical_all_conditions": bool(len(set(rw_rhash.values())) == 1),
            "reward_components_identical_all_conditions": bool(
                all(rw_comp[c] == rw_comp["BASE"] for c in L.CONDITIONS)),
            "all_pass": reward_ok,
        },
        "all_pass": bool(all_obs_ok and substrate_ok and reward_ok),
        "probe_seed": int(seed),
    }


def main(argv=None):
    import argparse
    import json
    ap = argparse.ArgumentParser(description="Per-field ablation integrity pre-flight")
    ap.add_argument("--out", default=os.path.join(_HERE, "FIELD_ABLATION_INTEGRITY_PREFLIGHT.json"))
    args = ap.parse_args(argv)

    L.B.activate("accelerated")
    L.B.limit_threads(1)
    snap, snap_h = L.B.build_snapshot()
    res = {
        "snapshot_hash": snap_h,
        "protected_sources": protected_source_hashes(),
        "checkpoints": checkpoint_hashes(),
        "adapter_assertions": adapter_assertions(snap),
    }
    L._write_json_atomic(args.out, res)
    print(json.dumps({"all_pass": res["adapter_assertions"]["all_pass"],
                      "snapshot": snap_h}, indent=2))
    return 0 if res["adapter_assertions"]["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
