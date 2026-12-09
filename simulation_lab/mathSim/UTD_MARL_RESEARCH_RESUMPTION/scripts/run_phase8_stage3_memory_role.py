"""
run_phase8_stage3_memory_role.py
================================

PHASE 8 — Stage 3: does persistent environmental memory (M) perform a genuine ECOLOGICAL
function that benefits an INDEPENDENT receiver?

Narrowly scoped, per owner authorization:
  * Do NOT change the impulse model.  Baseline impulse is preserved (impulse_magnitude applied
    unconditionally on HARVEST); no Stage-2 impulse/dwell machinery is present.
  * The substrate is FROZEN.  All field dynamics go through java_faithful_substrate.Grid.integrate.
  * The ONLY new mechanism is the W2 succession-fertility coupling in `Stage3Env` (env-side
    resource bookkeeping), default-OFF and bit-identical when off (AC-V).

CONTROLLED PRODUCER -> RECEIVER EXPERIMENT
------------------------------------------
  Producer : `patrol_dwell10` (an ESTABLISHED trace-producer: Phase-6 peak M ~ 0.031), run for
             PRODUCER_STEPS with coupling OFF, so the hand-off state is IDENTICAL across all
             conditions.  M develops only through the established substrate mechanism.
  Hand-off : the producer leaves; its substrate footprint (M, A, D, B, S) and resource depletion
             persist.  This is frozen as the receiver's starting environment.
  Receiver : an INDEPENDENT agent (frozen scripted policy; no training this stage) encounters the
             environment over RECEIVER_STEPS.  The succession coupling is switched ON during the
             receiver segment only, so the ONLY difference between conditions is what the receiver
             "sees" ecologically.
  Outcome  : the receiver's TASK-LEVEL reward (harvest).  Crucially we ask whether the receiver
             benefits from the PRODUCER's trace -- not whether the producer benefited from its own
             modification.

SIX CONDITIONS (owned programme list)
-------------------------------------
  intact           coupling ON, M_eff = real M                     (full succession)
  m_ablation       coupling ON, M_eff = 0                          (M removed from the coupling)
  sham_m           coupling ON, M_eff = spatial permutation of M   (same multiset, no pattern)
  fresh            no producer, coupling OFF, pristine resource    (reference)
  resource_matched coupling ON, M_eff = uniform(field mean M)      (same aggregate fertility, no pattern)
  position_matched intact coupling, receiver starts at argmax-M    (location control)

The intact/m_ablation/sham_m/fresh/resource_matched rows are each run over ALL 16 grid cells as
receiver start positions (16 deterministic replicates).  position_matched is read as the
(intact - m_ablation) contrast restricted to the argmax-M start cell.

FIVE MEASUREMENT LEVELS (never conflated)
-----------------------------------------
  1 production  : peak M / M at hand-off (did the producer create M?)
  2 persistence : M surviving to receiver arrival (does M outlast the producer?)
  3 detection   : resource the receiver actually encounters (window resource)
  4 behaviour   : receiver action distribution; TV(intact, m_ablation)
  5 reward      : receiver task-level reward (harvest units)

RESOURCE ACCOUNTING: total standing resource at start / hand-off / end + harvested, so the
coupling cannot be mistaken for an unbounded faucet (it is bounded by the saturating g() and the
capacity cap initial*(1+kappa_M)).

Output: stage3_memory_role.json
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402
from phase8_stage3_env import Stage3Env, verify_baseline_equivalence_stage3  # noqa: E402
from run_phase6_stageB_production import make_policy, _patrol, W, H  # noqa: E402
from run_phase8_stage2_interaction import _myopic_dwell  # noqa: E402

# --------------------------------------------------------------------------------------------
PRODUCER_STEPS = 500      # matches the established Phase-6 Stage-B producer trajectory length
RECEIVER_STEPS = 250
DT_SECONDS = 0.25
PRODUCER_POLICY = "patrol_dwell10"
PRODUCER_DWELL = 10
TRACE_LEVEL = 0.01

# Registered W2 operating point (pre-registered BEFORE running; saturation + cap are explicit).
KAPPA_CAP = 1.0        # capacity boost  (x2 at saturation)
KAPPA_REGEN = 1.0      # regen-rate boost (x2 at saturation)
M_REF = 0.05           # g(M) = M / (M + M_ref); saturates near trace-scale M
KAPPA_SWEEP = [0.0, 0.5, 1.0, 2.0, 5.0]

RECEIVER_PRIMARY = "resource_greedy"      # realistic mobile forager (mirrors PPO/harvest agents)
RECEIVER_SECONDARY = "myopic_dwell"       # dwell-seeking forager
ALL_CELLS = [(x, y) for x in range(W) for y in range(H)]

CONDITIONS = {
    "intact":           dict(coupling=True,  cinput="real",    producer=True,  positions="all"),
    "m_ablation":       dict(coupling=True,  cinput="zero",    producer=True,  positions="all"),
    "sham_m":           dict(coupling=True,  cinput="shuffle", producer=True,  positions="all"),
    "fresh":            dict(coupling=False, cinput="real",    producer=False, positions="all"),
    "resource_matched": dict(coupling=True,  cinput="uniform", producer=True,  positions="all"),
    "position_matched": dict(coupling=True,  cinput="real",    producer=True,  positions="hotspot"),
}
CONDITION_ORDER = list(CONDITIONS.keys())


def _policy(name: str):
    if name == "myopic_dwell":
        return _myopic_dwell
    return make_policy(name)


# --------------------------------------------------------------------------------------------
def run_producer(steps: int = PRODUCER_STEPS) -> dict:
    """Deterministic producer segment with coupling OFF.  Returns a DEEP snapshot of the hand-off
    environment (substrate states + resource depletion) plus characterisation.  The snapshot is
    reused by every receiver run so the hand-off state is IDENTICAL across all conditions."""
    env = Stage3Env(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0)   # coupling off
    env.reset()
    peak_M = 0.0
    tot_yield = 0.0
    for t in range(steps):
        a = _patrol(env, t, PRODUCER_DWELL)
        env.step([a])
        if a == HARVEST:
            tot_yield += env.last_records[0]["yield"]
        peak_M = max(peak_M, float(env.real_M_field().max()))
    m_field = env.real_M_field()
    hot_y, hot_x = np.unravel_index(int(np.argmax(m_field)), m_field.shape)
    return {
        "states": {pos: st.copy() for pos, st in env.grid.states.items()},   # frozen hand-off
        "resource": env.resource.copy(),
        "peak_M": peak_M,
        "handoff_M_max": float(m_field.max()),
        "handoff_M_map": [[float(m_field[y, x]) for x in range(W)] for y in range(H)],
        "handoff_resource_total": float(env.resource.sum()),
        "producer_yield": float(tot_yield),
        "hotspot": (int(hot_x), int(hot_y)),
    }


# --------------------------------------------------------------------------------------------
def run_receiver(prod: dict | None, start_pos, receiver_name: str, cond: dict,
                 kappas=(KAPPA_CAP, KAPPA_REGEN, M_REF), shuffle_seed: int = 1,
                 steps: int = RECEIVER_STEPS) -> dict:
    kcap, kreg, mref = kappas
    coupling_on = cond["coupling"] and (kcap > 0.0 or kreg > 0.0)
    renv = Stage3Env(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0,
                     memory_coupling=("succession_fertility" if coupling_on else "off"),
                     coupling_input=cond["cinput"],
                     coupling_kappa_cap=(kcap if coupling_on else 0.0),
                     coupling_kappa_regen=(kreg if coupling_on else 0.0),
                     coupling_M_ref=mref,
                     coupling_shuffle_seed=shuffle_seed)
    renv.reset()
    if prod is not None:
        renv.grid.states = {pos: st.copy() for pos, st in prod["states"].items()}  # fresh copy
        renv.resource = prod["resource"].copy()                                     # fresh copy
    renv.pos = [start_pos]
    renv.t = 0
    np.random.seed(0)

    pol = _policy(receiver_name)
    reward = 0.0
    harvested = 0.0
    n_harvest = 0
    n_moves = 0
    action_counts = np.zeros(6)
    window_res, own_res = [], []
    prev = renv.pos[0]
    res_start_total = float(renv.resource.sum())
    for t in range(steps):
        a = pol(renv, t)
        _, rew, _, _ = renv.step([a])
        rec = renv.last_records[0]
        reward += rew[0]
        action_counts[a] += 1
        if a == HARVEST:
            harvested += rec["yield"]
            n_harvest += 1
        x, y = renv.pos[0]
        if renv.pos[0] != prev:
            n_moves += 1
        prev = renv.pos[0]
        own_res.append(float(renv.resource[y, x]))
        nb = [float(renv.resource[y, x])]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H:
                nb.append(float(renv.resource[ny, nx]))
        window_res.append(float(np.mean(nb)))

    m_end = renv.real_M_field()
    return {
        "receiver": receiver_name, "start": list(start_pos),
        "receiver_reward": float(reward),
        "receiver_harvest_units": float(harvested),
        "n_harvest": int(n_harvest), "n_moves": int(n_moves),
        "action_counts": action_counts.tolist(),
        "mean_window_resource": float(np.mean(window_res)),
        "mean_own_resource": float(np.mean(own_res)),
        "res_total_start": res_start_total,
        "res_total_end": float(renv.resource.sum()),
        "end_M_max": float(m_end.max()),
    }


# --------------------------------------------------------------------------------------------
def _agg(runs, keys):
    out = {}
    for k in keys:
        v = np.array([r[k] for r in runs], dtype=float)
        out[k] = {"mean": float(v.mean()), "std": float(v.std()),
                  "min": float(v.min()), "max": float(v.max())}
    return out


RECV_KEYS = ["receiver_reward", "receiver_harvest_units", "n_moves", "mean_window_resource",
             "mean_own_resource", "end_M_max"]


def _agg_actions(runs):
    ac = np.sum([r["action_counts"] for r in runs], axis=0)
    p = ac / max(1.0, ac.sum())
    return {"counts": ac.tolist(), "dist": p.tolist()}


def tv(p, q):
    p = np.asarray(p, dtype=float); q = np.asarray(q, dtype=float)
    return float(0.5 * np.sum(np.abs(p - q)))


def run_condition(cond_name, receiver_name, kappas=(KAPPA_CAP, KAPPA_REGEN, M_REF),
                  positions="all", hotspot=(2, 2), handoff=None) -> dict:
    cond = CONDITIONS[cond_name]
    if positions == "hotspot":
        starts = [tuple(hotspot)]
    else:
        starts = ALL_CELLS
    if cond["producer"] and handoff is None:
        handoff = run_producer()          # produced ONCE; identical for every start cell
    runs = []
    for idx, pos in enumerate(starts):
        prod = handoff if cond["producer"] else None
        r = run_receiver(prod, pos, receiver_name, cond, kappas=kappas, shuffle_seed=idx + 1)
        runs.append(r)
    agg = _agg(runs, RECV_KEYS)
    agg["action_selection"] = _agg_actions(runs)
    agg["n_runs"] = len(runs)
    return {"condition": cond_name, "receiver": receiver_name, "runs": runs, "agg": agg}


# --------------------------------------------------------------------------------------------
def kappa_sweep(receiver_name, kappas_list=None) -> list:
    kappas_list = kappas_list or KAPPA_SWEEP
    rows = []
    for k in kappas_list:
        intact = run_condition("intact", receiver_name, kappas=(k, k, M_REF))
        ablat = run_condition("m_ablation", receiver_name, kappas=(k, k, M_REF))
        gap = np.array([a["receiver_reward"] - b["receiver_reward"]
                        for a, b in zip(intact["runs"], ablat["runs"])], dtype=float)
        harv_gap = np.array([a["receiver_harvest_units"] - b["receiver_harvest_units"]
                             for a, b in zip(intact["runs"], ablat["runs"])], dtype=float)
        rows.append({
            "kappa": k,
            "intact_mean_reward": intact["agg"]["receiver_reward"]["mean"],
            "ablation_mean_reward": ablat["agg"]["receiver_reward"]["mean"],
            "intact_mean_harvest": intact["agg"]["receiver_harvest_units"]["mean"],
            "ablation_mean_harvest": ablat["agg"]["receiver_harvest_units"]["mean"],
            "reward_gap_mean": float(gap.mean()), "reward_gap_std": float(gap.std()),
            "harvest_gap_mean": float(harv_gap.mean()), "harvest_gap_std": float(harv_gap.std()),
            "n_positive_harvest_gap": int(np.sum(harv_gap > 0)),
            "n_runs": len(gap),
        })
    return rows


# --------------------------------------------------------------------------------------------
def main():
    out = {"config": {
        "grid": [W, H], "producer_steps": PRODUCER_STEPS, "receiver_steps": RECEIVER_STEPS,
        "dt_seconds": DT_SECONDS, "producer_policy": PRODUCER_POLICY, "trace_level": TRACE_LEVEL,
        "registered_W2": {"kappa_cap": KAPPA_CAP, "kappa_regen": KAPPA_REGEN, "M_ref": M_REF},
        "kappa_sweep": KAPPA_SWEEP,
        "receivers": [RECEIVER_PRIMARY, RECEIVER_SECONDARY],
        "conditions": {k: {kk: vv for kk, vv in v.items()} for k, v in CONDITIONS.items()},
        "note": "Substrate frozen; impulse baseline preserved; coupling applied to the RECEIVER "
                "segment only so the hand-off state is identical across conditions.",
    }, "acv": {}, "producer": {}, "conditions": [], "kappa_sweep": {}, "acceptance": {}}

    out["acv"] = verify_baseline_equivalence_stage3()

    # ---- producer characterisation (production + persistence level) ----
    prod = run_producer()
    out["producer"] = {
        "peak_M": prod["peak_M"], "handoff_M_max": prod["handoff_M_max"],
        "handoff_M_map": prod["handoff_M_map"],
        "handoff_resource_total": prod["handoff_resource_total"],
        "producer_yield": prod["producer_yield"], "hotspot": list(prod["hotspot"]),
        "pristine_resource_total": float(100.0 * W * H),
    }
    hotspot = prod["hotspot"]

    # ---- condition matrix for both receivers (single shared hand-off) ----
    for receiver_name in (RECEIVER_PRIMARY, RECEIVER_SECONDARY):
        for cond_name in CONDITION_ORDER:
            positions = CONDITIONS[cond_name]["positions"]
            res = run_condition(cond_name, receiver_name, positions=positions,
                                hotspot=hotspot, handoff=prod)
            out["conditions"].append(res)

    # ---- paired causal contrasts (primary receiver) ----
    def get(cond, recv=RECEIVER_PRIMARY):
        for c in out["conditions"]:
            if c["condition"] == cond and c["receiver"] == recv:
                return c
        return None

    def paired(base, ctrl, key="receiver_reward", recv=RECEIVER_PRIMARY):
        a, b = get(base, recv), get(ctrl, recv)
        d = np.array([x[key] - y[key] for x, y in zip(a["runs"], b["runs"])], dtype=float)
        return {"base": base, "control": ctrl, "key": key, "mean_diff": float(d.mean()),
                "std_diff": float(d.std()), "n_positive": int(np.sum(d > 0)),
                "n_zero": int(np.sum(d == 0)), "n_negative": int(np.sum(d < 0)), "n": len(d)}

    contrasts = {
        "intact_minus_ablation_reward": paired("intact", "m_ablation", "receiver_reward"),
        "intact_minus_ablation_harvest": paired("intact", "m_ablation", "receiver_harvest_units"),
        "intact_minus_sham_reward": paired("intact", "sham_m", "receiver_reward"),
        "intact_minus_resource_matched_reward": paired("intact", "resource_matched", "receiver_reward"),
        "intact_minus_fresh_reward": paired("intact", "fresh", "receiver_reward"),
        "position_matched_minus_ablation_at_hotspot_reward": None,  # filled below
    }

    # position-matched read: intact@hotspot vs m_ablation@hotspot
    pos_int = run_condition("intact", RECEIVER_PRIMARY, positions="hotspot", hotspot=hotspot,
                            handoff=prod)
    pos_abl = run_condition("m_ablation", RECEIVER_PRIMARY, positions="hotspot", hotspot=hotspot,
                            handoff=prod)
    dpos = pos_int["runs"][0]["receiver_reward"] - pos_abl["runs"][0]["receiver_reward"]
    contrasts["position_matched_minus_ablation_at_hotspot_reward"] = {
        "hotspot": list(hotspot),
        "intact_reward": pos_int["runs"][0]["receiver_reward"],
        "ablation_reward": pos_abl["runs"][0]["receiver_reward"],
        "reward_diff": float(dpos),
    }
    out["position_matched"] = {"intact": pos_int, "m_ablation": pos_abl}

    # ---- behaviour (action-distribution TV, primary receiver) ----
    def dist(cond):
        return get(cond)["agg"]["action_selection"]["dist"]

    behavior = {
        "TV_intact_vs_ablation": tv(dist("intact"), dist("m_ablation")),
        "TV_intact_vs_fresh": tv(dist("intact"), dist("fresh")),
        "TV_intact_vs_sham": tv(dist("intact"), dist("sham_m")),
        "TV_intact_vs_resource_matched": tv(dist("intact"), dist("resource_matched")),
    }

    # ---- detection level: resource the receiver sees (primary) ----
    detection = {
        "mean_window_resource": {c: get(c)["agg"]["mean_window_resource"]["mean"]
                                 for c in CONDITION_ORDER},
        "mean_own_resource": {c: get(c)["agg"]["mean_own_resource"]["mean"]
                              for c in CONDITION_ORDER},
    }

    # ---- resource accounting (primary) ----
    resource_acct = {
        "pristine_total": out["producer"]["pristine_resource_total"],
        "handoff_total": out["producer"]["handoff_resource_total"],
        "producer_yield": out["producer"]["producer_yield"],
        "per_condition": {c: {
            "res_total_start_mean": float(np.mean([r["res_total_start"] for r in get(c)["runs"]])),
            "res_total_end_mean": float(np.mean([r["res_total_end"] for r in get(c)["runs"]])),
            "receiver_harvest_mean": get(c)["agg"]["receiver_harvest_units"]["mean"],
        } for c in CONDITION_ORDER},
        "capacity_bound_intact": float(100.0 * (1.0 + KAPPA_CAP)),
    }

    # ---- kappa sweep (primary) ----
    out["kappa_sweep"][RECEIVER_PRIMARY] = kappa_sweep(RECEIVER_PRIMARY)

    out["contrasts"] = contrasts
    out["behavior"] = behavior
    out["detection"] = detection
    out["resource_accounting"] = resource_acct

    # ---- acceptance judgement ----
    # Define the "advantage over ablation" for every M-bearing surrogate, so we can ask whether
    # the advantage requires M's REAL CONTENT (pattern) or merely its presence/magnitude.
    def adv_over_ablation(cond, key="receiver_reward"):
        c = get(cond)
        a = get("m_ablation")
        d = np.array([x[key] - y[key] for x, y in zip(c["runs"], a["runs"])], dtype=float)
        return float(d.mean())

    advantage = {
        "intact":          adv_over_ablation("intact"),
        "sham_m":          adv_over_ablation("sham_m"),
        "resource_matched": adv_over_ablation("resource_matched"),
    }
    ih = contrasts["intact_minus_ablation_harvest"]
    fr = contrasts["intact_minus_fresh_reward"]

    ac2 = ih["mean_diff"] > 0 and ih["n_positive"] >= ih["n"] * 0.75   # sized & mostly positive
    # AC-3: the advantage must require M's REAL pattern -> intact must beat the pattern-free sham.
    # If sham reproduces (or exceeds) the advantage, the benefit is not attributable to M's content.
    ac3 = advantage["intact"] > advantage["sham_m"] + 1e-12 and advantage["sham_m"] >= -1e-9
    # AC-4: the advantage must survive the resource-matched (uniform-mean) control -> intact must
    # beat the flat-fertility surrogate.
    ac4 = advantage["intact"] > advantage["resource_matched"] + 1e-12
    # AC-5 : behaviour change above noise. Deterministic policy => noise floor is 0 (any nonzero
    # TV is a genuine response), so require TV > 0 strictly.
    ac5 = behavior["TV_intact_vs_ablation"] > 1e-9
    out["acceptance"] = {
        "advantage_over_ablation_reward": advantage,
        "AC-2_intact_over_ablation_sized_positive": bool(ac2),
        "AC-2_detail": {"harvest_gap_mean": ih["mean_diff"], "harvest_gap_std": ih["std_diff"],
                        "n_positive": ih["n_positive"], "n": ih["n"]},
        "AC-3_advantage_requires_M_pattern": bool(ac3),
        "AC-3_detail": {"advantage_intact": advantage["intact"],
                        "advantage_sham_m": advantage["sham_m"],
                        "intact_minus_sham_reward_mean": advantage["intact"] - advantage["sham_m"]},
        "AC-4_survives_resource_matched": bool(ac4),
        "AC-4_detail": {"advantage_intact": advantage["intact"],
                        "advantage_resource_matched": advantage["resource_matched"],
                        "intact_minus_resource_matched_reward_mean":
                            advantage["intact"] - advantage["resource_matched"]},
        "AC-5_behaviour_change": bool(ac5),
        "AC-5_detail": {"TV_intact_vs_ablation": behavior["TV_intact_vs_ablation"]},
        "intact_minus_fresh_reward_mean": fr["mean_diff"],
        "position_matched_reward_diff": contrasts[
            "position_matched_minus_ablation_at_hotspot_reward"]["reward_diff"],
        "OVERALL_role_established": bool(ac2 and ac3 and ac4),
        "criterion_statement": "M performs a defensible ecological role iff the receiver's task "
                               "reward is higher under intact M than under M-ablation (sized and "
                               "repeatable), the advantage REQUIRES M's real pattern (sham-M does "
                               "not reproduce it), and it survives resource-matched controls -- "
                               "WITHOUT any reward for touching M.",
    }

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "stage3_memory_role.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)

    # ---- console ----
    acv = out["acv"]
    print("=" * 118)
    print("PHASE 8 STAGE 3 — W2 successional fertility: does M benefit an INDEPENDENT receiver?")
    print("=" * 118)
    print(f"AC-V all-off bit-identical: {acv['all_off']['bit_identical']} | "
          f"coupling-on/kappa0 bit-identical: {acv['coupling_on_kappa0']['bit_identical']}")
    print(f"Producer({PRODUCER_POLICY}) peak_M={out['producer']['peak_M']:.5f} "
          f"handoff_M_max={out['producer']['handoff_M_max']:.5f} hotspot={hotspot} "
          f"handoff_res_total={out['producer']['handoff_resource_total']:.1f} "
          f"(pristine {out['producer']['pristine_resource_total']:.0f})")
    print(f"Registered W2: kappa_cap={KAPPA_CAP} kappa_regen={KAPPA_REGEN} M_ref={M_REF}; "
          f"capacity bound={resource_acct['capacity_bound_intact']:.0f}/cell\n")
    print(f"{'condition':>17} {'recv':>14} {'reward':>9} {'harv_units':>10} {'winres':>8} "
          f"{'moves':>6} {'endM':>8}")
    for c in out["conditions"]:
        a = c["agg"]
        print(f"{c['condition']:>17} {c['receiver']:>14} "
              f"{a['receiver_reward']['mean']:>9.3f} {a['receiver_harvest_units']['mean']:>10.3f} "
              f"{a['mean_window_resource']['mean']:>8.3f} {a['n_moves']['mean']:>6.1f} "
              f"{a['end_M_max']['mean']:>8.5f}")
    print("-" * 118)
    print("PAIRED CONTRASTS (primary receiver = resource_greedy, over 16 start cells):")
    for k in ("intact_minus_ablation_reward", "intact_minus_ablation_harvest",
              "intact_minus_sham_reward", "intact_minus_resource_matched_reward",
              "intact_minus_fresh_reward"):
        d = contrasts[k]
        print(f"  {k:>42}: mean={d['mean_diff']:+.4f} std={d['std_diff']:.4f} "
              f"pos={d['n_positive']}/{d['n']} neg={d['n_negative']}")
    pm = contrasts["position_matched_minus_ablation_at_hotspot_reward"]
    print(f"  {'position_matched (hotspot) reward diff':>42}: {pm['reward_diff']:+.4f} "
          f"(hotspot={tuple(pm['hotspot'])})")
    print(f"  behaviour TV(intact,ablation)={behavior['TV_intact_vs_ablation']:.6f}  "
          f"TV(intact,fresh)={behavior['TV_intact_vs_fresh']:.6f}")
    print("\nADVANTAGE OVER M-ABLATION (reward, primary receiver, mean over 16 starts):")
    for k, v in out["acceptance"]["advantage_over_ablation_reward"].items():
        print(f"  {k:>17}: {v:+.4f}")
    print("\nkappa sweep (primary):")
    print(f"  {'kappa':>6} {'intact_R':>9} {'abl_R':>9} {'gap_mean':>9} {'gap_std':>8} "
          f"{'harv_gap':>9} {'pos':>5}")
    for r in out["kappa_sweep"][RECEIVER_PRIMARY]:
        print(f"  {r['kappa']:>6.1f} {r['intact_mean_reward']:>9.3f} {r['ablation_mean_reward']:>9.3f} "
              f"{r['reward_gap_mean']:>+9.4f} {r['reward_gap_std']:>8.4f} "
              f"{r['harvest_gap_mean']:>+9.4f} {r['n_positive_harvest_gap']:>3}/{r['n_runs']}")
    acc = out["acceptance"]
    print("\nACCEPTANCE:")
    print(f"  AC-2 (intact>ablation, sized+repeatable): {acc['AC-2_intact_over_ablation_sized_positive']} "
          f"{acc['AC-2_detail']}")
    print(f"  AC-3 (advantage requires M's real pattern): {acc['AC-3_advantage_requires_M_pattern']} "
          f"{acc['AC-3_detail']}")
    print(f"  AC-4 (survives resource-matched):         {acc['AC-4_survives_resource_matched']} "
          f"{acc['AC-4_detail']}")
    print(f"  AC-5 (behaviour change):                  {acc['AC-5_behaviour_change']} "
          f"{acc['AC-5_detail']}")
    print(f"  OVERALL role established (AC2&AC3&AC4):   {acc['OVERALL_role_established']}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
