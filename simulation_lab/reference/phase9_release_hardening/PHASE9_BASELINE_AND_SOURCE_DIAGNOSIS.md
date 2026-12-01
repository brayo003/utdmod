# Phase 9 — Baseline and Source Diagnosis

**Status:** Complete (Stage 1)
**Date:** 2026-11-16
**Repository:** `/home/lenovo/Git/new_world`
**Scope:** Baseline capture, source-path inspection, deficiency diagnosis before implementation.

All measurements below are labeled **[measured]**. Statements about intended behaviour or
causal explanation are labeled **[interpretation]**.

---

## 1. Baseline Git state [measured]

| Item | Value |
|---|---|
| Initial HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Initial working-tree entries | 278 porcelain entries |
| Phase 9 edits | uncommitted throughout; Phase 9 staged nothing (10 pre-existing documentation renames/deletes were already staged at baseline) |
| Baseline evidence files | `evidence/initial_head.txt`, `evidence/initial_porcelain.txt`, `evidence/pre_edit_hashes.txt` |
| Pre-edit hashes captured for | 13 production files that Phase 9 expected to touch |

The tree was already dirty before Phase 9. Phase 9 did not clean, reset, checkout, restore or
stash any path, and did not stage or commit anything. Every pre-existing modification remains in
the working tree.

## 2. Build and validation environment [measured]

| Item | Value |
|---|---|
| Java | OpenJDK 17 (Gradle toolchain) |
| Gradle | 8.6 wrapper, `--offline` |
| Fabric Loom | 1.4.6 |
| Minecraft | 1.20.4 |
| Fabric Loader | 0.15.10 declared; 0.18.1 used by the disposable server |
| Fabric API | 0.92.1 declared; 0.97.3 used by the disposable server |
| Disposable server JAR before Stage 4 | replaced with the Phase 9 build |

Gradle tasks were run sequentially. No competing Loom/Gradle task was executed.

## 3. Source pathways inspected [measured by reading source]

### 3.1 Movement → path mutation

`TensionServerTick.trackPlayerMovement` → `ResearchPerturbationBridge.applyLocalPerturbation`
(`PerturbationType.MOVEMENT`) → `ChunkTensionData` substrate state → interpretation
(`ChunkInterpretation`, `InterpretationService`) → `GrassWearActuator` gate
(corridor strength, road tendency, intent, later traversal exposure) →
`SpatialBehaviorHelper` wear attempt → world block mutation.

Diagnosis is in `PHASE9_MOVEMENT_PATH_DIAGNOSIS.md`.

### 3.2 Regional identity and history

`RegionManager.refresh` rebuilt `Region` views from loaded chunk substrate. Identity, age,
maturity, stress and `RegionHistory` lived only in in-memory maps. No `PersistentState` was
attached to the region path. Chunk substrate had its own NBT persistence and was not the defect.

### 3.3 Forestry telemetry

`TensionEvents` forestry handler called `applyForestryPerturbation(..., matureTree=false)` for
every log that was deduplicated into an already-seen tree. That boolean selected the telemetry
detail label, so same-tree logs were labelled `sapling_tree` even when they were mature logs.

### 3.4 Counters

`RegionHistory` exposed `firesStarted` and `structuresBuilt`, but no production event producer
incremented them. The counters therefore read zero for a reason unrelated to absence of player
activity.

### 3.5 Exploration

Movement produced `MOVEMENT` perturbations only. No `PerturbationType.EXPLORATION` existed and
no first-entry discovery mechanism was present. Teleportation was also not excluded from the
movement ledger.

### 3.6 Resource regeneration

`ResourceRegenerationActuator.regenerateCrops` searched 16 columns and walked every Y from the
world ceiling down to Y=48, approximately 4,300 `getBlockState` reads per eligible evaluation.
A per-evaluation `[CAUSAL-CHAIN]` INFO log amplified the cost. This matched the Phase 8 outlier
shape (rare, large, world-scanning).

### 3.7 Mixins

`src/main/resources/utdmod.mixins.json` registers only `SpawnHelperMixin`. Six other mixin
classes exist in source but are not registered. The eight annotation-processor warnings come
from four of those unregistered classes.

### 3.8 Public API

The existing public surface exposed internal region/substrate types and did not provide an
explicit availability contract for unloaded chunks, no-region chunks or missing data. A
companion mod could not reliably distinguish "zero because calm" from "zero because unloaded".

## 4. Deficiency matrix and planned correction

| ID | Demonstrated deficiency | Root cause established | Planned correction |
|---|---|---|---|
| D1 | Repeated movement did not form paths | Per-tick activation impulses reach equilibrium; corridor strength depends on small transport gradients; no accumulated traversal memory | Persisted traversal-exposure ledger in block-distance units, separate from A/M/D/B/S |
| D2 | Regional identity/age/history lost on restart | Region path had no durable state | `RegionPersistentState` (`PersistentState`) for identity, membership, age, maturity, state, history, allocator |
| D3 | Mature logs labelled `sapling_tree` | Same-tree branch forced `matureTree=false`, which selected the label | Separate label from impulse class; add `felled_log` |
| D4 | `firesStarted` / `structuresBuilt` had no producers | No production event pathway wired | Use-block pending next-tick world verification for intentional placement and confirmed fire |
| D5 | Exploration absent | No perturbation type or discovery ledger | `PerturbationType.EXPLORATION`, session-scoped first-entry-per-chunk, teleport suppression |
| D6 | Resource-regeneration outlier | Unbounded vertical world scan plus hot INFO logging | Heightmap-bounded surface scan; debug-gate hot logs |
| D7 | Mixin warnings unclassified | Dead unregistered mixin classes | Runtime/startup audit and explicit disposition; do not register or delete blindly |
| D8 | API unusable for safe companion reads | No availability/versioning contract | Public read-only `UTDEnvironmentApi` with explicit availability, version and listener isolation |

## 5. Constraints honored [measured]

- No destructive Git command was used.
- Nothing was staged, committed or pushed.
- Historical Phase 1–8 reports and evidence were not modified.
- Minecraft 1.20.4 / Fabric compatibility was preserved.
- No new dependency was added.
- CLASS D ecology and experimental world mutation remained inactive.
- No equation, default magnitude or unrelated mechanic was changed.
- Movement calibration was performed only after the numerical diagnosis above.
- No credential or private operational detail is included in this report.

## 6. Measured evidence vs interpretation

**Measured:** Git hashes/counts, build environment, source locations, Phase 8 measurements, the
live measurements recorded in the companion reports.

**Interpretation:** the causal explanations in Section 3 and the choice of corrections in
Section 4. Those choices were subsequently tested headlessly and on a real Fabric server; see
the implementation and validation reports.
