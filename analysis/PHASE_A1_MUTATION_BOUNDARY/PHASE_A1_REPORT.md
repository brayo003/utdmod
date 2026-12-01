# Phase A1 — Controlled Substrate Mutation Boundary and State Observability

**Date:** 2026-11-20
**Repository:** `/home/lenovo/Git/new_world`
**Branch / HEAD:** `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Scope:** First remediation task of Phase A (bounded-work remediation), following the approved master reconciliation and the AWE-9 **INCOMPLETE** verdict.

---

## 1. Objective

Establish one observable mutation boundary for the per-chunk substrate field (`SubstrateState`) and remove mutable structural exposure of its container, without changing simulation semantics, persistence, or any historical evidence.

This is a prerequisite for the later bounded-work phases:

- A dirty integration queue (A2) needs a trustworthy change signal.
- Retention/cardinality policy (A6) needs an explicit retention classification.
- Resumable region connectivity (A3/A4) needs versioned membership changes.
- Global budgets/observability (A7) need mutation and population counters.

## 2. What changed

### 2.1 New boundary

`src/main/java/com/utdmod/tension/SubstrateMutationBoundary.java` (new)

- Owns the `Map<ChunkPos, SubstrateState>`.
- Emits typed `MutationEvent`s: `CREATED`, `UPDATED`, `RESTORED`, `REMOVED`, `LOADED`, `UNLOADED`.
- Maintains a monotonic `version`, a per-position last-change version, and retention population counts.
- Classifies each state as `TRANSIENT`, `LIVE` or `DORMANT`.
- Provides a structurally read-only live map view and an immutable key snapshot.
- Isolates observer exceptions so observability can never abort an authoritative mutation.
- Suppresses duplicate `LOADED`/`UNLOADED` notifications that do not change retention class.

### 2.2 `ChunkTensionData` delegation

All substrate-map writes now route through the boundary:

| Path | Boundary call | Event | Retention after |
|---|---|---|---|
| `getOrCreateSubstrateState` (missing) | `createIfAbsent` | `CREATED` | `TRANSIENT` |
| `getOrCreateSubstrateState` (existing) | none (read) | — | unchanged |
| `integrateAllSubstrateStates` apply | `replace` | `UPDATED` / `CREATED` | `LIVE` |
| `fromNbt` | `restore` | `RESTORED` | `DORMANT` |
| `pruneInactive` | `remove` | `REMOVED` | none |
| `onChunkLoaded` (state present) | `markLoaded` | `LOADED` | `LIVE` |
| `onChunkUnloaded` (state present) | `markUnloaded` | `UNLOADED` | `DORMANT` |
| in-place field update | `recordInPlaceMutation` | `UPDATED` | unchanged |

`getSubstrateStatesView()` now returns `Collections.unmodifiableMap(...)`. `getActiveChunkPositions()` now returns an immutable key snapshot. Structural mutation through either API fails with `UnsupportedOperationException`.

New observability accessors on `ChunkTensionData`:

- `addSubstrateMutationObserver(...)`
- `getSubstrateMutationVersion()` / `getSubstrateMutationVersion(ChunkPos)`
- `getSubstrateRetentionClass(ChunkPos)`
- `getSubstrateRetentionCounts()`

### 2.3 In-place mutation notification

`SubstrateState.setBaseline(...)` now notifies the attached mutation listener, matching the existing behaviour of `applyUnifiedFieldStep(...)` and `restoreFromPersistence(...)`. In production the attached listener updates incremental global metrics and then records an `UPDATED` event at the boundary. No field value or equation changed.

### 2.4 Read-path write removal

- `InterpretationService.interpretWorld` now reads an existing state instead of calling `getOrCreateSubstrateState` for candidate positions.
- `ResearchObserver.tick` now reads an existing state and skips absent entries instead of creating state while enumerating.

Both changes are behaviour-preserving for production candidates, which are drawn from existing substrate keys. The HUD path in `TensionServerTick` still calls `getOrCreateSubstrateState`; that creation is now observable at the boundary and was deliberately left intact to preserve live behaviour. It is flagged below for later owner review.

### 2.5 Explicitly unchanged

- Field equations, coefficients, clamps, integration order and double-buffer semantics.
- Persistence schema/version and NBT keys.
- Region formation, identity inheritance, ecology, interpretation and actuator behaviour.
- Satellite per-chunk maps (classification, storm, mining rate, contamination, modal, traversal/spatial ledgers). They remain owned by `ChunkTensionData` and are not part of the A/M/D/B/S field boundary.
- `getSubstrateState` still returns the live state object. It is a controlled read of the field, not a structural map exposure; immutable DTOs belong to the later public-API phase.

## 3. Verification

### 3.1 Full Gradle suite

- Command: `./gradlew test --offline --rerun-tasks --console=plain`
- Result: **BUILD SUCCESSFUL**
- Tests: **1,149**, failures **0**, errors **0**, skipped **0**
- Previous baseline: 1,137 tests. New tests: 12 in `SubstrateMutationBoundaryTest`.
- Log: `FULL_TEST_RUN.log`

### 3.2 AWE-7 deterministic digest

AWE-7 was re-run in an isolated workspace with symlinked sources so the historical directory was never written:

- Workspace: `/tmp/opencode/awe7-verify`
- Command: `./gradlew runAwe7Validation --offline`
- Result: 38 checks, **37 PASS / 0 FAIL / 1 NOT EXERCISED**, `integrated_chain=PASS`
- State digest: `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — **unchanged**
- `numerical.csv`: byte-identical to `analysis/AWE7_VALIDATION/numerical.csv`
- `chain.csv`: identical except the non-deterministic performance timing row (`ns/chunk-step`), same PASS verdict.

See `AWE7_DIGEST_VERIFICATION.txt`.

### 3.3 Boundary tests

`src/test/java/com/utdmod/tension/SubstrateMutationBoundaryTest.java` (new) — 12 tests:

1. `createEmitsTransientAndAdvancesVersion` — creation emits `CREATED`, version advances, `TRANSIENT`;
2. `duplicateCreateIsAReadAndEmitsNothing` — duplicate creation is a read and emits nothing;
3. `replacementMarksLiveAndPreservesContinuity` — replacement emits `UPDATED`, retention becomes `LIVE`;
4. `unloadRetainsAndReloadRestoresLiveClass` — unload retains state as `DORMANT`, reload returns `LIVE`, and null-state load emits nothing;
5. `persistenceRestoreIsDormantAndObservable` — persistence restore emits `RESTORED` and `DORMANT`;
6. `pruneEmitsRemovalAndDropsRetentionBookkeeping` — TTL prune emits `REMOVED` and clears bookkeeping;
7. `readOnlyViewsRejectStructuralMutation` — read-only map/key-set views reject mutation;
8. `faultyObserverCannotAbortMutation` — a faulty observer cannot abort a mutation;
9. `repeatedReplacementIncrementsVersionEachTime` — repeated replacement increments the version each time;
10. `inPlaceMutationIsObservableAtTheBoundary` — in-place mutation is observable at the boundary;
11. `baselineSetterNotifiesAttachedListener` — baseline setter notifies its listener;
12. `separateWorldContainersHaveIndependentVersionStreams` — separate world containers have independent version streams.

Duplicate `LOADED`/`UNLOADED` notifications that do not change retention class are suppressed by the boundary; test 4 asserts both duplicate-unload and duplicate-load suppression.

## 4. Delta accounting

The working tree already contained uncommitted AWE-9 work at the start of this task. Phase A1 did **not** create or claim those changes.

To prove this, the A1 edits were reversed on the current files and hashed:

| File | Reversed hash | AWE-9 recorded baseline | Result |
|---|---|---|---|
| `ChunkTensionData.java` | `0b85effd…e7123` | `0b85effd…e7123` | exact match |
| `SubstrateState.java` | `95d55639…ee43` | `95d55639…ee43` | exact match |
| `InterpretationService.java` | `fd0025e2…4608` | `fd0025e2…4608` | exact match |

`ResearchObserver.java` was not listed in the AWE-9 source hash set; its only A1 change is the single read/creation substitution recorded in §2.4.

Files changed by A1:

- `src/main/java/com/utdmod/tension/SubstrateMutationBoundary.java` (new)
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
- `src/main/java/com/utdmod/tension/SubstrateState.java`
- `src/main/java/com/utdmod/interpretation/InterpretationService.java`
- `src/main/java/com/utdmod/research/ResearchObserver.java`
- `src/test/java/com/utdmod/tension/SubstrateMutationBoundaryTest.java` (new)

No historical evidence file under `analysis/AWE7_VALIDATION/`, `analysis/AWE8_VALIDATION/` or `analysis/AWE9_VALIDATION/` was modified.

## 5. Limits and follow-ups

- This is **observability and control**, not bounded work. Full-map candidate discovery, integration snapshots, interpretation snapshots, region refresh/BFS and wraith scans still exist. Those belong to A2–A5.
- Retention is **classified, not enforced**. No admission cap, archive or eviction policy is introduced here; that is A6 and depends on owner decision OD-02.
- In-place mutation events require an attached live metric listener (loaded chunk). Dormant retained states are not evolving, so this is sufficient for the current lifecycle.
- `touch()` still updates TTL metadata on some read paths. It is retention metadata, not field state, and is outside this boundary.
- `getSubstrateState` returns a live object. Companion-facing immutable DTOs remain Phase E work (D1–D7).
- `TensionServerTick` HUD still creates transient state through `getOrCreateSubstrateState` every 40 ticks. Behaviour was preserved; whether the HUD should be a pure read is an owner/design decision for a later phase.
- No Minecraft client/server, world, instance or live validation was launched or modified.

## 6. Exit status

**Phase A1: COMPLETE** at the defined scope.

The substrate map now has one controlled, versioned, observable mutation boundary; mutable structural exposure is closed; retention classes and population counts exist; tests cover every required mutation path; the full suite passes; and the AWE-7 deterministic digest is preserved.

Next: **A2 — integration epoch contract and dirty candidate design** (without changing synchronous numerical behaviour).
