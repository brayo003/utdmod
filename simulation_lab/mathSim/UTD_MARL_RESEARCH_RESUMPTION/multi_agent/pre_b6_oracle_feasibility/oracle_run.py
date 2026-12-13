"""
multi_agent/pre_b6_oracle_feasibility/oracle_run.py
===================================================
Stage 3 — confirmatory execution of the Pre-B6 Oracle Feasibility Diagnostic.

Executes the registered arms (ORACLE_EXPERIMENT_SPEC.json) over the six registered EVAL
seeds {1100..1105}, persisting raw per-episode records and per-seed summaries.  No training;
no environment/reward change.  Resumable: a unit whose result file already exists is skipped.

Case table (env condition, receiver controller):
  baseline              ("A",          "A")   Arm A — ordinary local harvest (reference)
  m_following           ("A",          "B")   Arm B — M-following oracle
  full_info             ("A",          "C")   Arm C — full-information oracle
  resource_only         ("A",          "D")   Arm D — resource-only oracle
  m_following_nosender  ("B_nosender", "B")   Arm E — M-following, sender deposit withheld
  full_info_nosender    ("C_nosender", "C")   Arm E — full-info, sender deposit withheld
  m_following_scramble  ("B_scramble", "B")   Arm F — M-following, M-observation scrambled
"""
from __future__ import annotations

import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import oracle_common as OC            # noqa: E402
import ma_runner as R                 # noqa: E402

RUN_DIR = os.path.join(_HERE, "oracle_runs")
RAW_PATH = os.path.join(_HERE, "ORACLE_RAW.json")

# case_id -> (env_cond, receiver_arm, human label, note)
CASES = [
    ("baseline",            "A",          "A",
     "Arm A — local-harvest baseline (only resource read)", "reference"),
    ("m_following",         "A",          "B",
     "Arm B — M-following oracle (reads M channel only)", "primary"),
    ("full_info",           "A",          "C",
     "Arm C — full-information oracle (A,M,D,B,S + resource)", "ceiling"),
    ("resource_only",       "A",          "D",
     "Arm D — resource-only privileged oracle", "control"),
    ("m_following_nosender", "B_nosender", "B",
     "Arm E — M-following oracle, sender deposit withheld", "no_sender"),
    ("full_info_nosender",   "C_nosender", "C",
     "Arm E — full-info oracle, sender deposit withheld", "no_sender"),
    ("m_following_scramble", "B_scramble", "B",
     "Arm F — M-following oracle, M-observation spatially scrambled", "scramble"),
]


def _unit_path(case_id: str, seed: int) -> str:
    return os.path.join(RUN_DIR, f"{case_id}__seed{seed}.json")


def run_unit(case_id: str, env_cond: str, receiver_arm: str, seed: int) -> dict:
    rec = OC.run_oracle_episode(env_cond, receiver_arm, seed,
                                steps=OC.STEPS, ep_key=0,
                                target=OC.CENTER, start=OC.RECEIVER_START)
    rec["case_id"] = case_id
    OC.write_json_atomic(_unit_path(case_id, seed), rec)
    return rec


def run_all(*, force: bool = False) -> dict:
    R.configure_runtime()
    os.makedirs(RUN_DIR, exist_ok=True)
    units = []
    t0 = time.time()
    total = len(CASES) * len(OC.EVAL_SEEDS)
    done = 0
    for case_id, env_cond, receiver_arm, label, note in CASES:
        for seed in OC.EVAL_SEEDS:
            path = _unit_path(case_id, seed)
            if os.path.exists(path) and not force:
                with open(path) as f:
                    rec = json.load(f)
            else:
                rec = run_unit(case_id, env_cond, receiver_arm, seed)
            rec["case_label"] = label
            rec["case_note"] = note
            units.append(rec)
            done += 1
            print(f"[{done}/{total}] {case_id} seed={seed} "
                  f"R2={rec['R2_harvest']:.4f} recov={rec['recovery_reward']:.4f} "
                  f"elig={rec['recovery_eligible_steps']} final={rec['receiver_final_pos']}",
                  flush=True)

    out = {
        "artifact": "ORACLE_RAW.json",
        "stage": 3,
        "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "seeds": list(OC.EVAL_SEEDS),
        "steps": OC.STEPS,
        "n_units": len(units),
        "cases": [{"case_id": c[0], "env_cond": c[1], "receiver_arm": c[2],
                   "label": c[3], "note": c[4]} for c in CASES],
        "units": units,
        "elapsed_s": round(time.time() - t0, 3),
    }
    OC.write_json_atomic(RAW_PATH, out)
    return out


if __name__ == "__main__":
    force = "--force" in sys.argv
    res = run_all(force=force)
    print(f"\nORACLE_RAW written: {res['n_units']} units in {res['elapsed_s']}s")
