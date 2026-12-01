# S3-B — Final Verdict (Corrected Build, RERUN4)

**Date:** 2026-11-27
**Build:** `utdmod-1.4.0-road-ecology.jar` SHA-256
`d952a9c564593214142bae57dde4a001c46aa624ff51d2558acac714ae2aa50f`
**Run:** `S3B_RERUN4/` — dedicated server on `world_s3b_r4` (preserved uniformly
degraded baseline), 39,030 ticks, graceful shutdown.
**Verdict vocabulary:** PASS / FAIL / INCONCLUSIVE / BLOCKED / NOT OBSERVED
(campaign v2 Phase 10). Historical verdicts are preserved unchanged.

---

## 1. Core S3-B verdict

**The uniform-degradation recovery defect is CONFIRMED FIXED.**
**The full S3-B gate is NOT CLEARED**, because acceptance item 5 is 168 ticks
outside its literal 2,000-tick bound and item 7 is not independently verifiable
in this preserved-state rerun.

This is not a contradiction: the authorized semantic defect (a uniformly
degraded area has no endogenous recovery route) is resolved and physically
demonstrated; the campaign's full gate additionally requires a fresh
disturbance→recovery sequence with an independent control, which RERUN4 did not
perform.

## 2. Criterion-by-criterion matrix

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | `COARSE_DIRT` appears where `GRASS_BLOCK` was exposed by forestry | **PASS** (inherited) | Preserved baseline `-20,-13`: 64 coarse; original S3-B censuses |
| 2 | `GRAVEL` does not appear as the forestry treatment | **PASS** | Target `-20,-13`: 0 gravel baseline and late; only `-22,-13` has gravel, pre-existing (10→9) |
| 3 | `DEAD_BUSH` appears at `STRAINED`-or-worse, not `HEALTHY` | **PASS** (inherited) | Original censuses; RERUN4 placed 0 dead bushes (`visual_dead_bush=0`) during recovery |
| 4 | Surface treatment is irregular, not a uniform rectangle | **PASS** (inherited) | Original 64/21/11 coarse pattern; no rectangular new exposure |
| 5 | Recovery begins within 2,000 ticks after disturbance stops | **FAIL (marginal)** | First verified ground restoration at session tick **2,168** (gt 985,087); eligibility from tick 64; no in-session disturbance stop, boot-onset proxy used |
| 6 | Recovery is visibly staged: ground restoration precedes cover | **PASS (aggregate)** | First ground gt 985,087 < first cover gt 986,174; 2,138 ground columns vs 129 covered; caveat: 15/129 cover-first column exceptions (coarse dirt is plantable) |
| 7 | Adjacent untreated control remains unchanged | **NOT VERIFIED** | `-24,-12` is a region-1 member, not independent; covers 6→18, no coarse increase |
| 8 | Recovery operates without spatial contrast with a healthy neighbour | **PASS** | 2,162 accepted `coarse_dirt→grass_block` mutations across 2,138 columns / 54 chunks, deep interior; `visual_exposed=0` |
| 9 | Actual saved-world block changes corroborate telemetry | **PASS** (with timing note) | Late census gt 1,012,727 corroborates; all dimensions saved at gt 1,021,949; telemetry continues after census |
| 10 | No unintended healthy-area degradation or unrelated actuator behaviour | **PASS** | `visual_exposed=0`, `visual_scars=0`; no coarse increase in control |

**Core S3-B (items 1–10): NOT PASSED (strict)** — item 5 marginal fail, item 7
not verified. **Correction objective (item 8 + item 6): PASS.**

## 3. What changed relative to the failed RERUN3

| Measure | RERUN3 (failed) | RERUN4 (corrected) |
|---|---:|---:|
| `visual_restored` | 0 | **1,978** |
| `visual_regrown` | 0 | **2,036** |
| `visual_exposed` | 1,774 | **0** |
| Accepted ground mutations | 0 | **2,162** |
| Target `-20,-13` coarse | 64 (unchanged) | **64 → 39** |
| Target `-20,-13` covers | 0 | **16** |

The RERUN3 residual defect — uniform degraded interior pinned by the
transition-zone neighbour rule, so partial recovery re-opened DEGRADE and zeroed
`recoveryProgress` — is gone. Rule N now admits neighbour pressure only into
undisturbed ground (`own <= TRANSITION_DELTA`), so interior units with
`own >> Δ` receive no re-infection and endogenous `recoverySupport` drives
`SuccessionModel.recover`.

## 4. Ancient treatment extension (amendment D)

**NOT OBSERVED / BLOCKED.** Region 1 reached `age 50,718` but
`maturity 1.0623 < 2.25`; `Region.getState()` requires `maturity > 2.25 &&
age > 3200` for `ANCIENT`. `visual_ancient = 0`. No ancient precondition was
fabricated or bypassed. This is reported separately so it cannot conceal the
forestry recovery result.

## 5. Remaining work to clear the gate

A short fresh-disturbance rerun is required, and nothing else:

1. Fresh disposable copy of the preserved baseline.
2. Fresh forestry cut via the harness (`/utdharness start mining "minecraft:oak_log" N`)
   with an independent adjacent control (outside region 1).
3. Record the exact disturbance-stop tick.
4. Poll every ≤100 ticks from T0 through T+2,000 and T+5,000, capturing
   eligibility, rejection reasons, and accepted mutations with ticks.
5. Score item 5 from the disturbance-stop tick and item 7 from the independent
   control.

Expected outcome: the same recovery path observed in RERUN4 (ground restoration
beginning within the first few thousand ticks) will be timed against the true
disturbance stop. If it again lands just outside 2,000 ticks, that is a real
rate finding, not a lock, and must be reported as such.

## 6. Engineering verification

| Check | Result |
|---|---|
| `./gradlew test --offline` | **BUILD SUCCESSFUL, EXIT=0** |
| Test classes / tests | **180 / 1,467**, 0 failures, 0 errors, 0 skipped |
| Focused correction classes | `S3BRecoveryCorrectionTest`, `SuccessionModelTest`, `SpatialEcologyTest`, `RegionEcologyManagerTest`, `EcologySuccessionTest` — pass |
| AWE-7 deterministic digest | `a0163ec5…e1810f` — **unchanged** (previous = new; correction not exercised as a differentiating AWE-7 path) |
| Deployed JAR SHA-256 | `d952a9c5…aa50f` (server and `build/libs` identical) |
| Rule N bytecode | `own > 1e-6 → 0` gate confirmed in deployed JAR |

## 7. Evidence index

- `S3B_RERUN4/S3B_RERUN4_REPORT.md` — full live run report and censuses.
- `S3B_RERUN4/census/census_t0.json`, `census_final.json` (+ raw columns).
- `S3B_RERUN4/logs/server.log`, `logs/final_*.txt`.
- `S3B_RECOVERY_CORRECTION.md` — design and invariants.
- `S3B_RECOVERY_SOURCE_AUDIT.md` — exact failed gate and chain.
- `DEFECT_REPORT.md` — original latch analysis (preserved) + correction history.
- `S3B_RECOVERY_TEST_REPORT.md` — tests, AWE-7, build identity.
- Live telemetry: `runtime/server/utd_logs/semantic_telemetry/2026-11-27T10-27-12/`,
  `runtime/server/utd_logs/causal_mutations/cmt-1795764415136/`.
