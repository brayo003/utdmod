# Field Contract Stage D — Semantic Telemetry + Offline Replay

**Date:** 2026-10-28  
**Status:** Implemented and unit-tested. Offline harness does **not** require Minecraft. Live session traces still come from existing `ExperimentLogger` JSONL when the server runs.

## What changed

| Area | Change |
|------|--------|
| Opt-in buffer | `SemanticTelemetry` + `UTDConfig.semanticTelemetryEnabled` (default **false**); no network; no chat/identity/raw input |
| Schema | `SemanticTelemetrySchema.VERSION=1` — field/aspect/perturbation record shapes |
| Offline replay | `OfflineFieldReplay` steps `SubstrateState` (+ optional `ModalState`) from semantic events without Minecraft |
| Scenarios | `ScenarioCatalog` — idle, stone mining, equal-aggregate industrial vs arcane, combat hotspot, ritual+recovery |
| Fixtures | Classpath JSONL loader (`SemanticReplayFixtureLoader`) + `replay/stone_mining_network.jsonl` |
| Live JSONL | `ExperimentLogger` substrate/interpretation snapshots gain `schema_version`, exposures, timers, full `aspect_signature` (additive) |

## Contract rules covered

1. Semantic events (type/source/magnitude/aspects) are replayable without the game client/server.
2. Synthetic catalogue stays distinct from observed live traces (`synthetic` / scenario ids).
3. Equal-aggregate industrial vs arcane remain distinguishable after offline replay.
4. Opt-in telemetry is off by default; enable via `semantic_telemetry_enabled=true`.
5. Telemetry records declare they do not contain chat, player identity, or raw input.

## Public dataset note (no download)

MineRL / OpenAI VPT-style corpora are **not** ingested here. They are video/action datasets without a defensible 1:1 map onto UTD world events (block breaks, aspect channels, chunk field state). Stage D uses first-party semantic fixtures and live experiment JSONL only. Do not tune field coefficients against keypress-only or video-only aggregates.

## Tests

`OfflineFieldReplayTest`: idle quiet, mining→A+extractive, equal-aggregate distinction, determinism, JSONL fixture load, opt-in buffer on/off.

`./gradlew test --tests 'com.utdmod.replay.*' --tests 'com.utdmod.tension.*' --tests 'com.utdmod.research.*' --tests 'com.utdmod.interpretation.*'` → **BUILD SUCCESSFUL**

## Explicitly deferred

- Rotating on-disk semantic.jsonl writer beside experiment runs (buffer exists; file export can wrap `SemanticTelemetry.snapshot()`).
- Multi-chunk spatial replay with transport neighborhoods.
- Automatic comparison against MineRL/VPT (intentionally out of scope).

## Next

| Stage | Scope |
|-------|--------|
| E | Full validation + gameplay checklist — **Done** (see `FIELD_CONTRACT_STAGE_E_REPORT.md`; MineRL Treechop reward→semantic bridge only, no coefficient tuning) |
