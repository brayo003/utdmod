# Phase 10C Observation Parity and Stage Synchronization Report

## 1. Decision

**PHASE10C OBSERVATION PARITY AND SERVER ACCEPTANCE COMPLETE**

The three source-level defects were corrected, the shared 91-D observation parity was verified feature-by-feature with zero unexplained differences, and both frozen candidates completed all six reciprocal stages in real disposable Minecraft 1.20.4 dedicated-server episodes under both balanced private-cue assignments. The balanced causal controls failed at the predicted stage through the same production server pathway. The complete offline regression passed with 1,836 tests, 0 failures, 0 errors, and 0 skipped.

## 2. Repository state and frozen artifacts

- Repository: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline` (unchanged)
- HEAD: `10c513cd09b11be64908b7feabcca017697f6f91` (unchanged)
- The working tree was already dirty at task start and remains uncommitted. No commit, push, merge, reset, clean, branch switch, candidate retraining, parameter edit, normalizer edit, action-order edit, or overwrite of historical Phase 10B/10C artifacts occurred.
- Frozen candidate hashes were rechecked unchanged:
  - seed101002: `f04e794f5528f51a426b74760606214d723803797c27a3b80ad3ca9990c83758`
  - episode1664: `2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2`
- New evidence is confined to `simulation_lab/marl_phase10b_reverse_relay_diagnosis/phase10c_observation_parity/` and the new replay script `simulation_lab/marl_phase10b_reverse_relay_diagnosis/scripts/phase10c_observation_parity.py`. Existing reports and checkpoints were preserved.
- Source changes for this phase are in `Phase10ExperimentSubstrate.java` (new), `Phase10OrdinaryObservation.java` (new), `Phase10ExperimentCondition.java` (new), `Phase10ExecutionTracker.java`, `Phase10ReciprocalRuntime.java`, `Phase10TaskObservationAdapter.java`, `VanillaSkeletonActionExecutor.java`, `SkeletonContributionLedger.java`, `ChunkTensionData.java`, `ProductionEpochScheduler.java`, `MarlSkeletonService.java`, the new focused test, `Phase10Environment.java`, `build.gradle`, and the server harness. Integration harness source is under `src/phase10cIntegration/java`.

## 3. Investigation A — experiment-scoped substrate initialization contract

`Phase10ExperimentSubstrate` is now the explicit shared initialization contract used by both the headless environment and the production server runtime.

- **Region**: exactly the 9×9 candidate chunk region centred on the configured origin chunk with radius 4 chunks, deterministically ordered dx outer and dz inner, matching the headless simulator.
- **Lifecycle**: each candidate chunk is checked through the authoritative Minecraft loaded-chunk test. Loaded candidates are created only through `ChunkTensionData.getOrCreateSubstrateState(ChunkPos)`. Unloaded chunks are skipped and never fabricated or loaded. Pre-existing states are counted as existing and retained in the same chunk positions; no unrelated chunk outside the 9×9 experiment region is initialized by the initializer.
- **Initialization and publication**: the loaded candidate set is integrated once through the authoritative `integrateAllSubstrateStates` path with the experiment-region ownership filter. The epoch identifier is reserved monotonically no lower than the last published epoch plus one, and one committed snapshot is published before any observation can be sampled. The production scheduler is advanced to continue after that committed epoch. Contribution history starts empty for a fresh episode and is published with the epoch commit.
- **Presence**: the five positions SELF/N/S/W/E use chunk offsets `(0,0),(0,-1),(0,1),(-1,0),(1,0)` from `MinecraftObservationContract`. Presence is `1.0` only when that position's chunk has a published state, otherwise `0.0`; a missing or unloaded chunk is never marked present.
- **Ownership**: experiment-region ownership prevents the global production scheduler and global contribution ledger from independently integrating chunks inside an active experiment region, preserving stage-boundary publication semantics.
- **Tests**: `sharedInitializerTouchesOnlyLoadedCandidatesAndPublishesBeforeObservation` checks 9×9 candidate order, 25 loaded vs 56 unloaded candidates in the loaded-core fixture, exact presence `[SELF,N,S,W,E] = [1,1,0,1,0]` at a loaded boundary chunk, absence outside the region, empty initial ledger, and publication before observation. `initializerPreservesExistingStatesAndKeepsMonotonicEpochIdentity` checks existing-state presence, deterministic materialization counts, and monotonic epoch preservation.

## 4. Investigation B — physical arrival, stability, and settlement semantics

`Phase10ExecutionTracker` now evaluates every server tick and completes a movement command only when all of the following hold across a stable window:

- measured destination distance is within `ARRIVAL_TOLERANCE_BLOCKS = 2.0`;
- the entity's real `EntityNavigation` is idle and is no longer following the previous destination path;
- horizontal position stays within `STABILITY_TOLERANCE_BLOCKS = 0.05` of the first sample of the window for `STABILITY_SAMPLES = 5` consecutive server ticks.

Additional fail-closed behavior:

- navigation deadline is 220 ticks after the command; timeout returns `DESTINATION_NOT_REACHED_AT_NAVIGATION_DEADLINE` and does not transition the stage;
- entity disappearance returns `ENTITY_UNAVAILABLE` immediately;
- a newer command supersedes the old pending command with `SUPERSEDED_BY_NEW_COMMAND` and the old callback can never complete;
- leaving arrival tolerance or drifting resets the stability window;
- settlement callback fires exactly once, and no stage transition occurs before settlement.

The headless/runtime navigation path was corrected to command the measured exact world destination via the real `EntityNavigation` pathfinder with distance 0 rather than vanilla's one-block-short arrival radius. Experiment navigation speed is 1.0 to avoid overshoot; the wizard follow range is raised above the 16-block branch length for the harness skeletons.

The focused tests cover active navigation or drift inside tolerance without completion, completion exactly once after five stable ticks, tolerance reset requiring five fresh samples, supersession by a new command, immediate disappearance failure, deadline timeout, and no stage transition before settlement. Live full runs show real settled arrivals at each stage with `within_arrival_tolerance=true`, `navigation_settled=true`, and `stable_sample_count=5`.

## 5. Investigation C — shared 18-D ordinary feature-15 parity

`Phase10OrdinaryObservation` is now the shared ordinary 18-D builder. The production adapter delegates to it; the headless simulator retains the byte-identical frozen inline ordinary formula. Feature semantics verified:

- feature 15 is `1.0` when target horizontal distance is zero;
- for nonzero targets it is the signed dominant axis: `sign(dx)` when `|dx| > |dz|`, otherwise `sign(dz)`, including equal-magnitude diagonal tie behavior and ±X/±Z;
- target-absent state still carries the frozen task cue in feature 14;
- neutral return-stage cue is `0.6`; private cues `0.2`/`0.9` affect only feature 14;
- all 18 ordinary slots and the 91-D observation contract (schema id, dimension, tick, receiver, stage one-hot, local position, presence, UTD/ledger fields) were tested.

The focused tests are `featureFifteenUsesZeroDistanceOneAndSignedAxisSemantics`, `ordinaryFeaturesCoverEverySlotCueAndStageNeutralSemantics`, `headlessAndProductionOrdinarySemanticsAgreeForAllEighteenFeatures`, and `observationProducedFromSharedBuilderSatisfiesFullNinetyOneDimensionalContract`. Headless and production ordinary vectors agree with exact zero tolerance for every feature.

## 6. Shared 91-D observation and replay parity harness

The replay harness `scripts/phase10c_observation_parity.py` loads captured live telemetry and episode traces, verifies the model SHA-256 and 91-D normalizer, and selects the frozen headless reference using the exact same condition and private cue pair. It verifies that each condition/cue class has a single unique headless observation vector; there is no nearest-neighbour substitution, no fitting, and no tolerance-based vector matching.

For every live decision it records and compares all 91 features individually, both raw and normalized as `(raw - input_offset) * input_scale`. It records feature names, indices, stage, private cue, five-position presence masks and chunk offsets, observation epochs, server ticks, contribution ID sets, stage-agent UUIDs, and live/headless entity and target coordinates. Differences are classified as matches, expected physical local-position convention differences (indices 48/49 only, live continuous entity position versus the simulator's fixed chunk-midpoint convention), or unexplained.

### FULL parity results

| Candidate / condition | Decisions | Feature slots | Exact matches | Expected physical diffs | Unexplained diffs | Max abs diff | Mean abs diff |
|---|---:|---:|---:|---:|---:|---:|---:|
| seed101002 FULL | 24 | 2,184 | 2,152 | 32 | 0 | 0.04408107 | 0.00044870 |
| episode1664 FULL | 24 | 2,184 | 2,152 | 32 | 0 | 0.04408107 | 0.00044870 |

For both FULL matrices all 24 decisions matched the headless requested action, all observation epochs matched, and all observed contribution-ID sets matched. All 32 differences were confined to local position features 48/49 and were explained by the physical continuous-position convention.

### SPATIAL_REVERSAL parity results

| Candidate / condition | Decisions | Feature slots | Exact matches | Expected physical diffs | Unexplained diffs | Max abs diff | Mean abs diff |
|---|---:|---:|---:|---:|---:|---:|---:|
| seed101002 SPATIAL_REVERSAL | 12 | 1,092 | 1,084 | 8 | 0 | 0.04271703 | 0.00021666 |
| episode1664 SPATIAL_REVERSAL | 12 | 1,092 | 1,084 | 8 | 0 | 0.04271703 | 0.00021666 |

All actions, epochs, and observed ID sets matched the headless SPATIAL_REVERSAL references.

### SUBSTRATE_DISABLED parity results

For both candidates, 8 live decisions (stages 0–1 before the receiver gate held stage 2) compared across 728 feature slots, with 728 exact matches, 0 expected feature diffs, and 0 unexplained diffs. Actions and observed ID sets matched. The live production pathway still commits contribution epochs while the headless SUBSTRATE_DISABLED reference suppresses contribution submission and epoch advancement, so live observation epochs are 1 then 2 versus headless 1 then 1; this expected operational difference is recorded explicitly as `all_epochs_match_headless=false` rather than hidden.

## 7. Disposable Minecraft server validation setup

A real disposable Fabric Minecraft 1.20.4 dedicated server was run for each condition/candidate matrix using fresh isolated run, telemetry, and artifact directories. Each run used the production runtime and production services: real skeleton entities with bows, real `EntityNavigation` and physical movement, the production observation adapter and inference, contribution submission through `SkeletonContributionService`, production publication and epoch processing, exact-ID receiver eligibility gating, and the server-owned reciprocal runtime. World mob spawning was disabled, a controlled stone pad was built, collision was disabled between agents, and no player world was touched.

Each candidate was loaded only after exact SHA-256 verification and preflight inference check. Each run used all four balanced cue pairs `(0.2,0.2)`, `(0.2,0.9)`, `(0.9,0.2)`, `(0.9,0.9)`. To make sequential cues equivalent to independent headless episodes, each episode starts with a fresh `ChunkTensionData` persistent state, reattached production scheduler, reset metrics, and reset contribution service. A failure of this isolation before the fix was preserved as failed evidence (see section 13).

## 8. FULL live server acceptance — both frozen candidates

Both frozen candidates completed all four balanced cue episodes, six stages each, for 4/4 complete episodes and no failed or aborted FULL episode.

| Candidate | Cue (A,B) | Actions across stages 0..5 | Observation epochs | Complete |
|---|---|---|---|---:|
| seed101002 | (0.2,0.2) | RETREAT, APPROACH, RETREAT, APPROACH, RETREAT, RETREAT | 1,2,2,2,2,3 | yes |
| seed101002 | (0.2,0.9) | RETREAT, APPROACH, RETREAT, APPROACH, APPROACH, APPROACH | 1,2,2,2,2,3 | yes |
| seed101002 | (0.9,0.2) | APPROACH, APPROACH, APPROACH, APPROACH, RETREAT, RETREAT | 1,2,2,2,2,3 | yes |
| seed101002 | (0.9,0.9) | APPROACH, APPROACH, APPROACH, APPROACH, APPROACH, APPROACH | 1,2,2,2,2,3 | yes |
| episode1664 | (0.2,0.2) | RETREAT, APPROACH, RETREAT, APPROACH, RETREAT, RETREAT | 1,2,2,2,2,3 | yes |
| episode1664 | (0.2,0.9) | RETREAT, APPROACH, RETREAT, APPROACH, APPROACH, APPROACH | 1,2,2,2,2,3 | yes |
| episode1664 | (0.9,0.2) | APPROACH, APPROACH, APPROACH, APPROACH, RETREAT, RETREAT | 1,2,2,2,2,3 | yes |
| episode1664 | (0.9,0.9) | APPROACH, APPROACH, APPROACH, APPROACH, APPROACH, APPROACH | 1,2,2,2,2,3 | yes |

Completion ticks from the trace: seed101002 FULL episodes completed at ticks 761, 1517, 2265, and 3013; episode1664 FULL episodes completed at the same world-tick milestones in its own fresh server run. Each episode completed all six stage transitions with real movement and settled arrival.

## 9. Live stage provenance, cue isolation, and exact-ID gating

Across all FULL episodes:

- Stage 0 and stage 4 sender observations carried only the assigned private cue in feature 14 (0.2 or 0.9); stages 1, 2, 3, and 5 carried the neutral `0.6` cue. Stage-agent roles alternated correctly A for stages 0/1/5 and B for stages 2/3/4.
- Contribution submission through production service produced ledger IDs 1 and 2 for the two send stages. The receiver-stage observation sets were empty at stage 0/1, `{1}` at stages 2, 3, and 4, and `{2}` at stage 5, matching the frozen headless ID sets. Stage 2/5 receiver gating held until the exact published ledger ID, contributor UUID, publication epoch, and non-stale provenance were observed.
- Live epochs were 1 at initial observation, 2 after the A→B send publication and held through stages 1–4, and 3 after the B→A send publication and stage 5, matching the headless epoch sequence. Every live FULL decision had the full published presence mask `31` (`SELF,N,S,W,E` all present).
- Live 91-D observations matched their frozen headless references except for the expected continuous physical local-position convention at indices 48/49; these diffs were at most 0.04408107 and all were recorded in parity JSON.
- Stage 0/4 contribution publication barriers completed with exact-ID observation at the receiver, and every stage had a settled physical arrival before transitioning.

## 10. Causal control — SUBSTRATE_DISABLED through production pathway

Both candidates were run with all four balanced cues under the production `SUBSTRATE_DISABLED` condition (`Phase10ExperimentCondition` disables substrate and ledger observation channels while retaining the ordinary channels). All 4/4 episodes per candidate completed stages 0 and 1, submitted and published the stage 0 contribution through production, and then failed closed at stage 2 with `STAGE_TIMEOUT` after 240 ticks because the receiver can no longer observe exact contribution provenance when the ledger channel is disabled. No stage transition occurred without the required exact-ID evidence, and no episode completed.

- Stage 0/1 live observations matched the headless SUBSTRATE_DISABLED reference exactly for all 728 feature slots across 8 decisions per candidate, with all actions and observed ID sets matching.
- The only operational difference is epoch progression (live 1→2 while headless SUBSTRATE_DISABLED remains 1), because production still performs the required stage publication while the headless ablation suppresses submission/publication. This is explicitly recorded in the control parity JSON.
- Episode-level result: seed101002 0/4 complete, 4/4 `STAGE_TIMEOUT` at stage 2; episode1664 0/4 complete, 4/4 `STAGE_TIMEOUT` at stage 2.

## 11. Causal control — SPATIAL_REVERSAL through production pathway

Both candidates were run with all four balanced cues under the production `SPATIAL_REVERSAL` condition, applying the frozen spatial remapping `{0→0, 1→2, 2→1, 3→4, 4→3}` to substrate, presence, and UTD slices while leaving ordinary features, local position, and stage bits fixed. All 4/4 episodes per candidate completed stages 0 and 1 and reached the stage 2 receiver decision with the exact published contribution observed, but selected the spatially reversed branch, so the next stage failed closed with `TASK_ACTION_INCORRECT` at stage 2. No episode completed.

- For both candidates, all 12 decisions (stages 0–2 across four cues) matched the headless SPATIAL_REVERSAL references on actions, epochs, and observed IDs; 1,084 of 1,092 feature slots matched exactly and all 8 diffs were expected physical local-position differences, with zero unexplained diffs.
- Episode-level result: seed101002 0/4 complete, 4/4 `TASK_ACTION_INCORRECT` at stage 2; episode1664 0/4 complete, 4/4 `TASK_ACTION_INCORRECT` at stage 2.

## 12. Regression and focused test results

| Suite | Suites | Tests | Failures | Errors | Skipped |
|---|---:|---:|---:|---:|---:|
| Focused new Phase 10C test class | 1 | 12 | 0 | 0 | 0 |
| Full offline regression (`./gradlew --offline test --no-daemon`) | 231 | 1,836 | 0 | 0 | 0 |

The previous baseline of 1,824 tests advanced by the 12 new focused tests to 1,836, with zero failures, zero errors, and zero skipped. The focused test class is `src/test/java/com/utdmod/marl/phase10/Phase10CObservationParityAndSettlementTest.java`. Regression logs and per-suite XML summary are preserved under `phase10c_observation_parity/tests/`.

## 13. Preserved evidence and failed-attempt trail

All final raw telemetry, episode traces, server logs, replay parity JSON records, and test logs are preserved under `simulation_lab/marl_phase10b_reverse_relay_diagnosis/phase10c_observation_parity/`:

- `final-seed101002-full/`
- `final-episode1664-full/`
- `final-seed101002-subdisabled/`
- `final-episode1664-subdisabled/`
- `final-seed101002-reversal/`
- `final-episode1664-reversal/`
- `failed_pre_isolation_accept-seed101002-full/` — preserved failed multi-cue run showing cue 1 completed and cue 2 aborting at stage 4 `TASK_ACTION_INCORRECT` because substrate/contribution state carried over between sequential cues before per-episode state reset.
- `tests/` — focused and full regression logs plus `regression_summary.json`.

The replay parity JSON files contain the full raw and normalized 91-D vectors, per-feature match/diff classifications, feature names and indices, presence masks, epochs, contribution IDs, and entity/target coordinate records. No failed run or earlier Phase 10C historical report was deleted or overwritten.

## 14. Residual notes and interpretation

- Repeated sequential cues in one Minecraft server are isolated by resetting the experiment persistent substrate state, scheduler attachment, metrics, and contribution service before each episode. The earlier non-isolated multi-cue failure is preserved evidence and is not represented as acceptance.
- Live continuous physical positions cannot equal the headless simulator's fixed chunk-midpoint positions exactly; this is the sole expected parity difference (local-position features 48/49) and is bounded well inside one block/16 normalized unit, with zero unexplained differences.
- SUBSTRATE_DISABLED production control times out at the receiver provenance barrier because exact-ID gating remains enforced; that fail-closed outcome is the intended evidence that receiver transitions are not fabricated from ordinary channels or forced evidence.
- No source-level or live-run claim is made beyond the captured evidence in the preserved files.

## 15. Final determination

The three investigated defects are corrected, all required headless and server-side parity checks show zero unexplained differences, both frozen candidates independently complete the six-stage reciprocal task with real entities, real navigation, real contributions, real publication epochs, exact-ID gating, private cue isolation, and balanced cues, both causal controls fail at the predicted stage, and the full regression passes with 1,836 tests and no failures/errors/skipped. The exact acceptance decision is:

**PHASE10C OBSERVATION PARITY AND SERVER ACCEPTANCE COMPLETE**
