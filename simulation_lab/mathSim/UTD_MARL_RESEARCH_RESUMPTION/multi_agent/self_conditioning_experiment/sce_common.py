"""
sce_common.py
=============
Isolated Self-Conditioning & Sender-Attribution experiment — shared foundation.

ADDITIVE and READ-ONLY w.r.t. every frozen production source.  This package imports
`b51_common`, `b51_obs_adapter`, `oracle_v2_common`, `ma_env`, `faithful_marl_env`,
`phase8_stage3_env`, `java_faithful_substrate` and the accelerated backend **read only**.
It never edits the substrate equations, the numerics, the production reward, the
observation interface, or any frozen artifact.

Governing input: check.txt (PHASE 1).  Isolation dir: multi_agent/self_conditioning_experiment/.

Directory note: the spec names `simulation_lab/mathSim/multi_agent/`; in this checkout the
production `multi_agent/` package is under `.../UTD_MARL_RESEARCH_RESUMPTION/multi_agent/`,
so this isolated module is a sibling of that package (recorded in PREFLIGHT_AUDIT.md §1).
"""
from __future__ import annotations

import json
import os
import sys
from typing import Optional

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))          # .../multi_agent/self_conditioning_experiment
_MA = os.path.dirname(_HERE)                                # .../multi_agent
_RES = os.path.dirname(_MA)                                 # .../UTD_MARL_RESEARCH_RESUMPTION
_B51 = os.path.join(_MA, "b5_1_direct_m")
_V2 = os.path.join(_MA, "pre_b6_oracle_v2")
_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")

for _p in (_B51, _V2, _SCRIPTS, _ACC, _CAL_ML, _CAL, _MA, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Activate the validated accelerated backend (identical adoption to the production campaigns).
try:
    import stagec_backend as _sb
    _sb.activate("accelerated")
except Exception as _e:  # pragma: no cover
    import warnings
    warnings.warn(f"[sce_common] accelerated backend unavailable, falling back to reference: {_e}")

import b51_common as C            # noqa: E402  (installs remaining sys.path entries)
import b51_obs_adapter as OA      # noqa: E402
import oracle_v2_common as V2C    # noqa: E402
from faithful_marl_env import (   # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

# ---------------------------------------------------------------------------- registered constants
GRID = C.GRID                       # (32, 32)
N_AGENTS = C.N_AGENTS               # 2
STEPS = C.STEPS                     # 800
W2 = dict(C.W2)                     # {kappa_cap:0.5, kappa_regen:1.0, M_ref:0.05}
OBS_DIM = C.OBS_DIM                 # 32
N_ACTIONS = C.N_ACTIONS             # 6
M_OBS = tuple(C.M_OBS_INDICES)      # (1,7,13,19,25)
RES_OBS = tuple(6 * b + 5 for b in range(5))
POS_OBS = (30, 31)

CENTER = C.CENTER                   # (16,16)  sender start (agent 0)
RECEIVER_START = C.RECEIVER_START   # (16,20)  registered receiver start (agent 1)
CONFIGURATIONS = V2C.CONFIGURATIONS  # 8 frozen (target, receiver_start) pairs

# ---------------------------------------------------------------------------- experiment switches
DEPOSITION_MODES = ("baseline", "yield_dependent")
RECOVERY_MODES = ("existing", "self_excluded")
ROLES = {"sender": 0, "receiver": 1}

# condition -> (deposition_mode, recovery_mode)
CONDITIONS = {
    "BASELINE": ("baseline", "existing"),
    "YD":       ("yield_dependent", "existing"),
    "SE":       ("baseline", "self_excluded"),
    "YD_SE":    ("yield_dependent", "self_excluded"),
}

# Practical statistical margin for delta_sender (spec PHASE 3.3)
DELTA_SENDER_MIN = 2.0


def condition_switches(cond: str):
    if cond not in CONDITIONS:
        raise ValueError(f"unknown condition {cond!r}; expected one of {sorted(CONDITIONS)}")
    return CONDITIONS[cond]


# ---------------------------------------------------------------------------- source integrity
# SHA-256 recorded at PREFLIGHT (2026-12-13, HEAD e85124f4f4a00077bba9a9f4eee0b6326952835c).
REGISTERED_SOURCES = {
    "multi_agent/ma_env.py":
        "334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5",
    "scripts/faithful_marl_env.py":
        "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
    "scripts/phase8_stage3_env.py":
        "6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7",
    "scripts/java_faithful_substrate.py":
        "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "multi_agent/b5_1_direct_m/b51_common.py":
        "129f9bcf79f758389f29f4e783ca6be8eb3ba2b7c76b63a6c125e64233ba1216",
    "multi_agent/b5_1_direct_m/b51_obs_adapter.py":
        "14dbdfdf037230e612df4e9d2091f3cda8fc6e2a71e653d355a0c734eed37234",
    "multi_agent/ma_sender.py":
        "cc5971c6ce03d16f9bd8238fb9b4283e83f627e51fc26cbbba509b63e33da667",
    "multi_agent/b6_trace_transfer_v1/b6_common.py":
        "8791e7788e4c914bf2085a34d70fbf8fbcdc1b961a84101ba65daf2cb9bea512",
    "multi_agent/pre_b6_oracle_v2/oracle_v2_common.py":
        "fcca9df4c63ed62dcacea02675e906cf4e8c09f50b6f62393ffe94f8fc434f18",
    "accelerated_backend/accelerated_substrate.py":
        "3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13",
}


def verify_sources(strict: bool = True) -> dict:
    """SHA-256 of every registered frozen source vs the PREFLIGHT manifest."""
    out = {"all_ok": True, "checks": {}}
    for rel, want in REGISTERED_SOURCES.items():
        ap = os.path.join(_RES, rel)
        got = C.sha256_file(ap)
        ok = (got == want)
        out["checks"][rel] = {"ok": bool(ok), "expected": (want or "")[:16],
                              "got": (got or "MISSING")[:16]}
        if not ok:
            out["all_ok"] = False
    if strict and not out["all_ok"]:
        raise RuntimeError(f"source integrity FAILED: {json.dumps(out, indent=2)}")
    return out


# ---------------------------------------------------------------------------- io (reuse)
write_json_atomic = C.write_json_atomic
read_json = C.read_json
sha256_file = C.sha256_file
sha256_bytes = C.sha256_bytes


def out_dir(*parts: str) -> str:
    p = os.path.join(_HERE, *parts)
    os.makedirs(p, exist_ok=True)
    return p
