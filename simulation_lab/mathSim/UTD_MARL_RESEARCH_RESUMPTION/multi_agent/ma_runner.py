"""
multi_agent/ma_runner.py
========================
Stage B, deliverable **B2**: shared-policy two-agent rollout driver.

Scope (see diagnostics/MULTI_AGENT_DESIGN.md §11–§12)
-----------------------------------------------------
* ONE `PPOAgent` (shared actor/critic) controls BOTH agents (parameter sharing).
* Sender / receiver **role assignment** with role reversal.
* Matched starts across arms; optional receiver delay (for the Test-3 persistence probe).
* The single-agent rollout path is kept so `ma_verify.py` (B3) can prove the driver
  reproduces the registered Gate-2 trajectory *bit-for-bit* (no update-ordering regression).

READ-ONLY w.r.t. every frozen source.  This module imports (never edits)
`stage2b_b_ppo.py`, `faithful_marl_env.py`, `phase8_stage3_env.py`, `accel...`, and `ppo_architecture.py`.
All configuration constants are pulled from the frozen harness so they cannot drift.
"""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))
_RES = os.path.dirname(_HERE)                                   # UTD_MARL_RESEARCH_RESUMPTION
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")
_DIAG = os.path.join(_RES, "diagnostics")

# most-general-last so `_CAL` wins resolution for the shared frozen modules.
for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _DIAG, _HERE, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import torch  # noqa: E402

from stagec_backend import activate, limit_threads  # noqa: E402
from faithful_marl_env import (  # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from accelerated_substrate import AccelGrid  # noqa: E402
from ppo_architecture import PPOAgent, PPODiscreteActor, PPOCritic, RolloutBuffer  # noqa: E402
from ma_env import MATwoAgentEnv, make_ma_env, ARM_SPECS, N_ACTIONS, OBS_DIM  # noqa: E402

# Frozen harness: config + env-agnostic episode/restore helpers (read-only import).
import stage2b_b_ppo as _frozen  # noqa: E402

# ---------------------------------------------------------------------------- frozen config
GRID = _frozen.GRID
STEP_IMPULSE = _frozen.IMPULSE
YIELD = _frozen.YIELD
REGEN = _frozen.REGEN
CENTER = _frozen.CENTER
PATCH = _frozen.PATCH
FARM_DWELL = _frozen.FARM_DWELL
COOLDOWN = _frozen.COOLDOWN
TRAIN_STARTS = _frozen.TRAIN_STARTS
EVAL_IDX = _frozen.EVAL_IDX
EVAL_STARTS = _frozen.EVAL_STARTS
ARM_CELLS = _frozen.ARM_CELLS
ACT_MAP = _frozen.ACT_MAP
MOVE_DELTA = _frozen.MOVE_DELTA
STEPS = _frozen.STEPS
PPO_KW = _frozen.PPO_KW
A_LOW = _frozen.A_LOW
M_REC = _frozen.M_REC
RECOVERY_COEF = _frozen.RECOVERY_COEF
FARMER = _frozen.FARMER
POLICY_INIT_BASE = _frozen.POLICY_INIT_BASE
ACTION_BASE = _frozen.ACTION_BASE
SHAM_BASE = _frozen.SHAM_BASE
NP_BASE = _frozen.NP_BASE

# env-agnostic frozen helpers (reused so the runner and Gate-2 harness agree exactly)
build_snapshot = _frozen.build_snapshot
restore_episode = _frozen.restore_episode
make_kind_env = _frozen.make_kind_env
sha_module = _frozen._sha_module
env_state_hash = _frozen._env_state_hash
resource_hash = _frozen._resource_hash


# ---------------------------------------------------------------------------- runtime
def configure_runtime() -> dict:
    """Activate the adopted accelerated backend and pin threads (matches the frozen harness)."""
    rec = activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)
    return rec


# ---------------------------------------------------------------------------- policies / roles
def make_shared_policy(seed: int, n_actions: int = N_ACTIONS) -> PPOAgent:
    """One actor/critic shared by both agents.

    Multi-agent agents must be able to HARVEST (that is how they write to the substrate),
    so the default action head has `n_actions = 6`.  `n_actions = 5` reproduces the frozen
    Gate-2 head (HARVEST structurally excluded) and is used by the B3 fidelity path.
    """
    torch.manual_seed(POLICY_INIT_BASE + int(seed))
    actor = PPODiscreteActor(observation_dim=OBS_DIM, hidden_dim=64, n_actions=n_actions)
    critic = PPOCritic(observation_dim=OBS_DIM, hidden_dim=64)
    return PPOAgent(actor_critic=(actor, critic), **PPO_KW)


def assign_roles(swap: bool = False) -> Tuple[int, int]:
    """Return (sender_idx, receiver_idx).  Default: agent 0 sends, agent 1 receives."""
    return (1, 0) if swap else (0, 1)


def make_role_env(arm: str, seed: int = 0, swap: bool = False, shadow_sender: bool = False,
                  **kwargs) -> MATwoAgentEnv:
    """Build the two-agent env for `arm`, withholding the *actual sender's* impulse for Arm D."""
    sender, _receiver = assign_roles(swap)
    suppress = (sender,) if arm == "D" else None
    return make_ma_env(arm, seed=seed, shadow_sender=shadow_sender,
                       suppress_agents=suppress, **kwargs)


# ---------------------------------------------------------------------------- restore (two agents)
def restore_episode_two(env, snap, positions: Sequence[Tuple[int, int]],
                        seed: int, ep_key: int):
    """Restore a snapshot and place the two agents; re-seed torch exactly as Gate 2 does."""
    env.reset()
    env.grid = AccelGrid.from_states(
        env.grid.coords, env.grid.p,
        {p: st.copy() for p, st in snap["states"].items()})
    env.resource = snap["resource"].copy()
    env.pos = [tuple(p) for p in positions]
    env.t = 0
    env.last_records = []
    torch.manual_seed(ACTION_BASE + 10_000 * int(seed) + int(ep_key))
    return env._obs_all()


# ---------------------------------------------------------------------------- single-agent path (fidelity)
def run_episode_single_agent(env, policy, snap, start, seed, ep_key, mode,
                             steps: int = STEPS):
    """Agent 0 pinned to REST, agent 1 governed by a 5-action policy.

    This reproduces the registered Gate-2 single-agent trajectory and exists so the B3
    gate can assert driver==reference on the SAME env / SAME RNG bases.  (Agent 0's REST
    contributes no impulse, so the shared substrate is driven by agent 1 alone.)
    """
    obs = restore_episode(env, snap, start, seed, ep_key)
    init_hash = env_state_hash(env)
    buf = (RolloutBuffer(OBS_DIM, 5, steps, gamma=PPO_KW["gamma"], lam=PPO_KW["lam"],
                         estimator="gae") if mode == "train" else None)

    rec = 0.0
    elig = 0
    patch_steps = 0
    disc = None
    a_counts = np.zeros(5, dtype=np.int64)
    ent_sum = 0.0
    ent_n = 0
    harvest_used = 0

    for t in range(steps):
        with torch.no_grad():
            logits = policy.actor(obs[1])
            ent = float(torch.distributions.Categorical(logits=logits).entropy())
            if mode == "train":
                a5, logp = policy.select_action(obs[1])
                val = float(policy.critic(obs[1]).reshape(-1)[0].item())
            else:
                a5 = int(torch.argmax(logits).item())
                logp = 0.0
                val = 0.0
        prev = obs
        env_act = [REST, ACT_MAP[a5]]
        if env_act[0] == HARVEST or env_act[1] == HARVEST:
            harvest_used += 1
        obs, rews, dones, _ = env.step(env_act)
        a_counts[a5] += 1
        ent_sum += ent
        ent_n += 1

        rec1 = [r for r in env.last_records if r["agent"] == 1][0]
        rec += float(rec1["recovery"])
        elig += int(rec1["recovery_eligible"])
        pos = env.pos[1]
        if pos in ARM_CELLS:
            patch_steps += 1
            if disc is None:
                disc = t + 1

        if buf is not None:
            buf.add(prev[1], a5, logp, float(rews[1]), val,
                    done=False, truncated=bool(dones[1]), agent_id=1, episode_id=ep_key)

    out = {
        "start": [int(start[0]), int(start[1])],
        "steps": steps,
        "recovery": rec,
        "eligible_steps": int(elig),
        "steps_on_patch": int(patch_steps),
        "occupancy_ratio": (float(elig) / patch_steps) if patch_steps > 0 else 0.0,
        "discovered": disc is not None,
        "time_to_discovery": disc,
        "action_counts": a_counts.tolist(),
        "entropy_mean": (ent_sum / ent_n) if ent_n else 0.0,
        "harvest_used": int(harvest_used),
        "initial_hash": init_hash,
        "final_state_hash": env_state_hash(env),
        "final_resource_hash": resource_hash(env),
    }
    return out, buf


# ---------------------------------------------------------------------------- two-agent path
def _agent_episode_metrics(env, agent_idx: int) -> Dict[str, float]:
    """Per-agent metrics from the most recent env step (reward decomposition side channel)."""
    rec = [r for r in env.last_records if r["agent"] == agent_idx][0]
    return {"recovery": float(rec["recovery"]), "eligible": int(rec["recovery_eligible"])}


def run_episode_two_agent(env, policy, snap, start_sender, start_receiver, seed, ep_key,
                          mode, swap: bool = False, delay_steps: int = 0,
                          steps: int = STEPS, n_actions: int = N_ACTIONS):
    """Shared-policy two-agent rollout.

    * Both agents act from the SAME actor (6-action head incl. HARVEST).
    * `delay_steps > 0` pins the *receiver* to REST for the first `delay_steps` (Test 3).
    * Returns per-agent metrics, a receiver-centric summary, and (mode=="train") one
      per-agent RolloutBuffer for a joint update.
    """
    sender, receiver = assign_roles(swap)
    positions = [None, None]
    positions[sender] = tuple(start_sender)
    positions[receiver] = tuple(start_receiver)
    obs = restore_episode_two(env, snap, positions, seed, ep_key)
    init_hash = env_state_hash(env)

    bufs: Optional[List[RolloutBuffer]] = None
    if mode == "train":
        bufs = [RolloutBuffer(OBS_DIM, n_actions, steps, gamma=PPO_KW["gamma"],
                              lam=PPO_KW["lam"], estimator="gae")
                for _ in range(2)]

    rec = [0.0, 0.0]
    elig = [0, 0]
    patch = [0, 0]
    disc = [None, None]
    a_counts = [np.zeros(n_actions, dtype=np.int64) for _ in range(2)]
    ent_sum = [0.0, 0.0]
    harvest_used = 0

    for t in range(steps):
        with torch.no_grad():
            ent0 = float(torch.distributions.Categorical(logits=policy.actor(obs[0])).entropy())
            ent1 = float(torch.distributions.Categorical(logits=policy.actor(obs[1])).entropy())
            if mode == "train":
                a0, logp0 = policy.select_action(obs[0])
                a1, logp1 = policy.select_action(obs[1])
                v0 = float(policy.critic(obs[0]).reshape(-1)[0].item())
                v1 = float(policy.critic(obs[1]).reshape(-1)[0].item())
            else:
                a0 = int(torch.argmax(policy.actor(obs[0])).item())
                a1 = int(torch.argmax(policy.actor(obs[1])).item())
                logp0 = logp1 = 0.0
                v0 = v1 = 0.0

        act = [a0, a1]
        if delay_steps and t < delay_steps:
            act[receiver] = REST            # receiver held back while sender lays the trace

        prev = obs
        if act[0] == HARVEST:
            harvest_used += 1
        if act[1] == HARVEST:
            harvest_used += 1
        obs, rews, dones, _ = env.step(act)

        for i, a in enumerate(act):
            a_counts[i][a] += 1
            m = _agent_episode_metrics(env, i)
            rec[i] += m["recovery"]
            elig[i] += m["eligible"]
            pos = env.pos[i]
            if pos in ARM_CELLS:
                patch[i] += 1
                if disc[i] is None:
                    disc[i] = t + 1
        ent_sum[0] += ent0
        ent_sum[1] += ent1

        if bufs is not None:
            bufs[0].add(prev[0], a0, logp0, float(rews[0]), v0,
                        done=False, truncated=bool(dones[0]), agent_id=0, episode_id=ep_key)
            bufs[1].add(prev[1], a1, logp1, float(rews[1]), v1,
                        done=False, truncated=bool(dones[1]), agent_id=1, episode_id=ep_key)

    def agent_summary(i: int) -> dict:
        return {
            "recovery": rec[i],
            "eligible_steps": int(elig[i]),
            "steps_on_patch": int(patch[i]),
            "occupancy_ratio": (float(elig[i]) / patch[i]) if patch[i] > 0 else 0.0,
            "discovered": disc[i] is not None,
            "time_to_discovery": disc[i],
            "action_counts": a_counts[i].tolist(),
            "entropy_mean": (ent_sum[i] / steps) if steps else 0.0,
        }

    out = {
        "sender": int(sender),
        "receiver": int(receiver),
        "swap": bool(swap),
        "delay_steps": int(delay_steps),
        "steps": steps,
        "agents": [agent_summary(0), agent_summary(1)],
        "receiver_recovery": rec[receiver],
        "sender_recovery": rec[sender],
        "harvest_used": int(harvest_used),
        "initial_hash": init_hash,
        "final_state_hash": env_state_hash(env),
        "final_resource_hash": resource_hash(env),
    }
    return out, bufs


# ---------------------------------------------------------------------------- joint update
def joint_update(policy: PPOAgent, bufs: Sequence[RolloutBuffer],
                 epochs: int = 4, mini_batch_size: int = 128,
                 obs_dim: int = OBS_DIM, n_actions: int = N_ACTIONS):
    """One PPO update over the concatenation of the per-agent buffers (shared params)."""
    used = [b.get_storage_info()[0] for b in bufs if b is not None]
    total = int(sum(used))
    if total < 2:
        return None
    merged = RolloutBuffer(obs_dim, n_actions, total, gamma=PPO_KW["gamma"],
                           lam=PPO_KW["lam"], estimator="gae")
    for b in bufs:
        if b is None:
            continue
        m = b.get_storage_info()[0]
        if m == 0:
            continue
        p = merged.pos
        merged.observations[p:p + m] = b.observations[:m]
        merged.actions[p:p + m] = b.actions[:m]
        merged.log_probs[p:p + m] = b.log_probs[:m]
        merged.rewards[p:p + m] = b.rewards[:m]
        merged.values[p:p + m] = b.values[:m]
        merged.dones[p:p + m] = b.dones[:m]
        merged.truncations[p:p + m] = b.truncations[:m]
        merged.agent_ids[p:p + m] = b.agent_ids[:m]
        merged.episode_ids[p:p + m] = b.episode_ids[:m]
        merged.pos += m
    return policy.update(merged, epochs=epochs, mini_batch_size=mini_batch_size)


if __name__ == "__main__":
    configure_runtime()
    print("ma_runner: runtime configured;",
          "backend=", os.environ.get("UTD_STAGE_C_BACKEND", "accelerated"))
