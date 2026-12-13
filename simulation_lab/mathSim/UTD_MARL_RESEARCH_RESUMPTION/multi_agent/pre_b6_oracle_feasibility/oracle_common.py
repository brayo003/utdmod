"""
multi_agent/pre_b6_oracle_feasibility/oracle_common.py
======================================================
Pre-B6 Oracle Feasibility Diagnostic — shared foundation.

READ-ONLY w.r.t. every production source: this module **reuses** the registered B5.1 / 2b-D /
production implementations (`b51_obs_adapter.make_b51_env`, `ma_runner.restore_episode_two`,
`ma_sender.ScriptedSender`, `stage2b_b_ppo.build_snapshot`) and adds NOTHING to the environment,
the substrate, the reward, or the RNG streams.  It only defines the diagnostics' own reusable
constants, environment factory, episode runner, and metric extraction.
"""
from __future__ import annotations

import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))          # .../pre_b6_oracle_feasibility
_MA = os.path.dirname(_HERE)                                # .../multi_agent
_B51 = os.path.join(_MA, "b5_1_direct_m")
for _p in (_B51, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import b51_common as C            # noqa: E402  (also installs the remaining sys.path entries)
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
CENTER = C.CENTER                   # (16, 16)  sender/eval target
RECEIVER_START = C.RECEIVER_START   # (16, 20)
EVAL_SEEDS = list(C.EVAL_SEEDS)     # [1100..1105]

OBS_DIM = C.OBS_DIM                 # 32
M_OBS = tuple(C.M_OBS_INDICES)      # (1,7,13,19,25)
RES_OBS = tuple(6 * b + 5 for b in range(5))
POS_OBS = (30, 31)

# block order in the obs: 0=self, 1=N(0,-1), 2=S(0,1), 3=W(-1,0), 4=E(1,0)
BLOCK_DELTA = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))
BLOCK_MOVE = {1: MOVE_N, 2: MOVE_S, 3: MOVE_W, 4: MOVE_E}

# registered receiver-side thresholds (documented in ORACLE_EXPERIMENT_SPEC.md)
RES_MIN = 0.1            # a cell "sustains" a full harvest iff resource >= harvest_yield (0.1)
FULL_INFO_GAMMA = 5.0    # weight on the W2 regeneration proxy in the full-information score
YIELD_CAP = 0.1          # = production harvest_yield; caps the immediate-yield term of the score

OUT_DIR = _HERE


# ---------------------------------------------------------------------------- environment factory
def make_oracle_env(cond: str, seed: int):
    """Build the production two-agent env for one diagnostic condition.

    cond ∈ {"A","B","C","D","B_nosender","C_nosender","B_scramble"}.
    The environment is *identical* across arms except for (i) the no-sender suppression
    (Arm E semantics) and (ii) the M-observation scramble (Arm F).  All arms use obs_mode="full"
    so the ONLY difference is what each controller chooses to read.
    """
    suppress = (0,) if cond.endswith("nosender") else None      # sender = agent 0
    scramble = cond.endswith("scramble")
    return OA.make_b51_env("A", seed=int(seed), obs_mode="full",
                           scramble_m_obs=scramble, suppress_agents=suppress,
                           shadow_sender=True, w2=W2)


# ---------------------------------------------------------------------------- snapshot (cached)
_SNAP = None
_SNAP_H = None


def snapshot():
    """Frozen production initial condition (built once, re-used by every episode)."""
    global _SNAP, _SNAP_H
    if _SNAP is None:
        _SNAP, _SNAP_H = B.build_snapshot()
    return _SNAP, _SNAP_H


# ---------------------------------------------------------------------------- field accessors
def m_field(env) -> np.ndarray:
    return np.array([[env.grid.states[(x, y)].memory for x in range(env.w)]
                     for y in range(env.h)], dtype=np.float64)


def a_field(env) -> np.ndarray:
    return np.array([[env.grid.states[(x, y)].activation for x in range(env.w)]
                     for y in range(env.h)], dtype=np.float64)


def moran_i(field: np.ndarray) -> float:
    """Moran's I of a 2-D field under 4-neighbour (rook) adjacency.  NaN if no variance."""
    f = np.asarray(field, dtype=np.float64)
    z = f - f.mean()
    denom = float((z * z).sum())
    if denom <= 0.0:
        return float("nan")
    h, w = f.shape
    num = 0.0
    cnt = 0
    for y in range(h):
        for x in range(w):
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h:
                    num += z[y, x] * z[ny, nx]
                    cnt += 1
    W = (h * w) / cnt if cnt else 1.0
    return float(W * num / denom)


def regen_proxy(env, x, y) -> float:
    """W2 regeneration-rate proxy at a cell: (1 + kappa_regen * g(M)) / (1 + A + D)."""
    st = env.grid.states[(x, y)]
    g = st.memory / (st.memory + W2["M_ref"])
    return (1.0 + W2["kappa_regen"] * g) / (1.0 + st.activation + st.fieldDepth)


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


def _global_argmax(env, score_fn):
    """Scan order y (outer), x (inner); returns the (x,y) maximising score_fn(x,y)."""
    best, best_v = (0, 0), -1e18
    for yy in range(env.h):
        for xx in range(env.w):
            v = float(score_fn(xx, yy))
            if v > best_v:
                best_v, best = v, (xx, yy)
    return best


class ReceiverBase:
    """Deterministic scripted/privileged receiver.  `act(env, obs_receiver) -> action`."""
    name = "base"
    uses_substrate = False

    def act(self, env, obs) -> int:            # pragma: no cover
        raise NotImplementedError


class LocalHarvestBaseline(ReceiverBase):
    """Arm A — ordinary local harvesting; reads ONLY the resource channel of the observation.

    Rule: if the agent's own cell holds resource >= RES_MIN (=0.1 == harvest_yield) HARVEST it
    (exploiting the local cell sustains a full-yield harvest for the whole horizon because
    regeneration holds the cell above the yield cap); otherwise relocate to the adjacent cell
    with the greatest observed resource.  Never reads A,M,D,B,S.  This is the strongest purely
    local strategy: it captures the full local harvest without spending steps on movement it
    cannot justify with substrate information.
    """
    name = "A_local_harvest"
    uses_substrate = False

    def act(self, env, obs):
        res = [float(obs[i]) for i in RES_OBS]
        if res[0] >= RES_MIN:
            return HARVEST
        return BLOCK_MOVE[_argmax_block(res)]


class MFollowingOracle(ReceiverBase):
    """Arm B — M-gradient ascent with a commit latch.  Reads ONLY the M channel.

    Rule: ascend the observed spatial M field (move to the adjacent cell holding strictly
    greater M; ties resolve to staying).  The controller **commits** (latches to permanent
    HARVEST) as soon as either (a) no neighbour holds strictly greater M — the agent has
    reached a local M maximum, i.e. the trace — or (b) an intended move fails to change the
    agent's cell (a collision blocks entry — e.g. the scripted sender occupies the M peak).
    The latch prevents the well-known gradient-treadmill/oscillation artefact in which a
    moving reward landscape would otherwise keep re-triggering the "improve" rule and starve
    the agent of harvest.  No absolute M threshold is imposed, so the rule does NOT presuppose
    that the largest M value is the right target; it ascends whatever spatial M structure is
    present and exploits its peak.
    """
    name = "B_m_following"
    uses_substrate = True

    def __init__(self):
        self._committed = False
        self._pending = False
        self._last_pos = None

    def act(self, env, obs):
        if self._committed:
            return HARVEST
        cur = (int(env.pos[1][0]), int(env.pos[1][1]))
        if self._pending and cur == self._last_pos:      # blocked -> arrive(best effort)
            self._committed = True
            return HARVEST
        Ms = [float(obs[i]) for i in M_OBS]
        best = _argmax_block(Ms)
        if best == 0:                                    # local M maximum -> exploit the trace
            self._committed = True
            return HARVEST
        self._pending, self._last_pos = True, cur
        return BLOCK_MOVE[best]


class _PlanThenCamp(ReceiverBase):
    """Shared navigation core: choose ONE target cell at t=0, navigate axis-first, then camp.

    Committing to a single target (rather than re-deciding every step) is what makes the
    privileged oracles a genuine *upper bound*: a near-optimal planner facing a slowly drifting
    reward landscape does not oscillate between cells.  The vessel-level exception is a failed
    move (collision): the agent then camps on the best cell it could actually reach.
    """

    def __init__(self):
        self._target = None
        self._camped = False
        self._pending = False
        self._last_pos = None

    def _choose_target(self, env, obs):                  # pragma: no cover
        raise NotImplementedError

    def act(self, env, obs):
        x, y = int(env.pos[1][0]), int(env.pos[1][1])
        if self._target is None:
            self._target = tuple(self._choose_target(env, obs))
        if self._camped:
            return HARVEST
        tx, ty = self._target
        if (x, y) == (tx, ty) or (self._pending and (x, y) == self._last_pos):
            self._camped = True
            return HARVEST
        self._pending, self._last_pos = True, (x, y)
        return _axis_first_step(x, y, tx, ty)


class FullInfoOracle(_PlanThenCamp):
    """Arm C — privileged full-information oracle (approximate productive upper bound).

    Reads A, M, D, B, S AND the raw resource field.  At t=0 it selects the single grid cell
    maximising the sustainable-harvest score
        score = min(resource, YIELD_CAP) + FULL_INFO_GAMMA * regen_proxy(A, M, D)
    where `regen_proxy = (1 + kappa_regen*g(M)) / (1 + A + D)` mirrors the W2 succession-
    fertility regeneration rate (g(M) = M/(M+M_ref)).  The immediate-yield term is capped at
    the production harvest yield, so the score measures a cell's *productive* value (can it
    sustain a full harvest and how fast does it refill) rather than its raw standing stock.
    It then navigates there and camps.  Cannot change the environment or reward.
    """
    name = "C_full_info"
    uses_substrate = True

    def _choose_target(self, env, obs):
        return _global_argmax(
            env, lambda xx, yy: min(float(env.resource[yy, xx]), YIELD_CAP)
            + FULL_INFO_GAMMA * regen_proxy(env, xx, yy))


class ResourceOnlyOracle(_PlanThenCamp):
    """Arm D — privileged resource-only oracle.  Raw resource field only; no substrate fields.

    At t=0 it selects the single grid cell with the greatest standing resource, navigates there
    and camps.  Isolates the value of superior resource selection from any substrate-information
    value (Outcome-3 control).
    """
    name = "D_resource_only"
    uses_substrate = False

    def _choose_target(self, env, obs):
        return _global_argmax(env, lambda xx, yy: float(env.resource[yy, xx]))


_RECEIVERS = {
    "A": LocalHarvestBaseline,
    "B": MFollowingOracle,
    "C": FullInfoOracle,
    "D": ResourceOnlyOracle,
}


def make_receiver(arm: str) -> ReceiverBase:
    return _RECEIVERS[arm]()


# ---------------------------------------------------------------------------- episode runner
def run_oracle_episode(cond: str, receiver_arm: str, seed: int, *,
                       steps: int = STEPS, ep_key: int = 0,
                       target=CENTER, start=RECEIVER_START) -> dict:
    """Run one diagnostic episode with a scripted production sender and an oracle receiver.

    Returns raw per-episode records.  No training; no env/reward change.
    """
    snap, snap_h = snapshot()
    env = make_oracle_env(cond, seed)
    positions = [tuple(target), tuple(start)]      # [sender(agent0), receiver(agent1)]
    obs = R.restore_episode_two(env, snap, positions, int(seed), int(ep_key))
    ctl = MS.ScriptedSender(tuple(target))
    receiver = make_receiver(receiver_arm)

    rh = recov = tot = yld = 0.0
    harvest_actions = move_actions = rest_actions = 0
    successful_harvests = 0
    eligible_steps = 0
    followed_M = 0
    M_receiver, M_neigh, A_rec, D_rec = [], [], [], []
    positions_traj = []

    for t in range(steps):
        a_send = ctl.act(env.pos[0])
        a_rec = int(receiver.act(env, obs[1]))
        obs, _rews, _dones, _ = env.step([a_send, a_rec])
        r = [x for x in env.last_records if x["agent"] == 1][0]
        rh += float(r["harvest"])
        recov += float(r["recovery"])
        tot += float(r["total"])
        yld += float(r["yield"])
        if a_rec == HARVEST:
            harvest_actions += 1
            if float(r["yield"]) > 0.0:
                successful_harvests += 1
        elif a_rec in (MOVE_N, MOVE_S, MOVE_E, MOVE_W):
            move_actions += 1
            if receiver_arm == "B":
                followed_M += 1
        else:
            rest_actions += 1
        eligible_steps += int(r["recovery_eligible"])
        x, y = env.pos[1]
        M_receiver.append(float(r["M_here"]))
        A_rec.append(float(r["A_here"]))
        D_rec.append(float(env.grid.states[(x, y)].fieldDepth))
        nb = [float(env.grid.states[(x + dx, y + dy)].memory)
              for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0))
              if 0 <= x + dx < env.w and 0 <= y + dy < env.h]
        M_neigh.append(float(np.mean(nb)) if nb else 0.0)
        positions_traj.append([int(x), int(y)])

    # ---- terminal substrate state (P1 evidence) --------------------------------
    mf = m_field(env)
    residual = env.sender_residual_m()          # shared M minus sender-only shadow M
    tx, ty = int(target[0]), int(target[1])
    rec = {
        "cond": cond,
        "receiver_arm": receiver_arm,
        "seed": int(seed),
        "ep_key": int(ep_key),
        "steps": int(steps),
        "target": [tx, ty],
        "start": [int(start[0]), int(start[1])],
        "snapshot_hash": snap_h,
        # primary endpoint
        "R2_harvest": rh,
        # secondary endpoints
        "recovery_reward": recov,
        "total_reward": tot,
        "yield_sum": yld,
        "harvest_fraction": harvest_actions / float(steps),
        "harvest_actions": int(harvest_actions),
        "successful_harvests": int(successful_harvests),
        "move_fraction": move_actions / float(steps),
        "move_actions": int(move_actions),
        "rest_actions": int(rest_actions),
        "recovery_eligible_steps": int(eligible_steps),
        "time_following_M": int(followed_M),
        "time_harvesting": int(harvest_actions),
        "M_at_receiver_mean": float(np.mean(M_receiver)) if M_receiver else 0.0,
        "M_at_receiver_final": float(M_receiver[-1]) if M_receiver else 0.0,
        "M_at_neighbours_mean": float(np.mean(M_neigh)) if M_neigh else 0.0,
        "A_at_receiver_mean": float(np.mean(A_rec)) if A_rec else 0.0,
        "D_at_receiver_mean": float(np.mean(D_rec)) if D_rec else 0.0,
        "M_field_sum": float(mf.sum()),
        "M_field_max": float(mf.max()),
        "moran_I_M_final": moran_i(mf),
        "M_at_target_final": float(mf[ty, tx]),
        "sender_residual_M_sum": float(residual.sum()) if residual is not None else None,
        "sender_created_M_sum": (float(mf.sum() - residual.sum())
                                 if residual is not None else None),
        "final_state_hash": B._env_state_hash(env),
        "final_resource_hash": B._resource_hash(env),
        "receiver_final_pos": [int(env.pos[1][0]), int(env.pos[1][1])],
        "positions_traj": positions_traj,
    }
    return rec


# ---------------------------------------------------------------------------- io
def write_json_atomic(path: str, obj) -> None:
    import json
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str, allow_nan=True)
    os.replace(tmp, path)
