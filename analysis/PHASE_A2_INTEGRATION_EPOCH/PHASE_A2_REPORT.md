# Phase A2 — Integration Epoch Contract and Dirty Candidate Design

**Date:** 2026-11-20
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Predecessor:** Phase A1 (`analysis/PHASE_A1_MUTATION_BOUNDARY/`), COMPLETE
**Scope:** Second task of Phase A. Introduces the integration epoch contract and the
change-driven dirty candidate queue, **without changing synchronous numerical behaviour**.

---

## 1. Objective

Give the substrate integrator an explicit, inspectable unit of work:

- one **frozen tick-start snapshot** of the field;
- one **resumable calculation cursor** over a fixed candidate list;
- **staged next states** that are not visible to the world until commit;
- one **atomic commit** through the Phase A1 mutation boundary;
- observable epoch identity, slice count, candidate/skip counts and start/commit ticks.

Separately, give the later bounded-work phases a trustworthy **dirty candidate set** fed by the
A1 boundary, so candidate discovery does not have to rescan the retained world.

## 2. What changed

### 2.1 New: `IntegrationEpoch`

`src/main/java/com/utdmod/tension/IntegrationEpoch.java`

- `freeze(...)` copies every live substrate state and adds a default state for each candidate
  without one — exactly the snapshot the previous inline gather phase built.
- `stage(max, stager)` / `stageRemaining(stager)` compute next states into a staged `HashMap`
  in candidate order. A `null` result records a skip (for example an unloaded chunk) and still
  advances the cursor.
- `commit(committer, tick)` refuses to run unless the cursor reached the end, then applies all
  staged states in the same `HashMap` iteration order as the previous implementation.
- `abort()` discards staged states.
- Epoch identity, state (`OPEN`/`COMMITTED`/`ABORTED`), cursor, remaining, slices,
  staged/skipped counts, snapshot size and start/commit ticks are exposed as read-only
  observability. A stager failure leaves the cursor retryable.

### 2.2 New: `DirtyIntegrationQueue`

`src/main/java/com/utdmod/tension/DirtyIntegrationQueue.java`

- Implements `SubstrateMutationBoundary.Observer`; records every `CREATED`, `UPDATED`,
  `RESTORED`, `REMOVED`, `LOADED` and `UNLOADED` event.
- Coalesces repeated changes per position, keeping first and latest version and the set of
  mutation types observed since the last drain.
- `drain()` returns first-dirty order and clears; `entries()` and `positions()` are immutable
  snapshots; `detach()` unsubscribes.

### 2.3 `ChunkTensionData` integration

- Owns one `DirtyIntegrationQueue` subscribed to its own boundary, plus monotonic epoch ids and
  active/last epoch references.
- New accessors: `getDirtyIntegrationQueue`, `getDirtyIntegrationCount`,
  `getDirtyIntegrationPositions`, `getDirtyIntegrationEventCount`,
  `drainDirtyIntegrationPositions`, `drainPresentDirtyIntegrationPositions`,
  `beginIntegrationEpoch`, `getActiveIntegrationEpoch`, `getLastIntegrationEpoch`,
  `finishIntegrationEpoch`.
- `integrateAllSubstrateStates` now:
  1. materialises the candidate list;
  2. freezes an epoch snapshot;
  3. performs the existing mining-rate and traversal decay;
  4. stages every loaded candidate from the frozen snapshot;
  5. commits through one committer that performs the previous apply-loop bookkeeping;
  6. closes the epoch, aborting and rethrowing if staging or commit fails.

  The compute and apply bodies were extracted into `computeNextSubstrateState` and
  `applyIntegratedSubstrateState` unchanged, so equations, side effects and ordering are
  preserved.

### 2.4 Explicitly unchanged

- Field equations, coefficients, clamps, integration cadence and double-buffer semantics.
- Candidate selection: production still integrates **all loaded substrate positions** every
  five ticks. The dirty queue does not yet restrict that set.
- Persistence schema, NBT keys and `FIELD_CONTRACT_VERSION`.
- Region, ecology, interpretation, actuator and telemetry behaviour.
- A1 boundary event model, versioning and retention classification.
- No Minecraft launch, world or instance modification.

## 3. Why production is still full-candidate

A dirty-only integrator would change numerical semantics: an unchanged retained neighbour still
contributes to a spatial stencil, transport flux and the regional baseline. Selecting candidates
by dirtiness would starve those reads. A2 therefore implements the queue and the epoch vehicle,
but keeps candidate selection exactly as before. Bounded dirty-only integration requires
differential evidence and is a later phase (A6/A7 gating, and depends on OD-02/OD-03).

## 4. Verification

### 4.1 Full Gradle suite

- Command: `./gradlew test --offline --rerun-tasks --console=plain`
- Result: **BUILD SUCCESSFUL**
- Tests: **1,170**, failures **0**, errors **0**, skipped **0**
- Previous A1 baseline: 1,149 tests. New tests: 21
  (11 `IntegrationEpochTest` + 10 `DirtyIntegrationQueueTest`).
- Log: `FULL_TEST_RUN.log`

### 4.2 AWE-7 deterministic digest

Isolated rerun in `/tmp/opencode/awe7-verify-a2` (symlinked `src` and `simulation_lab`, so the
historical evidence directory was never written):

- 38 checks, **37 PASS / 0 FAIL / 1 NOT EXERCISED**, `integrated_chain=PASS`
- State digest: `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — **unchanged**
- `numerical.csv`: byte-identical to `analysis/AWE7_VALIDATION/numerical.csv`
- `chain.csv`: identical except the non-deterministic performance timing row.

See `AWE7_DIGEST_VERIFICATION.txt`.

### 4.3 Epoch and queue tests

`IntegrationEpochTest` (11): value-copy freeze, read-only snapshot views, budgeted staging and
cursor/slice accounting, null-result skips, commit-requires-full-staging, exactly-once apply,
deterministic commit order and value pass-through, abort semantics, retryable cursor after stager
failure, duplicate candidates preserved, fresh-epoch state.

`DirtyIntegrationQueueTest` (10): create/update coalescing with first/latest versions, all
mutation types recorded, first-dirty drain order and clearing, single-entry removal, detach,
`ChunkTensionData` wiring, removal filtering by `drainPresent`, isolation from a faulty external
observer, epoch lifecycle (double-open rejection, open-finish rejection, last-epoch tracking) and
monotonic epoch ids.

## 5. Delta accounting

Phase A2 touched only `ChunkTensionData.java` among previously existing files, and added four
new files. Reversing the A2 edits and hashing reproduces the Phase A1 post hash exactly:

```
reconstructed sha256 = bddac3afaa69b1234e2eea432f7514f7997fe9fda47198bb83f27f21e932ec01
A1 post hash          = bddac3afaa69b1234e2eea432f7514f7997fe9fda47198bb83f27f21e932ec01
MATCH
```

See `DELTA_ACCOUNTING.md` and `REVERSE_EDIT_PROOF.txt`. Pre-existing AWE-9 and A1 work is not
claimed by A2.

## 6. Limits and follow-ups

- The epoch still freezes **all** live states (O(retained world)). Bounded snapshot selection,
  retention caps and archiving remain later phases and depend on owner decisions OD-02/OD-03.
- The dirty queue is maintained and tested but not yet used to select production candidates.
  Doing so requires differential evidence that stencil/transport/baseline reads are unaffected.
- Epoch resumption is proven at unit level; production drives each epoch to completion inside
  one tick. A sliced driver would additionally need backlog observability (A7).
- `ExperimentLogger.logIntegrationStep` still records `loadedSubstrateChunks.size()`, unchanged.
- The epoch does not persist. Epoch identity is process-local observability, like A1 versions.
- No Minecraft process, client, server, world or instance was launched or modified.

## 7. Exit status

**Phase A2: COMPLETE** at the defined scope.

The integrator now has an explicit frozen-snapshot / resumable-cursor / staged-state / atomic-commit
contract; the boundary feeds a coalescing dirty candidate queue; production behaviour is preserved
(full suite green, AWE-7 digest and numerical evidence byte-identical); and the A2 delta is proven
against the A1 baseline.

Next: **A3 — resumable region connectivity** (per the approved sequence), with AWE-7 digest checks
and the full suite as the gate.
