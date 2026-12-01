# UTD Offline Completion, Integration Closure and Scientific Verification — Master Report

**Date:** 2026-11-30 (UTC)
**Phase:** Offline completion and scientific verification (WP1–WP7)
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Working tree:** heavily dirty before this phase; preserved. No commit, push, reset, clean, stash,
revert or evidence deletion was performed.
**Minecraft:** **not launched.** No client, server, world, Baritone process or campaign harness ran.
**Model rule:** no simulation equation, coefficient, threshold, decay rate, actuator probability,
cooldown, region rule, ancientness threshold, campaign acceptance criterion or stage definition was
changed.

---

## 1. Executive summary

All offline work packages WP1–WP7 have been executed and reported. Four integration gaps were
implemented (G-01…G-04), the evidence package was completed, and the required scientific
investigations were run against production classes without a world. Not every gap is closed:
G-13 remains unresolved and G-11/G-14 are runtime-only.

| Result | Value |
|---|---|
| WP1 verdicts | **9 FIXED_AND_TESTED, 2 FIXED_BUT_NOT_FULLY_VERIFIED, 1 REMAINS_UNRESOLVED, 2 RUNTIME_ONLY, 0 NO_LONGER_APPLICABLE** |
| Third-party adapter chain | **JustQuests 0.5.3** is the primary state/event/actuation adapter; Scriptor 1.2.1 and Jade 13.3.1 are also audited |
| Full JUnit suite | **1,514 tests, 0 failures, 0 errors, 0 skipped** (exit 0) |
| Offline harness | **PASSED**, 7 CSVs (exit 0) |
| Build | **PASSED**, JAR and sources JAR (exit 0) |
| Manifest | **PASSED**, every listed checksum verified (exit 0) |
| Campaign status | S3-B live gate is **still outstanding**; campaign **not complete** |

### Headline scientific findings

1. **WP3-A:** only EXTRACTIVE and COMBATIVE are operative. ARCANE and BIOLOGICAL are
   interpretive-only; THERMAL and HYDROLOGICAL are unused. Equal total exposure with a different
   distribution produces a different gameplay outcome.
2. **WP3-B:** modal decay has no `dt` factor. λ acts per 0.25 s integration step, so measured times
   are `0.25 × ln2/λ`, about **75 % shorter** than the continuous analytical reading. Euler error is
   ≤ 0.223 %. This is a units/documentation finding, reported only.
3. **WP4:** AWE-3 M/D coupling is measurable and grows strongly with maturity. At high maturity it
   moves local tension from 0.063 to 0.176 and changes the active-threshold class. No
   STRAINED/FRACTURED transition occurs in the tested scenarios.
4. **WP5:** the S channel has an independent contribution at low and developing structure. At high
   structure the matched-total control saturates and the verdict is `INSUFFICIENT_EVIDENCE`. S is
   not enabled by default.
5. **WP6:** the ancient rule is exactly `maturity > 2.25 && age > 3200`, strict on both bounds.
   M/D do not participate.
6. **WP7:** findings are a dead/duplicated 0.35 threshold, an unreachable GROWING clause, ambiguous
   decay units, a shared `ANCIENT` label, a `core`↔`ecology` cycle and a `getMeanDepth()` doc error.

---

## 2. WP1 — gap closure (G-01…G-14)

Full evidence: `WP1_CLOSURE.md`.

| ID | Gap | Verdict | Basis |
|---|---|---|---|
| G-01 | Integration actuation did not feed ecological `localDisturbance` | **FIXED_AND_TESTED** | Bounded untyped deposit, wiring in `submit`, 4 tests |
| G-02 | GM/GD not observable | **FIXED_BUT_NOT_FULLY_VERIFIED** | Read-only diagnostics/command/chunkinfo; live world required |
| G-03 | Jade entity-only | **FIXED_AND_TESTED** | Block-entity provider, plain-block component, GM/GD/GS; codec/tooltip/registration tests |
| G-04 | Scheduler telemetry absent | **FIXED_BUT_NOT_FULLY_VERIFIED** | `SchedulerTelemetry` in `field_summary`; live sample required |
| G-05 | Manifest absent | **FIXED_AND_TESTED** | Generated and independently verified |
| G-06 | Coverage matrices absent | **FIXED_AND_TESTED** | Five item-level matrices |
| G-07 | Shutdown export resilience | **FIXED_AND_TESTED** | Rechecked |
| G-08 | Cover-sheet null server | **FIXED_AND_TESTED** | Rechecked |
| G-09 | Campaign identity telemetry | **FIXED_AND_TESTED** | Rechecked |
| G-10 | Offline evidence evaluator | **FIXED_AND_TESTED** | Rechecked |
| G-11 | Final-gate `Regions=0` and mining timeouts | **RUNTIME_ONLY** | Needs live client/server/harness |
| G-12 | Provenance table absent | **FIXED_AND_TESTED** | `PROVENANCE_TABLE.md` complete |
| G-13 | S2-D artificial rectangular edges | **REMAINS_UNRESOLVED** | Needs live observation or owner interpretation |
| G-14 | S5-D missing configurations | **RUNTIME_ONLY** | Four separate server starts required |

G-03 has a separate `RUNTIME_ONLY` sub-item: Jade 13.3.1 cannot supply server data for a plain
terrain block without a block entity. This limitation is documented, not hidden.

### G-01 implementation

- `RegionEcologyManager.recordIntegrationDisturbance(ServerWorld, ChunkPos, double)` resolves the
  containing region and returns without inventing one if none exists.
- `applyIntegrationDisturbance(LocalEcologyState, double)` converts
  `magnitude / DisturbanceInterpreter.REFERENCE` into untyped local disturbance energy, clamps it to
  `MAX_PER_STEP`, calls `addDisturbance(energy, null)`, and increments a counter.
- `UTDIntegrationActuation.submit` calls it only after `SubstrateEventSink.apply` reports `applied`.
- No regional counter was invented. Zero, negative and NaN magnitudes deposit nothing.

### G-02 implementation

- `RegionEcologyManager.couplingDiagnostics` returns a read-only map of ecological inputs and
  GM/GD/GS.
- `/utdserver coupling [x z]` and `[UTD-CHUNK-COUPLING]` chunkinfo lines expose the same values.
- `EcologicalEndogenousCoupling.signalFromInputs` is the single shared formula for live, command and
  Jade paths, preventing observer/live drift.

### G-03 implementation

- `UTDBlockServerDataProvider` registered for `BlockEntity.class`.
- `UTDBlockClientTooltip` registered for `Block.class`.
- GM/GD/GS added to `JadeSnapshotView`, `JadeSnapshotCodec` and `JadeTooltipModel`.
- The coupling section is omitted when ecology is unavailable rather than fabricated as zeros.

### G-04 implementation

- `SchedulerTelemetry.capture` reports loaded/ticking chunks, loaded/active regions, substrate
  candidates, integration/interpretation schedulers, TickBudget per-subsystem caps/deferred/rejected
  and staleness.
- `ExperimentLogger.maybeLogFieldSummary` appends the `scheduler` object.
- `TickBudget.Snapshot` exposes `capBySubsystem` and `scheduledTicks`.

---

## 3. WP2 — third-party integration audit

Full evidence: `THIRD_PARTY_INTEGRATION_AUDIT.md` and `PROVENANCE_TABLE.md`.

### Exact artifacts

| Role | Mod | Artifact | Version | Mod id | SHA-256 |
|---|---|---|---|---|---|
| Primary adapter | JustQuests | `assets/JustQuests-fabric-1.20.4-0.5.3.jar` | 0.5.3 | `justquests` | `a082dd3cb06e092740d5c964bd870a688c3d6bc20f404663da04e043032854f2` |
| Spell adapter | Scriptor | `assets/scriptor-1.2.1-1.20.4-fabric-sgd.jar` | 1.2.1 | `scriptor` | `730d23d070932d91525272befabd6b4b08b143e9bf363f679fc0edd429c668ad` |
| Tooltip adapter | Jade | `assets/Jade-1.20.4-fabric-13.3.1.jar` | 13.3.1 | `jade` | `1e1356fb4082610d211186fb795144e964e4cb499e31efe4a4d413b76be654da` |
| Scriptor dependency | Architectury | `assets/architectury-11.1.17-fabric.jar` | 11.1.17 | `architectury` | `0762da4c5697abe1f87997dbdd6f2823420b7cc6c05aa4768c08318252e04903` |
| Harness only | Baritone API | `/home/lenovo/Git/baritone-api-fabric-1.10.4.jar` | 1.10.4 | n/a | `13e4928c4ee4e2d9231df0efbb47ee8b983359ab53cb03886f374ac28d30ae65` |

`fabric.mod.json` declares companions under `suggests`, never `depends`; only Minecraft, Fabric
Loader and Fabric API are hard dependencies.

### Wiring

| Direction | UTD side | Adapter | External API/consumer | Behaviour |
|---|---|---|---|---|
| State → quest | `UTDEnvironmentApi` / `UTDStateProvider` | JustQuests `PlayerContext` | `QuestProgressService.advance` | Four objective types advance |
| State → objective | substrate/ecology snapshots | `UTDRegionStateObjective`, `UTDSubstrateConditionObjective`, `UTDSuccessionObjective`, `UTDDiscoverRegionObjective` | `QuestObjective.amount` | Returns 0 unless the condition holds |
| Scheduling | `END_SERVER_TICK` | `onEndServerTick` | `DRIVER_INTERVAL_TICKS = 5` | At most one poll per player per 5 ticks |
| Actuation | `utdmod:justquests_reward` | `UTDJustQuestsActuationCommand` | `UTDIntegrationActuation.submit` | Sink + ecological disturbance (G-01) |
| Registration | mod init | reflective `register()` | JustQuests codec registry | Four codecs available before datapacks decode |
| Scriptor | `utdmod:scriptor_spell` | four words | Scriptor registry | Bounded perturbation; rate-limited |
| Jade | snapshots | entity/block providers | Jade NBT/tooltip | Display only; no state write |

### Missing-mod and init-failure containment

- `IntegrationManager` gates JustQuests and Scriptor behind `FabricLoader.isModLoaded` inside
  `try/catch(Throwable)`, loads them reflectively, and catches registration failure.
- Jade is resolved by its own `jade` entrypoint; UTD's main entrypoint never references
  `snownee.jade`.
- `SERVER_STARTED` resynchronises the public source registry; `SERVER_STOPPING` clears event
  subscriptions, actuation outcomes and source registrations.
- A missing companion costs nothing; a broken companion degrades to “integration off”, not “UTD
  fails to start”.

### S5 coverage

The audit maps S5-A through S5-H, including amendments F and G: state/event/actuation APIs, all
seven mob bands, all event types, all rejection reasons, the four JustQuests objectives, the four
Scriptor words and the Jade paths. Live delivery, reward-once and observed attribute changes remain
`RUNTIME_ONLY`.

---

## 4. WP3-A — aspect classification and counterfactuals

Full evidence: `WP3A_ASPECT_CLASSIFICATION.md`, `WP3C_ASPECT_RESPONSIBILITY.md`,
`evidence/wp3a_*.csv`.

| Aspect | Class | Sources | Only production consumer |
|---|---|---|---|
| EXTRACTIVE | **OPERATIVE** | MINING, DEEP_MINING, FORESTRY, BULK_BUILD | `ResourceRegenerationActuator` line 553: `extractiveIntensity > 0.3` adds 0.1 regeneration bias |
| COMBATIVE | **OPERATIVE** | COMBAT, PORTAL | `MobConditioningEngine`: `modalScale`, `BAND_MODAL` speed/follow attributes |
| ARCANE | **INTERPRETIVE_ONLY** | ENCHANT, RITUAL, PORTAL | labels, sync, telemetry, replay only |
| BIOLOGICAL | **INTERPRETIVE_ONLY** | FORESTRY, SLEEP | labels, sync, telemetry, replay only |
| THERMAL | **UNUSED** | none | none |
| HYDROLOGICAL | **UNUSED** | none | none |

No aspect is `UNRESOLVED`.

### Equal-total-exposure counterfactuals

Total intensity is fixed at 0.600 in every row; only shape changes.

| Distribution | Dominant | Modal scale | Regen bias |
|---|---|---:|---|
| EXTRACTIVE only | EXTRACTIVE | 0.000 | **true** |
| COMBATIVE only | COMBATIVE | **0.333** | false |
| THERMAL only | THERMAL | 0.000 | false |
| ARCANE only | ARCANE | 0.000 | false |
| BIOLOGICAL only | BIOLOGICAL | 0.000 | false |
| HYDROLOGICAL only | HYDROLOGICAL | 0.000 | false |
| E/C split (0.3/0.3) | EXTRACTIVE | 0.000 | false |
| all six equal (0.1 each) | EXTRACTIVE | 0.000 | false |

This proves distribution, not just total energy, determines the gameplay outcome. With all six
equal, EXTRACTIVE wins deterministically by enum order; that is presentation, not physics.

---

## 5. WP3-B — decay verification

Full evidence: `WP3B_DECAY_VERIFICATION.md`, `evidence/wp3b_*.csv`.

The implementation is:

```text
dI = sigma * (1 - I) - lambda * I
I  = clamp01(I + dI)
```

There is **no `dt` factor on the decay term**. One call is one 0.25 s integration step. With zero
input the recurrence is `I_n = I_0(1-lambda)^n`.

| Aspect | λ | `ln2/λ` | Measured 50 % time | Ratio | Error vs analytical | Max Euler error |
|---|---:|---:|---:|---:|---:|---:|
| EXTRACTIVE | 0.0010 | 693.147 s | 173.250 s | 4.000 | 75.005 % | 0.029 % |
| COMBATIVE | 0.0020 | 346.574 s | 86.750 s | 3.995 | 74.969 % | 0.223 % |
| THERMAL | 0.0015 | 462.098 s | 115.500 s | 4.001 | 75.005 % | 0.054 % |
| ARCANE | 0.0010 | 693.147 s | 173.250 s | 4.000 | 75.005 % | 0.029 % |
| BIOLOGICAL | 0.0010 | 693.147 s | 173.250 s | 4.000 | 75.005 % | 0.029 % |
| HYDROLOGICAL | 0.0012 | 577.623 s | 144.500 s | 3.997 | 74.984 % | 0.125 % |

The same 4× relationship appears in the 25 %, 10 % and 1 % crossings and in the four-pulse realistic
event sequence. The effective per-second rate is `-ln(1-lambda)/0.25 ≈ 4λ`.

**Interpretation:** if λ is intended per second, the implementation is 4× faster than nominal; if λ
is intended per step, it is correct to Euler error but the docstring is ambiguous. No rate was
changed. This is carried to WP7 and to the owner-decision list.

---

## 6. WP3-C — actual purpose and responsibility

Full evidence: `WP3C_ASPECT_RESPONSIBILITY.md`.

All six channels share storage, integration, decay, NBT persistence, exposure filtering and the
generic Depth-ledger coupling. They differ only in sources and downstream consumers.

- **EXTRACTIVE:** industrial/extraction pressure; the only aspect-specific regeneration gate.
- **COMBATIVE:** entropic/violence pressure; the only aspect-specific mob gate.
- **ARCANE / BIOLOGICAL:** real persistent identity channels with labels, sync, telemetry and replay,
  but no actuator.
- **THERMAL / HYDROLOGICAL:** reserved schema only; zero sources and no consumer. They do not model
  fire, heat, water or weather.

No gameplay role was invented for a channel that lacks a consumer.

---

## 7. WP4 — AWE-3 coupled vs uncoupled magnitude

Full evidence: `AWE3_MAGNITUDE_REPORT.md`, `evidence/wp4_awe3_magnitude.csv`.

Setup: paired deterministic runs; identical parameters, initial state, external pulse, disturbance
and step count; the only difference is the `EndogenousSource`. The optional S gain is disabled to
isolate M/D coupling.

| Scenario | ΔM | ΔD | ΔTension | max &#124;ΔM&#124; | max &#124;ΔD&#124; | ∫&#124;ΔM&#124;dt | ∫&#124;ΔD&#124;dt | post-disturbance ΔM / ΔD | Threshold impact |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| low | 0.025573 | 0.006688 | 0.007193 | 0.025573 | 0.006688 | 15.153 | 3.232 | 0.025289 / 0.008580 | same class |
| developing | 0.287458 | 0.067851 | 0.066189 | 0.287458 | 0.067851 | 173.852 | 33.452 | 0.266629 / 0.084245 | same class |
| high | 0.581113 | 0.137158 | 0.113098 | 0.581113 | 0.137158 | 359.889 | 69.431 | 0.509574 / 0.166024 | **class changed** |

Threshold classes:

| Scenario | Coupled tension | Uncoupled tension | Coupled | Uncoupled | Decision |
|---|---:|---:|---|---|---|
| low | 0.070271 | 0.063077 | BELOW_ACTIVE | BELOW_ACTIVE | SAME_THRESHOLD_CLASS |
| developing | 0.129266 | 0.063077 | BELOW_ACTIVE | BELOW_ACTIVE | SAME_THRESHOLD_CLASS |
| high | **0.176175** | 0.063077 | **ACTIVE** | BELOW_ACTIVE | **THRESHOLD_CLASS_CHANGED** |

Direct vs secondary:

| Scenario | open-loop direct M | open-loop direct D | residual M | residual D |
|---|---:|---:|---:|---:|
| low | 0.045852 | 0.005947 | −0.020278 | +0.000742 |
| developing | 0.558817 | 0.062350 | −0.271358 | +0.005501 |
| high | 1.246591 | 0.134791 | −0.665478 | +0.002367 |

The source is positive, but existing logistic ceilings and decay absorb a large share. The negative
M residual is regulation plus the secondary `D_max(M)` capacity coupling, not hidden positive
feedback. The separation survives a strong disturbance and 2,000-step recovery. No numerical
divergence occurs.

---

## 8. WP5 — structural-resistance channel independence

Full evidence: `STRUCTURAL_INDEPENDENCE_REPORT.md`,
`evidence/wp5_structural_independence.csv`.

| Variant | Meaning | S gain |
|---|---|---|
| A | no endogenous forcing | off |
| B | full GM/GD/GS | on |
| C | GS only, no M/D organisation forcing | on |
| D | matched total forcing routed through M/D only | off |

| Scenario | B verdict | C | D | Requested total / applied | D saturated? |
|---|---|---|---|---|---|
| low | **INDEPENDENT_CONTRIBUTION_SUPPORTED** | S alone has an effect | total-forcing path differs | 0.125875 / 0.125875 | no |
| developing | **INDEPENDENT_CONTRIBUTION_SUPPORTED** | S alone has an effect | total-forcing path differs | 1.250375 / 1.250375 | no |
| high | **INSUFFICIENT_EVIDENCE** | S alone has an effect | total-forcing path differs | 2.623250 / 2.000000 | **yes** |

At low/developing, B differs from both A and the matched-total control D, so S is not redundant with
M/D. At high, D cannot carry the requested total because each channel clamps at 1.0; B vs D is no
longer matched, so no independence claim is made.

C raises S by the same amount as B and changes M/D/T only slightly, confirming the S path is
functional and distinct. S is **not enabled by default**; the harness flips the flag inside the
offline run only.

---

## 9. WP6 — ancientness

Full evidence: `ANCIENTNESS_REPORT.md`, `evidence/wp6_ancientness.csv`.

Source: `Region.java:265` — `if (maturity > 2.25 && age > 3200)`.

| Case | Age | Maturity | Mean M | Mean D | State | Ancient |
|---|---:|---:|---:|---:|---|---|
| old, high M/D, high maturity | 4000 | 3.00 | 1.8 | 1.5 | **ANCIENT** | yes |
| old, low M/D, low maturity | 4000 | 0.80 | 0.2 | 0.2 | STRAINED | no |
| young, high M/D, high maturity | 1000 | 3.00 | 1.8 | 1.5 | STRAINED | no |
| young, low M/D, low maturity | 1000 | 0.80 | 0.2 | 0.2 | STRAINED | no |
| old, high M/D, **low** maturity | 4000 | 0.80 | 1.8 | 1.5 | STRAINED | **no** |
| old, **low** M/D, high maturity | 4000 | 3.00 | 0.2 | 0.2 | **ANCIENT** | **yes** |
| boundary age 3200, maturity 3.00 | 3200 | 3.00 | 1.8 | 1.5 | STRAINED | no |
| boundary age 4000, maturity 2.25 | 4000 | 2.25 | 1.8 | 1.5 | STRAINED | no |
| just above: 3201 / 2.26 | 3201 | 2.26 | 1.8 | 1.5 | **ANCIENT** | **yes** |

The cross cases prove M/D do not participate. Both bounds are strict. The rule is unchanged.

A terminology conflation remains: `RegionState.ANCIENT` (region age+maturity) and
`SuccessionModel.Stage.ANCIENT` (local mature stage) share a name. `RegionEcologyManager` explicitly
maps either to the ANCIENT composition. This is documented in WP7, not redesigned.

---

## 10. WP7 — cross-system consistency

Full evidence: `CROSS_SYSTEM_CONSISTENCY.md`. No redesign was performed.

Material findings:

1. **Three copies of 0.35:** `TensionThresholds.CHUNK_STRAINED_THRESHOLD`,
   `UTDConfig.regionActiveTensionThreshold`, and a hard-coded GROWING clause. The config constant is
   dead; the GROWING clause is unreachable because the preceding STRAINED branch already returned.
2. **Fractured 0.60** is duplicated between `TensionThresholds` and `StormManager` for different
   purposes.
3. **Maturity cutoffs 0.5 / 0.35** are unnamed local literals with no documented derivation.
4. **Decay units** are ambiguous (WP3-B).
5. **Shared `ANCIENT` label** across region and succession concepts.
6. **`core` ↔ `ecology` static cycle:** `RegionManager` imports `RegionEcologyManager` for
   reset/restore; `RegionEcologyManager` imports `RegionManager` for lookup. Deliberate, but the two
   packages act as one initialization unit.
7. **API layering cycle:** `api` is both a downstream surface and an event bus used by core/ecology.
8. **`Region.getMeanDepth()` doc error:** the comment says “historical age of the region”; field
   Depth is not region age.
9. **Unused surface:** ARCANE/BIOLOGICAL have no actuator; THERMAL/HYDROLOGICAL have no source or
   consumer.
10. **Observability:** G-02/G-04 close the largest gaps; Jade plain terrain remains a live
    limitation.

Recommended actions are listed in WP7 but none was applied, because they are owner decisions or
future refactors, not offline bug fixes.

---

## 11. Test, harness and build results

Full evidence: `OFFLINE_TEST_RESULTS.md`.

| Check | Exit | Result |
|---|---:|---|
| `./gradlew test` | 0 | **PASSED** — 185 XML files, 1,514 tests, 0 failures, 0 errors, 0 skipped |
| `./gradlew runOfflineVerification` | 0 | **PASSED** — 7 CSVs |
| `./gradlew build -x test` | 0 | **PASSED** — JAR + sources JAR |
| `sha256sum -c AWE_LIVE_MANIFEST.sha256` | 0 | **PASSED** — all listed files verified |

Artifacts:

| Artifact | SHA-256 |
|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `a9bb44742335a509f13e980ec7ff0ab666c867adae3de7b92ae8a3a7f626a57e` |
| `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `9c20c5c7b983bee20a07131ce6c8a9c784ee18af1a2e2fae8a5eeae911f31622` |

Live work was `NOT_RUN`; S3-B, G-11, G-14 and Jade plain-terrain rendering are `BLOCKED` on a live
session. Model/criterion changes are `NOT_APPLICABLE` (prohibited).

---

## 12. Files added or modified

### Production source

| File | Change |
|---|---|
| `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` | G-01 deposit/counter/reset; G-02 diagnostics |
| `src/main/java/com/utdmod/integration/UTDIntegrationActuation.java` | G-01 wiring after accepted sink |
| `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java` | G-02 command and chunkinfo lines |
| `src/main/java/com/utdmod/integration/jade/JadeSnapshotView.java` | G-03 GM/GD/GS |
| `src/main/java/com/utdmod/integration/jade/JadeSnapshotCodec.java` | G-03 codec/reconstruction |
| `src/main/java/com/utdmod/integration/jade/JadeTooltipModel.java` | G-03 coupling section |
| `src/main/java/com/utdmod/integration/jade/UTDJadePlugin.java` | G-03 block-entity/plain-block registration |
| `src/main/java/com/utdmod/experiment/SchedulerTelemetry.java` | **new** — G-04 helper |
| `src/main/java/com/utdmod/core/TickBudget.java` | G-04 snapshot caps/scheduled ticks |
| `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | G-04 `field_summary` scheduler block |
| `src/main/java/com/utdmod/integration/jade/UTDBlockServerDataProvider.java` | **new** — G-03 |
| `src/main/java/com/utdmod/integration/jade/UTDBlockClientTooltip.java` | **new** — G-03 |

### Tests

| File | Change |
|---|---|
| `src/test/java/com/utdmod/ecology/IntegrationDisturbanceWiringTest.java` | **new** — 4 G-01 tests |
| `src/test/java/com/utdmod/integration/jade/JadeIntegrationTest.java` | +4 G-03 coupling/registration tests |

### Build and offline harness

| File | Change |
|---|---|
| `build.gradle` | `runOfflineVerification` JavaExec task |
| `simulation_lab/reference/java/com/utdmod/reference/offline/OfflineVerificationHarness.java` | **new** — WP3–WP6 harness |

### Reports and evidence

All under `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/`:

`MASTER_REPORT.md`, `WP1_CLOSURE.md`, `THIRD_PARTY_INTEGRATION_AUDIT.md`,
`WP3A_ASPECT_CLASSIFICATION.md`, `WP3B_DECAY_VERIFICATION.md`,
`WP3C_ASPECT_RESPONSIBILITY.md`, `AWE3_MAGNITUDE_REPORT.md`,
`STRUCTURAL_INDEPENDENCE_REPORT.md`, `ANCIENTNESS_REPORT.md`, `CROSS_SYSTEM_CONSISTENCY.md`,
`OFFLINE_TEST_RESULTS.md`, `REMAINING_LIVE_CAMPAIGN_WORK.md`, `RESUME_HERE.md`,
`COVERAGE_SUMMARY.md`, `PROVENANCE_TABLE.md`, the five coverage matrices, and seven CSVs under
`evidence/`.

The generated `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` covers the final tree.

---

## 13. Remaining live campaign work

Full detail: `REMAINING_LIVE_CAMPAIGN_WORK.md`.

**Current blocker: S3-B full gate.** Rerun 4 confirmed the uniform-degradation fix but is not a
gate pass: first ground restoration was tick 2,168 against a 2,000-tick bound, the control was not
independent, and ancient was not observed. The prior `S3B_FINAL_GATE_CLEARANCE/` is invalid
evidence (`Regions=0`, mining timeouts, no censuses) and must not be cited or edited.

Remaining runtime work:

- S3-B full gate, then S3-C…S3-L.
- S4-A…S4-G scheduler/lifecycle, save/restart, chunk unload and dimensions.
- S5-A…S5-H companions, APIs, Jade, optional matrix, mobs and events.
- S6-A…S6-D endurance, performance, demonstration and live scheduler samples.
- G-11 diagnosis; G-13 observation/decision; G-14 four startup configurations.
- Jade plain-terrain rendering limitation.
- Owner decisions on modal decay units, S-channel default and OD-01 MSPT threshold.

No live evidence was produced or altered in this phase.

---

## 14. Exact next live action

**Run the S3-B full gate in a fresh disposable world with an independent control region.**

Preconditions and stop conditions are in `REMAINING_LIVE_CAMPAIGN_WORK.md` §2. The campaign owner
must explicitly authorize the live session. Do not launch Minecraft before that authorization.

**Do not restart from S1. Do not repeat completed offline investigations. Do not rerun criteria
already supported by sufficient evidence. Do not launch Minecraft until the campaign owner
explicitly authorizes the next live session.**

Resume point: `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/RESUME_HERE.md`.

---

## 15. Restrictions confirmed

- **No Minecraft launch:** no client, server, world join/modify, Baritone, campaign harness, live
  intervention or new live evidence.
- **No model change:** no `(A, M, D, B, S)` equation, substrate/ecological coefficient, threshold,
  decay rate, actuator probability/cooldown, region lifecycle rule, ancientness threshold, campaign
  acceptance criterion or stage definition changed.
- **No criterion change:** the campaign specification remains governing; offline results do not
  create a pass.
- **No evidence deletion or rewrite:** historical evidence is preserved; `S3B_FINAL_GATE_CLEARANCE/`
  was not edited.
- **No git mutation:** no commit, push, reset, clean, stash or revert. The pre-existing dirty tree
  is preserved.
- **Optional S channel:** not enabled by default.
- **Parameter-change suggestions:** reported separately in WP3-B/WP5/WP7 and
  `REMAINING_LIVE_CAMPAIGN_WORK.md`; none implemented.
