"""
run_n1_observer.py
==================

PHASE N1 — observer / archiver (EXECUTION).

Runs the pre-registered 102-condition set of
`PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2):
    §4.2    core C01–C25
    §4.2.1  expansion X01–X37, D01–D08, T01–T16, S01–S08
    §4.4    history-contrast H01–H04 (4 pairs × 2 runs)
Total = 25 + 37 + 8 + 16 + 8 + 8 = 102 runs.

The FROZEN substrate (`java_faithful_substrate.Grid`) is NOT modified.  Conditioning is applied
ONLY through the normal HARVEST impulse path — the exact quantity the production env deposits:
    ext[(x,y)]       += impulse_magnitude (0.037)     (per active source, per step)
    ext_blocks[(x,y)] += 1.0
one `grid.integrate` call per step.  No readout (SCFR) and no resource coupling are active.

SELF-VERIFICATION: the core condition C10 ({(4,8),(8,8),(12,8)}, 300 each, τ_C) is byte-for-byte
the Phase 11C "T1" run.  Its window-M + final-state SHA-256 digest must equal the stored
`phase11c_threesource.json` digest, proving this archiver reproduces the frozen apparatus exactly.

OUTPUT (written once, at end-of-run):
    n1_observer.npz     — per-window full state (binary float64) for all 102 runs
    n1_conditions.json  — labels / metadata / per-run digests / integrity
    n1_observer.log     — console transcript
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from itertools import combinations

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from java_faithful_substrate import Grid, JParams  # noqa: E402

# --------------------------------------------------------------------------------------------------
# Frozen constants (identical to the 11B/11C apparatus)
# --------------------------------------------------------------------------------------------------
W, H = 16, 16
T_C = 300
T_R = 100
T_TOTAL = T_C + T_R          # 400
DW = 25                      # window stride -> 16 windows
IMPULSE = 0.037              # unchanged impulse magnitude
N_WIN = T_TOTAL // DW        # 16

STATE_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                "transport", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                "activationExposure", "flowExposure", "extentE")
WIN_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")
ACC_FIELDS = ("memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
              "activationExposure", "flowExposure", "extentE")

H_POOL = [2, 4, 6, 8, 10, 12, 14]          # pair/triple pool (§4.2.1 X09–X37)
X1_SITES = [2, 3, 4, 6, 8, 10, 12, 14]     # §4.2.1 X01–X08 count-1 sites (8)
YROW = 8


# --------------------------------------------------------------------------------------------------
# Condition construction helpers
# --------------------------------------------------------------------------------------------------
def _span(a: int, b: int) -> set:
    return set(range(a, b))


def _duty(E: int, L: int, offset: int = 0) -> set:
    """Spread exactly E active steps as evenly as possible over [offset, offset+L)."""
    steps = set()
    prev = 0
    for i in range(L):
        cur = (i + 1) * E // L
        if cur > prev:
            steps.add(offset + i)
        prev = cur
    return steps


def _orient(sites):
    xs = [x for x, y in sites]
    ys = [y for x, y in sites]
    if all(y == YROW for y in ys):
        return "H"
    if all(x == y for x, y in sites):
        return "D"
    if all(x + y == W for x, y in sites):
        return "A"
    if len(set(xs)) == 1:
        return "V"
    if len(set(ys)) == 1:
        return "Hrow"
    return "mixed"


def _mk(cid, sites, active, timing, family):
    E = [len(a) for a in active]
    equal = len(set(E)) == 1
    return {
        "id": cid,
        "family": family,
        "sites": [tuple(s) for s in sites],
        "active": active,
        "E": E,
        "n_src": len(sites),
        "orient": _orient([tuple(s) for s in sites]),
        "timing": timing,
        "strength": "equal" if equal else "unequal",
    }


def _concurrent_equal(sites, family, cid, E_per=None, timing="tC"):
    """All sources active every step over [0,300) (E=300), or duty-spread to E_per."""
    if E_per is None:
        active = [_span(0, T_C) for _ in sites]
    else:
        active = [_duty(E, T_C) for E in E_per]
    return _mk(cid, sites, active, timing, family)


def _sequential(sites, family, cid):
    """τ_Q: source k active over its disjoint segment [k·300/n,(k+1)·300/n)."""
    n = len(sites)
    L = T_C // n
    active = [_span(k * L, (k + 1) * L) for k in range(n)]
    return _mk(cid, sites, active, "tQ", family)


def _staggered(sites, family, cid):
    """τ_G: source k active over [k·100, k·100+300) ∩ [0,T)."""
    active = [_span(k * 100, min(k * 100 + 300, T_TOTAL)) for k in range(len(sites))]
    return _mk(cid, sites, active, "tG", family)


def build_conditions():
    conds = []

    # ---- §4.2 core C01–C25 ----------------------------------------------------------------
    for i, s in enumerate([(4, 8), (8, 8), (12, 8)]):
        conds.append(_concurrent_equal([s], "C", f"C{i+1:02d}"))
    for i, pr in enumerate([[(4, 8), (8, 8)], [(8, 8), (12, 8)], [(2, 8), (8, 8)],
                            [(6, 8), (12, 8)], [(4, 8), (12, 8)], [(2, 8), (14, 8)]]):
        conds.append(_concurrent_equal(pr, "C", f"C{i+4:02d}"))
    conds.append(_concurrent_equal([(4, 8), (8, 8), (12, 8)], "C", "C10"))
    conds.append(_concurrent_equal([(2, 8), (8, 8), (14, 8)], "C", "C11"))
    for i, pr in enumerate([[(4, 4), (8, 8)], [(8, 8), (12, 12)], [(4, 12), (8, 8)], [(8, 8), (12, 4)]]):
        conds.append(_concurrent_equal(pr, "C", f"C{i+12:02d}"))
    conds.append(_concurrent_equal([(4, 4), (8, 8), (12, 12)], "C", "C16"))
    conds.append(_concurrent_equal([(4, 12), (8, 8), (12, 4)], "C", "C17"))
    conds.append(_concurrent_equal([(4, 8), (8, 8)], "C", "C18"))
    conds.append(_concurrent_equal([(4, 8), (8, 8)], "C", "C19", E_per=[300, 150]))
    conds.append(_concurrent_equal([(4, 8), (8, 8)], "C", "C20", E_per=[150, 300]))
    conds.append(_concurrent_equal([(4, 8), (8, 8)], "C", "C21", E_per=[225, 225]))
    conds.append(_sequential([(4, 8), (8, 8)], "C", "C22"))
    conds.append(_staggered([(4, 8), (8, 8)], "C", "C23"))
    conds.append(_sequential([(4, 8), (8, 8), (12, 8)], "C", "C24"))
    conds.append(_staggered([(4, 8), (8, 8), (12, 8)], "C", "C25"))

    # ---- §4.2.1 expansion X / D / T / S ----------------------------------------------------
    # X01–X08  count-1 (8 explicit sites per §4.2.1)
    for i, x in enumerate(X1_SITES):
        conds.append(_concurrent_equal([(x, YROW)], "X", f"X{i+1:02d}"))
    # X09–X29  all 21 count-2 pairs of the H-pool
    for i, (a, b) in enumerate(combinations(H_POOL, 2)):
        conds.append(_concurrent_equal([(a, YROW), (b, YROW)], "X", f"X{i+9:02d}"))
    # X30–X37  eight count-3 triples
    triples = [[2, 6, 10], [4, 8, 12], [2, 8, 14], [6, 10, 14],
               [2, 4, 6], [8, 10, 12], [4, 8, 14], [2, 6, 12]]
    for i, tr in enumerate(triples):
        conds.append(_concurrent_equal([(x, YROW) for x in tr], "X", f"X{i+30:02d}"))
    # D01–D08  orientation
    d_pairs = [[(4, 4), (8, 8)], [(8, 8), (12, 12)], [(4, 12), (8, 8)], [(8, 8), (12, 4)],
               [(4, 4), (4, 12)], [(12, 12), (12, 4)], [(4, 4), (12, 4)], [(4, 12), (12, 12)]]
    for i, pr in enumerate(d_pairs):
        conds.append(_concurrent_equal(pr, "D", f"D{i+1:02d}"))
    # T01–T16  timing (8 site-sets × {τ_Q, τ_G})
    t_sets = [[(4, 8), (8, 8)], [(8, 8), (12, 8)], [(4, 8), (12, 8)], [(2, 8), (8, 8)],
              [(6, 8), (12, 8)], [(2, 8), (14, 8)], [(4, 8), (8, 8), (12, 8)], [(2, 8), (8, 8), (14, 8)]]
    tid = 1
    for pr in t_sets:
        conds.append(_sequential(pr, "T", f"T{tid:02d}")); tid += 1
        conds.append(_staggered(pr, "T", f"T{tid:02d}")); tid += 1
    # S01–S08  strength
    s_sets = [[(4, 8), (8, 8)], [(8, 8), (12, 8)], [(4, 8), (12, 8)], [(2, 8), (8, 8)]]
    for i, pr in enumerate(s_sets):
        conds.append(_concurrent_equal(pr, "S", f"S{i+1:02d}", E_per=[300, 150]))
    for i, pr in enumerate(s_sets):
        conds.append(_concurrent_equal(pr, "S", f"S{i+5:02d}", E_per=[150, 300]))

    # ---- §4.4 history-contrast H01–H04 (4 pairs × 2 runs) ----------------------------------
    def hpair(pid, site_a, act_a, site_b, act_b):
        conds.append(_mk(f"{pid}-a", site_a, act_a, "Hset", "H"))
        conds.append(_mk(f"{pid}-b", site_b, act_b, "Hset", "H"))

    hpair("H01", [(4, 8), (8, 8)], [_span(0, 300), _span(0, 300)],
                 [(4, 8), (8, 8)], [_span(100, 400), _span(100, 400)])
    hpair("H02", [(8, 8)], [_span(0, 300)],
                 [(8, 8)], [set(range(0, 150)) | set(range(250, 400))])
    hpair("H03", [(4, 8), (8, 8)], [_span(0, 150), _span(150, 300)],
                 [(4, 8), (8, 8)], [_span(150, 300), _span(0, 150)])
    hpair("H04", [(4, 8), (8, 8), (12, 8)], [_span(0, 100), _span(0, 100), _span(0, 100)],
                 [(4, 8), (8, 8), (12, 8)], [_span(0, 100), _span(100, 200), _span(200, 300)])
    return conds


# --------------------------------------------------------------------------------------------------
# Runner
# --------------------------------------------------------------------------------------------------
def _field_arr(grid, name):
    return np.array([[getattr(grid.states[(x, y)], name) for x in range(W)] for y in range(H)],
                    dtype=np.float64)


def _digest_array(a: np.ndarray) -> str:
    h = hashlib.sha256()
    for v in np.asarray(a, dtype=np.float64).ravel():
        h.update(f"{v:.17g}".encode())
    return h.hexdigest()


def _digest_state(states: dict) -> str:
    h = hashlib.sha256()
    for pos in sorted(states.keys()):
        st = states[pos]
        for f in STATE_FIELDS:
            h.update(f"{float(getattr(st, f)):.17g}".encode())
    return h.hexdigest()


def run_condition(c):
    coords = [(x, y) for x in range(W) for y in range(H)]
    grid = Grid(coords, JParams())
    win_steps = list(range(DW, T_TOTAL + 1, DW))
    wt = set(win_steps)

    M_w, A_w, D_w, B_w, S_w, ACC_w = [], [], [], [], [], []
    for si in range(T_TOTAL):
        ext, extb = {}, {}
        for k, s in enumerate(c["sites"]):
            if si in c["active"][k]:
                ext[s] = ext.get(s, 0.0) + IMPULSE
                extb[s] = extb.get(s, 0.0) + 1.0
        grid.integrate(lambda p: ext.get(p, 0.0), lambda p: extb.get(p, 0.0))
        if (si + 1) in wt:
            M_w.append(_field_arr(grid, "memory"))
            A_w.append(_field_arr(grid, "activation"))
            D_w.append(_field_arr(grid, "fieldDepth"))
            B_w.append(_field_arr(grid, "baseline"))
            S_w.append(_field_arr(grid, "structuralResistance"))
            ACC_w.append(np.stack([_field_arr(grid, f) for f in ACC_FIELDS], axis=-1))

    final_states = {p: st.copy() for p, st in grid.states.items()}
    final_full = np.array([[[getattr(grid.states[(x, y)], f) for f in STATE_FIELDS]
                            for x in range(W)] for y in range(H)], dtype=np.float64)
    digest = hashlib.sha256(
        ("|".join(_digest_array(M) for M in M_w) + "|" + _digest_state(final_states)).encode()
    ).hexdigest()

    return {
        "M_w": np.stack(M_w), "A_w": np.stack(A_w), "D_w": np.stack(D_w),
        "B_w": np.stack(B_w), "S_w": np.stack(S_w), "ACC_w": np.stack(ACC_w),
        "final_full": final_full, "digest": digest, "window_steps": win_steps,
        "n_impulse": [len(a) for a in c["active"]],
    }


def main():
    t0 = time.time()
    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    conds = build_conditions()
    assert len(conds) == 102, f"expected 102 conditions, built {len(conds)}"
    ids = [c["id"] for c in conds]
    assert len(set(ids)) == 102, "duplicate condition ids"

    log("=" * 118)
    log("PHASE N1 — observer/archiver — 102 pre-registered conditions (frozen substrate, readout OFF)")
    log("=" * 118)
    log(f"  conditions built: {len(conds)}  (C=25 X=37 D=8 T=16 S=8 H=8)")

    # ---- self-verification: C10 must reproduce the Phase 11C T1 digest ----------------------
    c10 = next(c for c in conds if c["id"] == "C10")
    res10 = run_condition(c10)
    ref_digest = None
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "phase11c_threesource.json")) as f:
            ref_digest = json.load(f)["conditions"]["T1"]["digest"]
    except Exception as e:  # pragma: no cover
        ref_digest = None
        log(f"  [warn] could not load 11C reference digest: {e}")
    digest_match = bool(ref_digest is not None and res10["digest"] == ref_digest)
    log(f"  self-check C10 vs 11C-T1 : {'MATCH' if digest_match else 'MISMATCH'}"
        f"  mine={res10['digest'][:16]} ref={(ref_digest or 'NA')[:16]}")

    # ---- integrity reductions ---------------------------------------------------------------
    try:
        from run_phase11c_threesource import r0_port_identity, r2_zero_impulse_noop
        r0 = r0_port_identity()
        r2 = r2_zero_impulse_noop()
    except Exception as e:  # pragma: no cover
        r0 = {"status": f"UNAVAILABLE ({e})"}
        r2 = {"status": f"UNAVAILABLE ({e})"}
    log(f"  R-0 port identity (stored refs) : {r0.get('status')}"
        f"  (max|d|={r0.get('overall_max_abs_delta', 'n/a')})")
    log(f"  R-2 zero-impulse no-op          : {r2.get('status')}"
        f"  (max d from init={r2.get('max_delta_from_initial', 'n/a')})")

    # ---- full run ---------------------------------------------------------------------------
    log("\n[RUN] executing 102 conditions ...")
    Ma = np.empty((102, N_WIN, H, W)); Aa = np.empty_like(Ma); Da = np.empty_like(Ma)
    Ba = np.empty_like(Ma); Sa = np.empty_like(Ma)
    ACCa = np.empty((102, N_WIN, H, W, len(ACC_FIELDS)))
    FIN = np.empty((102, H, W, len(STATE_FIELDS)))
    digests = {}
    for i, c in enumerate(conds):
        r = res10 if c["id"] == "C10" else run_condition(c)   # reuse the self-check C10 result
        Ma[i] = r["M_w"]; Aa[i] = r["A_w"]; Da[i] = r["D_w"]; Ba[i] = r["B_w"]; Sa[i] = r["S_w"]
        ACCa[i] = r["ACC_w"]; FIN[i] = r["final_full"]; digests[c["id"]] = r["digest"]
        if (i + 1) % 10 == 0 or i == 101:
            log(f"    [{i+1:3d}/102] {c['id']:>6}  E={c['E']}  "
                f"peakM={Ma[i, -1].max():.5f}  ({time.time()-t0:.1f}s)")

    # ---- determinism re-run on a representative condition -----------------------------------
    rr = run_condition(c10)
    det10 = bool(rr["digest"] == digests["C10"])

    # ---- persist ----------------------------------------------------------------------------
    here = os.path.dirname(os.path.abspath(__file__))
    np.savez_compressed(os.path.join(here, "n1_observer.npz"),
                        M_w=Ma, A_w=Aa, D_w=Da, B_w=Ba, S_w=Sa, ACC_w=ACCa,
                        final_full=FIN, acc_fields=np.array(ACC_FIELDS),
                        win_fields=np.array(WIN_FIELDS), state_fields=np.array(STATE_FIELDS))

    meta = {
        "protocol": "PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md",
        "protocol_version": "1.2",
        "grid": [W, H], "impulse_magnitude": IMPULSE, "T_c": T_C, "T_r": T_R,
        "T_total": T_TOTAL, "dw": DW, "n_windows": N_WIN,
        "n_conditions": len(conds),
        "condition_ids": ids,
        "conditions": [{"id": c["id"], "family": c["family"], "sites": [list(s) for s in c["sites"]],
                        "E": c["E"], "n_src": c["n_src"], "orient": c["orient"],
                        "timing": c["timing"], "strength": c["strength"]} for c in conds],
        "digests": digests,
        "self_check_C10_vs_11C_T1": {"match": digest_match, "mine": digests["C10"],
                                     "ref": ref_digest},
        "determinism_C10": {"identical": det10},
        "integrity": {"R0_port_identity": r0, "R2_zero_impulse_noop": r2},
        "note": ("Substrate frozen; conditioning via HARVEST impulse path only (0.037); "
                 "readout OFF; per-window full state archived."),
    }
    with open(os.path.join(here, "n1_conditions.json"), "w") as f:
        json.dump(meta, f, indent=2, default=float)
    with open(os.path.join(here, "n1_observer.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")

    log(f"\n  self-check C10 vs 11C-T1 : {'MATCH' if digest_match else 'MISMATCH'}")
    log(f"  determinism C10 re-run   : {'IDENTICAL' if det10 else 'DIVERGED'}")
    log(f"  elapsed {time.time()-t0:.1f}s ; wrote n1_observer.npz + n1_conditions.json + n1_observer.log")
    print("\nWrote n1_observer.npz + n1_conditions.json + n1_observer.log")


if __name__ == "__main__":
    main()
