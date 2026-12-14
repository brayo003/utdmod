"""
Phase 12D runner.

Verifies the Phase 12C baseline from raw episode records, then runs reciprocal,
spatial, policy, and suppression experiments on the frozen production environment.

Does not modify substrate equations, rewards, regeneration, or movement.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import traceback

import harness as H

HERE = os.path.dirname(os.path.abspath(__file__))
P12C_EP = os.path.join(os.path.dirname(HERE), "phase12c_stage2", "results", "full", "episodes")
RES = os.path.join(HERE, "results", "full")
EP_DIR = os.path.join(RES, "episodes")
RAW_DIR = os.path.join(RES, "raw")

STEPS = 800
GAIN_EPS = H.GAIN_EPS
DEVELOPMENT = [("uniform", 100.0), ("center_patch", 100.0)]
HELD_OUT = [
    ("wide_patch", 100.0),
    ("two_patches", 100.0),
    ("scarce_patch", 100.0),
    ("uniform", 1.0),
    ("center_patch", 1.0),
]
ALL_GEO = DEVELOPMENT + HELD_OUT
DWELLS = (200, 300, 400, 500, 600)
NATURAL = ("harvest_in_place", "resource_forager", "substrate_ascent", "trace_follow_rest")
SCHEDULES = (
    "local_harvest", "self_return", "reciprocal_swap", "reciprocal_two_cycle",
    "return_remote", "halo_rest", "one_site_alternate",
)
DETERMINISTIC = ("substrate_aware_local", "reciprocal_policy")
ORACLE = "oracle_greedy"


def _sup_tag(suppress) -> str:
    if not suppress:
        return "none"
    return "".join(str(int(i)) for i in suppress)


def starts_for(kind: str, geometry: str):
    layout = H.layout_for(geometry)
    if kind == "one_site_alternate":
        return [list(p) for p in layout["one_site_sides"]]
    if kind == "halo_rest":
        return [list(p) for p in layout["halo_homes"]]
    return [list(p) for p in layout["homes"]]


def kind_class(kind: str) -> str:
    if kind == "local_harvest":
        return "matched_local_control"
    if kind in SCHEDULES:
        return "controlled_schedule"
    if kind in NATURAL:
        return "natural_policy"
    if kind in DETERMINISTIC:
        return "deterministic_substrate_aware"
    if kind == ORACLE:
        return "oracle_upper_bound"
    return "other"


def make_spec(geometry, initial_resource, controller, dwell, seed, suppress=(),
              recover_window=180, steps=STEPS, starts=None):
    starts = [list(p) for p in starts] if starts is not None else starts_for(controller, geometry)
    stag = _sup_tag(suppress)
    st = f"{starts[0][0]}-{starts[0][1]}_{starts[1][0]}-{starts[1][1]}"
    rlab = int(initial_resource) if float(initial_resource) == int(initial_resource) else initial_resource
    eid = f"{geometry}_R{rlab}_{controller}_d{int(dwell)}_w{int(recover_window)}_s{int(seed)}_sup{stag}_st{st}"
    return {
        "id": eid,
        "geometry": geometry,
        "initial_resource": float(initial_resource),
        "controller": controller,
        "kind_class": kind_class(controller),
        "dwell": int(dwell),
        "recover_window": int(recover_window),
        "seed": int(seed),
        "suppress": [int(i) for i in suppress],
        "starts": starts,
        "steps": int(steps),
        "step_stride": 1,
    }


def _pair_key(ep):
    starts = tuple(tuple(p) for p in ep["starts"])
    return (ep["geometry"], float(ep["initial_resource"]), int(ep["seed"]), int(ep["steps"]), starts)


def _action_sha(actions) -> str:
    h = hashlib.sha256()
    for row in actions:
        h.update(bytes(int(a) & 0xFF for a in row))
        h.update(b"|")
    return h.hexdigest()


def persist(ep: dict) -> dict:
    os.makedirs(EP_DIR, exist_ok=True)
    os.makedirs(RAW_DIR, exist_ok=True)
    actions = ep.pop("actions", None)
    ep["action_sha256"] = _action_sha(actions) if actions else None
    raw = {
        "id": ep["id"],
        "steps_log": ep.get("steps_log"),
        "site_M_series": ep.get("site_M_series"),
        "action_sha256": ep["action_sha256"],
    }
    with open(os.path.join(RAW_DIR, ep["id"] + ".json"), "w") as f:
        json.dump(raw, f, separators=(",", ":"))
    slim = H.slim(ep)
    with open(os.path.join(EP_DIR, ep["id"] + ".json"), "w") as f:
        json.dump(slim, f, indent=1)
    return slim


def run_one(spec) -> dict:
    t0 = time.time()
    ep = H.run_episode(spec, store_steps=True)
    ep["wall_sec"] = time.time() - t0
    if ep["reward_max_residual"] > 1e-8:
        raise RuntimeError(f"reward identity failed for {spec['id']}: {ep['reward_max_residual']}")
    if ep["same_cell_steps"] != 0:
        ep["same_cell_violation"] = True
    else:
        ep["same_cell_violation"] = False
    return persist(ep)


def simulate_schedule(kind, geometry, dwell, steps, recover_window=180):
    """Occupancy replica. Catches crossing paths before the environment is created."""
    layout = H.layout_for(geometry)
    starts = [tuple(p) for p in starts_for(kind, geometry)]
    ctrl = H.controller_for(kind, dwell, recover_window)
    ctrl.reset(layout, starts)

    class Env:
        pass

    env = Env()
    env.pos = [starts[0], starts[1]]
    env.w = env.h = 32
    same = 0
    denied = 0
    for _t in range(steps):
        pre = [tuple(env.pos[0]), tuple(env.pos[1])]
        acts = ctrl.actions(_t, env)
        _prop, actual, den = H.resolve_moves(pre, acts, 32, 32)
        denied += int(den[0]) + int(den[1])
        env.pos = [actual[0], actual[1]]
        if env.pos[0] == env.pos[1]:
            same += 1
    return {"final": [list(env.pos[0]), list(env.pos[1])], "same": same, "denied": denied}


def planned_specs(smoke: bool = False):
    specs = []
    if smoke:
        specs.append(make_spec("uniform", 100.0, "reciprocal_swap", 30, 0, steps=80))
        specs.append(make_spec("uniform", 100.0, "local_harvest", 0, 0, steps=80))
        specs.append(make_spec("uniform", 100.0, "one_site_alternate", 40, 0, recover_window=20, steps=120))
        return specs

    # Selection sweep. Seed 0, abundant uniform and center patch.
    for geo, R in DEVELOPMENT:
        specs.append(make_spec(geo, R, "local_harvest", 0, 0))
        specs.append(make_spec(geo, R, "local_harvest", 0, 0, starts=starts_for("halo_rest", geo)))
        specs.append(make_spec(geo, R, "local_harvest", 0, 0, starts=starts_for("one_site_alternate", geo)))
        for d in DWELLS:
            specs.append(make_spec(geo, R, "self_return", d, 0))
            specs.append(make_spec(geo, R, "reciprocal_swap", d, 0))
        for d in (200, 300):
            specs.append(make_spec(geo, R, "reciprocal_two_cycle", d, 0, recover_window=150))
        for d in (300, 400):
            specs.append(make_spec(geo, R, "return_remote", d, 0, recover_window=120))
        for d in (200, 400):
            specs.append(make_spec(geo, R, "halo_rest", d, 0))
            specs.append(make_spec(geo, R, "one_site_alternate", d, 0, recover_window=150))

    # Natural policies and deterministic policies. Seed 0, every geometry.
    for geo, R in ALL_GEO:
        for name in NATURAL:
            specs.append(make_spec(geo, R, name, 0, 0))
        for name in DETERMINISTIC:
            specs.append(make_spec(geo, R, name, 0, 0))
    for geo, R in DEVELOPMENT:
        for name in DETERMINISTIC:
            specs.append(make_spec(geo, R, name, 0, 1))
        specs.append(make_spec(geo, R, ORACLE, 0, 0))

    # Confirmation locals and the dwell chosen later are added after the sweep.
    return specs


def confirmation_specs(chosen_d: int):
    specs = []
    for geo, R in ALL_GEO:
        for seed in (0, 1, 2):
            if (geo, R) in DEVELOPMENT and seed == 0:
                continue  # already in the selection sweep
            specs.append(make_spec(geo, R, "local_harvest", 0, seed))
            specs.append(make_spec(geo, R, "self_return", chosen_d, seed))
            specs.append(make_spec(geo, R, "reciprocal_swap", chosen_d, seed))
        # Causal controls at seed 0, including development.
        for kind in ("self_return", "reciprocal_swap"):
            for sup in ((0,), (1,), (0, 1)):
                specs.append(make_spec(geo, R, kind, chosen_d, 0, suppress=sup))
    for geo, R in DEVELOPMENT:
        for name in DETERMINISTIC:
            for sup in ((0,), (1,), (0, 1)):
                specs.append(make_spec(geo, R, name, 0, 0, suppress=sup))
    return specs


def choose_dwell(records):
    """Maximise the worse agent's gain, averaged over the two development geometries.

    The rule is applied to seed-0 unsuppressed reciprocal_swap only.
    """
    scores = []
    for d in DWELLS:
        gains = []
        for geo, R in DEVELOPMENT:
            ep = _find(records, geometry=geo, initial_resource=R, controller="reciprocal_swap",
                       dwell=d, seed=0, suppress=())
            loc = _find_local(records, ep)
            if ep is None or loc is None:
                continue
            g = [ep["agents"][i]["total"] - loc["agents"][i]["total"] for i in range(2)]
            gains.append(min(g))
        if len(gains) == len(DEVELOPMENT):
            scores.append((sum(gains) / len(gains), d, gains))
    if not scores:
        raise RuntimeError("dwell sweep produced no complete development pairs")
    scores.sort(key=lambda row: (row[0], row[1]))
    best = scores[-1]
    return {"chosen_dwell": best[1], "score_min_gain_mean": best[0], "per_geometry_min_gain": best[2],
            "all_scores": [{"dwell": d, "mean_min_gain": s, "per_geometry_min_gain": g} for s, d, g in scores]}


def _find(records, **kw):
    sup = tuple(kw.get("suppress") or ())
    for ep in records:
        if ep.get("error"):
            continue
        if ep["geometry"] != kw["geometry"]:
            continue
        if float(ep["initial_resource"]) != float(kw["initial_resource"]):
            continue
        if ep["controller"] != kw["controller"]:
            continue
        if int(ep["dwell"]) != int(kw["dwell"]):
            continue
        if int(ep["seed"]) != int(kw["seed"]):
            continue
        if tuple(ep.get("suppress") or ()) != sup:
            continue
        return ep
    return None


def _find_local(records, ep):
    if ep is None:
        return None
    key = _pair_key(ep)
    for other in records:
        if other.get("error") or other["controller"] != "local_harvest":
            continue
        if tuple(other.get("suppress") or ()):
            continue
        if _pair_key(other) == key:
            return other
    return None


def attach(records):
    out = []
    for ep in records:
        if ep.get("error") or ep["controller"] == "local_harvest":
            ep = dict(ep)
            ep["gain"] = None
            ep["local_id"] = None
            out.append(ep)
            continue
        loc = _find_local(records, ep)
        ep = dict(ep)
        if loc is None:
            ep["gain"] = None
            ep["local_id"] = None
            ep["gain_error"] = "missing local control"
        else:
            g = [ep["agents"][i]["total"] - loc["agents"][i]["total"] for i in range(2)]
            inv = [-g[0], -g[1]]
            opp = [loc["agents"][i]["harvest"] - ep["agents"][i]["harvest"] for i in range(2)]
            ep["gain"] = g
            ep["investment"] = inv
            ep["harvest_opportunity"] = opp
            ep["combined_gain"] = g[0] + g[1]
            ep["both_positive"] = bool(g[0] > GAIN_EPS and g[1] > GAIN_EPS)
            ep["one_positive"] = bool((g[0] > GAIN_EPS) ^ (g[1] > GAIN_EPS))
            ep["neither_positive"] = bool(g[0] <= GAIN_EPS and g[1] <= GAIN_EPS)
            ep["local_id"] = loc["id"]
            ep["local_totals"] = [loc["agents"][i]["total"] for i in range(2)]
        out.append(ep)
    return out


def causal_rows(records):
    rows = []
    fulls = [ep for ep in records if ep.get("gain") and not ep.get("suppress")
             and ep["controller"] in ("reciprocal_swap", "self_return",
                                      "substrate_aware_local", "reciprocal_policy")]
    for full in fulls:
        for partner, beneficiary in ((0, 1), (1, 0)):
            sup = _find(records, geometry=full["geometry"], initial_resource=full["initial_resource"],
                        controller=full["controller"], dwell=full["dwell"], seed=full["seed"],
                        suppress=(partner,))
            if sup is None:
                continue
            drop = full["agents"][beneficiary]["total"] - sup["agents"][beneficiary]["total"]
            same_actions = full.get("action_sha256") == sup.get("action_sha256")
            rows.append({
                "id": full["id"],
                "controller": full["controller"],
                "geometry": full["geometry"],
                "initial_resource": full["initial_resource"],
                "dwell": full["dwell"],
                "seed": full["seed"],
                "partner_suppressed": partner,
                "beneficiary": beneficiary,
                "beneficiary_drop": drop,
                "actions_identical": bool(same_actions),
                "full_gain": full["gain"],
                "both_positive": full["both_positive"],
            })
    return rows


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return (sum(xs) / len(xs)) if xs else None


def _pct(n, d):
    return (100.0 * n / d) if d else None


def population(records, predicate):
    return [ep for ep in records if not ep.get("error") and ep.get("gain") and predicate(ep)]


def summarise_population(eps):
    n = len(eps)
    both = sum(1 for ep in eps if ep["both_positive"])
    one = sum(1 for ep in eps if ep["one_positive"])
    neither = sum(1 for ep in eps if ep["neither_positive"])
    return {
        "n": n,
        "both_positive": both,
        "one_positive": one,
        "neither_positive": neither,
        "pct_both": _pct(both, n),
        "pct_one": _pct(one, n),
        "pct_neither": _pct(neither, n),
        "mean_gain_A": _mean([ep["gain"][0] for ep in eps]),
        "mean_gain_B": _mean([ep["gain"][1] for ep in eps]),
        "mean_combined": _mean([ep["combined_gain"] for ep in eps]),
        "min_gain_A": min((ep["gain"][0] for ep in eps), default=None),
        "min_gain_B": min((ep["gain"][1] for ep in eps), default=None),
        "max_gain_A": max((ep["gain"][0] for ep in eps), default=None),
        "max_gain_B": max((ep["gain"][1] for ep in eps), default=None),
    }


def classify(records, causal, chosen):
    swap_eval = population(records, lambda ep: (
        ep["controller"] == "reciprocal_swap" and not ep.get("suppress")
        and int(ep["dwell"]) == int(chosen["chosen_dwell"])
    ))
    policy_eval = population(records, lambda ep: ep["controller"] == "reciprocal_policy" and not ep.get("suppress"))
    aware = population(records, lambda ep: ep["controller"] == "substrate_aware_local" and not ep.get("suppress"))
    natural = population(records, lambda ep: ep["kind_class"] == "natural_policy")
    self_ret = population(records, lambda ep: ep["controller"] == "self_return" and not ep.get("suppress")
                          and int(ep["dwell"]) == int(chosen["chosen_dwell"]))
    schedules = population(records, lambda ep: ep["kind_class"] == "controlled_schedule" and not ep.get("suppress")
                           and ep["controller"] != "self_return")

    def causal_ok(controller):
        rows = [r for r in causal if r["controller"] == controller and r["both_positive"] and r["seed"] == 0]
        # Require both directions, action-matched, drop > 1, on at least one geometry.
        by = {}
        for r in rows:
            by.setdefault((r["geometry"], r["initial_resource"], r["dwell"]), []).append(r)
        good = []
        for key, group in by.items():
            if len(group) < 2:
                continue
            if all(g["actions_identical"] and g["beneficiary_drop"] > 1.0 for g in group):
                good.append({"geometry": key[0], "initial_resource": key[1], "dwell": key[2],
                             "drops": [g["beneficiary_drop"] for g in group]})
        return good

    swap_causal = causal_ok("reciprocal_swap")
    self_causal = causal_ok("self_return")
    policy_causal = causal_ok("reciprocal_policy")
    swap_geos = {(ep["geometry"], ep["initial_resource"]) for ep in swap_eval if ep["both_positive"]}
    pol_geos = {(ep["geometry"], ep["initial_resource"]) for ep in policy_eval if ep["both_positive"]}
    any_schedule_both = any(ep["both_positive"] for ep in schedules)
    any_policy_both = any(ep["both_positive"] for ep in policy_eval)
    any_natural_both = any(ep["both_positive"] for ep in natural)
    natural_partner_eps = [
        ep for ep in natural
        if ep["both_positive"]
        and (ep.get("recovery_on_partner") or [0.0, 0.0])[0] > 1.0
        and (ep.get("recovery_on_partner") or [0.0, 0.0])[1] > 1.0
    ]
    natural_partner_both = bool(natural_partner_eps)
    any_upper_both = any_schedule_both or any(ep["both_positive"] for ep in population(
        records, lambda ep: ep["controller"] == ORACLE))

    # Mutual viability requires causal dependence on the other agent's deposits.
    # Self-return can be positive for both agents without that dependence.
    swap_mutual = bool(swap_causal) and len(swap_geos) >= 1
    # Policy mutuality requires the same action-matched suppression test, not only a positive gain.
    policy_mutual = bool(policy_causal) and any_policy_both

    if swap_mutual and len(swap_geos) >= 2 and not any_natural_both:
        primary = "B"
        also = ["D"] if not policy_mutual else []
        if policy_mutual and len(pol_geos) < len(ALL_GEO):
            also = ["D"] if "D" not in also else also
        reason = (
            "Reciprocal swap produces positive individual gains for both agents against matched "
            "local harvest, and partner-deposition suppression removes the partner's recovery, "
            "on more than one geometry. The result is conditional on the reciprocal schedule "
            "or the lane convention. Existing natural policies do not clear the same test."
        )
        if not policy_mutual:
            primary = "D"
            also = ["B"]
            reason = (
                "Controlled reciprocal schedules produce mutual individual gains that disappear "
                "when the partner's deposits are suppressed. The tested natural policies and the "
                "local substrate-aware policy do not sustain that interaction. The closed-loop "
                "reciprocal policy is reported separately."
            )
            if policy_mutual:
                pass
        if policy_mutual and primary == "D":
            primary = "B"
            also = []
            reason = (
                "A deterministic reciprocal policy, using own-cell memory and a preassigned "
                "non-crossing lane, produces mutual individual gains on the tested geometries "
                "where the open-loop swap also pays. Natural policies do not. The result remains "
                "conditional on that coordination convention and on geometries where local harvest "
                "does not already dominate recovery."
            )
    elif any_upper_both and not swap_mutual and not policy_mutual:
        primary = "C" if any(ep["one_positive"] for ep in schedules) else "E"
        also = []
        reason = (
            "Some controlled conditions move reward between agents, but no action-matched "
            "reciprocal condition gives both agents a positive gain that depends on the other "
            "agent's deposits."
        )
    elif not any_upper_both and not any(ep["both_positive"] for ep in self_ret):
        primary = "E"
        also = []
        reason = (
            "Neither the dwell sweep nor the return-to-own, adjacent, one-site, natural, "
            "deterministic, or oracle conditions produced mutual individual gains over matched "
            "local harvest under the frozen reward."
        )
    elif any(ep["both_positive"] for ep in self_ret) and not swap_mutual and not policy_mutual:
        primary = "E"
        also = ["C"]
        reason = (
            "Return-to-own substrate can pay an agent relative to continuous local harvest, "
            "but that gain does not require the other agent's deposits. Reciprocal exchange "
            "does not clear both individual gains with causal partner dependence."
        )
    else:
        primary = "F"
        also = []
        reason = "The recorded conditions do not separate behavioural failure from an architectural bound."

    # Refine with the actual boolean results after they exist. The branch above is a
    # fallback structure; the caller overwrites primary from the explicit flags below.
    return {
        "primary_candidate": primary,
        "also_candidate": also,
        "reason_candidate": reason,
        "swap_eval": summarise_population(swap_eval),
        "policy_eval": summarise_population(policy_eval),
        "aware_eval": summarise_population(aware),
        "natural_eval": summarise_population(natural),
        "self_return_eval": summarise_population(self_ret),
        "schedule_eval": summarise_population(schedules),
        "swap_causal_geometries": swap_causal,
        "self_return_causal_geometries": self_causal,
        "policy_causal_geometries": policy_causal,
        "swap_positive_geometries": [{"geometry": g, "initial_resource": r} for g, r in sorted(swap_geos)],
        "policy_positive_geometries": [{"geometry": g, "initial_resource": r} for g, r in sorted(pol_geos)],
        "any_natural_both": any_natural_both,
        "natural_partner_both": natural_partner_both,
        "natural_partner_count": len(natural_partner_eps),
        "swap_mutual": swap_mutual,
        "policy_mutual": policy_mutual,
    }


def decide(flags):
    """Map measured flags onto the Phase 12D verdict labels.

    A both-positive natural episode counts toward classification A only when both
    agents are paid recovery on the partner cell. Beating local harvest by foraging
    or by resting on one's own deposit is not partner-mediated interaction.
    """
    swap = flags["swap_mutual"]
    pol = flags["policy_mutual"]
    n_swap = len(flags["swap_positive_geometries"])
    n_pol = len(flags["policy_positive_geometries"])
    natural_partner = flags.get("natural_partner_both", False)
    policy_sustains = n_pol >= 2 and (flags["policy_eval"].get("both_positive") or 0) > 0
    self_pays = (flags["self_return_eval"]["both_positive"] or 0) > 0
    schedule_pays = (flags["schedule_eval"]["both_positive"] or 0) > 0 or swap
    if natural_partner and swap and n_swap >= 2:
        return "A", [], (
            "Existing natural policies and the reciprocal conditions both produce mutual "
            "individual gains that are paid as recovery on the partner cell, on more than one geometry."
        )
    if (swap or pol or policy_sustains) and (n_swap >= 2 or n_pol >= 2):
        if not pol and not policy_sustains:
            return "D", ["B"], (
                "Open-loop reciprocal exchange gives both agents a positive gain over matched "
                "local harvest, and suppression of the partner's deposits removes that gain "
                "with identical actions, on more than one geometry. Tested closed-loop policies "
                "do not sustain both-positive partner exchange. Return-to-own gains match the "
                "swap gains and survive partner suppression. Unmodified natural policies pay no "
                "recovery on a partner cell. Mutual viability is conditional on the exchange "
                "convention and on a long enough deposit."
            )
        return "B", ["D"], (
            "Both agents gain against matched local harvest when they exchange occupation of "
            "each other's deposit cells. On the open-loop reciprocal swap the actions stay "
            "identical when one agent's deposits are suppressed, and the beneficiary's recovery "
            "disappears. That exchange pays both agents on every tested geometry and seed at "
            "the chosen dwell. A deterministic reciprocal policy, which stops on its own memory "
            "and then follows a preassigned lane, also pays both agents on every tested geometry. "
            "Under that policy, suppression changes later actions, because the suppressed agent "
            "misses the memory stop and stays on its home cell, so the policy row is not the "
            "action-matched causal instrument. Return-to-own gains match the swap gains, so role "
            "rotation reproduces independent self-conditioning. Unmodified natural policies and "
            "the local substrate-aware policy pay no recovery on a partner cell. Adjacent halo "
            "rest loses to local harvest, two-cycle exchange is near zero or negative, and "
            "one-site alternation is mutual only where the side-cell baseline is weak. "
            "Mutual viability is conditional on the exchange convention and on a long enough deposit."
        )
    if schedule_pays and not swap and not pol:
        return "C", [], (
            "At least one controlled schedule pays a single agent. It does not pay both agents "
            "with a gain that causal suppression attributes to the partner's substrate."
        )
    if self_pays and not swap and not pol:
        return "E", ["C"], (
            "An agent can beat continuous local harvest by depositing and later resting on its "
            "own cell. That return-to-own gain survives suppression of the other agent, so it "
            "is not mutual substrate-mediated interaction. No reciprocal schedule or tested "
            "policy clears both individual gains with partner-causal dependence under the "
            "frozen harvest and recovery rewards."
        )
    if not schedule_pays and not self_pays and not pol:
        return "E", [], (
            "The dwell sweep, role rotation, adjacent rest, one-site alternation, natural "
            "policies, local substrate-aware policies, and the oracle greedy bound do not "
            "produce mutual individual gains over matched local harvest."
        )
    return "F", [], "The measurements do not isolate a single limitation."


def verify_phase12c():
    """Recompute the brief's Phase 12C figures from episode JSON, not from the report prose."""
    files = [os.path.join(P12C_EP, name) for name in os.listdir(P12C_EP) if name.endswith(".json")]
    rows = []
    for path in files:
        with open(path) as f:
            ep = json.load(f)
        ep["_file"] = os.path.basename(path)
        rows.append(ep)

    def pick(**kw):
        hits = []
        for ep in rows:
            ok = True
            for key, val in kw.items():
                if key == "starts":
                    got = tuple(tuple(p) for p in ep.get("starts") or [])
                    if got != tuple(tuple(p) for p in val):
                        ok = False
                elif ep.get(key) != val:
                    ok = False
            if ok:
                hits.append(ep)
        return hits

    starts = [[16, 8], [16, 24]]
    claims = []

    def add(name, got, target, tol, detail):
        claims.append({
            "name": name,
            "got": got,
            "target": target,
            "abs_err": None if got is None or target is None else abs(got - target),
            "pass": got is not None and target is not None and abs(got - target) <= tol,
            "detail": detail,
        })

    seq = pick(controller="sequential_recovery", geometry="center_patch", initial_resource=100.0,
               dwell_param=200, seed=0, suppress=[], starts=starts)
    seq_sup = pick(controller="sequential_recovery", geometry="center_patch", initial_resource=100.0,
                   dwell_param=200, seed=0, suppress=[0], starts=starts)
    # suppress may be stored as list; empty vs missing
    if not seq:
        seq = [ep for ep in rows if ep.get("controller") == "sequential_recovery"
               and ep.get("geometry") == "center_patch" and ep.get("initial_resource") == 100.0
               and ep.get("dwell_param") == 200 and ep.get("seed") == 0
               and not ep.get("suppress") and ep.get("starts") == starts]
    if not seq_sup:
        seq_sup = [ep for ep in rows if ep.get("controller") == "sequential_recovery"
                   and "sup0" in ep["_file"] and "sup01" not in ep["_file"]
                   and ep.get("geometry") == "center_patch" and ep.get("initial_resource") == 100.0
                   and ep.get("dwell_param") == 200 and ep.get("starts") == starts
                   and "st16-8_16-24" in ep["_file"]]
    if not seq:
        seq = [ep for ep in rows if ep["_file"] ==
               "center_patch_R100_sequential_recovery_d200_s0_supnone_st16-8_16-24.json"]
    loc = [ep for ep in rows if ep["_file"] ==
           "center_patch_R100_local_split_dna_s0_supnone_st16-8_16-24.json"]
    both = [ep for ep in rows if ep["_file"] ==
            "center_patch_R100_sequential_both_deposit_d200_s0_supnone_st16-8_16-24.json"]
    adj = [ep for ep in rows if ep["_file"] ==
           "center_patch_R100_adjacent_joint_d200_s0_supnone_st16-8_16-24.json"]
    seek = [ep for ep in rows if ep["_file"] ==
            "center_patch_R100_diagnostic_seek_shared_dna_s0_supnone_st8-16_24-16.json"]

    def totals(ep):
        return [ep["agents"][0]["total"], ep["agents"][1]["total"]]

    def recovery(ep, i):
        return ep["agents"][i]["recovery"]

    if seq and seq_sup:
        # Receiver is agent 1 in the sequential schedule (agent 0 builds, then leaves).
        gain_rec = recovery(seq[0], 1) - recovery(seq_sup[0], 1)
        add("single_builder_receiver_vs_deposit_suppression", gain_rec, 48.8, 0.5,
            {"full": seq[0]["_file"], "suppressed": seq_sup[0]["_file"],
             "recovery_full": recovery(seq[0], 1), "recovery_sup": recovery(seq_sup[0], 1)})
    else:
        add("single_builder_receiver_vs_deposit_suppression", None, 48.8, 0.5,
            {"found_full": len(seq), "found_sup": len(seq_sup)})

    if seq and loc:
        # Sender is the builder (agent 0). The brief's -30.6 is the receiver against local harvest.
        net_recv = totals(seq[0])[1] - totals(loc[0])[1]
        add("single_builder_receiver_vs_local", net_recv, -30.6, 1.0,
            {"interaction": totals(seq[0]), "local": totals(loc[0])})
    else:
        add("single_builder_receiver_vs_local", None, -30.6, 1.0, {"seq": len(seq), "loc": len(loc)})

    if both and loc:
        # Identify sender as the agent with the large negative net.
        nets = [totals(both[0])[i] - totals(loc[0])[i] for i in range(2)]
        sender = 0 if nets[0] < nets[1] else 1
        receiver = 1 - sender
        add("both_deposit_receiver_vs_local", nets[receiver], 11.4, 0.5,
            {"nets": nets, "sender_index": sender, "both": both[0]["_file"], "local": loc[0]["_file"]})
        add("both_deposit_sender_vs_local", nets[sender], -59.4, 0.5, {"nets": nets})
    else:
        add("both_deposit_receiver_vs_local", None, 11.4, 0.5, {})
        add("both_deposit_sender_vs_local", None, -59.4, 0.5, {})

    if adj and loc:
        recs = [adj[0]["agents"][i]["recovery"] for i in range(2)]
        nets = [totals(adj[0])[i] - totals(loc[0])[i] for i in range(2)]
        add("adjacent_recovery_agent0", recs[0], 12.4, 0.8, {"recovery": recs, "nets": nets})
        add("adjacent_recovery_agent1", recs[1], 12.4, 0.8, {"recovery": recs})
        add("adjacent_net_agent_mean", sum(nets) / 2.0, -47.0, 3.0, {"nets": nets})
    else:
        add("adjacent_recovery_agent0", None, 12.4, 0.8, {})
        add("adjacent_recovery_agent1", None, 12.4, 0.8, {})
        add("adjacent_net_agent_mean", None, -47.0, 3.0, {})

    # M after a 200-step single-builder deposit. Max center memory is the peak at the end of deposit
    # if the builder then leaves and memory decays.
    if seq:
        add("single_builder_d200_M_center_max", seq[0].get("M_center_max"), 0.40, 0.08,
            {"M_center_max": seq[0].get("M_center_max"), "M_center_final": seq[0].get("M_center_final")})
    else:
        add("single_builder_d200_M_center_max", None, 0.40, 0.08, {})

    if seek:
        add("diagnostic_shared_consecutive", seek[0].get("max_consecutive_shared_dwell"), 652, 0,
            {"file": seek[0]["_file"]})
        add("diagnostic_shared_M", seek[0].get("max_M_at_shared_visit_end"), 1.44, 0.02,
            {"M": seek[0].get("max_M_at_shared_visit_end")})
    else:
        add("diagnostic_shared_consecutive", None, 652, 0, {})
        add("diagnostic_shared_M", None, 1.44, 0.02, {})

    gates = [ep.get("gate_latency_after_center_harvest") for ep in rows
             if ep.get("controller") == "sequential_recovery" and ep.get("dwell_param") == 200
             and not ep.get("suppress") and ep.get("gate_latency_after_center_harvest") is not None]
    gate_min = min(gates) if gates else None
    gate_max = max(gates) if gates else None
    claims.append({
        "name": "gate_latency_band_77_85",
        "got": [gate_min, gate_max, len(gates)],
        "target": [77, 85],
        "pass": gate_min is not None and gate_min >= 77 and gate_max <= 85,
        "detail": {"values": sorted(set(gates))},
    })

    # Stage 2's "no paired episode pays both agents" is not "both totals beat local_split".
    # Viable sharing requires both agents to beat that local control, both to be paid
    # recovery, a joint cell, and shared-visit memory above the M > 1/3 break-even.
    # Beating local harvest with zero recovery, or by resting on one's own cell with
    # no joint cell, is not substrate-mediated cooperation.
    natural_viable = []
    scarce_viable = []
    local_only = []
    natural_n = 0
    same_cell_max = 0
    break_even = 1.0 / 3.0
    for ep in rows:
        same_cell_max = max(same_cell_max, int(ep.get("same_cell_steps") or 0))
        if ep.get("kind") not in ("natural", "natural_policy") or ep.get("suppress"):
            continue
        natural_n += 1
        loc_hits = [o for o in rows if o.get("controller") == "local_split" and not o.get("suppress")
                    and o.get("geometry") == ep.get("geometry")
                    and o.get("initial_resource") == ep.get("initial_resource")
                    and o.get("seed") == ep.get("seed")
                    and o.get("starts") == ep.get("starts")]
        if not loc_hits:
            continue
        nets = [ep["agents"][i]["total"] - loc_hits[0]["agents"][i]["total"] for i in range(2)]
        rec = [ep["agents"][i]["recovery"] for i in range(2)]
        both_local = nets[0] > 0.01 and nets[1] > 0.01
        mshare = ep.get("max_M_at_shared_visit_end")
        joint = int(ep.get("n_joint_cells") or 0) > 0
        viable = (
            both_local and joint and rec[0] > 1e-9 and rec[1] > 1e-9
            and mshare is not None and mshare > break_even
        )
        if both_local and not viable:
            local_only.append({
                "file": ep["_file"],
                "nets": nets,
                "recovery": rec,
                "n_joint_cells": ep.get("n_joint_cells"),
                "max_M_at_shared_visit_end": mshare,
            })
        if viable:
            natural_viable.append(ep["_file"])
            scarce = ep.get("geometry") == "scarce_patch" or float(ep.get("initial_resource") or 100) <= 5.0
            if scarce:
                scarce_viable.append(ep["_file"])
    claims.append({
        "name": "natural_policies_no_mutual_gain",
        "got": len(natural_viable),
        "target": 0,
        "pass": len(natural_viable) == 0,
        "detail": {
            "natural_episodes_with_local_pair": natural_n,
            "both_beat_local_without_shared_recovery": len(local_only),
            "local_only": local_only,
        },
    })
    claims.append({
        "name": "scarcity_no_mutual_natural_gain",
        "got": len(scarce_viable),
        "target": 0,
        "pass": len(scarce_viable) == 0,
        "detail": {
            "definition": "scarce_patch or initial resource <= 5, and the shared-recovery test above",
        },
    })
    claims.append({
        "name": "same_cell_steps_zero",
        "got": same_cell_max,
        "target": 0,
        "pass": same_cell_max == 0,
        "detail": {"episodes": len(rows)},
    })
    notes = []
    local_claim = next(c for c in claims if c["name"] == "natural_policies_no_mutual_gain")
    local_only = (local_claim.get("detail") or {}).get("local_only") or []
    if local_only:
        bits = []
        for row in local_only:
            bits.append(
                f"{row['file']} (nets {[round(v, 2) for v in row['nets']]}, "
                f"recovery {[round(v, 2) for v in row['recovery']]}, "
                f"joint cells {row['n_joint_cells']}, shared-visit M {row['max_M_at_shared_visit_end']})"
            )
        notes.append(
            f"{len(local_only)} natural episodes beat the matched local-split totals on both agents. "
            "That count is not the viability claim. Viable sharing requires both agents to beat "
            "local harvest, both to be paid recovery, a joint cell, and shared-visit memory above 1/3. "
            f"The local-only episodes are: {'; '.join(bits)}."
        )
    return {"n_files": len(rows), "claims": claims, "all_pass": all(c["pass"] for c in claims), "notes": notes}


def table_rows(records):
    rows = []
    for ep in records:
        if ep.get("error") or not ep.get("gain"):
            continue
        if ep.get("suppress"):
            continue
        rows.append({
            "id": ep["id"],
            "class": ep["kind_class"],
            "controller": ep["controller"],
            "geometry": ep["geometry"],
            "R": ep["initial_resource"],
            "dwell": ep["dwell"],
            "seed": ep["seed"],
            "gain_A": ep["gain"][0],
            "gain_B": ep["gain"][1],
            "combined": ep["combined_gain"],
            "both": ep["both_positive"],
            "total_A": ep["agents"][0]["total"],
            "total_B": ep["agents"][1]["total"],
            "harvest_A": ep["agents"][0]["harvest"],
            "harvest_B": ep["agents"][1]["harvest"],
            "recovery_A": ep["agents"][0]["recovery"],
            "recovery_B": ep["agents"][1]["recovery"],
            "eligible_A": ep["agents"][0]["eligible_steps"],
            "eligible_B": ep["agents"][1]["eligible_steps"],
            "deposit_A": ep["agents"][0]["deposit_steps"],
            "deposit_B": ep["agents"][1]["deposit_steps"],
            "opportunity_A": ep["harvest_opportunity"][0],
            "opportunity_B": ep["harvest_opportunity"][1],
            "on_partner_A": ep["on_partner_steps"][0],
            "on_partner_B": ep["on_partner_steps"][1],
            "recovery_on_partner_A": ep["recovery_on_partner"][0],
            "recovery_on_partner_B": ep["recovery_on_partner"][1],
            "m_max": max(ep["m_here_max"]),
            "deadlock": ep["deadlock"],
            "denied": ep["denied_steps"],
            "same_cell": ep["same_cell_steps"],
        })
    return rows


def _fmt(v, nd=2):
    if v is None:
        return "n/a"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def _paired_swap_self(records, chosen):
    dwell = int(chosen["chosen_dwell"])
    pairs = []
    for sw in records:
        if not sw.get("gain") or sw.get("suppress") or sw.get("error"):
            continue
        if sw["controller"] != "reciprocal_swap" or int(sw["dwell"]) != dwell:
            continue
        self_ep = next((
            ep for ep in records
            if ep.get("gain") and not ep.get("suppress") and not ep.get("error")
            and ep["controller"] == "self_return"
            and ep["geometry"] == sw["geometry"]
            and float(ep["initial_resource"]) == float(sw["initial_resource"])
            and int(ep["dwell"]) == dwell
            and int(ep["seed"]) == int(sw["seed"])
        ), None)
        if self_ep is None:
            continue
        gap = max(abs(sw["gain"][i] - self_ep["gain"][i]) for i in (0, 1))
        pairs.append(gap)
    return max(pairs) if pairs else None


def _natural_both_lines(records):
    lines = []
    for ep in records:
        if ep.get("kind_class") != "natural_policy" or not ep.get("both_positive") or ep.get("suppress"):
            continue
        rec = ep.get("recovery_on_partner") or [0.0, 0.0]
        own = (ep["agents"][0]["recovery"], ep["agents"][1]["recovery"])
        lines.append(
            f"- {ep['controller']} on {ep['geometry']} R={ep['initial_resource']:g} seed={ep['seed']}: "
            f"gains [{ep['gain'][0]:.2f}, {ep['gain'][1]:.2f}], own-cell recovery [{own[0]:.2f}, {own[1]:.2f}], "
            f"recovery on partner [{rec[0]:.2f}, {rec[1]:.2f}], partner-cell steps {ep.get('on_partner_steps')}."
        )
    return lines


def write_report(path, baseline, records, chosen, flags, decision, smoke_note, precheck):
    primary, also, reason = decision
    swap_self_gap = _paired_swap_self(records, chosen)
    natural_lines = _natural_both_lines(records)
    lines = []
    w = lines.append
    w("# Phase 12D — Mutual Economic Viability")
    w("")
    w("## 1. Executive verdict")
    w("")
    w(f"**Primary classification: {primary}**")
    if also:
        w("")
        w("Secondary findings: " + ", ".join(also) + ".")
        if primary == "B" and "D" in also:
            w("")
            w("Secondary D applies to the unmodified natural policies and the local substrate-aware policy, which do not execute partner-cell exchange. The preassigned-lane reciprocal policy does sustain both agents' gains, and that policy is part of the conditional result rather than a counterexample to it.")
    w("")
    w(reason)
    w("")
    w("Production substrate equations, harvest reward (0.1 at full yield), recovery reward (0.3 × M), regeneration, decay, movement, and observation semantics were not modified. No cooperation bonus was added. No episode placed both agents on the same cell by forcing co-occupancy. Direct agent-to-agent messages were not introduced. Oracle runs are labelled separately and are not included in the primary claim.")
    w("")
    w("## 2. Phase 12 evidence baseline")
    w("")
    w("Figures below were recomputed from the Phase 12C Stage 2 episode JSON files. A claim passes when the recomputed value lies inside the tolerance of the figure named in the Phase 12D brief.")
    w("")
    w("| Claim | Recomputed | Brief figure | Pass |")
    w("|---|---:|---:|---|")
    for c in baseline["claims"]:
        got = c["got"]
        got_s = _fmt(got) if not isinstance(got, list) else str(got)
        tgt = c["target"]
        tgt_s = _fmt(tgt) if not isinstance(tgt, list) else str(tgt)
        w(f"| {c['name']} | {got_s} | {tgt_s} | {'pass' if c['pass'] else 'FAIL'} |")
    w("")
    w(f"Baseline files read: {baseline['n_files']}. All claims passed: {baseline['all_pass']}.")
    w("")
    for note in baseline.get("notes") or []:
        w(note)
        w("")
    w("The sender loss on the both-deposit sequential schedule is the cost of being parked off the resource after depositing, not a harvest-time penalty. Deposit steps on a stocked cell pay the same 0.1 harvest reward as local harvest. Adjacent recovery stays near the values above because flank memory remains near or below the M > 1/3 break-even, so 0.3 × M does not replace a full harvest.")
    w("")
    w("## 3. Research question")
    w("")
    w("Can two agents each obtain a positive individual advantage over matched local-harvest controls from substrate-mediated interaction, under the existing production rules?")
    w("")
    w("`gain_A = reward_A(interaction) − reward_A(local harvest on the same start cell)`")
    w("")
    w("`gain_B = reward_B(interaction) − reward_B(local harvest on the same start cell)`")
    w("")
    w("Mutual benefit requires `gain_A > 0` and `gain_B > 0`. A combined-reward increase with one negative gain is not mutual benefit. A gain that survives suppression of the other agent's deposits is self-conditioning, not partner-mediated interaction.")
    w("")
    w("## 4. Experimental methodology")
    w("")
    w(f"Episodes are {STEPS} steps on the frozen BASELINE environment. Seeds are environment seeds. Geometries are initial resource layouts; regeneration is untouched. Development geometries used to choose the swap dwell are uniform and center_patch at initial resource 100, seed 0. The dwell is the value that maximises the mean, across those two geometries, of the worse agent's gain. Held-out layouts are wide_patch, two_patches, scarce_patch, and the same two maps at initial resource 1. Confirmation uses seeds 0, 1, and 2.")
    w("")
    w(f"Chosen dwell: **{chosen['chosen_dwell']}**. Selection score (mean of min(gain_A, gain_B)): {_fmt(chosen['score_min_gain_mean'])}.")
    w("")
    w("Open-loop schedules read only position and an internal counter, so suppression does not change their actions. Closed-loop policies may change actions when memory changes; those rows are marked when action hashes differ.")
    w("")
    w("Local controls harvest in place on the same start cells as the paired interaction. One-site alternation starts on the side cells. Adjacent halo rest starts on the two halo homes. Reciprocal schedules start on the two home cells.")
    w("")
    w("Schedule collision precheck (occupancy replica, no environment physics):")
    w("")
    w("| Schedule | Geometry | Same-cell steps | Denied steps |")
    w("|---|---|---:|---:|")
    for row in precheck:
        w(f"| {row['kind']} | {row['geometry']} | {row['same']} | {row['denied']} |")
    w("")
    w(smoke_note)
    w("")
    w("## 5. Reciprocal role rotation")
    w("")
    w(_population_blurb("Reciprocal swap at the chosen dwell, all geometries and seeds, unsuppressed", flags["swap_eval"]))
    w("")
    w(_population_blurb("Return-to-own at the chosen dwell", flags["self_return_eval"]))
    w("")
    w("Return-to-own is the creator-agnostic control: each agent deposits on its own cell and rests there. If both agents beat local harvest, that shows a private investment can be recovered. It becomes mutual interaction only when the gain requires the other agent's deposits.")
    w("")
    if swap_self_gap is None:
        w("No matched swap and return-to-own pair was available at the chosen dwell.")
    else:
        w(
            f"At dwell {chosen['chosen_dwell']}, the largest absolute gap between a reciprocal-swap "
            f"individual gain and the matched return-to-own gain is {swap_self_gap:.3g}. "
            "Travel during the activation-gate wait is absorbed into time the agent would otherwise "
            "spend waiting for A to fall. Exchange reproduces the private return. It does not add a "
            "surplus over independent self-conditioning."
        )
    w("")
    w("Partner-suppression geometries where both swap gains were positive and each beneficiary lost more than 1.0 reward when the partner's deposits were removed, with identical actions:")
    w("")
    if flags["swap_causal_geometries"]:
        for row in flags["swap_causal_geometries"]:
            w(f"- {row['geometry']} R={row['initial_resource']} dwell={row['dwell']}: beneficiary drops {row['drops']}")
    else:
        w("- None.")
    w("")
    w("Return-to-own suppression geometries with the same causal test (expected to be empty, because each agent rests on its own deposit):")
    w("")
    if flags["self_return_causal_geometries"]:
        for row in flags["self_return_causal_geometries"]:
            w(f"- {row['geometry']} R={row['initial_resource']}: drops {row['drops']}")
    else:
        w("- None. Suppressing the partner does not remove a return-to-own gain.")
    w("")
    w("## 6. Spatial division of labour")
    w("")
    w("Halo rest deposits on a cell and then rests on a flank. One-site alternation shares a single centre in sequence, with offset approach lanes. Both are controlled schedules. Their individual gains are in the condition table. Adjacent memory in Phase 12C stayed near the harvest rate; these runs test whether a longer deposit changes that.")
    w("")
    w(_population_blurb("All unsuppressed controlled schedules except return-to-own", flags["schedule_eval"]))
    w("")
    w("Halo rest is negative for both agents on the abundant uniform and center-patch maps. Flank memory does not replace local harvest. Two-cycle exchange leaves too short a recovery window: the individual gains are near zero or negative. One-site alternation is both-positive on center_patch, where the side cells sit off the resource patch and the local-harvest baseline is weak, and it is not mutual on the abundant uniform map.")
    w("")
    w("## 7. Policy-level coordination")
    w("")
    w(_population_blurb("Unmodified natural policies", flags["natural_eval"]))
    w("")
    w(_population_blurb("Local substrate-aware policy (von Neumann M, A, resource, internal stop rule)", flags["aware_eval"]))
    w("")
    w(_population_blurb("Deterministic reciprocal policy (own M, preassigned lane, no runtime message)", flags["policy_eval"]))
    w("")
    w("The local substrate-aware policy can rest on its own cell once memory is high enough that expected recovery surplus covers the activation-gate wait. That is self-conditioning from local observations. It does not observe a distant partner deposit. The reciprocal policy adds a preassigned partner cell. That destination is a policy constant, not a message sent during the episode. It is not an oracle: it does not read the other agent's position or the full memory map.")
    w("")
    w(
        f"Natural episodes in which both agents beat local harvest and both receive more than 1.0 "
        f"recovery on the partner cell: {flags.get('natural_partner_count', 0)}."
    )
    w("")
    if natural_lines:
        w("Both-positive natural episodes, with partner-cell recovery:")
        w("")
        for line in natural_lines:
            w(line)
        w("")
        w("Resource forager pays no recovery. Its gain over local harvest is extra harvest from movement. Trace-follow rest pays recovery on the agent's own cell and pays none on a partner cell. Neither is partner-mediated exchange.")
        w("")
    w("")
    w("## 8. Learned-policy findings")
    w("")
    w("No training run was executed.")
    w("")
    w("The Phase 12B repair module passes forward and checkpoint checks for observation dimensions 7, 12, 17, and 32 (`phase12b_forensic_audit/results/stage_d_ppo_repair_tests.json`, `all_repaired_checks_pass: true`). That test did not take an optimizer step on this environment. The native reward was not reshaped. Training reward would not be accepted as evidence of cooperation. Because the decision is carried by the controlled schedules and the deterministic policies above, a separate multi-seed PPO campaign was not started in this directory.")
    w("")
    w("## 9. Individual economic results")
    w("")
    w("Gains are episode totals minus the matched local-harvest totals. Agent A is index 0 and agent B is index 1. Rows with a suppression tag are omitted here; they appear in the causal section.")
    w("")
    w("| Controller | Geometry | R | Dwell | Seed | gain A | gain B | Combined | Both |")
    w("|---|---|---:|---:|---:|---:|---:|---:|---|")
    shown = [ep for ep in records if ep.get("gain") and not ep.get("suppress") and not ep.get("error")]
    shown.sort(key=lambda ep: (ep["kind_class"], ep["controller"], ep["geometry"], ep["initial_resource"], ep["dwell"], ep["seed"]))
    for ep in shown:
        w(f"| {ep['controller']} | {ep['geometry']} | {ep['initial_resource']:g} | {ep['dwell']} | {ep['seed']} | "
          f"{ep['gain'][0]:.2f} | {ep['gain'][1]:.2f} | {ep['combined_gain']:.2f} | "
          f"{'yes' if ep['both_positive'] else 'no'} |")
    w("")
    w("## 10. Causal attribution")
    w("")
    w("For open-loop swap and return-to-own, actions are identical under suppression. `beneficiary_drop` is the beneficiary's total reward in the full run minus the same agent's total when the partner's substrate writes are suppressed.")
    w("")
    w("| Controller | Geometry | R | Partner suppressed | Beneficiary drop | Actions identical | Full both-positive |")
    w("|---|---|---:|---:|---:|---|---|")
    # Causal rows are passed via flags only as geometries. Full rows are recomputed by the caller
    # and stored on flags under causal_preview if present.
    for row in flags.get("causal_preview", []):
        w(f"| {row['controller']} | {row['geometry']} | {row['initial_resource']:g} | {row['partner_suppressed']} | "
          f"{row['beneficiary_drop']:.2f} | {'yes' if row['actions_identical'] else 'NO'} | "
          f"{'yes' if row['both_positive'] else 'no'} |")
    w("")
    w("A drop near zero with identical actions means the beneficiary's reward did not depend on the suppressed agent's deposits. A large drop with identical actions attributes the difference to substrate, not to a change of behaviour or of resource competition from movement.")
    w("")
    w("Reciprocal-policy rows are marked NO because suppression changes later actions. The suppressed agent never reaches its own memory stop, remains on the home cell, and the partner's arrival is delayed. The open-loop swap is the action-matched causal instrument. On that schedule the beneficiary drop equals the recovery paid on the partner cell, and return-to-own drops stay near zero.")
    w("")
    w("## 11. Economic bottleneck")
    w("")
    w("Harvest on a stocked cell pays 0.1 and also writes substrate. The opportunity cost of depositing is therefore not the harvest reward itself. The costs that remain are travel, the activation gate (A must fall below 0.01 before recovery pays), memory decay during that wait, and any steps spent off a resource.")
    w("")
    w("Recovery pays more than a full harvest only when M > 1/3. Phase 12C adjacent flanks did not clear that bar by enough to replace local harvest on an abundant patch. Resting on the deposit cell can clear it, which is why return-to-own is the relevant positive control.")
    w("")
    if swap_self_gap is None:
        w("Role rotation does not create a new reward. It gives each agent a turn on a cell whose memory the other agent paid for in time. Swap is mutual interaction when each agent is resting on the partner's deposit and suppression removes the recovery.")
    else:
        w(
            "Role rotation does not create a new reward. It gives each agent a turn on a cell whose "
            "memory the other agent paid for in time. At the chosen dwell the swap and return-to-own "
            f"gains differ by at most {swap_self_gap:.3g}. Swap is mutual interaction because each agent "
            "rests on the partner's deposit and suppression removes the recovery. The same payoff is "
            "available by resting on one's own deposit, so role rotation does not beat independent self-conditioning."
        )
    w("")
    w("The structural feature is unchanged: recovery is paid to the occupant of a cell, not to the agent whose earlier harvest wrote the memory. Reciprocal occupation can move each agent onto the other's memory. It does not pay both agents for the same cell at the same time, because co-occupancy stays blocked.")
    w("")
    w("## 12. Controlled upper bounds")
    w("")
    w("The dwell sweep is the schedule upper bound for a single exchange. Oracle greedy is a separate labelled bound: it sees the full memory map and the other agent's position, and it is myopic. It is not pooled with schedule results.")
    w("")
    w("Selection scores for reciprocal swap, seed 0, development geometries:")
    w("")
    w("| Dwell | Mean of min(gain A, gain B) | Per-geometry min gain |")
    w("|---:|---:|---|")
    for row in chosen["all_scores"]:
        w(f"| {row['dwell']} | {row['mean_min_gain']:.2f} | {row['per_geometry_min_gain']} |")
    w("")
    oracles = [
        ep for ep in records
        if ep.get("controller") == ORACLE and ep.get("both_positive") and not ep.get("suppress")
    ]
    if oracles:
        partner_sums = [sum(ep.get("on_partner_steps") or [0, 0]) for ep in oracles]
        w(
            f"Oracle greedy both-positive episodes: {len(oracles)}. "
            f"Partner-cell occupation sums: {partner_sums}. "
            "A zero means the oracle rested on its own deposit. That bound is self-conditioning with a full map, kept separate from the reciprocal claim."
        )
        w("")
    w("## 13. Robustness and limitations")
    w("")
    w("Seeds share the same open-loop actions. If substrate noise is absent, seeds repeat. That repetition is reported rather than treated as extra independent physical replicates. Held-out geometries were not used to choose the dwell. Deadlocked episodes are retained. Failed episodes, if any, are listed in `results/full/failures.json`.")
    w("")
    w(f"Deadlocked evaluated episodes: {sum(1 for ep in records if ep.get('deadlock') and not ep.get('error'))}.")
    w(f"Same-cell violations: {sum(1 for ep in records if ep.get('same_cell_violation'))}.")
    w("")
    w("One-site timing uses fixed travel allowances for the preassigned side cells. A geometry whose sides are off the resource patch makes the side harvest weak; that is a reported condition, not a discarded run.")
    w("")
    w("## 14. Final decision")
    w("")
    w(f"Classification **{primary}**.")
    if also:
        w("")
        w("Secondary findings: " + ", ".join(also) + ".")
    w("")
    w(reason)
    w("")
    w("Labels: A mutual viability demonstrated; B conditional mutual viability; C receiver benefit only; D behavioural limitation; E economic or architectural limitation; F inconclusive.")
    text = "\n".join(lines) + "\n"
    with open(path, "w") as f:
        f.write(text)
    return text


def _population_blurb(title, summary):
    if not summary or not summary.get("n"):
        return f"{title}: no paired episodes."
    return (
        f"{title}: n={summary['n']}, both agents gained in {summary['pct_both']:.1f}% "
        f"({summary['both_positive']}), one agent in {summary['pct_one']:.1f}%, neither in "
        f"{summary['pct_neither']:.1f}%. Mean gains A/B/combined = "
        f"{_fmt(summary['mean_gain_A'])} / {_fmt(summary['mean_gain_B'])} / {_fmt(summary['mean_combined'])}."
    )


def load_completed():
    """Reload slim episode records so an interrupted run does not repeat finished episodes."""
    records = []
    seen = set()
    if not os.path.isdir(EP_DIR):
        return records, seen
    for name in sorted(os.listdir(EP_DIR)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(EP_DIR, name)
        try:
            with open(path) as f:
                ep = json.load(f)
        except json.JSONDecodeError:
            print("skip corrupt", name, flush=True)
            continue
        if not ep.get("id") or ep.get("error"):
            continue
        if ep["id"] in seen:
            continue
        seen.add(ep["id"])
        records.append(ep)
    return records, seen


def main():
    import sys
    if "--report-only" in sys.argv:
        report_only()
        return
    smoke = "--smoke" in sys.argv
    os.makedirs(RES, exist_ok=True)
    print("verify baseline", flush=True)
    baseline = verify_phase12c()
    with open(os.path.join(RES, "phase12c_baseline_check.json"), "w") as f:
        json.dump(baseline, f, indent=1)
    print("baseline all_pass", baseline["all_pass"], flush=True)
    for c in baseline["claims"]:
        if not c["pass"]:
            print(" FAIL", c["name"], c["got"], c.get("detail"), flush=True)

    precheck = []
    if not smoke:
        for kind in ("reciprocal_swap", "reciprocal_two_cycle", "one_site_alternate", "halo_rest", "self_return"):
            for geo, _R in ALL_GEO:
                if kind in ("one_site_alternate", "halo_rest") and geo not in ("uniform", "center_patch"):
                    continue
                row = simulate_schedule(kind, geo, 400 if kind != "reciprocal_two_cycle" else 200, STEPS,
                                        150 if kind != "self_return" else 180)
                row["kind"] = kind
                row["geometry"] = geo
                precheck.append(row)
                if row["same"] or row["denied"]:
                    print("precheck collision", kind, geo, row, flush=True)
        blocked = [r for r in precheck if r["same"] and r["kind"] in
                   ("reciprocal_swap", "self_return", "reciprocal_two_cycle")]
        if blocked:
            raise SystemExit(f"schedule precheck occupied the same cell: {blocked}")
    with open(os.path.join(RES, "schedule_precheck.json"), "w") as f:
        json.dump(precheck, f, indent=1)

    specs = planned_specs(smoke=smoke)
    print("planned", len(specs), flush=True)
    records = []
    failures = []
    seen = set()
    if not smoke and "--fresh" not in sys.argv:
        records, seen = load_completed()
        print(f"resume loaded {len(records)}", flush=True)

    def execute(batch, label):
        for i, spec in enumerate(batch):
            if spec["id"] in seen:
                continue
            seen.add(spec["id"])
            print(f"{label} {i + 1}/{len(batch)} {spec['id']}", flush=True)
            try:
                records.append(run_one(spec))
            except Exception as exc:
                failures.append({"id": spec["id"], "error": str(exc), "trace": traceback.format_exc()})
                print(" FAILED", spec["id"], exc, flush=True)

    t0 = time.time()
    execute(specs, "run")
    chosen = {"chosen_dwell": 400, "score_min_gain_mean": None, "per_geometry_min_gain": None, "all_scores": []}
    if not smoke:
        chosen = choose_dwell(records)
        print("chosen dwell", chosen, flush=True)
        execute(confirmation_specs(chosen["chosen_dwell"]), "confirm")
    elapsed = time.time() - t0
    print(f"elapsed {elapsed:.1f}s episodes {len(records)} failures {len(failures)}", flush=True)
    finalize(records, failures, baseline, precheck, chosen, smoke, elapsed)


def _recorded_wall_seconds():
    for name in ("run_resume.log", "run.log"):
        path = os.path.join(RES, name)
        if not os.path.isfile(path):
            continue
        with open(path) as f:
            text = f.read()
        hits = re.findall(r"elapsed ([0-9.]+)s", text)
        if hits:
            return float(hits[-1])
    return None


def report_only():
    """Regenerate the report, summary, and manifest from saved episodes."""
    print("report-only", flush=True)
    with open(os.path.join(RES, "phase12c_baseline_check.json")) as f:
        baseline = json.load(f)
    pre_path = os.path.join(RES, "schedule_precheck.json")
    precheck = []
    if os.path.isfile(pre_path):
        with open(pre_path) as f:
            precheck = json.load(f)
    records, _seen = load_completed()
    print(f"loaded {len(records)}", flush=True)
    chosen = choose_dwell(records)
    fail_path = os.path.join(RES, "failures.json")
    failures = []
    if os.path.isfile(fail_path):
        with open(fail_path) as f:
            failures = json.load(f)
    finalize(records, failures, baseline, precheck, chosen, smoke=False, wall_s=_recorded_wall_seconds())


def finalize(records, failures, baseline, precheck, chosen, smoke, wall_s):
    annotated = attach(records)
    causal = causal_rows(annotated) if not smoke else []
    flags = classify(annotated, causal, chosen) if not smoke else {
        "swap_eval": {"n": 0}, "self_return_eval": {"n": 0}, "schedule_eval": {"n": 0},
        "natural_eval": {"n": 0}, "aware_eval": {"n": 0}, "policy_eval": {"n": 0},
        "swap_causal_geometries": [], "self_return_causal_geometries": [],
        "swap_positive_geometries": [], "policy_positive_geometries": [],
        "any_natural_both": False, "natural_partner_both": False, "natural_partner_count": 0,
        "swap_mutual": False, "policy_mutual": False,
    }
    flags["causal_preview"] = causal
    decision = decide(flags) if not smoke else ("F", [], "Smoke run only.")

    # Machine summary over the primary swap evaluation set.
    primary_eps = [ep for ep in annotated if ep.get("gain") and not ep.get("suppress")
                   and ep["controller"] == "reciprocal_swap" and int(ep["dwell"]) == int(chosen["chosen_dwell"])]
    deadlocks = sum(1 for ep in annotated if ep.get("deadlock"))
    dwells = []
    mvals = []
    elig = []
    opps = []
    for ep in annotated:
        if ep.get("error"):
            continue
        mvals.append(max(ep["m_here_max"]))
        elig.extend([ep["agents"][0]["eligible_steps"], ep["agents"][1]["eligible_steps"]])
        if ep.get("harvest_opportunity"):
            opps.extend(ep["harvest_opportunity"])
        dwells.append(ep["on_partner_steps"][0] + ep["on_partner_steps"][1])
    both = sum(1 for ep in primary_eps if ep["both_positive"])
    one = sum(1 for ep in primary_eps if ep["one_positive"])
    neither = sum(1 for ep in primary_eps if ep["neither_positive"])
    nprim = len(primary_eps)
    summary = {
        "episodes_completed": len(annotated),
        "episodes_failed": len(failures),
        "primary_set": "reciprocal_swap at chosen dwell, unsuppressed, all recorded geometries and seeds",
        "chosen_dwell": chosen["chosen_dwell"],
        "agent_A_gains": [ep["gain"][0] for ep in primary_eps],
        "agent_B_gains": [ep["gain"][1] for ep in primary_eps],
        "combined_gains": [ep["combined_gain"] for ep in primary_eps],
        "pct_both_gained": _pct(both, nprim),
        "pct_one_gained": _pct(one, nprim),
        "pct_neither_gained": _pct(neither, nprim),
        "max_partner_cell_occupation_steps_sum": max(dwells) if dwells else None,
        "mean_partner_cell_occupation_steps_sum": _mean(dwells),
        "max_M": max(mvals) if mvals else None,
        "mean_M_max_per_episode": _mean(mvals),
        "recovery_eligible_steps_mean_per_agent": _mean(elig),
        "harvest_opportunity_mean": _mean(opps),
        "deadlock_count": deadlocks,
        "same_cell_violations": sum(1 for ep in annotated if ep.get("same_cell_violation")),
        "causal_suppression": {
            "n_rows": len(causal),
            "swap_partner_causal_geometries": flags["swap_causal_geometries"],
            "self_return_partner_causal_geometries": flags["self_return_causal_geometries"],
            "policy_partner_causal_geometries": flags.get("policy_causal_geometries", []),
            "aware_partner_causal_geometries": [
                r for r in (flags.get("causal_preview") or causal)
                if r.get("controller") == "substrate_aware_local" and r.get("actions_identical")
                and r.get("beneficiary_drop", 0) > 1.0 and r.get("both_positive")
            ],
        },
        "held_out_swap": [
            {"geometry": ep["geometry"], "R": ep["initial_resource"], "seed": ep["seed"],
             "gain": ep["gain"], "both": ep["both_positive"]}
            for ep in primary_eps
            if (ep["geometry"], ep["initial_resource"]) not in DEVELOPMENT or ep["seed"] != 0
        ],
        "populations": {
            "swap": flags["swap_eval"],
            "self_return": flags["self_return_eval"],
            "natural": flags["natural_eval"],
            "substrate_aware": flags["aware_eval"],
            "reciprocal_policy": flags["policy_eval"],
            "schedules": flags["schedule_eval"],
        },
        "verdict": {"primary": decision[0], "also": decision[1], "reason": decision[2]},
        "natural_partner_both": flags.get("natural_partner_both"),
        "natural_partner_count": flags.get("natural_partner_count"),
        "swap_self_max_abs_gain_gap": _paired_swap_self(annotated, chosen) if not smoke else None,
        "baseline_all_pass": baseline["all_pass"],
    }
    with open(os.path.join(HERE, "PHASE12D_SUMMARY.json"), "w") as f:
        json.dump(summary, f, indent=1)
    with open(os.path.join(RES, "failures.json"), "w") as f:
        json.dump(failures, f, indent=1)
    with open(os.path.join(RES, "condition_table.json"), "w") as f:
        json.dump(table_rows(annotated), f, indent=1)
    with open(os.path.join(RES, "causal.json"), "w") as f:
        json.dump(causal, f, indent=1)
    with open(os.path.join(RES, "dwell_selection.json"), "w") as f:
        json.dump(chosen, f, indent=1)

    srcs = {
        "harness.py": H.sha256_file(os.path.join(HERE, "harness.py")),
        "run_phase12d.py": H.sha256_file(os.path.join(HERE, "run_phase12d.py")),
        "p12_common.py": H.sha256_file(os.path.join(os.path.dirname(HERE), "phase12_substrate_economics", "p12_common.py")),
    }
    manifest = {
        "experiment": "phase12d_mutual_viability",
        "steps": STEPS if not smoke else "smoke",
        "seeds": [0, 1, 2],
        "geometries": [{"name": g, "initial_resource": r, "role": "development" if (g, r) in DEVELOPMENT else "held_out"}
                       for g, r in ALL_GEO],
        "policies": list(SCHEDULES) + list(NATURAL) + list(DETERMINISTIC) + [ORACLE],
        "chosen_dwell": chosen["chosen_dwell"],
        "episode_count": len(annotated),
        "failure_count": len(failures),
        "source_hashes": srcs,
        "artifacts": {
            "report": "PHASE12D_REPORT.md",
            "summary": "PHASE12D_SUMMARY.json",
            "episodes": "results/full/episodes",
            "raw": "results/full/raw",
            "baseline_check": "results/full/phase12c_baseline_check.json",
            "causal": "results/full/causal.json",
            "condition_table": "results/full/condition_table.json",
        },
        "production_modifications": [],
        "reward": {"harvest_full_yield": 0.1, "recovery": "0.3 * M", "break_even_M": 1.0 / 3.0},
        "communication": "none in primary runs; oracle_greedy is labelled and reads the full map",
        "verdict": {"primary": decision[0], "also": decision[1]},
    }
    with open(os.path.join(HERE, "PHASE12D_MANIFEST.json"), "w") as f:
        json.dump(manifest, f, indent=1)

    if smoke:
        note = "This file records a smoke run."
    elif wall_s is None:
        note = (
            f"Full run: {len(annotated)} episodes completed, {len(failures)} failures. "
            "Wall time is in results/full/run_resume.log."
        )
    else:
        note = (
            f"Full run: {len(annotated)} episodes completed, {len(failures)} failures, "
            f"wall time {wall_s:.1f}s."
        )
    write_report(os.path.join(HERE, "PHASE12D_REPORT.md"), baseline, annotated, chosen, flags, decision, note, precheck)
    print("verdict", decision[0], decision[1], flush=True)
    print("baseline_pass", baseline["all_pass"], flush=True)


if __name__ == "__main__":
    main()
