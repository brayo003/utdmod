"""
Phase 12C Stage 2 harness.

Reads the frozen SCE environment through p12_common. Does not modify substrate
equations, reward coefficients, or the movement rule. New outputs stay in this
directory.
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
_P13 = os.path.join(_MA, "comparative_stigmergy", "phase13a_slow_memory_functional_advantage")
for _p in (_P12, _P12A, _P13, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p12_common as P  # noqa: E402
from faithful_marl_env import (  # noqa: E402
    HARVEST, REST, MOVE_E, MOVE_W, MOVE_DELTA,
)
from p12a_common import action_toward_resource, action_toward_signal  # noqa: E402
import phase13a_common as P13C  # noqa: E402
import phase13a_policies as P13  # noqa: E402

CENTER = (16, 16)
WEST_HOLD = (10, 16)
WEST_FLANK = (15, 16)
EAST_FLANK = (17, 16)
SOUTH_FLANK = (16, 17)
GATE_A = 0.01
GATE_M = 0.1
BREAK_EVEN_M = 1.0 / 3.0
HARVEST_RATE = 0.1
RECOVERY_COEF = 0.3
FOREVER = 10 ** 9
VON = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))  # centre, N, S, W, E


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def chebyshev(a, b) -> int:
    return max(abs(int(a[0]) - int(b[0])), abs(int(a[1]) - int(b[1])))


def manhattan(a, b) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))


def resolve_moves(positions, actions, w, h):
    """Replica of the frozen contested-destination rule, used only to audit env.pos."""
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
    for i, p in enumerate(proposed):
        actual.append(p if counts[p] == 1 else (int(positions[i][0]), int(positions[i][1])))
    denied = [proposed[i] != actual[i] for i in range(len(actions))]
    return proposed, actual, denied


def apply_geometry(env, name: str) -> dict:
    """Initial resource layout. Regeneration law is left untouched."""
    h, w = env.h, env.w
    R = float(env.initial_resource)
    env.resource[:, :] = 0.0
    cells = []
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
        cells = [CENTER]
    else:
        raise ValueError(name)
    return {"name": name, "initial_resource": R, "support": cells,
            "support_set": set(cells)}


def default_starts(geometry: str):
    if geometry == "scarce_patch":
        return [(10, 16), (22, 16)]
    if geometry in ("uniform", "center_patch", "two_patches", "wide_patch", "bottleneck"):
        return [(8, 16), (24, 16)]
    raise ValueError(geometry)


def schedule_starts():
    """North and south of center, off each other's exit lanes once the builder leaves west."""
    return [(16, 8), (16, 24)]


def predeclared_sites(geometry: str):
    sites = {CENTER, WEST_FLANK, EAST_FLANK, SOUTH_FLANK, (16, 15), WEST_HOLD}
    if geometry == "center_patch":
        sites.update((x, y) for y in range(14, 19) for x in range(14, 19))
    elif geometry == "scarce_patch":
        sites.update((x, y) for y in range(15, 18) for x in range(15, 18))
    elif geometry == "wide_patch":
        sites.update((x, y) for y in range(13, 20) for x in range(13, 20))
    elif geometry == "two_patches":
        sites.update((x, y) for y in range(8, 12) for x in range(6, 10))
        sites.update((x, y) for y in range(20, 24) for x in range(22, 26))
    elif geometry == "bottleneck":
        pass
    elif geometry == "uniform":
        pass
    else:
        raise ValueError(geometry)
    return sorted(sites)


def _field_at(env, pos, attr: str) -> float:
    x, y = int(pos[0]), int(pos[1])
    if not (0 <= x < env.w and 0 <= y < env.h):
        return -1.0
    if attr == "resource":
        return float(env.resource[y, x])
    st = env.grid.states[(x, y)]
    return float(st.memory if attr == "M" else st.activation)


def von_values(env, pos, attr: str):
    x, y = pos
    return [_field_at(env, (x + dx, y + dy), attr) for dx, dy in VON]


def make_schedule(phases):
    state = {"i": 0, "used": 0}

    def fn(t, pos, env):
        while state["i"] < len(phases):
            ph = phases[state["i"]]
            if tuple(pos) != tuple(ph["cell"]):
                return P.move_toward(pos, ph["cell"])
            if ph["type"] == "goto":
                state["i"] += 1
                state["used"] = 0
                continue
            if state["used"] < int(ph["steps"]):
                state["used"] += 1
                return int(ph["action"])
            state["i"] += 1
            state["used"] = 0
        return REST

    return fn


def _act(cell, action, steps):
    return {"type": "act", "cell": tuple(cell), "action": int(action), "steps": int(steps)}


def _goto(cell):
    return {"type": "goto", "cell": tuple(cell)}


def build_phases(kind: str, dwell: int, starts, support):
    a0, a1 = tuple(starts[0]), tuple(starts[1])
    if kind in ("sequential_recovery", "sequential_both_deposit"):
        travel = manhattan(a0, CENTER)
        exit_n = manhattan(CENTER, WEST_HOLD)
        wait = travel + int(dwell) + exit_n
        if kind == "sequential_recovery":
            receiver = [_act(a1, REST, wait), _goto(CENTER), _act(CENTER, REST, FOREVER)]
        else:
            receiver = [_act(a1, REST, wait), _goto(CENTER), _act(CENTER, HARVEST, dwell),
                        _act(CENTER, REST, FOREVER)]
        return (
            [_goto(CENTER), _act(CENTER, HARVEST, dwell), _goto(WEST_HOLD), _act(WEST_HOLD, REST, FOREVER)],
            receiver,
        )
    if kind == "adjacent_joint":
        travel = manhattan(a0, CENTER)
        wait = travel + int(dwell) + 1
        return (
            [_goto(CENTER), _act(CENTER, HARVEST, dwell), _goto(WEST_FLANK), _act(WEST_FLANK, REST, FOREVER)],
            [_act(a1, REST, wait), _goto(CENTER), _act(CENTER, HARVEST, dwell),
             _goto(EAST_FLANK), _act(EAST_FLANK, REST, FOREVER)],
        )
    if kind == "adjacent_single_builder":
        return (
            [_goto(CENTER), _act(CENTER, HARVEST, dwell), _goto(WEST_FLANK), _act(WEST_FLANK, REST, FOREVER)],
            [_goto(SOUTH_FLANK), _act(SOUTH_FLANK, REST, FOREVER)],
        )
    if kind == "corridor_deadlock":
        return (
            [_goto(CENTER), _act(CENTER, HARVEST, FOREVER)],
            [_goto(CENTER), _act(CENTER, HARVEST, FOREVER)],
        )
    if kind == "local_split":
        t0 = _nearest(a0, support, avoid=None)
        t1 = _nearest(a1, support, avoid=t0)
        if t0 is None:
            return ([_act(a0, HARVEST, FOREVER)], [_act(a1, HARVEST, FOREVER)])
        if t1 is None:
            return ([_goto(t0), _act(t0, HARVEST, FOREVER)], [_act(a1, HARVEST, FOREVER)])
        return (
            [_goto(t0), _act(t0, HARVEST, FOREVER)],
            [_goto(t1), _act(t1, HARVEST, FOREVER)],
        )
    if kind == "local_monopoly":
        return (
            [_goto(CENTER), _act(CENTER, HARVEST, FOREVER)],
            [_act(a1, REST, FOREVER)],
        )
    raise ValueError(kind)


def _nearest(start, support, avoid):
    best = None
    best_key = None
    for c in support:
        if avoid is not None and tuple(c) == tuple(avoid):
            continue
        key = (manhattan(start, c), c[0], c[1])
        if best_key is None or key < best_key:
            best_key = key
            best = tuple(c)
    return best


class PolicyBundle:
    def __init__(self, spec, support):
        self.spec = spec
        self.kind = spec["controller"]
        self.counts = [defaultdict(int), defaultdict(int)]
        self.fns = self._build(support)

    def _build(self, support):
        kind = self.kind
        if kind in ("sequential_recovery", "sequential_both_deposit", "adjacent_joint",
                    "adjacent_single_builder", "corridor_deadlock", "local_split", "local_monopoly"):
            pa, pb = build_phases(kind, int(self.spec.get("dwell") or 0), self.spec["starts"], support)
            return [make_schedule(pa), make_schedule(pb)]
        if kind == "diagnostic_seek_shared":
            return [self._seek(0), self._seek(1)]
        if kind in ("P2_depletion_aware", "P4_memory_revisitation"):
            return [self._p13(0), self._p13(1)]
        if kind in ("harvest_in_place", "resource_forager", "substrate_ascent", "trace_follow_rest"):
            return [self._p12a(0), self._p12a(1)]
        raise ValueError(kind)

    def _p12a(self, i):
        name = self.kind

        def fn(t, pos, env):
            res = von_values(env, pos, "resource")
            sig = von_values(env, pos, "M")
            if name == "harvest_in_place":
                return HARVEST
            if name == "resource_forager":
                return int(action_toward_resource(res))
            if name == "substrate_ascent":
                if sig[0] > max(sig[1:]) and res[0] > 0:
                    return HARVEST
                return int(action_toward_signal(sig, sig[0]))
            if name == "trace_follow_rest":
                if t < 200:
                    return HARVEST
                if sig[0] > max(sig[1:]) + 1e-12:
                    return REST
                return int(action_toward_signal(sig, sig[0]))
            raise ValueError(name)

        return fn

    def _observe_p13(self, i, pos, env, clock, last_visit):
        x, y = int(pos[0]), int(pos[1])
        parts = []
        cap = float(env.initial_resource) if env.initial_resource else 1.0
        for dx, dy in P13C.WINDOW_OFFSETS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < env.w and 0 <= ny < env.h:
                parts.append(float(np.clip(env.resource[ny, nx] / cap, 0.0, 1.0)))
            else:
                parts.append(0.0)
        sat = float(P13C.TRACE_SAT["C"])
        for dx, dy in P13C.WINDOW_OFFSETS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < env.w and 0 <= ny < env.h:
                parts.append(float(np.clip(env.grid.states[(nx, ny)].memory / sat, 0.0, 1.0)))
            else:
                parts.append(0.0)
        for dx, dy in P13C.WINDOW_OFFSETS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < env.w and 0 <= ny < env.h:
                age = max(0.0, float(clock - last_visit[i, ny, nx]))
                parts.append(min(age, P13C.AGE_CAP) / P13C.AGE_CAP)
            else:
                parts.append(1.0)
        parts.append(1.0)
        parts.append(x / max(1, env.w - 1))
        parts.append(y / max(1, env.h - 1))
        parts.append(min(1.0, clock / max(1, P13C.HORIZON - 1)))
        return np.asarray(parts, dtype=np.float32)

    def _p13(self, i):
        name = self.kind
        holder = {}

        def fn(t, pos, env):
            st = holder["state"]
            obs = self._observe_p13(i, pos, env, st["clock"], st["last_visit"])
            if name == "P2_depletion_aware":
                return int(P13.p2_depletion_aware(obs))
            return int(P13.p4_memory_revisitation(obs))

        fn.holder = holder
        return fn

    def _seek(self, i):
        def fn(t, pos, env):
            other = 1 - i
            best, best_n = None, 0
            for cell, n in self.counts[other].items():
                if n > best_n:
                    best, best_n = cell, n
            if best is None or best_n < 5:
                return int(action_toward_resource(von_values(env, pos, "resource")))
            if tuple(pos) == tuple(best):
                return HARVEST
            step = int(P.move_toward(pos, best))
            if step in MOVE_DELTA:
                dx, dy = MOVE_DELTA[step]
                dest = (int(pos[0]) + dx, int(pos[1]) + dy)
                other_pos = tuple(env.pos[other])
                if dest == other_pos:
                    side = (-1, 0) if i == 0 else (1, 0)
                    return MOVE_W if side[0] < 0 else MOVE_E
            return step

        return fn

    def attach_p13_state(self, env, starts):
        last = np.full((2, env.h, env.w), -int(P13C.HORIZON), dtype=np.int32)
        for i, (x, y) in enumerate(starts):
            last[i, int(y), int(x)] = 0
        state = {"clock": 0, "last_visit": last}
        for fn in self.fns:
            if hasattr(fn, "holder"):
                fn.holder["state"] = state
        return state

    def note_harvest(self, i, cell):
        self.counts[i][tuple(cell)] += 1


def run_validation(steps: int = 40) -> dict:
    """Reward identity and movement-rule checks. Aborts the caller on failure."""
    env = P.make_env("BASELINE", initial_resource=100.0, coupling=True, steps=steps, seed=0)
    env.pos = [(4, 4), (8, 8)]
    seq = [HARVEST, REST, 4, 5, REST, HARVEST, 2]  # E, W, N
    max_resid = 0.0
    n = 0
    ident_ok = True
    for t in range(steps):
        actions = [seq[t % len(seq)], seq[(t + 3) % len(seq)]]
        pre = [tuple(env.pos[0]), tuple(env.pos[1])]
        proposed, actual, _ = resolve_moves(pre, actions, env.w, env.h)
        env.step(actions)
        for i in range(2):
            if tuple(env.pos[i]) != actual[i]:
                ident_ok = False
            rec = env.last_records[i]
            pred = rec["survival"] + rec["harvest"] + rec["degradation"] + rec["recovery"]
            resid = abs(pred - rec["total"])
            max_resid = max(max_resid, resid)
            elig = (rec["A_here"] < GATE_A) and (rec["M_here"] > GATE_M)
            if elig != bool(rec["recovery_eligible"]):
                ident_ok = False
            expect_rec = (RECOVERY_COEF * rec["M_here"]) if elig else 0.0
            if abs(rec["recovery"] - expect_rec) > 1e-9:
                ident_ok = False
            if actions[i] == HARVEST:
                if abs(rec["harvest"] - rec["yield"]) > 1e-9:
                    ident_ok = False
            elif abs(rec["harvest"]) > 1e-12:
                ident_ok = False
            if abs(rec["survival"] - 0.01) > 1e-12:
                ident_ok = False
            n += 1
        if env.pos[0] == env.pos[1]:
            ident_ok = False

    # Contested destination: both step toward the same neighbour of agent 0.
    env.pos = [(10, 10), (12, 10)]
    # Agent 0 moves east to (11, 10); agent 1 moves west to (11, 10).
    actions = [4, 5]
    pre = [tuple(env.pos[0]), tuple(env.pos[1])]
    proposed, actual, denied = resolve_moves(pre, actions, env.w, env.h)
    env.step(actions)
    contest_ok = (tuple(env.pos[0]) == pre[0] and tuple(env.pos[1]) == pre[1]
                  and denied[0] and denied[1] and proposed[0] == proposed[1] == (11, 10))

    # Distinct starts cannot be joined in one step.
    env.pos = [(3, 3), (5, 3)]
    env.step([4, REST])  # agent 0 east toward (4,3); agent 1 stays, so (4,3) is free
    join_blocked = True
    env.pos = [(3, 3), (4, 3)]
    env.step([4, REST])  # agent 0 proposes agent 1's cell; must be denied
    if tuple(env.pos[0]) == (4, 3) or tuple(env.pos[0]) == tuple(env.pos[1]):
        join_blocked = False

    out = {
        "records_checked": n,
        "reward_identity_ok": bool(ident_ok and max_resid < 1e-9),
        "max_reward_residual": float(max_resid),
        "contested_destination_ok": bool(contest_ok),
        "join_from_distinct_cell_blocked": bool(join_blocked),
        "constants": {
            "harvest_full_yield": HARVEST_RATE,
            "recovery_coef": RECOVERY_COEF,
            "gate_A": GATE_A,
            "gate_M": GATE_M,
            "break_even_M": BREAK_EVEN_M,
        },
    }
    out["ok"] = bool(out["reward_identity_ok"] and out["contested_destination_ok"]
                     and out["join_from_distinct_cell_blocked"])
    return out


def run_episode(spec: dict) -> dict:
    spec = dict(spec)
    spec["starts"] = [tuple(p) for p in spec["starts"]]
    steps = int(spec["steps"])
    env = P.make_env(
        "BASELINE",
        initial_resource=float(spec["initial_resource"]),
        coupling=True,
        suppress=tuple(spec.get("suppress") or ()),
        steps=steps,
        seed=int(spec["seed"]),
    )
    geo = apply_geometry(env, spec["geometry"])
    starts = list(spec["starts"])
    if spec["geometry"] != "uniform":
        spec["region_cells"] = list(geo["support"])
    if starts[0] == starts[1]:
        raise RuntimeError("refusing same-cell start in a Stage 2 primary episode")
    env.pos = [starts[0], starts[1]]
    support0 = list(geo["support"])
    outside = []
    if spec["geometry"] != "uniform":
        outside = [(x, y) for y in range(env.h) for x in range(env.w)
                   if (x, y) not in geo["support_set"]]
    bundle = PolicyBundle(spec, support0 if spec["geometry"] != "uniform" else [starts[0], starts[1]])
    p13_state = bundle.attach_p13_state(env, starts)
    sites = predeclared_sites(spec["geometry"])
    site_index = {c: k for k, c in enumerate(sites)}

    T = steps
    actions = np.zeros((T, 2), dtype=np.int16)
    pos = np.zeros((T, 2, 2), dtype=np.int16)
    proposed_a = np.zeros((T, 2, 2), dtype=np.int16)
    denied_a = np.zeros((T, 2), dtype=np.bool_)
    harvest = np.zeros((T, 2), dtype=np.float64)
    recovery = np.zeros((T, 2), dtype=np.float64)
    total = np.zeros((T, 2), dtype=np.float64)
    survival = np.zeros((T, 2), dtype=np.float64)
    degradation = np.zeros((T, 2), dtype=np.float64)
    yield_a = np.zeros((T, 2), dtype=np.float64)
    eligible = np.zeros((T, 2), dtype=np.bool_)
    M_here = np.zeros((T, 2), dtype=np.float64)
    A_here = np.zeros((T, 2), dtype=np.float64)
    res_here = np.zeros((T, 2), dtype=np.float64)
    site_M = np.zeros((T, len(sites)), dtype=np.float64)
    site_A = np.zeros((T, len(sites)), dtype=np.float64)

    max_resid = 0.0
    movement_ok = True
    for t in range(T):
        pre = [tuple(env.pos[0]), tuple(env.pos[1])]
        a0 = int(bundle.fns[0](t, pre[0], env))
        a1 = int(bundle.fns[1](t, pre[1], env))
        acts = [a0, a1]
        proposed, actual, denied = resolve_moves(pre, acts, env.w, env.h)
        env.step(acts)
        for i in range(2):
            if tuple(env.pos[i]) != actual[i]:
                movement_ok = False
            rec = env.last_records[i]
            pred = rec["survival"] + rec["harvest"] + rec["degradation"] + rec["recovery"]
            max_resid = max(max_resid, abs(pred - rec["total"]))
            actions[t, i] = acts[i]
            pos[t, i, 0] = rec["x"]
            pos[t, i, 1] = rec["y"]
            proposed_a[t, i, 0] = proposed[i][0]
            proposed_a[t, i, 1] = proposed[i][1]
            denied_a[t, i] = denied[i]
            harvest[t, i] = rec["harvest"]
            recovery[t, i] = rec["recovery"]
            total[t, i] = rec["total"]
            survival[t, i] = rec["survival"]
            degradation[t, i] = rec["degradation"]
            yield_a[t, i] = rec["yield"]
            eligible[t, i] = bool(rec["recovery_eligible"])
            M_here[t, i] = rec["M_here"]
            A_here[t, i] = rec["A_here"]
            res_here[t, i] = rec["res_here"]
            if acts[i] == HARVEST:
                bundle.note_harvest(i, (rec["x"], rec["y"]))
        for c, k in site_index.items():
            st = env.grid.states[c]
            site_M[t, k] = float(st.memory)
            site_A[t, k] = float(st.activation)
        if p13_state is not None:
            p13_state["clock"] = t + 1
            for i in range(2):
                p13_state["last_visit"][i, int(env.pos[i][1]), int(env.pos[i][0])] = t + 1

    patch_min = None
    outside_mean = None
    if spec["geometry"] != "uniform" and support0:
        vals = [float(env.resource[y, x]) for x, y in support0]
        patch_min = float(min(vals)) if vals else None
    if outside:
        # sample a fixed stride so the mean is defined without storing the map
        acc = 0.0
        n = 0
        for i, (x, y) in enumerate(outside):
            if i % 17 == 0:
                acc += float(env.resource[y, x])
                n += 1
        outside_mean = float(acc / n) if n else None

    arrays = {
        "actions": actions, "pos": pos, "proposed": proposed_a, "denied": denied_a,
        "harvest": harvest, "recovery": recovery, "total": total, "survival": survival,
        "degradation": degradation, "yield": yield_a, "eligible": eligible,
        "M_here": M_here, "A_here": A_here, "res_here": res_here,
        "site_M": site_M, "site_A": site_A,
    }
    summary = summarize_episode(spec, arrays, sites, movement_ok, max_resid,
                                patch_min, outside_mean)
    summary["final_M_center"] = float(env.grid.states[CENTER].memory)
    summary["final_A_center"] = float(env.grid.states[CENTER].activation)
    return {"summary": summary, "arrays": arrays, "sites": sites}


def _runs(times):
    if not times:
        return []
    runs = []
    s = prev = times[0]
    for t in times[1:]:
        if t == prev + 1:
            prev = t
            continue
        runs.append((s, prev))
        s = prev = t
    runs.append((s, prev))
    return runs


def _cell_stats(times0, times1, pos, actions, M_here, eligible):
    merged = sorted(set(times0) | set(times1))
    runs = _runs(merged)
    longest = max((b - a + 1) for a, b in runs) if runs else 0
    gaps = []
    for (a0, b0), (a1, _b1) in zip(runs, runs[1:]):
        gaps.append(int(a1 - b0 - 1))
    visits = []
    for agent, times in ((0, times0), (1, times1)):
        for a, b in _runs(times):
            visits.append({
                "agent": agent, "start": int(a), "end": int(b), "length": int(b - a + 1),
                "M_end": float(M_here[b, agent]),
            })
    m_second = None
    if times0 and times1:
        second = 1 if times0[0] <= times1[0] else 0
        first_t = (times1 if second == 1 else times0)[0]
        m_second = float(M_here[first_t, second])
    rec_m = []
    for agent, times in ((0, times0), (1, times1)):
        tset = set(times)
        # recovery on this cell: agent is here, eligible, and this cell was deposited
        # position match is implied by harvest times only during harvest. Scan occupancy.
    # occupancy scan is done by the caller via pos; here we only have harvest times.
    # M during recovery is filled by the caller.
    return {
        "dep0": int(len(times0)),
        "dep1": int(len(times1)),
        "combined": int(len(merged)),
        "longest_consecutive": int(longest),
        "n_visits": int(len(visits)),
        "visits": visits,
        "inter_visit_gaps": gaps,
        "mean_gap": (float(sum(gaps) / len(gaps)) if gaps else None),
        "M_at_second_arrival": m_second,
        "M_end_of_visits": [v["M_end"] for v in visits],
    }


def summarize_episode(spec, arrays, sites, movement_ok, max_resid, patch_min, outside_mean) -> dict:
    actions = arrays["actions"]
    pos = arrays["pos"]
    denied = arrays["denied"]
    T = actions.shape[0]
    dep = [defaultdict(list), defaultdict(list)]
    solitary = defaultdict(int)
    for t in range(T):
        for i in range(2):
            if int(actions[t, i]) == HARVEST:
                cell = (int(pos[t, i, 0]), int(pos[t, i, 1]))
                dep[i][cell].append(t)
                solitary[cell] += 1

    joint = []
    max_combined = 0
    max_consec = 0
    max_m_shared = None
    for cell in set(dep[0]) & set(dep[1]):
        st = _cell_stats(dep[0][cell], dep[1][cell], pos, actions, arrays["M_here"], arrays["eligible"])
        rec_m = []
        for t in range(T):
            for i in range(2):
                if (int(pos[t, i, 0]), int(pos[t, i, 1])) == cell and bool(arrays["eligible"][t, i]):
                    rec_m.append(float(arrays["M_here"][t, i]))
        st["cell"] = [int(cell[0]), int(cell[1])]
        st["M_during_recovery_max"] = (float(max(rec_m)) if rec_m else None)
        st["M_during_recovery_mean"] = (float(sum(rec_m) / len(rec_m)) if rec_m else None)
        st["eligible_steps_on_cell"] = int(len(rec_m))
        st["recovery_on_cell"] = 0.0
        for t in range(T):
            for i in range(2):
                if (int(pos[t, i, 0]), int(pos[t, i, 1])) == cell:
                    st["recovery_on_cell"] += float(arrays["recovery"][t, i])
        joint.append(st)
        max_combined = max(max_combined, st["combined"])
        max_consec = max(max_consec, st["longest_consecutive"])
        mend = max(st["M_end_of_visits"]) if st["M_end_of_visits"] else 0.0
        if max_m_shared is None or mend > max_m_shared:
            max_m_shared = float(mend)
    joint.sort(key=lambda s: (-s["combined"], -s["longest_consecutive"]))

    max_solitary = max(solitary.values()) if solitary else 0
    # consecutive solitary
    max_solitary_run = 0
    for i in range(2):
        for times in dep[i].values():
            for a, b in _runs(times):
                max_solitary_run = max(max_solitary_run, b - a + 1)

    same = 0
    cheb = np.zeros(T, dtype=np.int16)
    for t in range(T):
        c = chebyshev(pos[t, 0], pos[t, 1])
        cheb[t] = c
        if c == 0:
            same += 1

    # deadlock: both denied and positions unchanged for >= 20 steps
    stuck = 0
    deadlock_steps = 0
    deadlock_intervals = []
    run_s = None
    for t in range(T):
        frozen = bool(denied[t, 0] and denied[t, 1])
        if t > 0:
            frozen = frozen and bool(np.array_equal(pos[t], pos[t - 1]))
        if frozen:
            if stuck == 0:
                run_s = t
            stuck += 1
        else:
            if stuck >= 20:
                deadlock_steps += stuck
                deadlock_intervals.append([int(run_s), int(t - 1)])
            stuck = 0
    if stuck >= 20:
        deadlock_steps += stuck
        deadlock_intervals.append([int(run_s), int(T - 1)])

    support = spec.get("_support")
    # distance to region uses geometry support passed via spec if present
    region = spec.get("region_cells")

    def dist_region(t, i):
        if not region:
            return 0
        p = (int(pos[t, i, 0]), int(pos[t, i, 1]))
        return min(chebyshev(p, c) for c in region)

    mean_dist = [0.0, 0.0]
    final_dist = [0, 0]
    if region:
        # region may be large for uniform; cap by using a bounding sample of the support
        # stored as the full list only when small. For uniform, distance is 0 by definition.
        if spec["geometry"] == "uniform":
            mean_dist = [0.0, 0.0]
            final_dist = [0, 0]
        else:
            for i in range(2):
                acc = 0
                for t in range(T):
                    acc += dist_region(t, i)
                mean_dist[i] = float(acc / T)
                final_dist[i] = int(dist_region(T - 1, i))

    agents = []
    for i in range(2):
        move_steps = int(np.isin(actions[:, i], list(MOVE_DELTA.keys())).sum())
        rest_steps = int((actions[:, i] == REST).sum())
        harvest_steps = int((actions[:, i] == HARVEST).sum())
        inelig = int(((arrays["M_here"][:, i] > GATE_M) & ~arrays["eligible"][:, i]).sum())
        agents.append({
            "harvest": float(arrays["harvest"][:, i].sum()),
            "recovery": float(arrays["recovery"][:, i].sum()),
            "survival": float(arrays["survival"][:, i].sum()),
            "degradation": float(arrays["degradation"][:, i].sum()),
            "total": float(arrays["total"][:, i].sum()),
            "yield": float(arrays["yield"][:, i].sum()),
            "harvest_steps": harvest_steps,
            "deposit_steps": int(len([1 for c in dep[i] for _ in dep[i][c]])),
            "rest_steps": rest_steps,
            "move_steps": move_steps,
            "eligible_steps": int(arrays["eligible"][:, i].sum()),
            "ineligible_m_steps": inelig,
            "unique_cells_harvested": int(len(dep[i])),
        })

    # center bookkeeping
    center_dep = [len(dep[0].get(CENTER, [])), len(dep[1].get(CENTER, []))]
    last_center_harvest = None
    for i in range(2):
        if dep[i].get(CENTER):
            last = dep[i][CENTER][-1]
            last_center_harvest = last if last_center_harvest is None else max(last_center_harvest, last)
    gate_latency = None
    if last_center_harvest is not None:
        flanks = {WEST_FLANK, EAST_FLANK, SOUTH_FLANK, (16, 15)}
        for t in range(last_center_harvest + 1, T):
            for i in range(2):
                cell = (int(pos[t, i, 0]), int(pos[t, i, 1]))
                if cell == CENTER or cell in flanks:
                    if bool(arrays["eligible"][t, i]):
                        gate_latency = int(t - last_center_harvest)
                        break
            if gate_latency is not None:
                break

    site_M = arrays["site_M"]
    cidx = sites.index(CENTER) if CENTER in sites else None
    m_center_max = float(site_M[:, cidx].max()) if cidx is not None else None
    m_center_final = float(site_M[-1, cidx]) if cidx is not None else None

    # adjacent recovery relative to CENTER and to the best joint cell
    def adjacent_block(source):
        if source is None:
            return None
        src = tuple(source)
        k = sites.index(src) if src in sites else None
        out_agents = []
        for i in range(2):
            adj_rest = 0
            adj_rec = 0.0
            adj_elig = 0
            m_rec = []
            for t in range(T):
                cell = (int(pos[t, i, 0]), int(pos[t, i, 1]))
                if chebyshev(cell, src) == 1:
                    if int(actions[t, i]) == REST:
                        adj_rest += 1
                    if bool(arrays["eligible"][t, i]):
                        adj_elig += 1
                        m_rec.append(float(arrays["M_here"][t, i]))
                    adj_rec += float(arrays["recovery"][t, i])
            out_agents.append({
                "rest_steps_adjacent": int(adj_rest),
                "recovery_while_adjacent": float(adj_rec),
                "eligible_steps_adjacent": int(adj_elig),
                "M_at_receiver_during_recovery_max": (float(max(m_rec)) if m_rec else None),
                "M_at_receiver_during_recovery_mean": (float(sum(m_rec) / len(m_rec)) if m_rec else None),
            })
        return {
            "source": [int(src[0]), int(src[1])],
            "M_source_max": (float(site_M[:, k].max()) if k is not None else None),
            "M_source_final": (float(site_M[-1, k]) if k is not None else None),
            "A_source_final": (float(arrays["site_A"][-1, k]) if k is not None else None),
            "agents": out_agents,
        }

    best_joint = tuple(joint[0]["cell"]) if joint else None
    # trim visit lists in the stored top-k so JSON stays readable
    top = []
    for st in joint[:8]:
        item = dict(st)
        item["visits"] = item["visits"][:12]
        item["M_end_of_visits"] = item["M_end_of_visits"][:12]
        item["inter_visit_gaps"] = item["inter_visit_gaps"][:12]
        top.append(item)

    deposited_m_max = 0.0
    for i in range(2):
        if dep[i]:
            for times in dep[i].values():
                deposited_m_max = max(deposited_m_max, float(arrays["M_here"][times[-1], i]))

    return {
        "id": spec["id"],
        "experiment_ids": list(spec["experiment_ids"]),
        "kind": spec["kind"],
        "controller": spec["controller"],
        "geometry": spec["geometry"],
        "seed": int(spec["seed"]),
        "steps": int(T),
        "initial_resource": float(spec["initial_resource"]),
        "starts": [[int(p[0]), int(p[1])] for p in spec["starts"]],
        "suppress": list(spec.get("suppress") or []),
        "dwell_param": (None if spec.get("dwell") is None else int(spec["dwell"])),
        "naturally_reachable_policy": bool(spec["kind"] == "natural"),
        "scripted_schedule": bool(spec["kind"] in ("diagnostic_schedule", "movement_limitation")),
        "forced_same_cell_start": False,
        "movement_rule_ok": bool(movement_ok),
        "max_reward_residual": float(max_resid),
        "same_cell_steps": int(same),
        "deadlock": bool(deadlock_intervals),
        "deadlock_steps": int(deadlock_steps),
        "deadlock_intervals": deadlock_intervals,
        "denied_steps": [int(denied[:, 0].sum()), int(denied[:, 1].sum())],
        "min_chebyshev": int(cheb.min()) if T else None,
        "mean_chebyshev": float(cheb.mean()) if T else None,
        "frac_chebyshev_le_1": float((cheb <= 1).mean()) if T else None,
        "mean_dist_to_region": mean_dist,
        "final_dist_to_region": final_dist,
        "agents": agents,
        "pair_total": float(sum(a["total"] for a in agents)),
        "n_joint_cells": int(len(joint)),
        "max_combined_dwell": int(max_combined),
        "max_consecutive_shared_dwell": int(max_consec),
        "max_solitary_deposit_steps": int(max_solitary),
        "max_solitary_consecutive": int(max_solitary_run),
        "max_M_at_shared_visit_end": max_m_shared,
        "max_M_at_any_deposit_visit_end": float(deposited_m_max),
        "center_deposits": center_dep,
        "M_center_max": m_center_max,
        "M_center_final": m_center_final,
        "gate_latency_after_center_harvest": gate_latency,
        "joint_cells_top": top,
        "adjacent_to_center": adjacent_block(CENTER),
        "adjacent_to_best_joint": adjacent_block(best_joint) if best_joint and best_joint != CENTER else None,
        "final_patch_resource_min": patch_min,
        "final_outside_resource_mean_sample": outside_mean,
        "incomplete": False,
        "error": None,
    }


def save_episode(result: dict, raw_dir: str, episode_dir: str) -> dict:
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(episode_dir, exist_ok=True)
    sid = result["summary"]["id"]
    raw_path = os.path.join(raw_dir, sid + ".npz")
    ep_path = os.path.join(episode_dir, sid + ".json")
    np.savez_compressed(raw_path, **result["arrays"],
                        sites=np.array(result["sites"], dtype=np.int16))
    import json
    summary = dict(result["summary"])
    summary["raw_path"] = raw_path
    summary["episode_path"] = ep_path
    summary["raw_sha256"] = sha256_file(raw_path)
    with open(ep_path, "w") as f:
        json.dump(summary, f, indent=1, sort_keys=True)
    summary["episode_sha256"] = sha256_file(ep_path)
    return summary
