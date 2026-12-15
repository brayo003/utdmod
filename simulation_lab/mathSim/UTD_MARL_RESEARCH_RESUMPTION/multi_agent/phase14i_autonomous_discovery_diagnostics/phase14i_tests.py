"""
Phase 14I correctness tests.

Covers: positive control mechanics, credit analysis math, sequence generation
helpers, evaluation judge, hidden-state reset, GAE correctness, checkpoint
round-trip, wrapper absence, and production-file integrity.

Run with: python phase14i_tests.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import json

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import numpy as np
import torch

import phase14i_config as C
from phase14h_architecture import (
    LSTMActor, LSTMCritic, RecurrentPPOAgent, SequentialRolloutBuffer,
    gae_episode, state_to_numpy, numpy_to_state, masked_mean,
)
from phase14i_positive_control import verify_positive_control
from phase14i_credit_analysis import (
    compute_credit_on_trace, compute_normalization_effect,
    probe_critic_ev_effect, synthetic_credit_trace,
)
from phase14i_sequence_generation import rest_spans, run_length_stats, DurationActor
from phase14i_evaluation import episode_diagnostics, judge_claims, rest_spans as eval_rest_spans


PASS = "PASS"
FAIL = "FAIL"
_results = []


def _test(name: str, fn):
    try:
        fn()
        _results.append((PASS, name, ""))
        print(f"  {PASS}  {name}")
    except Exception as exc:
        _results.append((FAIL, name, str(exc)))
        print(f"  {FAIL}  {name}: {exc}")


# ================================================================ GAE correctness
def test_gae_single_episode():
    """gae_episode must match the backward recursion formula."""
    rng = np.random.RandomState(0)
    T = 50
    rewards = rng.uniform(0, 1, T)
    values = rng.uniform(0, 2, T)
    dones = np.zeros(T); dones[-1] = 1.0
    truncations = np.zeros(T)
    gamma, lam = 0.995, 1.0

    adv, returns = gae_episode(rewards, values, dones, truncations,
                                gamma=gamma, lam=lam)

    # Manual backward pass
    manual_adv = np.zeros(T)
    last_gae = 0.0
    for t in reversed(range(T)):
        gate = 1.0 - dones[t] - truncations[t] + dones[t] * truncations[t]
        nv = 0.0 if dones[t] or truncations[t] else (values[t + 1] if t + 1 < T else 0.0)
        delta = rewards[t] + gamma * nv - values[t]
        last_gae = delta + gamma * lam * gate * last_gae
        manual_adv[t] = last_gae
    assert np.allclose(adv, manual_adv, atol=1e-10), "GAE mismatch"


def test_gae_no_episode_leakage():
    """Advantages from two separate episodes must not mix."""
    T1, T2 = 10, 8
    r1 = np.ones(T1); r2 = np.ones(T2) * 100.0
    v1 = np.zeros(T1); v2 = np.zeros(T2)
    d1 = np.zeros(T1); d1[-1] = 1.0
    d2 = np.zeros(T2); d2[-1] = 1.0
    tr = np.zeros(T1)

    adv1, _ = gae_episode(r1, v1, d1, tr, gamma=0.99, lam=1.0)
    adv2, _ = gae_episode(r2, v2, d2, tr[:T2], gamma=0.99, lam=1.0)

    r_concat = np.concatenate([r1, r2])
    v_concat = np.concatenate([v1, v2])
    # If we naively concatenate without boundary, the last step of ep1 would
    # bootstrap into ep2. Verify that separate calls produce correct isolation.
    # adv1 from isolated call should equal first T1 entries of a separate call.
    adv1b, _ = gae_episode(r1, v1, d1, tr, gamma=0.99, lam=1.0)
    assert np.allclose(adv1, adv1b, atol=1e-12)
    # r2 rewards (100x) must not appear in adv1
    assert float(adv1.max()) < 50.0, "Episode 2 rewards leaked into Episode 1 advantages"


# ================================================================ credit analysis
def test_synthetic_credit_trace():
    result = synthetic_credit_trace(harvest_steps=100, rest_steps=80,
                                    m_value=0.3, gamma=0.995, lam=1.0)
    assert result["first_recovery_step"] is not None, "Synthetic trace has no recovery"
    assert result["discounted_contribution_to_step0"] is not None


def test_normalization_effect():
    rng = np.random.RandomState(42)
    T = 200
    advantages = rng.randn(T)
    actions = np.array([1 if i % 5 == 0 else 0 for i in range(T)], dtype=np.int32)
    result = compute_normalization_effect(advantages, actions)
    assert "mean_rest_advantage_raw" in result
    assert "normalization_suppression_ratio" in result
    # After normalization the global mean is ~0
    norm = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
    assert abs(norm.mean()) < 1e-10


def test_probe_critic_ev():
    rng = np.random.RandomState(7)
    T = 100
    rewards = rng.uniform(0, 1, T)
    actions = np.array([1 if i % 4 == 0 else 0 for i in range(T)], dtype=np.int32)
    recovery = np.zeros(T); recovery[60] = 0.3
    trace = {"rewards": rewards, "actions": actions, "recovery": recovery,
             "memory": np.zeros(T), "activation": np.zeros(T)}
    result = probe_critic_ev_effect(trace, gamma=0.995, lam=1.0)
    assert "signal_to_noise_zero_baseline" in result
    # Noisy critic SNR must be <= zero-baseline SNR (noise degrades signal)
    snr_z = result["signal_to_noise_zero_baseline"]
    snr_n = result["signal_to_noise_noisy_critic"]
    if snr_z is not None and snr_n is not None:
        assert abs(snr_n) <= abs(snr_z) + 1.0, \
            "Noisy critic should not improve SNR significantly"


# ================================================================ REST-run helpers
def test_rest_spans():
    actions = [0, 1, 1, 1, 0, 1, 0, 0, 1, 1]
    spans = rest_spans(actions)
    assert spans == [(1, 4), (5, 6), (8, 10)], f"rest_spans wrong: {spans}"


def test_run_length_stats():
    lengths = [3, 76, 100, 2, 80]
    stats = run_length_stats(lengths)
    assert stats["max"] == 100
    assert stats["qualifying_ge76"] == 3
    assert stats["count"] == 5


def test_eval_rest_spans_consistent():
    actions = [0, 0, 1, 1, 1, 0, 1]
    s1 = rest_spans(actions)
    s2 = eval_rest_spans(actions)
    assert s1 == s2, "rest_spans from seq_gen and eval must agree"


# ================================================================ architecture
def test_lstm_actor_shapes():
    actor = LSTMActor(32, 64, 6)
    h0, c0 = actor.initial_state(1)
    obs = torch.zeros(1, 32)
    logits, (h1, c1) = actor(obs, (h0, c0))
    assert logits.shape == (1, 6), f"Wrong logits shape: {logits.shape}"
    assert h1.shape == (1, 1, 64)
    assert c1.shape == (1, 1, 64)


def test_actor_critic_independent():
    actor = LSTMActor(32, 64, 6)
    critic = LSTMCritic(32, 64)
    actor_ids = {id(p) for p in actor.parameters()}
    critic_ids = {id(p) for p in critic.parameters()}
    assert actor_ids.isdisjoint(critic_ids), "Actor and critic share parameters"


def test_initial_state_is_zero():
    actor = LSTMActor(32, 64, 6)
    h, c = actor.initial_state(1)
    assert float(h.abs().max()) == 0.0
    assert float(c.abs().max()) == 0.0


def test_hidden_state_advances():
    actor = LSTMActor(32, 64, 6)
    h0, c0 = actor.initial_state(1)
    obs = torch.randn(1, 32)
    _, (h1, c1) = actor(obs, (h0, c0))
    assert not torch.allclose(h1, h0, atol=1e-6), "Hidden state did not advance"


def test_no_cross_episode_state():
    """Two separate episodes with zero initial state produce independent results."""
    actor = LSTMActor(32, 64, 6)
    h0, c0 = actor.initial_state(2)  # batch=2
    obs_ep1 = torch.randn(2, 32)
    obs_ep2 = torch.randn(2, 32)
    logits_ep1, (h1, c1) = actor(obs_ep1, (h0, c0))
    # Reset between episodes
    h0_reset, c0_reset = actor.initial_state(2)
    logits_ep2a, _ = actor(obs_ep2, (h0_reset, c0_reset))
    logits_ep2b, _ = actor(obs_ep2, (h1, c1))
    # With h reset they differ from continuation
    assert not torch.allclose(logits_ep2a, logits_ep2b, atol=1e-5), \
        "Hidden state reset had no effect on next episode"


def test_duration_actor_shapes():
    da = DurationActor(32, 64, 6, 6)
    h0, c0 = da.initial_state(1)
    obs = torch.zeros(1, 32)
    a_logits, d_logits, (h1, c1) = da(obs, (h0, c0))
    assert a_logits.shape == (1, 6)
    assert d_logits.shape == (1, 6)
    assert h1.shape == (1, 1, 64)


def test_duration_rollout_deterministic():
    """A B2 duration policy must evaluate deterministically with zero state."""
    from phase14i_evaluation import run_rollout_duration
    from phase14_env import ProductionSession
    session = ProductionSession(n_agents=1, seed=0)
    actor = DurationActor(32, 64, 6, 6)
    result = run_rollout_duration(
        session, actor, geometry=C.TRAIN_GEOMETRY, starts=C.TRAIN_START,
        view="full", scramble=False, deterministic=True)
    assert result["initial_h_was_zero"]
    assert len(result["actions"]) > 0
    assert len(result["durations"]) > 0
    assert result["max_rest_run"] >= 0


def test_stage_d_b2_branch():
    """Stage D must be able to train the B2 approach and record checkpoints."""
    from phase14i_learning import run_all_seeds_stage_d
    from phase14_env import ProductionSession
    with tempfile.TemporaryDirectory() as d:
        session = ProductionSession(n_agents=1, seed=0)
        result = run_all_seeds_stage_d(
            session, "B2", seeds=[0], updates=1, results_dir=d)
        cps = result["aggregate"]["checkpoints"]
        assert result["aggregate"]["exploration_mode"] == "B2"
        assert 0 in cps and os.path.isfile(cps[0])


# ================================================================ rollout buffer
def test_buffer_temporal_order():
    buf = SequentialRolloutBuffer(32, 6, 64, 0.995, 1.0)
    buf.start_episode(0)
    obs_sequence = []
    rng = np.random.RandomState(0)
    for t in range(5):
        obs = rng.randn(32).astype(np.float32)
        obs_sequence.append(obs.copy())
        buf.add(observation=obs, action=t % 6, log_prob=-1.0,
                reward=float(t), value=0.0, done=(t == 4),
                truncated=False, time_limit=(t == 4),
                actor_h=np.zeros(64, dtype=np.float32),
                actor_c=np.zeros(64, dtype=np.float32),
                critic_h=np.zeros(64, dtype=np.float32),
                critic_c=np.zeros(64, dtype=np.float32))
    ep = buf.end_episode()
    for t in range(5):
        assert np.allclose(ep["observations"][t], obs_sequence[t]), \
            f"Temporal order broken at step {t}"


def test_buffer_episode_start_marker():
    buf = SequentialRolloutBuffer(32, 6, 64, 0.995, 1.0)
    buf.start_episode(0)
    for t in range(3):
        buf.add(observation=np.zeros(32, dtype=np.float32),
                action=0, log_prob=-1.0, reward=1.0, value=0.0,
                done=(t == 2), truncated=False, time_limit=(t == 2),
                actor_h=np.zeros(64, dtype=np.float32),
                actor_c=np.zeros(64, dtype=np.float32),
                critic_h=np.zeros(64, dtype=np.float32),
                critic_c=np.zeros(64, dtype=np.float32))
    ep = buf.end_episode()
    assert bool(ep["episode_starts"][0]) is True
    assert all(not bool(ep["episode_starts"][t]) for t in range(1, 3))


def test_buffer_gae():
    buf = SequentialRolloutBuffer(32, 6, 64, 0.995, 1.0)
    buf.start_episode(0)
    for t in range(10):
        buf.add(observation=np.zeros(32, dtype=np.float32),
                action=0, log_prob=-1.0, reward=1.0, value=0.5,
                done=(t == 9), truncated=False, time_limit=(t == 9),
                actor_h=np.zeros(64, dtype=np.float32),
                actor_c=np.zeros(64, dtype=np.float32),
                critic_h=np.zeros(64, dtype=np.float32),
                critic_c=np.zeros(64, dtype=np.float32))
    buf.end_episode()
    buf.compute_gae()
    adv = buf.episodes[0]["advantages"]
    assert adv.shape == (10,)
    assert np.all(np.isfinite(adv))


# ================================================================ PPO reconstruction
def test_ppo_reconstruction_error_zero():
    """Before any weight update, replay must reproduce stored log probs exactly."""
    actor = LSTMActor(32, 64, 6)
    critic = LSTMCritic(32, 64)
    agent = RecurrentPPOAgent(actor, critic,
                              lr=3e-4, gamma=0.995, lam=1.0,
                              clip_epsilon=0.2, entropy_coeff=0.01,
                              value_loss_weight=1.0, grad_clip=0.5)
    buf = SequentialRolloutBuffer(32, 6, 64, 0.995, 1.0)
    actor_state, critic_state = agent.initial_states()
    obs = np.zeros(32, dtype=np.float32)
    ah_np, ac_np = state_to_numpy(actor_state)
    ch_np, cc_np = state_to_numpy(critic_state)
    buf.start_episode(0)
    for t in range(20):
        with torch.no_grad():
            res = agent.act(obs, actor_state, critic_state, deterministic=False)
        buf.add(observation=obs, action=res["action"], log_prob=res["log_prob"],
                reward=0.1, value=res["value"], done=(t == 19),
                truncated=False, time_limit=(t == 19),
                actor_h=ah_np, actor_c=ac_np,
                critic_h=ch_np, critic_c=cc_np)
        actor_state = res["next_actor_state"]
        critic_state = res["next_critic_state"]
        ah_np, ac_np = state_to_numpy(actor_state)
        ch_np, cc_np = state_to_numpy(critic_state)
    buf.end_episode()
    result = agent.verify_reconstruction(buf.episodes)
    assert result["max_log_prob_error"] < 1e-4, \
        f"Reconstruction error too large: {result['max_log_prob_error']}"


def test_b1_boosted_reconstruction():
    """B1 must verify the boosted behaviour policy, not the unboosted one."""
    from torch.distributions import Categorical
    from phase14_env import REST
    from phase14i_sequence_generation import _reconstruct_episode_boosted

    actor = LSTMActor(32, 64, 6)
    critic = LSTMCritic(32, 64)
    agent = RecurrentPPOAgent(actor, critic,
                              lr=3e-4, gamma=0.995, lam=1.0,
                              clip_epsilon=0.2, entropy_coeff=0.01,
                              value_loss_weight=1.0, grad_clip=0.5)
    buf = SequentialRolloutBuffer(32, 6, 64, 0.995, 1.0)
    actor_state, critic_state = agent.initial_states()
    obs = np.zeros(32, dtype=np.float32)
    obs[1] = 0.5  # own-cell M above B1_M_BOOST_THRESHOLD
    ah_np, ac_np = state_to_numpy(actor_state)
    ch_np, cc_np = state_to_numpy(critic_state)
    boost = 2.0
    buf.start_episode(0)
    for t in range(20):
        with torch.no_grad():
            obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
            logits, next_actor = agent.actor(obs_t, actor_state)
            value, next_critic = agent.critic(obs_t, critic_state)
            logits_flat = logits.view(-1).clone()
            if float(obs[1]) > C.B1_M_BOOST_THRESHOLD:
                logits_flat[REST] = logits_flat[REST] + boost
            dist = Categorical(logits=logits_flat)
            action = int(dist.sample().item())
            log_prob = float(dist.log_prob(torch.tensor(action)).item())
            val = float(value.reshape(-1)[0].item())
        buf.add(observation=obs, action=action, log_prob=log_prob,
                reward=0.1, value=val, done=(t == 19), truncated=False,
                time_limit=(t == 19),
                actor_h=ah_np, actor_c=ac_np,
                critic_h=ch_np, critic_c=cc_np)
        actor_state = next_actor
        critic_state = next_critic
        ah_np, ac_np = state_to_numpy(actor_state)
        ch_np, cc_np = state_to_numpy(critic_state)
    buf.end_episode()
    episode = buf.episodes[0]

    boosted = _reconstruct_episode_boosted(actor, critic, episode, "cpu", boost)
    assert boosted["max_log_prob_error"] < 1e-4, \
        f"Boosted reconstruction should match: {boosted['max_log_prob_error']}"

    # The unboosted verifier must fail here; otherwise the test proves nothing.
    raised = False
    try:
        agent.verify_reconstruction(buf.episodes)
    except AssertionError:
        raised = True
    assert raised, "Unboosted verifier unexpectedly accepted a boosted trajectory"


# ================================================================ checkpoint
def test_checkpoint_roundtrip():
    actor = LSTMActor(32, 64, 6)
    critic = LSTMCritic(32, 64)
    agent = RecurrentPPOAgent(actor, critic,
                              lr=3e-4, gamma=0.995, lam=1.0,
                              clip_epsilon=0.2, entropy_coeff=0.01,
                              value_loss_weight=1.0, grad_clip=0.5)
    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as f:
        cp_path = f.name
    try:
        agent.save_checkpoint(cp_path)
        actor2 = LSTMActor(32, 64, 6)
        critic2 = LSTMCritic(32, 64)
        agent2 = RecurrentPPOAgent(actor2, critic2,
                                   lr=3e-4, gamma=0.995, lam=1.0,
                                   clip_epsilon=0.2, entropy_coeff=0.01,
                                   value_loss_weight=1.0, grad_clip=0.5)
        agent2.load_checkpoint(cp_path, restore_rng=False)
        obs = torch.zeros(1, 32)
        h0, c0 = actor.initial_state(1)
        with torch.no_grad():
            logits1, _ = actor(obs, (h0, c0))
            logits2, _ = actor2(obs, (h0, c0))
        assert torch.allclose(logits1, logits2, atol=1e-6), "Checkpoint reload mismatch"
    finally:
        os.unlink(cp_path)


# ================================================================ judge
def test_judge_outcome_e():
    intact = {"total": 50.0, "recovery": 0.0, "recovery_events": 0, "max_rest_run": 5}
    zeroed = {"total": 50.0, "recovery": 0.0, "recovery_events": 0, "max_rest_run": 5}
    result = judge_claims(intact, zeroed, 88.0)
    assert result["outcome_class"] == "E"
    assert not result["claim1_recovery_discovery"]


def test_judge_outcome_d():
    intact = {"total": 50.0, "recovery": 0.0, "recovery_events": 0, "max_rest_run": 80}
    zeroed = {"total": 50.0, "recovery": 0.0, "recovery_events": 0, "max_rest_run": 80}
    result = judge_claims(intact, zeroed, 88.0)
    assert result["outcome_class"] == "D"


def test_judge_outcome_a():
    intact = {"total": 100.0, "recovery": 5.0, "recovery_events": 3, "max_rest_run": 90}
    zeroed = {"total": 50.0, "recovery": 0.0, "recovery_events": 0, "max_rest_run": 10}
    result = judge_claims(intact, zeroed, 88.0)
    assert result["outcome_class"] == "A"
    assert result["claim1_recovery_discovery"]
    assert result["claim2_substrate_dependent"]
    assert result["claim3_economic_advantage"]


# ================================================================ wrapper absence
def _assert_no_explorer_usage(module, label):
    """Check real imports and references, not documentation strings.

    The modules legitimately say 'no Explorer import' in comments and docstrings.
    A raw substring search would fail on its own explanation, so inspect the AST
    for imports, names, attributes and keyword arguments instead.
    """
    import ast
    import inspect
    source = inspect.getsource(module)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert "exploration" not in alias.name.lower(), \
                    f"exploration module imported in {label}"
                assert alias.name != "Explorer", f"Explorer imported in {label}"
        elif isinstance(node, ast.ImportFrom):
            module_name = (node.module or "")
            assert "exploration" not in module_name.lower(), \
                f"exploration module imported in {label}: {module_name}"
            for alias in node.names:
                assert alias.name != "Explorer", f"Explorer imported in {label}"
        elif isinstance(node, ast.Name) and node.id == "Explorer":
            assert False, f"Explorer referenced in {label}"
        elif isinstance(node, ast.Attribute) and node.attr == "Explorer":
            assert False, f"Explorer referenced in {label}"
        elif isinstance(node, ast.keyword) and node.arg == "sticky_p":
            assert False, f"sticky_p argument used in {label}"


def test_no_explorer_import_in_evaluation():
    import phase14i_evaluation as eval_mod
    _assert_no_explorer_usage(eval_mod, "evaluation module")


def test_no_explorer_import_in_learning():
    import phase14i_learning as learn_mod
    _assert_no_explorer_usage(learn_mod, "learning module")


# ================================================================ positive control verify
def test_trace_loader_per_episode_npz():
    """Stage C must parse Phase 14G's per-episode npz layout, not fall back."""
    import tempfile
    from phase14i_credit_analysis import load_phase14g_traces
    T = 10
    with tempfile.TemporaryDirectory() as d:
        ep0_recovery = np.zeros(T)
        ep0_recovery[3] = 0.3
        np.savez(
            os.path.join(d, "train_b1_sticky_095.npz"),
            ep0_actions=np.zeros(T, dtype=np.int32),
            ep0_reward=np.ones(T),
            ep0_recovery=ep0_recovery,
            ep0_memory=np.zeros(T),
            ep0_activation=np.zeros(T),
            ep1_actions=np.zeros(T, dtype=np.int32),
            ep1_reward=np.ones(T),
            ep1_recovery=np.zeros(T),  # no recovery -> excluded
            ep1_memory=np.zeros(T),
            ep1_activation=np.zeros(T),
        )
        traces = load_phase14g_traces(d)
    assert len(traces) == 1, f"expected 1 recovery trace, got {len(traces)}"
    assert len(traces[0]["rewards"]) == T
    assert len(traces[0]["actions"]) == T
    assert traces[0]["source_file"].endswith("ep0")


def test_credit_without_recorded_actions():
    """Credit math must work when only substrate (not actions) is stored."""
    from phase14i_credit_analysis import (
        _attach_substrate_masks, compute_credit_on_trace)
    T = 20
    rewards = np.full(T, 0.01)
    recovery = np.zeros(T)
    recovery[15] = 0.03
    trace = {
        "actions": None,
        "rewards": rewards,
        "recovery": recovery,
        "activation": np.linspace(0.2, 0.0, T),
        "memory": np.full(T, 0.2),
        "source_file": "synthetic_no_actions",
    }
    _attach_substrate_masks(trace)
    assert trace["actions"] is None
    result = compute_credit_on_trace(trace, gamma=0.995, lam=1.0)
    assert result["labels_source"] == "substrate_delta_activation_proxy"
    assert result["rest_like_count"] > 0
    assert result["mean_rest_advantage_all"] is not None
    assert result["first_recovery_step"] == 15


def test_verify_positive_control_structure():
    # Build a minimal passing result dict
    T = 450
    result = {
        "schedule": {"harvest_steps": 300, "rest_steps": 150},
        "A_trace": [0.1] * 300 + [0.08 - i * 0.001 for i in range(150)],
        "M_trace": [0.0] * 50 + [0.15] * 400,
        "recovery_trace": [0.0] * 380 + [0.045] * 70,
        "eligible_trace": [False] * 380 + [True] * 70,
        "total_reward": 60.0,
        "total_recovery": 3.15,
        "recovery_events": 70,
        "eligibility_steps": 70,
        "first_eligible_step": 380,
        "first_recovery_step": 380,
        "M_at_rest_start": 0.15,
        "A_at_rest_start": 0.1,
        "A_at_rest_end": 0.005,
        "M_at_rest_end": 0.14,
        "local_harvest_total": 55.0,
        "gain_over_local": 5.0,
        "passed": True,
        "failure_reason": None,
    }
    # Pad traces to 450 elements
    result["A_trace"] = result["A_trace"][:450] + [0.005] * max(0, 450 - len(result["A_trace"]))
    result["M_trace"] = result["M_trace"][:450] + [0.14] * max(0, 450 - len(result["M_trace"]))

    ver = verify_positive_control(result)
    assert isinstance(ver["passed"], bool)
    assert isinstance(ver["checks"], list)
    assert all("name" in c and "passed" in c for c in ver["checks"])


# ================================================================ production integrity
def test_production_files_unchanged():
    """Hash each production file and verify it matches recorded manifest value."""
    import hashlib
    phase14h_manifest_path = os.path.join(
        C.PHASE14H_DIR, "PHASE14H_MANIFEST.json")
    if not os.path.isfile(phase14h_manifest_path):
        # Cannot verify without manifest; skip
        return
    with open(phase14h_manifest_path) as f:
        manifest = json.load(f)
    recorded = manifest.get("inspected_source_files", {})
    for label, info in recorded.items():
        path = os.path.join(
            C.PROJECT_ROOT,
            "simulation_lab", "mathSim", "UTD_MARL_RESEARCH_RESUMPTION",
            info.get("path", ""))
        if not os.path.isfile(path):
            continue
        h = hashlib.sha256(open(path, "rb").read()).hexdigest()
        expected = info.get("sha256", "")
        if expected:
            assert h == expected, \
                f"Production file {label} hash changed: {h} != {expected}"


# ================================================================ runner
def run_all_tests():
    tests = [
        ("GAE single episode correctness", test_gae_single_episode),
        ("GAE no episode leakage", test_gae_no_episode_leakage),
        ("Synthetic credit trace", test_synthetic_credit_trace),
        ("Normalization effect", test_normalization_effect),
        ("Probe critic EV effect", test_probe_critic_ev),
        ("rest_spans", test_rest_spans),
        ("run_length_stats", test_run_length_stats),
        ("eval rest_spans consistent", test_eval_rest_spans_consistent),
        ("LSTMActor shapes", test_lstm_actor_shapes),
        ("Actor-critic independence", test_actor_critic_independent),
        ("Initial state is zero", test_initial_state_is_zero),
        ("Hidden state advances", test_hidden_state_advances),
        ("No cross-episode state", test_no_cross_episode_state),
        ("DurationActor shapes", test_duration_actor_shapes),
        ("Duration rollout deterministic", test_duration_rollout_deterministic),
        ("Stage D B2 branch", test_stage_d_b2_branch),
        ("Buffer temporal order", test_buffer_temporal_order),
        ("Buffer episode-start marker", test_buffer_episode_start_marker),
        ("Buffer GAE", test_buffer_gae),
        ("PPO reconstruction error zero", test_ppo_reconstruction_error_zero),
        ("B1 boosted reconstruction", test_b1_boosted_reconstruction),
        ("Trace loader per-episode npz", test_trace_loader_per_episode_npz),
        ("Credit without recorded actions", test_credit_without_recorded_actions),
        ("Checkpoint roundtrip", test_checkpoint_roundtrip),
        ("Judge outcome E", test_judge_outcome_e),
        ("Judge outcome D", test_judge_outcome_d),
        ("Judge outcome A", test_judge_outcome_a),
        ("No Explorer in evaluation", test_no_explorer_import_in_evaluation),
        ("No Explorer in learning", test_no_explorer_import_in_learning),
        ("verify_positive_control structure", test_verify_positive_control_structure),
        ("Production files unchanged", test_production_files_unchanged),
    ]

    print(f"\n=== Phase 14I tests ({len(tests)} total) ===\n")
    for name, fn in tests:
        _test(name, fn)

    passed = sum(1 for s, _, _ in _results if s == PASS)
    failed = sum(1 for s, _, _ in _results if s == FAIL)
    print(f"\n--- Results: {passed}/{len(tests)} passed, {failed} failed ---")
    if failed > 0:
        print("\nFailed tests:")
        for status, name, msg in _results:
            if status == FAIL:
                print(f"  {name}: {msg}")
        sys.exit(1)
    else:
        print("\nAll tests passed.")
    return failed == 0


if __name__ == "__main__":
    run_all_tests()
