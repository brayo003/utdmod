"""
sce_observation_preservation.py
===============================
PHASE 6 — OBSERVATION INTERFACE PRESERVATION   (spec: check.txt lines 716-732)

Spec requirements
-----------------
* The economic experiment must use the ACTUAL production receiver observation interface.
* Do NOT expose transport.
* Do NOT add sender identity.
* Do NOT add new communication variables.
* Do NOT increase observation dimensions or neighbourhood radius.
* VERIFY that the receiver receives identical observation structures across the four conditions.
* RECORD the observation schema and hash (or otherwise verify its unchanged implementation).
* The purpose is to test the existing interface, not create a new one that makes coordination
  easier.

What this module does
---------------------
1. Records the production observation schema (from the frozen `b51_obs_adapter.obs_layout`
   and the `ma_env` block construction) and its SHA-256.
2. Proves the block layout / neighbour offsets EMPIRICALLY with a marker injection (no episode):
   writing distinct M values into the self + N/S/W/E cells must appear at observation M indices
   (1,7,13,19,25) in exactly that order, and the normalised position must land at (30,31).
3. Runs the matched receiver under ALL FOUR conditions (BASELINE / YD / SE / YD_SE) with the
   SAME sender + receiver scripts and compares the FULL observation stream:
     * structure (shape / dtype / layout hash) must be identical across conditions;
     * values: on an evolved substrate the receiver's observation stream must be element-wise
       IDENTICAL across conditions whenever the shared substrate is identical.
4. Documents honestly, in a scarcity regime (init_resource=0), that YIELD_DEPENDENT changes the
   SUBSTRATE physics (so observation VALUES legitimately differ) while the INTERFACE structure
   remains unchanged — a physics difference, not an interface difference.

State / interface facts (recorded, not assumed)
-----------------------------------------------
* OBS_DIM = 32 = 5 blocks x 6 fields + 2 position coords.
* Blocks: [self, N, S, W, E]; per-block fields: activation, memory(M), fieldDepth, baseline,
  structuralResistance, resource_normalised.  M is field index 1 of each block.
* Neighbour offsets: (0,-1),(0,1),(-1,0),(1,0)  -> von-Neumann radius 1.
* No transport field, no sender coordinates/identity/action/reward, no extra channel.

Output: results/phase6_observation_preservation.json
Report: OBSERVATION_INTERFACE_REPORT.md

READ-ONLY w.r.t. every frozen production source.  No production parameter is changed.
"""
from __future__ import annotations

import json
import os

import numpy as np

import sce_common as S
import sce_env as E
import b51_obs_adapter as OA
from faithful_marl_env import HARVEST, REST
from oracle_v2_common import DwellThenRestSender

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(HERE, "results")
OUT_PATH = os.path.join(RESULTS_DIR, "phase6_observation_preservation.json")

STEPS = S.STEPS
T_DWELL = 400
T_SWITCH = 500
CONDS = ("BASELINE", "YD", "SE", "YD_SE")
CFG = {c["id"]: c for c in S.CONFIGURATIONS}

# block order + neighbour offsets as hard-coded by the frozen `ma_env._obs_single`
BLOCKS = ["self", "N", "S", "W", "E"]
NEIGHBOUR_OFFSETS = [(0, -1), (0, 1), (-1, 0), (1, 0)]


# ==================================================================================================
# actors (uniform act(env) -> int)
# ==================================================================================================
class SenderDwellRest:
    """b6 sender: navigate axis-first to the target, HARVEST t_dwell, then REST there."""
    def __init__(self, target, t_dwell: int = T_DWELL):
        self._s = DwellThenRestSender(target, t_dwell)

    def act(self, env) -> int:
        return self._s.act(tuple(env.pos[0]))


class ReceiverRestAfter:
    """HARVEST in place until t_switch, then REST (the registered self-trace receiver)."""
    def __init__(self, t_switch: int = T_SWITCH):
        self.t_switch = int(t_switch)

    def act(self, env) -> int:
        return HARVEST if int(env.t) < self.t_switch else REST


# ==================================================================================================
# 1) schema record + empirical layout proof
# ==================================================================================================
def observation_schema() -> dict:
    """Canonical machine-readable description of the production observation interface."""
    base = OA.obs_layout()  # frozen source of truth
    schema = {
        "source": "b51_obs_adapter.obs_layout() + ma_env.MATwoAgentEnv._obs_single",
        "obs_dim": int(base["obs_dim"]),
        "blocks": list(base["blocks"]),
        "block_width": int(base["block_width"]),
        "per_block_fields": list(base["per_block_fields"]),
        "M_indices_per_block": int(base["M_indices_per_block"]),
        "M_global_indices": list(base["M_global_indices"]),
        "position_indices": list(base["position_indices"]),
        "neighbour_offsets": [list(o) for o in NEIGHBOUR_OFFSETS],
        "neighbourhood_radius": 1,
        "neighbourhood_kind": "von_neumann_4",
        "transport_exposed": ("transport" in base["per_block_fields"]),
        "sender_state_present": bool(base["sender_state_present"]),
        "dtype": "float32",
    }
    blob = json.dumps(schema, sort_keys=True).encode("utf-8")
    schema["schema_sha256"] = S.sha256_bytes(blob)
    return schema


def verify_layout_by_marker() -> dict:
    """Inject distinct M markers into self/N/S/W/E and confirm the observation mapping.

    Purely structural: builds a fresh env, resets, writes markers, reads one observation.
    No episode is run.
    """
    env = E.make_sce_env("BASELINE", seed=0)
    env.reset()
    x, y = env.pos[1]                      # receiver cell (registered interior start)
    marks = {"self": 11.0, "N": 22.0, "S": 33.0, "W": 44.0, "E": 55.0}
    cells = {"self": (x, y),
             "N": (x, y - 1), "S": (x, y + 1), "W": (x - 1, y), "E": (x + 1, y)}
    for name, (cx, cy) in cells.items():
        assert 0 <= cx < env.w and 0 <= cy < env.h, f"marker cell {name} out of bounds"
        env.grid.states[(cx, cy)].memory = marks[name]

    obs = np.asarray(env._obs_all()[1], dtype=np.float64)   # receiver observation
    got_M = [float(obs[i]) for i in S.M_OBS]                # (1,7,13,19,25)
    want_M = [marks[b] for b in BLOCKS]
    got_pos = [float(obs[30]), float(obs[31])]
    want_pos = [x / max(1, env.w - 1), y / max(1, env.h - 1)]
    return {
        "receiver_cell": [int(x), int(y)],
        "M_indices": list(S.M_OBS),
        "M_values_observed": got_M,
        "M_values_expected": want_M,
        "M_mapping_ok": bool(np.allclose(got_M, want_M)),
        "position_indices": [30, 31],
        "position_observed": got_pos,
        "position_expected": want_pos,
        "position_mapping_ok": bool(np.allclose(got_pos, want_pos)),
        "obs_dim_observed": int(obs.size),
        "obs_dim_ok": bool(obs.size == S.OBS_DIM == 32),
    }


# ==================================================================================================
# 2) matched receiver observation-stream capture
# ==================================================================================================
def capture_receiver_obs(condition: str, *, cfg_id: str,
                         init_resource=None, steps: int = STEPS) -> dict:
    """Run one deterministic episode; return the receiver's full observation stream + summary.

    IMPORTANT: fresh actor instances are built for EVERY episode.  `DwellThenRestSender`
    (and its internal `ScriptedSender`) is STATEFUL; reusing one instance across conditions
    silently changes the sender's trajectory after the first episode.  Building fresh actors
    per condition is required for a valid cross-condition comparison.
    """
    cfg = CFG[cfg_id]
    target = tuple(cfg["target"])
    receiver_start = tuple(cfg["receiver_start"])
    sender = SenderDwellRest(target, T_DWELL)
    receiver = ReceiverRestAfter(T_SWITCH)

    env = E.make_sce_env(condition, seed=0)
    env.reset()
    if init_resource is not None:
        env.resource[:] = float(init_resource)
    env.pos = [tuple(S.CENTER), receiver_start]
    env.t = 0
    env.last_records = []

    obs_recv = np.empty((steps, S.OBS_DIM), dtype=np.float32)
    obs_send = np.empty((steps, S.OBS_DIM), dtype=np.float32)
    harvest = recovery = 0.0
    for step in range(steps):
        obs, _rew, _done, _info = env.step([sender.act(env), receiver.act(env)])
        obs_recv[step] = np.asarray(obs[1], dtype=np.float32)
        obs_send[step] = np.asarray(obs[0], dtype=np.float32)
        r = env.last_records[1]
        harvest += r["harvest"]
        recovery += r["recovery"]

    return {
        "condition": condition,
        "cfg_id": cfg_id,
        "init_resource": init_resource,
        "receiver_obs": obs_recv,
        "receiver_obs_shape": list(obs_recv.shape),
        "receiver_obs_dtype": str(obs_recv.dtype),
        "receiver_obs_fingerprint": S.sha256_bytes(obs_recv.tobytes()),
        "sender_obs_shape": list(obs_send.shape),
        "sender_obs_dtype": str(obs_send.dtype),
        "b6_total": harvest + recovery,
    }


def _compare(a: np.ndarray, b: np.ndarray) -> dict:
    same = bool(a.shape == b.shape and a.dtype == b.dtype and np.array_equal(a, b))
    maxdiff = float(np.max(np.abs(a.astype(np.float64) - b.astype(np.float64)))) \
        if a.shape == b.shape else float("nan")
    return {"identical": same, "max_abs_diff": maxdiff}


def run_scenario(name: str, *, init_resource) -> dict:
    """Run the matched receiver under all four conditions (fresh actors per condition)."""
    runs = {c: capture_receiver_obs(c, cfg_id="C1", init_resource=init_resource)
            for c in CONDS}

    # structural invariance across conditions
    shapes = {c: runs[c]["receiver_obs_shape"] for c in CONDS}
    dtypes = {c: runs[c]["receiver_obs_dtype"] for c in CONDS}
    struct_ok = (len(set(map(tuple, shapes.values()))) == 1
                 and len(set(dtypes.values())) == 1
                 and all(tuple(shapes[c]) == (STEPS, 32) for c in CONDS))

    # value equality matrix (receiver)
    matrix = {}
    for i, ci in enumerate(CONDS):
        for cj in CONDS[i + 1:]:
            matrix[f"{ci}_vs_{cj}"] = _compare(runs[ci]["receiver_obs"], runs[cj]["receiver_obs"])

    return {
        "scenario": name,
        "cfg_id": "C1",
        "init_resource": init_resource,
        "structure_invariant": bool(struct_ok),
        "shapes": shapes,
        "dtypes": dtypes,
        "value_equality": matrix,
        "fingerprints": {c: runs[c]["receiver_obs_fingerprint"] for c in CONDS},
        "b6_total": {c: runs[c]["b6_total"] for c in CONDS},
    }


# ==================================================================================================
# main
# ==================================================================================================
def _write(payload: dict):
    S.write_json_atomic(OUT_PATH, payload)


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    integrity = S.verify_sources(strict=False)
    schema = observation_schema()
    marker = verify_layout_by_marker()

    payload = {
        "artifact": "PHASE6_OBSERVATION_PRESERVATION",
        "spec": "check.txt PHASE 6",
        "source_integrity": integrity,
        "observation_schema": schema,
        "empirical_layout_marker_test": marker,
        "scenarios": {},
    }
    _write(payload)

    print("================ PHASE 6 — OBSERVATION INTERFACE PRESERVATION ================",
          flush=True)
    print(f"schema: obs_dim={schema['obs_dim']} blocks={schema['blocks']} "
          f"transport_exposed={schema['transport_exposed']} "
          f"sender_state_present={schema['sender_state_present']}", flush=True)
    print(f"schema_sha256={schema['schema_sha256']}", flush=True)
    print(f"marker test: M_mapping_ok={marker['M_mapping_ok']} "
          f"position_mapping_ok={marker['position_mapping_ok']} "
          f"obs_dim_ok={marker['obs_dim_ok']}", flush=True)

    print("scenario S1 — matched full-yield substrate (YD inert; SE reward-only):", flush=True)
    s1 = run_scenario("S1_matched_full_yield", init_resource=None)
    payload["scenarios"]["S1"] = s1
    _write(payload)
    _report_scenario("S1", s1)

    print("scenario S2 — scarcity (init_resource=0; YD changes substrate physics):", flush=True)
    s2 = run_scenario("S2_scarcity", init_resource=0.0)
    payload["scenarios"]["S2"] = s2
    _write(payload)
    _report_scenario("S2", s2)

    # summary verdict flags
    s1_vals = s1["value_equality"]
    payload["summary"] = {
        "interface_structure_invariant_all_scenarios": bool(
            s1["structure_invariant"] and s2["structure_invariant"]),
        "S1_all_conditions_value_identical": bool(
            all(v["identical"] for v in s1_vals.values())),
        "S2_baseline_equals_SE": bool(s2["value_equality"]["BASELINE_vs_SE"]["identical"]),
        "S2_yd_differs_from_baseline": bool(
            not s2["value_equality"]["BASELINE_vs_YD"]["identical"]),
        "transport_exposed": schema["transport_exposed"],
        "sender_identity_present": schema["sender_state_present"],
        "obs_dim": schema["obs_dim"],
    }
    _write(payload)

    sm = payload["summary"]
    print("\n================ PHASE 6 SUMMARY ================", flush=True)
    print(f"structure invariant (all scenarios) = "
          f"{sm['interface_structure_invariant_all_scenarios']}", flush=True)
    print(f"S1: all 4 conditions value-identical = {sm['S1_all_conditions_value_identical']}",
          flush=True)
    print(f"S2: BASELINE==SE = {sm['S2_baseline_equals_SE']}   "
          f"YD differs from BASELINE = {sm['S2_yd_differs_from_baseline']}", flush=True)
    print(f"transport_exposed = {sm['transport_exposed']}   "
          f"sender_identity_present = {sm['sender_identity_present']}   "
          f"obs_dim = {sm['obs_dim']}", flush=True)
    print("-> results/phase6_observation_preservation.json", flush=True)
    return payload


def _report_scenario(tag: str, s: dict):
    print(f"  [{tag}] structure_invariant={s['structure_invariant']} "
          f"shape={s['shapes']['BASELINE']} dtype={s['dtypes']['BASELINE']}", flush=True)
    for pair, res in s["value_equality"].items():
        print(f"  [{tag}] {pair:<16} identical={res['identical']!s:<5} "
              f"max_abs_diff={res['max_abs_diff']:.3e}", flush=True)


if __name__ == "__main__":
    main()
