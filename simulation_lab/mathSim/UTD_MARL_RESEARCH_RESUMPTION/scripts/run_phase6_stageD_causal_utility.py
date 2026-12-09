"""
run_phase6_stageD_causal_utility.py
===================================

PHASE 6 — Stage D (the DECISIVE scientific stage): causal utility of mobile-agent
traces.

Substrate is FROZEN (zero-divergence port, unchanged).  We ask whether a trace left
by a real mobile-agent trajectory is (a) causally detectable in the substrate and
(b) causally detectable in a receiver's BEHAVIOUR under the existing observation and
action architecture.

Design
------
1. SENDER (Agent A) runs a prescribed mobile trajectory of SEND_STEPS on the
   UNMODIFIED faithful env (single agent).  Two sender scenarios:
       camp            -> maximally favourable conditioning (strongest realizable trace)
       resource_greedy -> what a reward-maximising mobile agent actually does (weak trace)
   The resulting substrate state + resource map is snapshotted.

2. A RECEIVER (Agent B) is a PPO policy trained ONCE on the unmodified env and then
   FROZEN (weights never change between conditions, so any behavioural difference is
   attributable to the environment, not to additional training).  This is a small
   bounded receiver-training step for the express purpose of obtaining a frozen
   probe policy -- NOT a large Phase-6 PPO campaign.

3. CONDITIONS (all probes identical; probe cell = the max-M cell of the intact run):
       intact            sender's actual modification present
       m_ablation        sender's modification present but M zeroed on every cell
       sham              sender's modification present; receiver's OBSERVED M channel
                         replaced by a deterministic position pattern (tests whether
                         the receiver tracks GENUINE M or merely any M-shaped input)
       fresh             pristine substrate (baseline response)
       resource_matched  pristine substrate, sender's resource map (isolates resource)
       position_matched  sender's substrate but receiver placed on a NON-traced cell
                         (isolates the probe location)

4. Two measurements:
   (a) IMMEDIATE SUBSTRATE RESPONSE -- apply an identical single-cell impulse to a
       copy of each condition grid and measure dA (activation response).  Causal
       substrate memory (Phase 3 design).
   (b) BEHAVIOURAL RESPONSE -- under the FROZEN receiver policy, record the action
       distribution at the probe cell:
         * one-shot: policy softmax P(a | probe observation)  [primary]
         * closed-loop: action histogram over a short probe   [secondary]
       Compare with TV(P,Q) = 0.5 * sum_a |P(a) - Q(a)|.

Determinism: substrate is deterministic.  Receiver seeds provide INDEPENDENT
REPLICATIONS of the receiver (initialisation + sampling), reported mean +- std.

Output: phase6_stageD_causal_utility.json
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "MARL_LEARNING")))

from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, N_ACTIONS, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from java_faithful_substrate import Grid, State  # noqa: E402
from ppo_architecture import PPOAgent, PPODiscreteActor, PPOCritic, RolloutBuffer  # noqa: E402

# ------------------------------------------------------------------------------------------------
W = H = 4
N_CELLS = W * H
SEND_STEPS = 400
PROBE_EPOCHS = 8               # epochs for the passive substrate-response probe
CLOSED_LOOP_STEPS = 40         # steps for the behavioural closed-loop probe
RECEIVER_SEEDS = [0, 1, 2]     # independent receiver replications
RECEIVER_EPISODES = 40         # bounded receiver training (NOT a large campaign)
RECEIVER_STEPS = 200
IMPULSE = 0.037                # identical impulse for every substrate probe
MOVE_CYCLE = [MOVE_N, MOVE_E, MOVE_S, MOVE_W]

CONDITIONS = ["intact", "m_ablation", "sham", "fresh", "resource_matched", "position_matched"]
SENDER_SCENARIOS = ["camp", "resource_greedy"]


# ------------------------------------------------------------------------------------------------
# Sender policies (identical to Stage B/C)
# ------------------------------------------------------------------------------------------------
def _sender_policy(name):
    if name == "camp":
        return lambda e, t: HARVEST
    if name == "move_harvest_alt":
        return lambda e, t: HARVEST if t % 2 == 0 else MOVE_CYCLE[(t // 2) % 4]
    if name == "resource_greedy":
        def pol(e, t):
            x, y = e.pos[0]
            if e.resource[y, x] > 1.0:
                return HARVEST
            best, ba = e.resource[y, x], REST
            for a, (dx, dy) in ((MOVE_N, (0, -1)), (MOVE_S, (0, 1)), (MOVE_E, (1, 0)), (MOVE_W, (-1, 0))):
                nx, ny = max(0, min(W - 1, x + dx)), max(0, min(H - 1, y + dy))
                if e.resource[ny, nx] > best:
                    best, ba = e.resource[ny, nx], a
            return ba
        return pol
    raise ValueError(name)


def run_sender(name, steps=SEND_STEPS):
    env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0)
    env.reset()
    pol = _sender_policy(name)
    for t in range(steps):
        env.step([pol(env, t)])
    return env


# ------------------------------------------------------------------------------------------------
# Receiver env: genuine / sham observation transform on top of the frozen substrate
# ------------------------------------------------------------------------------------------------
class ProbeEnv(FaithfulMARLEnv):
    def __init__(self, obs_transform="genuine", **kw):
        self.obs_transform = obs_transform
        super().__init__(**kw)

    def _sham_block(self, x, y):
        b = self._block(x, y).copy()
        # deterministic pattern unrelated to substrate history (Phase-5 sham construction)
        b[1] = 0.5 * (0.5 + 0.5 * np.sin(1.7 * x + 2.3 * y))
        return b

    def _obs_single(self, i):
        if self.obs_transform == "genuine":
            return super()._obs_single(i)
        x, y = self.pos[i]
        parts = [self._sham_block(x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                parts.append(self._sham_block(nx, ny))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([x / max(1, self.w - 1), y / max(1, self.h - 1)], dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)


def _zero_m(st):
    c = st.copy()
    c.memory = 0.0
    return c


def build_condition(base_states, base_resource, cond, probe_cell, nontrace_cell):
    """Return a ProbeEnv loaded with the requested initial condition (no further reset)."""
    env = ProbeEnv(obs_transform="sham" if cond == "sham" else "genuine",
                   grid_size=(W, H), n_agents=1, max_steps=CLOSED_LOOP_STEPS + 2, seed=0)
    if cond in ("intact", "sham"):
        states, res, pos = base_states, base_resource, probe_cell
    elif cond == "m_ablation":
        states = {p: _zero_m(st) for p, st in base_states.items()}
        res, pos = base_resource, probe_cell
    elif cond == "fresh":
        states = {p: State() for p in base_states}
        res = np.full((H, W), 100.0)
        pos = probe_cell
    elif cond == "resource_matched":
        states = {p: State() for p in base_states}
        res, pos = base_resource, probe_cell
    elif cond == "position_matched":
        states, res, pos = base_states, base_resource, nontrace_cell
    else:
        raise ValueError(cond)
    env.grid.states = {p: st.copy() for p, st in states.items()}
    env.resource = res.copy()
    env.pos = [pos]
    env.t = 0
    return env


def window_M(grid, p):
    vals = [grid.states[p].memory]
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        q = (p[0] + dx, p[1] + dy)
        if q in grid.states:
            vals.append(grid.states[q].memory)
    return max(vals)


# ------------------------------------------------------------------------------------------------
# (a) passive substrate response to an identical impulse
# ------------------------------------------------------------------------------------------------
def substrate_response(env, probe_cell, epochs=PROBE_EPOCHS):
    g = Grid(list(env.grid.states.keys()), env.grid.p)
    g.states = {p: st.copy() for p, st in env.grid.states.items()}
    A0 = g.states[probe_cell].activation
    M0 = g.states[probe_cell].memory
    series = []
    for _ in range(epochs):
        g.integrate(lambda p: IMPULSE if p == probe_cell else 0.0,
                    lambda p: 1.0 if p == probe_cell else 0.0)
        series.append(g.states[probe_cell].activation)
    return {"A0": A0, "M0": M0,
            "dA_1ep": series[0] - A0,
            "dA_end": series[-1] - A0,
            "A_series": series}


# ------------------------------------------------------------------------------------------------
# (b) behavioural response under the frozen receiver
# ------------------------------------------------------------------------------------------------
def make_receiver(seed):
    torch.manual_seed(seed)
    np.random.seed(seed)
    actor = PPODiscreteActor(observation_dim=32, hidden_dim=64, n_actions=N_ACTIONS)
    critic = PPOCritic(observation_dim=32, hidden_dim=64)
    agent = PPOAgent(actor_critic=(actor, critic), lr=3e-4, gamma=0.99, lam=0.95,
                     clip_epsilon=0.2, entropy_coeff=0.01, value_coeff=0.5,
                     grad_clip=0.5, device="cpu")
    env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=RECEIVER_STEPS, seed=seed)
    for ep in range(RECEIVER_EPISODES):
        obs = env.reset()
        buf = RolloutBuffer(env.obs_dim, N_ACTIONS, RECEIVER_STEPS, gamma=0.99, lam=0.95,
                            estimator="gae")
        for t in range(RECEIVER_STEPS):
            a, lp = agent.select_action(obs[0])
            with torch.no_grad():
                v = agent.critic(torch.tensor(obs[0], dtype=torch.float32)).item()
            nobs, rew, done, _ = env.step([a])
            buf.add(obs[0], a, lp, rew[0], v, done=False, truncated=bool(done[0]))
            obs = nobs
        agent.update(buf, epochs=4, mini_batch_size=128)
    # FREEZE: no further training; return the env too (for dimension reference)
    return agent


def action_probs(agent, obs):
    with torch.no_grad():
        logits = agent.actor(torch.tensor(obs, dtype=torch.float32))
        probs = torch.softmax(logits, dim=-1).numpy()
    return probs.astype(np.float64)


def closed_loop_hist(env, agent, seed, steps=CLOSED_LOOP_STEPS):
    torch.manual_seed(seed * 977 + 13)
    np.random.seed(seed * 977 + 13)
    hist = np.zeros(N_ACTIONS, dtype=np.float64)
    for _ in range(steps):
        a, _lp = agent.select_action(env._obs_single(0))
        hist[a] += 1.0
        env.step([a])
    return hist / max(1.0, hist.sum())


# ------------------------------------------------------------------------------------------------
def tv(p, q):
    return float(0.5 * np.sum(np.abs(np.asarray(p) - np.asarray(q))))


def main():
    print("=" * 104)
    print("PHASE 6 STAGE D — causal utility of mobile-agent traces (FROZEN substrate, FROZEN receiver)")
    print("=" * 104)

    receivers = {}
    for sd in RECEIVER_SEEDS:
        receivers[sd] = make_receiver(sd)
        print(f"  receiver seed {sd}: trained {RECEIVER_EPISODES} ep x {RECEIVER_STEPS} steps  (frozen)")

    out = {"config": {
        "grid": [W, H], "send_steps": SEND_STEPS, "probe_epochs": PROBE_EPOCHS,
        "closed_loop_steps": CLOSED_LOOP_STEPS, "impulse": IMPULSE,
        "receiver_seeds": RECEIVER_SEEDS, "receiver_episodes": RECEIVER_EPISODES,
        "receiver_steps": RECEIVER_STEPS, "conditions": CONDITIONS,
    }, "scenarios": {}}

    for scen in SENDER_SCENARIOS:
        sender = run_sender(scen)
        base_states = {p: st.copy() for p, st in sender.grid.states.items()}
        base_resource = sender.resource.copy()
        # probe cell = max-M cell; non-traced cell = min-M cell
        probe_cell = max(base_states, key=lambda p: base_states[p].memory)
        nontrace_cell = min(base_states, key=lambda p: base_states[p].memory)
        m_intact = base_states[probe_cell].memory

        scen_out = {"probe_cell": list(probe_cell), "nontrace_cell": list(nontrace_cell),
                    "intact_M_at_probe": m_intact, "conditions": {}}

        for cond in CONDITIONS:
            env = build_condition(base_states, base_resource, cond, probe_cell, nontrace_cell)
            # (a) substrate response (deterministic)
            sub = substrate_response(env, probe_cell)
            # (b) behavioural response (frozen receiver, independent seeds)
            probs_per_seed = []
            hist_per_seed = []
            for sd in RECEIVER_SEEDS:
                obs = env._obs_single(0)
                probs_per_seed.append(action_probs(receivers[sd], obs))
                # fresh env copy for the closed loop so one-shot obs is unaffected
                env_cl = build_condition(base_states, base_resource, cond, probe_cell, nontrace_cell)
                hist_per_seed.append(closed_loop_hist(env_cl, receivers[sd], sd))
            probs = np.stack(probs_per_seed)           # [seeds, 6]
            hist = np.stack(hist_per_seed)             # [seeds, 6]
            scen_out["conditions"][cond] = {
                "window_M": window_M(env.grid, env.pos[0]),
                "M_at_probe_cell": env.grid.states[probe_cell].memory,
                "substrate": sub,
                "oneshot_probs_mean": probs.mean(axis=0).tolist(),
                "oneshot_probs_std": probs.std(axis=0).tolist(),
                "oneshot_probs_per_seed": probs.tolist(),
                "closed_loop_hist_mean": hist.mean(axis=0).tolist(),
                "closed_loop_hist_per_seed": hist.tolist(),
            }

        # contrasts vs intact
        intact = scen_out["conditions"]["intact"]
        contrasts = {}
        for cond in CONDITIONS:
            c = scen_out["conditions"][cond]
            contrasts[cond] = {
                "dA_end_diff_vs_intact": c["substrate"]["dA_end"] - intact["substrate"]["dA_end"],
                "TV_oneshot_vs_intact": tv(c["oneshot_probs_mean"], intact["oneshot_probs_mean"]),
                "TV_closedloop_vs_intact": tv(c["closed_loop_hist_mean"], intact["closed_loop_hist_mean"]),
                "window_M": c["window_M"],
                "M_at_probe_cell": c["M_at_probe_cell"],
            }
        scen_out["contrasts_vs_intact"] = contrasts
        out["scenarios"][scen] = scen_out

        print(f"\n[{scen}] probe_cell={probe_cell}  intact_M={m_intact:.6g}  nontrace={nontrace_cell}")
        print(f"  {'condition':>18} {'M@probe':>11} {'winM':>10} {'A0':>9} {'dA_end':>10} "
              f"{'TV_1shot':>9} {'TV_closed':>9}")
        for cond in CONDITIONS:
            c = scen_out["conditions"][cond]
            print(f"  {cond:>18} {c['M_at_probe_cell']:>11.3e} {c['window_M']:>10.3e} "
                  f"{c['substrate']['A0']:>9.4f} {c['substrate']['dA_end']:>10.5f} "
                  f"{contrasts[cond]['TV_oneshot_vs_intact']:>9.4f} "
                  f"{contrasts[cond]['TV_closedloop_vs_intact']:>9.4f}")

    path = os.path.join(_HERE, "phase6_stageD_causal_utility.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
