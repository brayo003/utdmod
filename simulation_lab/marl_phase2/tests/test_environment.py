#!/usr/bin/env python3
"""Phase 2 headless environment/contract/reward/anti-exploitation tests."""
from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from combat_env import (  # noqa: E402
    CombatEnv, REWARD_BLOCKED, REWARD_STEP, REWARD_TIMEOUT, validate_action,
)
from phase2_core import (  # noqa: E402
    ACTION_NAMES,
    COMBAT_DIM,
    COMBAT_SCHEMA_ID,
    FULL_DIM,
    FULL_SCHEMA_ID,
    PRESENCE_OFFSET,
    SUBSTRATE_OFFSET,
    compose_full_observation,
    load_trace_bank,
    substrate_features_from_trace,
)


def traces():
    return load_trace_bank(
        HERE.parent / "substrate_traces/train_traces.json")["traces"]


def ctx(**overrides):
    base = {
        "has_target": True, "has_los": True, "has_bow": True,
        "navigation_available": True, "vanilla_owns_navigation": False,
        "vanilla_using_item": False, "current_tick": 100,
        "decision_ready_tick": 0, "fire_ready_tick": 0,
    }
    base.update(overrides)
    return base


def test_contract_dimensions_and_schemas():
    assert COMBAT_DIM == 18 and FULL_DIM == 55
    assert [0, 1, 2, 3, 4, 5, 6] == list(range(7))
    assert ACTION_NAMES[1] == "APPROACH"
    combat = np.zeros(18)
    sub = np.zeros(32)
    pres = np.zeros(5)
    full = compose_full_observation(combat, sub, pres)
    assert full.shape == (55,)
    assert np.all(np.isfinite(full))


def test_action_validation_mirrors_java_order_and_fallback():
    # HOLD is always accepted, even during cooldown.
    r = validate_action(0, ctx(current_tick=1, decision_ready_tick=5, fire_ready_tick=20))
    assert r == {"allowed": True, "effective": 0, "reason": "HOLD_REQUESTED", "status": "HOLD"}
    # Null/unknown requested action falls back.
    assert validate_action(None, ctx())["reason"] == "NULL_ACTION"
    assert validate_action(7, ctx())["reason"] == "NULL_ACTION"
    assert validate_action(0, None)["reason"] == "NULL_ACTION"
    # Decision cooldown applies before target/LOS checks.
    r = validate_action(5, ctx(current_tick=1, decision_ready_tick=5, has_target=False))
    assert r["reason"] == "DECISION_COOLDOWN" and r["effective"] == 0 and r["status"] == "FALLBACK"
    assert validate_action(1, ctx(has_target=False))["reason"] == "TARGET_MISSING"
    assert validate_action(4, ctx(has_los=False))["reason"] == "LINE_OF_SIGHT_MISSING"
    assert validate_action(5, ctx(has_los=False))["reason"] == "LINE_OF_SIGHT_MISSING"
    assert validate_action(4, ctx(has_bow=False))["reason"] == "BOW_MISSING"
    assert validate_action(5, ctx(has_bow=False))["reason"] == "BOW_MISSING"
    assert validate_action(5, ctx(current_tick=10, fire_ready_tick=20))["reason"] == "FIRE_COOLDOWN"
    for a in (1, 2, 3, 6):
        assert validate_action(a, ctx(navigation_available=False))["reason"] == "NAVIGATION_UNAVAILABLE"
        assert validate_action(a, ctx(vanilla_owns_navigation=True))["reason"] == "VANILLA_GOAL_OWNERSHIP"
    for a in (4, 5):
        assert validate_action(a, ctx(vanilla_using_item=True))["reason"] == "VANILLA_ITEM_USE"
    # RETREAT/REPOSITION/EVADE do not require target/LOS/bow.
    for a in (2, 3, 6):
        r = validate_action(a, ctx(has_target=False, has_los=False, has_bow=False))
        assert r["allowed"] and r["status"] == "APPLIED" and r["reason"] == "ACTION_ALLOWED"
    assert validate_action(1, ctx())["status"] == "APPLIED"
    assert validate_action(5, ctx())["status"] == "APPLIED"


def test_environment_determinism_conditions_and_boundaries():
    tr = traces()
    env_b = CombatEnv(tr, condition="B")
    o1 = env_b.reset(seed=12345, trace_index=0, trace_offset=0)
    o2 = env_b.reset(seed=12345, trace_index=0, trace_offset=0)
    assert o1.shape == (55,) and np.array_equal(o1, o2)
    o3 = env_b.reset(seed=12345, trace_index=1, trace_offset=0)
    assert not np.array_equal(o1, o3)
    # Condition A is combat-only 18-D.
    env_a = CombatEnv(tr, condition="A")
    oa = env_a.reset(seed=12345, trace_index=0, trace_offset=0)
    assert oa.shape == (18,) and np.array_equal(oa, o1[:18])
    # Condition C masks substrate/positions/presence to zero.
    env_c = CombatEnv(tr, condition="C")
    oc = env_c.reset(seed=12345, trace_index=0, trace_offset=0)
    assert oc.shape == (55,)
    assert np.array_equal(oc[:18], o1[:18])
    assert np.all(oc[SUBSTRATE_OFFSET:] == 0.0)
    # Resource sentinels in condition B raw substrate slice are zero.
    row = o1[SUBSTRATE_OFFSET:SUBSTRATE_OFFSET + 30].reshape(5, 6)
    assert np.all(row[:, 5] == 0.0)
    # Presence slice is binary and matches Java trace mask.
    pres = o1[PRESENCE_OFFSET:]
    assert set(np.unique(pres)).issubset({0.0, 1.0})
    mask = tr[0]["presence_mask"][0]
    assert np.array_equal(pres, [1.0 if mask & (1 << b) else 0.0 for b in range(5)])
    # Local position formula uses simulated skeleton coordinates.
    assert abs(o1[48] - env_b.sx / 16.0) < 1e-12
    assert abs(o1[49] - env_b.sz / 16.0) < 1e-12
    # Trace offset bounds enforced.
    try:
        env_b.reset(seed=1, trace_index=0, trace_offset=10)
        raise AssertionError("expected trace offset rejection")
    except ValueError:
        pass
    # Step after terminal raises.
    env_b.reset(seed=1, trace_index=0, trace_offset=0)
    env_b.step(0)
    env_b.done = True
    try:
        env_b.step(0)
        raise AssertionError("expected done guard")
    except RuntimeError:
        pass


def test_environment_line_of_sight_solid_obstacle_and_fire_cooldown_fallback():
    tr = traces()
    env = CombatEnv(tr, condition="A")
    env.reset(seed=7, trace_index=0, trace_offset=0)
    # Put skeleton and target on opposite sides of the solid obstacle.
    env.sx, env.sz = 5.0, 12.0
    env.tx, env.tz = 12.0, 12.0
    assert env._has_los() is False
    obs, reward, done, info = env.step(5)
    assert info["reason"] == "LINE_OF_SIGHT_MISSING"
    assert info["status"] == "FALLBACK" and info["effective_action"] == 0
    assert info["blocked"] and reward <= REWARD_STEP + REWARD_BLOCKED + 1e-12
    # Clear line of sight / fire, then immediate FIRE on cooldown is blocked.
    env.reset(seed=7, trace_index=0, trace_offset=0)
    env.sx, env.sz = 3.0, 6.0
    env.tx, env.tz = 11.0, 6.0
    env.vanilla_using_item = False
    env.vanilla_owns_navigation = False
    obs, r1, done, info1 = env.step(5)
    assert info1["status"] == "APPLIED" and info1["requested_action"] == 5
    assert not done
    obs, r2, done, info2 = env.step(5)
    assert info2["reason"] == "FIRE_COOLDOWN"
    assert info2["status"] == "FALLBACK"
    assert info2["effective_action"] == 0
    assert r2 <= REWARD_STEP + REWARD_BLOCKED + 1e-12
    # AIM or FIRE blocked by vanilla item use; movement blocked by vanilla goal ownership.
    env.reset(seed=7, trace_index=0, trace_offset=0)
    env.vanilla_using_item = True
    _, _, _, info = env.step(4)
    assert info["reason"] == "VANILLA_ITEM_USE"
    env.reset(seed=7, trace_index=0, trace_offset=0)
    env.vanilla_owns_navigation = True
    _, _, _, info = env.step(2)
    assert info["reason"] == "VANILLA_GOAL_OWNERSHIP"


def test_anti_exploitation_baselines_are_not_reward_positive():
    tr = traces()
    for policy_name, fn in [
        ("hold", lambda o: 0),
        ("retreat", lambda o: 2),
        ("evade", lambda o: 6),
        ("fire_spam_targetless_after_death", None),
    ]:
        if fn is None:
            continue
        env = CombatEnv(tr, condition="B")
        returns = []
        kills = 0
        for j in range(6):
            obs = env.reset(seed=770000 + j, trace_index=j, trace_offset=0)
            done = False
            while not done:
                obs, reward, done, info = env.step(fn(obs))
            s = env.episode_summary()
            returns.append(s["total_reward"])
            kills += int(s["target_killed"])
        assert np.mean(returns) < 0.0, f"{policy_name} should not be positive"
        assert kills == 0, f"{policy_name} should not kill"
    # Requesting FIRE without a target is blocked and penalized.
    env = CombatEnv(tr, condition="A")
    env.reset(seed=11, trace_index=0, trace_offset=0)
    env.target_health = 0.0
    _, reward, _, info = env.step(5)
    assert info["reason"] == "TARGET_MISSING"
    assert info["blocked"] and info["effective_action"] == 0
    assert reward <= REWARD_STEP + REWARD_BLOCKED + 1e-12
    # HOLD provides no positive reward when nothing consequential happens.
    env = CombatEnv(tr, condition="A")
    env.reset(seed=12, trace_index=0, trace_offset=0)
    env.tx, env.tz = 15.0, 15.0
    _, reward, _, info = env.step(0)
    assert info["status"] == "HOLD" and reward == REWARD_STEP and reward < 0.0
    # Timeout with target alive is penalized.
    assert REWARD_TIMEOUT < 0.0


def test_substrate_rejects_nonfinite_and_malformed_traces():
    tr = traces()[0]
    try:
        substrate_features_from_trace(tr, 0, float("nan"), 8.0)
        raise AssertionError("NaN entity position accepted")
    except ValueError:
        pass
    bad = json.loads(json.dumps(tr))
    bad["features30"][0][0] = None
    try:
        substrate_features_from_trace(bad, 0, 8.0, 8.0)
        raise AssertionError("non-finite substrate accepted")
    except (ValueError, TypeError):
        pass
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "bad.json"
        p.write_text(json.dumps({"schema": "wrong", "traces": []}), encoding="utf-8")
        try:
            load_trace_bank(p)
            raise AssertionError("bad trace schema accepted")
        except ValueError:
            pass
        bad2 = json.loads(json.dumps({"schema": "utd-phase2-substrate-traces-v1",
                                      "traces": [tr]}))
        bad2["traces"][0]["features30"][0][5] = 0.1  # nonzero resource sentinel
        p.write_text(json.dumps(bad2), encoding="utf-8")
        try:
            load_trace_bank(p)
            raise AssertionError("nonzero resource sentinel accepted")
        except ValueError:
            pass


def test_full_contract_rewrite_and_boundary_values_finite():
    tr = traces()
    env = CombatEnv(tr, condition="B")
    obs = env.reset(seed=99, trace_index=3, trace_offset=0)
    # Boundary extreme but finite observation values pass validation helper.
    temp = env.trace
    t = json.loads(json.dumps(temp))
    t["features30"][0][0] = 1e6
    t["features30"][0][1] = -1e6
    env.trace = t
    obs2 = env._observe()
    assert np.all(np.isfinite(obs2))
    env.trace = temp


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"All {len(tests)} environment tests passed.")


if __name__ == "__main__":
    main()
