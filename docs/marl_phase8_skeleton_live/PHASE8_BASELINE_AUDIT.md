# Phase 8 — Baseline Audit (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Git identity (unchanged by campaign)

- Branch: `defect-correction-baseline`
- HEAD: `23b5e2e88e19e622fe5faca124e8e732402efdef`
- No commits, pushes, merges, resets, clean, or branch switches were performed.
- Working tree contains uncommitted Phase 8 code/doc/evidence changes; pre-existing modified docs (`PHASE8_MULTI_AGENT_RESULTS.md`, `PHASE8_SPATIAL_ANALYSIS.md`, `PHASE8_SUBSTRATE_COMMUNICATION_ANALYSIS.md`) and initial git state are recorded in `results/artifacts/git_status_initial.txt` / `git_head_initial.txt`.
- Evidence/reference runtime modifications during live runs were restored as documented in `PHASE8_ENVIRONMENT_SETUP.md`.

## 2. Build and test verification

- Pre-change and post-change tests: `./gradlew test --offline` passed (including new `com.utdmod.marl.comm.SkeletonContributionTest`).
- Build: `./gradlew build --offline -x test` succeeded; final deployed artifact SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19`; jar hash records in `results/artifacts/jar_hashes_pre_run.txt`.
- Pre-Phase 8 server/client jars backed up as `*.jar.bak-pre-phase8-20270101`.
- 20 frozen Phase 2/Phase 7 model files were not retrained/modified during this work (no model edits in git status).

## 3. Source changes introducing the tested path

- New `src/main/java/com/utdmod/marl/comm/`: contribution kinds/status/payload/config/ledger/protocol/service/telemetry/coordination evaluation/layer; new unit/integration tests.
- Extended `SubstrateEvent`, `SubstrateEventValidator`, `SubstrateEventSink` for validated skeleton contributions and sink acceptance into working ledger.
- Extended `ChunkTensionData` and `ProductionEpochScheduler` for ledger attachment, publication hook, integration-boundary lifecycle/propagation, NBT persistence.
- Extended `MarlSkeletonController`/`SkeletonDecision`/`MarlSkeletonService` for phase2 coordinated decisions, policy metadata, telemetry, lifecycle.
- Extended `UTDMod.loadConfig()` for external overlay; config defaults added (contribution/coordination default OFF).
- Extended `MarlSkeletonAuditCommands` with ledger/snapshot commands and phase2 compatibility status fix.

## 4. Audit corrections

The previous 2026-12-31 baseline audit claimed working tree clean and E1–E4 completed; that status was no longer accurate by this campaign. Current authoritative state is the branch/HEAD above plus uncommitted changes; E1–E4 old claims are explicitly unvalidated here.
