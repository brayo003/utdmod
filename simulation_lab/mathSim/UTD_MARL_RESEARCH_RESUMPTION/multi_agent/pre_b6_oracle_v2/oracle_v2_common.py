"""
multi_agent/pre_b6_oracle_v2/oracle_v2_common.py
================================================
ORACLE V2 — Pre-B6 Dwell-Then-Rest Feasibility Diagnostic: shared foundation.

READ-ONLY w.r.t. every production source.  This module **reuses** the registered production
implementations (`b51_obs_adapter.make_b51_env`, `ma_runner.restore_episode_two`,
`ma_sender.ScriptedSender`, `stage2b_b_ppo.build_snapshot`) and adds NOTHING to the
environment, the substrate, the reward, or the RNG streams.  It defines only the v2
diagnostic's own constants, environment/initial-condition factory, the dwell-then-rest sender,
the receiver arms R0-R3, the episode runner, and metric extraction.

Registered spec: ORACLE_V2_EXPERIMENT_SPEC.md / .json (Stage 1).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))          # .../pre_b6_oracle_v2
_MA = os.path.dirname(_HERE)                                # .../multi_agent
_B51 = os.path.join(_MA, "b5_1_direct_m")
for _p in (_B51, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import b51_common as C            # noqa: E402  (installs the remaining sys.path entries)
import b51_obs_adapter as OA      # noqa: E402
import ma_runner as R             # noqa: E402
import ma_sender as MS            # noqa: E402
import stage2b_b_ppo as B         # noqa: E402
from faithful_marl_env import (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W)  # noqa: E402

# ---------------------------------------------------------------------------- registered constants
GRID = C.GRID                       # (32, 32)
N_AGENTS = C.N_AGENTS               # 2
STEPS = C.STEPS                     # 800
W2 = dict(C.W2)                     # {kappa_cap: 0.5, kappa_regen: 1.0, M_ref: 0.05}
CENTER = C.CENTER                   # (16, 16)  production sender start (agent 0), reused unchanged
RECEIVER_START = C.RECEIVER_START   # (16, 20)  v1/B5 receiver start (used for the v1-config fidelity check)

OBS_DIM = C.OBS_DIM                 # 32
M_OBS = tuple(C.M_OBS_INDICES)      # (1,7,13,19,25)
RES_OBS = tuple(6 * b + 5 for b in range(5))
POS_OBS = (30, 31)

# block order in the obs: 0=self, 1=N(0,-1), 2=S(0,1), 3=W(-1,0), 4=E(1,0)
BLOCK_DELTA = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))
BLOCK_MOVE = {1: MOVE_N, 2: MOVE_S, 3: MOVE_W, 4: MOVE_E}

# registered receiver-side constants (documented in ORACLE_V2_EXPERIMENT_SPEC.md)
RES_MIN = 0.1            # a cell "sustains" a full harvest iff resource >= harvest_yield (0.1)
R2_EPS = 1e-3            # R2 hybrid trace-detectability threshold
RECOVERY_COEF = 0.3      # = production reward_recovery (used only by the privileged R3 bound)
A_LOW = float(B.A_LOW)   # 0.01  recovery gate: activation < A_LOW
M_REC = float(B.M_REC)   # 0.1   recovery gate: memory > M_REC

OUT_DIR = _HERE
SPEC_JSON = os.path.join(_HERE, "ORACLE_V2_EXPERIMENT_SPEC.json")


# ---------------------------------------------------------------------------- frozen configurations
def load_configurations() -> list:
    """Load the eight frozen (target, receiver_start) configurations from the registered spec.

    Verifies the canonical SHA-256 against the value registered at Stage 1; raises on drift.
    """
    with open(SPEC_JSON) as f:
        spec = json.load(f)
    lst = spec["configurations"]["list"]
    canon = json.dumps(lst, sort_keys=True, separators=(",", ":"))
    got = hashlib.sha256(canon.encode()).hexdigest()
    want = spec["configurations"]["config_list_canonical_sha256"]
    if got != want:
        raise RuntimeError(f"configuration list drift: {got} != {want}")
    return lst


CONFIGURATIONS = load_configurations()


# ---------------------------------------------------------------------------- environment factory
def make_v2_env(cond: str, seed: int = 0):
    """Build the production two-agent env for one v2 condition.

    cond ∈ {"A","A_nosender","A_scramble"}.  The env is identical across arms except for
    (i) the no-sender suppression (agent 0 impulse withheld) and (ii) the M-observation
    scramble.  All arms use obs_mode="full"; arms differ only in which channel they read.
    """
    suppress = (0,) if cond.endswith("nosender") else None
    scramble = cond.endswith("scramble")
    return OA.make_b51_env("A", seed=int(seed), obs_mode="full",
                           scramble_m_obs=scramble, suppress_agents=suppress,
                           shadow_sender=True, w2=W2)


# ---------------------------------------------------------------------------- snapshot (cached)
_SNAP = None
_SNAP_H = None


def snapshot():
    global _SNAP, _SNAP_H
    if _SNAP is None:
        _SNAP, _SNAP_H = B.build_snapshot()
    return _SNAP, _SNAP_H


# ---------------------------------------------------------------------------- initial conditions
def init_ic0(env, positions):
    """IC-0 (primary): blank substrate.  All fields at the production initial state with no
    pre-existing M.  A/M/D/B=0, structuralResistance S=0.5, resource=100.0 everywhere.

    No snapshot is applied; the sender is the only possible source of a trace.
    """
    env.reset()
    env.pos = [tuple(p) for p in positions]
    env.t = 0
    env.last_records = []
    return env._obs_all()


def init_icS(env, positions, seed: int, ep_key: int = 0):
    """IC-S (secondary, descriptive): frozen B5 snapshot, for continuity with v1/B5.1."""
    snap, _h = snapshot()
    return R.restore_episode_two(env, snap, positions, int(seed), int(ep_key))


# ---------------------------------------------------------------------------- field accessors
def m_field(env) -> np.ndarray:
    return np.array([[env.grid.states[(x, y)].memory for x in range(env.w)]
                     for y in range(env.h)], dtype=np.float64)


def a_field(env) -> np.ndarray:
    return np.array([[env.grid.states[(x, y)].activation for x in range(env.w)]
                     for y in range(env.h)], dtype=np.float64)


def radius_cells(target, radius: int):
    tx, ty = int(target[0]), int(target[1])
    out = []
    for yy in range(ty - radius, ty + radius + 1):
        for xx in range(tx - radius, tx + radius + 1):
            if 0 <= xx < GRID[0] and 0 <= yy < GRID[1]:
                if abs(xx - tx) + abs(yy - ty) <= radius:
                    out.append((xx, yy))
    return out


# ---------------------------------------------------------------------------- dwell-then-rest sender
class DwellThenRestSender:
    """navigate to target (axis-first, as ScriptedSender), HARVEST for ``t_dwell`` steps counted
    from arrival, then REST in place for the remainder of the episode.

    The approach+dwell is delegated to the production ``ScriptedSender`` (bit-identical); only
    the post-dwell action differs (REST instead of HARVEST).
    """

    def __init__(self, target, t_dwell: int):
        self.target = (int(target[0]), int(target[1]))
        self.t_dwell = int(t_dwell)
        self._base = MS.ScriptedSender(self.target)
        self._harvests = 0

    @property
    def harvests(self) -> int:
        return self._harvests

    def act(self, pos) -> int:
        if self._harvests >= self.t_dwell:
            return REST
        a = self._base.act(pos)
        if a == HARVEST:
            self._harvests += 1
        return a


# ---------------------------------------------------------------------------- receiver controllers
def _argmax_block(vals):
    """Index (0..4) of the maximum over a 5-block value list; ties resolve to the lowest
    index (self preferred).  Block order: 0=self, 1=N, 2=S, 3=W, 4=E."""
    best = 0
    for b in (1, 2, 3, 4):
        if vals[b] > vals[best]:
            best = b
    return best


def _axis_first_step(x, y, tx, ty):
    """Axis-first navigation step toward (tx,ty): x first, then y (mirrors ScriptedSender)."""
    if x < tx:
        return MOVE_E
    if x > tx:
        return MOVE_W
    if y < ty:
        return MOVE_S
    return MOVE_N


class ReceiverBase:
    """Deterministic scripted/privileged receiver.  `act(env, obs_receiver) -> action`."""
    name = "base"
    uses_substrate = False

    def act(self, env, obs) -> int:            # pragma: no cover
        raise NotImplementedError


class R0LocalHarvest(ReceiverBase):
    """R0 — ordinary local harvesting; reads ONLY the resource channel of the observation.

    If the agent's own cell holds resource >= RES_MIN (=0.1 == harvest_yield) HARVEST it;
    otherwise relocate to the adjacent cell with the greatest observed resource.  Never reads
    A,M,D,B,S.  This is the strongest purely local strategy (identical to v1 arm A).
    """
    name = "R0_local_baseline"
    uses_substrate = False

    def act(self, env, obs):
        res = [float(obs[i]) for i in RES_OBS]
        if res[0] >= RES_MIN:
            return HARVEST
        return BLOCK_MOVE[_argmax_block(res)]


class R1RestOnTrace(ReceiverBase):
    """R1 — rest-on-trace reader.  Reads ONLY the M channel.

    Ascend the observed spatial M field (move to the adjacent cell holding strictly greater M;
    ties resolve to staying).  The controller **commits** (latches to permanent REST) as soon as
    either (a) no neighbour holds strictly greater M — the agent has reached a local M maximum —
    or (b) an intended move fails to change the agent's cell (a collision blocks entry).  No
    absolute M threshold is imposed.
    """
    name = "R1_rest_on_trace"
    uses_substrate = True

    def __init__(self):
        self._committed = False
        self._pending = False
        self._last_pos = None
        self.committed_at = None

    def act(self, env, obs):
        if self._committed:
            return REST
        cur = (int(env.pos[1][0]), int(env.pos[1][1]))
        if self._pending and cur == self._last_pos:      # blocked -> arrive(best effort)
            self._committed = True
            self.committed_at = int(env.t)
            return REST
        Ms = [float(obs[i]) for i in M_OBS]
        best = _argmax_block(Ms)
        if best == 0:                                    # local M maximum -> rest on the trace
            self._committed = True
            self.committed_at = int(env.t)
            return REST
        self._pending, self._last_pos = True, cur
        return BLOCK_MOVE[best]


class R2Hybrid(ReceiverBase):
    """R2 — hybrid reader.  Reads ONLY the M channel.

    HARVEST in place while the observed M block max < eps (=1e-3); once above, behave as R1.
    Tests whether the trace is detectable from the receiver start.
    """
    name = "R2_hybrid"
    uses_substrate = True

    def __init__(self, eps: float = R2_EPS):
        self.eps = float(eps)
        self._r1 = None

    def act(self, env, obs):
        if self._r1 is None:
            Ms = [float(obs[i]) for i in M_OBS]
            if max(Ms) >= self.eps:
                self._r1 = R1RestOnTrace()
            else:
                return HARVEST
        return self._r1.act(env, obs)


class R3EconomicBound(ReceiverBase):
    """R3 — privileged economic bound.  Reads the raw env state.

    Harvest in place until ``t_ready``, then move to the reachable cell maximising predicted
    0.3·M subject to A < 0.01, and REST.  Perfect timing and target.
    """
    name = "R3_economic_bound"
    uses_substrate = True

    def __init__(self, t_ready: int):
        self.t_ready = int(t_ready)
        self._target = None
        self._committed = False
        self._pending = False
        self._last_pos = None
        self.committed_at = None

    def _choose(self, env):
        best, best_v = (0, 0), -1e18
        for yy in range(env.h):
            for xx in range(env.w):
                st = env.grid.states[(xx, yy)]
                if st.activation < A_LOW:
                    v = RECOVERY_COEF * float(st.memory)
                    if v > best_v:
                        best_v, best = v, (xx, yy)
        return best

    def act(self, env, obs):
        if int(env.t) < self.t_ready:
            return HARVEST
        if self._target is None:
            self._target = self._choose(env)
        if self._committed:
            return REST
        x, y = int(env.pos[1][0]), int(env.pos[1][1])
        tx, ty = self._target
        if (x, y) == (tx, ty) or (self._pending and (x, y) == self._last_pos):
            self._committed = True
            self.committed_at = int(env.t)
            return REST
        self._pending, self._last_pos = True, (x, y)
        return _axis_first_step(x, y, tx, ty)


def make_receiver(arm: str, t_ready: int = None) -> ReceiverBase:
    if arm == "R0":
        return R0LocalHarvest()
    if arm == "R1":
        return R1RestOnTrace()
    if arm == "R2":
        return R2Hybrid()
    if arm == "R3":
        if t_ready is None:
            raise ValueError("R3 requires t_ready")
        return R3EconomicBound(t_ready)
    raise ValueError(f"unknown arm {arm!r}")


# ---------------------------------------------------------------------------- episode runner
def run_v2_episode(cond: str, arm: str, *, target, receiver_start, t_dwell: int,
                   t_ready: int = None, ic: str = "IC-0", seed: int = 0, ep_key: int = 0,
                   steps: int = STEPS, sender_start=CENTER, env=None) -> dict:
    """Run one v2 diagnostic episode with a dwell-then-rest sender and a scripted receiver arm.

    ic ∈ {"IC-0","IC-S"}.  No training; no env/reward change.  Returns raw per-episode records.
    """
    if env is None:
        env = make_v2_env(cond, seed)
    positions = [tuple(sender_start), tuple(receiver_start)]   # [sender(agent0), receiver(agent1)]
    if ic == "IC-0":
        obs = init_ic0(env, positions)
    elif ic == "IC-S":
        obs = init_icS(env, positions, seed, ep_key)
    else:
        raise ValueError(ic)

    sender = DwellThenRestSender(target, t_dwell)
    receiver = make_receiver(arm, t_ready=t_ready)

    # observed-M gradient at the receiver start (max M in the 5-cell block)
    start_block_M = [float(x) for x in np.asarray(obs[1])[list(M_OBS)]]
    observed_M_gradient_at_start = float(max(start_block_M))

    rh = recov = tot = 0.0
    harvest_actions = move_actions = rest_actions = 0
    eligible_steps = 0
    first_gate_open = None
    M_rec = []
    positions_traj = []

    for t in range(steps):
        a_send = sender.act(env.pos[0])
        a_rec = int(receiver.act(env, obs[1]))
        obs, _rews, _dones, _ = env.step([a_send, a_rec])
        r = [x for x in env.last_records if x["agent"] == 1][0]
        rh += float(r["harvest"])
        recov += float(r["recovery"])
        tot += float(r["harvest"]) + float(r["recovery"])
        if a_rec == HARVEST:
            harvest_actions += 1
        elif a_rec in (MOVE_N, MOVE_S, MOVE_E, MOVE_W):
            move_actions += 1
        else:
            rest_actions += 1
        if bool(r["recovery_eligible"]):
            eligible_steps += 1
            if first_gate_open is None:
                first_gate_open = t + 1
        M_rec.append(float(r["M_here"]))
        positions_traj.append([int(env.pos[1][0]), int(env.pos[1][1])])

    mf = m_field(env)
    tx, ty = int(target[0]), int(target[1])
    return {
        "cond": cond, "arm": arm, "ic": ic,
        "target": [tx, ty], "receiver_start": [int(receiver_start[0]), int(receiver_start[1])],
        "sender_start": [int(sender_start[0]), int(sender_start[1])],
        "t_dwell": int(t_dwell), "t_ready": (None if t_ready is None else int(t_ready)),
        "steps": int(steps),
        # primary endpoint
        "R_total": tot,
        # secondary endpoints
        "r_harvest": rh,
        "r_recovery": recov,
        "recovery_eligible_steps": int(eligible_steps),
        "first_gate_open_step": first_gate_open,
        "harvest_actions": int(harvest_actions),
        "move_actions": int(move_actions),
        "rest_actions": int(rest_actions),
        "observed_M_gradient_at_start": observed_M_gradient_at_start,
        "M_at_receiver_mean": float(np.mean(M_rec)) if M_rec else 0.0,
        "M_at_receiver_final": float(M_rec[-1]) if M_rec else 0.0,
        "M_field_sum": float(mf.sum()),
        "M_field_max": float(mf.max()),
        "M_at_target_final": float(mf[ty, tx]),
        "receiver_final_pos": [int(env.pos[1][0]), int(env.pos[1][1])],
        "sender_harvests": int(sender.harvests),
        "final_state_hash": B._env_state_hash(env),
        "final_resource_hash": B._resource_hash(env),
        "positions_traj": positions_traj,
    }


# ---------------------------------------------------------------------------- io
def write_json_atomic(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str, allow_nan=True)
    os.replace(tmp, path)
