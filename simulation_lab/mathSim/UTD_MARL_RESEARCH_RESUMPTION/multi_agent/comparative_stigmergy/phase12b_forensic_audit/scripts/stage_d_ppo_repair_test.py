"""
Stage D — PPO infrastructure repair verification.

Preserves and reproduces the two original defects, then verifies the isolated
repaired module (`ppo_architecture_repaired.py`).  NO optimizer update, NO policy
training, NO hyperparameter tuning is performed.  The only optimizer-state mutation
is a hand-seeded serialization probe (documented), never a gradient step.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import p12b_common as B

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
ORIG_PATH = os.path.join(
    "/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION",
    "UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py")
REPAIRED_PATH = os.path.join(os.path.dirname(_HERE), "ppo_repair",
                             "ppo_architecture_repaired.py")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def record_original_defects(orig):
    """Reproduce (do not fix) the two original blockers as preserved evidence."""
    defects = {}
    # Defect 1: native low-dimensional forward failures
    fwd = {}
    for dim in (7, 12, 17, 32):
        a = orig.PPODiscreteActor(observation_dim=dim)
        try:
            out = a(torch.zeros(2, dim))
            fwd[dim] = {"ok": True, "out_shape": list(out.shape)}
        except Exception as e:
            fwd[dim] = {"ok": False, "error": repr(e)}
    defects["native_forward_by_dim"] = fwd
    # Defect 2: save_checkpoint NameError
    try:
        ag = orig.PPOAgent(actor=orig.PPODiscreteActor(observation_dim=32),
                           critic=orig.PPOCritic(observation_dim=32))
        import tempfile
        p = os.path.join(tempfile.mkdtemp(), "x.pt")
        ag.save_checkpoint(p)
        defects["save_checkpoint"] = {"ok": True}
    except Exception as e:
        defects["save_checkpoint"] = {"ok": False, "error": repr(e)}
    return defects


def _state_dict_equal(sd_a, sd_b):
    if set(sd_a) != set(sd_b):
        return False
    for k in sd_a:
        a, b = sd_a[k], sd_b[k]
        if isinstance(a, torch.Tensor):
            if not torch.equal(a, b):
                return False
        elif isinstance(a, dict):
            if not _state_dict_equal(a, b):
                return False
        else:
            if a != b:
                return False
    return True


def _optimizer_state_equal(oa, ob):
    if set(oa["state"].keys()) != set(ob["state"].keys()):
        return False
    for k in oa["state"]:
        for field in oa["state"][k]:
            a, b = oa["state"][k][field], ob["state"][k][field]
            if isinstance(a, torch.Tensor):
                if not torch.equal(a, b):
                    return False
            elif a != b:
                return False
    return True


def test_repaired_static(rep):
    res = {"forward": {}, "shape_and_contract": True}
    for dim in (7, 12, 17, 32):
        actor = rep.PPODiscreteActor(observation_dim=dim)
        critic = rep.PPOCritic(observation_dim=dim)
        xb = torch.randn(4, dim)
        x1 = torch.randn(dim)
        lb = actor(xb)
        l1 = actor(x1)
        vb = critic(xb)
        v1 = critic(x1)
        ok = (tuple(lb.shape) == (4, 6) and tuple(l1.shape) == (6,)
              and tuple(vb.shape) == (4, 1) and tuple(v1.shape) == (1,)
              and bool(torch.isfinite(lb).all()) and bool(torch.isfinite(vb).all()))
        # explicit rejection of a mismatched width (no silent pad/truncate)
        rejected = False
        try:
            actor(torch.zeros(2, dim + 1))
        except ValueError:
            rejected = True
        res["forward"][dim] = {"ok": ok, "actor_batch_shape": list(lb.shape),
                               "actor_single_shape": list(l1.shape),
                               "critic_batch_shape": list(vb.shape),
                               "critic_single_shape": list(v1.shape),
                               "mismatch_rejected": rejected,
                               "finite": bool(torch.isfinite(lb).all())}
        res["shape_and_contract"] = res["shape_and_contract"] and ok and rejected
    # capacity-controlled 32-D still supported
    res["cc_32_supported"] = res["forward"][32]["ok"]
    res["native_12_17_7_supported"] = all(res["forward"][d]["ok"] for d in (7, 12, 17))
    return res


def test_checkpoint_roundtrip(rep, dim=12):
    torch.manual_seed(1234)
    actor = rep.PPODiscreteActor(observation_dim=dim)
    critic = rep.PPOCritic(observation_dim=dim)
    agent = rep.PPOAgent(actor=actor, critic=critic)
    agent.total_steps = 777
    agent.update_count = 5
    agent.epoch = 3
    agent.rng_state = {"probe": [1, 2, 3]}

    # Hand-seed optimizer state (serialization probe only; NO gradient step).
    for p in agent.actor.parameters():
        agent.actor_optimizer.state[p] = {
            "step": 5,
            "exp_avg": torch.full_like(p, 0.1),
            "exp_avg_sq": torch.full_like(p, 0.2),
        }
    for p in agent.critic.parameters():
        agent.critic_optimizer.state[p] = {
            "step": 5,
            "exp_avg": torch.full_like(p, 0.3),
            "exp_avg_sq": torch.full_like(p, 0.4),
        }
    saved_actor_opt = _tensor_to_list(agent.actor_optimizer.state_dict())
    obs = np.random.RandomState(0).randn(dim).astype(np.float32)
    a_before, lp_before = agent.select_action(obs, deterministic=True)

    import tempfile
    path = os.path.join(tempfile.mkdtemp(), f"ckpt_{dim}.pt")
    agent.save_checkpoint(path, advantage_estimator="gae")

    actor2 = rep.PPODiscreteActor(observation_dim=dim)
    critic2 = rep.PPOCritic(observation_dim=dim)
    agent2 = rep.PPOAgent(actor=actor2, critic=critic2)
    meta = agent2.load_checkpoint(path, strict=True)
    a_after, lp_after = agent2.select_action(obs, deterministic=True)

    params_equal = all(torch.equal(p, q) for p, q in
                       zip(agent.actor.state_dict().values(), agent2.actor.state_dict().values()))
    critic_equal = all(torch.equal(p, q) for p, q in
                       zip(agent.critic.state_dict().values(), agent2.critic.state_dict().values()))
    opt_equal = (_optimizer_state_equal(agent.actor_optimizer.state_dict(),
                                        agent2.actor_optimizer.state_dict())
                 and _optimizer_state_equal(agent.critic_optimizer.state_dict(),
                                            agent2.critic_optimizer.state_dict()))
    return {
        "dim": dim, "saved": True, "loaded": True,
        "actor_params_equal": params_equal,
        "critic_params_equal": critic_equal,
        "optimizer_state_equal": opt_equal,
        "metadata_total_steps": agent2.total_steps,
        "metadata_update_count": agent2.update_count,
        "metadata_epoch": agent2.epoch,
        "metadata_match": (agent2.total_steps == 777 and agent2.update_count == 5
                           and agent2.epoch == 3),
        "rng_state_restored": agent2.rng_state == {"probe": [1, 2, 3]},
        "config_estimator": meta["config"].get("advantage_estimator"),
        "config_obs_dim": meta["config"].get("actor_observation_dim"),
        "deterministic_action_before": int(a_before),
        "deterministic_action_after": int(a_after),
        "deterministic_inference_equal": int(a_before) == int(a_after),
        "load_meta": {k: v for k, v in meta.items() if k != "rollout_buffer"},
    }


def _tensor_to_list(sd):
    def conv(o):
        if isinstance(o, torch.Tensor):
            return o.detach().cpu().tolist()
        if isinstance(o, dict):
            return {k: conv(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [conv(v) for v in o]
        return o
    return conv(sd)


def test_rollout_buffer(rep, dim=17):
    buf = rep.RolloutBuffer(dim, 6, buffer_size=8, estimator="gae")
    for i in range(3):
        buf.add(np.full(dim, i, dtype=np.float32), action=i, log_prob=-0.1 * i,
                reward=float(i), value=0.5 * i, done=False, truncated=False,
                agent_id=i % 2, episode_id=0)
    actor = rep.PPODiscreteActor(observation_dim=dim)
    critic = rep.PPOCritic(observation_dim=dim)
    agent = rep.PPOAgent(actor=actor, critic=critic)
    import tempfile
    path = os.path.join(tempfile.mkdtemp(), "buf_ckpt.pt")
    agent.save_checkpoint(path, buffer=buf)

    actor2 = rep.PPODiscreteActor(observation_dim=dim)
    critic2 = rep.PPOCritic(observation_dim=dim)
    agent2 = rep.PPOAgent(actor=actor2, critic=critic2)
    meta = agent2.load_checkpoint(path, strict=True, restore_buffer=True)
    rb = meta["rollout_buffer"]
    return {
        "buffer_saved": rb is not None,
        "estimator": rb["estimator"] if rb else None,
        "pos": rb["pos"] if rb else None,
        "observations_equal": bool(np.array_equal(rb["observations"], buf.observations[:3])) if rb else False,
        "actions_equal": bool(np.array_equal(rb["actions"], buf.actions[:3])) if rb else False,
        "agent_ids_equal": bool(np.array_equal(rb["agent_ids"], buf.agent_ids[:3])) if rb else False,
        "config_estimator": meta["config"].get("advantage_estimator"),
    }


def test_real_backend_dims(rep):
    """Feed actual environment observations (native + CC) for all four backends."""
    out = {}
    for model in B.MODELS:
        env = B.make_env(model, seed=12_101, max_steps=4)
        B.setup_scenario(env, "open_uniform", 12_101)
        for _ in range(3):
            env.step([0, 0])
        obs = env.observe(0, "cc")
        for mode, o in (("cc", env.observe(0, "cc")), ("native", env.observe(0, "native"))):
            dim = int(o.size)
            actor = rep.PPODiscreteActor(observation_dim=dim)
            critic = rep.PPOCritic(observation_dim=dim)
            agent = rep.PPOAgent(actor=actor, critic=critic)
            logits = actor(o)
            val = critic(o)
            a, lp = agent.select_action(o, deterministic=True)
            out[f"{model}|{mode}"] = {
                "obs_dim": dim, "actor_ok": bool(torch.isfinite(logits).all()),
                "critic_ok": bool(torch.isfinite(val).all()),
                "action": int(a), "log_prob_finite": bool(np.isfinite(lp)),
            }
    return out


def main():
    B.log("stage_d", "==== Stage D PPO repair tests start ====")
    orig = _load("ppo_orig", ORIG_PATH)
    rep = _load("ppo_rep", REPAIRED_PATH)

    out = {"stage": "D", "phase": "12B",
           "original_path": ORIG_PATH, "repaired_path": REPAIRED_PATH,
           "torch_version": torch.__version__,
           "no_training_updates": True,
           "original_defects_preserved": record_original_defects(orig)}
    B.log("stage_d", "original defects recorded")
    out["repaired_static"] = test_repaired_static(rep)
    B.log("stage_d", "repaired static done")
    out["checkpoint_roundtrip"] = {
        "dim12": test_checkpoint_roundtrip(rep, 12),
        "dim17": test_checkpoint_roundtrip(rep, 17),
        "dim7": test_checkpoint_roundtrip(rep, 7),
        "dim32": test_checkpoint_roundtrip(rep, 32),
    }
    B.log("stage_d", "checkpoint roundtrip done")
    out["rollout_buffer"] = test_rollout_buffer(rep)
    B.log("stage_d", "rollout buffer done")
    out["real_backend_dims"] = test_real_backend_dims(rep)
    B.log("stage_d", "real backend dims done")

    # overall verdict
    od = out["original_defects_preserved"]
    repaired_ok = (out["repaired_static"]["cc_32_supported"]
                   and out["repaired_static"]["native_12_17_7_supported"])
    ck = out["checkpoint_roundtrip"]
    ck_ok = all(v["metadata_match"] and v["deterministic_inference_equal"]
                and v["optimizer_state_equal"] and v["actor_params_equal"]
                for v in ck.values())
    buf_ok = (out["rollout_buffer"]["buffer_saved"]
              and out["rollout_buffer"]["observations_equal"]
              and out["rollout_buffer"]["actions_equal"])
    real_ok = all(v["actor_ok"] and v["critic_ok"] for v in out["real_backend_dims"].values())
    out["verdict"] = {
        "original_forward_fails_low_dim": not od["native_forward_by_dim"][12]["ok"],
        "original_save_fails": not od["save_checkpoint"]["ok"],
        "repaired_actor_critic_all_dims": repaired_ok,
        "repaired_checkpoint_roundtrip": ck_ok,
        "repaired_rollout_buffer": buf_ok,
        "repaired_real_backends": real_ok,
        "all_repaired_checks_pass": bool(repaired_ok and ck_ok and buf_ok and real_ok),
    }
    path = B.atomic_json("stage_d_ppo_repair_tests.json", out)
    print("wrote", path)
    print(json.dumps(out["verdict"], indent=2))
    print("original defects:", json.dumps(od, indent=2)[:1200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
