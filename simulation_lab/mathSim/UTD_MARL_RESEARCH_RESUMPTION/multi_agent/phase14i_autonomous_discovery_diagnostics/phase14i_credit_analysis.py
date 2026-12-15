"""
Phase 14I — Stage C: Delayed-reward credit-assignment investigation.

Uses real Phase 14G b1_sticky_095 recovery traces (293 events, verified) to
measure GAE credit propagation under production conditions.

Key questions:
1. What advantage does GAE assign to HARVEST steps 1–300 steps before recovery?
2. Does advantage normalisation suppress the useful signal?
3. Does the Phase 14H critic failure (EV ≈ −0.02) make the signal worse than
   raw Monte Carlo returns?
4. Is the credit horizon (γ=0.995) adequate for the realistic trajectory length?

If Phase 14G traces are unavailable, a synthetic positive-control trace is used.
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import numpy as np

import phase14i_config as C
from phase14h_architecture import gae_episode

REST = C.REST
HARVEST = C.HARVEST


# ------------------------------------------------------------------ JSON
class _Encoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer,)): return int(obj)
        if isinstance(obj, (np.floating,)): return float(obj)
        if isinstance(obj, np.ndarray): return obj.tolist()
        if isinstance(obj, np.bool_): return bool(obj)
        return super().default(obj)


# ------------------------------------------------------------------ trace loading
def _attach_substrate_masks(trace: dict) -> dict:
    """Attach REST-like / HARVEST-like masks.

    Phase 14G npz traces store substrate, reward and recovery but *no* per-step
    actions (the action arrays are empty). REST and MOVE both apply zero input,
    so activation decay identifies a no-input ("REST-like") phase; an activation
    rise identifies a HARVEST (input) step. When recorded actions exist they are
    used directly. The labelling source is always recorded with the trace.
    """
    rewards = np.asarray(trace["rewards"], dtype=np.float64)
    T = len(rewards)
    raw = trace.get("actions")
    have_actions = (raw is not None and np.asarray(raw).size > 0
                    and len(np.asarray(raw)) == T)
    if have_actions:
        actions = np.asarray(raw, dtype=np.int32)
        trace["actions"] = actions
        trace["rest_like_mask"] = actions == REST
        trace["harvest_like_mask"] = actions == HARVEST
        trace["labeling"] = "recorded_actions"
        return trace

    trace["actions"] = None
    activation = trace.get("activation")
    if activation is not None and len(np.asarray(activation)) == T:
        activation = np.asarray(activation, dtype=np.float64)
        delta_a = np.diff(activation, prepend=activation[0])
        trace["rest_like_mask"] = delta_a < -1e-4
        trace["harvest_like_mask"] = delta_a > 1e-4
        trace["labeling"] = "substrate_delta_activation_proxy"
    else:
        # Last-resort heuristic: harvest pays more than the survival floor.
        harvest = rewards > (np.median(rewards) + 1e-6)
        trace["harvest_like_mask"] = harvest
        trace["rest_like_mask"] = ~harvest
        trace["labeling"] = "reward_heuristic_proxy"
    return trace


def load_phase14g_traces(traces_dir: str) -> list:
    """
    Load Phase 14G b1_sticky_095 traces. Returns only episodes containing
    at least one recovery event. Returns [] if no data found.
    """
    if not os.path.isdir(traces_dir):
        return []

    traces = []
    # Phase 14G stores per-arm traces as npz. Two layouts exist:
    #   (a) flat keys: actions, reward, recovery, memory, activation
    #   (b) per-episode keys: ep0_actions, ep0_reward, ep0_recovery, ...
    # Prefer the sticky-0.95 recovery arm that the audit references.
    preferred = "train_b1_sticky_095.npz"
    fnames = sorted(f for f in os.listdir(traces_dir) if f.endswith(".npz"))
    if preferred in fnames:
        fnames = [preferred]
    for fname in fnames:
        try:
            data = np.load(os.path.join(traces_dir, fname), allow_pickle=False)
            keys = set(data.keys())

            # Layout (a): one flat trace per file.
            if {"actions", "reward", "recovery"} <= keys:
                recovery = data["recovery"]
                if float(np.sum(recovery)) <= 0.0:
                    continue
                traces.append(_attach_substrate_masks({
                    "actions": data["actions"].astype(np.int32),
                    "rewards": data["reward"].astype(np.float64),
                    "recovery": recovery.astype(np.float64),
                    "memory": (data["memory"].astype(np.float64)
                               if "memory" in keys else None),
                    "activation": (data["activation"].astype(np.float64)
                                   if "activation" in keys else None),
                    "source_file": fname,
                }))
                continue

            # Layout (b): many episodes per file, prefixed ep{i}_.
            ep_ids = set()
            for key in keys:
                head = key.split("_", 1)[0]
                if head.startswith("ep") and head[2:].isdigit():
                    ep_ids.add(head[2:])
            for ep in sorted(ep_ids, key=int):
                pre = f"ep{ep}_"
                rec_key = pre + "recovery"
                rew_key = pre + "reward"
                act_key = pre + "actions"
                if rec_key not in keys or rew_key not in keys or act_key not in keys:
                    continue
                recovery = data[rec_key]
                if float(np.sum(recovery)) <= 0.0:
                    continue
                traces.append(_attach_substrate_masks({
                    "actions": data[act_key].astype(np.int32),
                    "rewards": data[rew_key].astype(np.float64),
                    "recovery": recovery.astype(np.float64),
                    "memory": (data[pre + "memory"].astype(np.float64)
                               if pre + "memory" in keys else None),
                    "activation": (data[pre + "activation"].astype(np.float64)
                                   if pre + "activation" in keys else None),
                    "source_file": f"{fname}:ep{ep}",
                }))
        except Exception:
            continue

    # Also try JSON raw file
    json_path = C.PHASE14G_B1_STICKY_095_RAW
    if os.path.isfile(json_path) and not traces:
        try:
            with open(json_path) as f:
                raw = json.load(f)
            episodes = raw.get("episodes", [])
            for ep in episodes:
                diag = ep.get("diagnostics", {})
                if int(diag.get("recovery_events", 0)) == 0:
                    continue
                trace = {
                    "actions": None,  # not stored per-step in raw JSON
                    "rewards": None,
                    "recovery": None,
                    "memory": None,
                    "activation": None,
                    "source_file": "b1_sticky_095.json",
                    "summary_only": True,
                    "total_recovery": float(diag.get("recovery_total", 0.0)),
                    "max_rest_run": int(diag.get("max_rest_run", 0)),
                }
                traces.append(trace)
        except Exception:
            pass

    return traces


# ------------------------------------------------------------------ credit analysis
def compute_credit_on_trace(trace: dict, *, gamma: float, lam: float,
                            critic_values=None) -> dict:
    """
    Run GAE on a production trace and measure credit propagation.

    If critic_values is None, uses a zero baseline (equivalent to Monte Carlo
    returns discounted from the end).
    """
    rewards = np.asarray(trace["rewards"], dtype=np.float64)
    T = len(rewards)

    # Prefer explicit masks (Phase 14G traces carry no per-step actions).
    rest_mask = trace.get("rest_like_mask")
    harvest_mask = trace.get("harvest_like_mask")
    if rest_mask is not None and harvest_mask is not None:
        rest_mask = np.asarray(rest_mask, dtype=bool)
        harvest_mask = np.asarray(harvest_mask, dtype=bool)
        labels_source = str(trace.get("labeling", "provided_masks"))
        action_labels_available = labels_source == "recorded_actions"
    else:
        raw_actions = trace.get("actions")
        if (raw_actions is not None and np.asarray(raw_actions).size > 0
                and len(np.asarray(raw_actions)) == T):
            actions = np.asarray(raw_actions, dtype=np.int32)
            rest_mask = actions == REST
            harvest_mask = actions == HARVEST
            labels_source = "recorded_actions"
            action_labels_available = True
        else:
            activation = trace.get("activation")
            if activation is not None and len(np.asarray(activation)) == T:
                activation = np.asarray(activation, dtype=np.float64)
                delta_a = np.diff(activation, prepend=activation[0])
                rest_mask = delta_a < -1e-4
                harvest_mask = delta_a > 1e-4
                labels_source = "substrate_delta_activation_proxy"
            else:
                harvest_mask = rewards > (np.median(rewards) + 1e-6)
                rest_mask = ~harvest_mask
                labels_source = "reward_heuristic_proxy"
            action_labels_available = False
    actions = np.where(rest_mask, REST,
                       np.where(harvest_mask, HARVEST, -1)).astype(np.int32)

    recovery = np.asarray(trace["recovery"], dtype=np.float64)

    # Terminal: last step is done, all others are not.
    dones = np.zeros(T, dtype=np.float64)
    dones[-1] = 1.0
    truncations = np.zeros(T, dtype=np.float64)

    if critic_values is None:
        values = np.zeros(T, dtype=np.float64)
    else:
        values = np.asarray(critic_values, dtype=np.float64)

    advantages, returns = gae_episode(
        rewards, values, dones, truncations, gamma=gamma, lam=lam)

    # Recovery step indices
    recovery_steps = [t for t in range(T) if float(recovery[t]) > 0.0]
    first_recovery = recovery_steps[0] if recovery_steps else None

    # Advantages at HARVEST steps relative to first recovery
    offsets = [1, 10, 50, 100, 200, 300]
    harvest_adv_before = {}
    if first_recovery is not None:
        for offset in offsets:
            target = first_recovery - offset
            if 0 <= target < T and bool(harvest_mask[target]):
                harvest_adv_before[str(offset)] = float(advantages[target])
            else:
                harvest_adv_before[str(offset)] = None

    # Find the qualifying REST run containing first recovery
    rest_adv_in_run = []
    if first_recovery is not None:
        # Walk backward from first_recovery to find the REST run start
        run_start = first_recovery
        while run_start > 0 and bool(rest_mask[run_start - 1]):
            run_start -= 1
        # Collect advantages for REST steps in this run
        for t in range(run_start, first_recovery + 1):
            if t < T and bool(rest_mask[t]):
                rest_adv_in_run.append(float(advantages[t]))

    # Mean advantages by action type
    harvest_mask = np.asarray(harvest_mask, dtype=bool)
    rest_mask = np.asarray(rest_mask, dtype=bool)

    return {
        "T": int(T),
        "labels_source": labels_source,
        "action_labels_available": bool(action_labels_available),
        "rest_like_count": int(rest_mask.sum()),
        "harvest_like_count": int(harvest_mask.sum()),
        "recovery_steps": [int(x) for x in recovery_steps],
        "first_recovery_step": int(first_recovery) if first_recovery is not None else None,
        "advantages_all": advantages,  # kept for normalization analysis
        "returns_all": returns,
        "actions": actions,
        "rest_mask": rest_mask,
        "harvest_mask": harvest_mask,
        "harvest_advantages_before_recovery": harvest_adv_before,
        "rest_advantages_in_recovery_run": rest_adv_in_run,
        "mean_harvest_advantage_all": float(np.mean(advantages[harvest_mask])) if harvest_mask.any() else None,
        "mean_rest_advantage_all": float(np.mean(advantages[rest_mask])) if rest_mask.any() else None,
        "mean_advantage_at_recovery_step": (
            float(np.mean([advantages[t] for t in recovery_steps])) if recovery_steps else None),
        "raw_recovery_reward_at_first": (
            float(recovery[first_recovery]) if first_recovery is not None else None),
        "discounted_contribution_to_step0": (
            float(gamma ** first_recovery * recovery[first_recovery])
            if first_recovery is not None else None),
        "effective_discount_at_first_recovery": (
            float(gamma ** first_recovery) if first_recovery is not None else None),
    }


def compute_normalization_effect(advantages: np.ndarray, actions: np.ndarray,
                                 *, rest_mask=None) -> dict:
    """Measure PPO advantage normalization's effect on REST vs non-REST credit."""
    advantages = np.asarray(advantages, dtype=np.float64)
    if rest_mask is None:
        actions = np.asarray(actions, dtype=np.int32)
        rest_mask = actions == REST
    else:
        rest_mask = np.asarray(rest_mask, dtype=bool)
    non_rest_mask = ~rest_mask

    mean_adv = float(advantages.mean())
    std_adv = float(advantages.std() + 1e-8)
    normalized = (advantages - mean_adv) / std_adv

    raw_rest = float(advantages[rest_mask].mean()) if rest_mask.any() else None
    raw_non_rest = float(advantages[non_rest_mask].mean()) if non_rest_mask.any() else None
    norm_rest = float(normalized[rest_mask].mean()) if rest_mask.any() else None
    norm_non_rest = float(normalized[non_rest_mask].mean()) if non_rest_mask.any() else None

    suppression = None
    if raw_rest is not None and abs(raw_rest) > 1e-10:
        suppression = float(norm_rest / raw_rest) if norm_rest is not None else None

    return {
        "mean_rest_advantage_raw": raw_rest,
        "mean_rest_advantage_normalized": norm_rest,
        "mean_non_rest_advantage_raw": raw_non_rest,
        "mean_non_rest_advantage_normalized": norm_non_rest,
        "normalization_suppression_ratio": suppression,
        "rest_fraction": float(rest_mask.mean()),
        "advantage_global_mean": float(mean_adv),
        "advantage_global_std": float(std_adv),
    }


def probe_critic_ev_effect(trace: dict, *, gamma: float, lam: float) -> dict:
    """
    Simulate what a poor critic (EV≈−0.02, as measured in Phase 14H) does to
    the advantage signal.

    Strategy: add Gaussian noise scaled so that var(returns−noisy_values) =
    (1 − EV) × var(returns) = 1.02 × var(returns).
    """
    rewards = np.asarray(trace["rewards"], dtype=np.float64)
    T = len(rewards)
    dones = np.zeros(T); dones[-1] = 1.0
    truncations = np.zeros(T)

    # Zero-baseline (true Monte Carlo)
    zero_adv, zero_returns = gae_episode(rewards, np.zeros(T), dones, truncations,
                                         gamma=gamma, lam=lam)
    rest_mask = trace.get("rest_like_mask")
    if rest_mask is not None:
        rest_mask = np.asarray(rest_mask, dtype=bool)
    else:
        raw_actions = trace.get("actions")
        if (raw_actions is not None and np.asarray(raw_actions).size > 0
                and len(np.asarray(raw_actions)) == T):
            rest_mask = np.asarray(raw_actions, dtype=np.int32) == REST
        else:
            rest_mask = np.zeros(T, dtype=bool)

    # Noisy critic (EV = −0.02)
    ev_simulated = -0.02
    var_returns = float(np.var(zero_returns))
    if var_returns < 1e-10:
        noise_std = 0.0
    else:
        noise_std = float(np.sqrt((1.0 - ev_simulated) * var_returns))
    rng = np.random.RandomState(42)
    noisy_values = zero_returns + rng.normal(0.0, noise_std, size=T)
    noisy_adv, _ = gae_episode(rewards, noisy_values, dones, truncations,
                                gamma=gamma, lam=lam)

    def _snr(adv_arr):
        """Signal (mean REST adv) to noise (std of REST adv)."""
        if not rest_mask.any():
            return None
        rest_adv = adv_arr[rest_mask]
        mean = float(rest_adv.mean())
        std = float(rest_adv.std() + 1e-8)
        return float(mean / std)

    return {
        "zero_baseline_rest_adv_mean": (
            float(zero_adv[rest_mask].mean()) if rest_mask.any() else None),
        "zero_baseline_rest_adv_std": (
            float(zero_adv[rest_mask].std()) if rest_mask.any() else None),
        "noisy_critic_rest_adv_mean": (
            float(noisy_adv[rest_mask].mean()) if rest_mask.any() else None),
        "noisy_critic_rest_adv_std": (
            float(noisy_adv[rest_mask].std()) if rest_mask.any() else None),
        "signal_to_noise_zero_baseline": _snr(zero_adv),
        "signal_to_noise_noisy_critic": _snr(noisy_adv),
        "critic_ev_simulated": float(ev_simulated),
        "noise_std_used": float(noise_std),
    }


# ------------------------------------------------------------------ synthetic trace
def synthetic_credit_trace(*, harvest_steps: int = 300, rest_steps: int = 150,
                            m_value: float = 0.3,
                            gamma: float, lam: float) -> dict:
    """
    Synthetic trace with the positive-control schedule.
    Recovery fires from step (harvest_steps + rest_steps * 0.6) onward.
    """
    T = harvest_steps + rest_steps
    rewards = np.zeros(T, dtype=np.float64)
    actions = np.zeros(T, dtype=np.int32)
    recovery = np.zeros(T, dtype=np.float64)
    memory = np.zeros(T, dtype=np.float64)
    activation = np.zeros(T, dtype=np.float64)

    # HARVEST phase: resource reward ≈ 0.1/step
    for t in range(harvest_steps):
        actions[t] = HARVEST
        rewards[t] = 0.1
        m = min(0.3, t * 0.001)  # M builds slowly
        memory[t] = m
        activation[t] = 0.1 + t * 0.0005  # A accumulates

    recovery_start = int(harvest_steps + rest_steps * 0.6)
    for t in range(harvest_steps, T):
        actions[t] = REST
        rewards[t] = C.REWARD_SURVIVAL
        progress = t - harvest_steps
        memory[t] = m_value * (1.0 - progress * 0.0003)
        activation[t] = max(0.0, 0.2 - progress * 0.003)
        if t >= recovery_start:
            rec = C.REWARD_RECOVERY * float(memory[t])
            recovery[t] = rec
            rewards[t] += rec

    trace = {
        "actions": actions,
        "rewards": rewards,
        "recovery": recovery,
        "memory": memory,
        "activation": activation,
        "source_file": "synthetic",
    }
    result = compute_credit_on_trace(trace, gamma=gamma, lam=lam)
    result["trace_type"] = "synthetic"
    result["harvest_steps"] = int(harvest_steps)
    result["rest_steps"] = int(rest_steps)
    result["m_value"] = float(m_value)
    return result


# ------------------------------------------------------------------ main runner
def run_stage_c(traces_dir: str, raw_data_path: str) -> dict:
    """
    Load Phase 14G traces, compute credit diagnostics on all recovery episodes,
    aggregate across episodes.
    """
    traces = load_phase14g_traces(traces_dir)
    n_traces = len(traces)
    # Filter out summary-only records
    full_traces = [t for t in traces if t.get("rewards") is not None]

    if not full_traces:
        # Fall back to synthetic trace
        print("[Stage C] No full Phase 14G traces found — using synthetic trace.",
              flush=True)
        synth = synthetic_credit_trace(
            harvest_steps=300, rest_steps=150, m_value=0.3,
            gamma=C.GAMMA, lam=C.LAM)
        return {
            "stage": "C",
            "status": "synthetic_fallback",
            "n_real_traces_loaded": int(n_traces),
            "n_full_traces": 0,
            "note": ("Phase 14G b1_sticky_095 full trace files not found. "
                     "Credit analysis uses a synthetic positive-control trace. "
                     "Re-run after verifying the traces_dir path."),
            "synthetic_result": synth,
            "classification": "PENDING_REAL_TRACES",
        }

    all_credit = []
    all_norm = []
    all_ev = []
    per_trace = []

    for trace in full_traces:
        credit = compute_credit_on_trace(trace, gamma=C.GAMMA, lam=C.LAM)
        norm = compute_normalization_effect(
            credit["advantages_all"], credit["actions"],
            rest_mask=credit["rest_mask"])
        ev_probe = probe_critic_ev_effect(trace, gamma=C.GAMMA, lam=C.LAM)
        all_credit.append(credit)
        all_norm.append(norm)
        all_ev.append(ev_probe)
        per_trace.append({
            "source_file": trace.get("source_file"),
            "labels_source": credit["labels_source"],
            "T": credit["T"],
            "first_recovery_step": credit["first_recovery_step"],
            "recovery_steps": credit["recovery_steps"],
            "rewards": [float(x) for x in np.asarray(trace["rewards"], np.float64)],
            "recovery_reward": [float(x) for x in np.asarray(trace["recovery"], np.float64)],
            "rest_mask": [bool(x) for x in credit["rest_mask"]],
            "harvest_mask": [bool(x) for x in credit["harvest_mask"]],
            "advantages": [float(x) for x in credit["advantages_all"]],
            "returns": [float(x) for x in credit["returns_all"]],
            "effective_discount_at_first_recovery": credit["effective_discount_at_first_recovery"],
            "normalization": {k: v for k, v in norm.items()},
            "critic_probe": {k: v for k, v in ev_probe.items()},
        })

    def _safe_mean(lst):
        vals = [x for x in lst if x is not None]
        return float(np.mean(vals)) if vals else None

    offsets = ["1", "10", "50", "100", "200", "300"]
    harvest_adv_agg = {}
    for off in offsets:
        vals = [c["harvest_advantages_before_recovery"].get(off)
                for c in all_credit if c["harvest_advantages_before_recovery"].get(off) is not None]
        harvest_adv_agg[f"offset_{off}"] = {
            "mean": float(np.mean(vals)) if vals else None,
            "std": float(np.std(vals)) if vals else None,
            "n": int(len(vals)),
        }

    # Fraction of traces where harvest advantage at offset 50 is positive
    pos_50 = [c["harvest_advantages_before_recovery"].get("50")
              for c in all_credit if c["harvest_advantages_before_recovery"].get("50") is not None]
    frac_pos_50 = float(np.mean([v > 0 for v in pos_50])) if pos_50 else None

    # First-recovery effective discount
    disc = [c["effective_discount_at_first_recovery"]
            for c in all_credit if c["effective_discount_at_first_recovery"] is not None]

    # Normalization suppression
    suppression = [n["normalization_suppression_ratio"]
                   for n in all_norm if n["normalization_suppression_ratio"] is not None]

    # SNR comparison
    snr_zero = [e["signal_to_noise_zero_baseline"]
                for e in all_ev if e["signal_to_noise_zero_baseline"] is not None]
    snr_noisy = [e["signal_to_noise_noisy_critic"]
                 for e in all_ev if e["signal_to_noise_noisy_critic"] is not None]

    # Classify
    mean_rest_adv = _safe_mean([c["mean_rest_advantage_all"] for c in all_credit])
    mean_disc = _safe_mean(disc)
    if mean_rest_adv is not None and mean_rest_adv > 0:
        classification = "CREDIT_SIGNAL_POSITIVE"
    elif mean_rest_adv is not None and mean_rest_adv <= 0:
        classification = "CREDIT_ASSIGNMENT_FAILURE"
    else:
        classification = "INDETERMINATE"

    return {
        "stage": "C",
        "status": "complete",
        "n_traces_loaded": int(n_traces),
        "n_full_traces": int(len(full_traces)),
        "labeling_sources": sorted({c["labels_source"] for c in all_credit}),
        "action_labels_available": bool(
            all(c["action_labels_available"] for c in all_credit)),
        "gamma": float(C.GAMMA),
        "lam": float(C.LAM),
        "harvest_advantages_before_recovery": harvest_adv_agg,
        "fraction_positive_harvest_adv_at_offset50": frac_pos_50,
        "mean_effective_discount_at_first_recovery": mean_disc,
        "mean_rest_advantage_all": mean_rest_adv,
        "mean_normalization_suppression_ratio": _safe_mean(suppression),
        "mean_snr_zero_baseline": _safe_mean(snr_zero),
        "mean_snr_noisy_critic": _safe_mean(snr_noisy),
        "classification": classification,
        "per_trace": per_trace,
        "note": (
            "credit_signal_positive means REST-like transitions in recovery "
            "episodes have positive mean GAE advantage; credit_assignment_failure "
            "means the advantage is zero or negative despite recovery occurring. "
            "Phase 14G traces do not store per-step actions; when action labels "
            "are unavailable, REST-like/harvest-like labels are derived from the "
            "production activation dynamics (no-input decay vs input rise). "
            "This proxy cannot distinguish REST from MOVE, and the labelling "
            "source is reported in labeling_sources."),
    }


def save_stage_c_results(results: dict, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Remove non-serializable numpy arrays from individual traces
    out = {k: v for k, v in results.items() if k not in ("per_trace_credit",)}
    with open(path, "w") as f:
        json.dump(out, f, cls=_Encoder, indent=2)
