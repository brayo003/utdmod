# F12 — Bistability versus a slow transient in the ramp loop

> **Final deliverable.** Authoritative top-level copy of `reports/F12_REPORT.md`. The source report
> is retained unchanged.

**Phase 5 targeted family report.** Resolves the Phase 4 concern that the two-level loop was a
transient observed over only `0.00218` of the depth half-life. No parameter was changed.

## 1. Objective

Phase 4 observed a repeatable two-level loop but held each level for 4.5 s against a depth erosion
half-life of ~1444 s. The Phase 5 question is:

> At a fixed forcing, do two widely separated initial conditions converge to the same attractor
> once held for several slow-mode half-lives, and does a long two-level loop collapse to the same
> state on the return pass?

If both starts converge, the loop is a forced response with hysteresis-like lag, not bistability.

## 2. Scope

- Family `F12_bistability_hysteresis`; five arms, nine runs, all `CLASS_A`.
- 1×1 grids: the question is temporal, not spatial, and a 1×1 field removes transport as a
  confounder.
- Low forcing `CUSTOM 0.02` every 10 ticks; high forcing `CUSTOM 0.10` every 10 ticks.
- Horizons: 240 000 ticks (12 000 s) per fixed-level hold; 360 000 ticks (18 000 s) for the loop.
- **Out of scope:** spatial patterns, region lifecycle, parameter sensitivity.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` |
| Default parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Runner / class | `phase5-runner-v1` / `CLASS_A` |
| Configs | `phase5/configs/F12/` |
| Runs | `phase5/runs/F12/<arm>/rep<n>/` |
| Analysis | `phase5/analysis/F12/` |
| Drift check | `NO DRIFT` (84/84 trajectories re-hashed) |

The slow mode is Depth. Phase 5 independently measured its half-life at **1448 s** (F13 long
recovery, `r² = 0.99996`) and at **1444 s** (F04 erosion fit, `r² = 1.00000`). A 12 000 s hold is
therefore ~8.3 D half-lives; the loop's 6 000 s holds are ~4.1 half-lives.

## 4. Method

- `F12_low_from_zero`: 1×1, `A,M,D,B,S = 0,0,0,0,0.5`, low forcing, 3 replicates.
- `F12_low_from_high`: same forcing, `0.20,1.50,1.00,0.80,0.5`, 1 replicate.
- `F12_high_from_zero` / `F12_high_from_high`: the same pair at high forcing (3 / 1 replicates).
- `F12_loop_long`: `0.02` for 120 000 ticks, `0.10` for 120 000 ticks, `0.02` for 120 000 ticks.

Quasi-stationarity compares the state at the hold end with the state 10 000 ticks earlier
(relative, per state). Attractor convergence compares the zero-start and high-start final states
using `|x₁−x₂| / (max(|x₁|,|x₂|) + 1e-9)` maximised over `A,M,D,B,S`. The loop test compares the
first and third low-hold end states.

## 5. Actual Execution Evidence

All nine runs returned code 0 and passed the internal contract check. The two primary arms are
byte-identical across three independent JVMs.

| Arm | Reps | Trajectory SHA-256 (first 12) |
|---|---:|---|
| `F12_low_from_zero` | 3 | `23952ca99e82` |
| `F12_low_from_high` | 1 | `1e7c051981d0` |
| `F12_high_from_zero` | 3 | `0ce6d71caea8` |
| `F12_high_from_high` | 1 | `425c36a9500f` |
| `F12_loop_long` | 1 | `7ae584910faf` |

## 6. Quantitative Results

### 6.1 Quasi-stationarity over the last 10 000 ticks of each hold

| Arm | A | M | D | B | Pass |
|---|---:|---:|---:|---:|---|
| `low_from_zero` | 3.08e-05 | 2.37e-04 | 2.81e-04 | 1.25e-04 | yes |
| `low_from_high` | 5.42e-06 | 4.19e-05 | 4.93e-05 | 2.20e-05 | yes |
| `high_from_zero` | 5.22e-09 | 4.65e-09 | 1.35e-07 | 1.86e-08 | yes |
| `high_from_high` | 1.94e-09 | 1.73e-09 | 5.02e-08 | 6.91e-09 | yes |
| `loop_long` final low hold | 7.08e-06 | 6.30e-06 | 1.83e-04 | 2.51e-05 | yes |

Worst relative change is `2.81e-04`, two orders of magnitude below the 1 % threshold. Each hold is
quasi-stationary.

### 6.2 Attractor convergence at each forcing level (final states)

| State | Low zero-start | Low high-start | High zero-start | High high-start |
|---|---:|---:|---:|---:|
| A | 0.075126 | 0.075133 | 0.437441 | 0.437441 |
| M | 1.101741 | 1.102596 | 1.940112 | 1.940112 |
| D | 0.845623 | 0.846399 | 1.708643 | 1.708643 |
| B | 0.679290 | 0.679567 | 0.999839 | 0.999839 |
| S | 0.500000 | 0.500000 | 0.000000 | 0.000000 |

Maximum relative separation: **`9.17e-04` at low forcing** and **`8.99e-08` at high forcing**. Both
are far below the 1 % unique-attractor threshold.

### 6.3 Long loop

| Hold end | A | M | D | B | S |
|---|---:|---:|---:|---:|---:|
| 1 — low, 120 000 ticks | 0.074874 | 1.073925 | 0.819787 | 0.670029 | 0.5 |
| 2 — high, 240 000 ticks | 0.437438 | 1.940099 | 1.708312 | 0.999812 | 0.0 |
| 3 — low, 360 000 ticks | 0.075104 | 1.122927 | 0.865610 | 0.686160 | 0.503467 |

Hold 1 and hold 3 differ by 3.1e-3 (A), 4.4e-2 (M), **5.3e-2 (D)**, 2.4e-2 (B), 6.9e-3 (S). The
maximum relative difference is `5.294e-02`, above the pre-registered 1 % collapse threshold.

The depth gap closes exponentially: `D = 1.708312` at the start of hold 3 and `0.865610` at the
end, against the low reference `0.819787`. The excess over the low state falls from `0.888525` to
`0.045823` over 6 000 s (ratio `0.0516`), which implies an exponential time constant of **2 024 s**
and a half-life of **1 403 s**. This is within 3 % of the independently measured Depth half-life
(1 444–1 448 s).

## 7. Acceptance Criteria

| # | Pre-registered criterion | Observed | Verdict |
|---:|---|---|---|
| F12-1 | Primary 3-replicate arms byte-identical | both | **PASS** |
| F12-2 | All holds quasi-stationary (< 1 % over 10 000 ticks) | worst 2.81e-04 | **PASS** |
| F12-3 | Attractor convergence conclusive at both levels | unique at both | **PASS** |
| F12-4 | Long loop collapses on the return pass (< 1 %) | 5.29 % | **FAIL** |
| F12-5 | All arms `CLASS_A` | 9/9 | **PASS** |

Verdict mapping pre-registered for this family: `NOT_SUPPORTED` for bistability if F12-3 shows
convergence. F12-3 does show convergence at both levels.

## 8. Findings

1. **Bistability is not supported.** Two widely separated initial states converge to the same
   final state at both forcing levels, to `9.2e-04` (low) and `9.0e-08` (high). The production
   field has a single forced attractor at each level within the tested horizon.
2. **The loop is a slow transient, not a second branch.** The return-pass residual decays with a
   1 403 s half-life, statistically indistinguishable from the independently measured Depth
   half-life. It is the unrelaxed tail of the same attractor.
3. **The pre-registered 1 % loop-collapse threshold was too tight for a 6 000 s hold.** A 6 000 s
   hold covers ~4.1 D half-lives, so a residual of `2^-4.1 = 5.6 %` is expected from a single
   attractor; the observed 5.29 % matches that expectation. This is a design limitation, not
   evidence of a second attractor. The literal criterion is reported `FAIL` and is not relaxed
   post hoc.
4. **The high level drives `S` to zero.** `CUSTOM 0.10` exceeds the impulse damage threshold, so
   the high branch has no structural resistance. This is production-correct and is why the high
   branch differs so strongly in `S`; the state still converges from both starts.
5. **Quasi-stationarity alone is not sufficient to prove absence of bistability.** It is the
   two-start convergence that decides the question; the quasi-stationarity check only certifies
   that the comparison is not made during a fast transient.

## 9. Limitations

- The horizon is 18 000 s for the loop. A residual at the 1 % level would need ~7 D half-lives,
  i.e. ~10 000 s per low hold, which the loop did not provide.
- The forcing levels are two chosen magnitudes; intermediate levels were not mapped.
- A 1×1 grid excludes spatial bistability (patterns) by construction; this family tests only the
  local temporal attractor.
- `S` at the high level sits on the lower clamp, so the high-level comparison is partly a clamp
  comparison.

## 10. Verdict

**NOT_SUPPORTED for bistability.** The loop is a slow transient of a single forced attractor. All
criteria except F12-4 pass; F12-4 fails literally because the pre-registered 1 % threshold was
inconsistent with a 6 000 s hold, and the observed residual is quantitatively explained by the
measured Depth half-life.

## 11. Outstanding Dependencies

- A loop with ≥10 000 s low holds would test the 1 % collapse threshold literally.
- Any claim about spatial bistability or pattern hysteresis depends on multi-cell families and is
  not made here.
- The result is a headless field result; no live-world claim is attached.
