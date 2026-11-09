# Cursor Implementation Audit — Production vs `demo/hia`

**Audit date:** 2026-10-28  
**Auditor mode:** Read-only (no production/test/config/fixture/research edits during audit).  
**Only new artifact written:** this report.  
**Repository root:** `/home/lenovo/Git/new_world`  
**Primary research reference:** `demo/hia/`  
**Evidence hierarchy used:** production Java + tests run in this audit > Stage A–E reports > V9 Python probe > older labs.

---

## 1. Executive summary

Stages B1–E left a **real field-contract core** in production Java: sustained Memory qualification, Depth ledger with filtered A / abs-flow / aspect exposure, S neutral-0.5 with impulse/burst/recenter, B_local + Moore B_region, six-channel `AspectType`/`ModalState` with sparse field coupling, opt-in semantic telemetry + headless offline replay, and a MineRL Treechop **reward→forestry proxy** bridge.

That is **not** the same as “`demo/hia` is fully implemented and gameplay-validated.”

| Layer | Verdict |
|-------|---------|
| Core A/M/D/B/S equations + transport invariants | Largely **implemented and unit-tested** on the production `SubstrateState` / `FieldDerivative` path |
| Multi-aspect enum + persistence + API surface | **Implemented**; live gameplay sources incomplete; `modal_enabled=false` by default |
| Normalized `deepHistory` / full API snapshot contract | **Not implemented** as specified in `UTD_INTERPRETATION_AND_MULTI_ASPECT_API_V1.md` |
| Actuator / interpretation consumers of new semantics | **Partially implemented**; most actuators still use older semantics / raw field reads |
| Offline replay | **Implemented** but **not** equivalent to loaded-world integration |
| Live Minecraft / multiplayer / Gate 5 proof | **Not validated** |
| MineRL Treechop | Narrow treechop reward proxies only — **not** survival/mining/combat calibration evidence |
| V9 numeric parity | **Research-only**; no defensible coefficient equality claim |

**This audit’s Gradle run:** 228 tests across `tension` / `research` / `interpretation` / `replay` — **0 failures, 0 errors, 0 skipped** (forced `--rerun-tasks`). Field actuator suites were **outside** that filter and were not counted here.

---

## 2. Actual repository state and audit scope

### 2.1 Git / tree

| Item | Value |
|------|--------|
| Branch | `main` (tracks `origin/main`, **ahead 3**) |
| Working tree | **Dirty / large**: many modified `src/main/java/**`, untracked Stage A–E docs, `src/main/java/com/utdmod/replay/**`, `src/main/java/com/utdmod/api/**`, `demo/hia/`, MineRL tools/fixtures, plus unrelated `bin/`, analysis, parquet |
| Recent commits on branch tip | threshold docs; persistence/sleep-relief; TensionThresholds centralisation (pre-Stage-A–E bulk still largely uncommitted) |
| Disk | `/dev/sda3` ~460G, **~124G free** at audit time |
| MineRL zip | `data/minerl_minimal/MineRLTreechop-v0.zip` present (~1.51 GB); MD5 `f7c0c4e6708c518a0eaf98b48f353661` **OK** |

**Audit implication:** conclusions refer to **on-disk working-tree sources**, not solely to the last three commits on `origin`. Reviewers must treat Stage B–E Java as present locally but not necessarily pushed/committed.

### 2.2 Research files inspected (`demo/hia/`)

Verified present (non-exhaustive but primary):

- `UTD_FIELD_CONTRACT_AND_COUPLING_V1.md`
- `UTD_INTERPRETATION_AND_MULTI_ASPECT_API_V1.md`
- `UTD_FIELD_IMPLEMENTATION_GATES_V1.md`
- `UTD_HYBRID_RICH_FIELD_PROBE_V9_RESULTS.md` + `utd_hybrid_rich_field_probe_v9.py` / CSVs / gate JSON
- Multi-aspect follow-on gates V3–V7, spatial probes V2–V6
- Bundle copy under `UTD_FIELD_CONTRACT_RESEARCH_BUNDLE_V9/`
- Handoff: `demo/CODEX_CURSOR_UTD_SUBSTRATE_IMPLEMENTATION_HANDOFF.md`

### 2.3 Implementation reports inspected (`docs/implementation/`)

- `FIELD_CONTRACT_GAP_REPORT_STAGE_A.md`
- `FIELD_CONTRACT_STAGE_B1_REPORT.md` … `STAGE_E_REPORT.md`
- `field_contract_stage_e_gates.json`

These reports were treated as **claims to verify**, not as proof.

### 2.4 Scope limits

- Did **not** launch Minecraft or a dedicated server.
- Did **not** extract the full MineRL archive (sampled via zipfile + existing `sample/` and converter).
- Did **not** re-run `com.utdmod.field.*` actuator tests in the counted suite (they exist on disk; see §5).
- Did **not** execute V9 Python probe in this audit.

---

## 3. Complete traceability matrix

Statuses used only as specified in the audit brief.

### A. Field dynamics A/M/D/B/S

| Requirement | Research contract | Actual production implementation | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| A impulse + S attenuation | `E_eff = E*(1-γ_S S)`; fast decay | `FieldDerivative.computeUnified` uses `effectiveExternal = external * (1 - sResistanceRho * S)`; dissipation quadratic in A | `StructuralResistanceTest.resistanceAttenuatesInput`; `StageEAcceptanceGateTest.oneMiningAction…`; `FieldContractDynamicsTest` | **Implemented and tested** | Wall-clock seconds vs Minecraft still uncalibrated |
| A isolated vs sustained | One event brief; repeated overlap | Impulses via `ChunkTensionData.addInstantaneousImpulse` → consume on integrate | Stage E one vs sustained/sparse scenarios | **Implemented and tested** (offline/unit) | Live session evidence absent |
| Integration cadence / dt | Explicit units; align with probe carefully | Live: every **5** server ticks (`TensionServerTick`); Euler `ParameterSet.INTEGRATION_DT_SECONDS = 0.25` per step | Cadence visible in `TensionServerTick`; dt constant in `ParameterSet` | **Implemented, insufficiently tested** | No test asserts 5-tick cadence; offline replay steps **every logical tick = one Euler step**, not 5 MC ticks |
| M sustained timer + ramp | `q_M`, `T_qual`, `T_ramp`; reset on gap | `SubstrateState.applyUnifiedFieldStep` increments/resets `memoryTimerSeconds`; `rampGate` → `FieldStepContext.memoryFormationGate` | `FieldContractDynamicsTest` brief/sustained/interrupted | **Implemented and tested** | Aspect modulation of M formation **not** in `computeMemoryFormation` (contract allows modest aspect modulation) |
| M decay minutes-scale | Medium timescale | `computeMemoryDecayRate` + forgetting factors in `FieldDerivative` | Decay covered indirectly; Stage E recovery ordering | **Implemented, insufficiently tested** | No calibrated wall-clock “minutes” assertion vs V9 |
| D filtered A + abs flow ledger | `L_D` from `E_A`, M, `E_abs_flow`, aspects, org, B | Ledger terms in `FieldDerivative`; exposures LPF in `SubstrateState`; abs flow from `SubstrateTransport.computeAbsoluteThroughput` in `integrateAllSubstrateStates` | `FieldDepthDynamicsTest` (incl. abs-flow / capacity); Stage E sparse/long | **Implemented and tested** | Multi-chunk corridor in **live** world not validated |
| D capacity non-erasure | `D_max(M)` must not clamp D down | `growthFactor = max(0, 1 - D/Dmax)` multiplies **positive** ledger only | `FieldDepthDynamicsTest` capacity non-erasure | **Implemented and tested** | — |
| D sparse without M | Sparse builds D | Gate/filter path allows ledger without M qualification | `FieldDepthDynamicsTest`; Stage E sparse | **Implemented and tested** | Numeric rates ≠ V9 hours-to-D |
| S neutral 0.5 | Neutral equilibrium | Default / missing NBT → 0.5; `sNeutral` | `StructuralResistanceTest.sInitializesToNeutral`, `oldSaveWithoutSLoadsNeutral` | **Implemented and tested** | — |
| S impulse + burst damage | Separate impulse & burst-rate loss | `impulseLoss`, `rateLoss` from `ctx.discreteImpulse` / `burstEwma` | `sharpImpulseDamagesSMoreThanTinyPulses` | **Implemented and tested** | Burst EWMA live behaviour under gameplay rates uncalibrated |
| S elevated rebuild gate | Build >0.5 needs stable low-burst A + M/D | `organizationBuild * stabilityFormationGate * coherenceGate` | Negative: `mAndDAloneDoNotRaiseSAboveNeutral` | **Partially implemented** / **Implemented, insufficiently tested** | **No positive unit test** found that S rises **above 0.5** under stable drive (V9 had S≈0.701). Burst tests often set `sBuildGain=0` |
| S passive recenter to 0.5 | Not to 1.0 | `recenter = -(S - sNeutral) * sRecenterRate` (~6h scale in comment) | Covered by M/D-alone / restore tests | **Implemented and tested** | Hours-scale recenter not exercised in short tests |
| B_local vs B_region | Explicit separation | `dB` local drive + pull to `ctx.regionalBaselineTarget`; `RegionalBaseline.persistentContribution` excludes A | `RegionalBaselineTest`; B3 report claims | **Implemented and tested** (unit) | Production region manager ≠ Moore radius only; unload policy tested as skip-null neighbors, not full RegionManager lifecycle |
| Bounds / long-run finite | Documented ranges | Clamps via `v2ClampMax`; S in [0,1] | `allStatesRemainFiniteAndBounded`; Stage E long mine | **Implemented and tested** | Loaded-world stress absent |

### B. Transport and spatial coupling

| Requirement | Research contract | Actual production | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| Pairwise net-flux conservation | Sum ≈ 0 before local modifiers | `SubstrateTransport.computePairwiseNetFlux` | `TransportConservationTest.pairwiseProductionFlux_graphSumConservedOn3x3`; antisymmetry | **Implemented and tested** | — |
| Intentional non-conservative incoming | Document A-sink / depth modifiers | `applyLocalIncomingModifiers` / `computeIncoming` | `localIncomingModifiersBreakGraphSum` | **Implemented and tested** | — |
| Abs throughput for Depth | Inbound/outbound must not cancel | `computeAbsoluteThroughput` | `FieldDepthDynamicsTest` abs-flow case | **Implemented and tested** | Offline replay defaults abs-flow=0 (single cell) |
| Unloaded neighbors | Deterministic skip | `lookup` null → skip; regional Moore skips missing | Documented in `RegionalBaseline`; transport continues over loaded only | **Implemented, insufficiently tested** | No Minecraft unload/reload integration test |
| Spatial stencil richness | Keep Laplacian/gradient/curvature | `SpatialStencil.fromChunkNeighbors` in live integrate | Parity/stencil tests exist historically | **Implemented and tested** (unit/lab) | Offline replay uses **empty** stencil |

**Distinction (required):** pairwise flux conservation ≠ conservation of the full field after A-sink, depth scaling, local dissipation, impulses, and aspect coupling. Production documents this split; tests cover both sides.

### C. Multi-aspect system

| Requirement | Research contract | Actual production | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| Six channels | industrial/thermal/arcane/entropic/biological/hydrological | `AspectType`: EXTRACTIVE, COMBATIVE, THERMAL, ARCANE, BIOLOGICAL, HYDROLOGICAL | `MultiAspectApiTest.sixChannelsAreIndependent` | **Implemented and tested** (state object) | Naming: EXTRACTIVE↔industrial, COMBATIVE↔entropic |
| Distinct signatures / equal aggregate | Different vectors distinguishable | `ModalState` + `ModalInterpretationEngine` | `MultiAspectApiTest`; `OfflineFieldReplayTest.equalAggregate…` | **Implemented and tested** | Requires `modalEnabled` / modal path in live game |
| Zero exposure → zero coupling | Sparse coupling | Depth/A/B aspect terms use exposure; zero → zero contribution in tests | `aspectExposureRaisesDepthLedgerWithoutChangingZeroCase` | **Implemented and tested** | — |
| Persist + migrate v1→v2 | Legacy extractive/combative | `ModalState` NBT v2 | `v1NbtMigratesExtractiveCombative`; `v2RoundTrip…` | **Implemented and tested** | — |
| Event API validate + no force-load | Bounded sink | `SubstrateEvent` / `Validator` / `Sink` (comments + validate) | `eventValidatorRejectsMalformedInputs` | **Implemented and tested** (API unit) | No third-party adapter demo end-to-end in-game |
| Gameplay sources per channel | Each channel mapped | See §4.3 source table | Wiring inspection | **Partially implemented** | THERMAL & HYDROLOGICAL **never nonzero** in `AspectContributionTable`; generic `applyLocalPerturbation` **does not** apply aspect vectors |
| Default modal off | Safe migration | `UTDConfig.modalEnabled=false`; properties `modal_enabled=false` | Config + `ChunkTensionData` skips modal integrate | **Implemented and tested** (config path) | Actuators that need aspects stay dark unless enabled |

### D. Interpretation and actuators

| Requirement | Research contract | Actual production | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| Flow event→field→interpretation→actuator | Documented pipeline | Events → impulses/modal → `integrateAllSubstrateStates` → `InterpretationService` → actuators | Code path exists | **Partially implemented** | Not one Gate-5 consumer using `deepHistory`+industrial+stability |
| Normalized `deepHistory` | `clamp(D/D_REFERENCE,0,1)` | **Absent** from `SubstrateSemantics` / engines searched | Grep: only in `demo/hia` docs | **Not implemented** | Gate 3/5 blocker for API consumers |
| Ecological / stability semantics | Present in API sketch | `SubstrateInterpretationEngine` computes ecologicalStress, environmentalStability, etc. | `InterpretationEngineTest` | **Implemented and tested** (engine unit) | Not versioned schema as in API doc; no `aspectSignature` on `SubstrateSemantics` (modal separate) |
| Mob actuator | History-sensitive | `MobBehaviorActuator` uses interpretation + COMBATIVE modal boost if present | `MobBehaviorActuatorTest`, `MobModalModifierTest` (not in audit filter run) | **Implemented, insufficiently tested** vs contract | Depends on modalEnabled for aspect branch |
| Resource regen | Depth/memory/A driven | `ResourceRegenerationActuator` reads substrate + extractive bias | `ResourceRegenerationActuatorTest` | **Implemented, insufficiently tested** | Live cooldown/cadence not audit-validated |
| Grass wear / village / settlement | Spatial semantics | GrassWear uses road/corridor semantics; Village/Settlement actuators present | Field tests on disk | **Partially implemented** | No GrassWear test file found; Gate 5 demo absent |
| Storms | Field-driven weather | `StormManager` comment: **no longer generates weather**; diagnostics only | Code inspection | **Not implemented** (as weather actuator) / **Partially** (diagnostics) | Contract Gate 5 weather not met |
| HUD | Field visibility | `TensionHud` shows A/M/D and EXT/CMB modal lines | Client code | **Implemented, insufficiently tested** | Client-only; not in headless suites |

### E. Persistence / lifecycle

| Requirement | Research contract | Actual production | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| Persist A/M/D/B/S + timers + exposures | Versioned | `ChunkTensionData` NBT: timers, `sActivationExposure`, `sFlowExposure`, `fieldContractVersion=2` | `ChunkTensionPersistenceTest`; Structural S restore | **Implemented and tested** | Isolated NBT object tests ≠ full world reload session |
| Modal persist | Six channels + exposures | Modal NBT v2 | `ModalPersistenceTest`; MultiAspect migration | **Implemented and tested** | — |
| Unload skip | Deterministic | Integrate skips `!world.isChunkLoaded` | Code path | **Implemented, insufficiently tested** | No dedicated unload/reload game test |
| Multiplayer authority | Server authoritative | Server tick + sync packets exist | Code | **Not verified** (live) | Duplicate event / clock policy not proven |
| Duplicate event policy | Documented | Not found as explicit idempotency layer | — | **Not implemented** / **Not verified** | API contract requirement open |

### F. Semantic telemetry + offline replay

| Requirement | Research contract | Actual production | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| Opt-in default off | No network/chat/identity/raw input | `semantic_telemetry_enabled=false`; `SemanticTelemetry` no-op when disabled; meta flags false | `OfflineFieldReplayTest` opt-in on/off | **Implemented and tested** | **Not wired** into `ChunkTensionData.integrateAllSubstrateStates` (live field path does not call `SemanticTelemetry`) |
| Schema + snapshots | Versioned records | `SemanticTelemetrySchema.VERSION=1`; field/aspect maps | Replay tests | **Implemented and tested** | Rotating on-disk writer still deferred (Stage D report) |
| Offline replay production dynamics | Same equations | Calls `SubstrateState.applyUnifiedFieldStep` + optional `ModalState` | Determinism + scenarios | **Implemented and tested** | **Diverges** from live: zero stencil, zero transport/abs-flow unless supplied, no regional Moore, no 5-tick cadence, no actuators, no impulses buffer / mining-rate decay |
| Scenario catalogue | Survival catalogue | Idle, mining variants, combat, ritual+recovery, equal-aggregate | `ScenarioCatalog` + Stage E tests | **Implemented and tested** | Synthetic only; marked distinct from live |
| Compare scenarios | Controlled | Equal-aggregate industrial vs arcane | OfflineFieldReplayTest | **Implemented and tested** | — |

### G. MineRL Treechop

| Requirement | Research contract / handoff | Actual | Test/evidence | Status | Remaining gap |
|---|---|---|---|---|---|
| Use public data only where mapping valid | Reward/state ≠ Depth coefficients | Converter maps `reward>0` → `FORESTRY_LOG_ACQUIRED` @ `0.0085` | `tools/minerl_treechop_to_semantic.py`; fixture; `MineRLSemanticBridgeTest` | **Partially implemented** (proxy bridge) | Constructed semantic approximation, not block-break truth |
| Preserve uncertainty | Tag inferred vs observed | JSON fields `certainty`, `calibrate_coefficients=false`; **loader ignores certainty** (does not propagate into `SemanticReplayEvent`) | Fixture inspection | **Partially implemented** | Uncertainty not a first-class Java event field; replay treats all loaded perturbations equally |
| Attack holds | Not successful events | Omitted by default; optional mag=0 rows | Converter | **Implemented and tested** (by omission policy) | — |
| Temporal structure | Preserve intervals | Tick = MineRL step index | Fixture ticks | **Implemented, insufficiently tested** | Step≠MC tick proven; no wall-clock alignment test |
| General survival claims | Forbidden overclaim | Treechop-only | This audit | **Research-only** / N/A | Must not use for mining/combat/ritual/thermal calibration |

---

## 4. Production source-file map

### 4.1 Core field path

| Concern | Location |
|---------|----------|
| Derivatives A/M/D/B/S | `com.utdmod.tension.FieldDerivative#computeUnified` |
| Memory formation helper | `FieldDerivative#computeMemoryFormation` (A/B/D only — **no aspect arg**) |
| Timers, LPF exposures, Euler | `com.utdmod.tension.SubstrateState#applyUnifiedFieldStep` |
| Step context gates | `com.utdmod.tension.FieldStepContext` |
| Coefficients / `INTEGRATION_DT_SECONDS=0.25` | `com.utdmod.tension.ParameterSet` |
| Live integrate + transport + regional B + aspectExposure | `com.utdmod.tension.ChunkTensionData#integrateAllSubstrateStates` |
| Cadence every 5 ticks | `com.utdmod.core.TensionServerTick` (~L111–114, `tickSubstrate`) |
| Pairwise / abs / incoming | `com.utdmod.tension.SubstrateTransport` |
| B_region estimator | `com.utdmod.tension.RegionalBaseline` |
| Mining/forestry/combat magnitudes | `com.utdmod.tension.ChunkTensionManager` |
| Event hooks | `com.utdmod.event.TensionEvents` |
| Research bridge | `com.utdmod.research.ResearchPerturbationBridge` |

### 4.2 Aspects / API

| Concern | Location |
|---------|----------|
| Channels | `com.utdmod.tension.AspectType` |
| State + NBT | `com.utdmod.tension.ModalState` |
| Contribution vectors | `com.utdmod.research.AspectContributionTable` |
| External event API | `com.utdmod.api.SubstrateEvent`, `SubstrateEventValidator`, `SubstrateEventSink` |
| Modal interpretation | `com.utdmod.interpretation.ModalInterpretationEngine`, `ModalSemantics` |
| Field interpretation | `com.utdmod.interpretation.SubstrateInterpretationEngine`, `SubstrateSemantics` |
| Config flags | `com.utdmod.config.UTDConfig` (`modalEnabled`, `semanticTelemetryEnabled`); `src/main/resources/utd-mod-config.properties` |

### 4.3 Aspect gameplay source inventory (critical)

| Channel | Table nonzero for | Live aspect apply path | Verdict |
|---------|-------------------|------------------------|---------|
| EXTRACTIVE / industrial | MINING, DEEP_MINING*, FORESTRY, BULK_BUILD* | `applyMiningPerturbation` / `applyForestryPerturbation` when `modalEnabled` | **Operational if modal on** for mining/forestry |
| COMBATIVE / entropic | COMBAT, PORTAL* | `applyCombatPerturbation` when modal on | **Operational if modal on** for combat |
| ARCANE | ENCHANT*, RITUAL* | Table only; `applyLocalPerturbation(ENCHANT/…)` injects **impulse only**, **no** `AspectContributionTable.applyAll` | **Enum + table, weak/no aspect injection** |
| BIOLOGICAL | FORESTRY (0.03), SLEEP* | Forestry path applies; sleep via generic local → **no aspect apply** | **Partial** |
| THERMAL | **always 0** in table | None | **No meaningful gameplay source** |
| HYDROLOGICAL | **always 0** | None | **No meaningful gameplay source** |

\*Types marked with asterisk appear in `AspectContributionTable` and/or `TensionEvents`, but **generic** `ResearchPerturbationBridge.applyLocalPerturbation` never calls `AspectContributionTable`. Ritual paths observed write `TensionActivityLedger.addRitual` (diagnostics attribution), **not** substrate modal channels.

### 4.4 Telemetry / replay / MineRL

| Concern | Location |
|---------|----------|
| Opt-in buffer | `com.utdmod.replay.SemanticTelemetry` |
| Offline runner | `com.utdmod.replay.OfflineFieldReplay` |
| Fixtures | `SemanticReplayFixtureLoader`; `src/test/resources/replay/*.jsonl` |
| Scenarios | `com.utdmod.replay.ScenarioCatalog` |
| MineRL converter | `tools/minerl_treechop_to_semantic.py` |
| Forestry mag justification | Matches `ChunkTensionManager.addForestryTension` matureTree `0.0085` |

### 4.5 Actuators (consumers)

| Actuator | Primary inputs observed |
|----------|-------------------------|
| `MobBehaviorActuator` | Interpretation intents + COMBATIVE modal intensity |
| `ResourceRegenerationActuator` | A/M/D + extractive modal bias |
| `GrassWearActuator` | `roadFormationTendency` / `corridorStrength` |
| `VillageActuator` / `SettlementStructureActuator` | Interpretation-driven (tests on disk) |
| `StormManager` | Ambience/diagnostics; weather generation disabled in comments |
| `TensionHud` | Client sync of tension + extractive/combative display |

---

## 5. Test results from this audit

### 5.1 Command executed

```bash
cd /home/lenovo/Git/new_world && \
./gradlew test --rerun-tasks \
  --tests 'com.utdmod.tension.*' \
  --tests 'com.utdmod.research.*' \
  --tests 'com.utdmod.interpretation.*' \
  --tests 'com.utdmod.replay.*' \
  --console=plain
```

Gradle filter syntax is valid for this project (Fabric Loom 1.4.6 / Gradle 8.6).

### 5.2 Result (this audit — not a prior report)

| Metric | Value |
|--------|-------|
| Exit status | **0 (BUILD SUCCESSFUL)** |
| Duration | ~15s |
| Tests (JUnit XML aggregate for filtered packages) | **228** |
| Failures | **0** |
| Errors | **0** |
| Skipped | **0** |
| By package | tension 182 / research 26 / interpretation 11 / replay 9 |

### 5.3 Not run in this audit’s counted command

- `com.utdmod.field.*` (actuator tests exist: Mob*, ResourceRegen*, Settlement*, Village*)
- `com.utdmod.core.*`, `com.utdmod.experiment.*` (present on disk)
- Full `./gradlew test` (entire project)
- In-game / multiplayer / performance profiling
- V9 Python probe

### 5.4 What passing proves vs does not prove

**Proves:** deterministic unit/offline behaviour of production field equations, transport invariants, modal persistence/API, and synthetic/MineRL-fixture replay under headless assumptions.

**Does not prove:** loaded-world correctness, actuator balance, multiplayer sync, coefficient calibration, or that Java matches V9 numeric trajectories.

---

## 6. Confirmed implementation achievements

1. **Memory qualification + ramp + interrupt reset** on production `SubstrateState` path with dedicated tests.
2. **Depth explicit ledger** with filtered activation, absolute throughput, aspect exposure term, capacity non-erasure.
3. **S contract structure:** neutral 0.5, impulse/burst damage, stability-gated build term, passive recenter; attenuation of external input only.
4. **B_local + B_region** with A excluded from regional persistent contribution; unload neighbors skipped.
5. **Transport:** pairwise conservation tested; incoming modifiers explicitly non-conservative and tested as such.
6. **Six-aspect state machine** with NBT migration and equal-aggregate distinguishability offline.
7. **API sketch materialized** as `SubstrateEvent` + validator + sink (no force-load in sink implementation).
8. **Opt-in semantic telemetry + OfflineFieldReplay + ScenarioCatalog + Stage E acceptance tests.**
9. **MineRL Treechop converter** with reward-confirmed mapping and explicit non-calibration flags; MD5 verified this audit.

---

## 7. Incomplete, weakly tested, or contradictory requirements

1. **`deepHistory` / versioned interpretation snapshot API** — specified in `demo/hia`, **missing** in production `SubstrateSemantics`.
2. **Positive elevated-S formation** — equation present; **no test** found asserting S > 0.5 after stable drive (V9 Gate-style check incomplete in Java).
3. **Aspect gameplay wiring hole** — `applyLocalPerturbation` ignores `AspectContributionTable`; enchant/portal/sleep/bulk/deep_mining/ritual do not populate aspects as the table suggests.
4. **THERMAL / HYDROLOGICAL** — enum + decay only; **zero** contribution vectors.
5. **`modal_enabled=false` default** — aspect couplings and modal actuators inactive unless operators opt in.
6. **Offline vs live divergence** — replay is single-cell Euler without transport/stencil/5-tick policy; must not be labelled live validation.
7. **SemanticTelemetry not hooked** into live `integrateAllSubstrateStates` (ExperimentLogger snapshots are separate).
8. **Gate 5 gameplay proof** — no reproducible in-game video/session evidence in this checkout.
9. **Gate 6 performance / region membership under load** — only soft single-chunk smoke (`StageEAcceptanceGateTest.performanceSmokeTenThousandSteps`).
10. **V9 coefficient / hour-scale Depth** — research-only; Java rates not shown equal to V9 3h/12h figures.
11. **Storm weather actuator** — effectively retired relative to older expectations.
12. **Working tree not committed** — implementation exists locally; remote/`origin` may not reflect Stage B–E.

---

## 8. MineRL data and semantic-bridge limitations

### 8.1 What the archive contains

Per sampled demo `rendered.npz` keys: `reward`, movement booleans, `action$attack`, `action$camera`.  
`metadata.json`: success, duration_ms/steps, total_reward, stream_name, video frame count.  
`recording.mp4`: video (not used by converter).  
~210 demos in zip listing.

### 8.2 What the converter does

- Reads reward + optionally attack.
- Emits one forestry-scale event per reward **unit** at tick=step index.
- Tags uncertainty in JSON; sets `calibrate_coefficients=false`.
- Ignores movement/camera/video; does not invent combat/mining/ritual/thermal.

### 8.3 What `MineRLSemanticBridgeTest` proves

- Classpath fixture loads; magnitudes > 0; source id prefix; replay runs without crash and shows Activation/extractive activity somewhere.
- Fixture total impulse stays forestry-scale.

### 8.4 What it does **not** prove

- Successful block breaks, chunk positions, multi-chunk corridors, combat, mining stone, rituals, thermal/arcane/biological systems.
- Correct Depth/S coefficients.
- That attack-hold rates should move Depth (explicitly forbidden).
- Human “survival” behaviour distributions beyond **treechop reward timing**.

**Usable for next phase:** reward-timed extractive/forestry **proxy pulse trains** with provenance tags; attack-rate **summary statistics** as activity-density characterization only.

---

## 9. Runtime, calibration, performance, multiplayer gaps

| Level | Evidence available? |
|-------|---------------------|
| 1. Unit equations | **Yes** (this audit) |
| 2. State integration + persistence objects | **Yes** |
| 3. Offline replay | **Yes** (with documented omissions) |
| 4. Loaded-world runtime | **Code exists; not validated here** |
| 5. Live Minecraft gameplay | **No** |
| 6. Multiplayer + performance | **No** (soft microbench only) |

Calibration: wall-clock timescales of A/M/D/S vs intended seconds/minutes/hours remain **open**. Do not copy V9 coefficients without mapping `INTEGRATION_DT_SECONDS=0.25` and 5-tick cadence.

---

## 10. Prioritized remaining work

1. **Fix aspect wiring consistency:** either apply `AspectContributionTable` inside `applyLocalPerturbation` (and ritual) or delete misleading table entries; document THERMAL/HYDROLOGICAL as stub.
2. **Add positive S>0.5 stable-formation test** on production path.
3. **Implement `deepHistory` (+ versioned semantic snapshot fields)** without silently rescaling raw D for old actuators.
4. **Wire or clearly separate** live `SemanticTelemetry` vs `ExperimentLogger`; keep opt-in.
5. **Replay fidelity options:** optional multi-chunk transport/stencil mode matching `integrateAllSubstrateStates`.
6. **Baseline offline perturbation harness** with provenance classes (observed / reward-confirmed / inferred / synthetic).
7. **Sensitivity sweeps** before changing `ParameterSet` gains.
8. **Gate 5 live checklist execution** with recorded JSONL (manual procedure already in Stage E report).
9. **Commit/review hygiene:** Stage B–E sources are large uncommitted surface area.

---

## 11. Separation of evidence classes

| Class | Contents |
|-------|----------|
| **Production implementation** | Java under `src/main/java/com/utdmod/{tension,api,replay,research,interpretation,field,event,core,…}` as audited |
| **Offline research** | `demo/hia` V9 probe/CSVs; Stage D/E synthetic scenarios; MineRL→JSONL proxies |
| **Live-game evidence** | **None collected in this audit** |

Stage A–E markdown reports are **implementation notes**, not independent validation of live behaviour.

---

## 12. Handoff for next Codex phase (propose only — do not execute)

### Phase name

**Evidence-driven behavioural perturbation & calibration prep (post-audit).**

### Scope (ordered)

1. Resolve audit mismatches in §7 items 1–3 (aspect wiring, elevated-S test, `deepHistory` stub or real normalized output).
2. Freeze a **reproducible offline baseline** JSONL set (synthetic catalogue + Treechop reward-confirmed fixture) with schema fields: `provenance ∈ {synthetic, minerl_reward_confirmed, inferred, live_utd}`, `certainty`, `calibrate_coefficients`.
3. Build perturbation scenarios that **only** claim what data supports:
   - Treechop: alter **inter-reward intervals** / burstiness of reward-confirmed pulses (not attack holds as Depth drivers).
   - Synthetic: equal-aggregate aspect flips; sparse vs sustained mining catalogue.
4. Compare baseline vs perturbed trajectories for A/M/D/B/S + applicable aspects; report deltas with uncertainty tags.
5. Sensitivity analysis on a **small** coefficient set before any production `ParameterSet` edit.
6. Add/extend tests for any behaviour change.
7. Separate **live Minecraft validation SOP** (Stage E checklist) — out of band from offline perturbation.

### Acceptance criteria

- Audit §7 P0 gaps closed or explicitly deferred with owner.
- Perturbation runner refuses to treat attack-hold density as Depth ground truth.
- Every imported event retains provenance; reports separate **observed / confirmed / inferred / synthetic**.
- No V9 coefficient paste without dt/cadence mapping note.
- Offline results never labelled “live validated.”
- Clear go/no-go for live session instrumentation.

### Explicit non-goals for that phase

- Downloading VPT/BASALT unless Treechop+synthetic cannot answer the stated temporal question.
- Claiming Treechop as general human survival.
- Tuning coefficients for dramatic plots.

---

## Appendix A — Numerical contract evidence map

| Behaviour | Unit eq | Persist | Offline replay | Loaded world | Live MC | MP/perf |
|-----------|---------|---------|----------------|--------------|---------|---------|
| One vs sustained | Yes | Partial | Yes | Code only | No | No |
| Sparse vs sustained | Yes | — | Yes | Code only | No | No |
| Recovery ordering | Yes | — | Partial | Code only | No | No |
| Burst vs plateau S | Yes | — | — | Code only | No | No |
| Elevated S rebuild | Equation only | — | — | — | No | No |
| Depth without M | Yes | — | Partial | Code only | No | No |
| Depth abs throughput | Yes | — | Weak (often 0) | Code only | No | No |
| Regional vs local B | Yes | Partial | Weak | Code only | No | No |
| Equal-aggregate aspects | Yes | Yes | Yes | Needs modal on | No | No |
| Long-run bounds | Yes | — | Yes | No | No | Soft smoke |

## Appendix B — V9 qualitative comparison (non-numeric)

| V9 check | Java status |
|----------|-------------|
| Single event negligible D | Aligned (tested) |
| Sparse M low, D grows | Aligned (tested) |
| Corridor abs-flow D | Aligned in unit transport/Depth tests; not offline default |
| Sustained M forms | Aligned (tested) |
| M/D without A no elevated S | Aligned (tested) |
| Sharp burst damages S more | Aligned (tested) |
| Stable activity forms S>0.5 | **Equation present; positive test missing** |
| Equal aspect sums distinct | Aligned offline |
| Pairwise transport conservative | Aligned |
| Six channels bounded | State yes; gameplay sources incomplete |

**No quantitative claim** that Java reaches V9’s `D≈0.129 @ 3h` or `S≈0.701` under analogous drive: dt, gains, and spatial setups differ.

---

*End of audit. Reviewers should be able to walk each matrix row to a path, test name, gap, or research-only artifact as required by the completion criterion.*
