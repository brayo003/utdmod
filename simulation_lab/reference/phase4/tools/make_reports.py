#!/usr/bin/env python3
"""Generate the Phase 4 family reports and the consolidated scientific report.

The generator only reads frozen Phase 4 analysis tables and run metadata. It never
touches a run, a config, the baseline, or production source.
"""
from __future__ import annotations

import pandas as pd
from pathlib import Path

P4 = Path(__file__).resolve().parents[1]
OUT = P4 / "reports"
M = pd.read_csv(P4 / "analysis/metrics_all.csv")
ACC = pd.read_csv(P4 / "analysis/acceptance.csv")
RUNS = pd.read_csv(P4 / "manifests/run_index.csv")
DET = pd.read_csv(P4 / "analysis/determinism.csv")
PROV = pd.read_csv(P4 / "analysis/provenance.csv")
VERD = pd.read_csv(P4 / "analysis/family_verdicts.csv").set_index("family")

TITLES = {
    "F01": "Structural resistance formation, damage and recentering",
    "F02": "Activation response, clamp and decay",
    "F03": "Memory formation, gating and diffusion",
    "F04": "Field-depth growth, erosion and boundedness",
    "F05": "Baseline and regional coupling",
    "F06": "Spatial transport direction and boundary semantics",
    "F07": "Aspect and modal-filter dynamics",
    "F08": "Local/global tension consistency",
    "F09": "Region lifecycle aggregation",
    "F10": "Path eligibility and decision layer",
    "F11": "Equilibria and stability",
    "F12": "Bistability and hysteresis",
    "F13": "Relaxation and recovery",
    "F14": "CLASS B parameter sensitivity",
}

SPECS = {
    "F01": "simulation_lab/reference/experiments/F01_S_formation/experiment.properties",
    "F02": "simulation_lab/reference/experiments/F02_activation_dynamics/experiment.properties",
    "F03": "simulation_lab/reference/experiments/F03_memory_dynamics/experiment.properties",
    "F04": "simulation_lab/reference/experiments/F04_field_depth_dynamics/experiment.properties",
    "F05": "simulation_lab/reference/experiments/F05_b_regional_coupling/experiment.properties",
    "F06": "simulation_lab/reference/experiments/F06_spatial_transport/experiment.properties",
    "F07": "simulation_lab/reference/experiments/F07_aspect_modal_dynamics/experiment.properties",
    "F08": "simulation_lab/reference/experiments/F08_local_global_tension/experiment.properties",
    "F09": "simulation_lab/reference/experiments/F09_region_lifecycle/experiment.properties",
    "F10": "simulation_lab/reference/experiments/F10_path_formation/experiment.properties",
    "F11": "simulation_lab/reference/experiments/F11_equilibria_stability/experiment.properties",
    "F12": "simulation_lab/reference/experiments/F12_bistability_hysteresis/experiment.properties",
    "F13": "simulation_lab/reference/experiments/F13_relaxation_recovery/experiment.properties",
    "F14": "simulation_lab/reference/experiments/F14_parameter_sensitivity/experiment.properties",
}


def val(fam, arm, metric):
    row = M[(M.family == fam) & (M.arm == arm) & (M.metric == metric)]
    if not len(row):
        return None
    x = row.value.iloc[0]
    try:
        return float(x)
    except (TypeError, ValueError):
        return x


def f(x, n=6):
    if x is None:
        return "n/a"
    if isinstance(x, str):
        return x
    if pd.isna(x):
        return "n/a"
    if x == 0:
        return "0"
    if abs(x) < 1e-3 or abs(x) >= 1e4:
        return f"{x:.{n}e}"
    return f"{x:.{n}g}"


def pct(x):
    return f"{100.0 * x:.3g}%"


def run_table(fam):
    g = RUNS[RUNS.family == fam]
    rows = ["| Arm | Class | Replicates | Records | Determinism | Trajectory status |",
            "|---|---|---:|---:|---|---|"]
    for arm, a in g.groupby("arm", sort=True):
        det = DET[(DET.family == fam) & (DET.arm == arm)]
        status = det.determinism_status.iloc[0] if len(det) else "n/a"
        reps = len(a)
        rec = int(a.records.iloc[0]) if "records" in a and pd.notna(a.records.iloc[0]) else "n/a"
        rows.append(f"| `{arm}` | {a['class'].iloc[0]} | {reps} | {rec} | "
                    f"{status} | {','.join(sorted(set(a.status)))} |")
    return "\n".join(rows)


def cfg_table(fam):
    d = P4 / "configs" / fam
    if not d.is_dir():
        return None
    rows = ["| Arm | Grid | Ticks | Integrate every | Input lines | Aspect lines | Modal |",
            "|---|---|---:|---:|---:|---:|---|"]
    for p in sorted(d.glob("*.properties")):
        text = p.read_text(encoding="utf-8")
        kv = {}
        for ln in text.splitlines():
            if "=" in ln and not ln.lstrip().startswith("#"):
                k, v = ln.split("=", 1)
                kv.setdefault(k.strip(), []).append(v.strip())
        grid = f"{kv.get('grid.width', ['?'])[0]}x{kv.get('grid.height', ['?'])[0]}"
        ticks = kv.get("ticks", ["?"])[0]
        every = kv.get("integration.every", ["?"])[0]
        ninp = sum(1 for k in kv if k == "input" or k == "input.range" or k == "input.series")
        nasp = sum(1 for k in kv if k.startswith("aspect"))
        modal = kv.get("modal.enabled", ["?"])[0]
        rows.append(f"| `{p.stem}` | {grid} | {ticks} | {every} | {ninp} | {nasp} | {modal} |")
    return "\n".join(rows)


def metrics_table(fam, items):
    rows = ["| Arm | Measurement | Value | Unit |", "|---|---|---:|---|"]
    for arm, metric, label in items:
        x = val(fam, arm, metric)
        unit = M[(M.family == fam) & (M.metric == metric)].unit
        u = unit.iloc[0] if len(unit) else ""
        rows.append(f"| `{arm}` | {label} | {f(x)} | {u} |")
    return "\n".join(rows)


def acceptance_table(fam):
    g = ACC[ACC.family == fam]
    rows = ["| # | Pre-registered criterion | Observed | Verdict | Classification |",
            "|---:|---|---:|---|---|"]
    for i, (_, r) in enumerate(g.iterrows(), 1):
        obs = str(r.observed).replace("|", "/")
        cls = "" if pd.isna(r.classification) or str(r.classification) in ("", "nan") else r.classification
        rows.append(f"| {i} | {r.criterion} | {obs} | **{r.verdict}** | {cls} |")
    return "\n".join(rows)


def header(fam):
    v = VERD.loc[fam]
    cls = "" if pd.isna(v.classification) else str(v.classification)
    return f"""# {fam} — {TITLES[fam]}

**Phase 4 family report.** Phase 4 authorizes CLASS A families F01–F13 and the
single-factor CLASS B family F14. This report covers `{fam}` only and never merges
CLASS A production-default evidence with CLASS B parameter-variation evidence.

| Field | Value |
|---|---|
| Family | `{fam}` — {TITLES[fam]} |
| Authorized class | {'CLASS B' if fam == 'F14' else 'CLASS A'} |
| Frozen specification | `{SPECS[fam]}` |
| Configs | `simulation_lab/reference/phase4/configs/{fam}/` |
| Runs | `simulation_lab/reference/phase4/runs/{fam}/` |
| Analysis | `simulation_lab/reference/phase4/analysis/{fam}/` |
| Family verdict | **{v.verdict}** |
| Failure classification | **{cls or 'none'}** |
| Baseline manifest | `simulation_lab/reference/phase4/baseline/` (SHA-256 `4b3e5be4…ac2b2a8`) |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Reference source | `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227` |

Sections A–M follow the Phase 4 report contract.
"""


def sections(fam, A, B, C, D, E, F, G, H, I, J, K, L, M_):
    return f"""
## A. Question

{A}

## B. Hypotheses

{B}

## C. Design and controls

{C}

{cfg_table(fam) or ''}

## D. Initial conditions and parameters

{D}

## E. Schedules and controls

{E}

## F. Execution and provenance

{F}

## G. Raw summary

{G}

## H. Quantitative analysis

{H}

## I. Replication and determinism

{I}

## J. Acceptance evaluation

{J}

## K. Failure and limitation analysis

{K}

## L. Scientific verdict

{L}

## M. Remaining questions

{M_}
"""


def write_family(fam, **kw):
    body = header(fam) + sections(fam, **kw)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{fam}_REPORT.md").write_text(body, encoding="utf-8")
    print("wrote", fam)


# ===========================================================================
# F01
# ===========================================================================
write_family(
    "F01",
    A="""How does structural resistance `S` build under stable memory/depth and sustained
non-bursty activity; how much impulse damage occurs above threshold; does burst-rate
change damage relative to the same total non-bursty input; and how fast does `S`
recenter toward neutral after input stops?

The question is answered only for the headless production reference model. It makes
no claim about block hardness, gameplay balance, or any live Minecraft world.""",
    B="""- **H1 (build).** Under sustained sub-threshold activity with stable `M`/`D`, `S`
  rises monotonically toward neutral or above it through the production build branch.
- **H2 (impulse discontinuity).** A single impulse above the production threshold
  causes a discontinuous `S` loss; an impulse below threshold causes none.
- **H3 (burst dependence).** Clustered (bursty) mining damages `S` more than the same
  total input delivered without clustering.
- **H4 (recentering).** With input removed, the passive recenter term drives `S`
  monotonically toward the neutral value `S = 0.5` at the production rate.""",
    C="""All arms are CLASS A, use production equations and production defaults with no
overrides, and differ only in their declared initial state and input schedule.

- `F01_canonical` — the frozen canonical 600-tick schedule: periodic `WALK` plus a
  clustered `MINING_STONE`/`MINING_DIAMOND` burst.
- `F01_zero_input` — same grid/initial state with no input; null control for the
  decomposition and for passive recentering.
- `F01_spread_impulses` — the same number and types of mining events as the canonical
  burst, spread one per 40 ticks; isolates clustering from total input.
- `F01_stable_gate` — sub-burst `CUSTOM` activity every 5 ticks over 1200 ticks with an
  elevated initial depth; attempts to reach the production stability gate.
- `F01_stable_long` — sustained below-threshold mining every 20 ticks over 6000 ticks.
- `F01_long_walk` — canonical walk over 6000 ticks, zero-impulse horizon check.
- `F01_recenter_only` — zero input, two opposite `S` displacements (`0.1` and `0.9`),
  24000 ticks; clean recenter-rate fit.

The gate is a production condition (120 s stable activity); no parameter was changed
to make it reachable. Exploratory dry runs at `CUSTOM` magnitudes `0.038` and
`0.0395` are diagnostics only and are not counted as arms of this family.""",
    D="""The canonical grid is 3×3 with every cell loaded. Initial state is
`A=0.10, M=0.20, D=0.05, B=0.10, S=0.50`; the recenter arm displaces one cell to
`S=0.10` and another to `S=0.90`. Production defaults are pinned by parameter hash
`19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`; the contract
hash is `2f1ce0ed…e58725`. `sRecenterRate` is `1/86400` per second, applied at
`dt = 0.25 s`, i.e. `1.157407407e-05` per integration step. The neutral value is
`S = 0.5`; the production impulse threshold used in the analysis is `0.060`.""",
    E="""The canonical schedule delivers `WALK` every 10 ticks from tick 5 to 595, a
six-step `MINING_STONE` series at tick 200, and a four-step `MINING_DIAMOND` series at
tick 260. The spread arm keeps the same ten mining events but at ticks
200, 240, …, 560. The recenter arm has zero input for 24000 ticks. Recording is every
5 ticks (`integration.every = 5`), giving 121 records per 600-tick run in the
canonical arms. All schedules are pinned by `schedule.hash` in `run_info.properties`.""",
    F="""15 runs were executed: 3 replicates each for canonical, spread and zero-input; 2 each
for recenter-only and stable-gate; 1 each for the two long arms. All 15 runs are
`status=OK`. Every run records contract `2f1ce0ed…`, reference source
`73af3e9f…`, parameter hash `19c3e762…`, the initial-state hash, the schedule hash,
and the raw `trajectory.csv`. Logs are under
`simulation_lab/reference/phase4/logs/F01_*.log`; the machine-readable index is
`simulation_lab/reference/phase4/manifests/run_index.csv`.

| Arm | Runs | Determinism | Observation |
|---|---:|---|---|
| `F01_canonical` | 3 | BYTE_IDENTICAL | build branch never active; impulse damage and recenter |
| `F01_zero_input` | 3 | BYTE_IDENTICAL | exact null |
| `F01_spread_impulses` | 3 | BYTE_IDENTICAL | same input, no clustering |
| `F01_recenter_only` | 2 | BYTE_IDENTICAL | clean opposite-displacement fit |
| `F01_stable_gate` | 2 | BYTE_IDENTICAL | gate not reached |
| `F01_stable_long` | 1 | SINGLE_RUN | long sub-threshold mining |
| `F01_long_walk` | 1 | SINGLE_RUN | zero impulse above threshold |""",
    G=metrics_table("F01", [
        ("F01_canonical", "ds_decomposition_max_abs_residual", "max |dS − build − recenter + losses|"),
        ("F01_canonical", "s_build_sum", "cumulative build term"),
        ("F01_canonical", "s_recenter_sum", "cumulative recenter term"),
        ("F01_canonical", "s_impulse_loss_sum", "cumulative impulse loss"),
        ("F01_canonical", "s_burst_loss_sum", "cumulative burst loss"),
        ("F01_canonical", "max_stability_gate", "maximum stability gate"),
        ("F01_canonical", "max_stability_timer_s", "maximum stability timer (s)"),
        ("F01_canonical", "impulse_records_above_threshold", "records above impulse threshold"),
        ("F01_canonical", "min_impulse_with_impulse_loss", "smallest impulse that caused loss"),
        ("F01_canonical", "s_final_step_mean", "final-step mean S"),
        ("F01_canonical", "horizon_over_recenter_half_life", "600-tick horizon / recenter half-life"),
        ("F01_zero_input", "s_final_step_mean", "final-step mean S, null"),
        ("F01_spread_impulses", "s_impulse_loss_sum", "spread cumulative impulse loss"),
        ("F01_spread_impulses", "s_burst_loss_sum", "spread cumulative burst loss"),
        ("F01_recenter_only", "recenter_rate_fit_low", "fitted recenter rate, S=0.1 cell"),
        ("F01_recenter_only", "recenter_rate_fit_high", "fitted recenter rate, S=0.9 cell"),
        ("F01_recenter_only", "recenter_half_life_fit_low", "fitted recenter half-life (s)"),
        ("F01_recenter_only", "recenter_monotone_violations_low", "recenter monotonicity violations"),
        ("F01_stable_gate", "max_stability_timer_s", "maximum gate timer in reached arm (s)"),
        ("F01_stable_long", "s_impulse_loss_sum", "long sub-threshold cumulative loss"),
        ("F01_long_walk", "s_final_step_mean", "long walk final-step mean S"),
    ]),
    H="""**Build branch (H1): not tested, not falsified.** The maximum stability gate is
exactly `0` in every recorded arm; the canonical timer peaks at `2.5 s` and the
dedicated stable-gate arm peaks at `23.75 s`, both far below the production `120 s`
qualification. The `s_build` term is zero except for two round-off records
(`−6.7e-17` and `−3.2e-22`), which are numerical noise, not a build response. Because
the gate never qualifies, the canonical run cannot test monotone build. This is a
reachability limitation of the tested schedules, not evidence against the build
mechanism. Exploratory dry runs at `0.038` and `0.0395` also failed to exceed `60 s`,
so the gate is not merely missed by a small margin under these activity shapes.

**Impulse discontinuity (H2): passed.** The smallest impulse that produced a
loss-bearing step is `0.06117`, just above the production threshold `0.060`; no
record with an impulse at or below threshold produced loss. The canonical burst
produces cumulative impulse loss `1.8293` on a grid whose initial `S` is `0.5`.
This is the expected above-threshold discontinuity, not a smooth response.

**Burst dependence (H3): passed.** The clustered canonical arm loses `1.8293`; the
spread arm with the same ten mining events loses `0.5050`. The difference is `1.3242`
in favour of greater clustered damage. The canonical arm also accumulates a small
burst-loss term `1.2196e-4`, while the spread arm accumulates exactly `0`. The final
mean `S` differs by only `3.59e-5` because the runs are short relative to recentering,
so the cumulative loss, not the final mean, is the correct damage measure.

**Decomposition identity:** the per-record residual
`dS − (s_build + s_recenter − s_impulse_loss − s_burst_loss)` has maximum absolute
value `2.22e-16` in the canonical arm. The production ledger closes to machine
precision.

**Recentering (H4): passed for rate and direction; horizon-limited for recovery.**
Two opposite displaced cells give the same fitted per-step rate
`1.157420803e-05`, against the expected `1.157407407e-05`; the relative error is
`1.16e-5` (about `0.0012 %`). The fitted half-life is `14971.8 s` (`4.16 h`). Both the
low and high cells are monotone toward neutral with zero violations and correct
`dS` sign on every valid step. The 600-tick canonical horizon is `30 s`, only
`0.0020` of that half-life, so the canonical arm cannot show recovery to neutral
within its pre-registered horizon. The 24000-tick recenter arm reaches `S=0.1216`
from `0.1` and `0.8784` from `0.9`, consistent with a slow exponential; it does not
reach `0.5` either, because 1200 s is only `0.080` of one half-life.

**Long arms.** `F01_long_walk` has no impulse above threshold (maximum impulse
`0.0015`) and `S` remains exactly `0.5`, confirming that plain walking does not
damage resistance. `F01_stable_long` delivers 295 above-threshold impulses and
accumulates loss `5.8204`; its final mean `S` is `0.44445`, essentially the canonical
final value because impulse damage and slow recentering nearly balance at this
horizon.""",
    I="""All multi-replicate arms are byte-identical across replicates: canonical (3),
zero-input (3), spread (3), recenter-only (2), stable-gate (2). The two long arms
have a single run each and therefore no replicate comparison. Replicate trajectory
hashes are recorded in `analysis/determinism.csv`; the raw hashes are in
`manifests/run_index.csv`. Seeds are `none` (deterministic). No measurement from one
trajectory is treated as an independent replicate: the reported statistics are
within-run trajectory measurements, and replicate agreement is reported separately
as a determinism property.""",
    J=acceptance_table("F01") + """

Criterion 5 (`S rises under sustained sub-threshold activity`) is marked
`NOT_TESTED`, not `FAIL`: the production gate was never reached. Criterion 6 is
`INCONCLUSIVE` because the canonical horizon is `0.002` of the recenter half-life.""",
    K="""- The build branch is unreachable under every tested schedule. The report cannot
  distinguish a correct-but-dormant build mechanism from a defective one.
- The canonical horizon is far shorter than the recenter half-life. Recovery toward
  neutral is demonstrated only as a rate and direction, not as an achieved endpoint.
- `S` dynamics are tested on a 3×3 fully loaded grid with no unloaded boundary and no
  region/path coupling.
- The burst comparison uses one clustered and one spread schedule; it demonstrates a
  direction, not a general burst-rate law.
- No production equation, default, or gate threshold was changed to improve
  reachability.

Classification: **CONDITIONAL_RESULT**, with the build-branch uncertainty classified
**INCONCLUSIVE**. There is no numerical or implementation failure: the ledger closes
and recentering matches the production rate to `1.2e-5` relative error.""",
    L="""**Verdict: CONDITIONAL_RESULT / INCONCLUSIVE.**

Validated: the `S` ledger identity, above-threshold impulse damage, clustered-versus-
spread damage direction, exact passive recenter rate, and zero damage from plain
walking. Not validated: monotone `S` build under sustained sub-threshold activity,
because the production stability gate was never reached. Recovery toward neutral is
directionally and quantitatively consistent with the production rate but is not
completed within the pre-registered 600-tick horizon. The family therefore does not
support a claim that `S` builds in ordinary play; it supports the damage, recenter,
and decomposition claims only.""",
    M_="""1. Which activity shapes actually reach the 120 s stability gate in production
   defaults? A schedule search over cadence and magnitude is needed before the build
   branch can be tested.
2. Does the build branch, once reached, produce monotone `S` without overshoot?
3. What is the long-horizon recenter trajectory over multiple half-lives (hours), and
   does it approach `0.5` asymptotically or stop at a non-neutral floor?
4. How do unloaded boundaries and region coupling change damage and recovery?
5. Does the clustered-versus-spread ordering survive different burst definitions and
   grid sizes?""",
)


# ===========================================================================
# F02
# ===========================================================================
write_family(
    "F02",
    A="""How does activation respond to impulse magnitude, susceptibility, coupling, decay
and transport, and does the production clamp hold at the upper boundary?""",
    B="""- **H1.** Activation rises monotonically with impulse magnitude below the clamp.
- **H2.** No activation value exceeds the production clamped maximum.
- **H3.** Without input, activation decays monotonically.
- **H4.** Transport redistributes activation from a disturbed cell but never creates
  activation in an unloaded cell.""",
    C="""All arms are CLASS A production-default runs.

- `F02_canonical` — magnitude ladder: stone at tick 20, diamond at 50, ancient debris
  at 80, 120 and 160, then walking.
- `F02_zero_input` — null decay from the canonical initial activation.
- `F02_single_impulse_decay` — one stone impulse at tick 20, then clean decay.
- `F02_clamp` — one `CUSTOM` impulse of magnitude `10.0`.
- `F02_clamp_strong` — one `CUSTOM` impulse of magnitude `100.0`; added after the
  first clamp arm proved too weak to reach the clamp.
- `F02_unloaded_boundary` — a persisted unloaded centre cell with a diamond impulse
  delivered to loaded neighbours.

The strong-clamp arm is a diagnostic arm added after the initial sweep. It changes
only the declared input magnitude, not any production parameter or equation.""",
    D="""The canonical grid is 3×3, fully loaded, with
`A=0.05, M=0, D=0, B=0, S=0.5`. The unloaded-boundary arm removes the centre chunk
from the loaded set and initializes it at `A=0`; the impulse is applied at radius `0`
so it cannot directly target the unloaded cell. Parameter hash is `19c3e762…`;
contract `2f1ce0ed…`; `v2ClampMax = 4.0`. The analysis uses tolerance `1e-12` for
clamp breaches and exact equality for a clamp hit.""",
    E="""Canonical: 400 ticks, impulses at ticks 20/50/80/120/160, `WALK` every 10 ticks
from 240 to 300. Clamp arms: 100 ticks, one impulse at tick 20. Single-impulse arm:
400 ticks, one stone impulse at tick 20. Unloaded arm: 200 ticks, one diamond impulse
at tick 20. Recording is every 5 ticks. The decay envelope is fitted from the
single-impulse tail after tick 20.""",
    F="""17 runs: 3 each for canonical, zero-input, single-impulse, clamp and unloaded; 2 for
the strong-clamp diagnostic. All 17 runs are `status=OK`. Contract, reference-source,
parameter, initial-state and schedule hashes are complete. The canonical arm has
three byte-identical replicates; the strong-clamp arm has two.""",
    G=metrics_table("F02", [
        ("F02_canonical", "peak_A_after_stone", "peak A after stone"),
        ("F02_canonical", "peak_A_after_diamond", "peak A after diamond"),
        ("F02_canonical", "peak_A_after_ancient_first", "peak A after ancient debris"),
        ("F02_canonical", "activation_max", "maximum activation"),
        ("F02_canonical", "clamp_breaches", "values above v2ClampMax"),
        ("F02_clamp", "activation_max", "maximum A, impulse 10.0"),
        ("F02_clamp_strong", "activation_max", "maximum A, impulse 100.0"),
        ("F02_clamp_strong", "clamp_hits", "records at exactly A = 4.0"),
        ("F02_single_impulse_decay", "activation_half_life", "fitted decay half-life (s)"),
        ("F02_single_impulse_decay", "activation_decay_rate", "fitted decay rate (1/s)"),
        ("F02_single_impulse_decay", "activation_decay_r2", "decay fit r²"),
        ("F02_single_impulse_decay", "decay_monotone_violations", "decay monotonicity violations"),
        ("F02_unloaded_boundary", "unloaded_center_A_range", "unloaded centre A range"),
        ("F02_unloaded_boundary", "loaded_neighbor_max_A", "maximum loaded-neighbour A"),
    ]),
    H="""**Magnitude response (H1): passed.** The first-event peaks are strictly ordered
`0.04979` (stone) `< 0.05315` (diamond) `< 0.05819` (ancient debris). The canonical
maximum over the whole run is `0.06321`. The response is monotone in impulse
magnitude below the clamp; no saturation or reversal appears in this range.

**Clamp (H2): passed, but the margin matters.** An impulse of `10.0` produces a
maximum of only `0.78262`, nowhere near the clamp. The stronger `100.0` diagnostic
produces exactly `A = 4.0` on one record and zero breaches. The clamp is therefore
effective and exact at the boundary, but a "large" impulse of `10.0` does not test it;
the strong arm is necessary evidence. This is a design finding, not a numerical
failure: the clamp is applied at the production maximum, not at a soft knee.

**Decay (H3): passed.** The single-impulse tail is non-increasing with zero
violations. A pure exponential fit gives rate `0.066840 s⁻¹`, half-life
`10.370 s`, and `r² = 0.99930`. The zero-input arm independently decays from `0.05`
to `0.01358` over 20 s, consistent with the same envelope. No driven decay window
was contaminated by overlapping inputs because the single-impulse arm has only one
impulse.

**Transport and unloaded boundary (H4): passed.** The unloaded centre cell has
`loaded = false`, `A = 0.0` at every recorded step, and a range of exactly `0`.
Loaded neighbours reach `A = 0.05169`, above their initial `0.05`, so activation is
redistributed but not created in the unloaded cell. The unloaded cell is persisted and
not integrated, which is the intended boundary semantic.""",
    I="""All five multi-replicate arms are byte-identical: canonical (3), zero-input (3),
single-impulse (3), clamp (3), unloaded (3). Strong-clamp has two byte-identical
replicates. Seeds are `none`. Replicate agreement is determinism evidence, not
independent sampling; the trajectory measurements themselves come from single
deterministic runs and are reported as such.""",
    J=acceptance_table("F02"),
    K="""- The clamp is only exercised by a `100.0` impulse; the `10.0` arm is a useful
  negative control but should not be described as a clamp test.
- The magnitude ladder covers three mining types and five events; it is not a
  continuous dose-response curve.
- Decay is fitted at one initial amplitude. Amplitude-dependent decay is not tested.
- The unloaded-boundary arm tests a single persisted cell on a 3×3 grid; larger
  boundaries and diagonal neighbours are outside this family.
- No production default or equation was modified. The strong-clamp arm is an input
  change only.

Classification: **none**. All pre-registered criteria are satisfied and the only
limitations are scope, not failures.""",
    L="""**Verdict: PASS.**

Activation responds monotonically to impulse magnitude below the clamp, never
exceeds `v2ClampMax = 4.0`, reaches the clamp exactly under a sufficient impulse,
decays monotonically with a clean `10.37 s` half-life (`r² = 0.9993`), and is not
created in a persisted unloaded cell. The `10.0` clamp arm is retained as evidence
that a merely "large" impulse is insufficient to reach the boundary; the `100.0`
diagnostic is the actual clamp test.""",
    M_="""1. Where is the lower edge of the clamp? A bisection between `10.0` and `100.0`
   would locate the first clamp hit.
2. Does the decay half-life depend on initial amplitude or neighbour coupling?
3. How does transport behave with multiple simultaneous sources and a larger loaded
   boundary?
4. Do diamond/ancient peaks order identically under repeated impulses rather than
   first events?
5. Is there a soft saturation before the hard clamp that the current sampling would
   miss?""",
)

# ===========================================================================
# F03
# ===========================================================================
write_family(
    "F03",
    A="""How does memory form under sustained activity, how does it decay after input stops,
how does diffusion spread it, and when does a cell qualify against the memory gate?""",
    B="""- **H1.** Memory forms only after the production memory gate (10 s of qualifying
  activity) is satisfied.
- **H2.** Memory decays more slowly than activation after input stops.
- **H3.** Memory diffuses to loaded neighbours, with neighbour memory positive but
  below the source cell.
- **H4.** The gate qualification time depends on input intensity.""",
    C="""All arms are CLASS A production-default runs.

- `F03_canonical` — 1200 ticks of sustained stone mining every 5 ticks plus two
  diamond events; formation, gate, diffusion.
- `F03_zero_input` — null control.
- `F03_initial_memory` — `M=0.5` everywhere with zero activation and zero input;
  clean memory-decay fit without a formation transient.
- `F03_short_pulse` — one stone impulse only; tests that a short pulse does not
  qualify for memory.
- `F03_long_decay` — canonical schedule extended to 24000 ticks; long decay window
  after the final input.""",
    D="""The canonical grid is 3×3, fully loaded, with
`A=0, M=0, D=0, B=0, S=0.5`. The initial-memory arm starts at `M=0.5` with no
activation. Parameter hash `19c3e762…`; contract `2f1ce0ed…`. The production memory
qualification time is `10 s`; the formation threshold is applied to activation
through the production gate. No gate or decay parameter was changed.""",
    E="""Canonical: `MINING_STONE` every 5 ticks from 10 to 400, plus diamond at 140 and
145, then zero input to 1200. Short-pulse: one stone event at tick 20. Initial-memory:
no input, 2400 ticks. Long-decay: the canonical schedule over 24000 ticks, with the
fit window starting after the last input at tick 735 (the observed memory peak).
Recording every 5 ticks.""",
    F="""13 runs: 3 each for canonical, zero-input, initial-memory and short-pulse; 1 for the
long-decay arm. All are `status=OK` with complete provenance. Four multi-replicate
arms are byte-identical; the long-decay arm is a single run. All runs share the same
parameter hash and contract.""",
    G=metrics_table("F03", [
        ("F03_canonical", "first_memory_tick", "first tick with M > 1e-9"),
        ("F03_canonical", "first_memory_timer_s", "memory timer at first M > 0 (s)"),
        ("F03_canonical", "first_memory_gate", "gate value at first M > 0"),
        ("F03_canonical", "memory_max_center", "maximum centre M"),
        ("F03_canonical", "memory_max_left", "maximum left-neighbour M"),
        ("F03_canonical", "memory_max_up", "maximum upper-neighbour M"),
        ("F03_canonical", "memory_max_diagonal", "maximum diagonal-neighbour M"),
        ("F03_short_pulse", "memory_max_after_single_pulse", "maximum M after one pulse"),
        ("F03_initial_memory", "memory_half_life", "fitted M half-life (s)"),
        ("F03_initial_memory", "memory_decay_r2", "M decay fit r²"),
        ("F03_initial_memory", "memory_decay_violations", "M monotonicity violations"),
        ("F03_long_decay", "memory_half_life", "long-window M half-life (s)"),
        ("F03_long_decay", "memory_decay_r2", "long-window M fit r²"),
        ("F03_long_decay", "memory_decay_violations", "long-window violations"),
        ("F03_vs_F02", "memory_over_activation_half_life", "M half-life / A half-life"),
    ]),
    H="""**Gate timing (H1): passed.** The first nonzero memory appears at tick `240`, when
the memory timer is `10.25 s` and the gate is `0.05`. This is the first recorded
sample after the `10 s` qualification boundary; no memory exists before it. A single
stone pulse produces `M = 0` for the entire 1200-tick short-pulse run, confirming that
a short event does not qualify. The gate is a formation condition, not a persistence
condition: after input stops the gate falls to zero while memory persists. The
canonical arm has 697 records with gate `< 1e-12` and `M > 1e-9`, with maximum
`0.13536` at zero gate. That is expected and is not a gate violation.

**Diffusion (H3): passed.** Peak centre memory is `0.13755`; the cardinal neighbours
reach `0.02356` and the diagonal neighbour `0.01428`. All neighbours are positive and
strictly below the centre, with the diagonal weakest. Diffusion therefore spreads
memory to loaded cells without overtaking the source.

**Decay (H2): passed.** The clean initial-memory arm decays with half-life `451.0 s`
and `r² = 1.0000`, with zero monotonicity violations. The long-decay arm, fitted after
the final input at tick 735, gives half-life `277.1 s` and `r² = 0.9952`, also with
zero violations. Both are far slower than the activation half-life `10.37 s`; the
ratio using the clean initial-memory fit is `43.49`, and using the long-decay fit is
`26.7`. The two memory estimates differ because the initial-memory arm starts with a
uniform `M = 0.5` and includes neighbour diffusion, whereas the long-decay fit starts
from a spatially structured post-input profile. Neither is a violation; the
production claim is only that memory decays more slowly than activation, which holds
by a large margin.

**Gate-intensity dependence (H4): not tested.** The specification's hypothesis says
qualification time depends on input intensity, but only one qualifying intensity and
one non-qualifying short pulse were run. The data show that qualification happens just
after 10 s at the canonical intensity and does not happen for a single pulse; they do
not establish a functional dependence on intensity.""",
    I="""Canonical, zero-input, initial-memory and short-pulse arms each have three
byte-identical replicates. Long-decay is a single run. The formation tick and
diffusion values are identical across canonical replicates; decay fits use one
trajectory per arm and are not presented as independent samples. Seeds are `none`.""",
    J=acceptance_table("F03") + """

The acceptance criteria do not include the intensity-dependence clause of H4; it is
reported as untested rather than used to fail the family.""",
    K="""- Only one qualifying intensity was run, so H4 (intensity-dependent qualification
  time) is not established.
- The initial-memory arm is an artificial uniform state; its half-life is a clean
  decay measurement, not a formation-to-decay lifecycle.
- The long-decay arm is a single run and its fit window starts at the observed peak,
  which is a post-hoc choice; the clean initial-memory fit is the stronger decay
  evidence.
- The 3×3 fully loaded grid does not test unloaded-neighbour diffusion or boundary
  memory.
- The gate is tested at its production value only; no threshold sensitivity is
  authorized in CLASS A.

Classification: **none**. All pre-registered acceptance criteria pass; the untested
intensity clause is a scope limitation, not a failure.""",
    L="""**Verdict: PASS.**

Memory forms only after the `10 s` production gate, a short pulse forms none, memory
diffuses to loaded neighbours in the correct order, and post-input memory decays
monotonically with a half-life of `451 s` (clean fit) or `277 s` (long window), both
far slower than the `10.37 s` activation half-life. The hypothesis that qualification
time depends on input intensity is not tested and is not claimed.""",
    M_="""1. How does qualification time vary with sustained input intensity near the gate?
2. Does the memory decay half-life depend on the spatial profile at input cessation?
3. How does memory cross an unloaded boundary, and is it conserved?
4. Does repeated formation/decay cycling leave a residual memory floor?
5. Can the gate be reached by walking alone, or only by mining?""",
)

# ===========================================================================
# F04
# ===========================================================================
write_family(
    "F04",
    A="""How do depth-ledger contributions grow and saturate under controlled exposure, how
does erosion reduce depth, and how does depth diffuse?""",
    B="""- **H1.** Depth grows monotonically with repeated deep exposure.
- **H2.** Depth saturates at the production maximum under sufficiently sustained
  exposure.
- **H3.** Depth erodes monotonically when exposure stops.
- **H4.** Depth diffuses toward loaded neighbours.""",
    C="""All arms are CLASS A production-default runs.

- `F04_canonical` — 1200 ticks of deep mining plus a deepslate series; canonical
  depth trajectory from `D=0.2`.
- `F04_zero_input` — null erosion from `D=0.2`.
- `F04_growth` — starts at `D=0`, sustained mining every 5 ticks for 6000 ticks;
  growth and overshoot.
- `F04_erosion_long` — starts at `D=0.5`, zero input for 24000 ticks; clean erosion
  fit.
- `F04_saturation` — starts at `D=1.9` with the same sustained input as growth;
  tests whether depth fills or relaxes at high initial depth.""",
    D="""Grid is 3×3, fully loaded. Canonical and zero-input start at
`A=0, M=0, D=0.2, B=0, S=0.5`; growth starts at `D=0`; erosion starts at `D=0.5`;
saturation starts at `D=1.9`. Parameter hash `19c3e762…`; contract `2f1ce0ed…`.
Production `depthMaximum = 2.0` for stored depth and `v2ClampMax = 4.0`; the analysis
also records the dynamic maximum `3.0` used by the Phase 4 specification. No depth
parameter was changed.""",
    E="""Canonical: `DEEP_MINING` every 10 ticks from 10 to 400, then a six-step
`MINING_DEEPSLATE` series at tick 500, 1200 ticks total. Growth and saturation:
`MINING_STONE` every 5 ticks from 10 to 5990, 6000 ticks. Erosion: zero input,
24000 ticks. Recording every 5 ticks. The growth fit uses the centre cell; the
erosion fit uses the centre cell over the full zero-input horizon.""",
    F="""11 runs: 3 each for canonical, zero-input and growth; 1 each for erosion-long and
saturation. All are `status=OK` with complete provenance. The three replicated arms
are byte-identical; the two long/high-depth arms are single runs. No run failed and
no trajectory was overwritten.""",
    G=metrics_table("F04", [
        ("F04_canonical", "depth_max", "canonical maximum D"),
        ("F04_canonical", "depth_final_mean", "canonical final mean D"),
        ("F04_zero_input", "no_exposure_max_dD", "maximum dD without exposure"),
        ("F04_zero_input", "no_exposure_total_change", "total D change without exposure"),
        ("F04_growth", "growth_total_change", "growth total change"),
        ("F04_growth", "growth_peak", "growth peak D"),
        ("F04_growth", "growth_steady_state", "growth final D"),
        ("F04_growth", "growth_overshoot", "growth overshoot above steady state"),
        ("F04_growth", "growth_violations", "non-monotone growth steps"),
        ("F04_growth", "growth_monotone_fraction", "monotone fraction of growth steps"),
        ("F04_erosion_long", "depth_half_life", "erosion half-life (s)"),
        ("F04_erosion_long", "depth_erosion_r2", "erosion fit r²"),
        ("F04_erosion_long", "erosion_violations", "erosion monotonicity violations"),
        ("F04_saturation", "saturation_initial_D", "saturation initial D"),
        ("F04_saturation", "saturation_final_D", "saturation final D"),
        ("F04_saturation", "saturation_total_change", "saturation total change"),
        ("F04_canonical", "depth_over_dynamic_max", "records above dynamic max 3.0"),
        ("F04_canonical", "depth_at_clamp", "records at clamp 4.0"),
    ]),
    H="""**Boundedness (H2 support): passed.** No arm records a depth above `3.0` or a clamp
at `4.0`. The highest value in the whole family is the initialized `D=1.9` in the
saturation arm; it is an initial condition, not a generated maximum.

**Growth (H1): failed as pre-registered.** Starting from `D=0` under sustained
mining, depth rises from `0` to a peak of `0.008608`, then relaxes to a steady
`0.005639`. The overshoot is `0.002969`, or about `53 %` of the steady value. There
are 217 non-monotone steps out of 1200 (`monotone fraction 0.819`). This is not
round-off: the overshoot is three orders of magnitude above numerical noise and is
visible in the centre-cell trajectory. The depth ledger therefore has a fast
growth/relaxation mode and a slower equilibrium; a constant exposure does not produce
monotone accumulation. The pre-registered criterion "monotone growth under exposure"
is falsified for this schedule.

**Erosion (H3): passed.** With zero input, depth falls monotonically from `0.5` to
`0.28106` over 1200 s with zero violations. A pure exponential fit gives rate
`4.8003e-4 s⁻¹`, half-life `1444.0 s`, and `r² = 1.0000`. The zero-input arm from
`D=0.2` independently shows a maximum `dD` of `−2.33e-5` and a total change of
`−0.005678`, so no exposure means no growth.

**Saturation (H2): not demonstrated.** The saturation arm starts at `D=1.9` and
collapses to `0.005638` under the same sustained input that grows the `D=0` arm. This
is the same steady state as the growth arm, reached from above. Depth does not fill
toward `2.0` or `3.0`; it relaxes toward a low equilibrium set by the exposure. The
production dynamic maximum is therefore effectively unreachable under this input, and
the "saturates at the production maximum" hypothesis is not supported. The correct
statement is boundedness plus a low equilibrium, not saturation at `2.0`/`3.0`.

**Diffusion (H4): not isolated.** In the canonical arm depth ranges from `0.20000`
to `0.18899` with a final mean of `0.19210`, so the field is spatially non-uniform.
That non-uniformity is confounded with the mining footprint: the input is delivered to
specific cells, so the spread cannot be attributed to diffusion. No dedicated
depth-gradient arm was run, and the family makes no measured diffusion claim.""",
    I="""Canonical, zero-input and growth arms each have three byte-identical replicates.
Erosion-long and saturation are single runs. Replicate agreement covers the entire
trajectory, not only the endpoint. Seeds are `none`. The growth overshoot and the
saturation collapse are deterministic features, not replicate noise.""",
    J=acceptance_table("F04") + """

Criterion 2 fails on the pre-registered monotonicity requirement. Criterion 5 is
`INCONCLUSIVE` because the observed peak is far below the dynamic maximum, so
saturation is not resolved either way.""",
    K="""- The monotone-growth criterion is falsified by a reproducible overshoot. This is a
  scientific failure of that hypothesis for the tested schedule, not a numerical or
  implementation failure.
- Saturation at the production maximum is not reached. The maximum may require
  exposure types or durations not present in the canonical/growth schedules; that is
  unknown, not disproved.
- The growth and saturation arms use `MINING_STONE` every 5 ticks, a much denser
  schedule than canonical deep mining. The low equilibrium may be schedule-specific.
- Depth diffusion was not isolated by a dedicated gradient arm.
- The 3×3 fully loaded grid has no unloaded depth boundary.
- No production depth equation, default, or maximum was changed.

Classification: **SCIENTIFIC_FAILURE** for the monotone-growth hypothesis;
boundedness, zero-input quiescence and erosion pass. Overall family verdict:
**CONDITIONAL_RESULT**.""",
    L="""**Verdict: CONDITIONAL_RESULT / SCIENTIFIC_FAILURE.**

Depth is bounded and erodes monotonically with a clean `1444 s` half-life
(`r² = 1.0000`), and zero input produces no growth. However, sustained exposure from
`D=0` produces a reproducible overshoot (`0.00861` peak versus `0.00564` steady) and
217 non-monotone steps, so the pre-registered monotone-growth criterion fails. The
`D=1.9` saturation arm collapses to the same low steady state rather than filling
toward the production maximum. The family supports boundedness and erosion, not
monotone accumulation or saturation at the maximum.""",
    M_="""1. What exposure spectrum, if any, reaches `D=2.0` or `D=3.0` in production?
2. Is the growth overshoot a deliberate fast/slow ledger structure, and what are its
   two time constants?
3. Does the steady depth depend on exposure type (stone versus deepslate/ancient
   debris) or only on event count?
4. Is depth diffusion measurable with a controlled single-cell gradient?
5. How does a persisted unloaded depth boundary behave under erosion?""",
)

# ===========================================================================
# F05
# ===========================================================================
write_family(
    "F05",
    A="""How do local baseline drive, regional pull and aspect-history coupling move the
baseline `B` across multi-cell neighbourhoods?""",
    B="""- **H1.** A disturbed centre raises neighbouring baselines through regional pull.
- **H2.** The centre-to-edge gradient smooths over time.
- **H3.** The neighbourhood response is weaker at the loaded boundary.
- **H4 (mechanism).** The regional target is driven by persistent `M`/`D`/fragility
  states, not by transient activation or by `B` itself.""",
    C="""All arms are CLASS A production-default runs on a 5×5 fully loaded grid.

- `F05_canonical` — canonical 2×2 mining followed by walking.
- `F05_zero_input` — uniform baseline, no input.
- `F05_center_only` — 2×2 centre mining only, no walking.
- `F05_initial_center` — `B=0.6` at the centre, `B=0.1` elsewhere, no input. This is
  the B-only perturbation: it tests whether `B` itself creates regional pull.
- `F05_persistent_center` — `M=0.5`, `D=0.3` at the centre, blank baseline, no input.
  This is the correct regional-pull test because the regional target consumes
  persistent M/D/fragility.

The B-only and persistent-centre arms are diagnostic arms added after the initial
sweep. They change only initial state, not production parameters.""",
    D="""Canonical: `A=0, M=0, D=0, B=0.30, S=0.5` everywhere. B-only centre:
`B=0.60` at `(2,2)`, `B=0.10` elsewhere, all persistent fields zero. Persistent centre:
`M=0.50`, `D=0.30` at `(2,2)`, all other fields zero and `B=0` initially. Parameter
hash `19c3e762…`; contract `2f1ce0ed…`. The regional baseline uses a Moore
neighbourhood including the centre and skips null/unloaded samples; it never
zero-fills a missing neighbour. `B` is not a term in `persistentContribution`.""",
    E="""Canonical: `MINING_STONE` in a 2×2 area every 5 ticks from 10 to 300, then `WALK`
in a 2×2 area every 10 ticks from 320 to 700; 800 ticks. Centre-only: the same mining
without walking. B-only and persistent-centre: no input, 800 ticks. Recording every
5 ticks.""",
    F="""14 runs: 3 each for canonical, zero-input, centre-only and B-only; 2 for the
persistent-centre diagnostic. All are `status=OK` with complete provenance. All
multi-replicate arms are byte-identical. No run was overwritten and no production
default was changed.""",
    G=metrics_table("F05", [
        ("F05_canonical", "regional_target_max", "canonical maximum regional target"),
        ("F05_canonical", "regional_spread_final", "final regional-target spread"),
        ("F05_zero_input", "regional_target_max", "zero-input regional target"),
        ("F05_initial_center", "b_only_regional_target_max", "regional target from B-only perturbation"),
        ("F05_initial_center", "B_delta_center", "B change at B-only centre"),
        ("F05_initial_center", "B_delta_adjacent_card", "B change at cardinal neighbour, B-only"),
        ("F05_persistent_center", "B_delta_center", "B change at persistent centre"),
        ("F05_persistent_center", "B_delta_adjacent_card", "B change at cardinal neighbour"),
        ("F05_persistent_center", "B_delta_corner", "B change at corner"),
        ("F05_persistent_center", "distance_decay_ratio_corner_over_adjacent", "corner / adjacent response"),
        ("F05_persistent_center", "regional_target_initial_center", "centre regional target, initial"),
        ("F05_persistent_center", "regional_target_final_center", "centre regional target, final"),
        ("F05_persistent_center", "regional_target_final_adjacent", "adjacent regional target, final"),
        ("F05_persistent_center", "regional_target_final_corner", "corner regional target, final"),
    ]),
    H="""**Mechanism (H4): passed as a negative result.** A B-only centre perturbation of
`+0.5` produces `regional_target = 0.0` everywhere at every step. `B` itself does not
create regional pull, exactly as the production `RegionalBaseline` contract requires:
the target is a mean of normalized `M`, normalized `D`, and fragility `(0.5 − S)+`.
The B-only arm still relaxes locally: the centre falls from `0.60` to about `0.0802`
(`ΔB = −0.5198`), and every non-centre cell falls from `0.10` to `0.01336`
(`ΔB = −0.08664`). That uniform local relaxation is not a regional response; it is
the baseline's own decay toward its local target. Reporting it as "regional coupling"
would be wrong.

**Regional pull (H1): passed with the persistent perturbation.** The M/D centre
raises the centre baseline by `+0.20561`, the cardinal neighbour by `+0.005515`, and
the corner by `+1.09e-6`. The corner/adjacent ratio is `1.97e-4`, so the response is
strongly distance-decaying. The centre and adjacent cells both rise; the sign is
correct.

**Gradient smoothing (H2): supported but not fitted.** The centre regional target
starts at `0.02131` and falls to `0.01281` over 800 ticks; the adjacent target falls
from `0.02131` to `0.01214`; the corner rises from `0` to `1.51e-5`. This is
consistent with smoothing and spreading, but the family did not pre-register a
gradient half-life and no exponential fit is claimed. The canonical final regional
spread is `0.02226`.

**Boundary attenuation (H3): not tested.** Every F05 arm loads the full 5×5 grid.
There is no unloaded boundary, so the specification's "weaker response at the loaded
boundary" criterion has no contrast. It is recorded as `NOT_TESTED` and is the reason
the family cannot be a clean PASS even though the interior coupling result is strong.""",
    I="""Canonical, zero-input, centre-only and B-only each have three byte-identical
replicates; persistent-centre has two. All trajectory hashes within an arm match. The
B-only and persistent-centre arms use the same schedule hash (no input) but different
initial-state hashes, which is correct: the perturbation is an initial condition, not
a schedule difference. Seeds are `none`.""",
    J=acceptance_table("F05") + """

Criterion 4 is `NOT_TESTED` because no arm has an unloaded boundary. The family
therefore cannot satisfy the full pre-registered design, even though the interior
mechanism criteria pass.""",
    K="""- The original canonical and B-only arms cannot test regional pull; only the
  post-sweep persistent M/D arm does. This is documented rather than hidden.
- The B-only arm is a useful negative control: it shows `B` is not an input to the
  regional target, but its local decay must not be mistaken for regional coupling.
- Boundary attenuation is untested because every arm loads the full grid.
- The 5×5 grid is small relative to the Moore radius; a 5×5 neighbourhood overlaps
  heavily, so the corner response is a weak, partially diluted signal.
- Aspect-history coupling was not activated in any arm.
- No production baseline equation or default was changed.

Classification: **INCONCLUSIVE** for the family because the boundary criterion is
untested. The interior regional-pull mechanism itself passes.""",
    L="""**Verdict: CONDITIONAL_RESULT / INCONCLUSIVE.**

The interior regional-pull mechanism is validated: a persistent M/D centre raises the
centre and its neighbours with the correct sign and a steep distance decay
(`corner/adjacent = 1.97e-4`), while a B-only perturbation produces no regional target
at all. The B-only arm also documents the expected local baseline decay and must not
be interpreted as coupling. The pre-registered boundary-attenuation criterion cannot
be evaluated because all arms load the full 5×5 grid. The family is therefore
conditional, not a clean pass.""",
    M_="""1. Add a loaded-boundary arm with an unloaded ring and measure the same centre
   response at the boundary.
2. How does the regional response scale with Moore radius and grid size?
3. Does aspect history move the regional target when the aspect weight is enabled?
4. What is the time constant of regional-target smoothing after a step change?
5. Are edge and corner cells systematically weaker after controlling for distance?""",
)

# ===========================================================================
# F06
# ===========================================================================
write_family(
    "F06",
    A="""How do pairwise incoming flux, absolute throughput, gradients/Laplacians and loaded
boundaries behave along a controlled strip?""",
    B="""- **H1.** Transport moves activation from high to low cells.
- **H2.** Throughput is symmetric for a symmetric gradient.
- **H3.** An unloaded boundary is never treated as a zero-state cell.
- **H4.** A steeper gradient delivers more transport to the steeper side.""",
    C="""All arms are CLASS A production-default runs on a 5×1 strip.

- `F06_canonical` — centre `A=1.0`, neighbours `A=0.2`, symmetric.
- `F06_zero_gradient` — uniform state, zero gradient; null.
- `F06_asymmetric` — centre `A=1.0`, left `A=0.2`, right `A=0.6`; direction check.
- `F06_unloaded_boundary` — end cell persisted but unloaded with `A=0.2`.
- `F06_absent_boundary` — end cell absent (four loaded cells).
- `F06_zero_neighbor` — end cell persisted, unloaded, and explicitly zero (`A=0`).

The absent and zero-neighbour arms are diagnostic controls added after the initial
sweep. They separate "absent", "persisted unloaded with nonzero state", and
"persisted unloaded zero state".""",
    D="""Canonical: 5×1, all loaded; centre `A=1.0, M=0.5, D=0.1, B=0.2, S=0.5`; immediate
neighbours `A=0.2, M=0.1, D=0.02, B=0.05, S=0.5`; end cells `A=0`. Zero-gradient:
uniform `A=0.5, M=0.2, D=0.05, B=0.1, S=0.5`. Boundary arms: loaded set is
`(0,0)…(3,0)`; in the unloaded arm cell `(4,0)` is persisted with
`A=0.2, M=0.1, D=0.02, B=0.05`; in the zero arm it is persisted with all zero
`A/M/D/B`; in the absent arm it does not exist. Parameter hash `19c3e762…`;
contract `2f1ce0ed…`.""",
    E="""Canonical and zero-gradient: 400 ticks, no input. Asymmetric: 200 ticks, no input.
Boundary arms: 200 ticks, no input. Recording every 5 ticks. The direction and
symmetry checks use the first integration step after initialization; the boundary
comparison aligns the three boundary arms by integration step and cell coordinate.""",
    F="""16 runs: 3 each for canonical, zero-gradient, asymmetric and unloaded; 2 each for
absent and zero-neighbour. All are `status=OK` with complete provenance. Every
multi-replicate arm is byte-identical. The diagnostic arms have their own configs,
initial-state hashes and run directories; no prior run was overwritten.""",
    G=metrics_table("F06", [
        ("F06_canonical", "step1_incoming_x0", "step-1 incoming at x=0"),
        ("F06_canonical", "step1_incoming_x1", "step-1 incoming at x=1"),
        ("F06_canonical", "step1_incoming_x2", "step-1 incoming at x=2 (source)"),
        ("F06_canonical", "step1_incoming_x3", "step-1 incoming at x=3"),
        ("F06_canonical", "step1_incoming_x4", "step-1 incoming at x=4"),
        ("F06_canonical", "direction_matches_gradient", "direction check"),
        ("F06_canonical", "center_loses_activation", "source cell loses A"),
        ("F06_canonical", "symmetry_max_abs_A_difference", "mirror A difference"),
        ("F06_zero_gradient", "uniform_max_abs_incoming", "uniform incoming"),
        ("F06_asymmetric", "left_incoming_signed", "left incoming (steeper)"),
        ("F06_asymmetric", "right_incoming_signed", "right incoming (shallower)"),
        ("F06_absent_boundary", "cell3_step1_A", "cell 3 A, end absent"),
        ("F06_zero_neighbor", "cell3_step1_A", "cell 3 A, end zero-state"),
        ("F06_unloaded_boundary", "cell3_step1_A", "cell 3 A, end unloaded A=0.2"),
        ("F06_boundary_comparison", "max_abs_A_zero_minus_absent", "max |A zero − A absent|"),
        ("F06_boundary_comparison", "max_abs_A_unloaded_minus_absent", "max |A unloaded − A absent|"),
        ("F06_boundary_comparison", "unloaded_differs_from_zero_state", "unloaded != zero-state"),
        ("F06_boundary_comparison", "zero_state_differs_from_absent", "zero-state != absent"),
    ]),
    H="""**Direction (H1): passed.** At the first integration step the source cell
`x=2` receives `−0.011714` (it loses activation), the adjacent cells `x=1` and `x=3`
receive `+0.008743`, and the end cells `x=0` and `x=4` receive `+0.000497`. The
source cell's activation falls from its initial value. Transport is down-gradient.

**Symmetry (H2): passed exactly.** Mirror cells `(0,4)` and `(1,3)` have a maximum
absolute activation difference of `0.0` over the sampled steps. The zero-gradient arm
has incoming transport exactly `0.0` everywhere, so the symmetric result is not an
artifact of a nonzero uniform flux.

**Asymmetry (H4): passed.** With left `A=0.2`, centre `A=1.0`, right `A=0.6`, the
left incoming is `+0.011376` and the right is `+0.004084`. The steeper side receives
more, as expected.

**Boundary semantics (H3): passed, with a subtle regional effect.** At cell `x=3`,
step 1 activation is `0.243745` when the end cell is absent, `0.217174` when the end
cell is a persisted zero-state, and `0.222745` when the end cell is persisted unloaded
with `A=0.2`. The maximum activation difference is `0.11056` (zero versus absent) and
`0.07266` (unloaded versus absent). Both differences are far above numerical noise.
The unloaded cell keeps its persisted `A=0.2` exactly (`range = 0`) and has
`loaded = false`; the zero-state cell keeps `A=0`. The two are not equivalent:
`unloaded_differs_from_zero_state = 1` and `zero_state_differs_from_absent = 1`.

The regional target at cell 3 also differs: `0.090909` (absent), `0.060606` (zero
state), `0.073131` (unloaded `A=0.2`). That is expected because the regional target
averages persistent `M`/`D`/fragility over available neighbours: the absent cell
changes the neighbour count, the zero cell contributes nothing persistent, and the
unloaded `A=0.2` cell contributes nonzero `M`/`D`. The boundary is therefore not a
zero-fill, but it is also not invisible to the regional baseline. Both statements are
true and must not be conflated.""",
    I="""Canonical, zero-gradient, asymmetric and unloaded arms have three byte-identical
replicates; absent and zero-neighbour have two each. All trajectory hashes within an
arm match. The diagnostic arms share the same schedule hash (no input) but differ in
initial-state hash, as intended. Seeds are `none`.""",
    J=acceptance_table("F06"),
    K="""- The strip is one-dimensional; diagonal transport and 2-D Laplacians are not
  tested.
- The boundary comparison shows both transport and regional-target differences. It
  supports the claim that unloaded cells are not zero-filled, but it does not isolate
  transport from the regional baseline contribution.
- The persisted unloaded cell's `A` is not integrated (range `0`), which is the
  intended persistence semantic; it still influences neighbour fluxes through its
  persistent state.
- No world block, chunk-loading, or save-file behavior is claimed.
- No production transport equation or default was changed.

Classification: **none**. All pre-registered criteria pass. The boundary result is
reported with its regional-baseline caveat rather than as a pure transport claim.""",
    L="""**Verdict: PASS.**

Transport follows the gradient, is exactly symmetric for a symmetric gradient, is
stronger on the steeper side, and never treats an unloaded cell as zero state. The
three-way absent / zero-state / unloaded comparison is decisive: unloaded `A=0.2`
behaves differently from both absence and a persisted zero. The regional target also
changes across these boundary conditions, which is a real coupling effect, not a
transport-creation effect.""",
    M_="""1. Repeat the boundary comparison on a 2-D grid with cardinal and diagonal
   neighbours.
2. Separate the transport contribution from the regional-baseline contribution at the
   boundary with a state that has zero persistent fields.
3. Is pairwise flux conservative on a closed loaded graph once the A-sink and depth
   scaling are removed?
4. How do multiple simultaneous sources interact?
5. Does the unloaded persisted cell ever get re-integrated after a load transition?""",
)

# ===========================================================================
# F07
# ===========================================================================
write_family(
    "F07",
    A="""How do per-aspect intensity and exposure respond to scheduled aspect inputs, how do
the production filter time constants behave, and are aspects independent?""",
    B="""- **H1.** Each aspect rises only when its own input is scheduled.
- **H2.** Cross-aspect leakage stays at the production zero.
- **H3.** Exposure filters lag intensity with the configured time constants.
- **H4.** The filter response is monotone after the last input.""",
    C="""All arms are CLASS A production-default runs on a 3×3 fully loaded grid.

- `F07_canonical` — modal enabled, explicit EXTRACTIVE/ARCANE/BIOLOGICAL/COMBATIVE
  aspects plus periodic `MINING_STONE`.
- `F07_modal_disabled` — identical schedule with modal integration disabled; null.
- `F07_no_aspect_inputs` — modal enabled, no explicit aspects, only
  `MINING_STONE`; tests event-derived EXTRACTIVE without aspect leakage.
- `F07_single_aspect` — one explicit EXTRACTIVE input; channel isolation.""",
    D="""Initial state is `A=0, M=0, D=0, B=0, S=0.5` everywhere. Parameter hash
`19c3e762…`; contract `2f1ce0ed…`. Modal integration is the only switch varied
between canonical and modal-disabled; it is a declared execution mode, not a
production parameter override. The analysis reads the six production aspect channels:
industrial, entropic, thermal, arcane, biological and hydrological.""",
    E="""Canonical: EXTRACTIVE at tick 20, ARCANE at 20, BIOLOGICAL at 120, COMBATIVE at
220 (2×1 area), plus `MINING_STONE` every 20 ticks from 20 to 380; 400 ticks.
Modal-disabled: same schedule, modal off. No-aspect: only the mining range. Single
aspect: one EXTRACTIVE input at tick 20. Recording every 5 ticks. The decay window
starts after the final mining input at tick 380; the fit uses records after tick 385.""",
    F="""12 runs: 3 replicates for each of the four arms. All are `status=OK`, all share the
same parameter hash and contract, and all four arms are byte-identical across
replicates. Logs and raw trajectories are preserved under the F07 run directory.""",
    G=metrics_table("F07", [
        ("F07_canonical", "aspect_max_industrial", "industrial maximum"),
        ("F07_canonical", "aspect_max_entropic", "entropic maximum"),
        ("F07_canonical", "aspect_max_thermal", "thermal maximum"),
        ("F07_canonical", "aspect_max_arcane", "arcane maximum"),
        ("F07_canonical", "aspect_max_biological", "biological maximum"),
        ("F07_canonical", "aspect_max_hydrological", "hydrological maximum"),
        ("F07_canonical", "sourceless_channel_leakage", "thermal + hydrological"),
        ("F07_canonical", "active_channels", "active channel count"),
        ("F07_canonical", "industrial_peak_tick", "industrial intensity peak tick"),
        ("F07_canonical", "industrial_exposure_peak_tick", "industrial exposure peak tick"),
        ("F07_canonical", "exposure_lags_intensity", "exposure lags intensity"),
        ("F07_canonical", "industrial_decay_violations", "post-input monotonicity violations"),
        ("F07_modal_disabled", "all_channels_zero", "all channels identically zero"),
        ("F07_no_aspect_inputs", "industrial_from_mining_max", "industrial from mining only"),
        ("F07_no_aspect_inputs", "non_industrial_channels_zero", "other channels zero"),
        ("F07_single_aspect", "industrial_max", "single-aspect industrial maximum"),
        ("F07_single_aspect", "other_channels_zero", "other channels zero"),
    ]),
    H="""**Channel sourcing (H1, H2): passed.** The canonical arm activates exactly four
channels: industrial `0.76236`, entropic `0.090909`, arcane `0.038462`, biological
`0.047619`; thermal and hydrological remain exactly `0`. The sum of the two
sourceless channels is `0`. The no-aspect-input arm, which schedules only
`MINING_STONE`, reaches industrial `0.74752` while every other channel remains
exactly `0`. `MINING_STONE` is itself an EXTRACTIVE event source, so this is
event-derived EXTRACTIVE, not cross-aspect leakage. The single-aspect arm reaches
industrial `0.074074` and zero on all other channels. The modal-disabled arm is
identically zero on all six channels. These four arms together separate scheduling,
event derivation, and modal gating.

**Filter lag (H3): passed in the weak sense.** Industrial intensity peaks at tick
`380`, the last mining input; industrial exposure peaks at tick `400`, a lag of
20 ticks (`1.0 s`). Exposure maximum is `0.30269`. This is a measured lag, but the
family does not fit the production filter time constants. The specification asks how
the configured time constants behave; the report can say the exposure filter is
slower than intensity, not that a particular time constant was recovered.

**Monotone decay (H4): passed.** After the final input at tick 380, the industrial
intensity is non-increasing with zero violations in the window beginning at tick 385.
The other active channels follow their own forced windows; the aggregate decay check
is reported for the dominant industrial channel.

**Channel magnitudes.** Entropic is driven by the COMBATIVE aspect, arcane and
biological by one-time explicit inputs. The industrial channel dominates because it
receives both repeated mining and an explicit EXTRACTIVE input. No channel shows a
response without a scheduled source.""",
    I="""All four arms have three byte-identical replicates. Seeds are `none`. The
modal-disabled arm shares the schedule hash with canonical but differs in the modal
execution flag, so its zero result is a gating result, not a schedule artifact.""",
    J=acceptance_table("F07") + """

Criterion 4 (exposure lag) passes on the 20-tick peak lag. No criterion requires a
numerical filter-time-constant fit, so the absence of that fit is a limitation rather
than an acceptance failure.""",
    K="""- The filter time constants are not fitted; only the peak lag is measured.
- Only four of the six channels have production event sources in this schedule.
  Thermal and hydrological are correctly zero, but their dynamics cannot be tested.
- The 3×3 grid and single aspect magnitudes do not explore nonlinear filter response.
- The no-aspect arm still receives `MINING_STONE`; it is not a truly source-free arm.
- No live event-entry hook or Minecraft event is used; aspects are scheduled inputs.
- No production modal or aspect equation was changed.

Classification: **none**. All acceptance criteria pass; the time-constant fit is a
scope limitation.""",
    L="""**Verdict: PASS.**

Only scheduled/event-sourced aspects move, cross-aspect leakage is exactly zero, the
modal-disabled null is identically zero, exposure lags intensity by 20 ticks, and the
industrial filter decays monotonically after the final input. The event-derived
industrial response from mining alone is correctly distinguished from cross-aspect
leakage. The production filter time constants are not numerically recovered, which
limits the strength of the "configured time constants" claim but does not fail a
pre-registered criterion.""",
    M_="""1. Fit the intensity and exposure filter time constants from a step or impulse
   response.
2. Add sourced thermal and hydrological schedules to exercise those channels.
3. Test simultaneous aspects for nonlinear cross-talk at higher amplitudes.
4. Does modal gating suppress only integration, or also event accumulation?
5. How do aspect histories feed the regional baseline when that coupling is enabled?""",
)

# ===========================================================================
# F08
# ===========================================================================
write_family(
    "F08",
    A="""How do local tension `T(x)` and the loaded-chunk global mean respond across grids,
gradients and long runs?""",
    B="""- **H1.** Local `T` follows the production weighted substrate formula.
- **H2.** The global mean equals the loaded-cell mean of local `T`.
- **H3.** A single hotspot raises the global mean proportionally to the loaded-cell
  count.
- **H4.** Local `T` stays in `[0,1]` and the loaded set is stable.""",
    C="""All arms are CLASS A production-default runs on a 5×5 fully loaded grid.

- `F08_canonical` — hotspot mining followed by walking.
- `F08_zero_activity` — same initial substrate, no input.
- `F08_single_hotspot` — 2×2 centre mining only.
- `F08_uniform` — spatially uniform nonzero state, no input.""",
    D="""Canonical/zero/hotspot: `A=0.10, M=0.10, D=0.05, B=0.05, S=0.5` everywhere.
Uniform: `A=0.3, M=0.2, D=0.1, B=0.1, S=0.5`. Parameter hash `19c3e762…`;
contract `2f1ce0ed…`. The independent recomputation uses the production weights
`w_A=0.40`, `w_M=0.25`, `w_D=0.20` with normalized `x/(1+x)` and divides by
`w_A+w_M+w_D=0.85`. `B` and `S` do not enter this local tension formula.""",
    E="""Canonical: `MINING_DIAMOND` in a 2×2 area every 10 ticks from 10 to 300, then
`WALK` in a 4×4 area every 20 ticks from 320 to 780; 800 ticks. Hotspot: the mining
range only. Zero and uniform: no input. Recording every 5 ticks.""",
    F="""12 runs: 3 replicates for each arm. All are `status=OK` with complete provenance.
Every arm is byte-identical across its three replicates. The recomputation is done
from the raw per-cell trajectory, not from a cached aggregate.""",
    G=metrics_table("F08", [
        ("F08_canonical", "local_tension_formula_max_abs_residual", "max local T formula residual"),
        ("F08_canonical", "global_tension_max_abs_residual", "max global-mean residual"),
        ("F08_canonical", "local_tension_min", "minimum local T"),
        ("F08_canonical", "local_tension_max", "maximum local T"),
        ("F08_canonical", "local_tension_out_of_unit_interval", "records outside [0,1]"),
        ("F08_canonical", "loaded_set_changes", "loaded-set changes"),
        ("F08_zero_activity", "global_tension_max_abs_residual", "zero-activity global residual"),
        ("F08_single_hotspot", "hotspot_final_max", "final hotspot T"),
        ("F08_single_hotspot", "hotspot_final_mean", "final loaded mean T"),
        ("F08_single_hotspot", "hotspot_to_mean_ratio", "hotspot / mean ratio"),
        ("F08_single_hotspot", "loaded_cells", "loaded cells"),
        ("F08_uniform", "final_tension_variance", "final T variance"),
        ("F08_uniform", "final_local_minus_global", "max |local − global|, uniform"),
    ]),
    H="""**Local formula (H1, H4): passed.** The maximum absolute residual between the
recorded `local_tension` and an independent recomputation is `9.71e-17` in the
canonical arm and at most `1.39e-16` in any arm. Canonical local tension ranges from
`0.04010` to `0.15501`, entirely inside `[0,1]`, with zero out-of-interval records.
The loaded set never changes.

**Global mean (H2): passed.** The maximum absolute difference between the recorded
`global_tension` and the per-step mean of loaded-cell local tension is `8.33e-17` in
the canonical arm and at most `1.39e-16` across all arms. The uniform arm has final
variance exactly `0` and maximum local-minus-global difference exactly `0`, a clean
consistency null.

**Hotspot dilution (H3): supported, not fully parameterized.** The single-hotspot
arm ends with hotspot `T=0.05052`, loaded mean `0.04195`, and hotspot/mean ratio
`1.204` over 25 loaded cells. A hotspot is therefore visible in the mean but strongly
diluted. The family did not run multiple loaded-cell counts or hotspot amplitudes, so
the specific proportionality to loaded-cell count is not established; only the
dilution direction and the exact mean identity are.

**Zero-activity control.** The no-input arm still has nonzero local tension
(`0.04028` to `0.08072`) because the initial substrate is nonzero; it is a zero
*activity* control, not a zero-state control. Its global identity holds to
`1.11e-16`. This is a useful reminder that `T` is a state functional, not an input
counter.""",
    I="""All four arms have three byte-identical replicates. Seeds are `none`. The
recomputation residual is identical across replicates because the trajectories are
identical; replicate agreement is determinism evidence, not independent sampling.""",
    J=acceptance_table("F08"),
    K="""- The hotspot-to-loaded-count proportionality is not varied; only one 5×5 grid and
  one hotspot amplitude were run.
- The global mean is computed over loaded cells only; unloaded and boundary behavior
  is not tested.
- `T` is a diagnostic functional; no gameplay or feedback effect is claimed.
- The initial state is nonzero, so "zero activity" is not "zero tension".
- No production tension weights or defaults were changed.

Classification: **none**. All pre-registered identity and range criteria pass.""",
    L="""**Verdict: PASS.**

Local tension matches the production weighted formula to `9.7e-17`, the global mean
matches the loaded-cell mean to `8.3e-17`, local tension stays in `[0,1]`, and the
loaded set is stable. A single hotspot raises the mean with the expected dilution
(`1.204` ratio), though the loaded-count proportionality was not swept.""",
    M_="""1. Sweep loaded-cell count and hotspot amplitude to test the proportionality law.
2. How does the global mean behave with an unloaded boundary or a region mask?
3. Does aspect history enter local tension in any production mode?
4. Are there long-run drifts in the identity residuals?
5. How does tension feed back into baseline or path decisions, if at all?""",
)

# ===========================================================================
# F09
# ===========================================================================
write_family(
    "F09",
    A="""How do regions form, grow, split, merge, disappear and reform, and how are state,
age, maturity and inheritance assigned across refreshes?""",
    B="""- **H1.** Regions form only from loaded chunks above the production threshold under
  4-connectivity.
- **H2.** Region state follows the production classification ladder.
- **H3.** Inheritance follows best chunk overlap rather than persistent IDs.
- **H4.** Split, merge and reformation produce the documented age resets.""",
    C="""This family is a deterministic fixture suite, not a parameter sweep. It compares
the production `RegionManager.refresh` against an independent reference aggregation
over 13 lifecycle fixtures plus one state-classification table. Fixtures are sorted
by filename and executed without wall-clock dependence. The fixture directory is the
authoritative initial-condition and schedule definition.

Fixtures cover: single cell, two-cell connection, disconnected cells, diagonal-only
cells, growth, split, merge, disappearance, reformation, state inheritance, fractured
state, threshold boundary and unloaded boundary.""",
    D="""Each fixture defines its own synthetic grid, loaded set, chunk layout and initial
substrate/tension. The run records the fixture directory hash
`e279607d…e64` and the contract hash `2f1ce0ed…`. Production thresholds and defaults
are used with no parameter overrides. Because the fixture directory is both the
initial state and the schedule, the fixture hash substitutes for the per-arm
initial-state and schedule hashes that the config-driven families record; this is
documented as a provenance substitution, not a hidden gap.""",
    E="""The suite performs 21 refreshes across the 13 lifecycle fixtures and six
state-classification comparisons. Each refresh compares the canonical chunk-set key,
region count, size, age, potential, state and inheritance source. The comparison is
by canonical chunk set, not by transient region ID, so a stable region cannot pass
merely because an ID was reused.""",
    F="""Two full suite runs were executed (`rep1`, `rep2`) and are byte-identical; the
specification requires replication 1, so the second run is a determinism repeat, not
an independent sample. Both record 441 comparisons and 0 failures. The run metadata
records `fixtures=13`, `refreshes=21`, `comparisons=441`, contract and reference
source hashes, and the fixture hash. No Phase 3 fixture or report was modified.""",
    G=metrics_table("F09", [
        ("fixture_suite", "fixture_rows", "summary rows"),
        ("fixture_suite", "lifecycle_fixtures", "lifecycle fixtures"),
        ("fixture_suite", "classification_tables", "classification tables"),
        ("fixture_suite", "refreshes", "total refreshes"),
        ("fixture_suite", "comparisons", "field comparisons"),
        ("fixture_suite", "failures", "failed comparisons"),
        ("fixture_suite", "max_abs_diff_production_reference", "maximum absolute field difference"),
        ("merge", "region_count_max", "merge: maximum region count"),
        ("merge", "region_count_final", "merge: final region count"),
        ("split", "region_count_max", "split: maximum region count"),
        ("split", "region_count_final", "split: final region count"),
        ("disappearance", "region_count_final", "disappearance: final region count"),
        ("diagonal_only", "region_count_max", "diagonal-only: region count"),
        ("reformation", "region_age_max", "reformation: maximum age"),
        ("state_inheritance", "region_age_max", "inheritance: maximum age"),
        ("fractured_state", "region_states", "fractured-state classification"),
        ("fractured_state", "region_size_max", "fractured-state maximum size"),
    ]),
    H="""**Aggregation agreement.** All 441 compared fields agree exactly: maximum absolute
difference `0.0`, zero failed comparisons. This is stronger than a tolerance pass;
the production and reference aggregations produce identical canonical chunk sets and
identical numeric fields for every fixture refresh.

**Formation and connectivity (H1).** The diagonal-only fixture produces two
single-cell regions, not one merged region, confirming 4-connectivity rather than
8-connectivity. The disconnected fixture likewise produces two regions. The
single-cell and two-cell fixtures produce one region of size 1 and 2 respectively.
The threshold-boundary fixture produces one region with potential `0.02026`, and the
unloaded-boundary fixture produces one region of size 2, so unloaded chunks are not
silently absorbed.

**Lifecycle events (H4).** Merge goes from two regions to one over two refreshes;
split goes from one region to two; disappearance goes from one region to zero;
reformation returns to one region over three refreshes. Growth increases a region to
size 3 with age 2. These are the documented lifecycle transitions, matched exactly by
the reference model.

**Inheritance (H3).** The state-inheritance fixture runs three refreshes, reaches
size 3 and age 3, and its inheritance source is explained by chunk overlap in every
refresh. No fixture supports ID-based inheritance; the comparison is explicitly by
canonical chunk set.

**State ladder (H2): partial coverage.** The observed lifecycle states are `DORMANT`
for most fixtures and `FRACTURED` for the fractured fixture. The six state-
classification comparisons also pass exactly. The suite therefore validates the
states it exercises, but it does not exercise every production state. This is a
coverage limitation, not a mismatch.

**No world claim.** The suite is headless. It says nothing about Minecraft region
diagnostics, player feedback, particles, or world save/load behavior.""",
    I="""The two suite runs are byte-identical (`F09_fixture_suite_rep1` and `rep2`), and
all 441 comparison outcomes match. The specification's replication is 1; the second
run is retained only as a determinism repeat. There are no independent stochastic
samples, and none are claimed.""",
    J=acceptance_table("F09") + """

Criterion 3 is `CLASS_D_EXCLUDED`: it is outside the headless Phase 4 claim and is
not counted as a failure.""",
    K="""- The state ladder is only partially exercised (`DORMANT`, `FRACTURED`); other
  production states are not observed in these fixtures.
- The suite uses a fixture-level hash instead of separate initial-state and schedule
  hashes. This is a documented substitution because the fixture directory defines
  both; it should be read as a provenance caveat, not as full per-arm provenance.
- The suite is headless and makes no world, save-file, or player-observation claim.
- Fixtures are synthetic; real chunk-loading and region-boundary behavior is outside
  scope.
- No production region threshold, classification rule, or aggregation code was
  changed.

Classification: **none** for the headless aggregation claim. The state-coverage and
provenance-substitution limitations are noted but do not produce a mismatch.""",
    L="""**Verdict: PASS.**

Production and independent reference region aggregation agree on all 441 compared
fields across 13 lifecycle fixtures and 21 refreshes, with maximum absolute
difference `0.0`. Formation is 4-connected, merge/split/disappearance/reformation
transitions match, inheritance is overlap-based, and diagonal-only cells do not
merge. The state ladder is validated only for the states the fixtures exercise, and
the suite's fixture-level hash is a documented provenance substitution.""",
    M_="""1. Add fixtures for the remaining production region states and maturity levels.
2. Does inheritance remain overlap-based when a region splits and later re-merges?
3. How do unloaded chunks and chunk-load transitions affect age and state?
4. Can the same suite be replayed against a real save file without changing the
   aggregation result?
5. Are region diagnostics and player feedback consistent with the headless state?""",
)

# ===========================================================================
# F10
# ===========================================================================
write_family(
    "F10",
    A="""When is a path numerically eligible, how is a corridor direction selected, how do
tendency and persistence gates interact, and when is a Minecraft mutation requested?""",
    B="""- **H1.** Path eligibility follows the production corridor-strength and
  road-tendency thresholds.
- **H2.** `CREATE_ROAD` requires the production activation and persistence gates.
- **H3.** Direction follows the strongest corridor and is cardinal, never diagonal.
- **H4.** Cooldowns suppress repeated mutation requests and existing paths are not
  recreated.""",
    C="""This family is a deterministic fixture suite comparing the production decision
layer against an independent reference model. Sixteen path fixtures plus a 48-case
threshold matrix are executed. The fixtures cover no-gradient, below/at/above
threshold, high tendency without gradient, symmetric and asymmetric gradients,
activation at/below the gate, two- and three-tick persistence, accepted and rejected
mutation, explicit `CREATE_ROAD`, existing paths and a loaded boundary.

The mutation emulator is a decision-logic test double. It is never presented as a
Minecraft world mutation.""",
    D="""Each fixture defines its own substrate/tension layout, loaded set and decision
state. The fixture directory hash `52469515…34b` and contract `2f1ce0ed…` pin the
inputs. Production thresholds and defaults are used with no overrides. As with F09,
the fixture hash is the authoritative initial-state and schedule definition; this is
a provenance substitution recorded in the run metadata.

The Phase 3 harness has a hard-coded `threshold_matrix.csv` path. Phase 4 F10 runs in
a temporary symlinked repository root so the matrix is read without modifying any
Phase 3 report or fixture. This workaround is recorded in
`run_info.properties` as `execution.note`.""",
    E="""Sixteen fixtures contribute 583 field comparisons; the threshold matrix contributes
48 eligibility cases, for 631 total comparisons. The matrix spans corridor strength
and road tendency around the production thresholds, with 40 eligible and 8 ineligible
cases. Fixture ordering is deterministic and there is no wall-clock dependence.""",
    F="""Two full suite runs (`rep1`, `rep2`) were executed and are byte-identical; the
specification requires replication 1, so the second run is a determinism repeat. Both
record 16 fixtures, 583 fixture comparisons, 48 threshold cases, 631 total
comparisons, and 0 failures. No world state was read or written. The temporary
symlink root was removed after execution; the recorded `execution.note` preserves the
provenance of the workaround.""",
    G=metrics_table("F10", [
        ("fixture_suite", "fixtures", "path fixtures"),
        ("fixture_suite", "fixture_comparisons", "fixture field comparisons"),
        ("fixture_suite", "fixture_failures", "fixture failures"),
        ("fixture_suite", "threshold_comparisons", "threshold cases"),
        ("fixture_suite", "threshold_failures", "threshold failures"),
        ("fixture_suite", "total_comparisons", "total comparisons"),
        ("fixture_suite", "max_abs_diff_production_reference", "maximum absolute field difference"),
        ("fixture_suite", "eligibility_checks", "eligibility checks"),
        ("fixture_suite", "intent_checks", "intent checks"),
        ("fixture_suite", "direction_checks", "direction checks"),
        ("threshold_matrix", "eligible_cases", "eligible threshold cases"),
        ("threshold_matrix", "ineligible_cases", "ineligible threshold cases"),
    ]),
    H="""**Decision agreement.** All 631 comparisons pass with maximum absolute difference
`0.0`: 583 fixture-field comparisons and 48 threshold cases, with zero failures. The
production decision layer and the independent reference model agree on eligibility,
intent, direction, mutation-request outcome and cooldown state wherever compared.

**Thresholds (H1).** The 48-case matrix has 40 eligible and 8 ineligible outcomes, and
every case matches. Cases below threshold, at threshold and above threshold are
distinguished; the high-tendency-no-gradient fixture remains ineligible, showing that
tendency alone does not create a corridor.

**Gates and intent (H2).** The activation-at-gate and activation-below-gate fixtures
separate the activation condition from the persistence condition; the two- and
three-tick persistence fixtures separate persistence duration from eligibility.
Accepted and rejected mutation fixtures show the expected `CREATE_ROAD` outcomes.
The explicit `CREATE_ROAD` fixture confirms that an explicit intent still passes
through the same gates.

**Direction (H3).** The symmetric and asymmetric gradient fixtures select the
strongest corridor and cardinal directions; all 99 direction checks pass. No diagonal
direction is selected where a cardinal direction is required.

**Cooldown and existing paths (H4).** The existing-path fixture is not recreated, and
the persistence fixtures show cooldown suppression rather than repeated mutation
requests. The mutation emulator reproduces the documented transitions, but this is a
decision-layer result only.

**No world claim.** Actual block mutation, path wear, live world placement and
Minecraft chunk mutation remain `BLOCKED/CLASS D`. Nothing in this suite verifies
that a real world would accept, persist or render the requested mutation.""",
    I="""The two suite runs are byte-identical. The specification's replication is 1; the
second run is a determinism repeat. All 631 comparison outcomes match exactly. No
independent stochastic samples exist or are claimed.""",
    J=acceptance_table("F10") + """

Criteria 3 and 4 are `CLASS_D_EXCLUDED`: actual block mutation, path wear and live
world placement are outside the authorized Phase 4 claim.""",
    K="""- The suite is a decision-layer comparison, not a world-mutation test. The emulator
  is not Minecraft parity.
- The temporary symlinked root is a harness workaround for a hard-coded Phase 3 path;
  it changes no production source and no Phase 3 artifact.
- The fixture hash substitutes for separate initial-state and schedule hashes, as in
  F09.
- The threshold matrix samples 48 discrete cases; it does not map the full threshold
  surface.
- No production path threshold, gate, direction rule or cooldown was changed.

Classification: **none** for the decision-layer claim. The CLASS D world-mutation
questions remain explicitly excluded, not failed.""",
    L="""**Verdict: PASS.**

The production path decision layer and independent reference model agree on all 631
comparisons, including 48 threshold cases, with zero mismatches. Eligibility follows
the production thresholds, `CREATE_ROAD` respects activation/persistence gates,
direction is cardinal and follows the strongest corridor, and cooldowns/existing
paths suppress repeated mutation. Actual world mutation and path wear remain CLASS D
and are not claimed.""",
    M_="""1. Verify the same decisions against a live Minecraft world (CLASS D, not
   authorized here).
2. Map the full corridor-strength × tendency threshold surface rather than 48 cases.
3. How does path wear feed back into later eligibility?
4. Do existing paths alter corridor selection beyond the not-recreated rule?
5. Are cooldown semantics stable across save/load?""",
)

# ===========================================================================
# F11
# ===========================================================================
write_family(
    "F11",
    A="""Where are the equilibria of the production substrate dynamics under zero and
sustained inputs, and are they locally stable?""",
    B="""- **H1.** A zero-input grid converges to the neutral equilibrium.
- **H2.** A sustained constant input converges to a non-zero fixed point.
- **H3.** Small perturbations decay around each fixed point.
- **H4.** Neither state diverges or enters a limit cycle.""",
    C="""All arms are CLASS A production-default runs on a 3×3 fully loaded grid.

- `F11_canonical` — zero input from the canonical disturbed state, 2000 ticks.
- `F11_perturbation` — the same state with `A=0.2001` instead of `0.2` at every cell;
  measures perturbation decay relative to canonical.
- `F11_sustained` — constant mining every 20 ticks, 2000 ticks.
- `F11_long_relax` — zero input extended to 24000 ticks; slow-mode fit.
- `F11_long_sustained` — sustained input extended to 24000 ticks; drift check.""",
    D="""Canonical/long: `A=0.20, M=0.20, D=0.05, B=0.10, S=0.5`. Perturbation:
`A=0.2001` with all other fields identical. Parameter hash `19c3e762…`; contract
`2f1ce0ed…`. The step-to-step change norm is the Euclidean norm over the full
per-cell `(A,M,D,B,S)` state vector; a "quiet" step is one with zero external input
and zero impulse anywhere on the grid.""",
    E="""Canonical, perturbation and sustained: 2000 ticks (100 s), recording every 5 ticks.
Long arms: 24000 ticks (1200 s). Sustained input is `MINING_STONE` every 20 ticks
from 10 to 1990 in the canonical horizon and 10 to 23990 in the long horizon. The
perturbation arm has no input and the same schedule hash as canonical.""",
    F="""11 runs: 3 each for canonical, perturbation and sustained; 1 each for the two long
arms. All are `status=OK` with complete provenance. The three replicated arms are
byte-identical. The long arms are single runs and are labelled as such. No fixed
point is asserted from a visually flat curve; every convergence claim is tied to the
change norm and its fit.""",
    G=metrics_table("F11", [
        ("F11_canonical", "change_norm_initial", "initial change norm"),
        ("F11_canonical", "change_norm_mid", "mid-horizon change norm"),
        ("F11_canonical", "change_norm_final", "final change norm"),
        ("F11_canonical", "change_norm_monotone_fraction", "monotone fraction"),
        ("F11_canonical", "change_norm_converged_below_1e-6", "final norm < 1e-6"),
        ("F11_canonical", "final_A_mean", "final mean A"),
        ("F11_canonical", "final_M_mean", "final mean M"),
        ("F11_canonical", "final_D_mean", "final mean D"),
        ("F11_canonical", "final_B_mean", "final mean B"),
        ("F11_long_relax", "change_norm_final", "long-relax final change norm"),
        ("F11_long_relax", "change_norm_half_life", "long-relax fitted half-life (s)"),
        ("F11_long_relax", "horizon_over_half_life", "long horizon / half-life"),
        ("F11_perturbation_vs_canonical", "initial_A_gap", "initial perturbation A gap"),
        ("F11_perturbation_vs_canonical", "final_A_gap", "final perturbation A gap"),
        ("F11_perturbation_vs_canonical", "A_gap_decay_ratio", "final / initial A gap"),
        ("F11_sustained", "change_norm_final", "sustained final change norm"),
        ("F11_sustained", "change_norm_violations", "sustained non-monotone steps"),
        ("F11_long_sustained", "change_norm_final", "long-sustained final norm"),
        ("F11_long_sustained", "change_norm_violations", "long-sustained non-monotone steps"),
        ("F11_long_sustained", "final_M_mean", "long-sustained final M"),
        ("F11_long_sustained", "final_D_mean", "long-sustained final D"),
    ]),
    H="""**Zero-input decay (H1): monotone, but no fixed point observed.** The canonical
change norm falls from `1.749e-2` to `2.308e-4` with monotone fraction `1.0` and zero
violations. It is still above `1e-6`, so the pre-registered fixed-point criterion is
not met within 100 s. The long-relax arm reaches `5.300e-5` after 1200 s with a fitted
half-life of `406.6 s` and monotone fraction `1.0`. That horizon is `2.95` half-lives,
and the norm is still decaying; a single-exponential extrapolation would need roughly
another `2.5` half-lives to approach `1e-6`. The correct statement is "slowly
decaying, not equilibrated", not "converged to neutral". The final means
(`A=4.17e-5`, `M=0.1760`, `D=0.0630`, `B=0.1506`, `S=0.5`) show that activation has
nearly vanished while memory, depth and baseline are still far from zero; the slow
norm is dominated by those persistent fields.

**Perturbation decay (H3): passed.** A uniform `+1e-4` activation gap decays to
`1.27e-8`, a ratio of `1.27e-4`. The perturbation arm's change norm tracks the
canonical arm almost exactly, so the perturbation is absorbed rather than amplified.

**Sustained input (H2, H4): no fixed point.** The canonical sustained arm has final
change norm `5.473e-3` with 99 non-monotone steps out of 400 (`monotone fraction
0.752`). The long sustained arm has final norm `8.301e-3` with 1199 non-monotone
steps out of 4800 (fraction `0.750`) and a fitted rate of `−3.76e-4 s⁻¹` (the
regression slope is positive over the window). The trajectory is bounded, but it is
not settling: memory rises, depth falls, and activation spikes at each 20-tick input.
The family cannot distinguish a genuine limit cycle from a very slow transient or a
multi-mode forced response. It can only exclude divergence over the observed 1200 s.

**Horizon distinction.** A flat-looking late trajectory is not treated as an
equilibrium. Both zero-input arms still have measurable change at their final step,
and the long-relax fit has a finite half-life. No equilibrium value is reported from
these runs.""",
    I="""Canonical, perturbation and sustained arms have three byte-identical replicates.
The two long arms are single runs. Replicate agreement is determinism, not independent
evidence of stability. The perturbation comparison uses aligned steps and cells from
the canonical and perturbation trajectories; both have the same schedule hash and
differ only in the initial-state hash.""",
    J=acceptance_table("F11") + """

Criterion 2 is `INCONCLUSIVE` because neither horizon reaches the `1e-6` floor.
Criterion 4 is `INCONCLUSIVE` because the driven arm is bounded but not classified as
a fixed point or a limit cycle.""",
    K="""- No fixed point is reached within either zero-input horizon. The fitted half-life
  (`406.6 s`) is longer than the canonical horizon (`100 s`) and comparable to the long
  horizon (`1200 s`).
- The sustained arm is forced every 20 ticks; it is not a constant continuous input.
  A true constant forcing arm would be needed to test the fixed-point hypothesis
  cleanly.
- The long sustained arm continues to drift; no limit-cycle discrimination (period,
  amplitude stability) was performed.
- The perturbation is a uniform `1e-4` activation shift only; other state directions
  are not perturbed.
- No production equation or default was changed.

Classification: **INCONCLUSIVE**. The monotone-decay and perturbation criteria pass;
the fixed-point and no-limit-cycle criteria are not established.""",
    L="""**Verdict: CONDITIONAL_RESULT / INCONCLUSIVE.**

Zero-input change norms decrease monotonically and a small activation perturbation
decays by four orders of magnitude, so the local contraction evidence is strong. But
no zero-input fixed point is reached within 100 s or 1200 s, and the sustained arm is
a bounded forced response that neither settles nor is classified as a limit cycle.
The family therefore supports local perturbation decay, not global convergence or a
located equilibrium.""",
    M_="""1. Run a truly constant continuous input, not a 20-tick impulse train, to test the
   fixed-point hypothesis.
2. Extend zero-input relaxation to several half-lives (hours) and fit multi-exponential
   modes.
3. Perturb each state direction (M, D, B separately) to map local stability.
4. Perform a limit-cycle analysis (period, amplitude, return map) on the sustained arm.
5. Is the slow mode dominated by M, D or B? A state-space decomposition is needed.""",
)

# ===========================================================================
# F12
# ===========================================================================
write_family(
    "F12",
    A="""Does the production substrate show path dependence or hysteresis between paired
ascending and descending activity schedules?""",
    B="""- **H1.** If bistability exists, the ascending and descending state curves separate
  at the same input level.
- **H2.** If no bistability exists, the curves overlap within the pre-registered
  tolerance.
- **H3.** A reproducible loop area above the deterministic noise floor is evidence of
  path dependence.
- **H4.** Any separation must persist at a matched final condition, not only during the
  ramp.""",
    C="""The canonical specification is a paired ascending/descending ramp on a 1×1 grid.
The initial Phase 4 schedule was extended from the canonical 1600-tick horizon to
24000 ticks to observe relaxation; the extension is a documented horizon change, not
a parameter change.

- `F12_canonical` — the original 1600-tick single trajectory (80 s).
- `F12_ascending_relax` — eight ascending levels from `0.005` to `0.120`, each held
  90 ticks (4.5 s), then a matched `0.05` hold for 290 ticks (14.5 s), then zero input
  to 24000 ticks (1200 s).
- `F12_descending_relax` — the same levels in reverse order with the same matched hold
  and relaxation.
- `F12_ascending_altinit` / `F12_descending_altinit` — the same paired ramps from a
  different initial state `A=0.3, M=0.3, D=0.2, B=0.2, S=0.5`; a path-dependence
  control that should converge if the loop is only a transient.""",
    D="""Grid is 1×1, fully loaded. Canonical/relax arms start at
`A=0, M=0, D=0, B=0, S=0.5`; alt-init arms start at
`A=0.3, M=0.3, D=0.2, B=0.2, S=0.5`. Parameter hash `19c3e762…`; contract
`2f1ce0ed…`. The only differences between paired arms are the level order and, for
the alt-init pair, the initial-state hash.""",
    E="""Levels are `0.005, 0.010, 0.020, 0.040, 0.060, 0.080, 0.100, 0.120`, each
delivered as a 90-tick block with a 10-tick gap. After the ramp, both directions hold
`0.05` for 290 ticks, then zero input for the remainder. The level state is read at
the end of each 90-tick dwell (ticks 95, 195, …, 795). The matched final condition is
tick 1100 onward; relaxation is sampled at ticks 1095, 1200, 2400, 5000, 12000 and
23995. Recording every 5 ticks.""",
    F="""11 runs: 3 replicates for canonical, ascending-relax and descending-relax; 1 each
for the two alt-init arms. All are `status=OK` with complete provenance. All three
replicated arms are byte-identical; the alt-init arms are single runs. The paired
ramp arms have different schedule hashes by design (opposite order) and the same
initial-state hash within a pair.""",
    G=metrics_table("F12", [
        ("F12_loop", "max_abs_separation_S", "ramp max |S_asc − S_desc|"),
        ("F12_loop", "max_abs_separation_A", "ramp max |A_asc − A_desc|"),
        ("F12_loop", "max_abs_separation_M", "ramp max |M_asc − M_desc|"),
        ("F12_loop", "max_abs_separation_D", "ramp max |D_asc − D_desc|"),
        ("F12_loop", "max_abs_separation_B", "ramp max |B_asc − B_desc|"),
        ("F12_loop", "max_abs_separation_local_tension", "ramp max |T_asc − T_desc|"),
        ("F12_design", "dwell_seconds_per_level", "dwell per level (s)"),
        ("F12_design", "dwell_over_D_half_life", "dwell / D half-life"),
        ("F12_matched", "separation_t23995_A", "matched-final A separation"),
        ("F12_matched", "separation_t23995_M", "matched-final M separation"),
        ("F12_matched", "separation_t23995_D", "matched-final D separation"),
        ("F12_matched", "separation_t23995_B", "matched-final B separation"),
        ("F12_matched", "separation_t23995_S", "matched-final S separation"),
        ("F12_matched", "separation_t23995_local_tension", "matched-final T separation"),
        ("F12_design", "residual_over_ramp_D", "D residual / ramp separation"),
        ("F12_design", "residual_over_ramp_local_tension", "T residual / ramp separation"),
        ("F12_relaxation", "separation_abs_monotone_fraction_D", "D separation monotone decay"),
        ("F12_altinit_loop", "max_abs_separation_S", "alt-init ramp max S separation"),
        ("F12_altinit_loop", "max_abs_separation_local_tension", "alt-init ramp max T separation"),
    ]),
    H="""**A reproducible ramp loop exists.** During the paired ramps the maximum absolute
separation is `0.5` for `S`, `0.13547` for `A`, `0.03735` for `M`, `0.01430` for
`D`, `0.05578` for `B` and `0.05694` for local tension. Replicates are byte-identical,
so the loop is above the deterministic noise floor (`~1e-15`) by many orders of
magnitude. The `S` separation reaches the full `0.5` range because one direction
still has `S≈0.5` while the other has already eroded `S` toward zero; the signed loop
area is not a clean single-sign loop, and the `S` sign consistency is `0` across
levels.

**The loop collapses at the matched final condition.** After both directions hold
`0.05` and then relax to tick 23995, the separations are: `A = 2.40e-35`,
`M = −1.372e-3`, `D = −4.635e-3`, `B = −3.372e-3`, `S = −5.865e-4`,
`T = −1.415e-3`. Relative to the ramp maximum, the residual fractions are
`A = 1.77e-34`, `M = 0.0367`, `D = 0.3241`, `B = 0.0605`, `S = 0.00117`,
`T = 0.02485`. Activation and resistance have fully merged; memory, baseline and
especially depth retain a residual.

**Depth is the unresolved slow mode.** The absolute `D` separation decreases
monotonically from `8.48e-3` at tick 1095 to `4.63e-3` at tick 23995, with monotone
fraction `1.0`. It is decaying, not stuck at a second equilibrium, but it is still
`32 %` of the ramp separation after 1195 s. The accepted F13 D half-life is
`2064.5 s`, and the 90-tick dwell is only `4.5 s`, i.e. `0.00218` of a half-life.
The ramp therefore never equilibrates the slow depth state, and the matched hold is
only `14.5 s`.

**The alt-init control converges.** Starting from a different initial state produces a
similar large ramp loop (`S` separation `0.5`, tension `0.07680`, `A` `0.23251`,
`D` `0.01428`), but the final states nearly coincide: ascending/descending final `M`
differ by `3.11e-3` and final `D` by `7.29e-4`. A genuine pair of multiple equilibria
would not be expected to collapse to the same final state from both initial
conditions; a transient or state-machine path dependence would.

**Interpretation.** The evidence supports transient hysteresis/path dependence on the
ramp timescale, not true multiple equilibria. The loop is reproducible and not a
numerical artifact (byte-identical replicates, large amplitude). But it does not
persist at the matched final condition, and the slow depth residual is unresolved.
True bistability, transient hysteresis, state-machine path dependence and a
slow numerical transient cannot be separated with the current dwell and horizon.""",
    I="""Canonical, ascending-relax and descending-relax are byte-identical across three
replicates. The alt-init arms are single runs. Paired arms share the same initial-state
hash within a pair and differ in schedule order, as required. No measurement from one
trajectory is treated as an independent replicate; replicate agreement establishes
determinism only.""",
    J=acceptance_table("F12") + """

Criterion 1 passes because the loop is far above the noise floor. Criterion 2 passes
because the absolute separations decay monotonically. Criteria 3 and 4 are
`INCONCLUSIVE`: the matched final condition is not clearly overlapping for depth
(`0.324` of the ramp), and the dwell is `0.00218` of the D half-life.""",
    K="""- The canonical 1600-tick specification is far shorter than the slow depth mode; the
  24000-tick extension is necessary to observe relaxation and is a documented horizon
  change, not a parameter change.
- The 4.5 s dwell cannot equilibrate a state with a `2064.5 s` half-life. The ramp
  curves are therefore transient curves, not equilibrium branches.
- The `S` loop reaches the full `0.5` range and changes sign across levels; a signed
  loop area is not a reliable scalar for `S`.
- The matched final condition still leaves a `32 %` depth residual after 1195 s.
  Extrapolation suggests several half-lives are needed to resolve it.
- The alt-init control supports convergence, but two initial conditions are not a
  complete basin survey.
- No production equation, default, or dwell parameter was changed.

Classification: **INCONCLUSIVE**. The family neither demonstrates true bistability nor
cleanly excludes a very slow transient.""",
    L="""**Verdict: INCONCLUSIVE.**

A large, reproducible ramp loop exists, but it collapses at the matched final
condition and during relaxation. Activation and resistance merge completely; depth
retains a monotone-decaying residual of `32 %` of its ramp separation after 1195 s.
The dwell is `0.00218` of the fitted D half-life, so the level curves are not
equilibrium branches. The alt-init pair converges to nearly the same final state,
which favours transient/path-dependent behaviour over true multiple equilibria. The
family cannot distinguish those mechanisms with the current schedule and is therefore
inconclusive, not a demonstration of bistability.""",
    M_="""1. Hold each level for several D half-lives (hours) before sampling the branch.
2. Extend the matched-condition relaxation until the D residual is below the noise
   threshold, or fit its multi-exponential decay.
3. Run a dense level sweep in both directions after equilibration, not a fixed dwell.
4. Survey additional initial conditions to map the basin of attraction.
5. Test whether the state-machine history (mode flags) explains the residual better
   than a continuous slow state.""",
)

# ===========================================================================
# F13
# ===========================================================================
write_family(
    "F13",
    A="""How do activation, memory, depth, baseline and tension decay from a disturbed state,
and does ongoing low-level input slow or prevent recovery?""",
    B="""- **H1.** A disturbed state relaxes monotonically toward neutral without input.
- **H2.** The same state under ongoing low-level input reaches a higher quasi-steady
  residual.
- **H3.** The slowest recovery mode sets the required observation horizon.""",
    C="""All arms are CLASS A production-default runs on a 1×1 fully loaded grid.

- `F13_canonical` — disturbed state, zero input, 2000 ticks (100 s).
- `F13_neutral_baseline` — all-zero state, zero input; null.
- `F13_with_input` — same disturbed state with periodic `WALK` input, 2000 ticks.
- `F13_long_relax` — disturbed state, zero input, 24000 ticks (1200 s).
- `F13_long_with_input` — same with periodic `WALK` to 24000 ticks.""",
    D="""Disturbed state: `A=0.80, M=0.70, D=0.40, B=0.60, S=0.5`. Neutral baseline:
all zero. Parameter hash `19c3e762…`; contract `2f1ce0ed…`. Input arms use the
production `WALK` event at a 10-tick cadence; no parameter override is used. The
canonical horizon is `100 s`; the long horizon is `1200 s`.""",
    E="""Canonical and with-input: 2000 ticks. Long arms: 24000 ticks. Input ranges are
`10..1990` and `10..23990` every 10 ticks. Recording every 5 ticks. Decay fits use the
full zero-input trajectory; the long-relax fit is the authoritative slow-mode fit.
`D_early_rise` is the maximum early (`t ≤ 400` ticks) value minus the initial value.""",
    F="""11 runs: 3 each for canonical, neutral and with-input; 1 each for the two long
arms. All are `status=OK` with complete provenance. The three replicated arms are
byte-identical. The long arms are single runs. No persistence-across-restart claim is
made; only the in-run trajectory is measured.""",
    G=metrics_table("F13", [
        ("F13_canonical", "horizon_seconds", "canonical horizon (s)"),
        ("F13_canonical", "final_A", "canonical final A"),
        ("F13_canonical", "final_M", "canonical final M"),
        ("F13_canonical", "final_D", "canonical final D"),
        ("F13_canonical", "final_B", "canonical final B"),
        ("F13_canonical", "final_T", "canonical final T"),
        ("F13_canonical", "local_tension_decay_violations", "T monotonicity violations"),
        ("F13_canonical", "M_decay_violations", "M monotonicity violations"),
        ("F13_canonical", "D_decay_violations", "D monotonicity violations"),
        ("F13_canonical", "D_early_rise", "D early rise"),
        ("F13_long_relax", "D_recovery_half_life", "long-relax D half-life (s)"),
        ("F13_long_relax", "D_recovery_r2", "D fit r²"),
        ("F13_long_relax", "local_tension_recovery_half_life", "long-relax T half-life (s)"),
        ("F13_long_relax", "local_tension_recovery_r2", "T fit r²"),
        ("F13_long_relax", "M_recovery_half_life", "long-relax M half-life (s)"),
        ("F13_design", "canonical_horizon_over_D_half_life", "canonical horizon / D half-life"),
        ("F13_input_contrast", "residual_difference_local_tension", "T residual, canonical input contrast"),
        ("F13_long_input_contrast", "residual_difference_local_tension", "T residual, long input contrast"),
        ("F13_long_input_contrast", "residual_difference_D", "D residual, long input contrast"),
    ]),
    H="""**Tension decay (H1, partial): passed.** Local tension is monotone non-increasing
with zero violations in both the canonical and long zero-input arms. It falls from a
disturbed initial state to `0.18216` at 100 s and `0.09296` at 1200 s. Activation is
also monotone, from `0.8` to `1.39e-6` at 100 s and essentially zero at 1200 s.

**Memory and depth decay (H1, failed as pre-registered):** memory has 10 monotonicity
violations in the canonical arm and 10 in the long arm; depth has 103 violations in
both. Depth shows an early rise of `0.01397` before decaying. The activation and
memory source terms feed depth for a short interval after the disturbance, so depth
first rises and then erodes; memory shows smaller local wiggles from diffusion. These
are reproducible features of the production dynamics, not numerical noise, and they
falsify the pre-registered "monotone M and D decay without input" criterion.

**Slow-mode horizon (H3, inconclusive).** The canonical 100 s horizon is only
`0.0484` of the accepted long-relax D half-life `2064.5 s` (`r² = 0.9974`). The
canonical D fit is not identifiable (`half-life 9536 s`, `r² = 0.102`), so it must not
be quoted as a recovery time. The long-relax fits give `T` half-life `1092.5 s`
(`r² = 0.9639`), `M` `568.5 s`, `B` `1057.6 s`, and `A` `5.64 s`. The family observes
only about `0.58` of a D half-life even in the long arm; full recovery is not
demonstrated.

**Ongoing input (H2): passed.** At the canonical horizon the input arm's tension
residual is `+2.999e-3` above zero-input; at the long horizon it is `+6.783e-3`.
Memory, depth, baseline and activation residuals are all positive as well
(`+3.42e-3`, `+2.72e-2`, `+1.25e-2`, `+4.72e-3` respectively in the long arm). The
input arm is not monotone in activation, tension or depth (133, 129 and 115
violations), which is expected because the input is periodic. The correct claim is a
higher reproducible residual, not a higher equilibrium.

**Neutral baseline.** The all-zero arm remains exactly zero for every field with zero
violations, a clean null.""",
    I="""Canonical, neutral and with-input each have three byte-identical replicates. The
long arms are single runs. Replicate agreement establishes determinism; the long
half-life fits are single-trajectory estimates and are labelled as such. No
measurement from one trajectory is treated as an independent sample.""",
    J=acceptance_table("F13") + """

Criterion 2 fails on the pre-registered monotonicity requirement for M and D.
Criterion 4 is `INCONCLUSIVE` because the canonical horizon covers only `4.8 %` of the
slowest fitted half-life.""",
    K="""- The monotone-decay criterion is falsified by reproducible M/D non-monotonicity.
  This is a scientific failure of that hypothesis, not an implementation failure.
- The canonical D fit is unreliable (`r² = 0.102`); quoting its `9536 s` half-life
  would overstate the evidence. Only the long-relax fit is used.
- Even the long arm covers only `0.58` of a D half-life. Full recovery, and any
  claim about return to neutral, is not established.
- The ongoing input is periodic `WALK`, not a constant continuous source; the residual
  comparison is valid at matched horizons but not an equilibrium comparison.
- The 1×1 grid excludes spatial diffusion and boundary effects.
- No production equation or default was changed.

Classification: **SCIENTIFIC_FAILURE** for the monotone M/D hypothesis;
**INCONCLUSIVE** for the horizon. Overall family verdict:
**CONDITIONAL_RESULT**.""",
    L="""**Verdict: CONDITIONAL_RESULT / SCIENTIFIC_FAILURE.**

Tension decays monotonically and ongoing input produces a higher reproducible
residual, so the coarse recovery direction is correct. But memory and depth are not
monotone: depth rises by `0.01397` before eroding and has 103 non-monotone steps,
memory has 10. The canonical horizon covers only `4.8 %` of the long-relax D half-life
(`2064.5 s`), so the family cannot claim recovery to neutral. It supports monotone
tension/activation decay and input-elevated residuals, not monotone recovery of all
states.""",
    M_="""1. Run the disturbed state for several D half-lives (hours) and fit the full
   multi-exponential recovery.
2. Isolate the early depth rise: is it a source term, a diffusion influx, or a
   scheduler artifact?
3. Replace periodic `WALK` with a constant continuous input to compare quasi-steady
   residuals cleanly.
4. Test spatial disturbances on a multi-cell grid, not only a 1×1 cell.
5. Does a server restart preserve the residual state, or does persistence reset it?""",
)

# ===========================================================================
# F14
# ===========================================================================
write_family(
    "F14",
    A="""How sensitive are the substrate trajectories to one-factor and multi-factor changes
in production parameters, with every effective parameter set pinned by a hash?""",
    B="""- **H1.** A small parameter change produces a reproducible, directional trajectory
  change.
- **H2.** One-factor effects do not automatically compose into the multi-factor
  effect.
- **H3.** Every arm's effective parameter set is pinned by a hash, and the CLASS A
  baseline is the exact comparison point.
- **H4.** CLASS B results are never merged with CLASS A production-default evidence.""",
    C="""F14 is the only authorized CLASS B family. It has two arms:

- `F14_baseline_classA` — the production-default baseline, labelled
  `CLASS_A_BASELINE` so it cannot be mistaken for a CLASS A family result.
- `F14_v2ActivationDecay_0.018` — the single declared guarded override
  `v2ActivationDecay=0.018`.

Both arms use the same 3×3 grid, initial state, schedule, integration cadence and
replication. Only the declared parameter differs. No multi-factor arm was authorized
or declared.""",
    D="""Both arms start at `A=0.10, M=0.10, D=0.05, B=0.05, S=0.5`, fully loaded 3×3.
The baseline parameter hash is
`19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`; the CLASS B
hash is `f32423a1abb59b7299cd14e5700bcccad96bcc0e66953dbb427de71400ff4abf`.
Both share contract `2f1ce0ed…`, reference source `73af3e9f…`,
initial-state hash `9e6e9de1…` and schedule hash `33e29af6…`. The default
`v2ActivationDecay` is `0.45`; the declared experimental value is `0.018`.""",
    E="""Both arms run 600 ticks with `MINING_STONE` every 10 ticks from 10 to 300, then
`WALK` every 20 ticks from 320 to 580. Recording every 5 ticks, giving 1089 aligned
records per arm. The schedule and initial state are byte-identical by hash; only the
parameter hash differs.""",
    F="""6 runs: 3 baseline and 3 CLASS B, all `status=OK`. The baseline is explicitly
labelled `CLASS_A_BASELINE`; the experimental arm is `CLASS_B`. The run index records
the parameter hash, default hash, override string, initial hash and schedule hash for
every run. All three replicates within each arm are byte-identical. No CLASS A family
result is merged into F14, and no F14 result is used to adjust a production default.""",
    G=metrics_table("F14", [
        ("F14_baseline_classA", "A_max", "baseline max A"),
        ("F14_baseline_classA", "M_max", "baseline max M"),
        ("F14_baseline_classA", "S_final_mean", "baseline final mean S"),
        ("F14_baseline_classA", "T_final_mean", "baseline final mean T"),
        ("F14_v2ActivationDecay_0.018", "A_max", "CLASS B max A"),
        ("F14_sensitivity", "max_abs_difference_A", "max |ΔA|"),
        ("F14_sensitivity", "max_abs_difference_M", "max |ΔM|"),
        ("F14_sensitivity", "max_abs_difference_D", "max |ΔD|"),
        ("F14_sensitivity", "max_abs_difference_B", "max |ΔB|"),
        ("F14_sensitivity", "max_abs_difference_S", "max |ΔS|"),
        ("F14_sensitivity", "max_abs_difference_local_tension", "max |ΔT|"),
        ("F14_sensitivity", "aligned_records", "aligned records"),
        ("F14_sensitivity", "declared_parameter_count", "declared parameters"),
        ("F14_sensitivity", "effective_parameter_count", "effective parameters"),
        ("F14_sensitivity", "multifactor_testable", "multi-factor testable"),
    ]),
    H="""**Zero numerical effect.** Every state difference between the baseline and the
declared CLASS B arm is exactly `0.0`: all 65 numeric trajectory columns (`A`, `M`,
`D`, `B`, `S`, local tension and the rest) are identical over 1089 aligned records.
The file-level SHA-256 values differ only because the metadata columns
`experiment_id`, `class` and `parameter_hash` are embedded in every row; the numbers
themselves are bit-identical. The baseline and CLASS B arms are therefore numerically
identical, despite having different parameter hashes.

**Why the override cannot act.** `v2ActivationDecay` is a field in `ParameterSet`; it
is assigned the production default `0.45`, copied by `ParameterSet.copy()`, and read
from the configuration into the parameter object. A repository-wide search finds no
read of `v2ActivationDecay` in the production derivative path (`FieldDerivative`) or
in `SubstrateTransport`. It is stored, copied and hashed, but it is not consumed by
the equations that produce the trajectory. Setting it to `0.018` therefore changes
the parameter hash without changing the dynamics. This is a property of the production
code, not a runner defect.

**One-factor and multi-factor.** Only one factor is declared, so the experiment has
one effective factor count of zero. A one-factor sensitivity cannot be estimated, and
the interaction question ("one-factor effects do not automatically compose") cannot
be tested at all: there is no second factor and no multi-factor arm. The specification
asks for both, but Phase 4 authorized only the single declared override. This is an
experiment-design failure, not a production-default finding.

**CLASS separation.** The baseline is labelled `CLASS_A_BASELINE`, not CLASS A
family evidence. The CLASS B arm is reported separately and is not merged into any
CLASS A conclusion. No production default is changed or recommended on the basis of
this result.""",
    I="""Each arm has three byte-identical replicates. Across arms, all 65 numeric
trajectory columns are exactly equal; only the embedded metadata columns
(`experiment_id`, `class`, `parameter_hash`) differ, so the file hashes differ while
the dynamics are identical. That numerical equality is the central result, not a
determinism claim across parameter sets. Seeds are `none`. Parameter hashes are stable
within each arm and differ between arms, confirming that the override was applied to
the parameter object even though it had no dynamical effect.""",
    J=acceptance_table("F14") + """

All three criteria are `INCONCLUSIVE` with classification
`EXPERIMENT_DESIGN_FAILURE`. There is no hash drift and no unreproducible sign; the
failure is that the declared factor is dynamically inert and only one factor exists.""",
    K="""- The declared parameter is stored but not consumed by the derivative path, so the
  experiment cannot measure sensitivity. This is the primary design failure.
- Only one factor is declared; multi-factor interaction and composition cannot be
  tested.
- A zero difference does not mean the production parameter is "safe" or "irrelevant";
  it means this particular code path does not read it. It may be used elsewhere, now
  or in a future version.
- The result is CLASS B only and must never be cited as a production-default result.
- No production parameter default or equation was changed.

Classification: **EXPERIMENT_DESIGN_FAILURE**. The experiment is reproducible and its
provenance is complete; it simply cannot answer the sensitivity question it was
designed to answer.""",
    L="""**Verdict: INCONCLUSIVE / EXPERIMENT_DESIGN_FAILURE.**

The declared CLASS B override `v2ActivationDecay=0.018` has exactly zero numerical
effect over 1089 aligned records for all state fields. The parameter is stored, copied
and hashed but is not read by the production derivative path. Only one factor was
declared, so neither one-factor sensitivity nor multi-factor composition is
identifiable. The experiment is reproducible and its CLASS A/B separation is clean,
but it cannot support any sensitivity claim.""",
    M_="""1. Select parameters that are actually read by the derivative path and verify the
   read path before declaring the arm.
2. Declare at least two factors and run a full factorial or interaction design.
3. Estimate a normalized sensitivity with replication spread, not only a sign.
4. Record the parameter read-set as part of the provenance manifest.
5. Keep all future CLASS B results separate from CLASS A production-default evidence.""",
)

# ===========================================================================
# Main
# ===========================================================================
if __name__ == "__main__":
    print("reports written to", OUT)


# ===========================================================================
# Consolidated Phase 4 final scientific report (14 items)
# ===========================================================================
def build_consolidated():
    n_runs = len(RUNS)
    n_arms = RUNS.groupby(["family", "arm"]).ngroups
    n_fams = RUNS.family.nunique()
    cls_counts = RUNS["class"].value_counts().to_dict()
    det_counts = DET.determinism_status.value_counts().to_dict()
    acc_counts = ACC.verdict.value_counts().to_dict()
    vc = VERD["verdict"].value_counts().to_dict()
    prov_ok = {c: int(PROV[c].sum()) for c in
               ["contract_ok", "hashes_present", "classB_has_override", "classA_no_override"]}

    vrows = ["| Family | Verdict | Failure classification | Basis |",
             "|---|---|---|---|"]
    for fam in [f"F{i:02d}" for i in range(1, 15)]:
        r = VERD.loc[fam]
        cls = "" if pd.isna(r.classification) else str(r.classification)
        vrows.append(f"| `{fam}` | **{r.verdict}** | {cls or '—'} | {r.summary} |")
    verdict_table = "\n".join(vrows)

    return f"""# Phase 4 Final Scientific Report

**Scope:** headless production-reference validation of the Unified Tension Dynamics
(UTD) substrate model, families F01–F14.

**Authorization:** Phase 4 authorizes CLASS A families F01–F13 (production equations,
production defaults, canonical execution semantics) and CLASS B family F14 (explicitly
declared parameter variation only). CLASS C exploratory, CLASS D runtime-dependent,
production equation/default changes, and prediction-forcing changes are not authorized
and are not claimed here. CLASS A and CLASS B evidence is kept strictly separate in
every section below.

**Date:** 2026-11-14. **Baseline manifest SHA-256:**
`4b3e5be4085d8c827df968517787416d08e38a6ddd2c37f603b271690ac2b2a8`.

---

## Consolidated item 1 — Authorization, scope and class separation

Phase 4 was executed only within the authorized envelope.

- **CLASS A (F01–F13).** All {n_runs - cls_counts.get('CLASS_B',0) - cls_counts.get('CLASS_A_BASELINE',0)} CLASS A runs use the production derivative, production transport, production
  aggregation and production defaults. No parameter overrides are recorded for any
  CLASS A run (`classA_no_override = {prov_ok['classA_no_override']}/{n_runs}` in the
  provenance table; the three `CLASS_A_BASELINE` rows belong to F14 and carry no
  override either).
- **CLASS B (F14).** The only CLASS B arm declares a single override,
  `v2ActivationDecay=0.018`. It records its parameter hash, default hash, override
  string, unchanged-parameter set, initial-state hash and schedule hash.
- **CLASS C / CLASS D.** No exploratory or runtime-dependent experiment was run. Live
  Minecraft, Fabric, world save/load, block mutation, path wear and in-game region
  diagnostics are not claimed and remain **BLOCKED/CLASS D**.

The two evidence classes are never merged. F14 never appears as a production-default
result, and no CLASS A family cites the F14 override.

## Consolidated item 2 — Baseline freeze and provenance integrity

The immutable baseline was frozen before any F01–F14 run and remains read-only.
It records all 13 mandatory items: git revision and porcelain status, `build.gradle`
hash, production contract hash, 30 production source hashes and verification,
reference source and tree hashes, parameter snapshot and default parameter hash,
framework versions, F01–F14 specification hashes, Phase 1/2 golden hashes, Phase 3
fixture and report hashes, and runtime/runner environments.

- Baseline manifest verifies **19/19** files when checked from inside `baseline/`.
- Production contract: `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725`
  (**30/30** sources match).
- Reference source: `73af3e9f596ea296347ae284d400759181759ed8e586e26be2d2f216a4907227`.
- Default parameter hash:
  `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97`.
- Root `build.gradle` SHA-256:
  `f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50` (unchanged).
- Phase 3 was rechecked into `phase4/manifests/phase3_recheck/` without modifying any
  Phase 3 artifact: region 13 fixtures/441 comparisons, path 16/631, persistence
  12/97, actuator 4/71, event 10/311, framework 14/179 — all zero failures.

Every run carries contract hash, reference source hash, parameter hash, initial-state
hash, schedule hash and output hashes. Provenance checks pass for all {n_runs}/{n_runs}
runs: `contract_ok={prov_ok['contract_ok']}`, `hashes_present={prov_ok['hashes_present']}`,
`classB_has_override={prov_ok['classB_has_override']}`,
`classA_no_override={prov_ok['classA_no_override']}`.

**Documented provenance caveat:** F09 and F10 are deterministic fixture suites whose
fixture directory defines both the initial state and the schedule. They record a single
fixture-directory SHA-256 in place of separate initial-state and schedule hashes. This
is a substitution, not a hidden gap, and is stated in both family reports. F10 also
required a temporary symlinked repository root because the Phase 3 harness hard-codes
a `threshold_matrix.csv` path; the workaround is recorded as `execution.note` and
modified no Phase 3 artifact.

## Consolidated item 3 — Execution inventory and run integrity

- **{n_runs} runs**, **{n_arms} arm groups**, **{n_fams} families**, **0 failures**,
  **{n_runs} unique run IDs**. Every run is `status=OK`.
- Class split: {cls_counts.get('CLASS_A',0)} CLASS A, {cls_counts.get('CLASS_A_BASELINE',0)}
  labelled CLASS A baseline (F14), {cls_counts.get('CLASS_B',0)} CLASS B.
- Each run preserves config, initial state, schedule, parameter snapshot, contract
  hash, reference source hash, runtime info, raw trajectory, analysis, output hashes
  and verification results in its own uniquely named directory. No run was overwritten.
- `manifests/run_index.csv` is the machine-readable registry; `analysis/metrics_all.csv`
  holds all {len(M)} metric rows; `analysis/acceptance.csv` holds {len(ACC)} acceptance
  rows; `analysis/family_verdicts.csv` holds the 14 family verdicts.

## Consolidated item 4 — Replication and determinism

Replication followed each family's frozen specification, with at least one full repeat
for deterministic byte comparison.

- {det_counts.get('BYTE_IDENTICAL',0)} of {n_arms} arm groups are **BYTE_IDENTICAL**
  across their replicates.
- {det_counts.get('SINGLE_RUN',0)} arm groups are **SINGLE_RUN** (one replicate only)
  and therefore have no replicate comparison; they are labelled as such and are never
  presented as independent evidence of determinism.
- Seeds are `none`: the reference model is deterministic, so replicate agreement is a
  determinism property, not independent sampling.
- No measurement from one trajectory is treated as an independent replicate anywhere
  in the analysis.

## Consolidated item 5 — Per-family verdict matrix

{verdict_table}

**Totals:** {vc.get('PASS',0)} PASS / {vc.get('CONDITIONAL_RESULT',0)} CONDITIONAL_RESULT / {vc.get('INCONCLUSIVE',0)} INCONCLUSIVE at family level; at
criterion level {acc_counts.get('PASS',0)} PASS, {acc_counts.get('FAIL',0)} FAIL,
{acc_counts.get('INCONCLUSIVE',0)} INCONCLUSIVE, {acc_counts.get('NOT_TESTED',0)}
NOT_TESTED (of {len(ACC)} criteria).

## Consolidated item 6 — CLASS A: resistance (F01) and activation (F02)

**F01 — CONDITIONAL / INCONCLUSIVE.** The `S` ledger closes to `2.22e-16`. Above-threshold
impulse damage is confirmed: the smallest loss-bearing impulse is `0.06117`, just above
the `0.060` threshold, and no at-or-below-threshold event caused loss. Clustered mining
loses `1.8293` versus `0.5050` for the same ten events spread out (difference `1.3242`).
Passive recentering matches the production rate `1.157407e-05`/step to `1.16e-5`
relative error (half-life `14971.8 s`). **Unvalidated:** the `S` build branch, because
the production 120 s stability gate is never reached (canonical timer peaks at
`2.5 s`); and recovery to neutral, because the 600-tick horizon is `0.0020` of the
recenter half-life.

**F02 — PASS.** Activation peaks order monotonically with impulse magnitude
(`0.04979` stone < `0.05315` diamond < `0.05819` ancient). The clamp holds: an impulse
of `10.0` only reaches `0.78262`, while `100.0` hits exactly `4.0` with zero breaches —
so the `10.0` arm is a negative control, not a clamp test. Decay is monotone with
half-life `10.37 s` (`r² = 0.9993`). A persisted unloaded cell stays at `A = 0.0`
while loaded neighbours receive activation.

## Consolidated item 7 — CLASS A: memory (F03) and depth (F04)

**F03 — PASS.** First memory appears at timer `10.25 s`, matching the production `10 s`
gate; a single pulse produces no memory. Memory diffuses to neighbours in the correct
order (centre `0.13755`, cardinal `0.02356`, diagonal `0.01428`). Decay is monotone
with half-life `451.0 s` (`r² = 1.0000`, clean initial-memory fit) and `277.1 s` in the
long window, both far slower than activation (ratio `43.49`). The intensity-dependence
clause of H4 is not tested.

**F04 — CONDITIONAL / SCIENTIFIC_FAILURE.** Depth is bounded (never above `3.0`, never
at the `4.0` clamp) and erodes monotonically with half-life `1444 s`
(`r² = 1.0000`). But sustained exposure from `D=0` produces a reproducible overshoot:
peak `0.008608`, steady `0.005639`, overshoot `0.002969`, with 217 non-monotone steps
out of 1200. The pre-registered monotone-growth criterion therefore fails. The `D=1.9`
saturation arm collapses to `0.00564` rather than filling toward the production
maximum, so saturation is neither demonstrated nor reachable in this input regime.
Depth diffusion was not isolated; the observed spatial spread is confounded with the
mining footprint.

## Consolidated item 8 — CLASS A: baseline/regional (F05) and transport (F06)

**F05 — CONDITIONAL / INCONCLUSIVE.** The regional target consumes persistent `M`/`D`/
fragility only: a B-only `+0.5` centre perturbation produces `regional_target = 0.0`
everywhere while `B` merely decays locally (`0.60 → 0.0802` at centre). The correct
regional test (persistent `M=0.5`, `D=0.3` centre) raises `B` by `+0.20561` at the
centre, `+0.005515` at a cardinal neighbour and `+1.09e-6` at the corner
(`corner/adjacent = 1.97e-4`). **Unvalidated:** boundary attenuation, because every arm
loads the full 5×5 grid.

**F06 — PASS.** Transport is down-gradient (source `x=2` receives `−0.011714`, adjacent
`+0.008743`, ends `+0.000497`), exactly mirror-symmetric (`0.0` difference), and
stronger on the steeper side (`+0.011376` vs `+0.004084`). The three-way boundary
comparison is decisive: cell-3 step-1 activation is `0.243745` (end absent),
`0.217174` (persisted zero state) and `0.222745` (persisted unloaded `A=0.2`), so
unloaded cells are never treated as zero state. The regional target also shifts across
these conditions, which is coupling, not transport creation.

## Consolidated item 9 — CLASS A: aspects (F07) and tension (F08)

**F07 — PASS.** Exactly four sourced channels move: industrial `0.76236`, entropic
`0.090909`, arcane `0.038462`, biological `0.047619`; thermal and hydrological are
exactly `0`. The no-aspect arm shows industrial `0.74752` from `MINING_STONE` alone
(event-derived EXTRACTIVE, not cross-aspect leakage). Modal-disabled is identically
zero. Exposure lags intensity by 20 ticks (`1.0 s`), and the industrial filter decays
monotonically after the last input. The production filter time constants are not
numerically recovered.

**F08 — PASS.** Local tension matches the production weighted formula to `9.71e-17`,
the global mean matches the loaded-cell mean to `8.33e-17`, local `T` stays in
`[0,1]` with zero out-of-range records, and the loaded set never changes. A single
hotspot raises the mean with the expected dilution (`hotspot/mean = 1.204`); the
loaded-count proportionality was not swept.

## Consolidated item 10 — CLASS A: region lifecycle (F09) and path decisions (F10)

**F09 — PASS (headless aggregation only).** Production and independent reference region
aggregation agree on **441/441** compared fields across 13 lifecycle fixtures and 21
refreshes with maximum absolute difference `0.0`. Formation is 4-connected (diagonal
cells stay separate), merge/split/disappearance/reformation transitions match, and
inheritance is overlap-based. Only `DORMANT` and `FRACTURED` states are exercised.
Minecraft region diagnostics, player feedback and world behaviour remain CLASS D.

**F10 — PASS (decision layer only).** Production and reference decision layers agree on
**631/631** comparisons — 583 fixture fields from 16 path fixtures plus 48 threshold
cases, max absolute difference `0.0`. Eligibility follows the production thresholds,
`CREATE_ROAD` respects activation and persistence gates, direction is cardinal and
follows the strongest corridor, and cooldowns/existing paths suppress repeated
mutation. Actual block mutation, path wear and live placement remain **BLOCKED/CLASS D**
and are not claimed.

## Consolidated item 11 — Stability and recovery (F11, F12, F13)

**F11 — CONDITIONAL / INCONCLUSIVE.** Zero-input change norms fall monotonically
(`1.749e-2 → 2.308e-4` in 100 s; `5.30e-5` after 1200 s, fitted half-life `406.6 s`),
and a uniform `+1e-4` activation perturbation decays to `1.27e-8`. But no fixed point
is reached within either horizon, and the sustained arm is a bounded forced response
(final norm `5.47e-3` canonical, `8.30e-3` long, with ~25 % non-monotone steps) that is
neither a settled point nor a classified limit cycle.

**F12 — INCONCLUSIVE.** A large reproducible ramp loop exists (`S` separation `0.5`,
tension `0.05694`, depth `0.01430`), but it collapses at the matched final condition:
residual fractions are `A = 1.77e-34`, `M = 0.0367`, `D = 0.3241`, `S = 0.00117`,
`T = 0.02485`. Depth separation decreases monotonically but is still `32 %` of the
ramp value after 1195 s. The 4.5 s dwell is `0.00218` of the `2064.5 s` D half-life, so
the level curves are transient, not equilibrium branches. The alt-init pair converges,
favouring transient/path dependence over true multiple equilibria; true bistability,
transient hysteresis and a slow numerical transient cannot be separated at this
dwell/horizon.

**F13 — CONDITIONAL / SCIENTIFIC_FAILURE.** Tension decays monotonically with zero
violations, and ongoing input produces a higher reproducible residual (`+3.0e-3`
canonical, `+6.78e-3` long tension; all fields positive). But memory has 10 and depth
103 monotonicity violations without input; depth rises by `0.01397` before eroding.
The canonical 100 s horizon is only `0.0484` of the accepted D half-life `2064.5 s`
(`r² = 0.9974`); even the long arm covers only `0.58` of a half-life, so recovery to
neutral is not demonstrated.

## Consolidated item 12 — CLASS B: F14 parameter sensitivity

**F14 — INCONCLUSIVE / EXPERIMENT_DESIGN_FAILURE (CLASS B only).** The single declared
override `v2ActivationDecay=0.018` has exactly **zero** numerical effect: all 65
numeric trajectory columns are identical over 1089 aligned records; the trajectory
files differ only in the embedded metadata columns `experiment_id`, `class` and
`parameter_hash`. `v2ActivationDecay` is stored, copied and hashed by `ParameterSet`
but is not read by `FieldDerivation`/`SubstrateTransport`, so the override changes the
parameter hash without changing the dynamics. Only one factor was declared, so neither
one-factor sensitivity nor multi-factor composition is identifiable. This is a design
failure of the experiment, **not** evidence that the parameter is irrelevant in
production or in future code. CLASS B results are not merged with CLASS A evidence.

## Consolidated item 13 — Acceptance and failure-classification synthesis

Of {len(ACC)} pre-registered criteria: **{acc_counts.get('PASS',0)} PASS**,
**{acc_counts.get('FAIL',0)} FAIL**, **{acc_counts.get('INCONCLUSIVE',0)} INCONCLUSIVE**,
**{acc_counts.get('NOT_TESTED',0)} NOT_TESTED**.

Classified failures and shortfalls:

- **SCIENTIFIC_FAILURE (2):** F04 monotone depth growth under continuous exposure;
  F13 monotone M/D decay without input. Both are reproducible production-dynamics
  results, not numerical or implementation defects.
- **EXPERIMENT_DESIGN_FAILURE (1 family, 3 criteria):** F14 — declared parameter is
  dynamically inert and only one factor exists.
- **INCONCLUSIVE (family/criteria):** F01 build branch unreachable; F05 boundary
  untested; F11 no fixed point / no limit-cycle discrimination; F12 unresolved slow
  depth transient and undersized dwell; F13 horizon too short; F04 saturation
  unresolved.
- **CONDITIONAL_RESULT:** F01, F04, F05, F11, F13 — some criteria pass, others are
  untested or inconclusive.
- **No NUMERICAL_FAILURE, IMPLEMENTATION_FAILURE or PROVENANCE_FAILURE was found.**
  The ledger residuals, identity residuals and replication checks are all at machine
  precision, and every provenance check passes.
- **CLASS D exclusions** (F09 world diagnostics, F10 block mutation/path wear) are
  recorded as excluded, not failed.

## Consolidated item 14 — Limitations, blocked items and completion declaration

**Limitations.**

1. All experiments are headless. No Minecraft world, Fabric runtime, save file, block
   mutation, path wear, player feedback or in-game diagnostic is tested. Real
   save-file I/O remains unverified; only the NBT codec is verified.
2. CLASS A uses production defaults only; no parameter sensitivity, threshold search
   or default change is authorized. F14 is the sole single-factor CLASS B arm and is
   dynamically inert.
3. Several mechanisms are reachable only outside the canonical horizons: the F01 gate,
   F11 fixed points and F13 full recovery all need hours, not the specified 100 s
   horizons. Horizon extensions (F01/F03/F11/F12/F13) are documented and do not change
   parameters.
4. F04 growth/saturation and F13 M/D monotonicity are genuine falsifications of the
   pre-registered hypotheses for the tested schedules. They were not rescued by
   changing equations or defaults.
5. F05 boundary attenuation, F07 filter time constants and F08 loaded-count
   proportionality are not measured.
6. F09/F10 use fixture-level hashes; F10 used a temporary symlinked root for a
   hard-coded Phase 3 path.
7. The 5×5 and 3×3 grids are small; spatial scaling, 2-D diagonals and chunk-load
   transitions are outside scope.

**Preservation.** The working tree retains its 251 porcelain entries and all user
deletions/modifications, untracked `ActionBarQueue.java`, historical simulators and
reports, and Phase 1–3 fixtures/outputs. No `git reset`, `clean`, `checkout`, `restore`
or `stash` was used, no history was rewritten, and `git add -A` was not used. No
production source, equation or default was modified; the only tracked change is the
pre-existing root `build.gradle` state recorded in the baseline. All Phase 4 outputs
live under `simulation_lab/reference/phase4/`.

**Completion declaration.** Phase 4 is complete within its authorized envelope: the
baseline remains valid and read-only; F01–F13 and F14 are executed, analysed and
reported; provenance, replication, determinism, acceptance and failure classification
are complete; all 15 reports exist; no production change occurred; CLASS A and CLASS B
remain separate; preservation is verified; and CLASS D claims are excluded. The
scientific result is a **partial validation**: the arithmetic, identity, determinism
and aggregation layers are validated to machine precision, while several dynamical
hypotheses are falsified (F04, F13), unresolved (F11, F12), or unreachable under the
canonical conditions (F01, F05). Source implementation, production parity, determinism
and fixture success are distinct from, and do not substitute for, these scientific
findings.
"""


(OUT / "PHASE_4_FINAL_SCIENTIFIC_REPORT.md").write_text(build_consolidated(), encoding="utf-8")
print("wrote PHASE_4_FINAL_SCIENTIFIC_REPORT")
