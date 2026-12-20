# OUTSTANDING_ISSUES_REGISTER.md
## UTD Consolidated Readiness Audit — Outstanding Issues Register

**Audit date:** 2026-12-17  
**Branch / JAR:** `defect-correction-baseline` @ `316fbff`, working tree,
SHA-256 `d6050b85…` (1,672 tests)

Classification key:
- **CONFIRMED PRODUCTION DEFECT** — code change required; confirmed broken in source
- **CONFIRMED CONFIGURATION ISSUE** — no code change; config property needs updating
- **CONFIRMED EXPERIMENTAL DEFECT** — harness/protocol failure; no production code change
- **INCOMPLETE IMPLEMENTATION** — feature implemented but not wired or not live-validated
- **INCONCLUSIVE** — insufficient evidence; more data required
- **UNVERIFIED** — plausible issue; no confirming evidence
- **NOT TESTED** — no live or headless coverage; classification unknown
- **NO DEFECT FOUND** — explicitly inspected and confirmed correct

---

## Area 1 — Succession and Ecological Recovery

### I-01: Succession model timestep — RESOLVED; prior defect now corrected
**Classification:** NO DEFECT FOUND (following Decision A)
- `dt = dtTicks / TICKS_PER_SECOND` (physical seconds). 1,672 tests pass.
- Source: `SuccessionModel.java`, `TICKS_PER_SECOND = 20.0`.

### I-02: Recovery latency predicate — RESOLVED; dead code retired
**Classification:** NO DEFECT FOUND (following Decision B)
- `recoveryQualified`, `recoveryLatencyTicks`, `disturbanceFreeTicks` removed.
- Source: `SuccessionModel.java`; grep confirms zero occurrences.

### I-03: Low-rate disturbance accumulation — RESOLVED; acceptance criteria established
**Classification:** NO DEFECT FOUND (following Decision A/C)
- Under physical `dt`, sustained 0.05/0.10/0.14/0.50 trees/s all reach FRACTURED.
- Criteria documented in `DECISION_C_LOW_RATE_ACCEPTANCE.md`; verified by simulator and tests.

### I-04: Unreachable branch in SuccessionModel.update — minor code smell
**Classification:** NO DEFECT FOUND (behavior) / UNVERIFIED (cleanup)
- `SuccessionModel.java:426-429` is structurally unreachable (condition is exact complement of
  preceding `else if`). Confirmed by cross-audit. No behavioral impact.
- Source change required: cleanup only (remove dead branch). Not scheduled; out of current scope.

### I-05: Non-finite / negative disturbance input semantics
**Classification:** UNVERIFIED (policy gap, not production defect)
- `NaN` disturbance resets H to 0; `+Inf` raises H; negative disturbance lowers H without
  degradation. Behavior reproduced deterministically; whether it is acceptable policy is unresolved.
- No live caller currently produces these inputs in normal play.
- Source change required: only if owner specifies a sanitization policy.

### I-06: Succession live validation — forestry/recovery cycle
**Classification:** INCOMPLETE IMPLEMENTATION (live evidence gap)
- Staged succession (HEALTHY → DEGRADED → HEALTHY) was confirmed live (S3-B run, Dec 17).
- COARSE_DIRT bare-ground treatment from forestry has NOT been confirmed live; reached only
  EARLY_DISTURBANCE/DEGRADED severity (not SEVERELY_DEGRADED where exposure target = 0.40).
- DEAD_BUSH at severity ≥ 2 has NOT been confirmed live.
- Source change required: NO — the code path is correct; experimental protocol change required.
- Severity: MEDIUM — test evidence is incomplete; campaign S3-B remains FAIL.

---

## Area 2 — Forestry and Mining Disturbance Interpretation

### I-07: Disturbance weights — confirmed correct
**Classification:** NO DEFECT FOUND
- FORESTRY = 1.0, MINING = 0.12, FIRE = 2.0, CONSTRUCTION = 0.08, HUNTING = 0.25, FARMING = 0.08
- Source: `DisturbanceInterpreter.java`. Weights match design specification.

### I-08: S3-C mining / forestry surface distinction — not live validated
**Classification:** CONFIRMED EXPERIMENTAL DEFECT
- S3-C forestry arm delivered 0 blocks (Baritone pathfinding failure in dense forest).
- S3-C mining arm used `oak_leaves` target (deviation from spec stone/ore requirement); no GRAVEL
  surface treatment produced.
- No live evidence that GRAVEL and COARSE_DIRT surfaces are visually distinguishable.
- Source change required: NO. The source correctly implements `EXPOSE_GRAVEL` for MINING
  dominant disturbance. The experimental protocol failed to deliver the right target type.
- Severity: MEDIUM — scenario is unvalidated, not broken.

### I-09: `dominant=null` at step boundary issue
**Classification:** NO DEFECT FOUND (confirmed design behavior)
- When all history counters are zero at the step boundary (e.g., disturbance completed before the
  next region step), `dominant` is null and treatment falls to `EXPOSE_DIRT` default.
- This is design-consistent: `VisualPattern` requires the increment snapshot to have a winner.
- Severity: LOW — only relevant to tight timing in controlled experiments; handled by ensuring
  disturbance is active at the step boundary.

---

## Area 3 — Surface Degradation and Visual Exposure

### I-10: VisualPattern exposure threshold sparse at low severity
**Classification:** NO DEFECT FOUND (confirmed design behavior)
- `EXPOSURE_TARGET[1] = 0.06` (EARLY_DISTURBANCE): only 6% of visited columns expose ground.
  This is intentional — disturbance should not look catastrophic immediately.
- Bare-ground effects reliably visible only at SEVERELY_DEGRADED (`EXPOSURE_TARGET[3] = 0.40`).
- Source change required: NO — by design. Protocol must target SEVERELY_DEGRADED.

### I-11: `findSurfacePos()` log obstruction in dense forest
**Classification:** NO DEFECT FOUND
- `isDecorativeCover()` skips LEAVES but not LOGS; the scan stops at the first solid block.
  In a column capped by a log (not soil), `resolved = null` and no surface is processed.
- This is intentional — LOGS are not ecological substrate.
- Source change required: NO.

### I-12: `flowerAbove()` guard in `applyEarlyDisturbance()`
**Classification:** NO DEFECT FOUND
- Guard correctly prevents writing COARSE_DIRT under a naturally placed flower.
- Not the rejection point in S3-B — `exposeGround()` = false was the first barrier.

---

## Area 4 — Ground Restoration and Terrain Arbitration

### I-13: DIRT / COARSE_DIRT road-ecology ping-pong — RESOLVED (D1)
**Classification:** NO DEFECT FOUND (following Decision D1 implementation)
- `TerrainMutationSafety.restoreGroundToGrass()` now calls `isRestorationAllowed()` which
  rejects the write if `SpatialTrafficLedger.durableWear > 0.0` for the column's cell.
- 8 `TerrainWearArbitrationTest` tests pass. Full suite 1,672 tests pass.
- **Live validation still required**: S3-G FAIL remains until a 5000-tick live replay with the
  D1 JAR shows zero toggling. Protocol at `DECISION_D1_IMPLEMENTATION/LIVE_REVALIDATION_PROTOCOL.md`.

### I-14: D1 claim expiry behavior — confirmed correct
**Classification:** NO DEFECT FOUND
- `durableWear` decays via existing spatial half-life; pruned to zero at `WEAR_PRUNE_EPSILON = 0.5`.
  Once zero, `isRoadClaimedAt` returns false and ecology resumes.
- Test `expiredDurableWearClaimRestoresEligibility` confirms via production `ChunkTensionData.decayTraversalExposure()`.

---

## Area 5 — Endogenous Memory and Depth Coupling

### I-15: Ecological structural resistance (`substrateEcologicalStructuralResistanceEnabled`)
**Classification:** NOT TESTED
- AWE-3 S-channel coupling is implemented but gated by `substrateEcologicalStructuralResistanceEnabled = false`
  in `UTDConfig`. It has never been live-validated.
- Source: `UTDConfig.java` lines ~60–68. No campaign exercises this path.
- Source change required: NO (config change). No owner decision yet recorded.

### I-16: Endogenous coupling (D-channel) in live campaigns
**Classification:** INCOMPLETE IMPLEMENTATION (not live demonstrated)
- `EcologicalEndogenousCoupling` feeds D into `SubstrateState` via `EndogenousCoupling`.
  The code is implemented and tested headlessly.
- No live experiment has isolated and confirmed the D→S substrate coupling pathway.
- Severity: LOW for release readiness; coupling is passive and does not block other validations.

---

## Area 6 — Spatial Propagation and Regional Interactions

### I-17: Region split / merge bus delivery — test gap
**Classification:** NOT TESTED
- `RegionManager` has split/merge logic. Bus packets are chunk-keyed so they survive splits;
  per-identity caches (`historyByRegion`, `successionByRegion`) migration path is not tested.
- Source change required: NO. Test gap only.
- Severity: LOW — unlikely to cause observable problems in current campaign scale.

### I-18: Second-dimension (Nether/End) isolation — test gap
**Classification:** NOT TESTED
- Bus `Key` includes world registry key string; code paths exist but are unexercised.
- Source change required: NO. Test gap only.

### I-19: Region formation inter-chunk transport stability
**Classification:** NO DEFECT FOUND
- Four regions persisted stably in the Phase 9 relaxation experiment (25,786 ticks, no births/
  merges/splits). Transport self-organizes. No new evidence of instability.

---

## Area 7 — Resource Regeneration

### I-20: Ore crystallisation live validation
**Classification:** INCOMPLETE IMPLEMENTATION (live evidence partial)
- 1,682 `ORE_PLACEMENT` events observed in the Dec 17 live run — ore crystallisation fires.
- The substrate-conditioned selectivity (placement rate modulated by field state) has not been
  confirmed by a controlled comparison (e.g., identical layout with varying substrate).
- Severity: LOW — fires confirmed; causal chain partially confirmed.

### I-21: Ore placement TOCTOU guard
**Classification:** NO DEFECT FOUND
- `ResourceRegenerationActuator` re-reads the block before placement; placement emits
  `WorldMutationAudit`. Correct implementation confirmed by source inspection.

---

## Area 8 — Vegetation Placement

### I-22: Cover placement live validation
**Classification:** INCOMPLETE IMPLEMENTATION (quantitatively confirmed but not causally isolated)
- 886 `COVER_PLACEMENT` events in Dec 17 live run confirm the path is live.
- Causal attribution (substrate-driven vs. autonomously scheduled) is not isolated.
- Severity: LOW.

### I-23: `isPlantableSoil()` guard
**Classification:** NO DEFECT FOUND
- Restricts vegetation to `GRASS_BLOCK`, `DIRT`, `COARSE_DIRT`. Stone/sand/gravel excluded.
  Consistent with vanilla soil requirements.

---

## Area 9 — Weather Coordination and World Effects

### I-24: Weather transition from substrate — not causally confirmed live
**Classification:** INCONCLUSIVE
- S3-F: weather thresholds (stress > 0.38, evidence > 0.05) were not reached; scenario
  produced no transitions. Code is correct per forensic audit.
- S3-K: world was already raining at measurement time; zero UTD-driven transitions isolated.
- Thunder unreachable in normal play (activation/transport thresholds 10–10,000× above walking
  equilibrium). This is a documented design choice.
- Source change required: NO. Live validation requires a campaign that deliberately reaches
  substrate stress > 0.38 (sustained heavy disturbance in a region).
- Severity: MEDIUM — a core weather-coupling feature has zero confirmed live transitions.

### I-25: `WeatherActuator` per-chunk path skipped
**Classification:** NO DEFECT FOUND
- `WeatherActuator` is intentionally a no-op; authority delegated to `RegionalWeatherCoordinator`.
  This is correct architecture (one world-level decision, not per-chunk).

### I-26: World-level vs. regional weather
**Classification:** INCONCLUSIVE (design decision open)
- Current: one world weather flag driven by global mean substrate. Per-region variation requires
  a separate visual/audio layer. No owner decision recorded on whether regional variation is wanted.

---

## Area 10 — Mob Conditioning

### I-27: Mob conditioning disabled in production configuration
**Classification:** CONFIRMED CONFIGURATION ISSUE
- `mob_conditioning_enabled=false` at line 109 of
  `src/main/resources/utd-mod-config.properties`.
- Full implementation exists: `MobConditioningService` (766 tests pass), `MobConditioningEngine`,
  `MobConditioningConfig`, `SpeciesConditioning`, `ConditioningBand`.
- S5-E (attribute conditioning) and S5-F (navigation conditioning) are BLOCKED by this flag.
- Source change required: NO (config property change only; no code modification).
- Severity: MEDIUM — the feature exists and is tested but cannot be validated live without the
  flag change.

### I-28: `VillageActuator` not gated by `mob_conditioning_enabled`
**Classification:** NO DEFECT FOUND
- `VillageActuator` is not gated by the mob conditioning flag. It runs unconditionally.
  This is intentional per source design; villagers receive UTD conditioning independent of the
  general mob path.

---

## Area 11 — Village and Settlement Behavior

### I-29: Settlement actuator live coverage — partial
**Classification:** INCOMPLETE IMPLEMENTATION (live evidence partial)
- `FRONTIER_MARKER` (18) and `SETTLEMENT_MARKER` (1) events confirmed in Dec 17 live run.
- Village upgrade/downgrade behavior not confirmed live.
- Severity: LOW — fires confirmed; full lifecycle unconfirmed.

### I-30: `VillageActuator` threshold not reached in campaigns
**Classification:** NOT TESTED
- Village upgrade conditions require substrate thresholds not met in current campaign scale.

---

## Area 12 — Scheduler Performance and Region Scalability

### I-31: Scheduler boundary O(N) aspect capture — architecture concern
**Classification:** UNVERIFIED (not currently a problem; risk at scale)
- `captureAspect()` is O(9N) for N loaded candidates; runs every 5 ticks regardless of divisor.
  At current campaign scale (small N) this is negligible.
- At large scale (hundreds of regions), `captureAspect` and `captureEndogenous` would need a
  budget mechanism.
- Source change required: only if scaling to large world sizes. No evidence it is a problem now.

### I-32: Scheduler divisor = 1 (synchronous-equivalent)
**Classification:** NO DEFECT FOUND
- Correct and predictable at current scale. Increasing divisor is a performance optimization
  for large scale, not a correctness fix. No profiling evidence mandates changing it.

### I-33: Scheduler lifecycle telemetry — observability gap
**Classification:** NOT TESTED
- `committedSteps()`, `backlogDepth()`, `maxBacklogDepth()`, `abortedEpochs()` are exposed but
  not logged to telemetry streams in any live campaign. No live evidence of epoch commit rates
  or backlog behavior.
- Source change required: additive only (logging hook).

---

## Area 13 — Persistence, Restart Recovery, and Dormant-Region Evolution

### I-34: Bus persistence across actual server restart — live gap
**Classification:** INCOMPLETE IMPLEMENTATION (headless only)
- `DisturbanceBus` is embedded in `RegionPersistentState.dat` and survives restart in
  headless tests. No live campaign has run a server stop mid-epoch and confirmed pending
  disturbances are delivered on restart.
- Source change required: NO. Test gap.

### I-35: Multi-region persistence matrix — test gap
**Classification:** NOT TESTED
- Only single-region persistence has been tested live. Simultaneous persistence of 3+ regions
  with one split across a save/reload boundary is not exercised.
- Source change required: NO.

### I-36: Dormant region evolution (S4-A)
**Classification:** NOT TESTED
- No campaign has run extended idle ticks (> 5000) in a distant loaded chunk and confirmed
  substrate drift. The dormant evolution path in `DormantEvolution.java` is implemented but
  unvalidated live.

---

## Area 14 — Mutation Safety and Actuator Arbitration

### I-37: D1 arbitration live validation — required before S3-G PASS
**Classification:** INCOMPLETE IMPLEMENTATION
- Code is implemented and passes 8 unit tests plus full suite.
- S3-G live 5000-tick replay with the D1 JAR has NOT been executed.
- The 8 positions of toggling observed in the Dec 17 live run were with the pre-D1 JAR.
- Protocol ready at `DECISION_D1_IMPLEMENTATION/LIVE_REVALIDATION_PROTOCOL.md`.
- Severity: HIGH for campaign acceptance — S3-G will not be PASS until live replay confirms
  zero toggling.

### I-38: Actuator coverage in S3-G (4/8 families fired)
**Classification:** CONFIRMED CONFIGURATION ISSUE (mob) + DESIGN THRESHOLD (others)
- `mob_behavior`: disabled by config (I-27 above).
- `weather` per-chunk: `WeatherActuator` is a no-op (intentional architecture).
- `village`: UTD village thresholds not reached in test run (not a defect).
- `particle_visual`: `ParticleVisualActuator` thresholds not met (expected at this substrate level).
- Full actuator family coverage requires enabling mob conditioning and reaching substrate
  thresholds for village/weather/particle systems.

---

## Area 15 — Long-Duration Stability and Resource Consumption

### I-39: Endurance test — not performed
**Classification:** NOT TESTED
- No endurance test has been run. Acceptance criteria (memory growth, scheduler lag, region
  count bounds) are not defined.
- Severity: MEDIUM for release readiness. Needed before production deployment at scale.

### I-40: Memory and GC behavior under sustained load
**Classification:** NOT TESTED
- No profiling under sustained conditions. Working heap configuration (`-Xmx3584m`) is known
  from prior live runs; no GC pause data at steady load.

---

## Additional Findings

### I-41: `causalTelemetryEnabled=false` / `semanticTelemetryEnabled=false` default
**Classification:** NO DEFECT FOUND
- Both gated correctly; disabling performs no allocation or writes. Correctly documented.

### I-42: Baritone reflective dependency — harness tooling
**Classification:** CONFIRMED EXPERIMENTAL DEFECT (harness, not production)
- `baritone-api-fabric-1.10.4.jar` only (standalone `.bak-duplicate-modid`); works for
  UTD-5-class operations but pathfinding in dense forests with elevated logs is unreliable.
- Recommendation: use `utdserver mineat` for all controlled block removal experiments.

### I-43: `UTDEventProvider` diagnostic subscriber — observability gap
**Classification:** NOT TESTED
- No diagnostic subscriber confirms event delivery ordering or count per session.
  `DefaultUTDEventProvider` is implemented; no consumer has been instrumented in campaigns.

### I-44: `substrateGameplayTuningEnabled=false`
**Classification:** NO DEFECT FOUND
- Conservative default preserves validated laboratory parameter set. Correct.

---

## Summary counts

| Classification | Count |
|---|---|
| NO DEFECT FOUND | 17 |
| CONFIRMED PRODUCTION DEFECT (open) | 0 |
| CONFIRMED CONFIGURATION ISSUE | 2 (I-27, I-38 mob) |
| CONFIRMED EXPERIMENTAL DEFECT | 2 (I-08, I-42) |
| INCOMPLETE IMPLEMENTATION | 7 (I-06, I-20, I-22, I-29, I-34, I-37, I-16) |
| NOT TESTED | 9 (I-15, I-17, I-18, I-30, I-33, I-35, I-36, I-39, I-40, I-43) |
| UNVERIFIED | 3 (I-04, I-05, I-31) |
| INCONCLUSIVE | 2 (I-24, I-26) |

**All previously confirmed production defects (D1 arbitration, A/B/C succession model) are RESOLVED
in the working tree. No new confirmed production defects were identified.**
