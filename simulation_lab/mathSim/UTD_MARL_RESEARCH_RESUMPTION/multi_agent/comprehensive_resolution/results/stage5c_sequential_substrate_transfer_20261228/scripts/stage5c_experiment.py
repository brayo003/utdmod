"""Stage 5C sequential substrate-transfer experiment.

The depositor is scheduled. Receivers are linear policies trained on production
rewards. UTD integration, reward coefficients, and the scalar-pheromone update
are the existing implementations. Snapshots are restored and then stepped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

EXPERIMENT_DIR = Path(__file__).resolve().parent.parent
RES_ROOT = EXPERIMENT_DIR.parents[3]  # UTD_MARL_RESEARCH_RESUMPTION
SCRIPTS = EXPERIMENT_DIR / "scripts"
CACHE_DIR = EXPERIMENT_DIR / "cache"
EPISODE_DIR = EXPERIMENT_DIR / "raw_results" / "episodes"
OUT_DIR = EXPERIMENT_DIR / "raw_results"

# Frozen scalar-stigmergy coefficients (preflight/scalar_field.py).
P_DELTA = 0.004497752612825716
P_DIFFUSION = 0.0006723946508132617
P_DECAY = 0.9998

DWELL = 400
WAIT_CAP = 500
EXPLOIT_STEPS = 8
PRACTICAL_MARGIN = 0.5
PRIMARY_ALPHA = 0.05
SECONDARY_ALPHA = 0.025
TRAIN_ROWS = (12, 14, 16, 18)
TEST_ROWS = (13, 15, 17, 19)
CONDITIONS = ("A", "B", "C", "D", "E")
ENTRY_X = 16
PARK = ((4, 4), (4, 28), (28, 4))

# Local block order in MATwoAgentEnv._obs_single: self, N, S, W, E.
BLOCK_OFFSETS = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=_json_default)
        f.write("\n")


def _json_default(o: Any):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def apply_condition(obs: np.ndarray, condition: str, perm: Optional[np.ndarray],
                    pheromone_blocks: Optional[np.ndarray]) -> np.ndarray:
    """Return the 32-d observation for one condition. Does not touch the world."""
    if condition not in CONDITIONS:
        raise ValueError(condition)
    o = np.asarray(obs, dtype=np.float64).copy()
    if o.shape != (32,):
        raise ValueError(f"expected 32-d observation, got {o.shape}")
    blocks = o[:30].reshape(5, 6)
    if condition in ("A", "C"):
        blocks[:, :5] = 0.0
    elif condition == "D":
        if perm is None or len(perm) != 5:
            raise ValueError("scramble requires a 5-block permutation")
        substrate = blocks[:, :5].copy()
        blocks[:, :5] = substrate[np.asarray(perm, dtype=int)]
    elif condition == "E":
        if pheromone_blocks is None or len(pheromone_blocks) != 5:
            raise ValueError("stigmergy requires five pheromone values")
        blocks[:, :5] = 0.0
        blocks[:, 1] = np.asarray(pheromone_blocks, dtype=np.float64)
    o[:30] = blocks.reshape(-1)
    return o


def paired_signflip_greater(diff: Sequence[float]) -> float:
    """One-sided exact sign-flip p for mean(diff) > 0. n must be small."""
    d = np.asarray(diff, dtype=np.float64)
    n = int(d.size)
    if n == 0:
        return 1.0
    if n > 20:
        raise ValueError("exact sign-flip is limited to n <= 20")
    observed = float(d.sum())
    count = 0
    total = 1 << n
    for mask in range(total):
        total_sum = 0.0
        for i in range(n):
            total_sum += d[i] if (mask >> i) & 1 else -d[i]
        if total_sum >= observed - 1e-9:
            count += 1
    return count / total


def bootstrap_mean_ci(diff: Sequence[float], n_boot: int = 2000, seed: int = 0) -> Tuple[float, float]:
    d = np.asarray(diff, dtype=np.float64)
    if d.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.RandomState(seed)
    idx = rng.randint(0, d.size, size=(n_boot, d.size))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def cohens_dz(diff: Sequence[float]) -> float:
    d = np.asarray(diff, dtype=np.float64)
    if d.size < 2:
        return float("nan")
    sd = float(d.std(ddof=1))
    if sd == 0.0:
        return float("inf") if float(d.mean()) > 0 else 0.0
    return float(d.mean() / sd)


def compare_paired(name: str, a: Sequence[float], b: Sequence[float], alpha: float) -> Dict[str, Any]:
    da = np.asarray(a, dtype=np.float64)
    db = np.asarray(b, dtype=np.float64)
    diff = da - db
    lo, hi = bootstrap_mean_ci(diff)
    mean = float(diff.mean()) if diff.size else float("nan")
    p = paired_signflip_greater(diff) if diff.size else 1.0
    return {
        "contrast": name,
        "n": int(diff.size),
        "mean_difference": mean,
        "per_config_difference": diff.tolist(),
        "ci95": [lo, hi],
        "cohens_dz": cohens_dz(diff),
        "signflip_p_greater": p,
        "margin": PRACTICAL_MARGIN,
        "alpha": alpha,
        "meets_margin_and_alpha": bool(mean > PRACTICAL_MARGIN and p < alpha),
    }


class ScalarField:
    """Copy of the frozen four-neighbour pheromone update. Coefficients not refit."""

    def __init__(self, h: int = 32, w: int = 32):
        self.h = h
        self.w = w
        self.P = np.zeros((h, w), dtype=np.float64)

    def step(self, harvest_positions: Sequence[Tuple[int, int]]) -> None:
        P = self.P
        up = np.zeros_like(P)
        down = np.zeros_like(P)
        left = np.zeros_like(P)
        right = np.zeros_like(P)
        up[1:, :] = P[:-1, :]
        down[:-1, :] = P[1:, :]
        left[:, 1:] = P[:, :-1]
        right[:, :-1] = P[:, 1:]
        nxt = P_DECAY * ((1.0 - 4.0 * P_DIFFUSION) * P + P_DIFFUSION * (up + down + left + right))
        for x, y in harvest_positions:
            nxt[int(y), int(x)] += P_DELTA
        self.P = nxt


class TwoHeadPolicy:
    """Independent linear softmax policy. One instance per condition."""

    def __init__(self, seed: int, lr: float = 0.08):
        rng = np.random.RandomState(seed)
        self.Wd = rng.normal(0.0, 0.01, size=(2, 32))
        self.bd = np.zeros(2)
        self.We = rng.normal(0.0, 0.01, size=(2, 32))
        self.be = np.zeros(2)
        self.baseline = 0.0
        self.seen = 0
        self.lr = lr

    @staticmethod
    def _pi(weight: np.ndarray, bias: np.ndarray, obs: np.ndarray) -> np.ndarray:
        z = weight @ obs + bias
        z = z - z.max()
        e = np.exp(np.clip(z, -20.0, 20.0))
        return e / e.sum()

    def act(self, obs_d: np.ndarray, obs_e: np.ndarray, greedy: bool, rng: np.random.RandomState):
        pd = self._pi(self.Wd, self.bd, obs_d)
        pe = self._pi(self.We, self.be, obs_e)
        if greedy:
            direction = int(np.argmax(pd))
            exploit = int(np.argmax(pe))
        else:
            direction = int(rng.choice(2, p=pd))
            exploit = int(rng.choice(2, p=pe))
        return direction, exploit, pd, pe

    def update(self, obs_d, obs_e, direction, exploit, pd, pe, ret: float) -> None:
        self.seen += 1
        if self.seen == 1:
            self.baseline = float(ret)
        adv = float(np.clip(ret - self.baseline, -5.0, 5.0))
        self.baseline = 0.9 * self.baseline + 0.1 * float(ret)
        oh_d = np.zeros(2)
        oh_e = np.zeros(2)
        oh_d[direction] = 1.0
        oh_e[exploit] = 1.0
        self.Wd += self.lr * adv * np.outer(oh_d - pd, obs_d)
        self.bd += self.lr * adv * (oh_d - pd)
        self.We += self.lr * adv * np.outer(oh_e - pe, obs_e)
        self.be += self.lr * adv * (oh_e - pe)


_BACKEND = None


def load_backend():
    """Import the production two-agent env on the accelerated substrate once."""
    global _BACKEND
    if _BACKEND is not None:
        return _BACKEND
    for path in (RES_ROOT / "scripts", RES_ROOT / "multi_agent", RES_ROOT / "accelerated_backend"):
        entry = str(path)
        if entry not in sys.path:
            sys.path.insert(0, entry)
    import torch
    torch.set_num_threads(1)
    import ma_env
    from stagec_backend import activate, limit_threads
    activate("accelerated")
    limit_threads(1)
    _BACKEND = ma_env
    return _BACKEND


def build_configs(rows: Sequence[int], split: str) -> List[Dict[str, Any]]:
    configs = []
    for y in rows:
        for side in ("W", "E"):
            for order in ("true_first", "false_first"):
                side_bit = 0 if side == "W" else 1
                order_bit = 0 if order == "true_first" else 1
                perm_rng = np.random.RandomState(10007 + int(y) * 100 + side_bit * 10 + order_bit)
                # Permutation depends on y and a salt, not on the side bit alone:
                # side_bit is included so each world has its own perm, and the
                # training gradient cannot rely on one shared remapping.
                perm = perm_rng.permutation(5)
                configs.append({
                    "config_id": f"y{y}_{side}_{order}",
                    "split": split,
                    "y": int(y),
                    "side": side,
                    "order": order,
                    "perm": perm.astype(int).tolist(),
                    "entry": [ENTRY_X, int(y)],
                    "west": [ENTRY_X - 1, int(y)],
                    "east": [ENTRY_X + 1, int(y)],
                })
    return configs


def _cell(env, x: int, y: int) -> Dict[str, float]:
    st = env.grid.states[(x, y)]
    return {
        "activation": float(st.activation),
        "memory": float(st.memory),
        "fieldDepth": float(st.fieldDepth),
        "resource": float(env.resource[y, x]),
    }


def _eligible(stats: Dict[str, float]) -> bool:
    return stats["activation"] < 0.01 and stats["memory"] > 0.1


def _pheromone_blocks(pher: ScalarField, x: int, y: int) -> np.ndarray:
    out = np.zeros(5, dtype=np.float64)
    for i, (dx, dy) in enumerate(BLOCK_OFFSETS):
        xx, yy = x + dx, y + dy
        if 0 <= xx < pher.w and 0 <= yy < pher.h:
            out[i] = float(pher.P[yy, xx])
    return out


def _act(env, pher: ScalarField, actions: Sequence[int]):
    env.step(list(actions))
    harvests = [tuple(env.pos[i]) for i, a in enumerate(actions) if a == env_harvest()]
    pher.step(harvests)


def env_harvest():
    return load_backend().HARVEST


def env_rest():
    return load_backend().REST


def _move_toward(src: Tuple[int, int], dst: Tuple[int, int], ma) -> int:
    x, y = src
    tx, ty = dst
    if x < tx:
        return ma.MOVE_E
    if x > tx:
        return ma.MOVE_W
    if y < ty:
        return ma.MOVE_S
    if y > ty:
        return ma.MOVE_N
    return ma.REST


def _go_to(env, pher: ScalarField, agent: int, target: Tuple[int, int], ma) -> None:
    for _ in range(64):
        if tuple(env.pos[agent]) == tuple(target):
            return
        actions = [ma.REST] * env.n_agents
        actions[agent] = _move_toward(tuple(env.pos[agent]), target, ma)
        _act(env, pher, actions)
    raise RuntimeError(f"agent {agent} did not reach {target}")


def _dwell(env, pher: ScalarField, steps: int, harvest: bool, suppress: bool, ma) -> None:
    env._suppress = frozenset({0}) if suppress else frozenset()
    actions = [ma.REST] * env.n_agents
    actions[0] = ma.HARVEST if harvest else ma.REST
    for _ in range(steps):
        _act(env, pher, actions)
    env._suppress = frozenset()


def _snapshot(env, pher: ScalarField, meta: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "src": np.array(env.grid._src, copy=True),
        "resource": np.array(env.resource, copy=True),
        "pos": [tuple(int(v) for v in p) for p in env.pos],
        "t": int(env.t),
        "P": np.array(pher.P, copy=True),
        "meta": meta,
    }


def _restore(env, pher: ScalarField, snap: Dict[str, Any]) -> None:
    env.grid._src[:] = snap["src"]
    env.grid._dst[:] = snap["src"]
    env.grid._sync_to_states(env.grid._src)
    env.resource[:] = snap["resource"]
    env.pos = [tuple(p) for p in snap["pos"]]
    env.t = int(snap["t"])
    env._suppress = frozenset()
    env._private_grids = None
    env._shadow_grid = None
    pher.P[:] = snap["P"]


def _save_cache(path: Path, snap: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        src=snap["src"],
        resource=snap["resource"],
        P=snap["P"],
        pos=np.asarray(snap["pos"], dtype=np.int64),
        t=np.asarray([snap["t"]], dtype=np.int64),
        meta=np.asarray([json.dumps(snap["meta"])]),
    )


def _load_cache(path: Path) -> Dict[str, Any]:
    with np.load(path, allow_pickle=False) as data:
        meta = json.loads(str(data["meta"][0]))
        return {
            "src": np.array(data["src"], copy=True),
            "resource": np.array(data["resource"], copy=True),
            "P": np.array(data["P"], copy=True),
            "pos": [tuple(int(v) for v in p) for p in data["pos"]],
            "t": int(data["t"][0]),
            "meta": meta,
        }


def prepare_world(env, pher: ScalarField, cfg: Dict[str, Any], deposit: bool) -> Dict[str, Any]:
    """Run the depositor schedule and return a receiver-ready snapshot."""
    ma = load_backend()
    env.reset()
    pher.P[:] = 0.0
    env.pos = [tuple(p) for p in PARK]
    west = tuple(cfg["west"])
    east = tuple(cfg["east"])
    true = west if cfg["side"] == "W" else east
    false = east if cfg["side"] == "W" else west
    impulse_steps = {tuple(true): 0, tuple(false): 0}
    if deposit:
        phases = [true, false] if cfg["order"] == "true_first" else [false, true]
        for cell in phases:
            _go_to(env, pher, 0, cell, ma)
            suppress = cell == false
            _dwell(env, pher, DWELL, harvest=True, suppress=suppress, ma=ma)
            if not suppress:
                impulse_steps[tuple(cell)] += DWELL
        waited = 0
        while waited < WAIT_CAP and not _eligible(_cell(env, *true)):
            _act(env, pher, [ma.REST] * env.n_agents)
            waited += 1
    else:
        _go_to(env, pher, 0, true, ma)
        _dwell(env, pher, DWELL, harvest=False, suppress=False, ma=ma)
        waited = 0
    true_pre = _cell(env, *true)
    false_pre = _cell(env, *false)
    pre_resource = {
        "true": true_pre["resource"],
        "false": false_pre["resource"],
    }
    # The depositor leaves by vacating the cell. No extra integration: the
    # eligible substrate state is the one the next agent enters.
    env.pos = [tuple(p) for p in PARK]
    env.resource[:] = float(env.initial_resource)
    true_post = _cell(env, *true)
    false_post = _cell(env, *false)
    # Decision-cell substrate contrast, read from the grid rather than a policy.
    entry = tuple(cfg["entry"])
    env.pos[1] = entry
    raw = np.asarray(env._obs_single(1), dtype=np.float64)
    blocks = raw[:30].reshape(5, 6)
    meta = {
        **cfg,
        "deposit": bool(deposit),
        "waited": int(waited),
        "impulse_steps": {f"{k[0]},{k[1]}": v for k, v in impulse_steps.items()},
        "true_before_equalize": true_pre,
        "false_before_equalize": false_pre,
        "pre_equalize_resource": pre_resource,
        "true_after": true_post,
        "false_after": false_post,
        "true_eligible": _eligible(true_post),
        "false_eligible": _eligible(false_post),
        "decision_memory_west": float(blocks[3, 1]),
        "decision_memory_east": float(blocks[4, 1]),
        "decision_resource_west": float(blocks[3, 5]),
        "decision_resource_east": float(blocks[4, 5]),
        "pheromone_west": float(pher.P[west[1], west[0]]),
        "pheromone_east": float(pher.P[east[1], east[0]]),
        "t": int(env.t),
    }
    meta["valid"] = bool(deposit and meta["true_eligible"] and not meta["false_eligible"])
    if not deposit:
        meta["valid"] = bool(not meta["true_eligible"] and not meta["false_eligible"])
        meta["exclusion_reason"] = None if meta["valid"] else "no-deposition world became eligible"
    elif not meta["true_eligible"]:
        meta["exclusion_reason"] = "true cell never became recovery-eligible"
    elif meta["false_eligible"]:
        meta["exclusion_reason"] = "false cell became recovery-eligible"
    else:
        meta["exclusion_reason"] = None
    return _snapshot(env, pher, meta)


def _channel_obs(env, pher: ScalarField, agent: int, condition: str, perm: Sequence[int]) -> np.ndarray:
    raw = np.asarray(env._obs_single(agent), dtype=np.float64)
    pher_blocks = _pheromone_blocks(pher, *tuple(env.pos[agent]))
    return apply_condition(raw, condition, np.asarray(perm, dtype=int), pher_blocks)


def rollout(env, pher: ScalarField, snap: Dict[str, Any], policy: TwoHeadPolicy,
            condition: str, agent: int, greedy: bool, rng: np.random.RandomState,
            forced_direction: Optional[int] = None,
            forced_exploit: Optional[int] = None) -> Dict[str, Any]:
    """Place one agent at the entry cell and step the real environment."""
    ma = load_backend()
    meta = snap["meta"]
    _restore(env, pher, snap)
    # Previous occupants have left. Placement does not integrate the substrate.
    for i in range(env.n_agents):
        env.pos[i] = PARK[i]
    env.pos[agent] = tuple(meta["entry"])
    perm = meta["perm"]
    obs_d = _channel_obs(env, pher, agent, condition, perm)
    if forced_direction is None:
        pd = policy._pi(policy.Wd, policy.bd, obs_d)
        direction = int(np.argmax(pd)) if greedy else int(rng.choice(2, p=pd))
    else:
        direction = int(forced_direction)
        pd = np.array([1.0, 0.0] if direction == 0 else [0.0, 1.0])
    move = ma.MOVE_W if direction == 0 else ma.MOVE_E
    rewards: List[float] = []
    actions: List[int] = []
    positions: List[List[int]] = []
    recovery = 0.0

    def one(action: int) -> None:
        nonlocal recovery
        step_actions = [ma.REST] * env.n_agents
        step_actions[agent] = action
        env.step(step_actions)
        harvests = [tuple(env.pos[i]) for i, a in enumerate(step_actions) if a == ma.HARVEST]
        pher.step(harvests)
        rec = env.last_records[agent]
        rewards.append(float(rec["total"]))
        recovery += float(rec["recovery"])
        actions.append(int(action))
        positions.append([int(env.pos[agent][0]), int(env.pos[agent][1])])

    one(move)
    obs_e = _channel_obs(env, pher, agent, condition, perm)
    if forced_exploit is None:
        pe = policy._pi(policy.We, policy.be, obs_e)
        exploit = int(np.argmax(pe)) if greedy else int(rng.choice(2, p=pe))
    else:
        exploit = int(forced_exploit)
        pe = np.array([1.0, 0.0] if exploit == 0 else [0.0, 1.0])
    exploit_action = ma.HARVEST if exploit == 0 else ma.REST
    for _ in range(EXPLOIT_STEPS):
        one(exploit_action)
    true_west = meta["side"] == "W"
    correct = (direction == 0 and true_west) or (direction == 1 and not true_west)
    return {
        "return": float(sum(rewards)),
        "recovery": float(recovery),
        "rewards": rewards,
        "actions": actions,
        "positions": positions,
        "direction": int(direction),
        "exploit": int(exploit),
        "correct_side": bool(correct),
        "obs_d": obs_d,
        "obs_e": obs_e,
        "pd": pd,
        "pe": pe,
        "config_id": meta["config_id"],
        "split": meta["split"],
        "side": meta["side"],
        "condition": condition,
    }


def _save_episode(path: Path, episode: Dict[str, Any], meta: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        rewards=np.asarray(episode["rewards"], dtype=np.float64),
        actions=np.asarray(episode["actions"], dtype=np.int64),
        positions=np.asarray(episode["positions"], dtype=np.int64),
        obs_d=np.asarray(episode["obs_d"], dtype=np.float64),
        obs_e=np.asarray(episode["obs_e"], dtype=np.float64),
        ret=np.asarray([episode["return"]], dtype=np.float64),
        recovery=np.asarray([episode["recovery"]], dtype=np.float64),
        direction=np.asarray([episode["direction"]], dtype=np.int64),
        exploit=np.asarray([episode["exploit"]], dtype=np.int64),
        correct_side=np.asarray([1 if episode["correct_side"] else 0], dtype=np.int64),
        record=np.asarray([json.dumps({
            "config_id": episode["config_id"],
            "split": episode["split"],
            "side": episode["side"],
            "condition": episode["condition"],
            "true_eligible": meta.get("true_eligible"),
            "false_eligible": meta.get("false_eligible"),
            "deposit": meta.get("deposit"),
        })]),
    )


def train_policy(env, pher, snaps: List[Dict[str, Any]], condition: str,
                 epochs: int, seed: int) -> TwoHeadPolicy:
    policy = TwoHeadPolicy(seed=seed)
    rng = np.random.RandomState(seed)
    usable = [s for s in snaps if s["meta"].get("valid") and s["meta"]["split"] == "train"]
    for _ in range(epochs):
        order = rng.permutation(len(usable))
        for j in order:
            ep = rollout(env, pher, usable[j], policy, condition, agent=1, greedy=False, rng=rng)
            policy.update(ep["obs_d"], ep["obs_e"], ep["direction"], ep["exploit"], ep["pd"], ep["pe"], ep["return"])
    return policy


def evaluate(env, pher, snaps, policy, condition: str, split: str, tag: str,
             rng: np.random.RandomState) -> List[Dict[str, Any]]:
    rows = []
    for snap in snaps:
        meta = snap["meta"]
        if meta["split"] != split or not meta.get("valid"):
            continue
        ep = rollout(env, pher, snap, policy, condition, agent=1, greedy=True, rng=rng)
        fname = f"{tag}_{meta['config_id']}_{condition}.npz"
        _save_episode(EPISODE_DIR / fname, ep, meta)
        ep["file"] = fname
        rows.append({k: v for k, v in ep.items() if k not in ("obs_d", "obs_e", "pd", "pe")})
    return rows


def recompute_from_episodes(files: Sequence[Path]) -> Dict[str, Any]:
    grouped: Dict[str, List[float]] = {}
    correct: Dict[str, List[int]] = {}
    for path in files:
        with np.load(path, allow_pickle=False) as data:
            record = json.loads(str(data["record"][0]))
            key = record["condition"]
            grouped.setdefault(key, []).append(float(data["ret"][0]))
            correct.setdefault(key, []).append(int(data["correct_side"][0]))
            # The file's reward vector is the source of the return.
            if abs(float(data["rewards"].sum()) - float(data["ret"][0])) > 1e-9:
                raise RuntimeError(f"return does not match reward sum in {path.name}")
    return {
        name: {
            "n": len(vals),
            "mean_return": float(np.mean(vals)),
            "returns": vals,
            "correct_side_rate": float(np.mean(correct[name])),
        }
        for name, vals in grouped.items()
    }


def _git_state() -> Dict[str, str]:
    def run(*args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=RES_ROOT.parents[2], text=True).strip()
    try:
        return {"head": run("rev-parse", "HEAD"), "branch": run("rev-parse", "--abbrev-ref", "HEAD")}
    except subprocess.CalledProcessError as exc:
        return {"error": str(exc)}


def _mechanism_report(snaps: List[Dict[str, Any]]) -> Dict[str, Any]:
    deposited = [s["meta"] for s in snaps if s["meta"].get("deposit")]
    mem_side = []
    p_side = []
    res_gap = []
    for m in deposited:
        sign = 1.0 if m["side"] == "W" else -1.0
        mem_side.append(sign * (m["decision_memory_west"] - m["decision_memory_east"]))
        p_side.append(sign * (m["pheromone_west"] - m["pheromone_east"]))
        res_gap.append(abs(m["decision_resource_west"] - m["decision_resource_east"]))
    return {
        "n": len(deposited),
        "all_true_eligible": all(m["true_eligible"] for m in deposited),
        "any_false_eligible": any(m["false_eligible"] for m in deposited),
        "max_abs_resource_gap_after_equalize": float(max(res_gap) if res_gap else 0.0),
        "mean_signed_memory_contrast": float(np.mean(mem_side) if mem_side else 0.0),
        "mean_signed_pheromone_contrast": float(np.mean(p_side) if p_side else 0.0),
        "worlds": deposited,
    }


def _rows_for(mode: str) -> Tuple[Tuple[int, ...], Tuple[int, ...], int]:
    if mode == "smoke":
        return (16,), (16,), 25
    if mode == "pilot":
        return TRAIN_ROWS[:2], TEST_ROWS[:2], 30
    if mode == "full":
        return TRAIN_ROWS, TEST_ROWS, 40
    raise ValueError(mode)


def run(mode: str, epochs: Optional[int], rebuild: bool) -> Dict[str, Any]:
    ma = load_backend()
    train_rows, test_rows, default_epochs = _rows_for(mode)
    epochs = default_epochs if epochs is None else epochs
    # Smoke trains and evaluates on the same two mechanism worlds. It is not confirmatory.
    if mode == "smoke":
        configs = build_configs(train_rows, "train")
    else:
        configs = build_configs(train_rows, "train") + build_configs(test_rows, "test")
    protocol = {
        "experiment": "stage5c_sequential_substrate_transfer_20261228",
        "mode": mode,
        "status": "pre_evaluation",
        "epochs": epochs,
        "dwell": DWELL,
        "exploit_steps": EXPLOIT_STEPS,
        "practical_margin": PRACTICAL_MARGIN,
        "primary_information": "held-out mean return B-A > 0.5 and sign-flip p < 0.05",
        "primary_superiority": "held-out mean return B-E > 0.5 and sign-flip p < 0.05",
        "secondary_alpha_bonferroni": SECONDARY_ALPHA,
        "conditions": {
            "A": "substrate fields zeroed",
            "B": "production UTD observation",
            "C": "substrate fields zeroed, independent weights",
            "D": "per-configuration spatial block permutation of substrate fields",
            "E": "scalar pheromone in the memory slot, other substrate fields zero",
        },
        "depositor": "scheduled HARVEST, not a learned policy",
        "receiver": "independent two-head linear REINFORCE policy per condition",
        "resource_equalization": "all cells set to initial_resource after the depositor leaves and before receiver entry",
        "git": _git_state(),
        "configs": configs,
        "note": "Smoke mode is a mechanism check on y=16 and is not a held-out test.",
    }
    write_json(OUT_DIR / f"protocol_frozen_{mode}.json", protocol)

    env = ma.make_ma_env("A", seed=0, n_agents=3, max_steps=5000, coupling=False, obs_mode="full")
    pher = ScalarField(env.h, env.w)
    snaps: List[Dict[str, Any]] = []
    exclusions = []
    for i_cfg, cfg in enumerate(configs, start=1):
        path = CACHE_DIR / f"{cfg['config_id']}.npz"
        if path.exists() and not rebuild:
            snap = _load_cache(path)
            print(f"cache {i_cfg}/{len(configs)} {cfg['config_id']}", flush=True)
        else:
            print(f"deposit {i_cfg}/{len(configs)} {cfg['config_id']}", flush=True)
            snap = prepare_world(env, pher, cfg, deposit=True)
            _save_cache(path, snap)
        if not snap["meta"].get("valid"):
            exclusions.append({
                "config_id": cfg["config_id"],
                "reason": snap["meta"].get("exclusion_reason"),
            })
        snaps.append(snap)
    mechanism = _mechanism_report(snaps)
    write_json(OUT_DIR / f"mechanism_{mode}.json", {"exclusions": exclusions, **{k: v for k, v in mechanism.items() if k != "worlds"},
                                                    "worlds": mechanism["worlds"]})
    if exclusions or not mechanism["all_true_eligible"] or mechanism["any_false_eligible"]:
        raise RuntimeError(f"mechanism check failed: {exclusions}")
    if mechanism["mean_signed_memory_contrast"] <= 0.0:
        raise RuntimeError("UTD memory contrast does not point at the true side")

    rng = np.random.RandomState(5)
    policies = {}
    eval_split = "train" if mode == "smoke" else "test"
    results: Dict[str, List[Dict[str, Any]]] = {}
    for i, condition in enumerate(CONDITIONS):
        print(f"train {condition} epochs={epochs}", flush=True)
        policies[condition] = train_policy(
            env, pher, snaps, condition, epochs=epochs, seed=1000 + i)
        results[condition] = evaluate(
            env, pher, snaps, policies[condition], condition, eval_split, f"{mode}_{eval_split}", rng)

    def series(condition: str) -> List[float]:
        return [row["return"] for row in results[condition]]

    # Align contrasts by config id.
    order = [row["config_id"] for row in results["B"]]
    def aligned(condition: str) -> List[float]:
        by_id = {row["config_id"]: row["return"] for row in results[condition]}
        return [by_id[i] for i in order]

    contrasts = {
        "B_minus_A": compare_paired("B-A", aligned("B"), aligned("A"), PRIMARY_ALPHA),
        "B_minus_E": compare_paired("B-E", aligned("B"), aligned("E"), PRIMARY_ALPHA),
        "B_minus_C": compare_paired("B-C", aligned("B"), aligned("C"), SECONDARY_ALPHA),
        "B_minus_D": compare_paired("B-D", aligned("B"), aligned("D"), SECONDARY_ALPHA),
    }

    # Oracle and wrong-side ceilings on the evaluated worlds, using the production reward.
    ceilings = []
    for snap in snaps:
        if snap["meta"]["split"] != eval_split or not snap["meta"].get("valid"):
            continue
        side = 0 if snap["meta"]["side"] == "W" else 1
        good = rollout(env, pher, snap, policies["B"], "B", 1, True, rng,
                       forced_direction=side, forced_exploit=1)
        bad = rollout(env, pher, snap, policies["B"], "B", 1, True, rng,
                      forced_direction=1 - side, forced_exploit=0)
        ceilings.append({
            "config_id": snap["meta"]["config_id"],
            "rest_on_true": good["return"],
            "harvest_on_false": bad["return"],
        })

    # No-deposition control: one world, greedy B, no impulse.
    quiet_cfg = build_configs((16,), "train")[0]
    quiet = prepare_world(env, pher, quiet_cfg, deposit=False)
    quiet_ep = rollout(env, pher, quiet, policies["B"], "B", 1, True, rng)
    _save_episode(EPISODE_DIR / f"{mode}_nodeposit_{quiet_cfg['config_id']}_B.npz", quiet_ep, quiet["meta"])

    # Later agent and destructive intervention use held-out (or smoke) worlds.
    post_b = []
    destroyed = []
    for snap in snaps:
        if snap["meta"]["split"] != eval_split or not snap["meta"].get("valid"):
            continue
        acted = rollout(env, pher, snap, policies["B"], "B", 1, True, rng)
        # The rollout left env/pher on the post-B state. Snapshot it for agent C.
        post = _snapshot(env, pher, {**snap["meta"], "after": "greedy_B"})
        post_b.append(post)
        side = 0 if snap["meta"]["side"] == "W" else 1
        rollout(env, pher, snap, policies["B"], "B", 1, True, rng,
                forced_direction=side, forced_exploit=0)
        destroyed.append(_snapshot(env, pher, {**snap["meta"], "after": "destructive_harvest"}))

    # Agent C learns only on training post-B states when those exist.
    train_post = []
    for snap in snaps:
        if snap["meta"]["split"] != "train" or not snap["meta"].get("valid"):
            continue
        rollout(env, pher, snap, policies["B"], "B", 1, True, rng)
        train_post.append(_snapshot(env, pher, {**snap["meta"], "split": "train", "after": "greedy_B"}))
    policy_c = train_policy(env, pher, train_post, "B", epochs=epochs, seed=4242)
    later_rows = []
    for snap in post_b:
        ep = rollout(env, pher, snap, policy_c, "B", agent=2, greedy=True, rng=rng)
        _save_episode(EPISODE_DIR / f"{mode}_agentC_{snap['meta']['config_id']}_B.npz", ep, snap["meta"])
        later_rows.append({"config_id": snap["meta"]["config_id"], "return": ep["return"],
                           "correct_side": ep["correct_side"], "recovery": ep["recovery"]})
    destroyed_rows = []
    for snap in destroyed:
        ep = rollout(env, pher, snap, policies["B"], "B", agent=1, greedy=True, rng=rng)
        _save_episode(EPISODE_DIR / f"{mode}_destroyed_{snap['meta']['config_id']}_B.npz", ep, snap["meta"])
        destroyed_rows.append({"config_id": snap["meta"]["config_id"], "return": ep["return"],
                               "correct_side": ep["correct_side"], "recovery": ep["recovery"]})

    # Concurrent probe: two independently trained policies, north and south of the entry.
    policy_b2 = train_policy(env, pher, snaps, "B", epochs=epochs, seed=777)
    concurrent = []
    for snap in snaps:
        if snap["meta"]["split"] != eval_split or not snap["meta"].get("valid"):
            continue
        _restore(env, pher, snap)
        y = int(snap["meta"]["y"])
        env.pos[1] = (ENTRY_X, y - 1)
        env.pos[2] = (ENTRY_X, y + 1)
        # One greedy decision each from their own observation, then one move, then REST.
        # This probe does not retrain on the shifted view.
        obs1 = _channel_obs(env, pher, 1, "B", snap["meta"]["perm"])
        obs2 = _channel_obs(env, pher, 2, "B", snap["meta"]["perm"])
        d1 = int(np.argmax(policy_b2._pi(policies["B"].Wd, policies["B"].bd, obs1)))
        d2 = int(np.argmax(policy_b2._pi(policy_b2.Wd, policy_b2.bd, obs2)))
        actions = [ma.REST, ma.MOVE_W if d1 == 0 else ma.MOVE_E, ma.MOVE_W if d2 == 0 else ma.MOVE_E]
        before = [tuple(env.pos[1]), tuple(env.pos[2])]
        env.step(actions)
        after = [tuple(env.pos[1]), tuple(env.pos[2])]
        collided = after[0] == after[1] or after == before
        concurrent.append({
            "config_id": snap["meta"]["config_id"],
            "directions": [d1, d2],
            "before": before,
            "after": after,
            "stayed": after == before,
            "same_cell": after[0] == after[1],
        })

    episode_files = sorted(EPISODE_DIR.glob(f"{mode}_*.npz"))
    recomputed = recompute_from_episodes(
        [p for p in episode_files if f"_{eval_split}_" in p.name and "_agentC_" not in p.name
         and "_destroyed_" not in p.name and "_nodeposit_" not in p.name])
    in_memory = {
        c: {
            "n": len(results[c]),
            "mean_return": float(np.mean([r["return"] for r in results[c]])),
            "correct_side_rate": float(np.mean([r["correct_side"] for r in results[c]])),
        }
        for c in CONDITIONS
    }
    for c in CONDITIONS:
        if abs(in_memory[c]["mean_return"] - recomputed[c]["mean_return"]) > 1e-9:
            raise RuntimeError(f"recomputed mean mismatch for {c}")

    summary = {
        "mode": mode,
        "epochs": epochs,
        "eval_split": eval_split,
        "confirmatory": mode == "full",
        "exclusions": exclusions,
        "mechanism": {k: v for k, v in mechanism.items() if k != "worlds"},
        "in_memory": in_memory,
        "recomputed_from_episode_files": recomputed,
        "contrasts": contrasts,
        "ceilings": ceilings,
        "no_deposition_B_return": quiet_ep["return"],
        "no_deposition_correct_side": quiet_ep["correct_side"],
        "later_agent_C": later_rows,
        "after_destructive_harvest": destroyed_rows,
        "concurrent_probe": concurrent,
        "per_condition_rows": results,
        "information_claim": contrasts["B_minus_A"]["meets_margin_and_alpha"] and mode == "full",
        "superiority_claim": contrasts["B_minus_E"]["meets_margin_and_alpha"] and mode == "full",
        "smoke_or_pilot_is_not_a_confirmatory_claim": mode != "full",
    }
    write_json(OUT_DIR / f"summary_{mode}.json", summary)
    manifest = []
    for path in sorted(OUT_DIR.rglob("*")):
        if path.is_file() and path.suffix in (".json", ".npz", ".md"):
            manifest.append({"path": str(path.relative_to(EXPERIMENT_DIR)), "sha256": sha256_file(path)})
    write_json(EXPERIMENT_DIR / f"integrity_{mode}.json", {"files": manifest})
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("smoke", "pilot", "full"), default="smoke")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    summary = run(args.mode, args.epochs, args.rebuild)
    print(json.dumps({
        "mode": summary["mode"],
        "means": {k: v["mean_return"] for k, v in summary["in_memory"].items()},
        "correct": {k: v["correct_side_rate"] for k, v in summary["in_memory"].items()},
        "B_minus_A": summary["contrasts"]["B_minus_A"]["mean_difference"],
        "B_minus_E": summary["contrasts"]["B_minus_E"]["mean_difference"],
        "p_BA": summary["contrasts"]["B_minus_A"]["signflip_p_greater"],
        "p_BE": summary["contrasts"]["B_minus_E"]["signflip_p_greater"],
        "no_deposition": summary["no_deposition_B_return"],
    }, indent=2))


if __name__ == "__main__":
    main()
