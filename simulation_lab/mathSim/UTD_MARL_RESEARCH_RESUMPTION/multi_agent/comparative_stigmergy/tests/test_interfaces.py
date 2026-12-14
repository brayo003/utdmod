"""
tests/test_interfaces.py
========================
Verifies the common `Substrate` contract is honoured uniformly by Models A/B/C/D (§6).
"""
from __future__ import annotations

import json

import _path  # noqa: F401  (sets sys.path)
import numpy as np

import cstig_common as C
from substrate_interface import ChannelSpec, Substrate
from comparative_environment import ComparativeEnv, make_substrate, MODELS
import observation_adapter as OA


def run(n_steps: int = 40, seed: int = 7) -> dict:
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"check": name, "pass": bool(cond), "detail": str(detail)})

    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(n_steps)]

    for model in MODELS:
        sub = make_substrate(model)
        chk(f"{model}:is_substrate", isinstance(sub, Substrate), type(sub).__name__)
        sub.reset(seed=0, grid_size=(8, 8))
        ch = sub.channels()
        chk(f"{model}:channels_are_specs", all(isinstance(c, ChannelSpec) for c in ch),
            [c.name for c in ch])
        # value() returns a float for every declared channel
        ok_val = True
        for c in ch:
            v = sub.value(3, 4, c.name)
            ok_val = ok_val and isinstance(v, float)
        chk(f"{model}:value_returns_float", ok_val)
        # observe() returns a 1-D float array
        ob = sub.observe((3, 4))
        chk(f"{model}:observe_is_1d", isinstance(ob, np.ndarray) and ob.ndim == 1, ob.shape)
        # get_state / diagnostics JSON-serialisable
        try:
            json.dumps(sub.get_state()); json.dumps(sub.diagnostics())
            chk(f"{model}:state_json_serialisable", True)
        except (TypeError, ValueError) as e:
            chk(f"{model}:state_json_serialisable", False, repr(e))
        chk(f"{model}:no_reward_attr",
            not any(a in dir(sub) for a in ("reward", "reward_fn", "_reward")),
            "substrate must not compute reward")

        # determinism: same action sequence -> identical state
        e1 = ComparativeEnv(model, grid_size=(8, 8), n_agents=2, max_steps=n_steps, seed=1)
        e2 = ComparativeEnv(model, grid_size=(8, 8), n_agents=2, max_steps=n_steps, seed=1)
        for t in range(n_steps):
            e1.step([actions[t], actions[(t + 1) % n_steps]])
            e2.step([actions[t], actions[(t + 1) % n_steps]])
        s1, s2 = e1.snapshot(), e2.snapshot()
        same = (s1["pos"] == s2["pos"]
                and np.array_equal(np.array(s1["resource"]), np.array(s2["resource"])))
        chk(f"{model}:deterministic", bool(same))

        # Model D: no persistence
        if model == "D":
            chk("D:no_channels", len(ch) == 0)
            d = make_substrate("D")
            d.reset(seed=0, grid_size=(8, 8))
            d.deposit(0, (2, 2), C.HARVEST, 0.1)
            d.evolve()
            chk("D:deposit_evolve_noop", d.get_state() == {"fields": {}})

        # capacity-controlled observation: fixed dim, valid mask
        env = ComparativeEnv(model, grid_size=(8, 8), n_agents=2, max_steps=5, seed=1)
        obs = env.observe(0, "cc")
        chk(f"{model}:cc_obs_dim", obs.shape == (C.CC_OBS_DIM,), obs.shape)
        mask = OA.slot_mask(env.substrate.name)
        chk(f"{model}:slot_mask_len", len(mask) == 5, mask)
        # structural-zero slots must be exactly 0 in the observation
        x, y = env.pos[0]
        if 0 <= x < env.w and 0 <= y < env.h:
            cell0 = obs[0:6]  # centre cell block
            zeros_ok = all((cell0[1 + j] == 0.0) for j in range(5) if not mask[j])
            chk(f"{model}:structural_zeros_exact", zeros_ok, list(cell0))
        # native observation dim matches the documented adapter
        chk(f"{model}:native_dim", env.observe(0, "native").shape == (OA.native_dim(env.substrate.name),),
            OA.native_dim(env.substrate.name))

    return {"name": "test_interfaces", "checks": checks,
            "passed": all(c["pass"] for c in checks)}


if __name__ == "__main__":
    import json as _j
    print(_j.dumps(run(), indent=2))
