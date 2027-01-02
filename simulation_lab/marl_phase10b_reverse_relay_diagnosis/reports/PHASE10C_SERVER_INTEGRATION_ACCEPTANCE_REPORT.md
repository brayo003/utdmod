# Phase 10C Server Integration Acceptance Report

## Decision

**PHASE10C SERVER INTEGRATION PARTIAL — ACCEPTANCE GAPS REMAIN**

The disposable Fabric dedicated server harness did spawn and control real Minecraft 1.20.4 skeleton entities. It verified candidate hashes, production navigation, measured arrival, contribution submission, publication, and exact-ID receiver eligibility in live server execution. Neither candidate completed the six-stage episode. Candidate A selected a wrong A→B receive branch; candidate B selected `HOLD` in `B_RETURN` until timeout. No FULL episode succeeded, and the substrate-disabled or spatial-reversal server controls were not run. Therefore reciprocal acceptance is not established.

## Repository state

- Repository: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline`
- HEAD: `e8bc5f52c00e285158137e7f87e4f536466c802e`
- The tree was already dirty before this acceptance run. Existing source changes, historical Phase 10/10B artifacts, and previous Phase 10C reports were preserved. No branch, commit, push, reset, clean, or merge operation occurred.
- This run added the present report and four copied raw JSONL files under `simulation_lab/marl_phase10b_reverse_relay_diagnosis/server_integration_acceptance/raw/`.

## Harness and actual server evidence

`src/phase10cIntegration/java/com/utdmod/phase10c/Phase10cServerHarness.java` registers server lifecycle and end-tick callbacks. Gradle’s `runPhase10cServer` starts a dedicated Fabric server from an isolated directory under `/tmp`, using a disposable world named `phase10c-disposable`, a flat preset, fixed seed, and port 0. The test mod creates a real stone navigation pad and spawns actual `EntityType.SKELETON` entities. It assigns distinct UUIDs to A and B and activates the existing `MarlSkeletonService` / `Phase10ReciprocalRuntime` path. Each tick drives the production service for the entities’ actual chunks; the harness does not manually advance coordinator state or supply arrival acknowledgements.

The first in-sandbox Gradle attempt failed before project configuration because the Gradle 8.6 daemon could not create its loopback socket (`java.net.SocketException: Operation not permitted`). Retrying the authorized offline command outside the sandbox restriction worked. The server reached `Done`, created its own empty disposable world, spawned both skeletons, and ran the UTD mod plus `phase10c_integration`. No user Minecraft world was opened. Temporary server/world directories remain under `/tmp`.

The actual test command used for candidate B was:

```text
GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew --offline runPhase10cServer --no-daemon --console=plain \
  -Pphase10cRunDir=/tmp/phase10c-episode1664-run \
  -Pphase10cCandidatePath=/home/lenovo/Git/new_world/simulation_lab/marl_phase10b_reverse_relay_diagnosis/decision_boundary_recovery/episode1664_disjoint_integrated_output_head_candidate.model.json \
  -Pphase10cCandidateSha256=2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2 \
  -Pphase10cTelemetryDir=/tmp/phase10c-episode1664-telemetry \
  -Pphase10cArtifactDir=/tmp/phase10c-episode1664-artifacts
```

Candidate A was run using the same task with its seed-101002 path and expected hash, isolated directories `/tmp/phase10c-seed101002-run-9`, `/tmp/phase10c-seed101002-telemetry-9`, and `/tmp/phase10c-seed101002-artifacts-9`. Both candidate files independently hashed to the required values:

| Candidate | SHA-256 | Runtime load |
|---|---|---|
| seed-101002 | `f04e794f5528f51a426b74760606214d723803797c27a3b80ad3ca9990c83758` | Verified; runtime activation telemetry recorded the same expected and actual hash |
| episode-1664 | `2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2` | Verified; runtime activation telemetry recorded the same expected and actual hash |

## Episode outcomes

Both actual server episodes used cue pair `(A=0.2, B=0.2)`. These were one trial per candidate, not a balanced multi-episode acceptance sample.

| Evidence | seed-101002 candidate | episode-1664 candidate |
|---|---|---|
| Distinct real skeleton UUIDs | Yes | Yes |
| Stage 0 policy | A selected `RETREAT` | A selected `RETREAT` |
| Actual stage 0 movement | Measured arrival at destination near `[8,64,24]` | Measured arrival at destination near `[8,64,24]` |
| Contribution | Ledger ID 1 accepted from A UUID | Ledger ID 1 accepted from A UUID |
| Publication | ID 1 published at epoch 7 | ID 1 published at epoch 7 |
| Stage 1 | A selected `APPROACH`; measured return arrival | A selected `APPROACH`; measured return arrival |
| Receiver gate | B policy ran after publication; observation included exact ID 1 (`[2,1]`) | B policy ran after publication; exact published information was present in the stage 2 observation |
| Stage 2 | B selected `APPROACH`; actual movement reached north branch, inconsistent with A’s south branch | B selected `RETREAT`; actual movement reached sender branch and stage advanced |
| Stage 3 | Not reached | B selected `HOLD`; no valid return command was issued; runtime aborted with `STAGE_TIMEOUT` |
| Reciprocal episode | Failed at stage 2: `TASK_ACTION_INCORRECT` | Failed at stage 3: `STAGE_TIMEOUT` |

This establishes that physical movement and the first production publication can work. It also shows two different policy/observation failures in the actual server path. It does not establish complete reciprocal communication. A command acceptance or measured arrival at the wrong destination was not counted as success.

## Cues and observations

The harness supplied independent explicit cue values through the runtime activation API, and telemetry recorded the assigned cue and stage. Stage 0 observations recorded feature 14 as `0.2`. Neutral stages in the runtime use `0.6`. A full cue-isolation matrix was not executed through server episodes; the only observed cue pair was `(0.2,0.2)`. The harness also did not capture separate redacted A/B observation artifacts proving non-leakage across the full balanced set. Adapter-level tests and contract tests remain distinct from this missing real-server evidence.

## Contribution and publication path

For stage 0 in both server runs, measured arrival preceded the production submission event. Runtime telemetry recorded accepted ledger ID 1 and the actual A UUID. `ProductionEpochScheduler` published that ID at epoch 7; the runtime emitted its publication acknowledgement only after finding the exact ID and matching sender in published entries. Candidate A’s receiver decision telemetry included ID 1, and the production runtime allowed inference after exact-ID gating. This is actual server evidence for A→B publication visibility, but the full A→B action was incorrect for candidate A. Candidate B’s stage 2 action happened to match the branch, but the episode failed in the following return stage.

No B→A send/receive pair completed. Reciprocal provenance and complete episode success are unverified.

## Controls and failures

- FULL-condition server trial: attempted for each candidate; 0 complete episodes.
- Substrate-disabled control: not executed.
- Spatial-reversal control: not executed.
- Balanced cue combinations: not executed beyond the first `(0.2,0.2)` episode for each candidate; harness stops on failure.
- Actual wrong-branch evidence: candidate A reached the wrong receiver destination and was rejected as `TASK_ACTION_INCORRECT`.
- Actual policy non-action evidence: candidate B repeatedly selected `HOLD` during `B_RETURN` and was aborted after the stage timeout.
- Navigation timeout/failure, entity death/unload, server shutdown during an active episode, publication delay/missing publication, invalid provenance, duplicate completion, and failed activation were not exercised as server integration scenarios in this run.
- Existing unit/contract tests for these runtime conditions are not substitutes for the required dedicated-server failure tests.

## Regression suite

Executed after the server runs:

```text
GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew --offline test --no-daemon --console=plain
```

Result: `BUILD SUCCESSFUL`; XML results contained **1,824 tests, 0 failures, 0 errors, 0 skipped**. This is the repository regression suite, not the missing complete server acceptance suite.

The dedicated server invocation successfully compiled/loaded the integration source set and ran the Minecraft server, but the harness correctly ended with a failed episode for each candidate. Those are failed integration outcomes, not passing tests.

## Raw evidence and checksums

Copied JSONL evidence is under `simulation_lab/marl_phase10b_reverse_relay_diagnosis/server_integration_acceptance/raw/`:

| File | SHA-256 |
|---|---|
| `seed101002_server_episode_trace.jsonl` | `78e25b6ca1e62035bbf3efbdabcdb0a3ca38c7fb7a8547fbb31cd83c32b3a978` |
| `seed101002_runtime_telemetry.jsonl` | `389149d8a24cd9ca8cfbbbb38d511efa52a6efe7c071abec42116ed8c91f246d` |
| `episode1664_server_episode_trace.jsonl` | `80d4455215ae207197babf1cdc7cad65929949b5377d6062ff78bc805af1e0ae` |
| `episode1664_runtime_telemetry.jsonl` | `cfcf47f0fd0122717179520f3d5ae2a4e71b59af1a09c0f550a05ca54c1aeb1c` |

The full disposable world directories and Gradle console output remain under `/tmp` at the paths shown above. Candidate files and historical Phase 10B reports were not changed.

## Acceptance matrix

| Requirement | Result | Evidence / gap |
|---|---|---|
| Dedicated disposable Minecraft server starts and stops | PASS | Both isolated Fabric 1.20.4 server runs started and stopped |
| Actual Minecraft skeletons and distinct UUID roles | PASS | Server harness spawn and activation telemetry |
| Both frozen candidates hash-pin and load | PASS | Runtime activation telemetry and independent SHA-256 checks |
| Actual destination navigation and measured arrival | PASS, limited | Real entities moved and tracker recorded arrival in stages 0/1/2; no exhaustive failure matrix |
| Correct private cue on actual server observation | PARTIAL | Low cue observed at feature 14; only one joint cue pair per candidate |
| Exact contribution submission and publication | PASS, one direction only | Ledger ID 1, sender UUID, epoch 7 in both runs |
| Exact-ID receiver gate | PASS, one direction only | Candidate A receiver decision included ID 1 after publication |
| Complete six-stage reciprocal FULL episode | FAIL | Candidate A failed stage 2; candidate B timed out at stage 3 |
| Balanced FULL episodes and reciprocal success | FAIL / NOT ESTABLISHED | 0 completed episodes; no B→A completion |
| Substrate-disabled causal control | BLOCKED | Not executed |
| Spatial-reversal causal control | BLOCKED | Not executed |
| Dedicated-server failure/recovery matrix | BLOCKED | Required scenarios not run |
| Existing regression suite | PASS | 1,824 tests, 0 failures/errors/skips |
| Separate live-readiness audit prerequisite met | NO | Acceptance gaps remain; no live research experiment is authorized |

## Remaining limitation

Production server execution is now demonstrated for real entity navigation and the first contribution/publication barrier. The frozen policies’ observed behavior under this server’s actual task/substrate observations does not complete the established task: seed-101002 selected the wrong receiving branch; episode-1664 stalled at return. Passing these stages by forcing actions, faking arrivals/publication, or modifying the frozen models would invalidate acceptance. The next work must first reconcile the actual server observation/substrate distribution with the frozen Phase 10B reference vectors and then rerun the complete reciprocal server suite and both causal controls. No such correction is claimed here.
