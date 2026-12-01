#!/usr/bin/env python3
"""Phase 4 quantitative analysis.

Reads only Phase 4 run artifacts and the frozen specifications. Writes derived
measurements under simulation_lab/reference/phase4/analysis/. It never modifies a
run, the baseline, production source, or any Phase 1-3 artifact.

Every metric is written as a long-form CSV row:
    family, arm, rep, metric, value, unit, note

Per-family metrics go to analysis/Fxx/metrics.csv. Acceptance decisions go to
analysis/Fxx/acceptance.csv and analysis/acceptance.csv. A family-level verdict
table is written to analysis/family_verdicts.csv.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
P4 = ROOT / "simulation_lab/reference/phase4"
RUNS = P4 / "runs"
ANALYSIS = P4 / "analysis"

NEUTRAL_S = 0.5
CLAMP_MAX = 4.0
DEPTH_DYNAMIC_MAX = 3.0
S_IMPULSE_THRESHOLD = 0.060
DT_SECONDS = 0.25
S_RECENTER_RATE = 1.0 / (6.0 * 3600.0 / DT_SECONDS)  # production per-step rate
TENSION_WEIGHTS = (0.40, 0.25, 0.20)

ROWS: list[dict] = []


def add(family, arm, rep, metric, value, unit="", note=""):
    if isinstance(value, (np.floating, np.integer)):
        value = value.item()
    if isinstance(value, str):
        stored = value
    elif value is None:
        stored = None
    else:
        try:
            stored = float(value)
            if not np.isfinite(stored):
                stored = value
        except (TypeError, ValueError):
            stored = value
    ROWS.append({
        "family": family, "arm": arm, "rep": rep, "metric": metric,
        "value": stored, "unit": unit, "note": note,
    })


def run_dir(family: str, arm: str, rep: int) -> Path:
    return RUNS / family / arm / f"rep{rep}"


def load(family: str, arm: str, rep: int = 1) -> pd.DataFrame:
    path = run_dir(family, arm, rep) / "trajectory.csv"
    if not path.is_file():
        raise FileNotFoundError(path)
    df = pd.read_csv(path)
    return df.sort_values(["integration_step", "chunk_x", "chunk_z"]).reset_index(drop=True)


def cell(df: pd.DataFrame, x: int, z: int) -> pd.DataFrame:
    return df[(df.chunk_x == x) & (df.chunk_z == z)].sort_values("integration_step")


def first_step(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.integration_step == df.integration_step.min()]


def last_step(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.integration_step == df.integration_step.max()]


def finite(x):
    return x is not None and np.isfinite(x)


def max_abs(series) -> float:
    s = pd.Series(series).dropna()
    return float(s.abs().max()) if len(s) else float("nan")


def fit_decay(t, y, asymptote=0.0):
    """Fit y = asymptote + C*exp(-rate*t). Returns (rate, half_life, r2, n)."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    dev = y - asymptote
    mask = np.isfinite(t) & np.isfinite(dev) & (np.abs(dev) > 1e-15)
    t, dev = t[mask], dev[mask]
    if len(t) < 8:
        return float("nan"), float("nan"), float("nan"), len(t)
    sign = np.sign(np.median(dev))
    if sign == 0:
        return float("nan"), float("nan"), float("nan"), len(t)
    z = np.log(np.abs(dev))
    slope, intercept = np.polyfit(t, z, 1)
    pred = slope * t + intercept
    ss_res = float(np.sum((z - pred) ** 2))
    ss_tot = float(np.sum((z - np.mean(z)) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    rate = -slope
    half = math.log(2.0) / rate if rate > 0 else float("nan")
    return float(rate), float(half), r2, int(len(t))


def monotone_fraction(values, direction=-1, tol=1e-12):
    v = np.asarray(pd.Series(values).dropna(), dtype=float)
    if len(v) < 2:
        return float("nan"), 0
    d = np.diff(v)
    ok = (d <= tol) if direction < 0 else (d >= -tol)
    return float(np.mean(ok)), int(np.sum(~ok))


def state_vectors(df):
    """Return ordered steps and a matrix of cell-state vectors [A,M,D,B,S]."""
    keys = ["A", "M", "D", "B", "S"]
    steps = sorted(df.integration_step.unique())
    cells = sorted({(int(x), int(z)) for x, z in zip(df.chunk_x, df.chunk_z)})
    by_step = {s: g.set_index(["chunk_x", "chunk_z"]) for s, g in df.groupby("integration_step")}
    mat = []
    for s in steps:
        g = by_step[s]
        mat.append(np.array([g.loc[(x, z), keys].to_numpy(dtype=float) for x, z in cells]))
    return steps, np.array(mat)


def change_norms(df):
    steps, mat = state_vectors(df)
    norms = [float(np.sqrt(np.sum((mat[i] - mat[i - 1]) ** 2))) for i in range(1, len(mat))]
    return steps[1:], np.array(norms)


def read_fixture_csv(path: Path) -> pd.DataFrame:
    """Parse Phase 3 verification CSVs whose metric field can contain commas.

    The final four fields are numeric-or-text plus pass. Region/path rows may also
    carry an extra unnamed cell-index column before the metric, so parsing from the
    right is the only layout-independent approach.
    """
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    cols = ["fixture", "tick", "metric", "production", "reference", "abs_diff", "pass"]
    if not lines:
        return pd.DataFrame(columns=cols)
    rows = []
    for ln in lines[1:]:
        parts = ln.split(",")
        if len(parts) < 7:
            continue

        def num_or_text(text):
            text = text.strip()
            try:
                return float(text)
            except ValueError:
                return text

        rows.append({
            "fixture": parts[0],
            "tick": float(parts[1]) if parts[1].strip() else 0.0,
            "metric": ",".join(parts[2:-4]),
            "production": num_or_text(parts[-4]),
            "reference": num_or_text(parts[-3]),
            "abs_diff": float(parts[-2]) if parts[-2].strip() else float("nan"),
            "pass": parts[-1].strip().lower() == "true",
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# F01 - structural resistance formation / damage / recovery
# ---------------------------------------------------------------------------
def analyse_f01():
    fam = "F01"
    arms = ["F01_canonical", "F01_zero_input", "F01_spread_impulses",
            "F01_stable_long", "F01_long_walk", "F01_recenter_only",
            "F01_stable_gate"]
    for arm in arms:
        df = load(fam, arm)
        last = last_step(df)
        first = first_step(df)
        add(fam, arm, 1, "records", len(df), "records")
        add(fam, arm, 1, "steps", int(df.integration_step.nunique()), "steps")
        add(fam, arm, 1, "s_initial_mean", first["S"].mean(), "S")
        add(fam, arm, 1, "s_final_step_mean", last["S"].mean(), "S")
        add(fam, arm, 1, "s_final_step_min", last["S"].min(), "S")
        add(fam, arm, 1, "s_final_step_max", last["S"].max(), "S")
        add(fam, arm, 1, "s_global_min", df["S"].min(), "S")
        add(fam, arm, 1, "s_global_max", df["S"].max(), "S")
        add(fam, arm, 1, "s_deviation_from_neutral_final_mean",
            abs(last["S"].mean() - NEUTRAL_S), "S")
        resid = df["dS"] - (df["s_build"] + df["s_recenter"]
                            - df["s_impulse_loss"] - df["s_burst_loss"])
        add(fam, arm, 1, "ds_decomposition_max_abs_residual", max_abs(resid), "S/step")
        add(fam, arm, 1, "s_build_sum", df["s_build"].sum(), "S")
        add(fam, arm, 1, "s_recenter_sum", df["s_recenter"].sum(), "S")
        add(fam, arm, 1, "s_impulse_loss_sum", df["s_impulse_loss"].sum(), "S")
        add(fam, arm, 1, "s_burst_loss_sum", df["s_burst_loss"].sum(), "S")
        add(fam, arm, 1, "build_active_records", int((df["s_build"].abs() > 1e-15).sum()),
            "records")
        add(fam, arm, 1, "ds_positive_steps", int((df["dS"] > 0).sum()), "records")
        add(fam, arm, 1, "ds_negative_steps", int((df["dS"] < 0).sum()), "records")
        add(fam, arm, 1, "max_stability_gate", df["stability_gate"].max(), "gate")
        add(fam, arm, 1, "max_stability_timer_s", df["stability_timer_s"].max(), "s")
        add(fam, arm, 1, "max_burst_ewma", df["burst_ewma"].max(), "burst")
        add(fam, arm, 1, "max_impulse", df["impulse"].max(), "impulse")
        add(fam, arm, 1, "impulse_records_above_threshold",
            int((df["impulse"] > S_IMPULSE_THRESHOLD).sum()), "records")
        lost = df[df["s_impulse_loss"] > 0]
        add(fam, arm, 1, "min_impulse_with_impulse_loss",
            float(lost["impulse"].min()) if len(lost) else float("nan"), "impulse")
        # Recovery tail after the last nonzero impulse.
        last_input = df.loc[df["impulse"] > 1e-15, "integration_step"].max()
        if finite(last_input):
            tail = df[df["integration_step"] > last_input]
            if len(tail):
                add(fam, arm, 1, "tail_steps_after_last_impulse",
                    int(tail.integration_step.nunique()), "steps")
                c = cell(tail, 1, 1)
                if len(c) >= 2:
                    add(fam, arm, 1, "tail_s_change_center",
                        c["S"].iloc[-1] - c["S"].iloc[0], "S")

    # Clean recenter fit from two opposite displacements, no input.
    df = load(fam, "F01_recenter_only")
    for x, z, label in [(0, 0, "low"), (2, 2, "high")]:
        c = cell(df, x, z)
        gap = (c["S"] - NEUTRAL_S).to_numpy(dtype=float)
        ds = c["dS"].to_numpy(dtype=float)
        mask = np.isfinite(ds) & (np.abs(gap) > 1e-12)
        rate = -float(np.sum(gap[mask] * ds[mask]) / np.sum(gap[mask] ** 2))
        frac, viol = monotone_fraction(np.abs(c["S"] - NEUTRAL_S), direction=-1, tol=1e-15)
        add(fam, "F01_recenter_only", 1, f"recenter_rate_fit_{label}", rate, "per step")
        add(fam, "F01_recenter_only", 1, f"recenter_half_life_fit_{label}",
            math.log(2) / rate * DT_SECONDS if rate > 0 else float("nan"), "s")
        add(fam, "F01_recenter_only", 1, f"recenter_monotone_fraction_{label}", frac, "fraction")
        add(fam, "F01_recenter_only", 1, f"recenter_monotone_violations_{label}", viol, "steps")
        add(fam, "F01_recenter_only", 1, f"s_initial_{label}", c["S"].iloc[0], "S")
        add(fam, "F01_recenter_only", 1, f"s_final_{label}", c["S"].iloc[-1], "S")
        valid = np.isfinite(ds) & (np.abs(gap) > 1e-12)
        add(fam, "F01_recenter_only", 1, f"ds_sign_correct_{label}",
            float((ds[valid] * -gap[valid] >= -1e-18).mean()) if valid.any() else float("nan"),
            "fraction")
    add(fam, "F01_recenter_only", 1, "recenter_rate_expected", S_RECENTER_RATE, "per step")
    for label in ["low", "high"]:
        rate = get_row(fam, "F01_recenter_only", f"recenter_rate_fit_{label}")
        if finite(rate) and rate > 0:
            add(fam, "F01_recenter_only", 1, f"recenter_relative_rate_error_{label}",
                abs(rate - S_RECENTER_RATE) / S_RECENTER_RATE, "fraction")

    # Canonical horizon vs recenter half-life.
    can = load(fam, "F01_canonical")
    horizon_s = float(can.server_tick.max() - can.server_tick.min()) * 0.05
    add(fam, "F01_canonical", 1, "horizon_seconds", horizon_s, "s")
    add(fam, "F01_canonical", 1, "horizon_over_recenter_half_life",
        horizon_s / (math.log(2) / S_RECENTER_RATE * DT_SECONDS), "ratio")

    # Clustered vs spread (same mining count and types, different geometry).
    can = load(fam, "F01_canonical")
    spr = load(fam, "F01_spread_impulses")
    add(fam, "F01_canonical_vs_spread", 1, "impulse_loss_difference",
        can["s_impulse_loss"].sum() - spr["s_impulse_loss"].sum(), "S")
    add(fam, "F01_canonical_vs_spread", 1, "burst_loss_difference",
        can["s_burst_loss"].sum() - spr["s_burst_loss"].sum(), "S")
    add(fam, "F01_canonical_vs_spread", 1, "final_s_mean_difference",
        last_step(can)["S"].mean() - last_step(spr)["S"].mean(), "S")


# ---------------------------------------------------------------------------
# F02 - activation response, clamp, decay
# ---------------------------------------------------------------------------
def analyse_f02():
    fam = "F02"
    arms = ["F02_canonical", "F02_zero_input", "F02_single_impulse_decay",
            "F02_clamp", "F02_clamp_strong", "F02_unloaded_boundary"]
    for arm in arms:
        df = load(fam, arm)
        add(fam, arm, 1, "activation_max", df["A"].max(), "A")
        add(fam, arm, 1, "activation_min", df["A"].min(), "A")
        add(fam, arm, 1, "clamp_breaches", int((df["A"] > CLAMP_MAX + 1e-12).sum()),
            "records")
        add(fam, arm, 1, "clamp_hits", int((df["A"] >= CLAMP_MAX - 1e-12).sum()),
            "records")
    # Distinct-magnitude ordering: stone, diamond, ancient (first event of each).
    c = cell(load(fam, "F02_canonical"), 1, 1)
    windows = [(20, "stone"), (50, "diamond"), (80, "ancient_first")]
    peaks = []
    for tick, label in windows:
        w = c[(c.server_tick >= tick) & (c.server_tick < tick + 25)]
        p = float(w["A"].max())
        peaks.append(p)
        add(fam, "F02_canonical", 1, f"peak_A_after_{label}", p, "A",
            f"window tick {tick}..{tick+24}")
    add(fam, "F02_canonical", 1, "peak_non_decreasing_with_magnitude",
        int(all(peaks[i] <= peaks[i + 1] + 1e-12 for i in range(len(peaks) - 1))),
        "bool")
    add(fam, "F02_canonical", 1, "peak_stone_lt_diamond_lt_ancient",
        int(peaks[0] < peaks[1] < peaks[2]), "bool")
    # Decay envelope from the clean single impulse.
    one = cell(load(fam, "F02_single_impulse_decay"), 1, 1)
    one = one[one.server_tick > 20]
    frac, viol = monotone_fraction(one["A"], direction=-1, tol=1e-12)
    add(fam, "F02_single_impulse_decay", 1, "decay_monotone_fraction", frac, "fraction")
    add(fam, "F02_single_impulse_decay", 1, "decay_monotone_violations", viol, "steps")
    rate, half, r2, n = fit_decay(one["server_tick"] * 0.05, one["A"], 0.0)
    add(fam, "F02_single_impulse_decay", 1, "activation_decay_rate", rate, "1/s")
    add(fam, "F02_single_impulse_decay", 1, "activation_half_life", half, "s")
    add(fam, "F02_single_impulse_decay", 1, "activation_decay_r2", r2, "r2")
    # Unloaded persisted cell must not be integrated.
    ub = load(fam, "F02_unloaded_boundary")
    u = ub[(ub.chunk_x == 1) & (ub.chunk_z == 1)]
    if len(u):
        add(fam, "F02_unloaded_boundary", 1, "unloaded_center_loaded_flag",
            int(u["loaded"].iloc[0]), "bool")
        add(fam, "F02_unloaded_boundary", 1, "unloaded_center_A_range",
            u["A"].max() - u["A"].min(), "A")
        add(fam, "F02_unloaded_boundary", 1, "unloaded_center_A_value",
            u["A"].iloc[0], "A")
    add(fam, "F02_unloaded_boundary", 1, "loaded_neighbor_max_A",
        ub[ub.loaded == True]["A"].max(), "A")  # noqa: E712


# ---------------------------------------------------------------------------
# F03 - memory formation, gate, decay, diffusion
# ---------------------------------------------------------------------------
def analyse_f03():
    fam = "F03"
    arms = ["F03_canonical", "F03_zero_input", "F03_initial_memory",
            "F03_short_pulse", "F03_long_decay"]
    for arm in arms:
        df = load(fam, arm)
        add(fam, arm, 1, "memory_max", df["M"].max(), "M")
        add(fam, arm, 1, "memory_min", df["M"].min(), "M")
        add(fam, arm, 1, "memory_timer_max_s", df["memory_timer_s"].max(), "s")
        add(fam, arm, 1, "memory_gate_max", df["memory_gate"].max(), "gate")
        add(fam, arm, 1, "records_at_zero_gate_with_memory",
            int(((df["memory_gate"] < 1e-12) & (df["M"] > 1e-9)).sum()), "records")
    df = load(fam, "F03_canonical")
    formed = df[df["M"] > 1e-9]
    if len(formed):
        first = formed.iloc[0]
        add(fam, "F03_canonical", 1, "first_memory_tick", float(first["server_tick"]), "ticks")
        add(fam, "F03_canonical", 1, "first_memory_timer_s", float(first["memory_timer_s"]), "s")
        add(fam, "F03_canonical", 1, "first_memory_gate", float(first["memory_gate"]), "gate")
        add(fam, "F03_canonical", 1, "max_memory_at_zero_gate",
            df.loc[df["memory_gate"] < 1e-12, "M"].max(), "M")
    for cx, cz, label in [(1, 1, "center"), (0, 1, "left"), (1, 0, "up"),
                          (2, 2, "diagonal")]:
        c = cell(df, cx, cz)
        if len(c):
            add(fam, "F03_canonical", 1, f"memory_max_{label}", c["M"].max(), "M")
            add(fam, "F03_canonical", 1, f"memory_final_{label}", c["M"].iloc[-1], "M")
    for arm in ["F03_initial_memory", "F03_long_decay"]:
        dfa = load(fam, arm)
        c = cell(dfa, 1, 1)
        last_input = dfa.loc[dfa["impulse"] > 1e-15, "server_tick"].max()
        peak_tick = float(c.loc[c["M"].idxmax(), "server_tick"])
        start = peak_tick if not finite(last_input) else max(peak_tick, float(last_input))
        tail = c[c.server_tick >= start]
        rate, half, r2, n = fit_decay(tail["server_tick"] * 0.05, tail["M"], 0.0)
        add(fam, arm, 1, "memory_decay_rate", rate, "1/s")
        add(fam, arm, 1, "memory_half_life", half, "s")
        add(fam, arm, 1, "memory_decay_r2", r2, "r2")
        frac, viol = monotone_fraction(tail["M"], direction=-1, tol=1e-12)
        add(fam, arm, 1, "memory_decay_monotone_fraction", frac, "fraction")
        add(fam, arm, 1, "memory_decay_violations", viol, "steps")
        add(fam, arm, 1, "decay_window_start_tick", start, "ticks")
    sp = load(fam, "F03_short_pulse")
    add(fam, "F03_short_pulse", 1, "memory_max_after_single_pulse", sp["M"].max(), "M")
    add(fam, "F03_short_pulse", 1, "memory_gate_max", sp["memory_gate"].max(), "gate")
    # Memory must decay more slowly than activation: compare fitted half-lives.
    a_half = get_row("F02", "F02_single_impulse_decay", "activation_half_life")
    m_half = get_row(fam, "F03_initial_memory", "memory_half_life")
    if finite(a_half) and finite(m_half):
        add(fam, "F03_vs_F02", 1, "memory_over_activation_half_life", m_half / a_half, "ratio")


# ---------------------------------------------------------------------------
# F04 - field depth growth / erosion / boundedness
# ---------------------------------------------------------------------------
def analyse_f04():
    fam = "F04"
    arms = ["F04_canonical", "F04_zero_input", "F04_growth",
            "F04_erosion_long", "F04_saturation"]
    for arm in arms:
        df = load(fam, arm)
        add(fam, arm, 1, "depth_max", df["D"].max(), "D")
        add(fam, arm, 1, "depth_min", df["D"].min(), "D")
        add(fam, arm, 1, "depth_final_mean",
            last_step(df)["D"].mean(), "D")
        add(fam, arm, 1, "depth_over_dynamic_max",
            int((df["D"] > DEPTH_DYNAMIC_MAX + 1e-9).sum()), "records")
        add(fam, arm, 1, "depth_at_clamp", int((df["D"] >= CLAMP_MAX - 1e-12).sum()),
            "records")
    g = cell(load(fam, "F04_growth"), 1, 1)
    add(fam, "F04_growth", 1, "growth_total_change", g["D"].iloc[-1] - g["D"].iloc[0], "D")
    add(fam, "F04_growth", 1, "growth_peak", g["D"].max(), "D")
    add(fam, "F04_growth", 1, "growth_steady_state", g["D"].iloc[-1], "D")
    frac, viol = monotone_fraction(g["D"], direction=1, tol=1e-12)
    add(fam, "F04_growth", 1, "growth_monotone_fraction", frac, "fraction")
    add(fam, "F04_growth", 1, "growth_violations", viol, "steps")
    add(fam, "F04_growth", 1, "growth_overshoot",
        g["D"].max() - g["D"].iloc[-1], "D")
    z = cell(load(fam, "F04_zero_input"), 1, 1)
    add(fam, "F04_zero_input", 1, "no_exposure_max_dD", z["dD"].max(), "D/step")
    add(fam, "F04_zero_input", 1, "no_exposure_total_change",
        z["D"].iloc[-1] - z["D"].iloc[0], "D")
    e = cell(load(fam, "F04_erosion_long"), 1, 1)
    rate, half, r2, n = fit_decay(e["server_tick"] * 0.05, e["D"], 0.0)
    add(fam, "F04_erosion_long", 1, "depth_erosion_rate", rate, "1/s")
    add(fam, "F04_erosion_long", 1, "depth_half_life", half, "s")
    add(fam, "F04_erosion_long", 1, "depth_erosion_r2", r2, "r2")
    add(fam, "F04_erosion_long", 1, "erosion_horizon_seconds",
        float(e.server_tick.max() - e.server_tick.min()) * 0.05, "s")
    frac, viol = monotone_fraction(e["D"], direction=-1, tol=1e-12)
    add(fam, "F04_erosion_long", 1, "erosion_monotone_fraction", frac, "fraction")
    add(fam, "F04_erosion_long", 1, "erosion_violations", viol, "steps")
    s = cell(load(fam, "F04_saturation"), 1, 1)
    add(fam, "F04_saturation", 1, "saturation_initial_D", s["D"].iloc[0], "D")
    add(fam, "F04_saturation", 1, "saturation_final_D", s["D"].iloc[-1], "D")
    add(fam, "F04_saturation", 1, "saturation_max_dD", s["dD"].max(), "D/step")
    add(fam, "F04_saturation", 1, "saturation_total_change",
        s["D"].iloc[-1] - s["D"].iloc[0], "D")


# ---------------------------------------------------------------------------
# F05 - baseline / regional coupling
# ---------------------------------------------------------------------------
def analyse_f05():
    fam = "F05"
    arms = ["F05_canonical", "F05_zero_input", "F05_center_only",
            "F05_initial_center", "F05_persistent_center"]
    for arm in arms:
        df = load(fam, arm)
        add(fam, arm, 1, "baseline_max", df["B"].max(), "B")
        add(fam, arm, 1, "baseline_min", df["B"].min(), "B")
        add(fam, arm, 1, "regional_target_max", df["regional_target"].max(), "B")
        add(fam, arm, 1, "regional_target_min", df["regional_target"].min(), "B")
        final = last_step(df)
        add(fam, arm, 1, "regional_spread_final",
            final["regional_target"].max() - final["regional_target"].min(), "B")
    # B-only perturbation: B is excluded from RegionalBaseline.persistentContribution.
    def deltas(arm, cells):
        df = load(fam, arm)
        first, last = first_step(df), last_step(df)

        def b_at(frame, x, z):
            r = frame[(frame.chunk_x == x) & (frame.chunk_z == z)]
            return float(r["B"].iloc[0]) if len(r) else float("nan")

        out = {}
        for x, z, label in cells:
            out[label] = b_at(last, x, z) - b_at(first, x, z)
            add(fam, arm, 1, f"B_delta_{label}", out[label], "B")
        return out

    cells = [(2, 2, "center"), (1, 1, "adjacent_diag"), (2, 1, "adjacent_card"),
             (0, 0, "corner"), (4, 4, "far_corner"), (4, 2, "edge")]
    b = deltas("F05_initial_center", cells)
    add(fam, "F05_initial_center", 1, "B_only_response_max_abs",
        max(abs(v) for v in b.values()), "B",
        "local relaxation only; B is not an input to the regional target")
    add(fam, "F05_initial_center", 1, "b_only_regional_target_max",
        load(fam, "F05_initial_center")["regional_target"].abs().max(), "B",
        "B-only perturbation must not create a regional target")
    c = deltas("F05_persistent_center", cells)
    add(fam, "F05_persistent_center", 1, "center_rises", int(c["center"] > 0), "bool")
    add(fam, "F05_persistent_center", 1, "adjacent_card_rises", int(c["adjacent_card"] > 0), "bool")
    add(fam, "F05_persistent_center", 1, "corner_response_smaller_than_adjacent",
        int(abs(c["corner"]) < abs(c["adjacent_card"])), "bool")
    add(fam, "F05_persistent_center", 1, "distance_decay_ratio_corner_over_adjacent",
        abs(c["corner"]) / abs(c["adjacent_card"]) if c["adjacent_card"] else float("nan"),
        "ratio")
    # Regional target trajectory at the centre and a corner.
    df = load(fam, "F05_persistent_center")
    for x, z, label in [(2, 2, "center"), (1, 1, "adjacent"), (0, 0, "corner")]:
        cc = cell(df, x, z)
        add(fam, "F05_persistent_center", 1, f"regional_target_initial_{label}",
            cc["regional_target"].iloc[0], "B")
        add(fam, "F05_persistent_center", 1, f"regional_target_final_{label}",
            cc["regional_target"].iloc[-1], "B")


# ---------------------------------------------------------------------------
# F06 - spatial transport direction / symmetry / unloaded boundary
# ---------------------------------------------------------------------------
def analyse_f06():
    fam = "F06"
    arms = ["F06_canonical", "F06_zero_gradient", "F06_asymmetric",
            "F06_unloaded_boundary", "F06_absent_boundary", "F06_zero_neighbor"]
    for arm in arms:
        df = load(fam, arm)
        add(fam, arm, 1, "incoming_transport_max", df["incoming_transport"].max(), "transport")
        add(fam, arm, 1, "incoming_transport_min", df["incoming_transport"].min(), "transport")
        add(fam, arm, 1, "abs_throughput_max", df["abs_throughput"].max(), "transport")
    df = load(fam, "F06_canonical")
    early = df[df.integration_step == df.integration_step.min() + 1]
    vals = {x: float(early[early.chunk_x == x]["incoming_transport"].iloc[0])
            for x in [0, 1, 2, 3, 4]}
    for x in vals:
        add(fam, "F06_canonical", 1, f"step1_incoming_x{x}", vals[x], "transport")
    add(fam, "F06_canonical", 1, "direction_matches_gradient",
        int(vals[2] < 0 and vals[1] > 0 and vals[3] > 0 and vals[0] > 0 and vals[4] > 0),
        "bool")
    add(fam, "F06_canonical", 1, "center_loses_activation",
        int(cell(df, 2, 0)["A"].iloc[1] < cell(df, 2, 0)["A"].iloc[0]), "bool")
    # Mirror symmetry across x=2.
    mirror = []
    for step in sorted(df.integration_step.unique())[:60]:
        s = df[df.integration_step == step]
        for xa, xb in [(0, 4), (1, 3)]:
            aa = float(s.loc[s.chunk_x == xa, "A"].iloc[0])
            ab = float(s.loc[s.chunk_x == xb, "A"].iloc[0])
            mirror.append(abs(aa - ab))
    add(fam, "F06_canonical", 1, "symmetry_max_abs_A_difference",
        max(mirror) if mirror else float("nan"), "A")
    add(fam, "F06_zero_gradient", 1, "uniform_max_abs_incoming",
        max_abs(load(fam, "F06_zero_gradient")["incoming_transport"]), "transport")
    asym = load(fam, "F06_asymmetric")
    ae = asym[asym.integration_step == asym.integration_step.min() + 1]
    al = float(ae[ae.chunk_x == 1]["incoming_transport"].iloc[0])
    ar = float(ae[ae.chunk_x == 3]["incoming_transport"].iloc[0])
    add(fam, "F06_asymmetric", 1, "left_incoming_signed", al, "transport")
    add(fam, "F06_asymmetric", 1, "right_incoming_signed", ar, "transport")
    add(fam, "F06_asymmetric", 1, "steeper_side_receives_more",
        int(al > ar), "bool")
    # Unloaded, absent and zero-state comparisons at cell x=3.
    series = {}
    for arm in ["F06_absent_boundary", "F06_zero_neighbor", "F06_unloaded_boundary"]:
        d = load(fam, arm)
        c = d[d.chunk_x == 3].set_index("integration_step")
        series[arm] = c
        add(fam, arm, 1, "cell3_step1_A", float(c["A"].iloc[1]), "A")
        add(fam, arm, 1, "cell3_step1_incoming", float(c["incoming_transport"].iloc[1]),
            "transport")
        add(fam, arm, 1, "cell3_step1_regional_target",
            float(c["regional_target"].iloc[1]), "B")
        u = d[d.chunk_x == 4]
        if len(u):
            add(fam, arm, 1, "cell4_present", 1, "bool")
            add(fam, arm, 1, "cell4_loaded_flag", int(u["loaded"].iloc[0]), "bool")
            add(fam, arm, 1, "cell4_A_value", float(u["A"].iloc[0]), "A")
            add(fam, arm, 1, "cell4_A_range", float(u["A"].max() - u["A"].min()), "A")
        else:
            add(fam, arm, 1, "cell4_present", 0, "bool")
    a = series["F06_absent_boundary"]
    z = series["F06_zero_neighbor"]
    u = series["F06_unloaded_boundary"]
    idx = a.index.intersection(z.index).intersection(u.index)
    add(fam, "F06_boundary_comparison", 1, "max_abs_A_zero_minus_absent",
        float((z.loc[idx, "A"] - a.loc[idx, "A"]).abs().max()), "A")
    add(fam, "F06_boundary_comparison", 1, "max_abs_A_unloaded_minus_absent",
        float((u.loc[idx, "A"] - a.loc[idx, "A"]).abs().max()), "A")
    add(fam, "F06_boundary_comparison", 1, "max_abs_incoming_zero_minus_absent",
        float((z.loc[idx, "incoming_transport"] - a.loc[idx, "incoming_transport"]).abs().max()),
        "transport")
    add(fam, "F06_boundary_comparison", 1, "max_abs_incoming_unloaded_minus_absent",
        float((u.loc[idx, "incoming_transport"] - a.loc[idx, "incoming_transport"]).abs().max()),
        "transport")
    add(fam, "F06_boundary_comparison", 1, "unloaded_differs_from_zero_state",
        int(float((u.loc[idx, "A"] - z.loc[idx, "A"]).abs().max()) > 1e-9), "bool",
        "persisted A=0.2 must not behave like A=0.0")
    add(fam, "F06_boundary_comparison", 1, "zero_state_differs_from_absent",
        int(float((z.loc[idx, "A"] - a.loc[idx, "A"]).abs().max()) > 1e-9), "bool",
        "a persisted zero cell is not the same as an absent cell")


# ---------------------------------------------------------------------------
# F07 - aspects / modal filters / cross-aspect leakage
# ---------------------------------------------------------------------------
ASPECT_COLS = {
    "industrial": "aspect_industrial_intensity",
    "entropic": "aspect_entropic_intensity",
    "thermal": "aspect_thermal_intensity",
    "arcane": "aspect_arcane_intensity",
    "biological": "aspect_biological_intensity",
    "hydrological": "aspect_hydrological_intensity",
}
ASPECT_EXPOSURE = {
    "industrial": "aspect_industrial_exposure",
    "entropic": "aspect_entropic_exposure",
    "thermal": "aspect_thermal_exposure",
    "arcane": "aspect_arcane_exposure",
    "biological": "aspect_biological_exposure",
    "hydrological": "aspect_hydrological_exposure",
}


def analyse_f07():
    fam = "F07"
    arms = ["F07_canonical", "F07_modal_disabled", "F07_no_aspect_inputs",
            "F07_single_aspect"]
    for arm in arms:
        df = load(fam, arm)
        maxes = {k: float(df[v].max()) for k, v in ASPECT_COLS.items()}
        for k, v in maxes.items():
            add(fam, arm, 1, f"aspect_max_{k}", v, "intensity")
        # Thermal and hydrological have no production event source.
        add(fam, arm, 1, "sourceless_channel_leakage",
            maxes["thermal"] + maxes["hydrological"], "intensity",
            "thermal + hydrological")
        add(fam, arm, 1, "active_channels", int(sum(1 for v in maxes.values() if v > 0)),
            "channels")
    # Canonical: explicit aspects EXTRACTIVE/ARCANE/BIOLOGICAL/COMBATIVE plus
    # event-derived EXTRACTIVE from MINING_STONE. COMBATIVE maps to entropic.
    can = load(fam, "F07_canonical")
    add(fam, "F07_canonical", 1, "cross_aspect_residual_thermal", can["aspect_thermal_intensity"].max(), "intensity")
    add(fam, "F07_canonical", 1, "cross_aspect_residual_hydrological", can["aspect_hydrological_intensity"].max(), "intensity")
    add(fam, "F07_modal_disabled", 1, "all_channels_zero",
        int(load(fam, "F07_modal_disabled")[[v for v in ASPECT_COLS.values()]].abs().max().max() == 0.0),
        "bool")
    # No explicit aspect inputs, but MINING still feeds EXTRACTIVE.
    na = load(fam, "F07_no_aspect_inputs")
    add(fam, "F07_no_aspect_inputs", 1, "industrial_from_mining_max",
        na["aspect_industrial_intensity"].max(), "intensity",
        "MINING_STONE is an EXTRACTIVE event source")
    add(fam, "F07_no_aspect_inputs", 1, "non_industrial_channels_zero",
        int(na[[ASPECT_COLS[k] for k in ["entropic", "thermal", "arcane", "biological", "hydrological"]]].abs().max().max() == 0.0),
        "bool")
    # Filter response and exposure lag at the centre.
    c = cell(can, 1, 1)
    ind = c["aspect_industrial_intensity"]
    expo = c["aspect_industrial_exposure"]
    tail = c[c.server_tick > 385]
    frac, viol = monotone_fraction(tail["aspect_industrial_intensity"], direction=-1, tol=1e-12)
    add(fam, "F07_canonical", 1, "decay_window_start_tick", 385, "ticks",
        "after the final MINING_STONE input at tick 380")
    add(fam, "F07_canonical", 1, "industrial_decay_monotone_fraction", frac, "fraction")
    add(fam, "F07_canonical", 1, "industrial_decay_violations", viol, "steps")
    add(fam, "F07_canonical", 1, "industrial_peak_tick",
        float(c.loc[ind.idxmax(), "server_tick"]) if len(ind) else float("nan"), "ticks")
    add(fam, "F07_canonical", 1, "industrial_exposure_peak_tick",
        float(c.loc[expo.idxmax(), "server_tick"]) if len(expo) else float("nan"), "ticks")
    add(fam, "F07_canonical", 1, "exposure_lags_intensity",
        int(float(c.loc[expo.idxmax(), "server_tick"]) > float(c.loc[ind.idxmax(), "server_tick"])),
        "bool")
    add(fam, "F07_canonical", 1, "industrial_exposure_max", expo.max(), "exposure")
    # Single explicit aspect: only EXTRACTIVE moves (plus mining-derived).
    sa = load(fam, "F07_single_aspect")
    add(fam, "F07_single_aspect", 1, "industrial_max", sa["aspect_industrial_intensity"].max(), "intensity")
    add(fam, "F07_single_aspect", 1, "other_channels_zero",
        int(sa[[ASPECT_COLS[k] for k in ["entropic", "thermal", "arcane", "biological", "hydrological"]]].abs().max().max() == 0.0),
        "bool")


# ---------------------------------------------------------------------------
# F08 - local / global tension consistency
# ---------------------------------------------------------------------------
def analyse_f08():
    fam = "F08"
    arms = ["F08_canonical", "F08_zero_activity", "F08_single_hotspot", "F08_uniform"]
    wA, wM, wD = TENSION_WEIGHTS
    wsum = wA + wM + wD
    for arm in arms:
        df = load(fam, arm)
        recomputed = (wA * (df["A"].clip(lower=0) / (1 + df["A"].clip(lower=0)))
                      + wM * (df["M"].clip(lower=0) / (1 + df["M"].clip(lower=0)))
                      + wD * (df["D"].clip(lower=0) / (1 + df["D"].clip(lower=0)))) / wsum
        add(fam, arm, 1, "local_tension_formula_max_abs_residual",
            max_abs(recomputed - df["local_tension"]), "T")
        add(fam, arm, 1, "local_tension_min", df["local_tension"].min(), "T")
        add(fam, arm, 1, "local_tension_max", df["local_tension"].max(), "T")
        add(fam, arm, 1, "local_tension_out_of_unit_interval",
            int(((df["local_tension"] < -1e-12) | (df["local_tension"] > 1 + 1e-12)).sum()),
            "records")
        residuals = []
        changes = 0
        for _, g in df.groupby("integration_step"):
            loaded = g[g.loaded == True]  # noqa: E712
            residuals.append(abs(float(loaded["local_tension"].mean())
                                - float(g["global_tension"].iloc[0])))
            changes = max(changes, int(g["loaded"].nunique() > 1))
        add(fam, arm, 1, "global_tension_max_abs_residual", max(residuals), "T")
        add(fam, arm, 1, "loaded_set_changes", changes, "bool")
    sh = load(fam, "F08_single_hotspot")
    final = last_step(sh)
    mean = float(final["local_tension"].mean())
    mx = float(final["local_tension"].max())
    add(fam, "F08_single_hotspot", 1, "hotspot_to_mean_ratio",
        mx / mean if mean > 0 else float("nan"), "ratio")
    add(fam, "F08_single_hotspot", 1, "hotspot_final_max", mx, "T")
    add(fam, "F08_single_hotspot", 1, "hotspot_final_mean", mean, "T")
    add(fam, "F08_single_hotspot", 1, "loaded_cells", int(final["loaded"].sum()), "cells")
    un = load(fam, "F08_uniform")
    final_u = last_step(un)
    add(fam, "F08_uniform", 1, "final_tension_variance",
        float(final_u["local_tension"].var(ddof=0)), "T^2")
    add(fam, "F08_uniform", 1, "final_local_minus_global",
        float((final_u["local_tension"] - final_u["global_tension"]).abs().max()), "T")


# ---------------------------------------------------------------------------
# F09 - region lifecycle fixture suite
# ---------------------------------------------------------------------------
def analyse_f09():
    fam = "F09"
    base = RUNS / fam / "fixture_suite" / "rep1"
    if not base.is_dir():
        add(fam, "fixture_suite", 1, "suite_missing", 1, "bool")
        return
    summary = pd.read_csv(base / "region_summary.csv")
    add(fam, "fixture_suite", 1, "fixture_rows", len(summary), "rows")
    add(fam, "fixture_suite", 1, "lifecycle_fixtures",
        int((summary["refreshes"] > 0).sum()), "fixtures")
    add(fam, "fixture_suite", 1, "classification_tables",
        int((summary["refreshes"] == 0).sum()), "tables")
    add(fam, "fixture_suite", 1, "refreshes", int(summary["refreshes"].sum()), "refreshes")
    add(fam, "fixture_suite", 1, "comparisons", int(summary["comparisons"].sum()), "comparisons")
    add(fam, "fixture_suite", 1, "failures", int(summary["failures"].sum()), "failures")
    all_rows = []
    for p in sorted(base.glob("*.csv")):
        if p.name == "region_summary.csv":
            continue
        all_rows.append(read_fixture_csv(p))
    if not all_rows:
        return
    allc = pd.concat(all_rows, ignore_index=True)
    add(fam, "fixture_suite", 1, "max_abs_diff_production_reference",
        max_abs(allc["abs_diff"]), "field")
    add(fam, "fixture_suite", 1, "failed_comparisons",
        int((~allc["pass"]).sum()), "comparisons")
    for fixture in sorted(allc["fixture"].unique()):
        d = allc[allc.fixture == fixture]
        counts = d[d.metric == "region_count"]
        if len(counts):
            vals = pd.to_numeric(counts["production"], errors="coerce")
            add(fam, fixture, 1, "region_count_max", float(vals.max()), "regions")
            add(fam, fixture, 1, "region_count_final", float(vals.iloc[-1]), "regions")
            add(fam, fixture, 1, "refreshes", int(len(counts)), "refreshes")
        for suffix, name, unit in [("]size", "region_size", "chunks"),
                                   ("]age", "region_age", "ticks"),
                                   ("]potential", "region_potential", "potential")]:
            sub = d[d.metric.str.endswith(suffix)]
            if len(sub):
                vals = pd.to_numeric(sub["production"], errors="coerce")
                add(fam, fixture, 1, f"{name}_max", float(vals.max()), unit)
        states = d[d.metric.str.endswith("]state")]
        if len(states):
            add(fam, fixture, 1, "region_state_values",
                float(states["production"].nunique()), "distinct")
            add(fam, fixture, 1, "region_states",
                "|".join(sorted(set(str(v) for v in states["production"]))), "")


# ---------------------------------------------------------------------------
# F10 - path decision fixture suite
# ---------------------------------------------------------------------------
def analyse_f10():
    fam = "F10"
    base = RUNS / fam / "fixture_suite" / "rep1"
    if not base.is_dir():
        add(fam, "fixture_suite", 1, "suite_missing", 1, "bool")
        return
    summary = pd.read_csv(base / "path_summary.csv")
    threshold = pd.read_csv(base / "threshold_matrix.csv")
    add(fam, "fixture_suite", 1, "fixtures", len(summary), "fixtures")
    add(fam, "fixture_suite", 1, "fixture_comparisons",
        int(summary["comparisons"].sum()), "comparisons")
    add(fam, "fixture_suite", 1, "fixture_failures", int(summary["failures"].sum()), "failures")
    add(fam, "fixture_suite", 1, "threshold_comparisons", len(threshold), "comparisons")
    add(fam, "fixture_suite", 1, "threshold_failures",
        int((threshold["pass"] == False).sum()), "comparisons")  # noqa: E712
    add(fam, "fixture_suite", 1, "total_comparisons",
        int(summary["comparisons"].sum()) + len(threshold), "comparisons")
    all_rows = []
    for p in sorted(base.glob("*.csv")):
        if p.name in ("path_summary.csv", "threshold_matrix.csv"):
            continue
        all_rows.append(read_fixture_csv(p))
    if all_rows:
        allc = pd.concat(all_rows, ignore_index=True)
        add(fam, "fixture_suite", 1, "max_abs_diff_production_reference",
            max_abs(allc["abs_diff"]), "field")
        add(fam, "fixture_suite", 1, "failed_comparisons",
            int((~allc["pass"]).sum()), "comparisons")
        for needle, label in [("eligible", "eligibility_checks"),
                              ("intent", "intent_checks"),
                              ("create_road", "create_road_checks"),
                              ("mutation", "mutation_checks"),
                              ("direction", "direction_checks"),
                              ("denial", "denial_checks")]:
            sub = allc[allc.metric.str.contains(needle, case=False, regex=False)]
            if len(sub):
                add(fam, "fixture_suite", 1, label, len(sub), "comparisons")
    for _, r in threshold.iterrows():
        add(fam, "threshold_matrix", 1, f"case{int(r['case'])}_eligible_match",
            int(bool(r["pass"])), "bool",
            f"corridor={r['corridor_strength']} tendency={r['road_tendency']} intent={r['intent']}")
    add(fam, "threshold_matrix", 1, "eligible_cases",
        int((threshold["production_eligible"] == True).sum()), "cases")  # noqa: E712
    add(fam, "threshold_matrix", 1, "ineligible_cases",
        int((threshold["production_eligible"] == False).sum()), "cases")  # noqa: E712


# ---------------------------------------------------------------------------
# F11 - equilibria and stability
# ---------------------------------------------------------------------------
def analyse_f11():
    fam = "F11"
    arms = ["F11_canonical", "F11_sustained", "F11_perturbation",
            "F11_long_relax", "F11_long_sustained"]
    for arm in arms:
        df = load(fam, arm)
        steps, norms = change_norms(df)
        add(fam, arm, 1, "change_norm_initial", norms[0] if len(norms) else float("nan"), "norm")
        add(fam, arm, 1, "change_norm_mid", norms[len(norms) // 2] if len(norms) else float("nan"), "norm")
        add(fam, arm, 1, "change_norm_final", norms[-1] if len(norms) else float("nan"), "norm")
        frac, viol = monotone_fraction(norms, direction=-1, tol=1e-12)
        add(fam, arm, 1, "change_norm_monotone_fraction", frac, "fraction")
        add(fam, arm, 1, "change_norm_violations", viol, "steps")
        t = np.arange(len(norms)) * DT_SECONDS
        rate, half, r2, n = fit_decay(t, norms, 0.0)
        add(fam, arm, 1, "change_norm_decay_rate", rate, "1/s")
        add(fam, arm, 1, "change_norm_decay_r2", r2, "r2")
        add(fam, arm, 1, "change_norm_converged_below_1e-6",
            int(norms[-1] < 1e-6) if len(norms) else 0, "bool")
        add(fam, arm, 1, "change_norm_converged_below_1e-9",
            int(norms[-1] < 1e-9) if len(norms) else 0, "bool")
        final = last_step(df)
        for key in ["A", "M", "D", "B", "S"]:
            add(fam, arm, 1, f"final_{key}_mean", float(final[key].mean()), key)
        # Separate quiet steps (no input anywhere) from forced steps.
        per_step_input = df.groupby("integration_step").agg(
            ext=("external_input", "sum"), imp=("impulse", "sum"))
        driven = set(per_step_input.index[(per_step_input.ext.abs() > 1e-15)
                                          | (per_step_input.imp.abs() > 1e-15)])
        quiet = [(s, n) for s, n in zip(steps, norms) if s not in driven]
        add(fam, arm, 1, "quiet_step_count", len(quiet), "steps")
        if quiet:
            add(fam, arm, 1, "change_norm_quiet_final", quiet[-1][1], "norm")
            add(fam, arm, 1, "change_norm_quiet_max", max(n for _, n in quiet), "norm")
            qfrac, _ = monotone_fraction([n for _, n in quiet], direction=-1, tol=1e-12)
            add(fam, arm, 1, "change_norm_quiet_monotone_fraction", qfrac, "fraction")
    # Perturbation convergence.
    a = load(fam, "F11_canonical")
    b = load(fam, "F11_perturbation")
    m = a.merge(b, on=["integration_step", "chunk_x", "chunk_z"],
                suffixes=("_a", "_b"))
    if len(m):
        d0 = m[m.integration_step == m.integration_step.min()]
        d1 = m[m.integration_step == m.integration_step.max()]
        add(fam, "F11_perturbation_vs_canonical", 1, "initial_A_gap",
            float((d0["A_b"] - d0["A_a"]).abs().max()), "A")
        add(fam, "F11_perturbation_vs_canonical", 1, "final_A_gap",
            float((d1["A_b"] - d1["A_a"]).abs().max()), "A")
        add(fam, "F11_perturbation_vs_canonical", 1, "A_gap_decay_ratio",
            float((d1["A_b"] - d1["A_a"]).abs().max()
                  / max(1e-300, (d0["A_b"] - d0["A_a"]).abs().max())), "ratio")
    # Horizon adequacy for the slow zero-input decay.
    lr = load(fam, "F11_long_relax")
    steps_lr, norms_lr = change_norms(lr)
    t = np.arange(len(norms_lr)) * DT_SECONDS
    rate, half, r2, n = fit_decay(t, norms_lr, 0.0)
    add(fam, "F11_long_relax", 1, "change_norm_half_life", half, "s")
    add(fam, "F11_long_relax", 1, "horizon_seconds", float(lr.server_tick.max() - lr.server_tick.min()) * 0.05, "s")
    add(fam, "F11_long_relax", 1, "horizon_over_half_life",
        float(lr.server_tick.max() - lr.server_tick.min()) * 0.05 / half if finite(half) and half > 0 else float("nan"),
        "ratio")


# ---------------------------------------------------------------------------
# F12 - bistability / hysteresis
# ---------------------------------------------------------------------------
LEVELS_ASC = [0.005, 0.010, 0.020, 0.040, 0.060, 0.080, 0.100, 0.120]
LEVEL_TICKS = [95 + 100 * i for i in range(len(LEVELS_ASC))]


def level_state(df, level_index):
    tick = LEVEL_TICKS[level_index]
    c = cell(df, 0, 0)
    w = c[(c.server_tick >= tick - 4) & (c.server_tick <= tick)]
    return w.iloc[-1] if len(w) else None


def analyse_f12():
    fam = "F12"
    arms = ["F12_canonical", "F12_ascending_relax", "F12_descending_relax",
            "F12_ascending_altinit", "F12_descending_altinit"]
    for arm in arms:
        df = load(fam, arm)
        c = cell(df, 0, 0)
        add(fam, arm, 1, "final_S", float(c["S"].iloc[-1]), "S")
        add(fam, arm, 1, "final_A", float(c["A"].iloc[-1]), "A")
        add(fam, arm, 1, "final_M", float(c["M"].iloc[-1]), "M")
        add(fam, arm, 1, "final_D", float(c["D"].iloc[-1]), "D")
        add(fam, arm, 1, "final_B", float(c["B"].iloc[-1]), "B")
        add(fam, arm, 1, "final_T", float(c["local_tension"].iloc[-1]), "T")
        add(fam, arm, 1, "horizon_seconds",
            float(df.server_tick.max() - df.server_tick.min()) * 0.05, "s")
    for pair, label in [(("F12_ascending_relax", "F12_descending_relax"), "loop"),
                        (("F12_ascending_altinit", "F12_descending_altinit"), "altinit_loop")]:
        asc = load(fam, pair[0])
        desc = load(fam, pair[1])
        for state_key in ["A", "M", "D", "B", "S", "local_tension"]:
            seps = []
            for i in range(len(LEVELS_ASC)):
                a = level_state(asc, i)
                d = level_state(desc, i)
                if a is not None and d is not None:
                    seps.append(float(a[state_key] - d[state_key]))
            if not seps:
                continue
            loop_area = 0.0
            for i in range(len(seps) - 1):
                dlevel = abs(LEVELS_ASC[i + 1] - LEVELS_ASC[i])
                loop_area += 0.5 * (seps[i] + seps[i + 1]) * dlevel
            add(fam, f"F12_{label}", 1, f"signed_loop_area_{state_key}", loop_area,
                f"{state_key}*level")
            add(fam, f"F12_{label}", 1, f"max_abs_separation_{state_key}",
                max(abs(x) for x in seps), state_key)
            add(fam, f"F12_{label}", 1, f"mean_abs_separation_{state_key}",
                float(np.mean(np.abs(seps))), state_key)
            # Sign consistency: a true loop should keep one sign across levels.
            add(fam, f"F12_{label}", 1, f"sign_consistency_{state_key}",
                int(len({1 if x > 0 else -1 for x in seps if abs(x) > 1e-12}) <= 1), "bool")
    # Matched final condition and relaxation separation.
    asc = cell(load(fam, "F12_ascending_relax"), 0, 0)
    desc = cell(load(fam, "F12_descending_relax"), 0, 0)
    times = [1095, 1200, 2400, 5000, 12000, 23995]
    sep_t = []
    sep_series = {k: [] for k in ["A", "M", "D", "B", "S", "local_tension"]}
    for t in times:
        a = asc[asc.server_tick == t]
        d = desc[desc.server_tick == t]
        if len(a) and len(d):
            for key in sep_series:
                v = float(a[key].iloc[0] - d[key].iloc[0])
                add(fam, "F12_matched", 1, f"separation_t{t}_{key}", v, key)
                sep_series[key].append(abs(v))
            sep_t.append((t, abs(float(a["local_tension"].iloc[0] - d["local_tension"].iloc[0]))))
    for key, vals in sep_series.items():
        if len(vals) >= 3:
            frac, _ = monotone_fraction(vals, direction=-1, tol=1e-15)
            add(fam, "F12_relaxation", 1, f"separation_abs_monotone_fraction_{key}",
                frac, "fraction")
    if len(sep_t) >= 4:
        rate, half, r2, n = fit_decay(
            np.array([t for t, _ in sep_t]) * 0.05,
            np.array([v for _, v in sep_t]), 0.0)
        add(fam, "F12_relaxation", 1, "T_separation_decay_rate", rate, "1/s")
        add(fam, "F12_relaxation", 1, "T_separation_half_life", half, "s")
        add(fam, "F12_relaxation", 1, "T_separation_decay_r2", r2, "r2")
    # Dwell-time adequacy: 90 ticks = 22.5 s per level.
    add(fam, "F12_design", 1, "dwell_seconds_per_level", 90 * 0.05, "s")
    add(fam, "F12_design", 1, "dwell_over_D_half_life",
        90 * 0.05 / get_row("F13", "F13_long_relax", "D_recovery_half_life")
        if finite(get_row("F13", "F13_long_relax", "D_recovery_half_life")) else float("nan"),
        "ratio")
    add(fam, "F12_design", 1, "matched_hold_seconds", 290 * 0.05, "s")
    for key in ["A", "M", "D", "B", "S", "local_tension"]:
        max_sep = get_row(fam, "F12_loop", f"max_abs_separation_{key}")
        final_sep = get_row(fam, "F12_matched", f"separation_t23995_{key}")
        if finite(max_sep) and finite(final_sep) and max_sep > 0:
            add(fam, "F12_design", 1, f"residual_over_ramp_{key}",
                abs(final_sep) / max_sep, "ratio")


# ---------------------------------------------------------------------------
# F13 - relaxation / recovery
# ---------------------------------------------------------------------------
def analyse_f13():
    fam = "F13"
    arms = ["F13_canonical", "F13_neutral_baseline", "F13_with_input",
            "F13_long_relax", "F13_long_with_input"]
    for arm in arms:
        df = load(fam, arm)
        add(fam, arm, 1, "final_A", float(df["A"].iloc[-1]), "A")
        add(fam, arm, 1, "final_M", float(df["M"].iloc[-1]), "M")
        add(fam, arm, 1, "final_D", float(df["D"].iloc[-1]), "D")
        add(fam, arm, 1, "final_B", float(df["B"].iloc[-1]), "B")
        add(fam, arm, 1, "final_T", float(df["local_tension"].iloc[-1]), "T")
        add(fam, arm, 1, "final_global_T", float(df["global_tension"].iloc[-1]), "T")
        add(fam, arm, 1, "horizon_seconds",
            float(df.server_tick.max() - df.server_tick.min()) * 0.05, "s")
        for key in ["A", "M", "D", "B", "local_tension"]:
            frac, viol = monotone_fraction(df[key], direction=-1, tol=1e-12)
            add(fam, arm, 1, f"{key}_decay_monotone_fraction", frac, "fraction")
            add(fam, arm, 1, f"{key}_decay_violations", viol, "steps")
            rate, half, r2, n = fit_decay(df["server_tick"] * 0.05, df[key], 0.0)
            add(fam, arm, 1, f"{key}_recovery_rate", rate, "1/s")
            add(fam, arm, 1, f"{key}_recovery_half_life", half, "s")
            add(fam, arm, 1, f"{key}_recovery_r2", r2, "r2")
        # Early transient: does M/D rise before decaying?
        for key in ["M", "D"]:
            early = df[df.server_tick <= 400]
            add(fam, arm, 1, f"{key}_early_rise",
                float(early[key].max() - df[key].iloc[0]), key)
    # Residual difference with ongoing low-level input at a matched horizon.
    a = cell(load(fam, "F13_canonical"), 0, 0)
    b = cell(load(fam, "F13_with_input"), 0, 0)
    n = min(len(a), len(b))
    for key in ["A", "M", "D", "B", "local_tension"]:
        add(fam, "F13_input_contrast", 1, f"residual_difference_{key}",
            float(b[key].iloc[n - 1] - a[key].iloc[n - 1]), key)
    la = cell(load(fam, "F13_long_relax"), 0, 0)
    lb = cell(load(fam, "F13_long_with_input"), 0, 0)
    n2 = min(len(la), len(lb))
    for key in ["A", "M", "D", "B", "local_tension"]:
        add(fam, "F13_long_input_contrast", 1, f"residual_difference_{key}",
            float(lb[key].iloc[n2 - 1] - la[key].iloc[n2 - 1]), key)
    # Horizon adequacy against the slowest fitted mode.
    slow = get_row(fam, "F13_long_relax", "D_recovery_half_life")
    add(fam, "F13_design", 1, "canonical_horizon_seconds", 2000 * 0.05, "s")
    if finite(slow) and slow > 0:
        add(fam, "F13_design", 1, "canonical_horizon_over_D_half_life",
            2000 * 0.05 / slow, "ratio")


# ---------------------------------------------------------------------------
# F14 - CLASS B parameter sensitivity (never merged with CLASS A)
# ---------------------------------------------------------------------------
def compare_runs(fam, arm_a, arm_b, label, keys=("A", "M", "D", "B", "S", "local_tension")):
    a = load(fam, arm_a)
    b = load(fam, arm_b)
    m = a.merge(b, on=["integration_step", "chunk_x", "chunk_z"], suffixes=("_a", "_b"))
    if not len(m):
        return
    for key in keys:
        add(fam, label, 1, f"max_abs_difference_{key}",
            max_abs(m[f"{key}_a"] - m[f"{key}_b"]), key)
    add(fam, label, 1, "aligned_records", len(m), "records")


def analyse_f14():
    fam = "F14"
    for arm in ["F14_baseline_classA", "F14_v2ActivationDecay_0.018"]:
        df = load(fam, arm)
        add(fam, arm, 1, "A_max", df["A"].max(), "A")
        add(fam, arm, 1, "M_max", df["M"].max(), "M")
        add(fam, arm, 1, "S_final_mean", last_step(df)["S"].mean(), "S")
        add(fam, arm, 1, "T_final_mean", last_step(df)["local_tension"].mean(), "T")
    compare_runs(fam, "F14_baseline_classA", "F14_v2ActivationDecay_0.018",
                 "F14_sensitivity")
    add(fam, "F14_sensitivity", 1, "declared_parameter_count", 1, "parameters",
        "v2ActivationDecay only")
    add(fam, "F14_sensitivity", 1, "effective_parameter_count", 0, "parameters",
        "v2ActivationDecay is not read by the derivative path")
    add(fam, "F14_sensitivity", 1, "multifactor_testable", 0, "bool",
        "one declared factor cannot estimate interactions")
    add(fam, "F14_sensitivity", 1, "max_abs_difference_all_state",
        max(get_row(fam, "F14_sensitivity", f"max_abs_difference_{k}") or 0.0
            for k in ["A", "M", "D", "B", "S", "local_tension"]), "state")


# ---------------------------------------------------------------------------
# Provenance / determinism
# ---------------------------------------------------------------------------
def analyse_provenance():
    index = P4 / "manifests" / "run_index.csv"
    if not index.is_file():
        return
    df = pd.read_csv(index)
    det_rows = []
    for (family, arm), g in df.groupby(["family", "arm"]):
        hashes = g["trajectory_sha256"].dropna().unique().tolist()
        replicated = len(g) > 1
        identical = bool(replicated and len(hashes) == 1)
        det_rows.append({
            "family": family, "arm": arm, "replicates": len(g),
            "distinct_trajectory_hashes": len(hashes),
            "byte_identical": identical,
            "determinism_status": ("BYTE_IDENTICAL" if identical
                                   else "SINGLE_RUN" if not replicated
                                   else "MISMATCH"),
            "trajectory_sha256": hashes[0] if len(hashes) == 1 else ";".join(hashes),
        })
    det = pd.DataFrame(det_rows).sort_values(["family", "arm"])
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    det.to_csv(ANALYSIS / "determinism.csv", index=False)
    prov = []
    for _, r in df.iterrows():
        cls = str(r["class"])
        overrides = "" if pd.isna(r["overrides"]) else str(r["overrides"]).strip()
        checks = {
            "contract_ok": str(r["contract"]).startswith("2f1ce0ed"),
            "hashes_present": bool(str(r["initial_hash"])) and bool(str(r["schedule_hash"])),
            "classB_has_override": (cls != "CLASS_B") or bool(overrides),
            "classA_no_override": (cls == "CLASS_B") or not overrides,
        }
        prov.append({
            "run_id": r["run_id"], "family": r["family"], "arm": r["arm"],
            "class": cls, **{k: int(v) for k, v in checks.items()},
        })
    prov_df = pd.DataFrame(prov)
    prov_df["unique_run_id"] = ~prov_df.duplicated("run_id")
    prov_df.to_csv(ANALYSIS / "provenance.csv", index=False)


# ---------------------------------------------------------------------------
# Metric lookup + acceptance
# ---------------------------------------------------------------------------
def get_row(family, arm, metric):
    for r in ROWS:
        if r["family"] == family and r["arm"] == arm and r["metric"] == metric:
            return r["value"]
    return None


def acceptance_rows():
    out = []

    def ev(fam, criterion, spec, observed, verdict, classification, reason):
        out.append({"family": fam, "criterion": criterion, "spec_reference": spec,
                    "observed": observed, "verdict": verdict,
                    "classification": classification, "reason": reason})

    # F01
    r = get_row("F01", "F01_canonical", "ds_decomposition_max_abs_residual")
    ev("F01", "S derivative sign sequence (decomposition identity)", "point14",
       r, "PASS" if finite(r) and r < 1e-12 else "FAIL",
       "" if finite(r) and r < 1e-12 else "NUMERICAL_FAILURE",
       "dS must equal build + recenter - impulse loss - burst loss")
    r = get_row("F01", "F01_canonical", "min_impulse_with_impulse_loss")
    ev("F01", "Impulse damage only above the production threshold", "point14",
       r, "PASS" if finite(r) and r > S_IMPULSE_THRESHOLD else "FAIL",
       "" if finite(r) and r > S_IMPULSE_THRESHOLD else "SCIENTIFIC_FAILURE",
       f"first loss-bearing impulse must exceed {S_IMPULSE_THRESHOLD}")
    r = get_row("F01", "F01_canonical_vs_spread", "impulse_loss_difference")
    ev("F01", "Clustered vs spread damage at equal mining count", "point3/point14",
       r, "PASS" if finite(r) and r > 0 else "FAIL",
       "" if finite(r) and r > 0 else "SCIENTIFIC_FAILURE",
       "clustered mining should incur greater impulse loss")
    r = get_row("F01", "F01_recenter_only", "recenter_relative_rate_error_low")
    r2 = get_row("F01", "F01_recenter_only", "recenter_relative_rate_error_high")
    ok = finite(r) and finite(r2) and r < 0.01 and r2 < 0.01
    ev("F01", "Passive recentering matches the production rate", "point3/point14",
       (r, r2), "PASS" if ok else "FAIL",
       "" if ok else "SCIENTIFIC_FAILURE",
       "fitted rate must match sRecenterRate within 1%")
    r = get_row("F01", "F01_canonical", "build_active_records")
    ev("F01", "S rises under sustained sub-threshold activity", "point3/point14",
       r, "NOT_TESTED" if r == 0 else "PASS",
       "INCONCLUSIVE" if r == 0 else "",
       "the stability gate never qualifies, so the build branch is never exercised")
    r = get_row("F01", "F01_canonical", "horizon_over_recenter_half_life")
    ev("F01", "Recovery toward neutral within the pre-registered horizon", "point14",
       r, "INCONCLUSIVE" if finite(r) and r < 0.1 else "PASS",
       "INCONCLUSIVE" if finite(r) and r < 0.1 else "",
       "the 600-tick horizon is a small fraction of the recenter half-life")

    # F02
    r = get_row("F02", "F02_canonical", "peak_non_decreasing_with_magnitude")
    ev("F02", "Monotone response below the clamp", "point14", r,
       "PASS" if r == 1 else "FAIL",
       "" if r == 1 else "SCIENTIFIC_FAILURE",
       "peak A must not fall as impulse magnitude rises")
    r = get_row("F02", "F02_canonical", "clamp_breaches")
    r2 = get_row("F02", "F02_clamp_strong", "clamp_hits")
    ok = r == 0 and (r2 or 0) >= 1
    ev("F02", "No value above the clamped maximum; clamp exercised", "point14",
       (r, r2), "PASS" if ok else "FAIL",
       "" if ok else "SCIENTIFIC_FAILURE",
       "A <= v2ClampMax = 4.0; the strong impulse reaches exactly 4.0")
    r = get_row("F02", "F02_single_impulse_decay", "decay_monotone_violations")
    ev("F02", "Monotone decay envelope", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE",
       "single-impulse tail must be non-increasing")
    r = get_row("F02", "F02_unloaded_boundary", "unloaded_center_A_range")
    r2 = get_row("F02", "F02_unloaded_boundary", "loaded_neighbor_max_A")
    ok = r == 0 and finite(r2) and r2 > 0
    ev("F02", "Transport does not create activation in an unloaded cell", "point3/point14",
       (r, r2), "PASS" if ok else "FAIL",
       "" if ok else "SCIENTIFIC_FAILURE",
       "the unloaded cell keeps its persisted value while loaded neighbours evolve")

    # F03
    r = get_row("F03", "F03_canonical", "first_memory_timer_s")
    ev("F03", "Memory forms only above the 10 s production gate", "point14", r,
       "PASS" if finite(r) and r >= 10.0 - 1e-9 else "FAIL",
       "" if finite(r) and r >= 10.0 - 1e-9 else "SCIENTIFIC_FAILURE",
       "first M>0 must follow memoryTimer >= memoryQualificationSeconds")
    r = get_row("F03", "F03_initial_memory", "memory_decay_violations")
    r2 = get_row("F03", "F03_long_decay", "memory_decay_violations")
    ev("F03", "Monotone post-input memory decay", "point14", (r, r2),
       "PASS" if r == 0 and r2 == 0 else "FAIL",
       "" if r == 0 and r2 == 0 else "SCIENTIFIC_FAILURE",
       "zero-input M must be non-increasing")
    r = get_row("F03", "F03_canonical", "memory_max_left")
    r2 = get_row("F03", "F03_canonical", "memory_max_center")
    ev("F03", "Diffusion toward loaded neighbours", "point14", (r, r2),
       "PASS" if finite(r) and finite(r2) and 0 < r < r2 else "FAIL",
       "" if finite(r) and finite(r2) and 0 < r < r2 else "SCIENTIFIC_FAILURE",
       "neighbour M must be positive and below the centre")
    r = get_row("F03", "F03_vs_F02", "memory_over_activation_half_life")
    ev("F03", "Memory decays more slowly than activation", "point3", r,
       "PASS" if finite(r) and r > 1 else "FAIL",
       "" if finite(r) and r > 1 else "SCIENTIFIC_FAILURE",
       "fitted memory half-life / activation half-life")

    # F04
    r = get_row("F04", "F04_canonical", "depth_over_dynamic_max")
    ev("F04", "Bounded depth", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE",
       "D must stay within the dynamic maximum 3.0 and clamp 4.0")
    r = get_row("F04", "F04_growth", "growth_violations")
    ev("F04", "Monotone growth under sustained exposure", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE",
       "the depth ledger overshoots then settles, so growth is non-monotone")
    r = get_row("F04", "F04_zero_input", "no_exposure_max_dD")
    ev("F04", "No growth without exposure", "point14", r,
       "PASS" if finite(r) and r <= 1e-12 else "FAIL",
       "" if finite(r) and r <= 1e-12 else "SCIENTIFIC_FAILURE",
       "max dD must be <= 0 with zero input")
    r = get_row("F04", "F04_erosion_long", "erosion_violations")
    ev("F04", "Monotone erosion without exposure", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE",
       "zero-input D must be non-increasing")
    r = get_row("F04", "F04_growth", "growth_peak")
    ev("F04", "Saturation at the production maximum", "point3/point14", r,
       "INCONCLUSIVE" if finite(r) and r < DEPTH_DYNAMIC_MAX else "PASS",
       "INCONCLUSIVE" if finite(r) and r < DEPTH_DYNAMIC_MAX else "",
       "observed peak is far below the 3.0 dynamic maximum; saturation is not resolved")

    # F05
    r = get_row("F05", "F05_initial_center", "b_only_regional_target_max")
    ev("F05", "A B-only perturbation creates no regional target",
       "point2/point14", r,
       "PASS" if finite(r) and r == 0 else "INCONCLUSIVE",
       "" if finite(r) and r == 0 else "INCONCLUSIVE",
       "B is excluded from RegionalBaseline.persistentContribution")
    r = get_row("F05", "F05_persistent_center", "center_rises")
    r2 = get_row("F05", "F05_persistent_center", "adjacent_card_rises")
    ev("F05", "Neighbourhood baseline response with correct sign", "point3/point14",
       (r, r2), "PASS" if r == 1 and r2 == 1 else "FAIL",
       "" if r == 1 and r2 == 1 else "SCIENTIFIC_FAILURE",
       "a persisted M/D centre perturbation must raise centre and neighbours")
    r = get_row("F05", "F05_persistent_center",
                "distance_decay_ratio_corner_over_adjacent")
    ev("F05", "Weaker response with distance", "point3/point14", r,
       "PASS" if finite(r) and r < 1 else "FAIL",
       "" if finite(r) and r < 1 else "SCIENTIFIC_FAILURE",
       "corner response must be smaller than adjacent response")
    ev("F05", "Weaker response at the loaded boundary", "point3/point14", None,
       "NOT_TESTED", "INCONCLUSIVE",
       "all Phase 4 F05 arms load the full 5x5 grid; no boundary contrast exists")

    # F06
    r = get_row("F06", "F06_canonical", "direction_matches_gradient")
    ev("F06", "Transport direction follows the gradient", "point14", r,
       "PASS" if r == 1 else "FAIL",
       "" if r == 1 else "SCIENTIFIC_FAILURE",
       "source cell loses and all lower neighbours gain")
    r = get_row("F06", "F06_canonical", "symmetry_max_abs_A_difference")
    ev("F06", "Symmetric controls stay symmetric", "point14", r,
       "PASS" if finite(r) and r < 1e-12 else "FAIL",
       "" if finite(r) and r < 1e-12 else "NUMERICAL_FAILURE",
       "mirror cells must match")
    r = get_row("F06", "F06_boundary_comparison", "unloaded_differs_from_zero_state")
    r2 = get_row("F06", "F06_boundary_comparison", "zero_state_differs_from_absent")
    ev("F06", "Unloaded cells are not treated as zero-state", "point3/point14",
       (r, r2), "PASS" if r == 1 and r2 == 1 else "FAIL",
       "" if r == 1 and r2 == 1 else "SCIENTIFIC_FAILURE",
       "a persisted A=0.2 unloaded cell must differ from A=0.0 and from absence")

    # F07
    r = get_row("F07", "F07_canonical", "sourceless_channel_leakage")
    ev("F07", "Only scheduled aspects move", "point14", r,
       "PASS" if finite(r) and r == 0 else "FAIL",
       "" if finite(r) and r == 0 else "SCIENTIFIC_FAILURE",
       "thermal and hydrological have no event source")
    r = get_row("F07", "F07_modal_disabled", "all_channels_zero")
    ev("F07", "No response without modal input", "point14", r,
       "PASS" if r == 1 else "FAIL",
       "" if r == 1 else "SCIENTIFIC_FAILURE",
       "modal-disabled arm must stay identically zero")
    r = get_row("F07", "F07_canonical", "industrial_decay_violations")
    ev("F07", "Filter response is monotone", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE",
       "intensity must decay monotonically after the last aspect input")
    r = get_row("F07", "F07_canonical", "exposure_lags_intensity")
    ev("F07", "Exposure lags intensity", "point3/point14", r,
       "PASS" if r == 1 else "INCONCLUSIVE",
       "" if r == 1 else "INCONCLUSIVE",
       "peak exposure tick must follow peak intensity tick")
    r = get_row("F07", "F07_no_aspect_inputs", "industrial_from_mining_max")
    ev("F07", "Event-derived EXTRACTIVE is not cross-aspect leakage", "point2/point3",
       r, "PASS" if finite(r) and r > 0 else "INCONCLUSIVE",
       "" if finite(r) and r > 0 else "INCONCLUSIVE",
       "MINING_STONE is itself an EXTRACTIVE source")

    # F08
    r = get_row("F08", "F08_canonical", "local_tension_formula_max_abs_residual")
    ev("F08", "Local T matches the production formula", "point14", r,
       "PASS" if finite(r) and r < 1e-12 else "FAIL",
       "" if finite(r) and r < 1e-12 else "NUMERICAL_FAILURE",
       "independent recomputation of weighted substrate formula")
    r = get_row("F08", "F08_canonical", "global_tension_max_abs_residual")
    ev("F08", "Global mean equals the loaded-cell mean", "point14", r,
       "PASS" if finite(r) and r < 1e-12 else "FAIL",
       "" if finite(r) and r < 1e-12 else "NUMERICAL_FAILURE",
       "per-step recomputation over loaded cells")
    r = get_row("F08", "F08_canonical", "local_tension_out_of_unit_interval")
    ev("F08", "Local T stays in [0,1]", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE", "")
    r = get_row("F08", "F08_canonical", "loaded_set_changes")
    ev("F08", "Loaded set stable during the run", "point14", r,
       "PASS" if r == 0 else "INCONCLUSIVE",
       "" if r == 0 else "INCONCLUSIVE", "")

    # F09
    r = get_row("F09", "fixture_suite", "failures")
    ev("F09", "Production and reference region aggregation agree on every field",
       "point14", r, "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "IMPLEMENTATION_FAILURE",
       "13 fixtures / 21 refreshes matched by canonical chunk set")
    r = get_row("F09", "fixture_suite", "max_abs_diff_production_reference")
    ev("F09", "Numeric agreement tolerance", "point14", r,
       "PASS" if finite(r) and r <= 1e-12 else "FAIL",
       "" if finite(r) and r <= 1e-12 else "NUMERICAL_FAILURE",
       "1e-12 field tolerance")
    ev("F09", "World diagnostics / player feedback / particles", "point15", None,
       "NOT_TESTED", "CLASS_D_EXCLUDED",
       "outside the headless Phase 4 claim")

    # F10
    r = get_row("F10", "fixture_suite", "fixture_failures")
    r2 = get_row("F10", "fixture_suite", "threshold_failures")
    ev("F10", "Production decision layer and reference model agree", "point14",
       (r, r2), "PASS" if r == 0 and r2 == 0 else "FAIL",
       "" if r == 0 and r2 == 0 else "IMPLEMENTATION_FAILURE",
       "16 fixtures plus 48 threshold cases")
    r = get_row("F10", "fixture_suite", "max_abs_diff_production_reference")
    ev("F10", "Numeric agreement tolerance", "point14", r,
       "PASS" if finite(r) and r <= 1e-12 else "FAIL",
       "" if finite(r) and r <= 1e-12 else "NUMERICAL_FAILURE",
       "1e-12 field tolerance")
    ev("F10", "Actual block mutation, path wear and world placement", "point15",
       None, "NOT_TESTED", "CLASS_D_EXCLUDED",
       "BLOCKED/CLASS D; the mutation emulator is not a world claim")

    # F11
    r = get_row("F11", "F11_canonical", "change_norm_monotone_fraction")
    ev("F11", "Zero-input change norm decreases monotonically", "point14", r,
       "PASS" if finite(r) and r == 1.0 else "FAIL",
       "" if finite(r) and r == 1.0 else "SCIENTIFIC_FAILURE",
       "change norm must be non-increasing")
    r = get_row("F11", "F11_canonical", "change_norm_converged_below_1e-6")
    r2 = get_row("F11", "F11_long_relax", "change_norm_final")
    ev("F11", "Zero-input fixed point reached within the horizon", "point14",
       (r, r2), "PASS" if r == 1 else "INCONCLUSIVE",
       "" if r == 1 else "INCONCLUSIVE",
       "canonical and 20-minute arms both remain above 1e-6")
    r = get_row("F11", "F11_perturbation_vs_canonical", "A_gap_decay_ratio")
    ev("F11", "Small perturbations decay around the fixed point", "point3/point14",
       r, "PASS" if finite(r) and r < 1 else "FAIL",
       "" if finite(r) and r < 1 else "SCIENTIFIC_FAILURE",
       "initial 1e-4 A gap must shrink")
    r = get_row("F11", "F11_sustained", "change_norm_final")
    r2 = get_row("F11", "F11_sustained", "change_norm_quiet_final")
    ev("F11", "No divergence or limit cycle under sustained input", "point14",
       (r, r2), "INCONCLUSIVE", "INCONCLUSIVE",
       "response is bounded but the forcing is impulsive and no fixed point is reached")

    # F12
    r = get_row("F12", "F12_loop", "max_abs_separation_S")
    ev("F12", "Reproducible loop area above the numeric noise floor", "point14",
       r, "PASS" if finite(r) and r > 1e-12 else "INCONCLUSIVE",
       "" if finite(r) and r > 1e-12 else "INCONCLUSIVE",
       "deterministic replicates; 1e-12 numeric floor")
    r = get_row("F12", "F12_relaxation", "separation_abs_monotone_fraction_D")
    ev("F12", "Residual separation decays during relaxation", "point3", r,
       "PASS" if finite(r) and r == 1.0 else "FAIL",
       "" if finite(r) and r == 1.0 else "SCIENTIFIC_FAILURE",
       "|ascending - descending| for D must shrink after the matched hold")
    r = get_row("F12", "F12_design", "residual_over_ramp_D")
    ev("F12", "Matched final condition clearly overlaps (no-hysteresis null)",
       "point3/point14", r,
       "PASS" if finite(r) and r < 0.01 else "INCONCLUSIVE",
       "" if finite(r) and r < 0.01 else "INCONCLUSIVE",
       "D retains a slow residual of the ramp separation; it is decaying but not resolved")
    r = get_row("F12", "F12_design", "dwell_over_D_half_life")
    ev("F12", "Dwell time resolves the slower relaxation", "point14", r,
       "PASS" if finite(r) and r >= 1 else "INCONCLUSIVE",
       "" if finite(r) and r >= 1 else "INCONCLUSIVE",
       "90-tick dwell is far shorter than the fitted D half-life")

    # F13
    r = get_row("F13", "F13_canonical", "local_tension_decay_violations")
    ev("F13", "Monotone tension decay without input", "point14", r,
       "PASS" if r == 0 else "FAIL",
       "" if r == 0 else "SCIENTIFIC_FAILURE", "")
    r = get_row("F13", "F13_canonical", "M_decay_violations")
    r2 = get_row("F13", "F13_canonical", "D_decay_violations")
    ev("F13", "Monotone M and D decay without input", "point14", (r, r2),
       "PASS" if r == 0 and r2 == 0 else "FAIL",
       "" if r == 0 and r2 == 0 else "SCIENTIFIC_FAILURE",
       "M and D show an early rise before decaying")
    r = get_row("F13", "F13_input_contrast", "residual_difference_local_tension")
    ev("F13", "Higher reproducible residual with ongoing input", "point14", r,
       "PASS" if finite(r) and r > 0 else "FAIL",
       "" if finite(r) and r > 0 else "SCIENTIFIC_FAILURE",
       "input arm residual minus zero-input residual")
    r = get_row("F13", "F13_design", "canonical_horizon_over_D_half_life")
    ev("F13", "Horizon covers the slowest recovery", "point14", r,
       "PASS" if finite(r) and r >= 1 else "INCONCLUSIVE",
       "" if finite(r) and r >= 1 else "INCONCLUSIVE",
       "2000 ticks are much shorter than the fitted D half-life")

    # F14
    r = get_row("F14", "F14_sensitivity", "max_abs_difference_all_state")
    ev("F14", "Reproducible directional response at the declared level", "point14",
       r, "INCONCLUSIVE" if finite(r) and abs(r) <= 1e-12 else "PASS",
       "EXPERIMENT_DESIGN_FAILURE" if finite(r) and abs(r) <= 1e-12 else "",
       "v2ActivationDecay is not read by the derivative path; the declared override cannot act")
    r = get_row("F14", "F14_sensitivity", "effective_parameter_count")
    ev("F14", "Declared parameter is effective in the production path", "point11/point14",
       r, "PASS" if r and r > 0 else "INCONCLUSIVE",
       "EXPERIMENT_DESIGN_FAILURE" if not r else "",
       "the specification declared a parameter that is stored but not consumed")
    r = get_row("F14", "F14_sensitivity", "multifactor_testable")
    ev("F14", "One-factor versus multi-factor difference is documented", "point14",
       r, "INCONCLUSIVE", "EXPERIMENT_DESIGN_FAILURE",
       "only one factor is declared; interactions are not identifiable")
    return pd.DataFrame(out)


FAMILY_VERDICTS = {
    "F01": ("CONDITIONAL_RESULT", "INCONCLUSIVE",
            "Decomposition, threshold damage and recentering validated; the S-build branch is never "
            "exercised and the 600-tick horizon is a fraction of the recenter half-life."),
    "F02": ("PASS", "",
            "Monotone magnitude response, clamp hold and monotone decay all satisfied."),
    "F03": ("PASS", "",
            "Gate timing, monotone decay and neighbour diffusion all satisfied."),
    "F04": ("CONDITIONAL_RESULT", "SCIENTIFIC_FAILURE",
            "Boundedness, erosion and zero-input quiescence hold; growth under continuous exposure "
            "is non-monotone and saturation at the production maximum is not reached."),
    "F05": ("CONDITIONAL_RESULT", "INCONCLUSIVE",
            "Regional coupling and distance decay validated with an M/D perturbation; the "
            "loaded-boundary contrast was not tested."),
    "F06": ("PASS", "",
            "Direction, mirror symmetry and persisted unloaded-state semantics all satisfied."),
    "F07": ("PASS", "",
            "Only sourced channels move, modal-disabled is zero, filter response is monotone and "
            "exposure lags intensity."),
    "F08": ("PASS", "",
            "Local and global tension identities hold to machine precision."),
    "F09": ("PASS", "",
            "Production and reference region aggregation agree on every fixture field; world "
            "diagnostics remain outside scope."),
    "F10": ("PASS", "",
            "Production decision layer and reference model agree on every fixture and threshold "
            "case; world mutation remains CLASS D."),
    "F11": ("CONDITIONAL_RESULT", "INCONCLUSIVE",
            "Zero-input norms decrease monotonically and perturbations decay, but no fixed point "
            "is reached within either horizon and the driven arm is a bounded periodic response."),
    "F12": ("INCONCLUSIVE", "INCONCLUSIVE",
            "A reproducible ramp loop exists, but it collapses at the matched final condition and "
            "during relaxation; dwell time is far shorter than the slow state, so true bistability "
            "is neither demonstrated nor excluded."),
    "F13": ("CONDITIONAL_RESULT", "SCIENTIFIC_FAILURE",
            "Tension decays monotonically and input raises the residual, but M and D are "
            "transiently non-monotone and the horizon is far shorter than the D half-life."),
    "F14": ("INCONCLUSIVE", "EXPERIMENT_DESIGN_FAILURE",
            "The declared CLASS B parameter is stored but not consumed by the derivative path, so "
            "the experiment has zero numerical effect and cannot test sensitivity."),
}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
ANALYSERS = {
    "F01": analyse_f01, "F02": analyse_f02, "F03": analyse_f03, "F04": analyse_f04,
    "F05": analyse_f05, "F06": analyse_f06, "F07": analyse_f07, "F08": analyse_f08,
    "F09": analyse_f09, "F10": analyse_f10, "F11": analyse_f11,
    # F13 runs before F12: F12's dwell-time adequacy uses the fitted F13 D half-life.
    "F13": analyse_f13, "F12": analyse_f12, "F14": analyse_f14,
}


def main(argv):
    wanted = argv[1:] or list(ANALYSERS)
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    for fam in wanted:
        fn = ANALYSERS[fam]
        try:
            fn()
            print(f"{fam}: analysed")
        except Exception as exc:  # noqa: BLE001
            print(f"{fam}: ERROR {type(exc).__name__}: {exc}")
            raise
    if ROWS:
        df = pd.DataFrame(ROWS)
        for fam, g in df.groupby("family"):
            d = ANALYSIS / fam
            d.mkdir(parents=True, exist_ok=True)
            g.to_csv(d / "metrics.csv", index=False)
        df.to_csv(ANALYSIS / "metrics_all.csv", index=False)
    if not wanted or set(wanted) == set(ANALYSERS):
        analyse_provenance()
        acc = acceptance_rows()
        acc.to_csv(ANALYSIS / "acceptance.csv", index=False)
        for fam, g in acc.groupby("family"):
            d = ANALYSIS / fam
            d.mkdir(parents=True, exist_ok=True)
            g.to_csv(d / "acceptance.csv", index=False)
        verdicts = pd.DataFrame([
            {"family": f, "verdict": v, "classification": c, "summary": s}
            for f, (v, c, s) in FAMILY_VERDICTS.items()
        ]).sort_values("family")
        verdicts.to_csv(ANALYSIS / "family_verdicts.csv", index=False)
        # Per-family machine-readable summary for the reports.
        for fam in ANALYSERS:
            g = df[df.family == fam] if ROWS else pd.DataFrame()
            payload = {
                "family": fam,
                "verdict": FAMILY_VERDICTS[fam][0],
                "classification": FAMILY_VERDICTS[fam][1],
                "summary": FAMILY_VERDICTS[fam][2],
                "metrics": g.to_dict(orient="records") if len(g) else [],
            }
            d = ANALYSIS / fam
            d.mkdir(parents=True, exist_ok=True)
            (d / "summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print("acceptance rows:", len(acc))
        print("family verdicts:", len(verdicts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
