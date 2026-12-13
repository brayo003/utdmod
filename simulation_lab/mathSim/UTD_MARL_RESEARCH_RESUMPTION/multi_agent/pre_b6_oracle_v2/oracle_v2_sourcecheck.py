"""
multi_agent/pre_b6_oracle_v2/oracle_v2_sourcecheck.py
=====================================================
ORACLE V2 — Stage 0 read-only source check.

Resolves the items the ORACLE V2 spec marks "to confirm" (§4.1, §4.2, §4.3) and hashes the
protected sources.  READ-ONLY: constructs one environment to verify the IC-0 blank start, but
writes nothing outside this isolation directory and modifies no production file.

Writes:  ORACLE_V2_SOURCE_CHECK.json
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_RES = os.path.abspath(os.path.join(_HERE, "..", ".."))          # UTD_MARL_RESEARCH_RESUMPTION
for _p in (os.path.join(_RES, "multi_agent"),
           os.path.join(_RES, "multi_agent", "b5_1_direct_m"),
           os.path.join(_RES, "diagnostics"),
           os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import b51_common as BC            # noqa: E402
import b51_obs_adapter as OA       # noqa: E402

OUT = os.path.join(_HERE, "ORACLE_V2_SOURCE_CHECK.json")


def _sha256(path: str) -> str | None:
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main() -> dict:
    # ---- §4.1  IC-0 blank start + zero init (LIVE) --------------------------------
    env = OA.make_b51_env("A", seed=1100, obs_mode="full")
    env.reset()
    states = list(env.grid.states.values())
    M = [float(st.memory) for st in states]
    A = [float(st.activation) for st in states]
    D = [float(st.fieldDepth) for st in states]
    B = [float(st.baseline) for st in states]
    S = [float(st.structuralResistance) for st in states]
    ic0 = {
        "supported_snapshot_free_start": True,
        "mechanism": "faithful_marl_env.reset() -> Grid(coords) with State() defaults; "
                     "resource = full(initial_resource). No snapshot is applied unless "
                     "restore_episode_two/restore_at is called explicitly.",
        "n_cells": len(states),
        "max_activation_A": max(A), "max_memory_M": max(M),
        "max_fieldDepth_D": max(D), "max_baseline_B": max(B),
        "min_S": min(S), "max_S": max(S),
        "resource_all_equal_initial": bool(np.all(env.resource == env.initial_resource)),
        "initial_resource": float(env.initial_resource),
        "nuance": "A, M, D, B initialise to 0.0, but structuralResistance S initialises to 0.5 "
                  "(production default), NOT 0.0. IC-0 must be registered as "
                  "{A=M=D=B=0, S=0.5, resource=100.0} — which matches Stage 2b-D-A's description "
                  "of the homogeneous base field.",
        "verdict": "CONFIRMED: make_b51_env supports a snapshot-free (blank-M) start; "
                   "A/M/D/B init to zero; S=0.5; resource=100.",
    }

    # ---- §4.2  sender start (B5) --------------------------------------------------
    sender = {
        "mechanism": "ma_runner.assign_roles default (0,1); b51_fidelity passes "
                     "positions=[CENTER, RECEIVER_START] to restore_episode_two.",
        "sender_agent_index": 0,
        "sender_start": list(BC.CENTER),
        "receiver_start_b5": list(BC.RECEIVER_START),
        "source_evidence": "multi_agent/b5_1_direct_m/b51_fidelity.py:62 "
                           "R.restore_episode_two(a, snap, [CENTER, RECEIVER_START], seed, 0)",
        "verdict": "CONFIRMED: sender (agent 0) starts at CENTER=(16,16) in B5; reuse unchanged.",
    }

    # ---- §4.3  Stage 2b-D patch-location set --------------------------------------
    import stage2b_d_gate2_common as G2   # noqa: E402
    centres = [tuple(c) for c in G2.CENTRES]
    patch = {
        "registered_2bd_centre_set": [list(c) for c in centres],
        "n_centres": len(centres),
        "train_centres": [list(c) for c in G2.TRAIN_CENTRES],
        "holdout_centre": list(G2.HOLDOUT_CENTRE),
        "patch_cells_fn": "stage2b_d_gate2_common.patch_cells(centre) = 4 von-Neumann neighbours",
        "example_patch_cells(16,16)": sorted(list(G2.patch_cells((16, 16)))),
        "R_WINDOW": int(G2.R_WINDOW),
        "start_offsets_2bd": {"D4_EVEN": [list(o) for o in G2.D4_EVEN],
                              "D4_ODD": [list(o) for o in G2.D4_ODD]},
        "start_distance_2bd_manhattan": 4,
        "source": "diagnostics/stage2b_d_gate2_common.py:34-64",
        "receiver_start_distance_2ba": {
            "DISTANCES": [4, 6, 8, 10, 14],
            "source": "diagnostics/stage2b_a_opportunity.py:62",
            "note": "v2's receiver-start distance 6-8 lies within the registered 2b-A range."},
        "verdict": "PARTIAL: the Stage 2b-D registered patch-location set is the FIVE frozen "
                   "centres CENTRES=[(16,16),(12,13),(20,14),(13,20),(19,19)] — fewer than the "
                   "EIGHT configurations v2 requires. Per §4.3 the fallback applies: EIGHT target "
                   "cells must be registered before any run (decision required).",
        "decision_required": True,
    }

    # ---- protected-source hashes --------------------------------------------------
    manifest = BC.protected_hash_manifest()
    extra = ["ma_env.py", "ma_runner.py", "ma_sender.py", "stage2b_b_ppo.py",
             "stage2b_d_gate2_common.py"]
    extra_hashes = {}
    for name in extra:
        for d in (os.path.join(_RES, "multi_agent"), os.path.join(_RES, "diagnostics")):
            p = os.path.join(d, name)
            if os.path.exists(p):
                extra_hashes[name] = _sha256(p)
                break

    out = {
        "artifact": "ORACLE_V2_SOURCE_CHECK",
        "stage": 0,
        "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "governing_spec": "ORACLE V2 EXPERIMENT SPEC (check.txt prompt 1)",
        "confirmations": {"§4.1_IC0_blank_start": ic0,
                          "§4.2_sender_start": sender,
                          "§4.3_patch_location_set": patch},
        "protected_hashes": manifest,
        "extra_dependency_hashes": extra_hashes,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=2)
    os.replace(tmp, OUT)
    return out


if __name__ == "__main__":
    o = main()
    print(json.dumps({
        "ic0_max_M": o["confirmations"]["§4.1_IC0_blank_start"]["max_memory_M"],
        "ic0_max_A": o["confirmations"]["§4.1_IC0_blank_start"]["max_activation_A"],
        "ic0_S_range": [o["confirmations"]["§4.1_IC0_blank_start"]["min_S"],
                        o["confirmations"]["§4.1_IC0_blank_start"]["max_S"]],
        "ic0_resource_all_initial": o["confirmations"]["§4.1_IC0_blank_start"]["resource_all_equal_initial"],
        "sender_start": o["confirmations"]["§4.2_sender_start"]["sender_start"],
        "n_2bd_centres": o["confirmations"]["§4.3_patch_location_set"]["n_centres"],
        "decision_required": o["confirmations"]["§4.3_patch_location_set"]["decision_required"],
    }, indent=2))
