"""
Temporal credit for the Phase 12D delay.

Gamma and GAE lambda are chosen from reward traces of the production
environment, not from a preset such as 0.999 or 0.95. The reference schedule
is the Phase 12D self-return (harvest for 500 steps, then rest) against
continuous local harvest. No policy is trained here.
"""
from __future__ import annotations

import numpy as np

from phase14_env import (
    CREDIT_GEOMETRIES, DWELL_REFERENCE, GAIN_EPS, GAMMA_GRID, LAMBDA_GRID,
    RETENTION_FLOOR, STEPS, H, ProductionSession, layout_starts,
)


def discounted_return(rewards, gamma: float) -> float:
    g = 0.0
    for reward in reversed(rewards):
        g = float(reward) + float(gamma) * g
    return float(g)


def gae_advantage(rewards, gamma: float, lam: float, values=None, dones=None,
                  last_value: float = 0.0) -> np.ndarray:
    """Independent GAE. A terminal flag stops the bootstrap and the recursion."""
    reward = np.asarray(rewards, dtype=np.float64)
    horizon = len(reward)
    value = np.zeros(horizon, dtype=np.float64) if values is None else np.asarray(values, dtype=np.float64)
    done = np.zeros(horizon, dtype=np.float64) if dones is None else np.asarray(dones, dtype=np.float64)
    if dones is None:
        done[-1] = 1.0
    advantage = np.zeros(horizon, dtype=np.float64)
    last = 0.0
    for t in reversed(range(horizon)):
        if done[t] >= 1.0:
            next_value = 0.0
            gate = 0.0
        else:
            next_value = float(value[t + 1]) if t + 1 < horizon else float(last_value)
            gate = 1.0
        delta = float(reward[t]) + float(gamma) * next_value - float(value[t])
        last = delta + float(gamma) * float(lam) * gate * last
        advantage[t] = last
    return advantage


def _run_controller(session: ProductionSession, kind: str, geometry: str, dwell: int,
                    store_obs: bool = False):
    layout, starts = layout_starts(geometry)
    session.reset(geometry, starts)
    controller = H.controller_for(kind, dwell, 180)
    controller.reset(layout, starts)
    series = [[] for _ in range(session.n_agents)]
    records = [[] for _ in range(session.n_agents)]
    observations = []
    done = False
    for t in range(session.max_steps):
        actions = controller.actions(t, session.env)
        obs, rewards, done, recs = session.step(actions)
        if store_obs:
            observations.append(np.array(obs[0], dtype=np.float32, copy=True))
        for i in range(session.n_agents):
            series[i].append(float(rewards[i]))
            records[i].append(recs[i])
    if not done or session.env.t != session.max_steps:
        raise AssertionError("scripted episode did not terminate on the production horizon")
    return series, records, observations


def _run_single_schedules(geometry: str, start, dwell: int = DWELL_REFERENCE):
    """Single-agent harvest-then-rest versus continuous harvest, at the training start."""
    out = {}
    for name, harvest_steps in (("self_return", dwell), ("local_harvest", STEPS)):
        session = ProductionSession(n_agents=1, obs_mode="full", seed=0, max_steps=STEPS)
        session.reset(geometry, [tuple(start)])
        series = []
        done = False
        for t in range(STEPS):
            action = 0 if t < harvest_steps else 1  # HARVEST then REST
            _obs, rewards, done, _recs = session.step([action])
            series.append(float(rewards[0]))
        if not done:
            raise AssertionError("single-agent schedule did not reach the horizon")
        out[name] = series
    return out


def _run_single_dwell_sweep(geometry: str, start, dwells=(100, 200, 300, 500)) -> dict:
    """Scripted diagnostic: how long a rest is needed before the first recovery reward.

    This is a property of the production substrate, not a learned policy. It
    quantifies the exploration problem that a feed-forward PPO baseline faces.
    """
    out = {}
    for dwell in dwells:
        session = ProductionSession(n_agents=1, obs_mode="full", seed=0, max_steps=STEPS)
        session.reset(geometry, [tuple(start)])
        total = recovery = 0.0
        first = None
        for t in range(STEPS):
            action = 0 if t < int(dwell) else 1
            _obs, rewards, _done, recs = session.step([action])
            total += float(rewards[0])
            recovery += float(recs[0]["recovery"])
            if first is None and float(recs[0]["recovery"]) > 0.0:
                first = t
        out[str(int(dwell))] = {
            "harvest_steps": int(dwell),
            "rest_steps_available": int(STEPS - dwell),
            "total": float(total),
            "recovery": float(recovery),
            "first_recovery_step": first,
            "consecutive_rests_before_first_recovery": (
                None if first is None else int(first - dwell)),
        }
    return out


def collect_traces():
    """Phase 12D two-agent schedules, plus the single-agent schedule at (16, 16)."""
    session = ProductionSession(n_agents=2, obs_mode="full", seed=0, max_steps=STEPS)
    paired = {}
    for geometry in CREDIT_GEOMETRIES:
        paired[geometry] = {}
        for kind in ("self_return", "local_harvest"):
            dwell = DWELL_REFERENCE if kind == "self_return" else 0
            store_obs = geometry == "center_patch" and kind == "self_return"
            series, records, observations = _run_controller(
                session, kind, geometry, dwell, store_obs=store_obs)
            paired[geometry][kind] = {
                "rewards": series,
                "totals": [float(sum(s)) for s in series],
                "recovery": [float(sum(r["recovery"] for r in rec)) for rec in records],
                "harvest": [float(sum(r["harvest"] for r in rec)) for rec in records],
                "observations_agent0": observations,
            }
    single = _run_single_schedules("center_patch", (16, 16))
    sweep = _run_single_dwell_sweep("center_patch", (16, 16))
    return {"two_agent": paired, "single_agent_center": {
        name: {"rewards": series, "total": float(sum(series)),
               "recovery_note": "components are inside the production reward"}
        for name, series in single.items()
    }, "dwell_sweep": sweep}


def _both_agents_prefer(traces, gamma: float) -> bool:
    for geometry in CREDIT_GEOMETRIES:
        self_r = traces["two_agent"][geometry]["self_return"]["rewards"]
        local_r = traces["two_agent"][geometry]["local_harvest"]["rewards"]
        for agent in range(len(self_r)):
            gap = discounted_return(self_r[agent], gamma) - discounted_return(local_r[agent], gamma)
            if gap <= GAIN_EPS:
                return False
    return True


def _min_gap(traces, gamma: float, lam=None) -> float:
    gaps = []
    for geometry in CREDIT_GEOMETRIES:
        self_r = traces["two_agent"][geometry]["self_return"]["rewards"]
        local_r = traces["two_agent"][geometry]["local_harvest"]["rewards"]
        for agent in range(len(self_r)):
            if lam is None:
                left = discounted_return(self_r[agent], gamma)
                right = discounted_return(local_r[agent], gamma)
            else:
                left = float(gae_advantage(self_r[agent], gamma, lam)[0])
                right = float(gae_advantage(local_r[agent], gamma, lam)[0])
            gaps.append(left - right)
    return float(min(gaps))


def select_gamma_lambda(traces) -> dict:
    """Smallest gamma, then smallest lambda, that keep self-return ahead on the real traces.

    Two conditions must both hold for the chosen discount:
      (a) the delayed economic ordering on the real traces favors self-return, and
      (b) gamma^500 keeps at least RETENTION_FLOOR of a reward 500 steps away.
    Condition (b) prevents choosing a discount that only wins on a rounding-level
    early-reward difference while making the delayed recovery invisible.

    Lambda is then the smallest value that keeps the same ordering for GAE
    advantages at step 0 with a zero value function, subject to the same
    retention floor on (gamma * lambda)^500.
    """
    undiscounted_ok = _both_agents_prefer(traces, gamma=1.0)

    def gamma_ok(g):
        return (float(g) ** DWELL_REFERENCE >= RETENTION_FLOOR
                and _both_agents_prefer(traces, g))

    chosen_gamma = None
    for gamma in GAMMA_GRID:
        if gamma_ok(gamma):
            chosen_gamma = float(gamma)
            break
    retention_ok = chosen_gamma is not None
    credit_positive = retention_ok
    if chosen_gamma is None:
        # Fall back only to report the failure explicitly; this is not silently accepted.
        for gamma in GAMMA_GRID:
            if _both_agents_prefer(traces, gamma):
                chosen_gamma = float(gamma)
                credit_positive = True
                break
    if chosen_gamma is None:
        chosen_gamma = max(GAMMA_GRID, key=lambda g: _min_gap(traces, g))
        chosen_gamma = float(chosen_gamma)

    def lambda_ok(lam):
        return ((float(chosen_gamma) * float(lam)) ** DWELL_REFERENCE >= RETENTION_FLOOR
                and _min_gap(traces, chosen_gamma, lam) > GAIN_EPS)

    chosen_lambda = None
    for lam in LAMBDA_GRID:
        if lambda_ok(lam):
            chosen_lambda = float(lam)
            break
    lambda_retention_ok = chosen_lambda is not None
    lambda_positive = lambda_retention_ok
    if chosen_lambda is None:
        for lam in LAMBDA_GRID:
            if _min_gap(traces, chosen_gamma, lam) > GAIN_EPS:
                chosen_lambda = float(lam)
                lambda_positive = True
                break
    if chosen_lambda is None:
        chosen_lambda = 1.0

    spike = float(chosen_gamma) ** DWELL_REFERENCE
    gae_spike = float(chosen_gamma * chosen_lambda) ** DWELL_REFERENCE
    return {
        "gamma": chosen_gamma,
        "lam": chosen_lambda,
        "retention_floor": float(RETENTION_FLOOR),
        "discounted_preference_holds": bool(credit_positive),
        "gae_zero_value_preference_holds": bool(lambda_positive),
        "retention_floor_met": bool(retention_ok),
        "lambda_retention_floor_met": bool(lambda_retention_ok),
        "undiscounted_both_agents_prefer_self_return": bool(undiscounted_ok),
        "gamma_to_the_dwell": spike,
        "gae_factor_to_the_dwell": gae_spike,
        "min_discounted_gap": _min_gap(traces, chosen_gamma),
        "min_gae_gap_at_step0": _min_gap(traces, chosen_gamma, chosen_lambda),
        "rejected_shorter_horizons": {
            "gamma": [float(g) for g in GAMMA_GRID
                      if float(g) < chosen_gamma - 1e-15 or float(g) ** DWELL_REFERENCE < RETENTION_FLOOR],
            "lambda": [float(l) for l in LAMBDA_GRID
                       if float(l) < chosen_lambda - 1e-15
                       or (float(chosen_gamma) * float(l)) ** DWELL_REFERENCE < RETENTION_FLOOR],
        },
        "selection_rule": (
            "Smallest gamma such that (a) both agents, on center_patch and uniform, have a higher "
            "discounted return under the 500-step self-return schedule than under continuous local "
            "harvest, and (b) gamma^500 >= the retention floor. Then the smallest lambda such that "
            "the same ordering holds for GAE advantages at step 0 with an identically zero value "
            "function, subject to (gamma*lambda)^500 >= the retention floor. Episode length is the "
            "production horizon of 800 and each schedule is one rollout."
        ),
    }


def verify_repaired_gae(gamma: float, lam: float) -> dict:
    """Match an independent GAE against the repaired buffer, and record the truncation quirk.

    The repaired update hardcodes last_value=0 and treats a truncation flag like a
    terminal state. Phase 14 therefore rolls out a whole episode and marks the
    final step done, so the zero bootstrap is the correct episode boundary.
    """
    from ppo_architecture_repaired import RolloutBuffer

    rewards = np.zeros(601, dtype=np.float64)
    rewards[500] = 1.0
    reference = gae_advantage(rewards, gamma, lam)
    buffer = RolloutBuffer(1, 6, len(rewards), gamma=gamma, lam=lam, estimator="gae")
    for t, reward in enumerate(rewards):
        done = t == len(rewards) - 1
        buffer.add(np.zeros(1, np.float32), 0, 0.0, float(reward), 0.0, done=done, truncated=False)
    got, _returns = buffer.compute_advantages_and_returns(last_value=123.0)
    spike_ok = bool(np.allclose(got, reference.astype(np.float32), atol=1e-5, rtol=1e-5))

    # Two concatenated terminal episodes must not leak advantage across the boundary.
    episode = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    joined = np.concatenate([episode, episode])
    dones = np.array([0, 0, 1, 0, 0, 1], dtype=np.float64)
    reference_join = gae_advantage(joined, gamma, lam, dones=dones)
    buffer_join = RolloutBuffer(1, 6, len(joined), gamma=gamma, lam=lam, estimator="gae")
    for t, reward in enumerate(joined):
        buffer_join.add(np.zeros(1, np.float32), 0, 0.0, float(reward), 0.0,
                        done=bool(dones[t]), truncated=False)
    got_join, _ = buffer_join.compute_advantages_and_returns(last_value=0.0)
    join_ok = bool(np.allclose(got_join, reference_join.astype(np.float32), atol=1e-5, rtol=1e-5))
    leak = float(got_join[2])  # terminal step of the first episode; later episode must not add to it

    # Truncation currently zeros the bootstrap inside the repaired GAE.
    trunc = RolloutBuffer(1, 6, 2, gamma=gamma, lam=lam, estimator="gae")
    trunc.add(np.zeros(1, np.float32), 0, 0.0, 1.0, 0.0, done=False, truncated=False)
    trunc.add(np.zeros(1, np.float32), 0, 0.0, 1.0, 5.0, done=False, truncated=True)
    trunc_adv, _ = trunc.compute_advantages_and_returns(last_value=5.0)
    truncation_zeros_bootstrap = bool(abs(float(trunc_adv[1]) - (1.0 - 5.0)) < 1e-5)

    return {
        "delayed_spike_matches_reference": spike_ok,
        "concatenated_episodes_match_reference": join_ok,
        "terminal_step_advantage": leak,
        "truncation_flag_zeros_bootstrap": truncation_zeros_bootstrap,
        "training_consequence": (
            "Rollouts are complete episodes with done=1 on the final step. "
            "The truncation path is not used, because the repaired GAE treats it as a zero bootstrap."
        ),
    }


def value_capacity_on_trace(observations, rewards, gamma: float) -> dict:
    """Fit a fresh critic to Monte Carlo returns along one scripted trace.

    The actor is not updated. A drop in error shows that the critic architecture
    can represent this trace's returns. It is not evidence that a policy learned
    the schedule.
    """
    import torch
    import torch.nn as nn
    from ppo_architecture_repaired import PPOCritic

    returns = np.zeros(len(rewards), dtype=np.float64)
    g = 0.0
    for t in reversed(range(len(rewards))):
        g = float(rewards[t]) + float(gamma) * g
        returns[t] = g
    obs = torch.tensor(np.stack(observations), dtype=torch.float32)
    target = torch.tensor(returns, dtype=torch.float32)
    critic = PPOCritic(observation_dim=obs.shape[-1], hidden_dim=64)
    optimizer = torch.optim.Adam(critic.parameters(), lr=5e-3)
    loss_fn = nn.MSELoss()
    with torch.no_grad():
        initial = float(loss_fn(critic(obs).reshape(-1), target).item())
    losses = []
    for _epoch in range(400):
        pred = critic(obs).reshape(-1)
        loss = loss_fn(pred, target)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
    with torch.no_grad():
        pred = critic(obs).reshape(-1)
        final = float(loss_fn(pred, target).item())
        corr = float(np.corrcoef(pred.numpy(), target.numpy())[0, 1])
    constant_baseline = float(np.var(returns))
    return {
        "initial_mse": initial,
        "final_mse": final,
        "constant_prediction_mse": constant_baseline,
        "mse_dropped_below_constant_baseline": bool(final < 0.5 * constant_baseline),
        "mse_reduced_from_initial": bool(final < 0.5 * initial),
        "correlation": corr,
        "return_std": float(np.std(returns)),
        "epochs": 400,
        "label": ("critic architecture fit to Monte Carlo returns on a scripted trace; "
                  "the actor was not trained and this is not a policy result"),
    }


def trace_summary(traces, choice: dict) -> dict:
    gamma = choice["gamma"]
    rows = []
    for geometry in CREDIT_GEOMETRIES:
        block = traces["two_agent"][geometry]
        for kind in ("self_return", "local_harvest"):
            item = block[kind]
            rows.append({
                "geometry": geometry,
                "schedule": kind,
                "agents": 2,
                "undiscounted": item["totals"],
                "discounted": [discounted_return(s, gamma) for s in item["rewards"]],
                "harvest": item["harvest"],
                "recovery": item["recovery"],
            })
    single = {}
    for kind, item in traces["single_agent_center"].items():
        single[kind] = {
            "undiscounted": item["total"],
            "discounted": discounted_return(item["rewards"], gamma),
        }
    return {
        "two_agent_rows": rows,
        "single_agent_center_patch": single,
        "dwell_sweep_center_patch": traces.get("dwell_sweep", {}),
    }
