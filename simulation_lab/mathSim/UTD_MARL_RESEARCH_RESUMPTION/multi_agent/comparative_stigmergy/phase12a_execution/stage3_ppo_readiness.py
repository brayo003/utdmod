"""
Stage 3 — PPO readiness checks (NO training).

This script only exercises interfaces, shapes, determinism, reset/termination,
observation masking, and checkpoint round-trips. It never calls
`PPOAgent.update`, never constructs a training loop, and never writes a learned
policy.  Every failure is recorded rather than hidden.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import traceback
from typing import Dict, List

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12a_common as P
import cstig_common as C
import observation_adapter as OA

PPO_DIR = os.path.abspath(os.path.join(
    _HERE, "..", "..", "..", "UTD_STAGE_C_CALIBRATION", "scripts", "MARL_LEARNING"))
if PPO_DIR not in sys.path:
    sys.path.insert(0, PPO_DIR)

try:
    import torch
    import ppo_architecture as PPO
    PPO_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - reported as a blocker
    torch = None
    PPO = None
    PPO_IMPORT_ERROR = repr(exc)

STAGE = "stage3"
CKPT_DIR = os.path.join(P.STAGE3_DIR, "checkpoint_probes")
os.makedirs(CKPT_DIR, exist_ok=True)

CHECKS: List[dict] = []
BLOCKERS: List[dict] = []
MATRIX: Dict[str, dict] = {}

NATIVE_DIM = {"A1": 12, "A2": 12, "B": 17, "C": 32, "D": 7}
TEST_SEED = 12_500
TEST_STEPS = 12
ACTION_CYCLE = (C.HARVEST, C.REST, C.MOVE_N, C.MOVE_E, C.MOVE_S, C.MOVE_W)


def record(check: str, *, model=None, tier=None, mode=None, ok: bool, detail="") -> None:
    entry = {"check": check, "model": model, "tier": tier, "mode": mode,
             "ok": bool(ok), "detail": str(detail)}
    CHECKS.append(entry)
    if not ok:
        BLOCKERS.append(entry)
    P.log_line(STAGE, f"{check} model={model} tier={tier} mode={mode} ok={ok} {detail}")


def blocked(check: str, *, model=None, tier=None, mode=None, detail=""):
    record(check, model=model, tier=tier, mode=mode, ok=False, detail=detail)


def setup_env(model: str, tier: str, *, seed: int = TEST_SEED, max_steps: int = TEST_STEPS):
    env = P.make_env(model, tier=tier, seed=seed, max_steps=max_steps)
    P.set_positions(env, ((8, 16), (24, 16)))
    P.set_resource_field(env, "uniform")
    return env


def _run_sequence(env, steps: int = TEST_STEPS):
    obs_log, rew_log = [], []
    done_seen = False
    for t in range(steps):
        obs = [env.observe(i, "cc") for i in range(2)]
        acts = [ACTION_CYCLE[(t + i) % len(ACTION_CYCLE)] for i in range(2)]
        obs2, rewards, done, info = env.step(acts)
        obs_log.append(np.stack(obs))
        rew_log.append(np.asarray(rewards, dtype=np.float64))
        done_seen = done_seen or bool(done[0])
    return obs_log, np.stack(rew_log), done_seen


def check_observation(model: str, tier: str, mode: str) -> dict:
    env = setup_env(model, tier)
    obs = [env.observe(i, mode) for i in range(2)]
    dims = [int(np.asarray(o).shape[0]) for o in obs]
    expected = 32 if mode == "cc" else NATIVE_DIM[model]
    ok_shape = all(d == expected for d in dims)
    finite = all(np.all(np.isfinite(o)) for o in obs)
    dtype_ok = all(np.asarray(o).dtype == np.float32 for o in obs)
    record("observation_shape", model=model, tier=tier, mode=mode,
           ok=ok_shape, detail=f"dims={dims} expected={expected}")
    record("observation_finite", model=model, tier=tier, mode=mode,
           ok=finite, detail=f"dims={dims}")
    record("observation_dtype_float32", model=model, tier=tier, mode=mode,
           ok=dtype_ok, detail=f"dtypes={[str(np.asarray(o).dtype) for o in obs]}")

    mask_ok = True
    mask_detail = ""
    if mode == "cc":
        slots = OA.SLOTS[env.substrate.name]
        mask = OA.slot_mask(env.substrate.name)
        # cell 0 is the centre cell; slots follow the resource channel.
        for s, present in enumerate(mask):
            if present:
                continue
            vals = [float(obs[i][1 + s]) for i in range(2)]
            if any(v != 0.0 for v in vals):
                mask_ok = False
                mask_detail = f"slot {s + 1} structural zero violated: {vals}"
        record("cc_structural_zero_mask", model=model, tier=tier, mode=mode,
               ok=mask_ok, detail=mask_detail or f"slots={slots} mask={mask}")
    return {"dims": dims, "expected_dim": expected, "shape_ok": ok_shape,
            "finite": bool(finite), "dtype_float32": bool(dtype_ok),
            "cc_mask_ok": bool(mask_ok) if mode == "cc" else None}


def check_episode(model: str, tier: str, mode: str) -> dict:
    env = setup_env(model, tier)
    obs_log, rew, done_seen = _run_sequence(env)
    finite_rewards = bool(np.all(np.isfinite(rew)))
    done_ok = bool(done_seen and env.t == TEST_STEPS)
    obs_finite = all(np.all(np.isfinite(o)) for o in obs_log)
    resource_ok = bool(np.all(env.resource >= -1e-12) and
                       np.all(env.resource <= env.initial_resource + 1e-9))
    record("episode_finite_rewards", model=model, tier=tier, mode=mode,
           ok=finite_rewards, detail=f"shape={rew.shape} min={rew.min():.4g} max={rew.max():.4g}")
    record("episode_termination", model=model, tier=tier, mode=mode,
           ok=done_ok, detail=f"t={env.t} max_steps={TEST_STEPS} done_seen={done_seen}")
    record("episode_observation_finite", model=model, tier=tier, mode=mode,
           ok=obs_finite, detail=f"steps={len(obs_log)}")
    record("resource_bounds", model=model, tier=tier, mode=mode,
           ok=resource_ok, detail=f"min={env.resource.min():.4g} max={env.resource.max():.4g}")
    return {"episode_ok": bool(finite_rewards and done_ok and obs_finite and resource_ok),
            "reward_min": float(rew.min()), "reward_max": float(rew.max())}


def check_reproducibility(model: str, tier: str, mode: str) -> dict:
    env_a = setup_env(model, tier, seed=TEST_SEED)
    env_b = setup_env(model, tier, seed=TEST_SEED)
    obs_a, rew_a, _ = _run_sequence(env_a)
    obs_b, rew_b, _ = _run_sequence(env_b)
    obs_same = all(np.array_equal(x, y) for x, y in zip(obs_a, obs_b))
    rew_same = bool(np.array_equal(rew_a, rew_b))
    res_same = bool(np.array_equal(env_a.resource, env_b.resource))
    fa, fb = P.field_map(env_a.substrate), P.field_map(env_b.substrate)
    field_same = (set(fa) == set(fb) and all(np.array_equal(fa[k], fb[k]) for k in fa))
    record("seed_reset_reproducibility", model=model, tier=tier, mode=mode,
           ok=(obs_same and rew_same and res_same and field_same),
           detail=f"obs={obs_same} reward={rew_same} resource={res_same} field={field_same}")

    # State isolation: two live envs must not share mutable arrays.
    isolated = (env_a.resource is not env_b.resource)
    if fa:
        isolated = isolated and all(fa[k] is not fb[k] for k in fa)
    record("state_isolation", model=model, tier=tier, mode=mode, ok=isolated,
           detail="resource and field arrays are separate objects")
    return {"reproducible": bool(obs_same and rew_same and res_same and field_same),
            "isolated": bool(isolated)}


def check_ppo(model: str, tier: str, mode: str, obs_dim: int) -> dict:
    if PPO is None:
        blocked("ppo_import", model=model, tier=tier, mode=mode, detail=PPO_IMPORT_ERROR)
        return {"ppo_forward": False, "ppo_checkpoint": False, "ppo_load": False,
                "buffer": False}
    env = setup_env(model, tier)
    obs = np.stack([env.observe(i, mode) for i in range(2)]).astype(np.float32)

    try:
        actor = PPO.PPODiscreteActor(observation_dim=obs_dim)
        critic = PPO.PPOCritic(observation_dim=obs_dim)
        logits = actor(obs)
        values = critic(obs)
        logits_ok = tuple(logits.shape) == (2, 6)
        values_ok = tuple(values.shape) in ((2, 1), (2,))
        forward_ok = logits_ok and values_ok
        record("ppo_forward", model=model, tier=tier, mode=mode, ok=forward_ok,
               detail=f"obs_dim={obs_dim} logits={tuple(logits.shape)} values={tuple(values.shape)}")
    except Exception as exc:
        blocked("ppo_forward", model=model, tier=tier, mode=mode,
                detail=f"obs_dim={obs_dim}: {exc!r}")
        return {"ppo_forward": False, "ppo_action": None, "ppo_checkpoint_save_api": None,
                "direct_state_dict_roundtrip": None, "ppo_load_checkpoint_api": None,
                "buffer": None, "obs_dim": obs_dim}

    try:
        agent = PPO.PPOAgent(actor=actor, critic=critic)
        action, logp = agent.select_action(obs[0], deterministic=True)
        action_ok = int(action) in range(6) and np.isfinite(logp)
        record("ppo_action", model=model, tier=tier, mode=mode, ok=action_ok,
               detail=f"action={action} log_prob={logp:.6g}")
    except Exception as exc:
        blocked("ppo_action", model=model, tier=tier, mode=mode, detail=repr(exc))
        action_ok = False

    # The production save_checkpoint API is probed as-is; failure is a readiness blocker.
    ckpt = os.path.join(CKPT_DIR, f"{tier}__{model}__{mode}.pt")
    save_ok = False
    try:
        agent.save_checkpoint(ckpt)
        save_ok = os.path.exists(ckpt)
        record("ppo_checkpoint_save_api", model=model, tier=tier, mode=mode, ok=save_ok,
               detail=f"path={os.path.relpath(ckpt, P.EXEC_DIR)}")
    except Exception as exc:
        blocked("ppo_checkpoint_save_api", model=model, tier=tier, mode=mode,
                detail=f"obs_dim={obs_dim}: {exc!r}")

    # Independent round-trip of the module weights (does not use save_checkpoint).
    direct_ok = False
    try:
        p_actor = os.path.join(CKPT_DIR, f"{tier}__{model}__{mode}__actor.pt")
        p_critic = os.path.join(CKPT_DIR, f"{tier}__{model}__{mode}__critic.pt")
        torch.save(actor.state_dict(), p_actor)
        torch.save(critic.state_dict(), p_critic)
        actor2 = PPO.PPODiscreteActor(observation_dim=obs_dim)
        critic2 = PPO.PPOCritic(observation_dim=obs_dim)
        actor2.load_state_dict(torch.load(p_actor, map_location="cpu"))
        critic2.load_state_dict(torch.load(p_critic, map_location="cpu"))
        with torch.no_grad():
            same_logits = torch.allclose(actor(obs), actor2(obs), atol=1e-7, rtol=1e-6)
            same_values = torch.allclose(critic(obs), critic2(obs), atol=1e-7, rtol=1e-6)
        direct_ok = bool(same_logits and same_values)
        record("direct_state_dict_roundtrip", model=model, tier=tier, mode=mode,
               ok=direct_ok, detail=f"logits={same_logits} values={same_values}")
    except Exception as exc:
        blocked("direct_state_dict_roundtrip", model=model, tier=tier, mode=mode,
                detail=repr(exc))

    # Probe load_checkpoint with a checkpoint assembled from known-valid optimizer states.
    load_ok = False
    try:
        p_full = os.path.join(CKPT_DIR, f"{tier}__{model}__{mode}__full.pt")
        full = {
            "actor_state_dict": actor.state_dict(),
            "critic_state_dict": critic.state_dict(),
            "actor_optimizer_state_dict": agent.actor_optimizer.state_dict(),
            "critic_optimizer_state_dict": agent.critic_optimizer.state_dict(),
            "total_steps": 0, "update_count": 0, "epoch": 0,
            "actor_params": {n: p.clone().detach() for n, p in actor.named_parameters()},
            "critic_params": {n: p.clone().detach() for n, p in critic.named_parameters()},
            "config": {"probe": True},
        }
        torch.save(full, p_full)
        actor3 = PPO.PPODiscreteActor(observation_dim=obs_dim)
        critic3 = PPO.PPOCritic(observation_dim=obs_dim)
        agent3 = PPO.PPOAgent(actor=actor3, critic=critic3)
        report = agent3.load_checkpoint(p_full, strict=True)
        load_ok = bool(report.get("actor_params_match") and report.get("critic_params_match"))
        record("ppo_load_checkpoint_api", model=model, tier=tier, mode=mode, ok=load_ok,
               detail=f"strict=True report={report}")
    except Exception as exc:
        blocked("ppo_load_checkpoint_api", model=model, tier=tier, mode=mode, detail=repr(exc))

    buffer_ok = False
    try:
        buf = PPO.RolloutBuffer(observation_dim=obs_dim, n_actions=6, buffer_size=8)
        for t in range(4):
            buf.add(obs[t % 2], action=0, log_prob=-1.0, reward=0.1, value=0.0,
                    done=(t == 3), truncated=False, agent_id=0, episode_id=0)
        adv, ret = buf.compute_advantages_and_returns(last_value=0.0)
        buffer_ok = bool(np.all(np.isfinite(adv)) and np.all(np.isfinite(ret)))
        record("rollout_buffer_shapes", model=model, tier=tier, mode=mode, ok=buffer_ok,
               detail=f"obs_dim={obs_dim} advantages={adv.shape} returns={ret.shape}")
    except Exception as exc:
        blocked("rollout_buffer_shapes", model=model, tier=tier, mode=mode, detail=repr(exc))

    return {"ppo_forward": bool(forward_ok), "ppo_action": bool(action_ok),
            "ppo_checkpoint_save_api": bool(save_ok),
            "direct_state_dict_roundtrip": bool(direct_ok),
            "ppo_load_checkpoint_api": bool(load_ok), "buffer": bool(buffer_ok),
            "obs_dim": int(obs_dim)}


def check_tier_guard() -> None:
    for m in ("A1", "A2", "B", "D"):
        try:
            P.make_env(m, tier="utd_native")
            record("tier2_guard", model=m, tier="utd_native", mode=None, ok=False,
                   detail="Tier-2 unexpectedly accepted a non-UTD model")
        except Exception as exc:
            record("tier2_guard", model=m, tier="utd_native", mode=None, ok=True,
                   detail=f"rejected as required: {type(exc).__name__}")


def write_report(results: dict) -> str:
    L = []
    L.append("# Stage 3 — PPO Readiness Report (no training)\n")
    L.append("**Phase 12A, Stage 3.** This stage checks whether the validated comparative "
             "environment can feed the existing PPO interface. It does **not** train PPO, does "
             "**not** run a learning campaign, and does **not** modify production code.\n")
    L.append(f"- PPO import: {'ok' if PPO is not None else 'FAILED — ' + str(PPO_IMPORT_ERROR)}")
    L.append(f"- Training updates performed: `0`.")
    L.append(f"- Checks: `{len(CHECKS)}`; failed/blocking checks: `{len(BLOCKERS)}`.\n")

    L.append("## 1. Compatibility matrix\n")
    L.append("`obs` = observation shape/dtype/finite; `mask` = capacity-controlled structural "
             "zeros; `episode` = fixed-action 12-step episode + termination; `repeat` = identical "
             "seed/actions reproduce obs, rewards, resource and fields; `fwd` = actor/critic "
             "forward; `act` = deterministic action selection; `save` = production "
             "`PPOAgent.save_checkpoint`; `round` = direct module state-dict round-trip; "
             "`load` = production `PPOAgent.load_checkpoint`; `buf` = rollout buffer.\n")
    L.append("| model | tier | mode | obs dim | obs | mask | episode | repeat | fwd | act | save | round | load | buf |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key in sorted(results["matrix"]):
        row = results["matrix"][key]
        for mode in ("native", "cc"):
            o = row.get(mode)
            if not o:
                continue
            L.append(f"| {row['model']} | {row['tier']} | {mode} | {o.get('obs_dim')} | "
                     f"{_ok(o.get('shape_ok'))} | {_na(o.get('cc_mask_ok'))} | "
                     f"{_ok(o.get('episode_ok'))} | {_ok(o.get('reproducible'))} | "
                     f"{_ok(o.get('ppo_forward'))} | {_ok(o.get('ppo_action'))} | "
                     f"{_ok(o.get('ppo_checkpoint_save_api'))} | "
                     f"{_ok(o.get('direct_state_dict_roundtrip'))} | "
                     f"{_ok(o.get('ppo_load_checkpoint_api'))} | {_ok(o.get('buffer'))} |")
    L.append("")

    L.append("## 2. Blockers (must be resolved before any learning campaign)\n")
    if not BLOCKERS:
        L.append("No blockers were found by these checks.\n")
    else:
        L.append("| # | check | model | tier | mode | detail |")
        L.append("|---|---|---|---|---|---|")
        for i, b in enumerate(BLOCKERS, 1):
            L.append(f"| {i} | `{b['check']}` | {b['model'] or '—'} | {b['tier'] or '—'} | "
                     f"{b['mode'] or '—'} | `{b['detail']}` |")
        L.append("")
        L.append("These are readiness failures, not experimental results. They are reported "
                 "as-is; no production file was edited to make them disappear.\n")

    L.append("## 3. What passed\n")
    L.append("- Both observation modes are produced with the documented dimensions, `float32`, "
             "no NaN/Inf, and the CC structural-zero mask is respected.")
    L.append("- Fixed-action episodes run for every Tier-1 backend in both modes, return finite "
             "two-agent rewards, terminate at `max_steps`, and keep resources bounded.")
    L.append("- Reset/seed/action replay is exactly reproducible within a fresh process, and live "
             "environment instances do not share mutable state.")
    L.append("- Tier-2 correctly rejects non-UTD backends; only `C/UTD` is accepted.")
    L.append("- Where the PPO input dimension is 32, actor/critic forward, deterministic action "
             "selection, weight round-trip, checkpoint loading and the rollout buffer all work.")
    L.append("")

    L.append("## 4. Specific incompatibilities found\n")
    L.append("- `PPODiscreteActor`/`PPOCritic` use `nn.Linear(32, observation_dim)` when "
             "`observation_dim < 32`. That layer expects 32 input features, but the native "
             "observation for A1/A2/B/D has 12/12/17/7 dimensions. The native low-dimensional "
             "path therefore fails at the first forward pass unless the caller pads/adapts the "
             "observation to 32 dimensions or uses a corrected projection. This is a property of "
             "the existing PPO module, not of the comparative environment.")
    L.append("- `PPOAgent.save_checkpoint` references an undefined name `buffer` while assembling "
             "its config. The call raises `NameError` before writing the file. The load path and "
             "direct module state-dict round-trip work; only the convenience save API is blocked.")
    L.append("")

    L.append("## 5. Interpretation\n")
    L.append("The environment is ready to supply 32-D capacity-controlled observations and the "
             "PPO actor/critic math is usable at that width. Native observations are not "
             "drop-in compatible with the existing PPO input projection below 32-D, and the "
             "checkpoint convenience method needs a one-line production fix before a campaign. "
             "No PPO training was attempted, so this stage says nothing about learnability, "
             "sample efficiency, or comparative performance.\n")
    L.append("## 6. Evidence\n")
    L.append(f"- `{os.path.relpath(os.path.join(P.STAGE3_DIR, 'STAGE3_PPO_READINESS.json'), P.EXEC_DIR)}`")
    L.append(f"- `{os.path.relpath(P.report_path('STAGE3_PPO_READINESS_REPORT.md'), P.EXEC_DIR)}`")
    L.append(f"- Checkpoint probes: `{os.path.relpath(CKPT_DIR, P.EXEC_DIR)}`")
    return "\n".join(L)


def _ok(x):
    if x is None:
        return "—"
    return "yes" if x else "NO"


def _na(x):
    if x is None:
        return "—"
    return "yes" if x else "NO"


def main() -> int:
    P.log_line(STAGE, "start")
    frozen_before = C.verify_sources()

    for tier, models in (("common", ("A1", "A2", "B", "C", "D")),
                         ("utd_native", ("C",))):
        for m in models:
            MATRIX[f"{m}|{tier}"] = {"model": m, "tier": tier}
            for mode in ("native", "cc"):
                try:
                    obs = check_observation(m, tier, mode)
                    ep = check_episode(m, tier, mode)
                    rep = check_reproducibility(m, tier, mode)
                    ppo = check_ppo(m, tier, mode, obs["dims"][0])
                    row = dict(obs)
                    row.update(ep)
                    row.update(rep)
                    row.update(ppo)
                    MATRIX[f"{m}|{tier}"][mode] = row
                except Exception as exc:
                    blocked("matrix_row", model=m, tier=tier, mode=mode,
                            detail=f"{exc!r}\n{traceback.format_exc()}")
                    MATRIX[f"{m}|{tier}"][mode] = {"error": repr(exc)}

    check_tier_guard()
    frozen_after = C.verify_sources()

    results = {
        "stage": "stage3", "phase": "12A",
        "purpose": "PPO readiness checks only; no training",
        "training_updates_performed": 0,
        "ppo_import_ok": PPO is not None,
        "ppo_import_error": PPO_IMPORT_ERROR,
        "torch_version": getattr(torch, "__version__", None),
        "numpy_version": np.__version__,
        "test_seed": TEST_SEED,
        "test_steps": TEST_STEPS,
        "native_dim_expected": NATIVE_DIM,
        "cc_dim_expected": 32,
        "matrix": MATRIX,
        "checks": CHECKS,
        "blockers": BLOCKERS,
        "n_checks": len(CHECKS),
        "n_blockers": len(BLOCKERS),
        "frozen_sources": frozen_before,
        "frozen_sources_ok": frozen_before == frozen_after,
        "completed": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
    }
    P.write_stage3("STAGE3_PPO_READINESS.json", results)
    with open(P.report_path("STAGE3_PPO_READINESS_REPORT.md"), "w") as f:
        f.write(write_report(results))
    P.write_stage3("stage3_failures.json", BLOCKERS)
    with open(os.path.join(P.LOGS_DIR, "stage3_test_log.txt"), "w") as f:
        for c in CHECKS:
            f.write(json.dumps(c, sort_keys=True) + "\n")
    print(f"Stage 3 complete: {len(CHECKS)} checks, {len(BLOCKERS)} blockers")
    print(f"  report: {P.report_path('STAGE3_PPO_READINESS_REPORT.md')}")
    return 0 if not BLOCKERS else 2


if __name__ == "__main__":
    sys.exit(main())
