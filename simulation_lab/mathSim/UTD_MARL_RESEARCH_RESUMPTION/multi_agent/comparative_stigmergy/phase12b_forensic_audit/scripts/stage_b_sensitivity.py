"""
Stage B — controlled sensitivity and counterfactual validation.

Question: can the experimental apparatus detect a substrate-dependent behavioural
difference when a policy actually uses substrate information?  All tests are
applied fairly to every backend; no production source is modified.
"""
from __future__ import annotations

import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12b_common as B
import p12a_common as P
import cstig_common as C

STAGE = "stage_b"
SUBSTRATE_MODELS = ("A1", "A2", "B", "C")
ALL_MODELS = B.MODELS


# ---------------------------------------------------------------------------- wrappers
class FrozenSubstrate:
    """Diagnostic ablation: deposits are accepted but the field never evolves."""

    def __init__(self, inner):
        self.inner = inner
        self.name = inner.name
        self._grid_size = inner._grid_size
        self.grid = getattr(inner, "grid", None)

    def reset(self, *, seed, grid_size):
        out = self.inner.reset(seed=seed, grid_size=grid_size)
        self.grid = getattr(self.inner, "grid", None)
        return out

    def deposit(self, *a, **k):
        return self.inner.deposit(*a, **k)

    def evolve(self):
        return None

    def channels(self):
        return self.inner.channels()

    def value(self, *a, **k):
        return self.inner.value(*a, **k)

    def observe(self, *a, **k):
        return self.inner.observe(*a, **k)

    def get_state(self):
        return self.inner.get_state()

    def diagnostics(self):
        return self.inner.diagnostics()

    def field_array(self, *a, **k):
        return self.inner.field_array(*a, **k)

    def memory_field(self):
        return self.inner.memory_field()

    def inhibition_fields(self, *a, **k):
        return self.inner.inhibition_fields(*a, **k)


# ---------------------------------------------------------------------------- diagnostic policy
# Generic, scale-free, applied identically to every backend.  It is NOT tuned to make
# any backend win; it is a probe of whether substrate information can drive behaviour.
def diagnostic_substrate_forager_v1(obs, model, mode, t, *, eps=1e-9):
    p = P.parse_observation(obs, model, mode)
    res = p["resources"]
    sig = B.primary_signals(obs, model, mode)
    m = max(sig)
    # 1) No substrate signal anywhere -> bootstrap from the common resource field.
    if m <= eps:
        return P.action_toward_resource(res)
    # 2) Own cell is (near) the strongest local signal and resource is present -> exploit.
    if sig[0] >= max(sig[1:]) - 1e-12 and res[0] > 0:
        return C.HARVEST
    # 3) Otherwise ascend the local signal gradient.
    return P.action_toward_signal(sig, sig[0])


DIAG_NAME = "diagnostic_substrate_forager_v1"


def run_policy_fn(model, scenario, seed, policy_fn, *, mode="cc", max_steps=P.STEPS,
                  wrap_substrate=None):
    env = B.make_env(model, seed=seed, max_steps=max_steps)
    B.setup_scenario(env, scenario, seed)
    if wrap_substrate is not None:
        env.substrate = wrap_substrate(env.substrate)
    rewards = np.zeros((max_steps, 2))
    harvest = np.zeros((max_steps, 2))
    pos_log = []
    actions = []
    for t in range(max_steps):
        obs = [env.observe(i, mode) for i in range(2)]
        acts = [int(policy_fn(obs[i], model, mode, t)) for i in range(2)]
        actions.append(acts)
        pre_res = [float(env.resource[p[1], p[0]]) for p in env.pos]
        _, r, done, _ = env.step(acts)
        rewards[t] = r
        for i in range(2):
            if acts[i] == C.HARVEST:
                harvest[t, i] = float(min(env.harvest_yield, pre_res[i]))
        pos_log.append([tuple(p) for p in env.pos])
        if done[0]:
            break
    n = len(pos_log)
    return {"model": model, "scenario": scenario, "seed": int(seed), "mode": mode,
            "steps": n, "reward_totals": [float(rewards[:n, i].sum()) for i in range(2)],
            "harvest_totals": [float(harvest[:n, i].sum()) for i in range(2)],
            "actions": actions, "pos": [[list(p) for p in step] for step in pos_log],
            "n_harvest": [int(sum(1 for a in actions if a[i] == C.HARVEST)) for i in range(2)],
            "final_field_stats": {k: P.field_stats(v) for k, v in B.substrate_state(env).items()}}


# ---------------------------------------------------------------------------- B1/B2: observation + action sensitivity
def _controlled_state(env, pattern):
    """Produce a valid substrate state without touching task state (pos/resource).

    pattern: 'none' | 'own' | 'north'.  Uses only the substrate deposit API.
    """
    if pattern == "none":
        return
    x, y = env.pos[0]
    if pattern == "own":
        cell = (x, y)
    elif pattern == "north":
        cell = (x, y - 1)
    else:
        raise ValueError(pattern)
    for _ in range(120):
        env.substrate.deposit(0, cell, C.HARVEST, 0.1)
        env.substrate.evolve()


def observation_action_sensitivity():
    out = {}
    policies = list(B.POLICIES) + [DIAG_NAME]
    for model in SUBSTRATE_MODELS:
        per_model = {}
        states = {}
        for pattern in ("none", "own", "north"):
            env = B.make_env(model, seed=12_101, max_steps=5)
            B.setup_scenario(env, "open_uniform", 12_101)
            _controlled_state(env, pattern)
            obs = env.observe(0, "cc")
            parsed = P.parse_observation(obs, model, "cc")
            states[pattern] = {"obs": np.asarray(obs, np.float64),
                               "signals": [float(v) for v in parsed["signals"]],
                               "primary_signals": [float(v) for v in B.primary_signals(obs, model, "cc")],
                               "resources": [float(v) for v in parsed["resources"]]}
        per_model["states"] = states
        per_model["obs_all_zero_channel_diffs"] = _obs_diff_summary(states)
        acts = {}
        for pol in policies:
            acts[pol] = {}
            for pattern in ("none", "own", "north"):
                obs = states[pattern]["obs"]
                if pol == DIAG_NAME:
                    a = diagnostic_substrate_forager_v1(obs, model, "cc", 0)
                else:
                    a = P.policy_action(pol, obs, model, "cc", 250)
                acts[pol][pattern] = int(a)
            acts[pol]["changes_with_substrate"] = len(set(acts[pol][p] for p in ("none", "own", "north"))) > 1
        per_model["actions"] = acts
        out[model] = per_model
    return out


def _obs_diff_summary(states):
    a, b, c = states["none"]["obs"], states["own"]["obs"], states["north"]["obs"]
    return {
        "max_abs_none_vs_own": float(np.max(np.abs(a - b))),
        "max_abs_none_vs_north": float(np.max(np.abs(a - c))),
        "obs_vectors_identical_none_own": bool(np.array_equal(a, b)),
    }


# ---------------------------------------------------------------------------- B3: counterfactual ablation
def counterfactual_ablation():
    out = {}
    seeds = (12_101,)
    scenarios = ("open_uniform", "center_patch")
    for model in SUBSTRATE_MODELS:
        rows = {}
        for scenario in scenarios:
            base = run_policy_fn(model, scenario, 12_101, diagnostic_substrate_forager_v1)
            suppressed = run_policy_fn(model, scenario, 12_101, diagnostic_substrate_forager_v1,
                                       wrap_substrate=lambda s: P.DepositFilter(s, suppress=(0, 1)))
            frozen = run_policy_fn(model, scenario, 12_101, diagnostic_substrate_forager_v1,
                                   wrap_substrate=FrozenSubstrate)
            rows[scenario] = {
                "intact": _summ(base),
                "deposition_suppressed": _summ(suppressed),
                "frozen": _summ(frozen),
                "intact_vs_suppressed_traj_diff_frac": _traj_diff(base, suppressed),
                "intact_vs_frozen_traj_diff_frac": _traj_diff(base, frozen),
                "intact_minus_suppressed_reward": _rw(base) - _rw(suppressed),
                "intact_minus_frozen_reward": _rw(base) - _rw(frozen),
            }
        out[model] = rows
    # no-substrate baseline (D) for the same diagnostic policy
    d = {}
    for scenario in scenarios:
        r = run_policy_fn("D", scenario, 12_101, diagnostic_substrate_forager_v1)
        d[scenario] = _summ(r)
    return {"per_substrate": out, "no_substrate_baseline_D": d}


def _rw(r):
    return float(sum(r["reward_totals"]))


def _summ(r):
    return {"reward_totals": r["reward_totals"], "reward_sum": _rw(r),
            "harvest_totals": r["harvest_totals"], "n_harvest": r["n_harvest"],
            "final_field_stats": r["final_field_stats"]}


def _traj_diff(a, b):
    n = min(len(a["pos"]), len(b["pos"]))
    diff = sum(1 for t in range(n) if a["pos"][t] != b["pos"][t])
    return float(diff) / max(1, n)


# ---------------------------------------------------------------------------- B4: end-to-end detectability
def end_to_end_detectability():
    out = {"policy": DIAG_NAME, "note": "Diagnostic probe only; not evidence of intelligence."}
    for scenario in ("open_uniform", "center_patch"):
        rows = {}
        for model in ALL_MODELS:
            r = run_policy_fn(model, scenario, 12_101, diagnostic_substrate_forager_v1)
            rows[model] = _summ(r)
        out[scenario] = rows
    # paired comparison against no-substrate D
    out["reward_sum_delta_vs_D"] = {}
    for scenario in ("open_uniform", "center_patch"):
        d = out[scenario]["D"]["reward_sum"]
        out["reward_sum_delta_vs_D"][scenario] = {
            m: out[scenario][m]["reward_sum"] - d for m in SUBSTRATE_MODELS}
    return out


def main():
    B.log(STAGE, "==== Stage B start ====")
    out = {"stage": "B", "phase": "12B"}
    out["observation_action_sensitivity"] = observation_action_sensitivity()
    B.log(STAGE, "observation/action sensitivity done")
    out["counterfactual_ablation"] = counterfactual_ablation()
    B.log(STAGE, "counterfactual ablation done")
    out["end_to_end_detectability"] = end_to_end_detectability()
    B.log(STAGE, "end-to-end detectability done")
    path = B.atomic_json("stage_b_sensitivity.json", out)
    print("wrote", path)
    _summarize(out)
    return 0


def _summarize(out):
    print("\n=== Stage B summary ===")
    s = out["observation_action_sensitivity"]
    for model in s:
        print(f"\n{model} controlled-state primary signals (none/own/north):")
        for pat in ("none", "own", "north"):
            print(f"   {pat}: {[round(v,5) for v in s[model]['states'][pat]['primary_signals']]}")
        for pol in list(B.POLICIES) + [DIAG_NAME]:
            a = s[model]["actions"][pol]
            print(f"   {pol}: none={a['none']} own={a['own']} north={a['north']} "
                  f"changes={a['changes_with_substrate']}")
    print("\nEnd-to-end diagnostic policy reward sums (both agents):")
    for sc in ("open_uniform", "center_patch"):
        rows = out["end_to_end_detectability"][sc]
        print(f"  {sc}: " + " ".join(f"{m}={rows[m]['reward_sum']:.4f}" for m in ALL_MODELS))
    print("  delta vs D:", out["end_to_end_detectability"]["reward_sum_delta_vs_D"])


if __name__ == "__main__":
    sys.exit(main())
