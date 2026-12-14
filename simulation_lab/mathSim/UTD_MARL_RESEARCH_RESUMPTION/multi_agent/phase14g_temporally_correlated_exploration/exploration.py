"""
Phase 14G exploration mechanisms.

Both mechanisms act only on the action-selection layer. They never touch the
environment transition, reward, substrate or observation code.

One persistence clock
  `Explorer.remaining` counts environment steps. Callers invoke `act` once
  per environment step. A decision boundary samples once; the next k-1 calls
  repeat that action and are not policy decisions. Training and forced
  evaluation share this clock, so a configured k is k environment steps.

Sticky actions (B1 and B3)
  At a decision boundary, if a previous action exists, the behaviour
  distribution is the mixture

      b(a|s) = sticky_p * 1[a = a_prev] + (1 - sticky_p) * pi(a|s)

  otherwise b = pi. The stored log-probability is log b(a|s). The PPO ratio
  is pi_new(a|s) / b(a|s). When sticky_p is 0 this is the ordinary on-policy
  ratio. Stickiness is exploration only: the actor network is unchanged, and
  autonomous evaluation uses sticky_p=0 and k=1.

K-step persistence (B2)
  One boundary decision is executed for k environment steps. The PPO
  transition is that decision: the reward is sum_j gamma^j r_{t+j}, and GAE
  uses gamma_eff = gamma^k because every non-terminal segment has length k.
  Repeated micro-steps are not independent policy decisions. With sticky_p=0
  the behaviour distribution at the boundary is pi, so the ratio is the
  ordinary semi-MDP PPO ratio.

No oracle cadence is encoded: the mechanisms know nothing about HARVEST/REST
requirements, eligibility thresholds, or the 76-84 step latency.
"""
from __future__ import annotations

import numpy as np
import torch
from torch.distributions import Categorical

from phase14g_config import N_ACTIONS, REST_BINS


class Explorer:
    """Per-agent action-selection state machine."""

    def __init__(self, *, sticky_p: float = 0.0, k: int = 1, name: str = "none",
                 seed: int = 0):
        self.sticky_p = float(max(0.0, min(1.0, sticky_p)))
        self.k = int(max(1, k))
        self.name = str(name)
        self._rng = np.random.RandomState(int(seed) + 104729)
        self.reset()

    def reset(self) -> None:
        self.prev_action = None
        self.current_action = None
        self.current_log_prob = 0.0
        self.remaining = 0
        self.decisions = 0
        self.policy_selected = 0
        self.repeated = 0

    # ---------------------------------------------------------------- selection
    def act(self, actor, observation, *, deterministic: bool = False):
        """Return (action, log_prob, info).

        `info["boundary"]` is True when the policy made a fresh decision.
        """
        if self.remaining > 0:
            # Continuation of a temporally extended action: not a new decision.
            self.remaining -= 1
            return self.current_action, self.current_log_prob, {
                "boundary": False, "policy_selected": False, "repeated": True,
                "p_rest": None, "entropy": None, "decision_steps": self.k,
                "policy_log_prob": None,
            }

        with torch.no_grad():
            logits = actor(observation)
            dist = Categorical(logits=logits)
            # Materialise probs and entropy before sample so the stochastic
            # path consumes torch randomness in a fixed order. sticky_p=0
            # then matches the Phase 14 baseline sample stream.
            probs = dist.probs.detach().cpu().numpy().reshape(-1)
            entropy = float(dist.entropy().reshape(-1)[0].item())

            repeated = False
            if (not deterministic and self.prev_action is not None
                    and self.sticky_p > 0.0
                    and self._rng.rand() < self.sticky_p):
                action = int(self.prev_action)
                repeated = True
            elif deterministic:
                action = int(torch.argmax(dist.probs, dim=-1).reshape(-1)[0].item())
            else:
                action = int(dist.sample().reshape(-1)[0].item())

            policy_log_prob = float(dist.log_prob(
                torch.tensor(action, dtype=torch.long)).reshape(-1)[0].item())

        # Mixture uses the previous action. Update prev only after this.
        if deterministic or self.sticky_p <= 0.0 or self.prev_action is None:
            behavior_log_prob = policy_log_prob
        else:
            pi = float(probs[int(action)])
            if int(action) == int(self.prev_action):
                behavior = self.sticky_p + (1.0 - self.sticky_p) * pi
            else:
                behavior = (1.0 - self.sticky_p) * pi
            behavior_log_prob = float(np.log(max(behavior, 1e-12)))

        self.prev_action = action
        self.current_action = action
        self.current_log_prob = behavior_log_prob
        self.remaining = self.k - 1
        self.decisions += 1
        if repeated:
            self.repeated += 1
        else:
            self.policy_selected += 1
        return action, behavior_log_prob, {
            "boundary": True, "policy_selected": bool(not repeated),
            "repeated": bool(repeated), "p_rest": float(probs[1]),
            "entropy": entropy, "decision_steps": self.k,
            "policy_log_prob": policy_log_prob,
        }


def segment_discounted_reward(rewards, gamma: float) -> float:
    """sum_j gamma^j r_j for one temporally extended decision."""
    total = 0.0
    factor = 1.0
    for reward in rewards:
        total += factor * float(reward)
        factor *= float(gamma)
    return float(total)


def rest_spans(actions, rest_action: int):
    """Maximal runs of REST actions, as (start, end) half-open spans."""
    spans = []
    start = None
    for t, action in enumerate(actions):
        if int(action) == int(rest_action):
            if start is None:
                start = t
        elif start is not None:
            spans.append((start, t))
            start = None
    if start is not None:
        spans.append((start, len(actions)))
    return spans


def run_length_stats(lengths) -> dict:
    lengths = [int(x) for x in lengths if int(x) > 0]
    if not lengths:
        return {
            "count": 0, "max": 0, "mean": 0.0, "median": 0.0,
            "histogram": {label: 0 for label, _lo, _hi in REST_BINS},
            "qualifying_ge76": 0,
        }
    hist = {label: 0 for label, _lo, _hi in REST_BINS}
    for length in lengths:
        for label, lo, hi in REST_BINS:
            if lo <= length <= hi:
                hist[label] += 1
                break
    return {
        "count": int(len(lengths)),
        "max": int(max(lengths)),
        "mean": float(np.mean(lengths)),
        "median": float(np.median(lengths)),
        "histogram": hist,
        "qualifying_ge76": int(sum(1 for x in lengths if x >= 76)),
    }


def add_stats(total: dict, extra: dict) -> dict:
    """Merge two run-length summaries (used across episodes)."""
    merged = dict(total)
    count_total = int(total.get("count", 0))
    count_extra = int(extra.get("count", 0))
    merged["count"] = count_total + count_extra
    merged["max"] = max(int(total.get("max", 0)), int(extra.get("max", 0)))
    merged["qualifying_ge76"] = int(total.get("qualifying_ge76", 0)) + int(
        extra.get("qualifying_ge76", 0))
    hist = dict(total.get("histogram", {}))
    for label, count in extra.get("histogram", {}).items():
        hist[label] = int(hist.get(label, 0)) + int(count)
    merged["histogram"] = hist
    if merged["count"] > 0:
        merged["mean"] = (
            float(total.get("mean", 0.0)) * count_total
            + float(extra.get("mean", 0.0)) * count_extra
        ) / float(merged["count"])
    else:
        merged["mean"] = 0.0
    # Medians of separate samples cannot be merged from the two medians.
    merged["median"] = None
    return merged


def verify_action_model() -> None:
    """Fail fast if persistence is applied twice or the sticky ratio is pi/pi."""

    class _FlatActor(torch.nn.Module):
        def forward(self, observation):
            return torch.zeros(6)

    actor = _FlatActor()
    obs = np.zeros(4, dtype=np.float32)
    explorer = Explorer(sticky_p=0.0, k=16, seed=0)
    boundaries = 0
    actions = []
    for _t in range(800):
        action, log_prob, info = explorer.act(actor, obs, deterministic=False)
        actions.append(int(action))
        if info["boundary"]:
            boundaries += 1
            if abs(float(log_prob) - float(info["policy_log_prob"])) > 1e-6:
                raise AssertionError("sticky_p=0 must store log pi")
        elif info["policy_log_prob"] is not None:
            raise AssertionError("a continuation is not a policy decision")
    if boundaries != 50 or explorer.decisions != 50 or explorer.policy_selected != 50:
        raise AssertionError(
            f"k=16 over 800 steps must be 50 decisions, got {boundaries}")
    run = 1
    for index in range(1, len(actions)):
        if actions[index] == actions[index - 1]:
            run += 1
        else:
            if run % 16 != 0:
                raise AssertionError(f"held run {run} is not a multiple of k")
            run = 1
    if run % 16 != 0:
        raise AssertionError(f"final held run {run} is not a multiple of k")

    sticky = Explorer(sticky_p=1.0, k=1, seed=1)
    first, _log_prob, info = sticky.act(actor, obs, deterministic=False)
    if not info["policy_selected"]:
        raise AssertionError("the first step has no previous action to repeat")
    for _t in range(20):
        action, log_prob, info = sticky.act(actor, obs, deterministic=False)
        if action != first or not info["repeated"] or not info["boundary"]:
            raise AssertionError("sticky_p=1 must repeat on every later boundary")
        if abs(float(log_prob)) > 1e-6:
            raise AssertionError("sticky_p=1 repeat must have behaviour probability 1")

    class _Always:
        def rand(self):
            return 0.0

    mixture = Explorer(sticky_p=0.5, k=1, seed=2)
    mixture.prev_action = 1
    mixture._rng = _Always()
    action, log_prob, info = mixture.act(actor, obs, deterministic=False)
    expected = float(np.log(0.5 + 0.5 * (1.0 / 6.0)))
    if action != 1 or not info["repeated"]:
        raise AssertionError("forced sticky draw did not repeat the previous action")
    if abs(float(log_prob) - expected) > 1e-5:
        raise AssertionError(
            f"mixture log b {log_prob} != log(7/12) {expected}")
    if abs(float(info["policy_log_prob"]) - float(np.log(1.0 / 6.0))) > 1e-5:
        raise AssertionError("policy log-probability left the uniform actor")

    both = Explorer(sticky_p=1.0, k=16, seed=4)
    n_boundary = 0
    n_policy = 0
    for _t in range(32):
        _action, _log_prob, info = both.act(actor, obs, deterministic=False)
        if info["boundary"]:
            n_boundary += 1
            n_policy += int(info["policy_selected"])
    if n_boundary != 2 or n_policy != 1:
        raise AssertionError(
            f"k and sticky share one clock: boundaries={n_boundary} policy={n_policy}")


def entropy_schedule(cfg: dict, update_index: int) -> float:
    """Linear anneal from `entropy_coeff` to `entropy_final` over 80% of updates."""
    start = float(cfg["entropy_coeff"])
    end = cfg.get("entropy_final")
    if end is None:
        return start
    updates = max(1, int(cfg["updates"]))
    frac = min(1.0, float(update_index) / max(1.0, 0.8 * updates))
    return float(start + (float(end) - start) * frac)
