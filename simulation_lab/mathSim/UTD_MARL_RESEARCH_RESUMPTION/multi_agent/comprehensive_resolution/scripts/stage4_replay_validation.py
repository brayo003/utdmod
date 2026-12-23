"""Replay/offline evaluator and validation against the production environment.

The replay evaluator independently re-implements the production multi-agent wrapper
mechanics (movement, collision, harvest, resource regeneration, reward, observation)
and delegates only the frozen substrate integration kernel to an independent
`AccelGrid` copy.  It is validated step-by-step against the production
`make_ma_env("A", seed=0, ...)` environment on:

  * deterministic edge-case scenarios (boundaries, collisions, harvest-heavy random walk)
  * recorded Stage 4 raw episodes (actions replayed from raw `.npz` files)

Compared quantities: observations, rewards and components, positions, effective
movement, collisions, resource, all 13 substrate fields, and boundary behaviour.
Main discovery experiments use the production environment directly; replay is an
offline validation/analysis tool only and is never substituted silently.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, init_production_backend, write_json

HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W = 0, 1, 2, 3, 4, 5
MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}
MOVE_ACTIONS = (MOVE_N, MOVE_S, MOVE_W, MOVE_E)


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


class ReplayEnv:
    """Offline evaluator mirroring production MATwoAgentEnv shared coupling-off path."""

    def __init__(self, grid, h: int, w: int, n_agents: int,
                 initial_resource: float, resource_regen_rate: float,
                 harvest_yield: float, impulse_magnitude: float,
                 reward_resource: float, reward_degradation: float,
                 reward_recovery: float, reward_survival: float,
                 max_steps: int):
        self.grid = grid
        self.h = int(h)
        self.w = int(w)
        self.n_agents = int(n_agents)
        self.initial_resource = float(initial_resource)
        self.resource_regen_rate = float(resource_regen_rate)
        self.harvest_yield = float(harvest_yield)
        self.impulse_magnitude = float(impulse_magnitude)
        self.reward_resource = float(reward_resource)
        self.reward_degradation = float(reward_degradation)
        self.reward_recovery = float(reward_recovery)
        self.reward_survival = float(reward_survival)
        self.max_steps = int(max_steps)
        self.resource = np.full((self.h, self.w), self.initial_resource, dtype=np.float64)
        self.pos: List[Tuple[int, int]] = []
        self.t = 0
        self.last_records: List[Dict[str, Any]] = []
        self.last_move_info: List[Dict[str, Any]] = []

    @classmethod
    def from_production(cls, env) -> "ReplayEnv":
        # Copy only the initial state; no production object is retained or stepped.
        from accelerated_substrate import AccelGrid
        states_copy = {pos: st.copy() for pos, st in env.grid.states.items()}
        grid = AccelGrid.from_states(list(env.grid.coords), env.grid.p, states_copy)
        rep = cls(
            grid=grid,
            h=env.h, w=env.w, n_agents=env.n_agents,
            initial_resource=env.initial_resource,
            resource_regen_rate=env.resource_regen_rate,
            harvest_yield=env.harvest_yield,
            impulse_magnitude=env.impulse_magnitude,
            reward_resource=env.reward_resource,
            reward_degradation=env.reward_degradation,
            reward_recovery=env.reward_recovery,
            reward_survival=env.reward_survival,
            max_steps=env.max_steps,
        )
        rep.resource = np.array(env.resource, dtype=np.float64, copy=True)
        rep.pos = [tuple(int(v) for v in p) for p in env.pos]
        rep.t = int(env.t)
        return rep

    def _block(self, x: int, y: int) -> np.ndarray:
        st = self.grid.states[(x, y)]
        res_norm = float(self.resource[y, x]) / max(1.0, self.initial_resource)
        return np.array([st.activation, st.memory, st.fieldDepth, st.baseline,
                         st.structuralResistance, res_norm], dtype=np.float32)

    def _obs_single(self, i: int) -> np.ndarray:
        x, y = self.pos[i]
        parts = [self._block(x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                parts.append(self._block(nx, ny))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([x / max(1, self.w - 1), y / max(1, self.h - 1)],
                              dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)

    def _obs_all(self) -> List[np.ndarray]:
        return [self._obs_single(i) for i in range(self.n_agents)]

    def step(self, actions: Sequence[int]):
        w, h = self.w, self.h
        pre_pos = [tuple(p) for p in self.pos]
        proposed: Dict[int, Tuple[int, int]] = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in MOVE_DELTA:
                dx, dy = MOVE_DELTA[a]
                proposed[i] = (_clamp(x + dx, 0, w - 1), _clamp(y + dy, 0, h - 1))
            else:
                proposed[i] = (x, y)
        counts: Dict[Tuple[int, int], int] = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        ext: Dict[Tuple[int, int], float] = {}
        ext_blocks: Dict[Tuple[int, int], float] = {}
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                ext[(x, y)] = ext.get((x, y), 0.0) + self.impulse_magnitude
                ext_blocks[(x, y)] = ext_blocks.get((x, y), 0.0) + 1.0

        pre_D = []
        for i in range(self.n_agents):
            x, y = self.pos[i]
            pre_D.append(self.grid.states[(x, y)].fieldDepth)

        self.grid.integrate(lambda p: ext.get(p, 0.0),
                            lambda p: ext_blocks.get(p, 0.0))

        for yy in range(h):
            for xx in range(w):
                st = self.grid.states[(xx, yy)]
                inh = 1.0 / (1.0 + st.activation + st.fieldDepth)
                cap = self.initial_resource
                add = self.resource_regen_rate * inh
                self.resource[yy, xx] = min(cap, self.resource[yy, xx] + add)

        rewards = [0.0] * self.n_agents
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            st = self.grid.states[(x, y)]
            r_survival = self.reward_survival
            r_harvest = self.reward_resource * yields[i] if a == HARVEST else 0.0
            r_degrade = self.reward_degradation * max(0.0, st.fieldDepth - pre_D[i])
            eligible = (st.activation < 0.01 and st.memory > 0.1)
            r_recovery = self.reward_recovery * st.memory if eligible else 0.0
            r = r_survival + r_harvest + r_degrade + r_recovery
            rewards[i] = r
            records.append({
                "agent": i, "action": int(a), "x": x, "y": y,
                "harvest": float(r_harvest), "degradation": float(r_degrade),
                "recovery": float(r_recovery), "survival": float(r_survival),
                "total": float(r), "yield": float(yields[i]),
                "res_here": float(self.resource[y, x]),
                "M_here": float(st.memory), "A_here": float(st.activation),
                "recovery_eligible": bool(eligible),
            })
        self.last_records = records

        move_info = []
        for i, a in enumerate(actions):
            post = tuple(self.pos[i])
            eff = post != pre_pos[i]
            # Collision is a blocked move attempt that proposed a different cell.
            coll = bool(a in MOVE_DELTA and post != proposed[i])
            move_info.append({
                "agent": i, "action": int(a), "pre": pre_pos[i], "proposed": proposed[i],
                "post": post, "effective_move": bool(eff), "collision": coll,
            })
        self.last_move_info = move_info
        self.t += 1
        done = self.t >= self.max_steps
        return self._obs_all(), rewards, [done] * self.n_agents, {}


def _derive_move_info(pre_pos, action, post_pos, w, h):
    if action in MOVE_DELTA:
        dx, dy = MOVE_DELTA[action]
        proposed = (_clamp(pre_pos[0] + dx, 0, w - 1),
                    _clamp(pre_pos[1] + dy, 0, h - 1))
    else:
        proposed = tuple(pre_pos)
    return {
        "proposed": proposed,
        "effective_move": bool(tuple(post_pos) != tuple(pre_pos)),
        "collision": bool(action in MOVE_DELTA and tuple(post_pos) != proposed),
    }


def _compare_step(prod, replay, prod_pre, replay_pre, prod_obs, prod_rewards,
                  replay_obs, replay_rewards, actions, prod_records, replay_records,
                  acc: Dict[str, float]) -> None:
    # positions and movement
    if [tuple(int(v) for v in p) for p in prod.pos] != [tuple(p) for p in replay.pos]:
        acc["position_mismatch"] += 1
    for i, a in enumerate(actions):
        p_info = _derive_move_info(prod_pre[i], a, prod.pos[i], prod.w, prod.h)
        r_info = replay.last_move_info[i]
        if p_info["effective_move"] != r_info["effective_move"]:
            acc["movement_mismatch"] += 1
        if p_info["collision"] != r_info["collision"]:
            acc["collision_mismatch"] += 1
        if p_info["proposed"] != r_info["proposed"]:
            acc["proposed_mismatch"] += 1
        # Boundary invariant: positions remain inside the grid.
        if not (0 <= replay.pos[i][0] < replay.w and 0 <= replay.pos[i][1] < replay.h):
            acc["out_of_bounds_position"] += 1
        # Boundary observation invariant for replay at edges/corners.
        x, y = replay.pos[i]
        obs_i = replay_obs[i]
        if x == 0 and not np.all(obs_i[18:24] == 0):
            acc["boundary_w_block_nonzero"] += 1
        if x == replay.w - 1 and not np.all(obs_i[24:30] == 0):
            acc["boundary_e_block_nonzero"] += 1
        if y == 0 and not np.all(obs_i[6:12] == 0):
            acc["boundary_n_block_nonzero"] += 1
        if y == replay.h - 1 and not np.all(obs_i[12:18] == 0):
            acc["boundary_s_block_nonzero"] += 1

    for i in range(len(prod_obs)):
        po = np.asarray(prod_obs[i], dtype=np.float32)
        ro = np.asarray(replay_obs[i], dtype=np.float32)
        if po.shape != ro.shape:
            acc["obs_shape_mismatch"] += 1
            continue
        diff = float(np.max(np.abs(po.astype(np.float64) - ro.astype(np.float64)))) if po.size else 0.0
        acc["obs_max_abs_diff"] = max(acc["obs_max_abs_diff"], diff)
        if not np.array_equal(po, ro):
            acc["obs_nonexact_steps"] += 1
        rp = float(prod_rewards[i])
        rr = float(replay_rewards[i])
        acc["reward_max_abs_diff"] = max(acc["reward_max_abs_diff"], abs(rp - rr))
        if rp != rr:
            acc["reward_nonexact_steps"] += 1

    # resource and substrate all fields/cells
    rd = float(np.max(np.abs(prod.resource - replay.resource)))
    acc["resource_max_abs_diff"] = max(acc["resource_max_abs_diff"], rd)
    ps = prod.grid.state_matrix()
    rs = replay.grid.state_matrix()
    sd = float(np.max(np.abs(ps - rs)))
    acc["substrate_max_abs_diff"] = max(acc["substrate_max_abs_diff"], sd)
    if not np.array_equal(ps, rs):
        acc["substrate_nonexact_steps"] += 1

    # reward record fields
    for pr, rr in zip(prod_records, replay_records):
        for k in ("harvest", "degradation", "recovery", "survival", "total",
                  "yield", "res_here", "M_here", "A_here"):
            acc["record_max_abs_diff"] = max(
                acc["record_max_abs_diff"], abs(float(pr[k]) - float(rr[k])))
        if int(pr["x"]) != int(rr["x"]) or int(pr["y"]) != int(rr["y"]):
            acc["record_position_mismatch"] += 1
        if bool(pr["recovery_eligible"]) != bool(rr["recovery_eligible"]):
            acc["record_eligible_mismatch"] += 1


def run_synthetic_scenarios() -> Dict:
    ma_env = init_production_backend()
    rng = np.random.RandomState(20261223)
    scenarios = []

    # 1) random walk with collisions and boundary contacts
    n = 220
    actions_1 = [(int(rng.randint(0, 6)), int(rng.randint(0, 6))) for _ in range(n)]
    scenarios.append({
        "name": "random_walk_boundary_collision",
        "steps": n,
        "starts": [(0, 0), (1, 0)],
        "actions": actions_1,
    })

    # 2) explicit corner / edge outward actions and harvest
    acts = []
    for t in range(80):
        if t < 10:
            acts.append((MOVE_W, MOVE_E))
        elif t < 20:
            acts.append((MOVE_N, MOVE_S))
        elif t < 30:
            acts.append((HARVEST, HARVEST))
        elif t < 40:
            acts.append((MOVE_W, MOVE_S))
        else:
            acts.append((int(rng.randint(0, 6)), int(rng.randint(0, 6))))
    scenarios.append({
        "name": "corner_boundary_stress",
        "steps": 80,
        "starts": [(0, 0), (31, 31)],
        "actions": acts,
    })

    # 3) collision at shared destination, swap, and blocked REST
    acts = []
    for t in range(30):
        if t < 5:
            acts.append((MOVE_E, MOVE_E))       # both propose (6,5) from 5 and 7
        elif t < 10:
            acts.append((MOVE_E, MOVE_W))       # swap
        elif t < 15:
            acts.append((REST, MOVE_W))         # move into occupied stationary cell
        else:
            acts.append((int(rng.randint(0, 6)), int(rng.randint(0, 6))))
    scenarios.append({
        "name": "collision_and_swap",
        "steps": 30,
        "starts": [(5, 5), (7, 5)],
        "actions": acts,
    })

    # 4) harvest-heavy random walk for substrate/reward dynamics
    acts = []
    for _ in range(160):
        a0 = 0 if rng.rand() < 0.45 else int(rng.randint(0, 6))
        a1 = 0 if rng.rand() < 0.45 else int(rng.randint(0, 6))
        acts.append((a0, a1))
    scenarios.append({
        "name": "harvest_heavy_random",
        "steps": 160,
        "starts": [(10, 10), (11, 10)],
        "actions": acts,
    })

    results = []
    for sc in scenarios:
        prod = ma_env.make_ma_env("A", seed=0, max_steps=sc["steps"])
        prod.reset()
        prod.pos = [tuple(p) for p in sc["starts"]]
        replay = ReplayEnv.from_production(prod)
        acc: Dict[str, float] = {
            "position_mismatch": 0, "movement_mismatch": 0, "collision_mismatch": 0,
            "proposed_mismatch": 0, "out_of_bounds_position": 0,
            "boundary_w_block_nonzero": 0, "boundary_e_block_nonzero": 0,
            "boundary_n_block_nonzero": 0, "boundary_s_block_nonzero": 0,
            "obs_shape_mismatch": 0, "obs_max_abs_diff": 0.0, "obs_nonexact_steps": 0,
            "reward_max_abs_diff": 0.0, "reward_nonexact_steps": 0,
            "resource_max_abs_diff": 0.0, "substrate_max_abs_diff": 0.0,
            "substrate_nonexact_steps": 0, "record_max_abs_diff": 0.0,
            "record_position_mismatch": 0, "record_eligible_mismatch": 0,
        }
        boundary_contacts = 0
        collisions = 0
        for t, actions in enumerate(sc["actions"]):
            pre_p = [tuple(p) for p in prod.pos]
            pre_r = [tuple(p) for p in replay.pos]
            obs_p, rew_p, _, _ = prod.step(list(actions))
            obs_r, rew_r, _, _ = replay.step(list(actions))
            prod_records = list(prod.last_records)
            replay_records = list(replay.last_records)
            _compare_step(prod, replay, pre_p, pre_r, obs_p, rew_p,
                          obs_r, rew_r, actions, prod_records, replay_records, acc)
            for i in range(2):
                if _derive_move_info(pre_p[i], actions[i], prod.pos[i], prod.w, prod.h)["collision"]:
                    collisions += 1
                x, y = replay.pos[i]
                if x in (0, replay.w - 1) or y in (0, replay.h - 1):
                    boundary_contacts += 1
        ok = bool(
            acc["position_mismatch"] == 0 and acc["movement_mismatch"] == 0
            and acc["collision_mismatch"] == 0 and acc["proposed_mismatch"] == 0
            and acc["out_of_bounds_position"] == 0
            and all(acc[k] == 0 for k in ("boundary_w_block_nonzero", "boundary_e_block_nonzero",
                                           "boundary_n_block_nonzero", "boundary_s_block_nonzero"))
            and acc["obs_shape_mismatch"] == 0 and acc["obs_max_abs_diff"] == 0.0
            and acc["reward_max_abs_diff"] == 0.0
            and acc["resource_max_abs_diff"] == 0.0
            and acc["substrate_max_abs_diff"] == 0.0
            and acc["record_max_abs_diff"] == 0.0
            and acc["record_position_mismatch"] == 0 and acc["record_eligible_mismatch"] == 0
        )
        results.append({
            "name": sc["name"], "steps": sc["steps"], "starts": sc["starts"],
            "collisions_observed": int(collisions),
            "boundary_contacts_observed": int(boundary_contacts),
            "metrics": acc, "all_exact": ok,
        })
    return {
        "all_pass": bool(all(r["all_exact"] for r in results)),
        "scenarios": results,
    }


def _sender_action(step_index: int, sender_pos: Tuple[int, int], target: Tuple[int, int],
                   park: Tuple[int, int]) -> int:
    if step_index < 400:
        return HARVEST
    x, y = sender_pos
    gx, gy = park
    if x < gx:
        return MOVE_E
    if x > gx:
        return MOVE_W
    if y < gy:
        return MOVE_S
    if y > gy:
        return MOVE_N
    return REST


def validate_raw_episodes(max_files: int = 6) -> Dict:
    raw_root = RESULTS_DIR / "stage4_raw"
    if not raw_root.exists():
        return {"available": False, "all_pass": None, "episodes": [],
                "reason": "no raw stage4 episodes present"}
    files = sorted(raw_root.rglob("*.npz"))
    if not files:
        return {"available": False, "all_pass": None, "episodes": [],
                "reason": "raw directory empty"}
    # Deterministic representative selection across arms/distances/configs.
    representative_arms = ["RAW", "LOG", "M_ONLY", "BLIND", "SCALAR_RAW",
                           "PRIVILEGED_TARGET_ORACLE", "A_ONLY", "D_ONLY"]
    by_arm = {}
    for p in files:
        try:
            meta_peek = json.loads(str(np.load(p, allow_pickle=False)["metadata_json"]))
            arm_peek = meta_peek["arm"]
        except Exception:
            arm_peek = p.stem.split("_")[-1]
        by_arm.setdefault(arm_peek, []).append(p)
    selected = []
    for idx, arm in enumerate(representative_arms):
        if len(selected) >= max_files:
            break
        arm_files = sorted(by_arm.get(arm, []))
        if arm_files:
            selected.append(arm_files[(idx * 7) % len(arm_files)])
    if len(selected) < max_files:
        for p in files:
            if p not in selected:
                selected.append(p)
            if len(selected) >= max_files:
                break
    ma_env = init_production_backend()
    out = []
    for path in selected:
        z = np.load(path, allow_pickle=False)
        meta = json.loads(str(z["metadata_json"]))
        target = tuple(int(v) for v in meta["target"])
        start = tuple(int(v) for v in meta["start"])
        park = tuple(int(v) for v in meta["park"])
        arm = meta["arm"]
        receiver_actions = [int(a) for a in z["receiver_actions"]]
        obs_raw_recorded = np.asarray(z["obs_production_raw"], dtype=np.float32)
        rec_reward = np.asarray(z["receiver_reward_total"], dtype=np.float32)
        rec_harvest = np.asarray(z["receiver_reward_harvest"], dtype=np.float32)
        rec_recovery = np.asarray(z["receiver_reward_recovery"], dtype=np.float32)
        rec_degrade = np.asarray(z["receiver_reward_degradation"], dtype=np.float32)
        rec_survival = np.asarray(z["receiver_reward_survival"], dtype=np.float32)
        rec_rpos = np.asarray(z["receiver_positions"], dtype=np.int16)
        rec_spos = np.asarray(z["sender_positions"], dtype=np.int16)
        rec_rcoll = np.asarray(z["receiver_collision"], dtype=bool)
        rec_scoll = np.asarray(z["sender_collision"], dtype=bool)
        rec_att = np.asarray(z["receiver_at_target"], dtype=bool)
        rec_usable = np.asarray(z["target_usable"], dtype=bool)
        rec_A = np.asarray(z["target_A"], dtype=np.float32)
        rec_M = np.asarray(z["target_M"], dtype=np.float32)
        rec_D = np.asarray(z["target_D"], dtype=np.float32)
        rec_B = np.asarray(z["target_B"], dtype=np.float32)
        rec_S = np.asarray(z["target_S"], dtype=np.float32)

        prod = ma_env.make_ma_env("A", seed=0, max_steps=1200)
        prod.reset()
        prod.pos[0] = target
        prod.pos[1] = start
        replay = ReplayEnv.from_production(prod)

        max_diffs = {
            "obs_vs_recorded": 0.0, "reward_total_vs_recorded": 0.0,
            "reward_components_vs_recorded": 0.0, "positions_vs_recorded": 0,
            "sender_positions_vs_recorded": 0, "collision_mismatch_vs_recorded": 0,
            "target_state_vs_recorded": 0.0, "replay_vs_prod_obs": 0.0,
            "replay_vs_prod_reward": 0.0, "replay_vs_prod_substrate": 0.0,
        }
        pre_obs_recorded_diff = 0.0
        mismatch_counts: Dict[str, int] = {
            "position": 0, "movement": 0, "collision": 0, "at_target": 0,
            "usable": 0, "obs_nonexact": 0, "reward_nonexact": 0,
        }
        for t in range(1200):
            pre_p = [tuple(p) for p in prod.pos]
            pre_r = [tuple(p) for p in replay.pos]
            a_s = _sender_action(t, pre_p[0], target, park)
            a_r = REST if t < 400 else receiver_actions[t - 400]
            actions = [a_s, a_r]
            pre_obs_prod = prod._obs_single(1) if t >= 400 else None
            pre_obs_replay = replay._obs_single(1) if t >= 400 else None
            obs_p, rew_p, _, _ = prod.step(actions)
            obs_r, rew_r, _, _ = replay.step(actions)
            if t >= 400:
                h = t - 400
                # Raw observations are recorded pre-step by the runner.
                if not np.array_equal(np.asarray(pre_obs_prod, dtype=np.float32),
                                      obs_raw_recorded[h]):
                    pre_obs_recorded_diff = max(
                        pre_obs_recorded_diff,
                        float(np.max(np.abs(np.asarray(pre_obs_prod, dtype=np.float32)
                                            - obs_raw_recorded[h]))))
                if tuple(prod.pos[1]) != tuple(int(v) for v in rec_rpos[h]):
                    max_diffs["positions_vs_recorded"] += 1
                if tuple(prod.pos[0]) != tuple(int(v) for v in rec_spos[h]):
                    max_diffs["sender_positions_vs_recorded"] += 1
                if [tuple(int(v) for v in p) for p in prod.pos] != [tuple(p) for p in replay.pos]:
                    mismatch_counts["position"] += 1
                for i, a in enumerate(actions):
                    p_info = _derive_move_info(pre_p[i], a, prod.pos[i], prod.w, prod.h)
                    r_info = replay.last_move_info[i]
                    if p_info["effective_move"] != r_info["effective_move"]:
                        mismatch_counts["movement"] += 1
                    if p_info["collision"] != r_info["collision"]:
                        mismatch_counts["collision"] += 1
                rc = _derive_move_info(pre_p[1], actions[1], prod.pos[1], prod.w, prod.h)["collision"]
                sc = _derive_move_info(pre_p[0], actions[0], prod.pos[0], prod.w, prod.h)["collision"]
                if bool(rc) != bool(rec_rcoll[h]) or bool(sc) != bool(rec_scoll[h]):
                    max_diffs["collision_mismatch_vs_recorded"] += 1
                po = np.asarray(obs_p[1], dtype=np.float32)
                ro = np.asarray(obs_r[1], dtype=np.float32)
                if not np.array_equal(po, ro):
                    mismatch_counts["obs_nonexact"] += 1
                max_diffs["replay_vs_prod_obs"] = max(
                    max_diffs["replay_vs_prod_obs"],
                    float(np.max(np.abs(po.astype(np.float64) - ro.astype(np.float64)))),
                    float(np.max(np.abs(np.asarray(pre_obs_prod, dtype=np.float64)
                                        - np.asarray(pre_obs_replay, dtype=np.float64)))))
                rt = float(rew_p[1])
                rr = float(rew_r[1])
                if rt != rr:
                    mismatch_counts["reward_nonexact"] += 1
                max_diffs["replay_vs_prod_reward"] = max(
                    max_diffs["replay_vs_prod_reward"], abs(rt - rr))
                max_diffs["reward_total_vs_recorded"] = max(
                    max_diffs["reward_total_vs_recorded"], abs(rt - float(rec_reward[h])))
                rp_rec = prod.last_records[1]
                max_diffs["reward_components_vs_recorded"] = max(
                    max_diffs["reward_components_vs_recorded"],
                    abs(float(rp_rec["harvest"]) - float(rec_harvest[h])),
                    abs(float(rp_rec["recovery"]) - float(rec_recovery[h])),
                    abs(float(rp_rec["degradation"]) - float(rec_degrade[h])),
                    abs(float(rp_rec["survival"]) - float(rec_survival[h])),
                )
                st = prod.grid.states[target]
                max_diffs["target_state_vs_recorded"] = max(
                    max_diffs["target_state_vs_recorded"],
                    abs(float(st.activation) - float(rec_A[h])),
                    abs(float(st.memory) - float(rec_M[h])),
                    abs(float(st.fieldDepth) - float(rec_D[h])),
                    abs(float(st.baseline) - float(rec_B[h])),
                    abs(float(st.structuralResistance) - float(rec_S[h])),
                )
                if bool(tuple(prod.pos[1]) == target) != bool(rec_att[h]):
                    mismatch_counts["at_target"] += 1
                usable = bool(st.activation < 0.01 and st.memory > 0.1)
                if usable != bool(rec_usable[h]):
                    mismatch_counts["usable"] += 1
                max_diffs["replay_vs_prod_substrate"] = max(
                    max_diffs["replay_vs_prod_substrate"],
                    float(np.max(np.abs(prod.grid.state_matrix() - replay.grid.state_matrix()))))
        # Recorded arrays are float32; allow float32 storage tolerance (~1e-6)
        # for recorded comparisons. Replay-vs-production comparisons remain exact.
        tol_recorded = 1e-6
        ok = bool(
            pre_obs_recorded_diff <= tol_recorded
            and max_diffs["reward_total_vs_recorded"] <= tol_recorded
            and max_diffs["reward_components_vs_recorded"] <= tol_recorded
            and max_diffs["positions_vs_recorded"] == 0
            and max_diffs["sender_positions_vs_recorded"] == 0
            and max_diffs["collision_mismatch_vs_recorded"] == 0
            and max_diffs["target_state_vs_recorded"] <= tol_recorded
            and max_diffs["replay_vs_prod_obs"] == 0.0
            and max_diffs["replay_vs_prod_reward"] == 0.0
            and max_diffs["replay_vs_prod_substrate"] == 0.0
            and all(v == 0 for v in mismatch_counts.values())
        )
        out.append({
            "raw_file": str(path.relative_to(WORK)),
            "arm": arm, "config_id": meta["config_id"],
            "distance": meta["distance"], "seed_index": meta["seed_index"],
            "max_diffs": max_diffs, "mismatch_counts": mismatch_counts,
            "pre_step_obs_vs_recorded_max_abs_diff": pre_obs_recorded_diff,
            "recorded_float32_tolerance": tol_recorded,
            "replay_vs_production_exact": bool(
                max_diffs["replay_vs_prod_obs"] == 0.0
                and max_diffs["replay_vs_prod_reward"] == 0.0
                and max_diffs["replay_vs_prod_substrate"] == 0.0
                and all(v == 0 for v in mismatch_counts.values())),
            "all_exact": ok,
        })
    return {
        "available": True,
        "n_episodes_checked": len(out),
        "all_pass": bool(all(r["all_exact"] for r in out)),
        "episodes": out,
    }


def main():
    synth = run_synthetic_scenarios()
    raw = validate_raw_episodes(max_files=6)
    artifact = {
        "artifact": "STAGE4_REPLAY_VALIDATION",
        "version": "1.0",
        "classification": "VERIFIED FROM SOURCE",
        "evidence_label": "VERIFIED FROM SOURCE",
        "scope": "offline replay evaluator validated against production env",
        "replay_used_for_main_discovery": False,
        "production_modified": False,
        "synthetic_scenarios": synth,
        "recorded_raw_episodes": raw,
        "all_pass": bool(synth["all_pass"] and (raw["all_pass"] is not False)),
    }
    write_json(RESULTS_DIR / "stage4_replay_validation.json", artifact)
    print(json.dumps({
        "synthetic_all_pass": synth["all_pass"],
        "raw_available": raw.get("available"),
        "raw_all_pass": raw.get("all_pass"),
        "n_raw_checked": raw.get("n_episodes_checked", 0),
        "all_pass": artifact["all_pass"],
    }, indent=2))


if __name__ == "__main__":
    main()
