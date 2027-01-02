# Phase 10C Autonomous Completion Report

## Decision

**`PHASE10C PARTIAL — EXTERNAL EXECUTION BLOCKER`**

The production runtime path for explicit reciprocal episodes has been connected, the candidate and observation checks are in place, and the repository test suite passes. The mandatory acceptance evidence is still incomplete: no test runs a complete six-stage episode through actual server entity navigation and the coordinator, and the substrate-disabled/spatial-reversal controls have not been run through that production integration. Those require an executable Minecraft server/entity runtime, which was not launched under this task. Therefore this is not Phase 10C acceptance and does not authorize a live pilot.

## 1. Repository state

Repository: `/home/lenovo/Git/new_world`  
Branch: `defect-correction-baseline`  
HEAD before and after work: `e8bc5f52c00e285158137e7f87e4f536466c802e`

At task start, tracked modifications already present were `src/main/java/com/utdmod/marl/MarlSkeletonService.java`, `src/main/java/com/utdmod/marl/phase10/Phase10ObservationConfig.java`, and `src/main/java/com/utdmod/marl/phase10/Phase10PolicyModel.java`. Untracked Phase 10B research bundles and Phase 10C reports, coordinator, and candidate/coordinator test were also already present. Those were preserved. No branch, commit, reset, clean, push, or merge operation was performed. The final working tree contains those initial artifacts plus the additional Phase 10C source/test changes and this report. `git diff --check` passed.

The frozen candidates were checked after implementation and testing:

| Candidate | SHA-256 | Result |
|---|---|---|
| seed-101002 disjoint integrated output head | `f04e794f5528f51a426b74760606214d723803797c27a3b80ad3ca9990c83758` | MATCH |
| episode-1664 disjoint integrated output head | `2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2` | MATCH |

## 2. Files changed in this work

Modified tracked files:

- `src/main/java/com/utdmod/UTDMod.java` — registers reciprocal runtime lifecycle after substrate and execution tracker callbacks.
- `src/main/java/com/utdmod/command/MarlSkeletonAuditCommands.java` — explicit permission-gated reciprocal start/stop commands.
- `src/main/java/com/utdmod/marl/MarlSkeletonService.java` — candidate hash loading, runtime activation facade, assigned-agent observation and destination dispatch, receiver gate, entity/world cleanup.
- `src/main/java/com/utdmod/marl/VanillaSkeletonActionExecutor.java` — bounded destination navigation entry point for assigned experiment entities.
- `src/main/java/com/utdmod/marl/phase10/Phase10ExecutionTracker.java` — measured one-shot completion callbacks with execution identity, arrival, timeout, and entity-unavailable results.
- `src/main/java/com/utdmod/marl/phase10/Phase10ObservationConfig.java` — configured candidate SHA-256.
- `src/main/java/com/utdmod/marl/phase10/Phase10PolicyModel.java` — byte-pinned candidate load and output action selection/order validation.
- `src/test/java/com/utdmod/marl/phase10/Phase10ContractTest.java` — fixture now supplies the candidate output selection contract.

New source and test files:

- `src/main/java/com/utdmod/marl/phase10/Phase10ReciprocalRuntime.java`
- `src/main/java/com/utdmod/marl/phase10/Phase10TaskObservationAdapter.java`
- `src/test/java/com/utdmod/marl/phase10/Phase10CArtifactAndCoordinatorTest.java`
- `src/test/java/com/utdmod/marl/phase10/Phase10ProductionPublicationTest.java`
- This report.

Historical Phase 10B reports, candidate files, and raw artifacts were not edited. The Phase 10B candidate files and previously existing Phase 10C reports remain untouched.

## 3. Production call path

```mermaid
flowchart TD
  CMD[Permission-gated /utdmarl reciprocal start] --> SVC[MarlSkeletonService.activateReciprocalExperiment]
  SVC --> RT[Phase10ReciprocalRuntime.activate]
  RT --> HASH[loadVerified candidate + schema/inference preflight]
  RT --> CLAIM[Server-thread UUID roles and episode claims]
  TS[TensionServerTick / ProductionEpochScheduler] --> PUB[Committed published snapshot and ledger]
  ACT[Production skeleton actuator] --> MS[MarlSkeletonService.actuateChunk]
  MS --> ASG[Runtime assignment and receiver eligibility]
  ASG --> OBS[Phase10TaskObservationAdapter + Phase10ObservationAdapter]
  OBS --> POL[Phase10 Java controller inference]
  POL --> NAV[VanillaSkeletonActionExecutor.applyToDestination]
  NAV --> TRACK[Phase10ExecutionTracker measured position callback]
  TRACK --> RT
  RT --> SUB[SkeletonContributionService.submit]
  SUB --> SINK[SubstrateEventSink.apply]
  SINK --> TS
  PUB --> RT
  PUB --> OBS
```

Activation is opt-in. It requires the Phase 10 controller to already be enabled, an explicitly configured candidate path and matching SHA, two loaded distinct skeleton UUIDs, and suitable start geometry. Existing default controller-disabled configuration is unchanged. `UTDMod` registers the runtime tick after the production scheduler and tracker (`UTDMod.java` lifecycle registration); the runtime polls published contributions rather than calling integration or publication methods (`Phase10ReciprocalRuntime.tick`).

The authoritative runtime owns the coordinator and claims. Roles are UUID-based, never inferred from entity iteration order. A is assigned stages 0, 1, and 5; B stages 2, 3, and 4. Duplicate UUID claims, command completions, wrong-stage completions, timeout, unavailable agents, world unload, entity unload, and server shutdown fail or release the active episode.

## 4. Private cues and observation semantics

`Phase10TaskObservationAdapter.ordinaryFeatures` constructs the same controlled 18-dimensional task vector semantics used by the Phase 10B bridge, including the private cue in ordinary feature 14. The 18-D vector is passed to the existing `Phase10ObservationAdapter`, which appends existing substrate, published-ledger, and stage features. The frozen 91-D schema, normalizer, candidate parameters, and action order are unchanged.

The adapter uses only the cue on the currently active stage assignment: stage 0 exposes A's cue to A; stage 4 exposes B's cue to B; other stages use the neutral task value. The other agent's cue is not included in the assignment or observation. A test compares ordinary feature vectors for all six stages against the recorded Phase 10B task vectors; candidate parity tests also exercise the frozen inference inputs. This establishes deterministic task-vector parity at the adapter boundary, not live runtime non-leakage across all world entities.

The adapter intentionally does not feed incidental live combat-target health into feature 14 for these controlled episodes. This is a task-specific semantic mapping; it does not change the ordinary Phase 10 observation path outside an activated reciprocal episode.

## 5. Navigation and measured arrival

For an active assigned episode, the policy's APPROACH/RETREAT result maps to a concrete stage branch or return coordinate (`Phase10ReciprocalRuntime.destinationForStage`). `VanillaSkeletonActionExecutor.applyToDestination` issues navigation to that world coordinate. Non-experiment controller actions still use the existing combat-target executor.

`Phase10ExecutionTracker.recordCommand(..., CompletionListener)` tracks the actual entity position. It reports destination arrival within the configured 1.5-block tolerance, rejects command failure, and reports deadline/entity-unavailable failure. `Phase10ReciprocalRuntime.onExecution` checks episode ID, UUID, stage ID, and a one-use execution ID before processing evidence. The stage cannot proceed merely because the navigation command was accepted.

The callback implementation is compiled and exercised by the full suite's existing tracker coverage, but no test here drives a real skeleton through the new destination pathway to measured arrival. Navigation success, blocked path behaviour, and physical task geometry therefore remain unverified in a live entity runtime.

## 6. Contribution, publication, and receiver barrier

After measured arrival on A_PRIVATE_SEND or B_PRIVATE_SEND, `Phase10ReciprocalRuntime.onExecution` constructs a `SkeletonContributionPayload` with the actual sending UUID and submits it through `SkeletonContributionService.submit`. That service uses `SubstrateEventSink.apply`; the runtime retains the returned ledger ID, sender, stage, and source chunk. Failed or duplicate execution evidence does not advance the task. After acceptance, `waitingForPublication` holds the sender stage and prevents duplicate decisions/submissions until publication is acknowledged.

The production tick integration remains authoritative. The runtime waits until `ChunkTensionData.getPublishedSkeletonContributions` contains the exact ledger ID with the expected source UUID, published status, and epoch newer than the coordinator's prior publication. The code does not call `integrateAllSubstrateStates`, mutate published state, or treat working-ledger acceptance as publication.

On B_RECEIVE_A or A_RECEIVE_B, `MarlSkeletonService` constructs an observation from the existing published observation adapter and calls `receiverEligible` before policy inference. The gate checks the exact ID in observation provenance, an epoch at or after the verified publication epoch, a published non-stale ledger entry, and the expected opposite agent UUID. The receiver cannot enter inference until this succeeds. The published observation path excludes own contributions and uses the committed snapshot.

`Phase10ProductionPublicationTest` runs actual production `SkeletonContributionService`, `SubstrateEventSink`, `ProductionEpochScheduler`, published-ledger, and Phase 10 observation code in a Java fixture. It verifies the ledger is absent before epoch publication, then verifies the exact accepted ID, sender UUID, committed epoch, and receiver observation provenance afterward. This test does not execute a complete coordinator episode or actual entity movement.

## 7. Candidate loading and inference

`Phase10PolicyModel.loadVerified` hashes a single byte buffer and parses the same bytes. Parsing validates model/observation/action schema, 91 input dimensions, hidden matrix shapes, output shapes, normalization arrays, finite numeric parameters, the greedy output selection method, and exact action ID order. Reciprocal activation also executes an inference preflight and confirms the candidate ID and active controller policy identity before claiming entities.

`Phase10CArtifactAndCoordinatorTest` independently loads both candidate files with their expected hashes, checks the candidate dimensions/architecture, rejects an incorrect hash, and compares Java inference output with the frozen reference vectors. Both candidate SHA-256 values remained unchanged after the test suite.

Experiment activation is exposed through the explicitly invoked audit command and service facade. Missing or mismatched explicit config, invalid model, failed preflight, and a controller/candidate mismatch reject activation. Ordinary defaults are not changed. The command only activates; it does not launch a Minecraft process.

## 8. Gradle failure and resolution

The initial Gradle 8.6 failure occurred before project configuration in Gradle's local cache file-lock communicator. `InetAddressFactory` attempted network-interface enumeration and wildcard address selection, which failed with `java.net.SocketException: Operation not permitted (Socket creation failed)` and `Could not determine a usable wildcard IP for this machine`. IPv4 preference properties did not change the sandbox denial. A default Gradle user home also had cache permission limitations; initial offline dependencies were incomplete.

The failure was resolved without modifying project dependencies or Gradle internals. The existing Gradle 8.6 wrapper distribution was staged in `/tmp/phase10c-gradle`; build commands were run with an approved escalated execution context so Gradle could perform the local socket operation. Pinned project artifacts and test dependencies were fetched into that temporary user home once; subsequent test execution was offline. The successful execution command was:

```text
GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew --offline test --no-daemon --console=plain
```

Result: `BUILD SUCCESSFUL in 1m 11s`; 6 actionable tasks, 5 executed, 1 up-to-date. Gradle XML results reported 1,824 tests, 0 failures, 0 errors, 0 skipped across 230 test result files. Main and test source compilation completed. Gradle emitted non-fatal notices about unavailable common-path JDK locations and deprecated build features.

## 9. Tests executed

| Command | Result |
|---|---|
| `GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew test --tests com.utdmod.marl.phase10.Phase10CArtifactAndCoordinatorTest --tests com.utdmod.marl.phase10.Phase10ContractTest` | BUILD SUCCESSFUL; focused candidate/coordinator and contract tests passed. |
| `GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew --offline test --tests com.utdmod.marl.phase10.Phase10ProductionPublicationTest --tests com.utdmod.marl.phase10.Phase10CArtifactAndCoordinatorTest --tests com.utdmod.marl.phase10.Phase10ContractTest --no-daemon --console=plain` | BUILD SUCCESSFUL; focused production publication, candidate/coordinator, and contract tests passed. |
| `GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew --offline test --no-daemon --console=plain` (final run after publication-hold fix) | BUILD SUCCESSFUL in 1m 10s; 1,824 reported tests, 0 failures/errors/skips. |
| `git diff --check` | Passed. |
| `sha256sum simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/*candidate.model.json` | Required disjoint candidates matched their pinned hashes; other historical candidate variants were only hashed, not modified. |

Not executed and not claimed as passing: complete six-stage production coordinator episode, actual entity navigation/arrival integration, substrate-disabled production control, spatial-reversal production control, and live Minecraft validation. Minecraft was not launched.

## 10. Final acceptance matrix

| Requirement | Status | Evidence or remaining gap |
|---|---|---|
| Server lifecycle owns coordinator and explicit activation | PASS (code path; tests do not boot runtime) | Runtime registration in `UTDMod`; explicit command/service activation. |
| Two UUID role assignment and exclusive claims | PASS (implementation) | Runtime activation validates distinct loaded skeleton UUIDs and claims. Full runtime activation test absent. |
| Six-stage role/order implementation | PASS (implementation and coordinator tests) | Coordinator stage sequence and runtime stage dispatch. |
| Private cue isolation and frozen task vector mapping | PASS (adapter-level tests) | 18-D Phase 10B vector parity; live-runtime isolation not independently exercised. |
| Destination-based movement | PASS (implementation, compile) | Assigned experiment dispatch uses world-coordinate executor. Actual entity movement test absent. |
| Measured arrival callback and timeout | PASS (implementation, compile) | Tracker callback reports measured position and terminal failure; new full entity test absent. |
| Contribution via production service and sink | PASS (production service test) | Actual submit/sink acceptance and sender UUID are tested. |
| Production epoch processing/publication | PASS (production service test) | Actual scheduler commits and publishes the exact ledger entry. |
| Exact-ID receiver observation gating | PARTIAL | Runtime gate implemented; publication adapter test proves exact ID visibility, but no end-to-end runtime gate test. |
| Both frozen candidates and inference parity | PASS | Hash and reference vector tests passed. |
| Complete reciprocal production episode | BLOCKED | No six-stage actual production coordinator/entity integration test executed. |
| Substrate-disabled control through production pathway | BLOCKED | Not implemented/executed in production integration test. |
| Spatial-reversal control through production pathway | BLOCKED | Not implemented/executed in production integration test. |
| Ordinary skeleton behaviour with Phase 10 disabled | PASS (regression suite) | Full suite passed; default configuration remains disabled. |
| Full test suite | PASS | Gradle test suite passed: 1,824 tests, zero failures/errors/skips. |
| Live Minecraft experiment | NOT RUN | Prohibited by task; separate audit still required. |

The implementation is materially connected to production services but the complete reciprocal acceptance criteria are not met. The next valid step is to add and execute a production-path integration harness that drives real server entity navigation and all six transitions, including both causal controls, then run the separate read-only live-readiness audit. No Minecraft launch is authorized by this result.
