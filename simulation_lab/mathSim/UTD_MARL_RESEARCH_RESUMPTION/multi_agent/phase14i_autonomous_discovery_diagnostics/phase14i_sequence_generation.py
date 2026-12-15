"""
Phase 14I — Stage B: Sequence-generation investigation.

Tests whether targeted exploration can generate qualifying REST sequences
(≥76 consecutive steps) without prescribing the full HARVEST-then-REST schedule.

Two distinct approaches:

B1 — State-conditional REST logit boost
  When M at the agent's current cell exceeds a threshold, the REST logit is
  increased by an additive boost before sampling. The boost is annealed to 0
  between updates 20–40. The stored log_prob is from the boosted distribution,
  making the PPO ratio well-defined. The agent must still decide when to REST
  and for how long; the boost only makes REST more likely when M is elevated.

B2 — Duration-parameterized actions
  The policy selects both an action (6 choices) and a duration (6 levels:
  1, 8, 16, 32, 64, 128 steps). The environment executes the action for that
  many steps. The policy is autonomous: duration is sampled from the policy
  distribution, not externally prescribed. With duration=128, a single REST
  decision commits to 128 steps, far exceeding the 76-step gate.

Neither approach prescribes the full schedule or tells the agent when to
start or stop resting.
"""
from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import json
import random

import numpy as np
import torch
import torch.nn as nn
from torch.distributions import Categorical

import phase14i_config as C
from phase14_env import HARVEST, REST, GAIN_EPS, ProductionSession, behaviour_metrics
from phase14h_architecture import (
    LSTMActor, LSTMCritic, RecurrentPPOAgent, SequentialRolloutBuffer,
    gae_episode, numpy_to_state, state_to_numpy, masked_mean, replay_logits,
)


# ------------------------------------------------------------------ JSON
class _Encoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)): return int(obj)
        if isinstance(obj, (np.floating,)): return float(obj)
        if isinstance(obj, np.ndarray): return obj.tolist()
        if isinstance(obj, np.bool_): return bool(obj)
        return super().default(obj)


# ------------------------------------------------------------------ REST-run helpers
def rest_spans(actions):
    spans, start = [], None
    for t, a in enumerate(actions):
        if int(a) == REST:
            if start is None: start = t
        elif start is not None:
            spans.append((start, t)); start = None
    if start is not None: spans.append((start, len(actions)))
    return spans


def run_length_stats(lengths):
    lengths = [int(x) for x in lengths if int(x) > 0]
    if not lengths:
        return {"count": 0, "max": 0, "mean": 0.0, "qualifying_ge76": 0,
                "histogram": {lb: 0 for lb, _, _ in C.REST_BINS}}
    hist = {lb: 0 for lb, _, _ in C.REST_BINS}
    for ln in lengths:
        for lb, lo, hi in C.REST_BINS:
            if lo <= ln <= hi: hist[lb] += 1; break
    return {"count": len(lengths), "max": int(max(lengths)),
            "mean": float(np.mean(lengths)),
            "qualifying_ge76": int(sum(1 for x in lengths if x >= C.QUALIFYING_REST)),
            "histogram": hist}


def _ep_diag(records, actions):
    spans = rest_spans(actions)
    lengths = [e - s for s, e in spans]
    stats = run_length_stats(lengths)
    recovery_vals = [float(r.get("recovery", 0.0)) for r in records]
    eligible = [bool(r.get("recovery_eligible", False)) for r in records]
    p_rests = [float(r.get("M_here", 0.0)) for r in records]  # M as proxy for now
    return {
        "rest_steps": int(sum(1 for a in actions if a == REST)),
        "harvest_steps": int(sum(1 for a in actions if a == HARVEST)),
        "max_rest_run": int(stats["max"]),
        "mean_rest_run": float(stats["mean"]),
        "qualifying_rest_runs": int(stats["qualifying_ge76"]),
        "rest_run_histogram": stats["histogram"],
        "recovery_events": int(sum(1 for r in recovery_vals if r > 0.0)),
        "recovery_total": float(sum(recovery_vals)),
        "eligible_steps": int(sum(eligible)),
        "mean_M": float(np.mean([float(r.get("M_here", 0.0)) for r in records])),
    }


def _make_agent(seed: int) -> RecurrentPPOAgent:
    torch.manual_seed(int(seed))
    np.random.seed(int(seed))
    actor = LSTMActor(C.OBS_DIM, C.HIDDEN_DIM, C.N_ACTIONS)
    critic = LSTMCritic(C.OBS_DIM, C.HIDDEN_DIM)
    return RecurrentPPOAgent(actor, critic,
                             lr=C.LEARNING_RATE, gamma=C.GAMMA, lam=C.LAM,
                             clip_epsilon=C.CLIP_EPSILON,
                             entropy_coeff=C.ENTROPY_COEFF,
                             value_loss_weight=C.VALUE_LOSS_WEIGHT,
                             grad_clip=C.GRAD_CLIP, device="cpu")


def _explained_variance(values, returns) -> float:
    values = np.asarray(values, dtype=np.float64)
    returns = np.asarray(returns, dtype=np.float64)
    var_r = float(np.var(returns))
    if var_r < 1e-10: return 0.0
    return float(1.0 - np.var(returns - values) / var_r)


# ============================================================ APPROACH B1
def _b1_boost(update_num: int) -> float:
    """Current additive logit boost for REST at update_num (1-indexed)."""
    if update_num < C.B1_ANNEAL_START_UPDATE:
        return float(C.B1_LOGIT_BOOST)
    if update_num >= C.B1_ANNEAL_END_UPDATE:
        return 0.0
    frac = (update_num - C.B1_ANNEAL_START_UPDATE) / (
        C.B1_ANNEAL_END_UPDATE - C.B1_ANNEAL_START_UPDATE)
    return float(C.B1_LOGIT_BOOST * (1.0 - frac))


def collect_episode_b1(session, agent: RecurrentPPOAgent, *,
                       geometry: str, starts, boost_logit: float,
                       episode_id: int) -> tuple:
    """
    Collect one episode with the state-conditional REST logit boost.

    When the own-cell M observation (OBS index 1) > B1_M_BOOST_THRESHOLD,
    the REST logit is increased by boost_logit before sampling. The stored
    log_prob is under the boosted distribution. The PPO ratio is therefore
    new_log_prob (current policy) / stored log_prob (boosted behavior policy).
    """
    buffer = SequentialRolloutBuffer(C.OBS_DIM, C.N_ACTIONS, C.HIDDEN_DIM,
                                     C.GAMMA, C.LAM)
    actor_state, critic_state = agent.initial_states()
    obs = np.array(session.reset(geometry, starts)[0], dtype=np.float32)
    ah_np, ac_np = state_to_numpy(actor_state)
    ch_np, cc_np = state_to_numpy(critic_state)

    buffer.start_episode(episode_id)
    records, actions, rewards = [], [], []

    done = False
    for step in range(C.STEPS):
        with torch.no_grad():
            obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
            logits, next_actor = agent.actor(obs_t, actor_state)
            value, next_critic = agent.critic(obs_t, critic_state)

            logits_flat = logits.view(-1).clone()

            # State-conditional boost: index 1 of observation is own-cell M
            m_obs = float(obs[1]) if obs.shape[0] > 1 else 0.0
            if boost_logit > 0.0 and m_obs > C.B1_M_BOOST_THRESHOLD:
                logits_flat[REST] = logits_flat[REST] + float(boost_logit)

            dist = Categorical(logits=logits_flat)
            action = int(dist.sample().item())
            log_prob = float(dist.log_prob(torch.tensor(action)).item())
            val_scalar = float(value.reshape(-1)[0].item())

        next_obs_arr, step_rewards, done, recs = session.step([action])
        rec = recs[0]
        reward = float(step_rewards[0])

        buffer.add(
            observation=obs, action=action, log_prob=log_prob,
            reward=reward, value=val_scalar,
            done=bool(done), truncated=False,
            time_limit=bool(step == C.STEPS - 1),
            actor_h=ah_np, actor_c=ac_np,
            critic_h=ch_np, critic_c=cc_np,
        )

        records.append(rec); actions.append(action); rewards.append(reward)
        actor_state = next_actor; critic_state = next_critic
        ah_np, ac_np = state_to_numpy(actor_state)
        ch_np, cc_np = state_to_numpy(critic_state)
        obs = np.array(next_obs_arr[0], dtype=np.float32)
        if done: break

    episode = buffer.end_episode()
    diag = _ep_diag(records, actions)
    diag["total_reward"] = float(sum(rewards))
    diag["boost_logit"] = float(boost_logit)
    return episode, records, actions, rewards, diag


def _rest_advantage_diag(episode: dict) -> dict:
    actions = episode["actions"]
    adv = episode.get("advantages", np.zeros(len(actions)))
    rest_adv = [float(adv[t]) for t, a in enumerate(actions) if int(a) == REST]
    non_rest_adv = [float(adv[t]) for t, a in enumerate(actions) if int(a) != REST]
    return {
        "mean_advantage_rest": float(np.mean(rest_adv)) if rest_adv else None,
        "mean_advantage_non_rest": float(np.mean(non_rest_adv)) if non_rest_adv else None,
        "rest_sample_count": len(rest_adv),
        "non_rest_sample_count": len(non_rest_adv),
    }


def _reconstruct_episode_boosted(actor, critic, episode, device,
                                 boost_logit: float) -> dict:
    """Replay one B1 episode under the same state-conditional REST boost.

    B1 samples from pi_boost(a|s) proportional to
    pi(a|s) * exp(boost * 1[a=REST] * 1[M > threshold]) and stores log pi_boost.
    The shared Phase 14H verifier replays the *unboosted* policy, so it cannot
    validate B1 by construction once the boost actually fires. This replays the
    exact behaviour distribution used for sampling, keeping the PPO ratio
    (pi_theta / pi_boost) well defined while still verifying reconstruction.
    """
    observations = torch.as_tensor(
        episode["observations"], dtype=torch.float32, device=device)
    actions = torch.as_tensor(episode["actions"], dtype=torch.long, device=device)
    actor_state = numpy_to_state(
        episode["actor_h"][0], episode["actor_c"][0], batch=1, device=device)
    critic_state = numpy_to_state(
        episode["critic_h"][0], episode["critic_c"][0], batch=1, device=device)
    with torch.no_grad():
        logits, _ = replay_logits(actor, observations, actor_state)
        values, _ = replay_logits(critic, observations, critic_state, value=True)
        boosted = logits.clone()
        if boost_logit > 0.0 and observations.shape[1] > 1:
            mask = (observations[:, 1] > C.B1_M_BOOST_THRESHOLD).to(
                dtype=boosted.dtype)
            boosted[:, REST] = boosted[:, REST] + float(boost_logit) * mask
        log_probs = Categorical(logits=boosted).log_prob(actions)
    stored_log = torch.as_tensor(
        episode["log_probs"], dtype=torch.float32, device=device)
    stored_values = torch.as_tensor(
        episode["values"], dtype=torch.float32, device=device)
    return {
        "max_log_prob_error": float(
            torch.max(torch.abs(log_probs - stored_log)).item()),
        "max_value_error": float(
            torch.max(torch.abs(values.view(-1) - stored_values)).item()),
    }


def _b1_verifier(agent: RecurrentPPOAgent, boost_logit: float):
    """Return a boosted-policy verifier compatible with agent.update()."""
    def verify(episodes):
        log_errors, value_errors = [], []
        for episode in episodes:
            stats = _reconstruct_episode_boosted(
                agent.actor, agent.critic, episode, agent.device, boost_logit)
            log_errors.append(stats["max_log_prob_error"])
            value_errors.append(stats["max_value_error"])
        max_log = float(max(log_errors)) if log_errors else 0.0
        max_value = float(max(value_errors)) if value_errors else 0.0
        if max_log > 1e-4 or max_value > 1e-4:
            raise AssertionError(
                f"B1 boosted sequence reconstruction failed: log_prob error "
                f"{max_log}, value error {max_value}.")
        return {"max_log_prob_error": max_log, "max_value_error": max_value}
    return verify


def train_b1(session, seed: int, *, updates: int, checkpoint_dir: str) -> dict:
    """Full B1 training loop. Returns history and checkpoint path."""
    os.makedirs(checkpoint_dir, exist_ok=True)
    agent = _make_agent(seed)
    history = []
    best_max_rest_run = 0
    total_recovery_events = 0
    total_recovery = 0.0

    for update_index in range(int(updates)):
        update_num = update_index + 1
        boost = _b1_boost(update_num)
        # The shared verifier replays the unboosted policy; replace it with the
        # boosted-behaviour verifier for this update's boost strength.
        agent.verify_reconstruction = _b1_verifier(agent, boost)

        buf = SequentialRolloutBuffer(C.OBS_DIM, C.N_ACTIONS, C.HIDDEN_DIM, C.GAMMA, C.LAM)
        episode, records, actions, rewards, ep_diag = collect_episode_b1(
            session, agent, geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
            boost_logit=boost, episode_id=update_index)
        buf.episodes.append(episode)
        buf.compute_gae()

        rad = _rest_advantage_diag(buf.episodes[0])
        ev = _explained_variance(buf.episodes[0]["values"], buf.episodes[0]["returns"])

        ppo_stats = agent.update(buf, epochs=C.PPO_EPOCHS)

        total_recovery_events += ep_diag["recovery_events"]
        total_recovery += ep_diag["recovery_total"]
        if ep_diag["max_rest_run"] > best_max_rest_run:
            best_max_rest_run = ep_diag["max_rest_run"]
        agent.total_steps += C.STEPS

        row = {
            "update": int(update_num), "boost_logit": float(boost),
            "mean_return": float(ep_diag["total_reward"]),
            "recovery": float(ep_diag["recovery_total"]),
            "recovery_events": int(ep_diag["recovery_events"]),
            "max_rest_run": int(ep_diag["max_rest_run"]),
            "qualifying_rest_runs": int(ep_diag["qualifying_rest_runs"]),
            "rest_steps": int(ep_diag["rest_steps"]),
            "eligible_steps": int(ep_diag["eligible_steps"]),
            "mean_advantage_rest": rad["mean_advantage_rest"],
            "mean_advantage_non_rest": rad["mean_advantage_non_rest"],
            "explained_variance": float(ev),
            "policy_entropy": float(ppo_stats["entropy"]),
            "approx_kl": float(ppo_stats["approx_kl"]),
            "clip_fraction": ppo_stats["clip_fraction"],
            "actor_loss": float(ppo_stats["actor_loss"]),
            "critic_loss": float(ppo_stats["critic_loss"]),
            "reconstruction_max_error": float(
                ppo_stats["reconstruction"]["max_log_prob_error"]),
        }
        history.append(row)
        print(
            f"  B1 s{seed} u{update_num}/{updates} ret={row['mean_return']:.2f} "
            f"rec={row['recovery']:.3f} maxrun={row['max_rest_run']} "
            f"qual={row['qualifying_rest_runs']} boost={boost:.2f} "
            f"ent={row['policy_entropy']:.3f} advREST={row['mean_advantage_rest']}",
            flush=True)

        if update_num % C.CHECKPOINT_EVERY == 0 or update_num == updates:
            cp = os.path.join(checkpoint_dir, f"b1_s{seed}_u{update_num:03d}.pt")
            agent.save_checkpoint(cp, training_config={"seed": seed, "approach": "B1"})

    final_cp = os.path.join(checkpoint_dir, f"b1_s{seed}_final.pt")
    agent.save_checkpoint(final_cp, training_config={"seed": seed, "approach": "B1"})

    return {
        "seed": int(seed), "approach": "B1", "history": history,
        "final_checkpoint": final_cp,
        "best_max_rest_run": int(best_max_rest_run),
        "total_recovery_events": int(total_recovery_events),
        "total_recovery": float(total_recovery),
        "qualifying_sequence_found": bool(best_max_rest_run >= C.QUALIFYING_REST),
    }


# ============================================================ APPROACH B2
class DurationActor(nn.Module):
    """
    LSTM actor that selects both action and duration.
    Output: action_logits (6) + duration_logits (6) = 12 total.
    Duration levels: B2_DURATIONS = (1, 8, 16, 32, 64, 128).
    """

    def __init__(self, observation_dim: int = 32, hidden_dim: int = 64,
                 n_actions: int = 6, n_durations: int = 6):
        super().__init__()
        self.observation_dim = int(observation_dim)
        self.hidden_dim = int(hidden_dim)
        self.n_actions = int(n_actions)
        self.n_durations = int(n_durations)
        self.lstm = nn.LSTM(input_size=observation_dim, hidden_size=hidden_dim,
                            num_layers=1, batch_first=True)
        self.action_head = nn.Linear(hidden_dim, n_actions)
        self.duration_head = nn.Linear(hidden_dim, n_durations)
        nn.init.xavier_uniform_(self.action_head.weight)
        nn.init.zeros_(self.action_head.bias)
        nn.init.xavier_uniform_(self.duration_head.weight)
        nn.init.zeros_(self.duration_head.bias)

    def initial_state(self, batch: int = 1, device=None):
        dev = self.action_head.weight.device if device is None else device
        return (torch.zeros(1, batch, self.hidden_dim, device=dev),
                torch.zeros(1, batch, self.hidden_dim, device=dev))

    def forward(self, observation, hidden_state):
        t = observation
        if not isinstance(t, torch.Tensor):
            t = torch.as_tensor(np.asarray(observation), dtype=torch.float32)
        if t.dim() == 1:
            t = t.view(1, 1, -1); squeeze = "single"
        elif t.dim() == 2:
            t = t.unsqueeze(1); squeeze = "batch"
        else:
            squeeze = None
        output, next_state = self.lstm(t, hidden_state)
        action_logits = self.action_head(output)
        duration_logits = self.duration_head(output)
        if squeeze == "single":
            action_logits = action_logits.view(-1)
            duration_logits = duration_logits.view(-1)
        elif squeeze == "batch":
            action_logits = action_logits.squeeze(1)
            duration_logits = duration_logits.squeeze(1)
        return action_logits, duration_logits, next_state


def collect_episode_b2(session, actor: DurationActor, critic: LSTMCritic, *,
                       geometry: str, starts, episode_id: int) -> tuple:
    """
    Decision-epoch collection for B2. At each boundary the policy selects
    (action, duration). The action runs for `duration` environment steps.
    PPO transitions are at decision boundaries only.
    """
    actor_state = actor.initial_state(1)
    critic_state = critic.initial_state(1)
    obs = np.array(session.reset(geometry, starts)[0], dtype=np.float32)

    transitions = []  # list of dicts for PPO
    all_records, all_actions, all_rewards = [], [], []
    total_steps = 0
    done = False

    while total_steps < C.STEPS and not done:
        obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
        with torch.no_grad():
            a_logits, d_logits, next_actor = actor(obs_t, actor_state)
            value, next_critic = critic(obs_t, critic_state)
            a_dist = Categorical(logits=a_logits)
            d_dist = Categorical(logits=d_logits)
            action_idx = int(a_dist.sample().item())
            dur_idx = int(d_dist.sample().item())
            duration = int(C.B2_DURATIONS[dur_idx])
            log_prob_action = float(a_dist.log_prob(torch.tensor(action_idx)).item())
            log_prob_duration = float(d_dist.log_prob(torch.tensor(dur_idx)).item())
            log_prob = log_prob_action + log_prob_duration
            val_scalar = float(value.reshape(-1)[0].item())

        # Save state before this decision
        ah_np, ac_np = state_to_numpy(actor_state)
        ch_np, cc_np = state_to_numpy(critic_state)
        obs_at_boundary = obs.copy()

        # Execute for `duration` steps (or until horizon)
        segment_rewards = []
        steps_executed = 0
        for _ in range(duration):
            if total_steps >= C.STEPS or done:
                break
            next_obs_arr, step_rewards, done, recs = session.step([action_idx])
            rec = recs[0]
            reward = float(step_rewards[0])
            segment_rewards.append(reward)
            all_records.append(rec)
            all_actions.append(action_idx)
            all_rewards.append(reward)
            total_steps += 1
            steps_executed += 1
            obs = np.array(next_obs_arr[0], dtype=np.float32)

        if not segment_rewards:
            break

        # Discounted segment reward
        seg_reward = sum(C.GAMMA ** j * r for j, r in enumerate(segment_rewards))
        gamma_eff = C.GAMMA ** steps_executed
        is_done = bool(done or total_steps >= C.STEPS)

        transitions.append({
            "observation": obs_at_boundary,
            "action": action_idx,
            "duration_idx": dur_idx,
            "duration": duration,
            "log_prob": log_prob,
            "reward": seg_reward,
            "value": val_scalar,
            "done": is_done,
            "truncated": False,
            "gamma_eff": gamma_eff,
            "actor_h": ah_np, "actor_c": ac_np,
            "critic_h": ch_np, "critic_c": cc_np,
        })
        actor_state = next_actor
        critic_state = next_critic

    diag = _ep_diag(all_records, all_actions)
    diag["total_reward"] = float(sum(all_rewards))
    diag["n_decisions"] = int(len(transitions))
    return transitions, all_records, all_actions, all_rewards, diag


def _b2_ppo_update(actor: DurationActor, critic: LSTMCritic,
                   actor_opt, critic_opt, transitions: list,
                   *, epochs: int = 4) -> dict:
    """PPO update for B2 decision-epoch transitions."""
    # GAE with per-transition gamma_eff
    rewards = np.array([t["reward"] for t in transitions], dtype=np.float64)
    values = np.array([t["value"] for t in transitions], dtype=np.float64)
    dones = np.array([float(t["done"]) for t in transitions], dtype=np.float64)
    # Simple GAE: each transition is a segment, gamma already applied to reward
    # Use gamma_eff per transition. We approximate: standard backward pass.
    adv = np.zeros(len(transitions), dtype=np.float64)
    last_gae = 0.0
    for i in reversed(range(len(transitions))):
        g = transitions[i]["gamma_eff"]
        done_i = float(transitions[i]["done"])
        next_v = 0.0 if done_i else (values[i + 1] if i + 1 < len(values) else 0.0)
        delta = rewards[i] + g * next_v - values[i]
        last_gae = delta + g * C.LAM * (1.0 - done_i) * last_gae
        adv[i] = last_gae
    returns = adv + values

    adv_norm = (adv - adv.mean()) / (adv.std() + 1e-8)
    actor_loss_val = critic_loss_val = entropy_val = kl_val = 0.0
    clip_hits = clip_total = 0.0

    for _ in range(epochs):
        order = np.random.permutation(len(transitions))
        for idx in order:
            t = transitions[int(idx)]
            obs_t = torch.as_tensor(t["observation"], dtype=torch.float32).unsqueeze(0)
            ah = torch.as_tensor(t["actor_h"], dtype=torch.float32).view(1, 1, -1)
            ac = torch.as_tensor(t["actor_c"], dtype=torch.float32).view(1, 1, -1)
            ch = torch.as_tensor(t["critic_h"], dtype=torch.float32).view(1, 1, -1)
            cc = torch.as_tensor(t["critic_c"], dtype=torch.float32).view(1, 1, -1)
            action_t = torch.tensor(t["action"], dtype=torch.long)
            dur_t = torch.tensor(t["duration_idx"], dtype=torch.long)
            old_lp = torch.tensor(float(t["log_prob"]), dtype=torch.float32)
            adv_t = torch.tensor(float(adv_norm[int(idx)]), dtype=torch.float32)
            ret_t = torch.tensor(float(returns[int(idx)]), dtype=torch.float32)

            val_pred, _ = critic(obs_t, (ch, cc))
            crit_loss = (val_pred.reshape(-1)[0] - ret_t) ** 2
            critic_opt.zero_grad(); crit_loss.backward()
            nn.utils.clip_grad_norm_(critic.parameters(), C.GRAD_CLIP)
            critic_opt.step()

            a_logits, d_logits, _ = actor(obs_t, (ah, ac))
            a_lp = Categorical(logits=a_logits).log_prob(action_t.unsqueeze(0)).squeeze()
            d_lp = Categorical(logits=d_logits).log_prob(dur_t.unsqueeze(0)).squeeze()
            new_lp = a_lp + d_lp
            ratio = torch.exp(new_lp - old_lp)
            surr = torch.min(ratio * adv_t,
                             torch.clamp(ratio, 1 - C.CLIP_EPSILON,
                                         1 + C.CLIP_EPSILON) * adv_t)
            ent = (Categorical(logits=a_logits).entropy() +
                   Categorical(logits=d_logits).entropy()).mean() * 0.5
            a_loss = -surr - C.ENTROPY_COEFF * ent
            actor_opt.zero_grad(); a_loss.backward()
            nn.utils.clip_grad_norm_(actor.parameters(), C.GRAD_CLIP)
            actor_opt.step()

            actor_loss_val = float(a_loss.item())
            critic_loss_val = float(crit_loss.item())
            entropy_val = float(ent.item())
            kl_val = float((old_lp - new_lp).item())
            outside = float(abs(float(ratio.item()) - 1.0) > C.CLIP_EPSILON)
            clip_hits += outside; clip_total += 1.0

    return {
        "actor_loss": float(actor_loss_val),
        "critic_loss": float(critic_loss_val),
        "entropy": float(entropy_val),
        "approx_kl": float(kl_val),
        "clip_fraction": float(clip_hits / clip_total) if clip_total > 0 else None,
    }


def train_b2(session, seed: int, *, updates: int, checkpoint_dir: str) -> dict:
    """Full B2 training loop with duration-parameterized actions."""
    os.makedirs(checkpoint_dir, exist_ok=True)
    torch.manual_seed(int(seed))
    np.random.seed(int(seed))
    actor = DurationActor(C.OBS_DIM, C.HIDDEN_DIM, C.N_ACTIONS, C.B2_N_DURATIONS)
    critic = LSTMCritic(C.OBS_DIM, C.HIDDEN_DIM)
    actor_opt = torch.optim.Adam(actor.parameters(), lr=C.LEARNING_RATE)
    critic_opt = torch.optim.Adam(critic.parameters(), lr=C.LEARNING_RATE)

    history = []
    best_max_rest_run = 0
    total_recovery_events = 0
    total_recovery = 0.0

    for update_index in range(int(updates)):
        update_num = update_index + 1
        transitions, records, actions, rewards, ep_diag = collect_episode_b2(
            session, actor, critic,
            geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
            episode_id=update_index)

        if not transitions:
            continue

        ppo_stats = _b2_ppo_update(actor, critic, actor_opt, critic_opt,
                                   transitions, epochs=C.PPO_EPOCHS)
        total_recovery_events += ep_diag["recovery_events"]
        total_recovery += ep_diag["recovery_total"]
        if ep_diag["max_rest_run"] > best_max_rest_run:
            best_max_rest_run = ep_diag["max_rest_run"]

        row = {
            "update": int(update_num),
            "mean_return": float(ep_diag["total_reward"]),
            "recovery": float(ep_diag["recovery_total"]),
            "recovery_events": int(ep_diag["recovery_events"]),
            "max_rest_run": int(ep_diag["max_rest_run"]),
            "qualifying_rest_runs": int(ep_diag["qualifying_rest_runs"]),
            "n_decisions": int(ep_diag.get("n_decisions", 0)),
            "policy_entropy": float(ppo_stats["entropy"]),
            "approx_kl": float(ppo_stats["approx_kl"]),
            "clip_fraction": ppo_stats["clip_fraction"],
        }
        history.append(row)
        print(
            f"  B2 s{seed} u{update_num}/{updates} ret={row['mean_return']:.2f} "
            f"rec={row['recovery']:.3f} maxrun={row['max_rest_run']} "
            f"qual={row['qualifying_rest_runs']} ndec={row['n_decisions']} "
            f"ent={row['policy_entropy']:.3f}",
            flush=True)

        if update_num % C.CHECKPOINT_EVERY == 0 or update_num == updates:
            cp = os.path.join(checkpoint_dir, f"b2_s{seed}_u{update_num:03d}.pt")
            torch.save({"actor": actor.state_dict(), "critic": critic.state_dict(),
                        "actor_opt": actor_opt.state_dict(),
                        "critic_opt": critic_opt.state_dict(),
                        "update": update_num, "seed": seed}, cp)

    final_cp = os.path.join(checkpoint_dir, f"b2_s{seed}_final.pt")
    torch.save({"actor": actor.state_dict(), "critic": critic.state_dict(),
                "update": updates, "seed": seed}, final_cp)

    return {
        "seed": int(seed), "approach": "B2", "history": history,
        "final_checkpoint": final_cp,
        "best_max_rest_run": int(best_max_rest_run),
        "total_recovery_events": int(total_recovery_events),
        "total_recovery": float(total_recovery),
        "qualifying_sequence_found": bool(best_max_rest_run >= C.QUALIFYING_REST),
    }


# ============================================================ STAGE B RUNNER
def run_stage_b(session, results_dir: str) -> dict:
    """Run B1 and B2 for all configured seeds."""
    os.makedirs(results_dir, exist_ok=True)
    results = {}

    for seed in C.STAGE_B_SEEDS:
        print(f"\n[Stage B] B1 seed {seed} ...", flush=True)
        cp_dir = os.path.join(results_dir, f"checkpoints_b1_s{seed}")
        b1_result = train_b1(session, seed=seed,
                             updates=C.STAGE_B_UPDATES, checkpoint_dir=cp_dir)
        b1_path = os.path.join(results_dir, f"stage_b1_seed{seed}.json")
        with open(b1_path, "w") as f:
            json.dump(b1_result, f, cls=_Encoder, indent=2)

        print(f"\n[Stage B] B2 seed {seed} ...", flush=True)
        cp_dir2 = os.path.join(results_dir, f"checkpoints_b2_s{seed}")
        b2_result = train_b2(session, seed=seed,
                             updates=C.STAGE_B_UPDATES, checkpoint_dir=cp_dir2)
        b2_path = os.path.join(results_dir, f"stage_b2_seed{seed}.json")
        with open(b2_path, "w") as f:
            json.dump(b2_result, f, cls=_Encoder, indent=2)

        results[seed] = {"b1": b1_result, "b2": b2_result}

    b1_qual = any(results[s]["b1"]["qualifying_sequence_found"]
                  for s in C.STAGE_B_SEEDS)
    b2_qual = any(results[s]["b2"]["qualifying_sequence_found"]
                  for s in C.STAGE_B_SEEDS)

    aggregate = {
        "stage": "B",
        "seeds": list(C.STAGE_B_SEEDS),
        "b1_any_qualifying": bool(b1_qual),
        "b2_any_qualifying": bool(b2_qual),
        "any_qualifying": bool(b1_qual or b2_qual),
        "best_approach_for_stage_d": "B1" if b1_qual else ("B2" if b2_qual else "none"),
        "b1_best_max_rest_run": int(max(
            results[s]["b1"]["best_max_rest_run"] for s in C.STAGE_B_SEEDS)),
        "b2_best_max_rest_run": int(max(
            results[s]["b2"]["best_max_rest_run"] for s in C.STAGE_B_SEEDS)),
        "classification": (
            "SEQUENCE_GENERATION_SUCCESS"
            if (b1_qual or b2_qual) else
            "SEQUENCE_GENERATION_FAILURE"
        ),
        "results": results,
    }
    agg_path = os.path.join(results_dir, "stage_b_aggregate.json")
    with open(agg_path, "w") as f:
        json.dump(aggregate, f, cls=_Encoder, indent=2)
    return aggregate
