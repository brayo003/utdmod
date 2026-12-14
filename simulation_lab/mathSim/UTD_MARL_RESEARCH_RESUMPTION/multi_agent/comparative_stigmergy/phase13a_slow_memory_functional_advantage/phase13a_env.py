"""
phase13a_env.py
===============
Isolated common-economics foraging environment for Phase 13A.

The step order is the same as the validated Phase 12A ComparativeEnv / production
FaithfulMARLEnv: simultaneous movement with collision-stay, harvest, deposit to the
substrate, substrate evolution, resource regeneration, common reward.

Differences from Phase 12A, all task-level and pre-registered:
  * per-cell resource capacity (so harvesting can deplete a cell);
  * resource regeneration is a fraction of local capacity;
  * four resource-distribution conditions and four regeneration regimes;
  * a common 5x5 local observation interface (resource, one scalar substrate trace,
    per-agent last-visit age, mask, position, time).

No substrate field enters regeneration or reward.  The substrate only affects the
observation and therefore the policy's actions.  Production substrate equations are
untouched.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

import cstig_common as C
import phase13a_common as P
import phase13a_maps as M
from environmental_stigmergy import EnvironmentalStigmergy
from no_substrate import NoSubstrate
from utd_adapter import UTDSubstrate
from virtual_pheromone import VirtualPheromone

Pos = Tuple[int, int]


class FastUTDSubstrate(UTDSubstrate):
    """Phase-13A-only read path for the frozen accelerated kernel.

    `AccelGrid.integrate` mirrors all 13 fields into 1024 Python `State` objects every
    step.  That mirror is required by the legacy interface but not by Phase 13A, which
    reads fields through `value`/`field_array`.  This subclass calls the same exported
    `integrate_step` kernel with the same state arrays, impulses, extents and parameters,
    and swaps the same buffers.  It does not change any production equation or
    coefficient.  A parity check against the stock adapter is run in validation.
    """

    def __init__(self):
        super().__init__(backend="accelerated")

    def value(self, x: int, y: int, channel: str) -> float:
        from accelerated_substrate import _FIELD_INDEX
        return float(self.grid.state_matrix()[_FIELD_INDEX[channel], x, y])

    def field_array(self, channel: str) -> np.ndarray:
        from accelerated_substrate import _FIELD_INDEX
        # AccelGrid stores (W, H); the Substrate interface returns (H, W), matching
        # `out[y, x] = value(x, y)` in the generic implementation.
        arr = self.grid.state_matrix()[_FIELD_INDEX[channel]]
        return np.ascontiguousarray(arr.T, dtype=np.float64)

    def evolve(self) -> None:
        from accelerated_substrate import integrate_step
        g = self.grid
        for (x, z) in g.coords:
            g._imp[x, z] = self._ext.get((x, z), 0.0)
            g._ext[x, z] = self._blocks.get((x, z), 0.0)
        integrate_step(g._src, g._dst, g._imp, g._ext, g.W, g.H, g._pv)
        g._src, g._dst = g._dst, g._src
        self._ext = {}
        self._blocks = {}

    def inhibition_fields(self, x: int, y: int) -> Tuple[float, float]:
        return self.value(x, y, "activation"), self.value(x, y, "fieldDepth")

    def get_state(self) -> dict:
        return {ch: self.field_array(ch).tolist() for ch in
                ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")}

    def memory_field(self) -> np.ndarray:
        return self.field_array("memory")


def make_backend(key: str):
    if key == "A1":
        return VirtualPheromone(variant="A1_constant")
    if key == "A2":
        return VirtualPheromone(variant="A2_quality")
    if key == "B":
        return EnvironmentalStigmergy()
    if key == "C":
        return FastUTDSubstrate()
    if key == "D":
        return NoSubstrate()
    raise ValueError(key)


class ForagingEnv:
    def __init__(self, backend: str, environment: str, regen: str, seed: int,
                 *, horizon: int = P.HORIZON, ablation: str = "intact",
                 record_fields: bool = False):
        assert backend in P.BACKENDS
        assert environment in P.ENVIRONMENTS
        assert regen in P.REGEN_RATES
        assert ablation in ("intact", "zero", "permute", "uniform")
        self.backend = backend
        self.environment = environment
        self.regen = regen
        self.seed = int(seed)
        self.horizon = int(horizon)
        self.ablation = ablation
        self.record_fields = bool(record_fields)
        self.w, self.h = P.GRID
        self.n_agents = P.N_AGENTS
        self.substrate = make_backend(backend)
        self._trace_perm = np.roll(np.arange(len(P.WINDOW_OFFSETS)), 7)
        self.reset()

    # ------------------------------------------------------------------ lifecycle
    def reset(self):
        self.substrate.reset(seed=self.seed, grid_size=(self.w, self.h))
        self.capacity = M.initial_capacity(self.environment, self.seed)
        self.resource = self.capacity.copy()
        starts = P.ENV_STARTS[self.environment]
        self.pos: List[Pos] = [tuple(map(int, p)) for p in starts[:self.n_agents]]
        self.t = 0
        self.last_visit = np.full((self.n_agents, self.h, self.w), -self.horizon,
                                  dtype=np.int64)
        self.visited = [set() for _ in range(self.n_agents)]
        for i, (x, y) in enumerate(self.pos):
            self.last_visit[i, y, x] = 0
            self.visited[i].add((x, y))
        self.step_records: List[dict] = []
        self.trajectory: List[dict] = []
        return self.observe_all()

    # ------------------------------------------------------------------ substrate access
    def trace_value(self, x: int, y: int) -> float:
        ch = P.TRACE_CHANNEL[self.backend]
        if ch is None:
            return 0.0
        return float(self.substrate.value(x, y, ch))

    def trace_window(self, cx: int, cy: int) -> np.ndarray:
        out = np.zeros(len(P.WINDOW_OFFSETS), dtype=np.float64)
        for k, (dx, dy) in enumerate(P.WINDOW_OFFSETS):
            x, y = cx + dx, cy + dy
            if 0 <= x < self.w and 0 <= y < self.h:
                out[k] = self.trace_value(x, y)
        if self.ablation == "zero":
            return np.zeros_like(out)
        if self.ablation == "uniform":
            return np.full_like(out, float(out.mean()))
        if self.ablation == "permute":
            return out[self._trace_perm]
        return out

    def resource_fraction(self, x: int, y: int) -> float:
        cap = float(self.capacity[y, x])
        if cap <= 0.0:
            return 0.0
        return float(np.clip(self.resource[y, x] / cap, 0.0, 1.0))

    def observe(self, i: int) -> np.ndarray:
        x, y = self.pos[i]
        parts: List[float] = []
        for dx, dy in P.WINDOW_OFFSETS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                parts.append(self.resource_fraction(nx, ny))
            else:
                parts.append(0.0)
        raw_trace = self.trace_window(x, y)
        parts.extend(np.clip(raw_trace / P.TRACE_SAT[self.backend], 0.0, 1.0).tolist())
        for dx, dy in P.WINDOW_OFFSETS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                age = max(0.0, float(self.t - self.last_visit[i, ny, nx]))
                parts.append(min(age, P.AGE_CAP) / P.AGE_CAP)
            else:
                parts.append(1.0)
        parts.append(P.MASK_VALUE[self.backend])
        parts.append(x / max(1, self.w - 1))
        parts.append(y / max(1, self.h - 1))
        parts.append(self.t / max(1, self.horizon - 1))
        return np.asarray(parts, dtype=np.float32)

    def observe_all(self) -> List[np.ndarray]:
        return [self.observe(i) for i in range(self.n_agents)]

    # ------------------------------------------------------------------ dynamics
    def _substrate_summary(self) -> dict:
        tvals = [self.trace_value(x, y) for y in range(self.h) for x in range(self.w)]
        a = np.asarray(tvals, dtype=np.float64)
        out = {
            "trace_mass": float(a.sum()),
            "trace_max": float(a.max()),
            "trace_mean": float(a.mean()),
            "trace_nonzero": int(np.count_nonzero(a > 1e-12)),
        }
        if self.backend == "C" and self.record_fields:
            for ch, name in (("activation", "A"), ("memory", "M"), ("fieldDepth", "D"),
                             ("baseline", "B"), ("structuralResistance", "S")):
                arr = self.substrate.field_array(ch)
                out[f"utd_{name}_mass"] = float(arr.sum())
                out[f"utd_{name}_max"] = float(arr.max())
                out[f"utd_{name}_mean"] = float(arr.mean())
            m = self.substrate.field_array("memory")
            if m.sum() > 1e-15:
                yy, xx = np.indices(m.shape)
                cx = float((xx * m).sum() / m.sum())
                cy = float((yy * m).sum() / m.sum())
                r2 = float((((xx - cx) ** 2 + (yy - cy) ** 2) * m).sum() / m.sum())
                out["utd_M_centroid_x"] = cx
                out["utd_M_centroid_y"] = cy
                out["utd_M_second_moment_radius"] = float(np.sqrt(r2))
            out["utd_M_at_agents"] = [float(self.trace_value(x, y)) for x, y in self.pos]
        if self.backend == "B":
            tp = self.substrate.Tp
            tn = self.substrate.Tn
            out["T_plus_mass"] = float(tp.sum())
            out["T_minus_mass"] = float(tn.sum())
        if self.backend in ("A1", "A2"):
            out["pheromone_mass"] = float(self.substrate.P.sum())
        return out

    def step(self, actions: Sequence[int]):
        assert len(actions) == self.n_agents
        # Dynamic productivity (E3) is a task-level capacity schedule, identical for all backends.
        if self.environment == "E3_dynamic" and self.t >= 60:
            new_cap = M.capacity_at(self.environment, self.t, self.seed)
            self.capacity = new_cap
            np.minimum(self.resource, self.capacity, out=self.resource)

        old_pos = list(self.pos)
        pre_res = [self.resource_fraction(x, y) for x, y in old_pos]
        pre_trace = [self.trace_value(x, y) for x, y in old_pos]
        pre_age = [min(max(0.0, self.t - self.last_visit[i, old_pos[i][1], old_pos[i][0]]),
                       P.AGE_CAP) / P.AGE_CAP for i in range(self.n_agents)]

        # 1) simultaneous movement (collision -> stay put)
        proposed: Dict[int, Pos] = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in C.MOVE_DELTA:
                dx, dy = C.MOVE_DELTA[a]
                proposed[i] = (max(0, min(self.w - 1, x + dx)), max(0, min(self.h - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts: Dict[Pos, int] = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                self.pos[i] = proposed[i]

        # Destination state immediately before harvesting (the cell actually visited).
        target_res = [self.resource_fraction(x, y) for x, y in self.pos]
        target_trace = [self.trace_value(x, y) for x, y in self.pos]
        target_age = [min(max(0.0, self.t - self.last_visit[i, self.pos[i][1], self.pos[i][0]]),
                         P.AGE_CAP) / P.AGE_CAP for i in range(self.n_agents)]

        # 2) harvest, then deposit the action to the substrate
        yields = [0.0] * self.n_agents
        for i, a in enumerate(actions):
            if a == C.HARVEST:
                x, y = self.pos[i]
                yv = min(P.HARVEST_YIELD, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
            self.substrate.deposit(i, self.pos[i], int(a), yields[i])

        # 3) substrate evolution
        self.substrate.evolve()

        # 4) neutral regeneration, capped by local capacity
        rate = P.REGEN_RATES[self.regen]
        if rate > 0.0:
            self.resource += rate * self.capacity
            np.minimum(self.resource, self.capacity, out=self.resource)

        # 5) common reward (identical for every backend)
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            reward = P.REWARD_SURVIVAL + (P.REWARD_RESOURCE * yields[i] if a == C.HARVEST else 0.0)
            entered = (self.pos[i] != old_pos[i])
            previously_visited = (x, y) in self.visited[i]
            interval = None
            if entered and previously_visited:
                lv = int(self.last_visit[i, y, x])
                interval = int(self.t + 1 - lv)
            was_exploring = (x, y) not in self.visited[i]
            rec = {
                "agent": i,
                "action": int(a),
                "x": int(x), "y": int(y),
                "old_x": int(old_pos[i][0]), "old_y": int(old_pos[i][1]),
                "entered": bool(entered),
                "previously_visited": bool(previously_visited),
                "revisit": bool(entered and previously_visited),
                "revisit_interval": interval,
                "exploring": bool(was_exploring),
                "pre_resource_fraction": float(pre_res[i]),
                "target_resource_fraction": float(target_res[i]),
                "post_resource_fraction": self.resource_fraction(x, y),
                "pre_trace": float(pre_trace[i]),
                "target_trace": float(target_trace[i]),
                "pre_age": float(pre_age[i]),
                "target_age": float(target_age[i]),
                "yield": float(yields[i]),
                "reward": float(reward),
                "premature_025": bool(entered and previously_visited and target_res[i] < 0.25),
                "premature_050": bool(entered and previously_visited and target_res[i] < 0.50),
                "premature_075": bool(entered and previously_visited and target_res[i] < 0.75),
                "at_depleted": bool(target_res[i] < P.HARVEST_MIN_FRACTION),
            }
            records.append(rec)
            self.visited[i].add((x, y))

        # 6) bookkeeping
        self.t += 1
        for i, (x, y) in enumerate(self.pos):
            self.last_visit[i, y, x] = self.t
        self.step_records.extend(records)

        if self.record_fields:
            self.trajectory.append({
                "t": int(self.t),
                "pos": [[int(x), int(y)] for x, y in self.pos],
                "actions": [int(a) for a in actions],
                "yields": [float(y) for y in yields],
                "resource_total": float(self.resource.sum()),
                "capacity_total": float(self.capacity.sum()),
                "agents": [{
                    "x": r["x"], "y": r["y"], "action": r["action"],
                    "revisit": r["revisit"], "premature_050": r["premature_050"],
                    "pre_resource_fraction": r["pre_resource_fraction"],
                    "target_resource_fraction": r["target_resource_fraction"],
                    "pre_trace": r["pre_trace"], "target_trace": r["target_trace"],
                    "pre_age": r["pre_age"], "target_age": r["target_age"],
                    "yield": r["yield"],
                } for r in records],
                **self._substrate_summary(),
            })

        done = self.t >= self.horizon
        return self.observe_all(), [float(r["reward"]) for r in records], [done] * self.n_agents, {}

    # ------------------------------------------------------------------ snapshot
    def snapshot(self) -> dict:
        return {
            "t": self.t,
            "backend": self.backend,
            "environment": self.environment,
            "regen": self.regen,
            "seed": self.seed,
            "pos": [[int(x), int(y)] for x, y in self.pos],
            "resource_total": float(self.resource.sum()),
            "capacity_total": float(self.capacity.sum()),
        }
