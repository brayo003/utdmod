# Controlled Experiment Results (road system)

**Status:** NOT TESTED — FINAL GAMEPLAY DEFERRED

---

## 1. What was authorised and what was NOT

Spec PART VII authorises, during this execution: source inspection, automated verification,
persistence/migration checks, and a **bounded preliminary runtime check**. It explicitly
**forbids** launching the comprehensive final gameplay campaign.

Therefore **no controlled road-formation gameplay campaign was conducted**:
- no live human-controlled walking across terrain,
- no measurement of "how many crossings create each stage" in a real world,
- no before/after visual capture,
- no long-duration abandonment/recovery run.

These are **NOT TESTED — FINAL GAMEPLAY DEFERRED** and are **not** claimed as PASS.

## 2. What WAS performed (bounded, non-gameplay)

| Item | Result |
|---|---|
| Candidate JAR built | `build/libs/utdmod-1.4.0-road-ecology.jar` `1b5c695e…` |
| Disposable Fabric server smoke | loaded `utdmod 1.4.0-road-ecology`; server READY |
| Command-path reachability | `utdserver perf reset`, `perf`, `utdserver regions` (`total=0`), `utdheadless report` (`Server tick: 28057`) responded |
| Road-wear counters | observed to increment (wear path reachable) |
| Gameplay road formation | **not exercised** |

> Evidence-clobber caveat: the smoke driver reused the Phase 9.1 raw-log filenames and overwrote two
> files there. See `terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`.

## 3. Experiment configurations

No gameplay experiment configuration files were authored for the road system, because the campaign is
deferred. Unit-level scenarios (fixtures) are embedded in the JUnit suites and are enumerated in
`REGRESSION_TEST_RESULTS.md`.

## 4. Raw movement telemetry

**NOT PROVIDED.** No live-session movement telemetry was captured for this workstream. Fabricating
it (or screenshots) is prohibited (spec PART VII line 2557).

## 5. Threshold calibration status

All stage thresholds and smoothing weights remain **provisional** (see `PROGRESSIVE_WEAR_MODEL.md`
§4). Calibration requires the deferred campaign.
