"""
Phase 14H correctness tests.

Run before the campaign. The sequence reconstruction test is the one that
matters most: the PPO update must replay the episode from its stored initial
hidden and cell state in temporal order, or the recurrent policy is only
recurrent in name.
"""
from __future__ import annotations

import os
import tempfile

import numpy as np
import torch

import phase14h_config as C
from phase14h_architecture import (
    LSTMActor,
    LSTMCritic,
    RecurrentPPOAgent,
    SequentialRolloutBuffer,
    gae_episode,
    masked_mean,
    numpy_to_state,
    replay_logits,
    state_to_numpy,
)
from phase14h_trainer import episode_diagnostics, make_agent, rest_spans, run_length_stats


# --------------------------------------------------------------------------- helpers
def _agent(hidden: int = 16, lr: float = 3e-4) -> RecurrentPPOAgent:
    torch.manual_seed(3)
    actor = LSTMActor(observation_dim=C.OBS_DIM, hidden_dim=hidden, n_actions=C.N_ACTIONS)
    critic = LSTMCritic(observation_dim=C.OBS_DIM, hidden_dim=hidden)
    return RecurrentPPOAgent(actor=actor, critic=critic, lr=lr, gamma=C.GAMMA, lam=C.LAM,
                             clip_epsilon=C.CLIP_EPSILON, entropy_coeff=C.ENTROPY_COEFF,
                             value_loss_weight=C.VALUE_LOSS_WEIGHT, grad_clip=C.GRAD_CLIP)


def _synthesise(agent, buffer, *, length: int, episode_id: int, seed: int):
    """Build an episode exactly as collection would, without the environment."""
    rng = np.random.RandomState(seed)
    actor_state, critic_state = agent.initial_states()
    buffer.start_episode(episode_id)
    for t in range(length):
        observation = rng.randn(C.OBS_DIM).astype(np.float32)
        actor_h, actor_c = state_to_numpy(actor_state)
        critic_h, critic_c = state_to_numpy(critic_state)
        out = agent.act(observation, actor_state, critic_state, deterministic=False)
        done = t == length - 1
        buffer.add(
            observation=observation, action=out["action"], log_prob=out["log_prob"],
            reward=float(rng.randn()), value=out["value"], done=done, truncated=False,
            time_limit=done, actor_h=actor_h, actor_c=actor_c,
            critic_h=critic_h, critic_c=critic_c)
        actor_state = out["next_actor_state"]
        critic_state = out["next_critic_state"]
    return buffer.end_episode()


def _reference_gae(rewards, values, dones, truncations, gamma, lam):
    """Independent forward-form GAE: discounted sum of future TD residuals."""
    rewards = np.asarray(rewards, dtype=np.float64)
    values = np.asarray(values, dtype=np.float64)
    dones = np.asarray(dones, dtype=np.float64)
    truncs = np.asarray(truncations, dtype=np.float64)
    n = len(rewards)
    deltas = np.zeros(n, dtype=np.float64)
    gates = np.zeros(n, dtype=np.float64)
    for t in range(n):
        gate = 1.0 - dones[t] - truncs[t] + dones[t] * truncs[t]
        if dones[t] or truncs[t]:
            next_value = 0.0
        elif t + 1 < n:
            next_value = values[t + 1]
        else:
            next_value = 0.0
        deltas[t] = rewards[t] + gamma * next_value - values[t]
        gates[t] = gate
    advantages = np.zeros(n, dtype=np.float64)
    for t in range(n):
        total = 0.0
        factor = 1.0
        gate_product = 1.0
        for j in range(t, n):
            total += factor * gate_product * deltas[j]
            factor *= gamma * lam
            gate_product *= gates[j]
        advantages[t] = total
    return advantages, advantages + values


def _param_hash(module) -> float:
    return float(sum(float(p.detach().sum()) for p in module.parameters()))


# --------------------------------------------------------------------------- architecture
def test_architecture_shapes():
    actor = LSTMActor(observation_dim=32, hidden_dim=64, n_actions=6)
    critic = LSTMCritic(observation_dim=32, hidden_dim=64)
    state = actor.initial_state(1)
    assert state[0].shape == (1, 1, 64) and state[1].shape == (1, 1, 64)
    obs = np.zeros(32, dtype=np.float32)
    logits, next_state = actor(obs, state)
    assert tuple(logits.shape) == (6,)
    assert next_state[0].shape == (1, 1, 64)
    value, next_critic = critic(obs, critic.initial_state(1))
    assert tuple(value.shape) == () and np.isfinite(float(value))
    assert next_critic[0].shape == (1, 1, 64)

    sequence = torch.zeros(2, 5, 32)
    seq_logits, seq_state = actor(sequence, actor.initial_state(2))
    assert tuple(seq_logits.shape) == (2, 5, 6)
    assert seq_state[0].shape == (1, 2, 64)
    seq_values, _ = critic(sequence, critic.initial_state(2))
    assert tuple(seq_values.shape) == (2, 5)

    actor_ids = {id(p) for p in actor.parameters()}
    critic_ids = {id(p) for p in critic.parameters()}
    assert actor_ids.isdisjoint(critic_ids), "actor and critic share parameters"


def test_single_step_matches_sequence():
    torch.manual_seed(1)
    actor = LSTMActor(observation_dim=32, hidden_dim=32, n_actions=6)
    observations = torch.randn(1, 7, 32)
    sequence_logits, _ = actor(observations, actor.initial_state(1))
    state = actor.initial_state(1)
    step_logits = []
    for t in range(7):
        logits, state = actor(observations[:, t, :], state)
        step_logits.append(logits)
    stacked = torch.stack(step_logits, dim=1)
    assert torch.allclose(sequence_logits, stacked, atol=1e-5), \
        "single-step and full-sequence LSTM paths disagree"


def test_hidden_state_lifecycle():
    torch.manual_seed(2)
    agent = _agent(hidden=16)
    state0 = agent.initial_states()
    assert torch.all(state0[0][0] == 0) and torch.all(state0[0][1] == 0)
    assert torch.all(state0[1][0] == 0) and torch.all(state0[1][1] == 0)

    obs = np.ones(32, dtype=np.float32)
    out = agent.act(obs, state0[0], state0[1])
    next_h = out["next_actor_state"][0]
    assert float(torch.norm(next_h)) > 0.0, "hidden state did not advance"
    assert not torch.allclose(out["next_critic_state"][0], torch.zeros_like(next_h))

    fresh = agent.initial_states()
    assert torch.all(fresh[0][0] == 0) and torch.all(fresh[0][1] == 0)

    # A second episode must not inherit the first episode's state.
    buffer = SequentialRolloutBuffer(C.OBS_DIM, C.N_ACTIONS, 16, C.GAMMA, C.LAM)
    first = _synthesise(agent, buffer, length=5, episode_id=0, seed=10)
    second = _synthesise(agent, buffer, length=5, episode_id=1, seed=11)
    assert np.all(first["actor_h"][0] == 0.0)
    assert np.all(second["actor_h"][0] == 0.0), "hidden state leaked across episodes"
    assert np.all(second["critic_h"][0] == 0.0), "critic state leaked across episodes"
    assert first["episode_id"] == 0 and second["episode_id"] == 1


def test_batched_episodes_are_independent():
    torch.manual_seed(4)
    actor = LSTMActor(observation_dim=32, hidden_dim=24, n_actions=6)
    a = torch.randn(1, 6, 32)
    b = torch.randn(1, 6, 32)
    batched, _ = actor(torch.cat([a, b], dim=0), actor.initial_state(2))
    first, _ = actor(a, actor.initial_state(1))
    second, _ = actor(b, actor.initial_state(1))
    assert torch.allclose(batched[0], first[0], atol=1e-6)
    assert torch.allclose(batched[1], second[0], atol=1e-6)


# --------------------------------------------------------------------------- buffer
def test_buffer_temporal_order_and_markers():
    buffer = SequentialRolloutBuffer(C.OBS_DIM, C.N_ACTIONS, 8, C.GAMMA, C.LAM)
    buffer.start_episode(7)
    hidden = np.zeros(8, dtype=np.float32)
    for t in range(4):
        obs = np.full(C.OBS_DIM, t, dtype=np.float32)
        buffer.add(observation=obs, action=t % 6, log_prob=-0.1 * t, reward=float(t),
                   value=0.5 * t, done=(t == 3), truncated=False, time_limit=(t == 3),
                   actor_h=hidden, actor_c=hidden, critic_h=hidden + t,
                   critic_c=hidden)
    episode = buffer.end_episode()
    assert episode["episode_id"] == 7
    assert [int(x) for x in episode["observations"][:, 0]] == [0, 1, 2, 3]
    assert [int(x) for x in episode["actions"]] == [0, 1, 2, 3]
    assert bool(episode["episode_starts"][0]) and not bool(episode["episode_starts"][1:].any())
    assert bool(episode["dones"][-1]) and not bool(episode["truncations"].any())
    assert np.allclose(episode["critic_h"][:, 0], [0, 1, 2, 3])

    # Terminal and truncated final flags are both supported and distinguished.
    buffer.start_episode(8)
    for t in range(2):
        buffer.add(observation=np.zeros(C.OBS_DIM), action=0, log_prob=0.0, reward=1.0,
                   value=0.0, done=False, truncated=(t == 1), time_limit=False,
                   actor_h=hidden, actor_c=hidden, critic_h=hidden, critic_c=hidden)
    trunc = buffer.end_episode()
    assert bool(trunc["truncations"][-1]) and not bool(trunc["dones"][-1])

    buffer.start_episode(9)
    for t in range(2):
        buffer.add(observation=np.zeros(C.OBS_DIM), action=0, log_prob=0.0, reward=1.0,
                   value=0.0, done=(t == 1), truncated=False, time_limit=(t == 1),
                   actor_h=hidden, actor_c=hidden, critic_h=hidden, critic_c=hidden)
    term = buffer.end_episode()
    assert bool(term["dones"][-1]) and not bool(term["truncations"][-1])


# --------------------------------------------------------------------------- GAE
def test_gae_matches_reference():
    rng = np.random.RandomState(0)
    rewards = rng.randn(9)
    values = rng.randn(9)
    dones = np.zeros(9)
    truncs = np.zeros(9)
    dones[-1] = 1.0
    adv, ret = gae_episode(rewards, values, dones, truncs, gamma=C.GAMMA, lam=C.LAM)
    ref_adv, ref_ret = _reference_gae(rewards, values, dones, truncs, C.GAMMA, C.LAM)
    assert np.allclose(adv, ref_adv, atol=1e-9)
    assert np.allclose(ret, ref_ret, atol=1e-9)

    # Truncation stops the recursion exactly like a terminal for GAE here.
    truncs2 = truncs.copy()
    truncs2[-1] = 1.0
    dones2 = np.zeros(9)
    adv2, _ = gae_episode(rewards, values, dones2, truncs2, gamma=C.GAMMA, lam=C.LAM)
    assert np.allclose(adv2, adv, atol=1e-9)


def test_gae_matches_repaired_buffer():
    from ppo_architecture_repaired import RolloutBuffer
    rng = np.random.RandomState(1)
    n = 7
    rewards = rng.randn(n).astype(np.float32)
    values = rng.randn(n).astype(np.float32)
    buffer = RolloutBuffer(C.OBS_DIM, C.N_ACTIONS, n, gamma=C.GAMMA, lam=C.LAM, estimator="gae")
    for t in range(n):
        buffer.add(np.zeros(C.OBS_DIM), 0, 0.0, rewards[t], values[t],
                   done=(t == n - 1), truncated=False)
    ref_adv, ref_ret = buffer.compute_advantages_and_returns(last_value=0.0)
    dones = np.zeros(n)
    dones[-1] = 1.0
    adv, ret = gae_episode(rewards, values, dones, np.zeros(n), gamma=C.GAMMA, lam=C.LAM)
    assert np.allclose(adv, ref_adv, atol=1e-4), "GAE disagrees with the repaired buffer"
    assert np.allclose(ret, ref_ret, atol=1e-4)


def test_gae_no_cross_episode_leakage():
    gamma, lam = 0.99, 0.95
    rng = np.random.RandomState(2)
    rewards_a, values_a = rng.randn(5), rng.randn(5)
    rewards_b, values_b = rng.randn(5), rng.randn(5)
    adv_a, _ = gae_episode(rewards_a, values_a, [0, 0, 0, 0, 1], [0] * 5, gamma=gamma, lam=lam)
    adv_b, _ = gae_episode(rewards_b, values_b, [0, 0, 0, 0, 1], [0] * 5, gamma=gamma, lam=lam)
    # Concatenation without a boundary lets episode B's value leak into episode A.
    joined_rewards = np.concatenate([rewards_a, rewards_b])
    joined_values = np.concatenate([values_a, values_b])
    joined_dones = np.zeros(10)
    joined_dones[-1] = 1.0
    adv_joined, _ = gae_episode(joined_rewards, joined_values, joined_dones, np.zeros(10),
                                gamma=gamma, lam=lam)
    assert not np.allclose(adv_joined[:5], adv_a, atol=1e-6), \
        "the test did not actually exercise boundary leakage"
    per_episode = np.concatenate([adv_a, adv_b])
    assert not np.allclose(adv_joined, per_episode, atol=1e-6)


# --------------------------------------------------------------------------- masks
def test_padding_and_masks():
    torch.manual_seed(5)
    actor = LSTMActor(observation_dim=32, hidden_dim=16, n_actions=6)
    valid = torch.randn(1, 4, 32)
    padded = torch.cat([valid, torch.randn(1, 3, 32)], dim=1)
    seq_logits, _ = replay_logits(actor, valid, actor.initial_state(1))
    pad_logits, _ = replay_logits(actor, padded, actor.initial_state(1))
    assert torch.allclose(seq_logits, pad_logits[:, :4], atol=1e-6), \
        "padding changed valid recurrent logits"

    values = torch.tensor([1.0, 2.0, 3.0, 99.0])
    mask = torch.tensor([1.0, 1.0, 1.0, 0.0])
    assert abs(float(masked_mean(values, mask)) - 2.0) < 1e-6
    try:
        masked_mean(values, torch.zeros(4))
    except ValueError:
        pass
    else:
        raise AssertionError("all-zero mask must raise, not silently return zero")


# --------------------------------------------------------------------------- PPO update
def test_recurrent_update_reconstruction_and_finiteness():
    agent = _agent(hidden=16)
    buffer = SequentialRolloutBuffer(C.OBS_DIM, C.N_ACTIONS, 16, C.GAMMA, C.LAM)
    _synthesise(agent, buffer, length=6, episode_id=0, seed=20)
    _synthesise(agent, buffer, length=5, episode_id=1, seed=21)
    before = _param_hash(agent.actor)
    stats = agent.update(buffer, epochs=2)
    after = _param_hash(agent.actor)
    assert stats["reconstruction"]["max_log_prob_error"] < 1e-4
    assert stats["reconstruction"]["max_value_error"] < 1e-4
    for key in ("actor_loss", "critic_loss", "entropy", "approx_kl",
                "actor_grad_norm", "critic_grad_norm", "ratio_abs_max"):
        assert np.isfinite(stats[key]), f"{key} is not finite"
    assert float(stats["ratio_abs_max"]) >= 1.0 - 1e-6
    assert after != before, "the actor did not update"
    assert agent.last_episode_order is not None
    assert sorted(agent.last_episode_order) == list(range(len(buffer.episodes)))
    assert all(0 <= i < len(buffer.episodes) for i in agent.last_episode_order)

    # Advantages are finite, per-episode, and normalised only for the loss.
    for episode in buffer.episodes:
        assert np.isfinite(episode["advantages"]).all()
        assert np.isfinite(episode["returns"]).all()
        assert "advantages_normalized" in episode


def test_temporal_replay_is_not_timestep_shuffled():
    torch.manual_seed(6)
    actor = LSTMActor(observation_dim=32, hidden_dim=16, n_actions=6)
    observations = torch.randn(1, 9, 32)
    ordered, _ = replay_logits(actor, observations, actor.initial_state(1))
    shuffled_obs = observations[:, torch.randperm(9), :]
    # Replaying shuffled observations from h0 is a different computation.
    shuffled, _ = replay_logits(actor, shuffled_obs, actor.initial_state(1))
    assert not torch.allclose(ordered, shuffled, atol=1e-4), \
        "shuffled timesteps produced the same logits; temporal order is not exercised"


# --------------------------------------------------------------------------- checkpoint
def test_checkpoint_roundtrip():
    agent = _agent(hidden=16)
    buffer = SequentialRolloutBuffer(C.OBS_DIM, C.N_ACTIONS, 16, C.GAMMA, C.LAM)
    _synthesise(agent, buffer, length=4, episode_id=0, seed=30)
    agent.update(buffer, epochs=1)
    obs = np.zeros(C.OBS_DIM, dtype=np.float32)
    with torch.no_grad():
        logits_before, _ = agent.actor(obs, agent.initial_states()[0])
    directory = tempfile.mkdtemp(prefix="phase14h_test_")
    path = os.path.join(directory, "checkpoint.pt")
    agent.save_checkpoint(path, training_config={"test": True})

    fresh = _agent(hidden=16)
    info = fresh.load_checkpoint(path)
    assert info["update_count"] == agent.update_count
    with torch.no_grad():
        logits_after, _ = fresh.actor(obs, fresh.initial_states()[0])
    assert torch.allclose(logits_before, logits_after, atol=1e-6)
    for key, value in agent.actor.state_dict().items():
        assert torch.allclose(value, fresh.actor.state_dict()[key], atol=1e-7)
    assert set(agent.actor_optimizer.state_dict()["state"]) == set(
        fresh.actor_optimizer.state_dict()["state"])


# --------------------------------------------------------------------------- source guard
def test_no_external_wrapper_in_sources():
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("phase14h_architecture.py", "phase14h_trainer.py", "phase14h_evaluation.py"):
        with open(os.path.join(here, name), "r", encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("Explorer(", "sticky_p", "from exploration import",
                          "import exploration"):
            assert forbidden not in source, f"{name} references {forbidden}"


# --------------------------------------------------------------------------- evaluation
def test_short_environment_evaluation():
    from phase14_env import ProductionSession
    from phase14h_evaluation import evaluate_seed
    torch.manual_seed(7)
    session = ProductionSession(seed=0, max_steps=8)
    agent = make_agent(seed=0)
    record = evaluate_seed(
        session, agent, seed=0, geometry=C.TRAIN_GEOMETRY,
        starts=C.TRAIN_START, held_out_geometries=(), episodes=1,
        check_determinism=True)
    for name in ("intact", "zeroed", "permuted", "m_ablation", "local_harvest"):
        assert name in record["conditions"], f"missing condition {name}"
    assert record["conditions"]["intact"]["hidden_state_reset_at_start"] is True
    assert record["determinism"]["repeat_actions_match"] is True, \
        "deterministic argmax evaluation is not reproducible"
    assert record["conditions"]["local_harvest"]["aggregate"]["total"] >= 0.0
    assert record["flags"]["wrapper_absent"] is True


# --------------------------------------------------------------------------- diagnostics
def test_rest_run_diagnostics():
    actions = [1, 1, 1, 3, 1, 1, 0]
    spans = rest_spans(actions)
    assert spans == [(0, 3), (4, 6)]
    stats = run_length_stats([3, 2])
    assert stats["count"] == 2 and stats["max"] == 3 and stats["mean"] == 2.5
    assert stats["qualifying_ge76"] == 0
    records = [{"A_here": 0.1, "M_here": 0.0, "recovery": 0.0,
                "recovery_eligible": False} for _ in actions]
    diag = episode_diagnostics(records, actions, [0.1] * len(actions), [1.0] * len(actions))
    assert diag["rest_steps"] == 5 and diag["harvest_steps"] == 1
    assert diag["max_rest_run"] == 3


# --------------------------------------------------------------------------- runner
TESTS = (
    ("architecture_shapes", test_architecture_shapes),
    ("single_step_matches_sequence", test_single_step_matches_sequence),
    ("hidden_state_lifecycle", test_hidden_state_lifecycle),
    ("batched_episodes_are_independent", test_batched_episodes_are_independent),
    ("buffer_temporal_order_and_markers", test_buffer_temporal_order_and_markers),
    ("gae_matches_reference", test_gae_matches_reference),
    ("gae_matches_repaired_buffer", test_gae_matches_repaired_buffer),
    ("gae_no_cross_episode_leakage", test_gae_no_cross_episode_leakage),
    ("padding_and_masks", test_padding_and_masks),
    ("recurrent_update_reconstruction", test_recurrent_update_reconstruction_and_finiteness),
    ("temporal_replay_not_shuffled", test_temporal_replay_is_not_timestep_shuffled),
    ("checkpoint_roundtrip", test_checkpoint_roundtrip),
    ("no_external_wrapper", test_no_external_wrapper_in_sources),
    ("rest_run_diagnostics", test_rest_run_diagnostics),
    ("short_environment_evaluation", test_short_environment_evaluation),
)


def run_all() -> bool:
    failures = []
    for name, function in TESTS:
        try:
            function()
        except Exception as exc:  # noqa: BLE001 - the test runner must report every failure
            failures.append((name, repr(exc)))
            print(f"FAIL {name}: {exc}", flush=True)
        else:
            print(f"PASS {name}", flush=True)
    if failures:
        print(f"{len(failures)} test(s) failed", flush=True)
        return False
    print(f"all {len(TESTS)} tests passed", flush=True)
    return True


if __name__ == "__main__":
    raise SystemExit(0 if run_all() else 1)
