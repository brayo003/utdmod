"""
multi_agent/ma_sender.py
========================
Stage B, deliverable **B4→B5 bridge**: a **scripted sender** and a scripted-sender /
policy-receiver rollout driver for the multi-agent transfer test.

WHY THIS EXISTS
---------------
Stage B4 established (frozen-policy evaluation, `STAGE_B4_REVIEW.md` §4) that the reused
Gate-2 policy head is **5-action** (`ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]`);
HARVEST is structurally excluded, so the frozen policy **cannot deposit** to the substrate
and therefore **cannot act as a sender**.  B5 resolves this by using a **scripted sender**:
a deterministic controller that navigates to a designated opportunity cell and HARVESTs
(depositing impulse -> M) while the receiver is governed by a policy (frozen or otherwise).

This keeps every frozen artifact intact and isolates the *information-transfer* mechanism
from the additional uncertainty of retraining a 6-action sender head (a separate, later
objective).

WHAT THE SCRIPTED SENDER ESTABLISHES / DOES NOT ESTABLISH
---------------------------------------------------------
* ESTABLISHES: given a deposit exists, whether a receiver exploits it; the
  `substrate modification -> cross-agent reception -> behavioural response` links.
* DOES NOT ESTABLISH: that a *learned* agent acquires sender behaviour (needs a 6-action
  head; deferred).

READ-ONLY w.r.t. every frozen source.  Imports (never edits) `ma_runner`, `ma_env`,
`stage2b_b_ppo`, `faithful_marl_env`, `ppo_architecture`.
"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))
_RES = os.path.dirname(_HERE)
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")
_DIAG = os.path.join(_RES, "diagnostics")

for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _DIAG, _HERE, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from faithful_marl_env import (  # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)
import ma_runner as R  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402

STEPS = F.STEPS
ACT_MAP = F.ACT_MAP                       # 5-action index -> env action (HARVEST excluded)
GATE2_RUNS = os.path.join(_DIAG, "stage2b_d_gate2_runs")


# ============================================================================
# scripted sender
# ============================================================================
class ScriptedSender:
    """Deterministic navigate-to-target-then-HARVEST controller.

    Movement is axis-first (x, then y) with a fixed orientation, so the trajectory is
    fully reproducible.  Once on ``target`` every emitted action is HARVEST, giving a
    sustained impulse train that builds a localised substrate (M) trace at the
    opportunity cell (and, through the frozen diffusion, its neighbourhood).

    ``target`` is the designated opportunity cell; the sender is agnostic to it.
    """

    def __init__(self, target: Sequence[int]):
        self.target = (int(target[0]), int(target[1]))

    def act(self, pos: Sequence[int]) -> int:
        x, y = int(pos[0]), int(pos[1])
        tx, ty = self.target
        if x == tx and y == ty:
            return HARVEST                       # dwell + deposit
        if x < tx:
            return MOVE_E
        if x > tx:
            return MOVE_W
        if y < ty:
            return MOVE_S
        return MOVE_N                            # y > ty -> decrease y

    def time_to_arrive(self, start: Sequence[int]) -> int:
        return abs(int(start[0]) - self.target[0]) + abs(int(start[1]) - self.target[1])


# ============================================================================
# frozen-receiver loader
# ============================================================================
def find_gate2_ckpt() -> Optional[str]:
    """First available Gate-2 checkpoint (`armA_seed0/latest.ckpt.pt`), or None."""
    if not os.path.isdir(GATE2_RUNS):
        return None
    for d in sorted(os.listdir(GATE2_RUNS)):
        p = os.path.join(GATE2_RUNS, d, "latest.ckpt.pt")
        if os.path.exists(p):
            return p
    return None


def load_frozen_receiver(policy_seed: int = 0,
                         ckpt_path: Optional[str] = None) -> Tuple[object, List[int], dict]:
    """Build a 5-action policy and load the frozen Gate-2 actor weights (receiver role).

    Returns ``(policy, action_map, meta)`` where ``action_map = ACT_MAP`` maps the 5-action
    head index onto the env action space (HARVEST unreachable at the source).
    """
    path = ckpt_path or find_gate2_ckpt()
    if path is None or not os.path.exists(path):
        raise FileNotFoundError("no Gate-2 checkpoint found for the frozen receiver")
    raw = torch.load(path, map_location="cpu", weights_only=False)
    actor_sd = raw["agents"][0]["actor"]
    policy = F.make_policy(policy_seed)
    policy.actor.load_state_dict(actor_sd, strict=True)
    meta = {"checkpoint_path": path, "schema_version": raw.get("schema_version"),
            "identity": raw.get("identity"), "n_actions": 5}
    return policy, list(ACT_MAP), meta


# ============================================================================
# six-action receiver (correction scaffold; design-only, protocol P-C)
# ============================================================================
SIX_ACTION_RECEIVER_ID = "ma_six_action_receiver_v1"


def make_six_action_receiver(policy_seed: int = 0) -> Tuple[object, dict]:
    """Build a SEPARATELY IDENTIFIED six-action receiver head (HARVEST reachable).

    This is the receiver-capability correction scaffold (audit
    `MULTI_AGENT_RECEIVER_CAPABILITY_AUDIT.md` §4, protocol **P-C**).  It:

    * does **not** modify, re-save, or overwrite the frozen Gate-2 checkpoint;
    * returns an **untrained** 6-action policy — the production protocol
      (initialisation / training) is registered separately and is **not** executed here;
    * carries its **own identity** so it is never treated as equivalent to the frozen receiver.

    Wire it into ``run_episode_scripted`` with ``receiver_action_map=None`` so the native
    six-action index (incl. ``HARVEST=0``) maps directly onto the env action space.
    """
    policy = R.make_shared_policy(policy_seed, n_actions=6)
    meta = {
        "identity": SIX_ACTION_RECEIVER_ID,
        "n_actions": 6,
        "provenance": "untrained 6-action head (P-C wiring scaffold)",
        "trained": False,
        "treats_frozen_as_equivalent": False,
    }
    return policy, meta


def receiver_harvest_reachability(env, snap, sender_pos, receiver_pos, seed: int, ep_key: int,
                                  steps: int = 20) -> dict:
    """Deterministic mechanism check: the env APPLIES a receiver-issued HARVEST.

    Drives agent 1 (receiver) with HARVEST directly (sender REST); confirms the frozen env
    records the action and yields resource.  Establishes that a six-action receiver
    (``receiver_action_map=None``) can reach the HARVEST action — i.e. the resource-acquisition
    link (R2) is **not** structurally blocked.  No policy is trained.
    """
    R.restore_episode_two(env, snap, [tuple(sender_pos), tuple(receiver_pos)], seed, ep_key)
    applied, yield_sum = 0, 0.0
    for _ in range(steps):
        _obs, _r, _d, _ = env.step([REST, HARVEST])
        rec = [x for x in env.last_records if x["agent"] == 1][0]
        if int(rec["action"]) == HARVEST:
            applied += 1
            yield_sum += float(rec["yield"])
    return {"steps": int(steps), "harvest_applied_steps": int(applied),
            "receiver_yield_sum": float(yield_sum), "reachable": bool(applied > 0)}


# ============================================================================
# P-B: transfer-and-extend receiver initialization (frozen checkpoint UNTOUCHED)
# ============================================================================
PB_RECEIVER_ID = "ma_six_action_receiver_pb_v1"
PB_INIT_BASE = 400000


def make_pb_receiver(policy_seed: int = 0, init_seed: int = 0) -> Tuple[object, dict]:
    """P-B **transfer-and-extend** six-action receiver (frozen checkpoint UNTOUCHED).

    Copies the frozen 5-action actor's feature extractor EXACTLY and copies its five action
    rows into a native 6-action head at the **env-action** index (``ACT_MAP[i]``): a native head
    indexes env actions directly, whereas the frozen head was remapped through ``ACT_MAP`` — so
    the frozen row ``i`` (frozen action ``ACT_MAP[i]``) lands at native row ``ACT_MAP[i]``.
    The inserted ``HARVEST`` row (env index 0) is **independently initialised** from a dedicated
    RNG stream (``PB_INIT_BASE + init_seed``) using the architecture's own distribution
    (xavier-uniform, ReLU gain); its bias is zeroed, matching ``PPODiscreteActor._initialize_weights``.

    **This function does not train.** The documented learning protocol (preregistration §D5-7) is
    a **separately authorized** step; until it runs, the returned policy is **not** an
    exploitation-capable receiver.
    """
    frozen_policy, _amap, fmeta = load_frozen_receiver(policy_seed=policy_seed)
    frozen_actor = frozen_policy.actor
    policy = R.make_shared_policy(policy_seed, n_actions=6)
    new_actor = policy.actor

    fw = frozen_actor.action_head.weight.detach().clone()      # [5, 64]
    fb = frozen_actor.action_head.bias.detach().clone()        # [5]
    with torch.no_grad():
        new_actor.feature_extractor.load_state_dict(
            frozen_actor.feature_extractor.state_dict(), strict=True)
        for i in range(len(ACT_MAP)):
            j = int(ACT_MAP[i])                                # env-action index in the 6-head
            new_actor.action_head.weight[j].copy_(fw[i])
            new_actor.action_head.bias[j].copy_(fb[i])
        fan_in = int(new_actor.action_head.weight.shape[1])
        gain = float(torch.nn.init.calculate_gain("relu"))
        bound = gain * (6.0 / (fan_in + 1)) ** 0.5
        g = torch.Generator().manual_seed(PB_INIT_BASE + int(init_seed))
        row = torch.empty(1, fan_in).uniform_(-bound, bound, generator=g)
        new_actor.action_head.weight[HARVEST].copy_(row[0])
        new_actor.action_head.bias[HARVEST].zero_()

    meta = {
        "identity": PB_RECEIVER_ID,
        "n_actions": 6,
        "provenance": ("P-B transfer+extend: frozen feature extractor + nav rows copied at "
                       "env-action indices; HARVEST row independently initialised"),
        "trained": False,
        "frozen_checkpoint": fmeta.get("checkpoint_path"),
        "frozen_identity": fmeta.get("identity"),
        "row_map": {str(i): int(ACT_MAP[i]) for i in range(len(ACT_MAP))},
        "harvest_row_index": int(HARVEST),
        "init_stream_seed": PB_INIT_BASE + int(init_seed),
        "treats_frozen_as_equivalent": False,
    }
    return policy, meta


# ============================================================================
# scripted-sender + policy-receiver rollout driver
# ============================================================================
def run_episode_scripted(env, receiver_policy, snap, start_sender, start_receiver,
                         target, seed: int, ep_key: int, mode: str = "eval",
                         swap: bool = False, delay_steps: int = 0, steps: int = STEPS,
                         receiver_action_map: Optional[Sequence[int]] = None):
    """One rollout: sender is SCRIPTED, receiver is governed by ``receiver_policy``.

    ``receiver_action_map`` maps the receiver head index to the env action; pass
    ``ACT_MAP`` for the frozen 5-action receiver (HARVEST unreachable), or ``None`` for a
    native 6-action head.  Mirrors ``ma_runner.run_episode_two_agent``'s return contract so
    the same metrics plumbing applies.
    """
    sender, receiver = R.assign_roles(swap)
    positions = [None, None]
    positions[sender] = tuple(start_sender)
    positions[receiver] = tuple(start_receiver)
    obs = R.restore_episode_two(env, snap, positions, seed, ep_key)
    init_hash = F._env_state_hash(env)
    ctl = ScriptedSender(target)

    rec = [0.0, 0.0]
    elig = [0, 0]
    a_counts = [np.zeros(6, dtype=np.int64), np.zeros(6, dtype=np.int64)]
    sender_harvests = 0
    sender_arrive = None

    for t in range(steps):
        a_send = ctl.act(env.pos[sender])
        if a_send == HARVEST:
            sender_harvests += 1
            if sender_arrive is None:
                sender_arrive = t + 1
        with torch.no_grad():
            logits = receiver_policy.actor(obs[receiver])
            if mode == "train":
                a_rec_raw, _logp = receiver_policy.select_action(obs[receiver])
            else:
                a_rec_raw = int(torch.argmax(logits).item())
        a_rec = int(a_rec_raw if receiver_action_map is None else receiver_action_map[a_rec_raw])
        if delay_steps and t < delay_steps:
            a_rec = REST

        act = [None, None]
        act[sender] = a_send
        act[receiver] = a_rec
        obs, _rews, _dones, _ = env.step(act)

        for i, a in enumerate(act):
            a_counts[i][a] += 1
            m = R._agent_episode_metrics(env, i)
            rec[i] += m["recovery"]
            elig[i] += m["eligible"]

    return {
        "sender": int(sender), "receiver": int(receiver), "swap": bool(swap),
        "target": [int(target[0]), int(target[1])],
        "delay_steps": int(delay_steps), "steps": int(steps),
        "sender_harvests": int(sender_harvests),
        "sender_time_to_arrive": sender_arrive,
        "receiver_recovery": rec[receiver], "sender_recovery": rec[sender],
        "receiver_action_counts": a_counts[receiver].tolist(),
        "sender_action_counts": a_counts[sender].tolist(),
        "initial_hash": init_hash,
        "final_state_hash": F._env_state_hash(env),
        "final_resource_hash": F._resource_hash(env),
    }


# ============================================================================
# deposit probe (mechanism check, no policy)
# ============================================================================
def deposit_probe(env, snap, seed: int, ep_key: int, target: Sequence[int],
                  receiver_pos: Sequence[int], steps: int = 120,
                  sender_active: bool = True) -> dict:
    """Run the scripted sender against an idle receiver; return M-field statistics.

    ``sender_active=False`` pins the sender to REST for a matched no-deposit control.
    """
    obs = R.restore_episode_two(env, snap, [tuple(target), tuple(receiver_pos)], seed, ep_key)
    ctl = ScriptedSender(target)
    tx, ty = int(target[0]), int(target[1])
    m0 = np.array(env.real_M_field(), dtype=np.float64, copy=True)
    for _ in range(steps):
        a_send = ctl.act(env.pos[0]) if sender_active else REST
        obs, _r, _d, _ = env.step([a_send, REST])
    m1 = env.real_M_field()
    return {
        "steps": int(steps), "sender_active": bool(sender_active),
        "M_target_before": float(m0[ty, tx]), "M_target_after": float(m1[ty, tx]),
        "dM_target": float(m1[ty, tx] - m0[ty, tx]),
        "dM_control_cell": float(m1[2, 2] - m0[2, 2]),
        "M_field_sum": float(m1.sum()),
        "final_state_hash": F._env_state_hash(env),
        "receiver_obs": obs[1].copy(),
    }
