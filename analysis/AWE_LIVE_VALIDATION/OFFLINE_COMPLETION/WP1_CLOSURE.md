# WP1 — Gap Closure (G-01 … G-14)

**Date:** 2026-11-30 (UTC)
**Phase:** Offline completion only — no Minecraft process was started.
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (no git mutation performed)
**Rule:** no equation, coefficient, threshold, rate or acceptance criterion changed.

Verdict vocabulary (exactly one per gap):
`FIXED_AND_TESTED`, `FIXED_BUT_NOT_FULLY_VERIFIED`, `REMAINS_UNRESOLVED`,
`RUNTIME_ONLY`, `NO_LONGER_APPLICABLE`.

## 1. Verdict table

| ID | Gap | Verdict | Basis |
|---|---|---|---|
| G-01 | Integration actuation did not feed ecological `localDisturbance` | **FIXED_AND_TESTED** | `RegionEcologyManager.applyIntegrationDisturbance` + `recordIntegrationDisturbance`; wired in `UTDIntegrationActuation.submit`; 4 new offline tests |
| G-02 | GM/GD not observable; S2-C control not constructible | **FIXED_BUT_NOT_FULLY_VERIFIED** | `couplingDiagnostics`, `/utdserver coupling`, chunkinfo lines implemented and compiled; requires a live `ServerWorld`/region to exercise |
| G-03 | Jade entity-only; no block target or coupling field | **FIXED_AND_TESTED** (plain-block data path **RUNTIME_ONLY**) | Block-entity provider, plain-block component, GM/GD/GS fields; 4 new offline codec/tooltip/registration tests |
| G-04 | S6-D scheduler/workload telemetry absent | **FIXED_BUT_NOT_FULLY_VERIFIED** | `SchedulerTelemetry` + `field_summary` emission + `TickBudget` caps implemented and compiled; live sample requires a server |
| G-05 | `AWE_LIVE_MANIFEST.sha256` absent | **FIXED_AND_TESTED** | Manifest generated after evidence was final, then independently verified (`sha256sum -c`) |
| G-06 | Item-level coverage matrices absent | **FIXED_AND_TESTED** | Five matrices under `OFFLINE_COMPLETION/` |
| G-07 | Shutdown exports fail if session dir disappears | **FIXED_AND_TESTED** | Prior fix + `shutdownExportsAreRecreatedWhenRunDirectoryWasRemoved` |
| G-08 | Cover-sheet export dereferences null server | **FIXED_AND_TESTED** | Prior fix, null guard |
| G-09 | Campaign identity absent from telemetry | **FIXED_AND_TESTED** | Prior fix + `campaignContextIsRecordedOnlyWhenSupplied` |
| G-10 | No offline evidence evaluator | **FIXED_AND_TESTED** | `EvidenceEvaluator` + 18 tests + offline audit CLI |
| G-11 | Final-gate harness `Regions=0` / mining timeouts | **RUNTIME_ONLY** | Cannot be reproduced or diagnosed without launching the client/server; see §4 |
| G-12 | No single provenance table | **FIXED_AND_TESTED** | `PROVENANCE_TABLE.md` now records UTD, JustQuests, Scriptor, Jade, Architectury, Fabric API and Baritone hashes |
| G-13 | S2-D “no artificial rectangular edges” not demonstrated | **REMAINS_UNRESOLVED** | Requires a live observation or an owner-accepted boundary interpretation; not changed offline |
| G-14 | S5-D missing 4 of 8 configurations | **RUNTIME_ONLY** | Configuration matrix requires separate server starts; see `REMAINING_LIVE_CAMPAIGN_WORK.md` |

Summary: **9 FIXED_AND_TESTED** (G-01, G-03, G-05, G-06, G-07, G-08, G-09, G-10, G-12),
**2 FIXED_BUT_NOT_FULLY_VERIFIED** (G-02, G-04), **1 REMAINS_UNRESOLVED** (G-13),
**2 RUNTIME_ONLY** (G-11, G-14), **0 NO_LONGER_APPLICABLE**. Counts total 14. G-03’s plain-block
rendering sub-item is separately RUNTIME_ONLY and does not change G-03’s main verdict.

---

## 2. Code evidence

### G-01 — ecological history wiring

- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java`
  - `public static void recordIntegrationDisturbance(ServerWorld, ChunkPos, double)` at line 654.
    Returns early for null world/chunk or non-positive magnitude. Resolves the containing region;
    if no region exists it returns without inventing one.
  - `static void applyIntegrationDisturbance(LocalEcologyState, double)` at line 674. Converts the
    bounded magnitude with `DisturbanceInterpreter.clamp(magnitude / REFERENCE, 0, MAX_PER_STEP)`,
    calls `local.addDisturbance(energy, null)` (untyped, because the integration API has no activity
    type), and increments `integrationDisturbanceUpdates`.
- `src/main/java/com/utdmod/integration/UTDIntegrationActuation.java` line 105: after
  `SubstrateEventSink.apply` reports `applied`, `submit` calls `recordIntegrationDisturbance`.
- Tests: `src/test/java/com/utdmod/ecology/IntegrationDisturbanceWiringTest.java`
  - reference magnitude → 1.0 energy in both `localDisturbance` and `freshDisturbance`, counter +1;
  - zero/negative/NaN → no state change and counter unchanged;
  - 1e9 magnitude → clamped to `MAX_PER_STEP = 2.0`;
  - five repeated actuations → counter +5 and still bounded.
- **Not changed:** no regional counter was created; a chunk without a region still receives no
  deposit.

### G-02 — coupling observability

- `RegionEcologyManager.couplingDiagnostics(ServerWorld, ChunkPos)` returns a read-only map:
  `available`, `litter`, `soilMaturity`, `tree`, `shrub`, `habitatComplexity`, `organicMemoryForcing`,
  `structuralDepthForcing`, `structuralResistanceForcing`.
- `/utdserver coupling [x z]` and `[UTD-CHUNK-COUPLING]` lines in `chunkinfo`.
- `EcologicalEndogenousCoupling.signalFromInputs` is the single shared formula used by the live
  signal, the command and Jade, preventing observer/live drift.
- Verification boundary: the map is pure once the inputs exist, but obtaining them needs a live
  world/region. No dedicated unit test is claimed.

### G-03 — Jade block target and coupling fields

- `UTDBlockServerDataProvider` registered for `BlockEntity.class`; `UTDBlockClientTooltip`
  registered for `Block.class`; `JadeSnapshotView`/`Codec`/`TooltipModel` carry GM/GD/GS.
- Tests (all offline):
  - codec recomputes GM/GD/GS from authoritative ecology inputs and matches
    `EcologicalEndogenousCoupling.signalFromInputs` to 1e-12;
  - tooltip renders the `Endogenous coupling` section with GM/GD/GS;
  - tooltip omits the section when ecology is unavailable (no fabricated zeros);
  - plugin source registers block-entity server data and plain-block client component.
- Documented limitation: Jade 13.3.1's block data path invokes a server provider only when the target
  block has a block entity. Plain terrain blocks therefore show UTD data only if another block
  entity is present. This is an API limitation and is **RUNTIME_ONLY** for the rendering claim.

### G-04 — scheduler/workload telemetry

- `SchedulerTelemetry.capture(MinecraftServer)` builds `loaded_chunks`, `ticking_chunks`,
  `loaded_regions`, `active_regions`, `substrate_candidate_count`, `integration_scheduler`,
  `interpretation_scheduler`, `tick_budget` (including per-subsystem consumed/cap/deferred/rejected),
  and `staleness`.
- `ExperimentLogger.maybeLogFieldSummary` appends the `scheduler` object.
- `TickBudget.Snapshot` exposes `capBySubsystem` and `scheduledTicks`.
- Verification boundary: emission compiles and the snapshot arrays are populated, but a real
  `field_summary` needs a running server.

---

## 3. Previously fixed gaps re-checked

| ID | Evidence still present | Verdict |
|---|---|---|
| G-07 | `ExperimentLogger.prepareExport`/`writeExport`, resilience test | FIXED_AND_TESTED |
| G-08 | `server != null` guard in cover-sheet export | FIXED_AND_TESTED |
| G-09 | optional campaign system properties written to run_start/metadata/build/manifest | FIXED_AND_TESTED |
| G-10 | `EvidenceEvaluator`, `CampaignCriterionCatalog`, `CampaignEvidenceAudit`, 18 tests | FIXED_AND_TESTED |

No historical evidence directory was edited to produce these verdicts.

---

## 4. G-11 / G-13 / G-14 — why they remain open

**G-11 (RUNTIME_ONLY).** The only artefacts are logs from a prior live attempt
(`S3B_FINAL_GATE_CLEARANCE/`, which is not valid evidence for this phase). Diagnosing `Regions=0`
and the mining timeouts requires a client/server, a disposable world and the harness. Offline source
inspection cannot distinguish “harness did not connect” from “region formation did not run”.
Required next live action: one short mining task on a throwaway world with requested-vs-removed
block counts, start/end ticks, region counts and client connection state recorded.

**G-13 (REMAINS_UNRESOLVED).** Chunk-granular region boundaries are a source contract
(`RegionManager` stores `Set<ChunkPos>`). The claim “no artificial rectangular edges” is an
acceptance-interpretation question. The sub-chunk ecological field (`VisualPattern`,
`SpatialEcology`) is irregular, but proving that this satisfies S2-D requires either a live
screenshot/observer or an explicit owner interpretation. No model change was made to manufacture
irregularity.

**G-14 (RUNTIME_ONLY).** S5-D requires eight startup configurations. Four are covered by S1-B
(all present; Jade absent; JustQuests absent; Scriptor absent). The four missing configurations
(UTD alone, UTD+Jade, UTD+JustQuests, UTD+Scriptor) each need a separate server start, which is
prohibited in this phase.

---

## 5. Claims explicitly not made

- No claim that G-02/G-04 behave correctly on a live server.
- No claim that Jade renders coupling data on a plain terrain block.
- No claim that G-11/G-13/G-14 are closed.
- No claim that the live campaign is ready to run; S3-B remains the blocker.
