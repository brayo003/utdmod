"""
Phase 12D harness.

Reads the frozen SCE environment through the Phase 12 economics package.
Does not modify substrate equations, reward coefficients, regeneration,
observation semantics, or the movement rule. All outputs stay in this directory.
"""
from __future__ import annotations

import hashlib
import os
import sys
from collections import defaultdict

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_MA = os.path.dirname(_HERE)
_P12 = os.path.join(_MA, "phase12_substrate_economics")
_P12A = os.path.join(_MA, "comparative_stigmergy", "phase12a_execution")
_P12C = os.path.join(_MA, "phase12c_stage2")
for _p in (_P12, _P12A, _P12C, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p12_common as P  # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_DELTA  # noqa: E402
from p12a_common import action_toward_resource, action_toward_signal  # noqa: E402

GATE_A = 0.01
GATE_M = 0.1
BREAK_EVEN_M = 1.0 / 3.0
HARVEST_RATE = 0.1
RECOVERY_COEF = 0.3
FOREVER = 10 ** 9
VON = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))

# Positive-gain tolerance. Differences smaller than one hundredth of a harvest
# step are treated as numerical dust, not an economic result.
GAIN_EPS = 0.01


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manhattan(a, b) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))


def chebyshev(a, b) -> int:
    return max(abs(int(a[0]) - int(b[0])), abs(int(a[1]) - int(b[1])))


def resolve_moves(positions, actions, w, h):
    proposed = []
    for i, a in enumerate(actions):
        x, y = positions[i]
        if int(a) in MOVE_DELTA:
            dx, dy = MOVE_DELTA[int(a)]
            proposed.append((max(0, min(w - 1, x + dx)), max(0, min(h - 1, y + dy))))
        else:
            proposed.append((int(x), int(y)))
    counts = {}
    for p in proposed:
        counts[p] = counts.get(p, 0) + 1
    actual = []
    denied = []
    for i, p in enumerate(proposed):
        ok = counts[p] == 1
        actual.append(p if ok else (int(positions[i][0]), int(positions[i][1])))
        denied.append(not ok)
    return proposed, actual, denied


def apply_geometry(env, name: str) -> dict:
    """Initial resource layout. Regeneration is left untouched."""
    h, w = env.h, env.w
    R = float(env.initial_resource)
    env.resource[:, :] = 0.0
    if name == "uniform":
        env.resource[:, :] = R
        cells = [(x, y) for y in range(h) for x in range(w)]
    elif name == "center_patch":
        env.resource[14:19, 14:19] = R
        cells = [(x, y) for y in range(14, 19) for x in range(14, 19)]
    elif name == "scarce_patch":
        env.resource[15:18, 15:18] = 5.0
        cells = [(x, y) for y in range(15, 18) for x in range(15, 18)]
    elif name == "two_patches":
        env.resource[8:12, 6:10] = R
        env.resource[20:24, 22:26] = R
        cells = [(x, y) for y in range(8, 12) for x in range(6, 10)]
        cells += [(x, y) for y in range(20, 24) for x in range(22, 26)]
    elif name == "wide_patch":
        env.resource[13:20, 13:20] = R
        cells = [(x, y) for y in range(13, 20) for x in range(13, 20)]
    elif name == "bottleneck":
        env.resource[16, 16] = R
        cells = [(16, 16)]
    else:
        raise ValueError(name)
    return {"name": name, "initial_resource": R, "support": cells}


def layout_for(geometry: str) -> dict:
    """Preassigned sites and non-crossing lanes. Policy structure, not a message channel."""
    if geometry == "two_patches":
        homes = [(8, 9), (23, 21)]
        lanes = [
            [(8, 7), (23, 7), (23, 21)],
            [(23, 23), (8, 23), (8, 9)],
        ]
        sides = [(8, 5), (23, 25)]
    elif geometry == "scarce_patch":
        homes = [(15, 16), (17, 16)]
        lanes = [
            [(15, 14), (17, 14), (17, 16)],
            [(17, 18), (15, 18), (15, 16)],
        ]
        sides = [(15, 12), (17, 20)]
    elif geometry in ("center_patch", "wide_patch"):
        homes = [(14, 16), (18, 16)]
        lanes = [
            [(14, 14), (18, 14), (18, 16)],
            [(18, 18), (14, 18), (14, 16)],
        ]
        sides = [(14, 12), (18, 20)]
    elif geometry == "uniform":
        homes = [(12, 16), (20, 16)]
        lanes = [
            [(12, 14), (20, 14), (20, 16)],
            [(20, 18), (12, 18), (12, 16)],
        ]
        sides = [(12, 10), (20, 22)]
    elif geometry == "bottleneck":
        homes = [(16, 16), (16, 20)]
        lanes = [[(16, 16)], [(16, 20)]]
        sides = [(10, 16), (22, 16)]
    else:
        raise ValueError(geometry)
    return {
        "homes": [tuple(p) for p in homes],
        "lanes": [[tuple(p) for p in lane] for lane in lanes],
        "sides": [tuple(p) for p in sides],
        "center": (16, 16),
        "halo_homes": [(16, 16), (18, 16)],
        "halo_rest": [(17, 16), (15, 16)],
        "halo_lanes": [
            [(16, 15), (17, 15), (17, 16)],
            [(18, 17), (15, 17), (15, 16)],
        ],
        "one_site_center": (16, 16),
        "one_site_sides": [(10, 16), (22, 18)],
        "one_site_lanes": [
            [(16, 16)],
            [(16, 18), (16, 16)],
        ],
        "one_site_return_lanes": [
            [(10, 16)],
            [(22, 18)],
        ],
    }


def _field(env, pos, attr: str) -> float:
    x, y = int(pos[0]), int(pos[1])
    if not (0 <= x < env.w and 0 <= y < env.h):
        return -1.0
    if attr == "resource":
        return float(env.resource[y, x])
    st = env.grid.states[(x, y)]
    if attr == "M":
        return float(st.memory)
    if attr == "A":
        return float(st.activation)
    raise ValueError(attr)


def von_values(env, pos, attr: str):
    x, y = int(pos[0]), int(pos[1])
    return [_field(env, (x + dx, y + dy), attr) for dx, dy in VON]


class PhaseSchedule:
    """Open-loop waypoint schedule. Actions depend on position and an internal counter only."""

    def __init__(self, phases):
        self.phases = list(phases)
        self.i = 0
        self.used = 0

    def reset(self):
        self.i = 0
        self.used = 0

    def action(self, pos):
        pos = tuple(pos)
        while self.i < len(self.phases):
            kind, cell, *rest = self.phases[self.i]
            cell = tuple(cell)
            if pos != cell:
                return int(P.move_toward(pos, cell))
            if kind == "go":
                self.i += 1
                self.used = 0
                continue
            action, n = rest
            if self.used < int(n):
                self.used += 1
                return int(action)
            self.i += 1
            self.used = 0
        return REST


def act(cell, action, steps):
    return ("act", tuple(cell), int(action), int(steps))


def go(cell):
    return ("go", tuple(cell))


def phases_travel(cells):
    return [go(c) for c in cells]


def build_phases(kind: str, dwell: int, layout: dict, recover_window: int = 180, starts=None):
    h0, h1 = layout["homes"]
    lane0, lane1 = layout["lanes"]
    s0, s1 = layout["sides"]
    a0 = tuple(starts[0]) if starts else h0
    a1 = tuple(starts[1]) if starts else h1
    if kind == "local_harvest":
        return [[act(a0, HARVEST, FOREVER)], [act(a1, HARVEST, FOREVER)]]
    if kind == "self_return":
        return [
            [act(h0, HARVEST, dwell), act(h0, REST, FOREVER)],
            [act(h1, HARVEST, dwell), act(h1, REST, FOREVER)],
        ]
    if kind == "reciprocal_swap":
        return [
            [act(h0, HARVEST, dwell), *phases_travel(lane0), act(lane0[-1], REST, FOREVER)],
            [act(h1, HARVEST, dwell), *phases_travel(lane1), act(lane1[-1], REST, FOREVER)],
        ]
    if kind == "reciprocal_two_cycle":
        # Build, exchange and recover, return, build again, exchange for the remainder.
        back0 = list(reversed(lane0))
        back1 = list(reversed(lane1))
        return [
            [act(h0, HARVEST, dwell), *phases_travel(lane0), act(lane0[-1], REST, recover_window),
             *phases_travel(back0), act(h0, HARVEST, dwell), *phases_travel(lane0),
             act(lane0[-1], REST, FOREVER)],
            [act(h1, HARVEST, dwell), *phases_travel(lane1), act(lane1[-1], REST, recover_window),
             *phases_travel(back1), act(h1, HARVEST, dwell), *phases_travel(lane1),
             act(lane1[-1], REST, FOREVER)],
        ]
    if kind == "return_remote":
        return [
            [act(h0, HARVEST, dwell), go(s0), act(s0, HARVEST, recover_window), go(h0),
             act(h0, REST, FOREVER)],
            [act(h1, HARVEST, dwell), go(s1), act(s1, HARVEST, recover_window), go(h1),
             act(h1, REST, FOREVER)],
        ]
    if kind == "halo_rest":
        a, b = layout["halo_homes"]
        la, lb = layout["halo_lanes"]
        return [
            [act(a, HARVEST, dwell), *phases_travel(la), act(la[-1], REST, FOREVER)],
            [act(b, HARVEST, dwell), *phases_travel(lb), act(lb[-1], REST, FOREVER)],
        ]
    if kind == "one_site_alternate":
        # A deposits at the centre, harvests at its side while B occupies the centre,
        # then returns to rest only after B has left. B harvests at its side during
        # A's deposit, rests on the centre, adds a shorter deposit, and leaves.
        # Travel times assume the preassigned side cells. Lanes use different rows.
        center = layout["one_site_center"]
        side_a, side_b = layout["one_site_sides"]
        mid_b = (center[0], side_b[1])
        ta = manhattan(side_a, center)
        tb = manhattan(side_b, mid_b) + manhattan(mid_b, center)
        extra = max(40, int(dwell) // 2)
        b_depart = ta + int(dwell) + ta
        a_side = tb + int(recover_window) + extra + tb
        return [
            [go(center), act(center, HARVEST, dwell), go(side_a), act(side_a, HARVEST, a_side),
             go(center), act(center, REST, FOREVER)],
            [act(side_b, HARVEST, b_depart), go(mid_b), go(center),
             act(center, REST, recover_window), act(center, HARVEST, extra),
             go(mid_b), go(side_b), act(side_b, HARVEST, FOREVER)],
        ]
    raise ValueError(kind)


class ScheduleController:
    def __init__(self, kind: str, dwell: int, recover_window: int = 180):
        self.kind = kind
        self.dwell = int(dwell)
        self.recover_window = int(recover_window)
        self.agents = None

    def reset(self, layout, starts):
        phases = build_phases(self.kind, self.dwell, layout, self.recover_window, starts=starts)
        self.agents = [PhaseSchedule(p) for p in phases]
        self.starts = [tuple(s) for s in starts]

    def actions(self, t, env):
        return [ag.action(env.pos[i]) for i, ag in enumerate(self.agents)]


class NaturalController:
    def __init__(self, name: str):
        self.kind = name
        self.dwell = 0

    def reset(self, layout, starts):
        self.name = self.kind

    def actions(self, t, env):
        out = []
        for i in range(2):
            res = von_values(env, env.pos[i], "resource")
            sig = von_values(env, env.pos[i], "M")
            name = self.kind
            if name == "harvest_in_place":
                out.append(HARVEST)
            elif name == "resource_forager":
                out.append(int(action_toward_resource(res)))
            elif name == "substrate_ascent":
                if sig[0] > max(sig[1:]) and res[0] > 0:
                    out.append(HARVEST)
                else:
                    out.append(int(action_toward_signal(sig, sig[0])))
            elif name == "trace_follow_rest":
                if t < 200:
                    out.append(HARVEST)
                elif sig[0] > max(sig[1:]) + 1e-12:
                    out.append(REST)
                else:
                    out.append(int(action_toward_signal(sig, sig[0])))
            else:
                raise ValueError(name)
        return out


class SubstrateAwareController:
    """Local-window policy. Stops harvesting on its own cell once M is past a surplus rule.

    Information: von Neumann resource, M, and A, plus an internal harvest counter.
    No other-agent position and no preassigned partner site.
    """

    def __init__(self, m_stop: float = 0.80):
        self.kind = "substrate_aware_local"
        self.dwell = 0
        self.m_stop = float(m_stop)
        self.built = [0, 0]

    def reset(self, layout, starts):
        self.built = [0, 0]
        self.home = [tuple(s) for s in starts]

    def _stop(self, M) -> bool:
        if M < self.m_stop:
            return False
        # Gate wait is about 80 steps of forgone harvest (8.0). Require the
        # per-step surplus, held for a few hundred steps, to cover that wait.
        surplus = RECOVERY_COEF * M - HARVEST_RATE
        return surplus * 250.0 > 8.0

    def actions(self, t, env):
        out = []
        occupied = {tuple(env.pos[j]) for j in range(2)}
        for i in range(2):
            pos = tuple(env.pos[i])
            M = _field(env, pos, "M")
            A = _field(env, pos, "A")
            res = _field(env, pos, "resource")
            sig = von_values(env, pos, "M")
            actv = von_values(env, pos, "A")
            # A neighbour already above break-even and eligible is worth stepping onto
            # if it beats the local cell. Skip a cell the other agent occupies.
            best_dir = None
            best_m = M
            for k, (dx, dy) in enumerate(VON[1:], start=1):
                nb = (pos[0] + dx, pos[1] + dy)
                if nb in occupied:
                    continue
                if actv[k] < GATE_A and sig[k] > BREAK_EVEN_M and sig[k] > best_m + 0.05:
                    best_m = sig[k]
                    best_dir = k
            if best_dir is not None and sig[best_dir] > M + 0.15:
                order = [2, 3, 5, 4]  # N S W E matching VON[1:]
                # VON[1:]= N,S,W,E -> actions MOVE_N, MOVE_S, MOVE_W, MOVE_E = 2,3,5,4
                move_for = {1: 2, 2: 3, 3: 5, 4: 4}
                out.append(move_for[best_dir])
                continue
            if A < GATE_A and M > BREAK_EVEN_M:
                out.append(REST)
                continue
            if self._stop(M):
                out.append(REST)
                continue
            if res > 0.02:
                self.built[i] += 1
                out.append(HARVEST)
                continue
            out.append(int(action_toward_resource(von_values(env, pos, "resource"))))
        return out


class ReciprocalPolicy:
    """Closed-loop role swap. Leaves home once own M clears the stopping rule, then
    walks a preassigned non-crossing lane and rests on the partner cell.

    Information: own cell M/A/resource, own position, internal phase. Partner
    coordinates are policy constants. No runtime message and no other-agent channel.
    """

    def __init__(self, m_stop: float = 0.80, dwell_cap: int = 450):
        self.kind = "reciprocal_policy"
        self.dwell = dwell_cap
        self.m_stop = float(m_stop)
        self.dwell_cap = int(dwell_cap)

    def reset(self, layout, starts):
        self.layout = layout
        self.phase = ["build", "build"]
        self.built = [0, 0]
        self.cursor = [0, 0]

    def _dest(self, i):
        lane = self.layout["lanes"][i]
        if self.phase[i] == "build":
            return self.layout["homes"][i]
        if self.cursor[i] >= len(lane):
            return lane[-1]
        return lane[self.cursor[i]]

    def actions(self, t, env):
        out = []
        for i in range(2):
            pos = tuple(env.pos[i])
            if self.phase[i] == "build":
                home = self.layout["homes"][i]
                if pos != home:
                    out.append(int(P.move_toward(pos, home)))
                    continue
                M = _field(env, pos, "M")
                surplus = RECOVERY_COEF * M - HARVEST_RATE
                done = (M >= self.m_stop and surplus * 250.0 > 8.0) or self.built[i] >= self.dwell_cap
                if not done:
                    self.built[i] += 1
                    out.append(HARVEST)
                    continue
                self.phase[i] = "swap"
                self.cursor[i] = 0
            dest = self._dest(i)
            if pos != dest:
                out.append(int(P.move_toward(pos, dest)))
                continue
            if self.cursor[i] < len(self.layout["lanes"][i]) - 1:
                self.cursor[i] += 1
                dest = self._dest(i)
                if pos != dest:
                    out.append(int(P.move_toward(pos, dest)))
                    continue
            out.append(REST)
        return out


class OracleGreedy:
    """Diagnostic upper-bound policy. Sees the full resource, M, and A maps and the
    other agent's position. Not a production observation.
    """

    def __init__(self, m_stop: float = 0.80):
        self.kind = "oracle_greedy"
        self.dwell = 0
        self.m_stop = float(m_stop)

    def reset(self, layout, starts):
        self.resting = [False, False]

    def actions(self, t, env):
        out = []
        for i in range(2):
            pos = tuple(env.pos[i])
            other = tuple(env.pos[1 - i])
            M = _field(env, pos, "M")
            A = _field(env, pos, "A")
            res = _field(env, pos, "resource")
            surplus = RECOVERY_COEF * M - HARVEST_RATE
            if A < GATE_A and M > BREAK_EVEN_M:
                out.append(REST)
                continue
            if M >= self.m_stop and surplus * 250.0 > 8.0:
                self.resting[i] = True
            if self.resting[i]:
                # Exploit the best eligible cell that is not occupied, else wait here.
                best = pos
                best_v = RECOVERY_COEF * M if (A < GATE_A and M > GATE_M) else 0.0
                for y in range(env.h):
                    for x in range(env.w):
                        cell = (x, y)
                        if cell == other:
                            continue
                        Mv = _field(env, cell, "M")
                        Av = _field(env, cell, "A")
                        if Av < GATE_A and Mv > GATE_M:
                            v = RECOVERY_COEF * Mv - 0.005 * manhattan(pos, cell)
                            if v > best_v:
                                best_v = v
                                best = cell
                if best != pos:
                    step = int(P.move_toward(pos, best))
                    if step in MOVE_DELTA:
                        dx, dy = MOVE_DELTA[step]
                        dest = (pos[0] + dx, pos[1] + dy)
                        if dest == other:
                            out.append(REST)
                            continue
                    out.append(step)
                else:
                    out.append(REST)
                continue
            if res > 0.02:
                out.append(HARVEST)
            else:
                # Step toward the richest nearby resource without entering the other agent.
                res_v = von_values(env, pos, "resource")
                step = int(action_toward_resource(res_v))
                if step in MOVE_DELTA:
                    dx, dy = MOVE_DELTA[step]
                    if (pos[0] + dx, pos[1] + dy) == other:
                        step = REST
                out.append(step)
        return out


def controller_for(kind: str, dwell: int = 0, recover_window: int = 180):
    if kind in ("local_harvest", "self_return", "reciprocal_swap", "reciprocal_two_cycle",
                "return_remote", "halo_rest", "one_site_alternate"):
        return ScheduleController(kind, dwell, recover_window)
    if kind in ("harvest_in_place", "resource_forager", "substrate_ascent", "trace_follow_rest"):
        return NaturalController(kind)
    if kind == "substrate_aware_local":
        return SubstrateAwareController()
    if kind == "reciprocal_policy":
        return ReciprocalPolicy()
    if kind == "oracle_greedy":
        return OracleGreedy()
    raise ValueError(kind)


def _empty_agent():
    return {
        "total": 0.0, "harvest": 0.0, "recovery": 0.0, "survival": 0.0,
        "degradation": 0.0, "yield": 0.0,
        "harvest_steps": 0, "deposit_steps": 0, "eligible_steps": 0,
        "ineligible_m_steps": 0, "move_steps": 0, "rest_steps": 0,
        "wait_gate_steps": 0, "idle_rest_steps": 0, "denied_steps": 0,
    }


def run_episode(spec: dict, *, store_steps: bool = True) -> dict:
    steps = int(spec["steps"])
    kind = spec["controller"]
    dwell = int(spec.get("dwell") or 0)
    recover_window = int(spec.get("recover_window") or 180)
    geometry = spec["geometry"]
    layout = layout_for(geometry)
    starts = [tuple(p) for p in spec["starts"]]
    if starts[0] == starts[1]:
        raise ValueError("identical starts are refused")

    env = P.make_env(
        "BASELINE",
        initial_resource=float(spec["initial_resource"]),
        coupling=True,
        suppress=tuple(spec.get("suppress") or ()),
        steps=steps,
        seed=int(spec["seed"]),
    )
    geo = apply_geometry(env, geometry)
    env.pos = [tuple(starts[0]), tuple(starts[1])]
    ctrl = controller_for(kind, dwell, recover_window)
    ctrl.reset(layout, starts)

    sites = []
    for key in ("homes", "sides", "halo_homes", "halo_rest", "one_site_sides"):
        for p in layout[key]:
            if p not in sites:
                sites.append(p)
    sites.append(layout["center"])
    site_M = {p: [] for p in sites}
    site_A = {p: [] for p in sites}

    agg = [_empty_agent(), _empty_agent()]
    max_resid = 0.0
    same_cell = 0
    adjacent_steps = 0
    actions = [[], []]
    positions = [[], []]
    denied_runs = [[], []]
    run_den = [0, 0]
    deadlock_intervals = []
    both_frozen = 0
    frozen_run = 0
    frozen_start = None
    prev_pos = [None, None]
    m_here_max = [0.0, 0.0]
    m_while_eligible = [[], []]
    harvest_cells = [defaultdict(int), defaultdict(int)]
    occupy_cells = [defaultdict(int), defaultdict(int)]
    partner = [layout["homes"][1], layout["homes"][0]]
    on_partner = [0, 0]
    eligible_on_partner = [0, 0]
    recovery_on_partner = [0.0, 0.0]
    m_on_partner = [[], []]
    step_log = [] if store_steps else None

    for t in range(steps):
        pre = [tuple(env.pos[0]), tuple(env.pos[1])]
        acts = [int(a) for a in ctrl.actions(t, env)]
        proposed, actual, denied = resolve_moves(pre, acts, env.w, env.h)
        env.step(acts)
        recs = env.last_records
        for i in range(2):
            if tuple(env.pos[i]) != actual[i]:
                raise RuntimeError(f"movement replica mismatch at t={t} agent={i}")
            rec = recs[i]
            pred = rec["survival"] + rec["harvest"] + rec["degradation"] + rec["recovery"]
            max_resid = max(max_resid, abs(pred - rec["total"]))
            a = agg[i]
            a["total"] += rec["total"]
            a["harvest"] += rec["harvest"]
            a["recovery"] += rec["recovery"]
            a["survival"] += rec["survival"]
            a["degradation"] += rec["degradation"]
            a["yield"] += rec["yield"]
            if acts[i] == HARVEST:
                a["deposit_steps"] += 1
                harvest_cells[i][tuple(env.pos[i])] += 1
            if rec["harvest"] > 0.0:
                a["harvest_steps"] += 1
            elig = bool(rec["recovery_eligible"])
            if elig:
                a["eligible_steps"] += 1
                m_while_eligible[i].append(rec["M_here"])
            elif rec["M_here"] > GATE_M:
                a["ineligible_m_steps"] += 1
                if acts[i] == REST:
                    a["wait_gate_steps"] += 1
            if acts[i] in MOVE_DELTA:
                a["move_steps"] += 1
            elif acts[i] == REST:
                a["rest_steps"] += 1
                if rec["M_here"] <= GATE_M:
                    a["idle_rest_steps"] += 1
            if denied[i]:
                a["denied_steps"] += 1
                if run_den[i] == 0:
                    denied_runs[i].append([t, t])
                else:
                    denied_runs[i][-1][1] = t
                run_den[i] += 1
            else:
                run_den[i] = 0
            m_here_max[i] = max(m_here_max[i], float(rec["M_here"]))
            cell = (int(rec["x"]), int(rec["y"]))
            occupy_cells[i][cell] += 1
            if cell == partner[i]:
                on_partner[i] += 1
                m_on_partner[i].append(float(rec["M_here"]))
                if elig:
                    eligible_on_partner[i] += 1
                    recovery_on_partner[i] += float(rec["recovery"])
            actions[i].append(acts[i])
            positions[i].append(cell)
        if env.pos[0] == env.pos[1]:
            same_cell += 1
        if chebyshev(env.pos[0], env.pos[1]) <= 1:
            adjacent_steps += 1
        frozen = (tuple(env.pos[0]) == prev_pos[0] and tuple(env.pos[1]) == prev_pos[1]
                  and (denied[0] or denied[1]))
        if frozen:
            if frozen_run == 0:
                frozen_start = t
            frozen_run += 1
        else:
            if frozen_run >= 30:
                deadlock_intervals.append([frozen_start, t - 1])
            frozen_run = 0
        both_frozen = frozen_run
        prev_pos = [tuple(env.pos[0]), tuple(env.pos[1])]
        for p in sites:
            site_M[p].append(float(env.grid.states[p].memory))
            site_A[p].append(float(env.grid.states[p].activation))
        if step_log is not None and (t % int(spec.get("step_stride") or 1) == 0):
            step_log.append({
                "t": t,
                "pos": [list(positions[0][-1]), list(positions[1][-1])],
                "act": [acts[0], acts[1]],
                "denied": [bool(denied[0]), bool(denied[1])],
                "total": [recs[0]["total"], recs[1]["total"]],
                "harvest": [recs[0]["harvest"], recs[1]["harvest"]],
                "recovery": [recs[0]["recovery"], recs[1]["recovery"]],
                "M": [recs[0]["M_here"], recs[1]["M_here"]],
                "A": [recs[0]["A_here"], recs[1]["A_here"]],
                "elig": [bool(recs[0]["recovery_eligible"]), bool(recs[1]["recovery_eligible"])],
                "res": [recs[0]["res_here"], recs[1]["res_here"]],
            })

    if frozen_run >= 30:
        deadlock_intervals.append([frozen_start, steps - 1])

    def _pack_sites(series):
        out = {}
        for p, vals in series.items():
            out[f"{p[0]},{p[1]}"] = {
                "max": float(max(vals) if vals else 0.0),
                "final": float(vals[-1] if vals else 0.0),
                "at_dwell": float(vals[min(dwell, len(vals) - 1)] if vals else 0.0),
            }
        return out

    shared_harvest_cells = set(harvest_cells[0]) & set(harvest_cells[1])
    sequential_cells = set(occupy_cells[0]) & set(occupy_cells[1])

    return {
        "id": spec["id"],
        "controller": kind,
        "kind_class": spec.get("kind_class"),
        "geometry": geometry,
        "initial_resource": float(spec["initial_resource"]),
        "seed": int(spec["seed"]),
        "steps": steps,
        "dwell": dwell,
        "recover_window": recover_window,
        "suppress": list(spec.get("suppress") or ()),
        "starts": [list(p) for p in starts],
        "homes": [list(p) for p in layout["homes"]],
        "support_size": len(geo["support"]),
        "agents": agg,
        "m_here_max": m_here_max,
        "m_eligible_mean": [
            float(np.mean(v)) if v else None for v in m_while_eligible
        ],
        "on_partner_steps": on_partner,
        "eligible_on_partner": eligible_on_partner,
        "recovery_on_partner": recovery_on_partner,
        "m_on_partner_max": [float(max(v)) if v else None for v in m_on_partner],
        "m_on_partner_mean": [float(np.mean(v)) if v else None for v in m_on_partner],
        "same_cell_steps": same_cell,
        "adjacent_steps": adjacent_steps,
        "shared_harvest_cells": len(shared_harvest_cells),
        "sequential_cooccupied_cells": len(sequential_cells),
        "deadlock": bool(deadlock_intervals),
        "deadlock_intervals": deadlock_intervals,
        "denied_steps": [agg[0]["denied_steps"], agg[1]["denied_steps"]],
        "reward_max_residual": float(max_resid),
        "final_pos": [list(positions[0][-1]), list(positions[1][-1])],
        "site_M": _pack_sites(site_M),
        "site_A_final": {f"{p[0]},{p[1]}": float(site_A[p][-1]) for p in sites},
        "site_M_series": {
            f"{p[0]},{p[1]}": [float(v) for v in site_M[p]]
            for p in sites
            if p in set(layout["homes"]) or p == layout["center"] or p in set(layout["halo_rest"])
        },
        "actions": actions,
        "steps_log": step_log,
        "error": None,
    }


def gains_against(local_agents, agents):
    g = []
    for i in range(2):
        g.append(float(agents[i]["total"] - local_agents[i]["total"]))
    return g


def slim(ep: dict) -> dict:
    """Drop bulky arrays before the aggregate summary."""
    out = dict(ep)
    out.pop("actions", None)
    out.pop("steps_log", None)
    out.pop("site_M_series", None)
    return out
