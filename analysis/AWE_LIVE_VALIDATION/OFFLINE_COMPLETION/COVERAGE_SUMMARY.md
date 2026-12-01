# Offline Completion Coverage Summary (G-01..G-14)

**Generated:** 2026-11-30 (UTC)
**Phase:** Offline completion, integration closure and scientific verification (WP1–WP7)
**Rule:** no simulation equation, coefficient, threshold, rate or acceptance criterion was changed.
**Minecraft:** not launched.

## Gap status

| Gap | Type | Implementation / evidence | Verdict |
|---|---|---|---|
| G-01 | Implementation / semantic decision | Bounded untyped ecological disturbance in `RegionEcologyManager`, wired from `UTDIntegrationActuation`; 4 tests | **FIXED_AND_TESTED** |
| G-02 | Harness / observability | `couplingDiagnostics`, `/utdserver coupling`, chunkinfo coupling lines | **FIXED_BUT_NOT_FULLY_VERIFIED** (live world required) |
| G-03 | Implementation / spec mismatch | Block-entity provider, plain-block component, GM/GD/GS fields; codec/tooltip/registration tests | **FIXED_AND_TESTED**; plain-terrain rendering **RUNTIME_ONLY** |
| G-04 | Harness / instrumentation | `SchedulerTelemetry` in `field_summary`; `TickBudget` caps/scheduled ticks | **FIXED_BUT_NOT_FULLY_VERIFIED** (live sample required) |
| G-05 | Evidence tooling | `AWE_LIVE_MANIFEST.sha256` generated and independently verified | **FIXED_AND_TESTED** |
| G-06 | Evidence tooling | Five item-level coverage matrices | **FIXED_AND_TESTED** |
| G-07 | Instrumentation | Shutdown export resilience rechecked | **FIXED_AND_TESTED** |
| G-08 | Instrumentation | Null-server cover-sheet guard rechecked | **FIXED_AND_TESTED** |
| G-09 | Instrumentation | Campaign identity telemetry rechecked | **FIXED_AND_TESTED** |
| G-10 | Evidence tooling | Offline evaluator/audit rechecked | **FIXED_AND_TESTED** |
| G-11 | Runtime / harness diagnosis | `S3B_FINAL_GATE_CLEARANCE/` remains invalid; diagnosis needs a live run | **RUNTIME_ONLY** |
| G-12 | Evidence tooling | `PROVENANCE_TABLE.md` records all companion and Baritone hashes | **FIXED_AND_TESTED** |
| G-13 | Design / acceptance interpretation | No artificial-edge observation or owner interpretation yet | **REMAINS_UNRESOLVED** |
| G-14 | Runtime coverage | Four S5-D configurations still need separate server starts | **RUNTIME_ONLY** |

Counts: **9 FIXED_AND_TESTED**, **2 FIXED_BUT_NOT_FULLY_VERIFIED**, **1 REMAINS_UNRESOLVED**,
**2 RUNTIME_ONLY**, **0 NO_LONGER_APPLICABLE**.

## Item-level matrices (G-06)

- `ACTUATOR_COVERAGE_MATRIX.md`
- `STATE_PROVIDER_COVERAGE_MATRIX.md`
- `EVENT_PROVIDER_COVERAGE_MATRIX.md`
- `ACTUATION_REJECTION_COVERAGE_MATRIX.md`
- `MOB_BAND_COVERAGE_MATRIX.md`

## Scientific results

1. **WP3-A:** EXTRACTIVE and COMBATIVE `OPERATIVE`; ARCANE and BIOLOGICAL `INTERPRETIVE_ONLY`;
   THERMAL and HYDROLOGICAL `UNUSED`. Equal total exposure with different distributions changes
   gameplay outcomes.
2. **WP3-B:** modal decay is applied per 0.25 s step with no `dt`; measured time is
   `0.25 × ln2/λ` (~75 % shorter than continuous). Euler error ≤ 0.223 %. Reported, not changed.
3. **WP3-C:** purpose and responsibility documented per aspect; no gameplay role invented.
4. **WP4:** AWE-3 M/D coupling is measurable and grows with maturity; high maturity changes the
   active-threshold class (0.063 → 0.176).
5. **WP5:** low/developing `INDEPENDENT_CONTRIBUTION_SUPPORTED`; high `INSUFFICIENT_EVIDENCE`
   because matched-total D saturates at 2.0. S is not enabled by default.
6. **WP6:** ancient rule verified as `maturity > 2.25 && age > 3200`, strict both sides; M/D ignored.
7. **WP7:** consistency findings recorded: dead/duplicated 0.35, unreachable GROWING clause,
   ambiguous decay units, shared `ANCIENT` label, `core`↔`ecology` cycle, `getMeanDepth()` doc error.

## Build and test

| Task | Result |
|---|---|
| `./gradlew test` | **PASSED** — 1,514 tests, 0 failures, 0 errors, 0 skipped, exit 0 |
| `./gradlew runOfflineVerification` | **PASSED** — 7 CSVs, exit 0 |
| `./gradlew build -x test` | **PASSED** — JAR and sources JAR, exit 0 |
| `sha256sum -c AWE_LIVE_MANIFEST.sha256` | **PASSED** — every file verified, exit 0 |
| Minecraft launch | **NOT RUN** (offline phase) |
| Model/criteria changes | **NONE** |

## Remaining live work

1. **S3-B full gate** — fresh disposable world, forestry-only severity, independent control,
   2,000-tick bound, persistence check.
2. **G-11** — diagnose `Regions=0` and mining timeouts live.
3. **G-13** — demonstrate ecological irregularity or obtain an owner acceptance of chunk-granular
   boundaries.
4. **G-14** — start UTD alone, UTD+Jade, UTD+JustQuests, UTD+Scriptor.
5. **All S3-C…S6 runtime criteria**, including S5-A/B/C/E/F/G/H and S6-A/B/C/D.
6. **Owner decisions** — modal decay units, S default, OD-01 MSPT threshold.

See `REMAINING_LIVE_CAMPAIGN_WORK.md` and `RESUME_HERE.md`. No Minecraft launch is authorized by
this document.
