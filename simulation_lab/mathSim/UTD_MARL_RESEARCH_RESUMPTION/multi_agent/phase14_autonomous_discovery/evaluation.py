"""
Phase 14 evaluation.

Observation ablations, scripted baselines, self-conditioning judgement and the
partner causal test. Nothing here trains a policy and nothing here changes the
production substrate, reward or observation definitions.
"""
from __future__ import annotations

import numpy as np

from phase14_env import (
    GAIN_EPS, M_OBS, OBS_DIM, POS_OBS, RESOURCE_OBS, SUBSTRATE_OBS,
    behaviour_metrics, partner_recovery_split,
)


# --------------------------------------------------------------------------- helpers
def _metrics(records_by_agent) -> dict:
    per_agent = [behaviour_metrics(records) for records in records_by_agent]
    split = partner_recovery_split(records_by_agent)
    return {
        "per_agent": per_agent,
        "aggregate": {
            key: float(sum(m[key] for m in per_agent))
            for key in ("total", "harvest", "recovery", "survival", "degradation",
                        "harvest_steps", "rest_steps", "move_steps", "eligible_steps",
                        "deposit_cells", "return_recovery_steps", "recovery_on_return")
        },
        "partner_split": split,
    }


def _as_list(value):
    return [float(x) for x in np.asarray(value, dtype=np.float64).reshape(-1)]


def _changed(a, b) -> bool:
    return bool(np.any(np.abs(np.asarray(a) - np.asarray(b)) > 1e-6))


# --------------------------------------------------------------------------- observation probe
def probe_observation_modes(session, geometry: str = "center_patch",
                            start=(16, 16), max_probe_steps: int = 400) -> dict:
    """Show that observation modes change what the policy sees, not the substrate.

    The probe harvests until the real M field is non-trivial (memory formation is
    delayed by the activation gate), then toggles the existing observation modes.
    """
    if session.n_agents != 1:
        raise ValueError("observation probe expects a single-agent session")
    session.set_view("full", False)
    obs = session.reset(geometry, [tuple(start)])
    steps = 0
    while float(session.memory_field().max()) <= 0.05 and steps < int(max_probe_steps):
        obs, _r, _d, _recs = session.step([0])  # HARVEST
        steps += 1
    memory_before = session.memory_field()
    full = session.observations()[0].copy()

    session.set_view("full", True)
    scrambled = session.observations()[0].copy()
    memory_after_scramble = session.memory_field()
    scrambled_field = np.array(session.env._scrambled_M_field(), dtype=np.float64, copy=True)

    session.set_view("m_ablation", False)
    ablated = session.observations()[0].copy()

    session.set_view("resource_only", False)
    resource_only = session.observations()[0].copy()

    session.set_view("full", False)
    restored = session.observations()[0].copy()

    m_full = [float(full[i]) for i in M_OBS]
    m_ablated = [float(ablated[i]) for i in M_OBS]
    substrate_resource_only = [float(resource_only[i]) for i in SUBSTRATE_OBS]
    resource_full = [float(full[i]) for i in RESOURCE_OBS]
    resource_only_vals = [float(resource_only[i]) for i in RESOURCE_OBS]

    return {
        "obs_dim": int(OBS_DIM),
        "all_observations_32d": bool(full.shape == (OBS_DIM,)),
        "m_indices": list(M_OBS),
        "resource_indices": list(RESOURCE_OBS),
        "position_indices": list(POS_OBS),
        "probe_harvest_steps": int(steps),
        "memory_present": bool(float(memory_before.max()) > 0.05),
        "memory_max": float(memory_before.max()),
        "m_ablation_zeroes_m_only": bool(
            all(abs(v) < 1e-9 for v in m_ablated)
            and not _changed([full[i] for i in SUBSTRATE_OBS if i not in M_OBS],
                             [ablated[i] for i in SUBSTRATE_OBS if i not in M_OBS])),
        "resource_only_zeroes_all_substrate": bool(
            all(abs(v) < 1e-9 for v in substrate_resource_only)),
        "resource_channel_unchanged_by_view": bool(
            np.allclose(resource_full, resource_only_vals, atol=1e-7)),
        "scramble_changes_observation": bool(
            _changed([full[i] for i in M_OBS], [scrambled[i] for i in M_OBS])),
        "scramble_preserves_memory_multiset": bool(
            np.allclose(np.sort(memory_before.reshape(-1)),
                        np.sort(scrambled_field.reshape(-1)), atol=1e-9)),
        "scramble_leaves_real_memory_untouched": bool(
            np.allclose(memory_before, memory_after_scramble, atol=1e-12)),
        "view_restore_is_exact": bool(np.allclose(full, restored, atol=1e-12)),
    }


# --------------------------------------------------------------------------- rollouts
def rollout_policy(session, agents, geometry: str, starts, *,
                   deterministic: bool = True, suppress=None) -> dict:
    """Closed-loop rollout. Actions are recorded so a matched replay is possible."""
    observations = session.reset(geometry, starts)
    if suppress is not None:
        session.set_suppress(suppress)
    else:
        session.set_suppress(())
    records = [[] for _ in agents]
    actions = [[] for _ in agents]
    positions = [[] for _ in agents]
    done = False
    for _t in range(session.max_steps):
        chosen = []
        for i, agent in enumerate(agents):
            action, _log_prob = agent.select_action(observations[i], deterministic=deterministic)
            chosen.append(int(action))
        observations, _rewards, done, recs = session.step(chosen)
        for i in range(len(agents)):
            actions[i].append(int(chosen[i]))
            positions[i].append((int(recs[i]["x"]), int(recs[i]["y"])))
            records[i].append(recs[i])
    if not done:
        raise AssertionError("rollout did not terminate on the production horizon")
    summary = _metrics(records)
    summary["actions"] = actions
    summary["positions"] = positions
    return summary


def rollout_local_harvest(session, geometry: str, starts) -> dict:
    """Scripted matched local-harvest baseline. HARVEST every step, no substrate policy."""
    observations = session.reset(geometry, starts)
    session.set_suppress(())
    actions = [0] * session.n_agents  # HARVEST
    records = [[] for _ in range(session.n_agents)]
    done = False
    for _t in range(session.max_steps):
        observations, _rewards, done, recs = session.step(actions)
        for i in range(session.n_agents):
            records[i].append(recs[i])
    if not done:
        raise AssertionError("scripted baseline did not terminate")
    return _metrics(records)


def evaluate_view(session, agents, geometry: str, starts, view: str,
                  scramble: bool = False, label: str = "") -> dict:
    session.set_view(view, scramble)
    summary = rollout_policy(session, agents, geometry, starts, deterministic=True)
    summary["view"] = view
    summary["scramble"] = bool(scramble)
    summary["label"] = label
    summary["geometry"] = geometry
    summary["starts"] = [tuple(p) for p in starts]
    return summary


# --------------------------------------------------------------------------- judgement
def judge_self_conditioning(learned: dict, local: dict, ablated: dict,
                            gain_eps: float = GAIN_EPS) -> dict:
    """Report the three pre-registered criteria separately and one verdict."""
    learned_total = float(learned["aggregate"]["total"])
    local_total = float(local["aggregate"]["total"])
    ablated_total = float(ablated["aggregate"]["total"])
    recovery = float(learned["aggregate"]["recovery"])
    beats_local = bool(learned_total - local_total > gain_eps)
    has_recovery = bool(recovery > 1.0)
    depends_on_substrate = bool(learned_total - ablated_total > gain_eps)
    verdict = bool(beats_local and has_recovery and depends_on_substrate)
    return {
        "learned_total": learned_total,
        "local_total": local_total,
        "zeroed_substrate_total": ablated_total,
        "gain_over_local": float(learned_total - local_total),
        "loss_when_substrate_zeroed": float(learned_total - ablated_total),
        "learned_recovery": recovery,
        "beats_local": beats_local,
        "has_recovery": has_recovery,
        "depends_on_substrate": depends_on_substrate,
        "self_conditioning_demonstrated": verdict,
        "note": (
            "Verdict requires all three criteria. A high total alone is not "
            "evidence of substrate-dependent behaviour."
        ),
    }


# --------------------------------------------------------------------------- partner causal test
def partner_causal_test(session, agents, geometry: str, starts) -> dict:
    """Separate action-matched causality from free-running adaptation.

    1. Free intact rollout records both agents' actions.
    2. The same actions are replayed with agent 0's deposition suppressed.
    3. A free rollout is run with agent 0 suppressed, so agent 1 may adapt.

    Suppression withholds deposition impulses only; movement, harvest and reward
    definitions are unchanged.
    """
    free = rollout_policy(session, agents, geometry, starts, deterministic=True)
    recorded = free["actions"]

    observations = session.reset(geometry, starts)
    session.set_suppress([0])
    try:
        replay_records = [[] for _ in agents]
        positions = [[] for _ in agents]
        for t in range(session.max_steps):
            observations, _rewards, _done, recs = session.step(
                [recorded[0][t], recorded[1][t]])
            for i in range(len(agents)):
                replay_records[i].append(recs[i])
                positions[i].append((int(recs[i]["x"]), int(recs[i]["y"])))
    finally:
        session.set_suppress(())
    replay = _metrics(replay_records)

    suppressed_free = rollout_policy(session, agents, geometry, starts,
                                     deterministic=True, suppress=[0])
    session.set_suppress(())

    free_rec = free["per_agent"]
    replay_rec = replay["per_agent"]
    supp_rec = suppressed_free["per_agent"]

    agent1_partner_gain = float(free_rec[1]["recovery"] - replay_rec[1]["recovery"])
    agent1_free_adaptation_gain = float(free_rec[1]["recovery"] - supp_rec[1]["recovery"])
    demonstrated = bool(agent1_partner_gain > GAIN_EPS)
    return {
        "free": free,
        "matched_replay": replay,
        "free_suppressed": suppressed_free,
        "agent1_partner_gain_action_matched": agent1_partner_gain,
        "agent1_partner_gain_free_running": agent1_free_adaptation_gain,
        "partner_dependence_demonstrated": demonstrated,
        "matches": {
            "agent0_positions_match": bool(positions[0] == free["positions"][0]),
            "agent1_positions_match": bool(positions[1] == free["positions"][1]),
        },
        "note": (
            "Partner dependence is claimed only from the action-matched loss. "
            "Both agents exploiting their own deposits is self-conditioning, "
            "not cooperation."
        ),
    }
