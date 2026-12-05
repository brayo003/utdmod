# Run 1 — Execution Preflight Report

**Generated:** 2026-12-05 (live campaign resume)
**Author:** autonomous execution agent
**Nature:** additive. Does not replace or overwrite any existing evidence.
**Governing document:** `demo/slim/live_campaign` (v2 + amendments A–L / `OFFLINE COMPLETION STATUS — 2026-11-30`).

This report records the state of the repository, runtime, approved configuration, reused
evidence, outstanding experiments, and the exact S3-B starting procedure before any Minecraft
process is launched.

---

## 1. Canonical document and authorization

- The canonical campaign file is `demo/slim/live_campaign` (2097 lines). The prompt's path
  `TEMPORAL_PERSISTENCE_AUDIT/live_campaign` is a directory, not a file; the sole governing file is
  `demo/slim/live_campaign`. This matches the repository layout used by all prior AWE work.
- The campaign's `OWNER AUTHORIZATION — STATUS: AUTHORIZED` block authorizes autonomous local
  execution within the bounded scope (local 1.20.4 runtime, disposable worlds, ≤64 regions,
  dedicated server/client, research harness + Baritone, stop after Run 1).
- The four outstanding owner decisions are recorded as `OWNER_APPROVED` in
  `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_RESOLUTION/OWNER_APPROVAL_RECORD.md`
  (ratification date 2026-12-05).

## 2. Git state

| field | value |
|---|---|
| branch | `defect-correction-baseline` |
| HEAD | `a63713efcdd286e643ed9a331043da7b9556f75f` |
| working tree | dirty; 87 pre-existing modified/untracked entries (owner work) |
| commits/resets/cleans performed | none |

The campaign header names branch `main`; the actual live branch is `defect-correction-baseline`.
This is a pre-existing divergence from earlier reports and is preserved, not corrected. All
working-tree modifications are treated as owner-owned and are not reset, cleaned, stashed or
committed.

Key modified simulation/harness files present in the tree (not exhaustive):

- `src/main/java/com/utdmod/client/research/HarnessInterventionClient.java`
- `src/main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java`
- `src/main/java/com/utdmod/core/RegionManager.java`
- `src/main/java/com/utdmod/core/TensionServerTick.java`
- `src/main/java/com/utdmod/tension/ChunkTensionData.java`
- `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java`
- plus tests and docs (`gameplay_protocol.md`, `docs/architecture_audit/*`).

No new source edits were made in this preflight.

## 3. Approved configuration (ratified decisions)

| Decision | Approved value | Source check |
|---|---|---|
| OD-01 performance | median MSPT ≤ 25 ms, P99 ≤ 45 ms, TPS ≥ 19.0, 64 regions, 500-tick window | recorded; no runtime applied yet |
| OD-06 mob conditioning | `MobConditioningConfig.enabled = false` (production default) | `src/main/java/com/utdmod/mob/MobConditioningConfig.java` default false |
| Modal decay | Option X / Formulation A (`I_{n+1}=I_n e^{-λ_step}`, step = 0.25 s) | documentation only; recurrence unchanged |
| S-channel | `substrateEcologicalStructuralResistanceEnabled = false` | `src/main/java/com/utdmod/config/UTDConfig.java:46` default false |
| modal enabled | `UTDConfig.modalEnabled = false` | `UTDConfig.java:55` default false |

No simulation equation, coefficient, threshold, rate, default or AWE-7 numerical reference was
changed.

## 4. Runtime and mod versions

| Component | Value |
|---|---|
| Minecraft | 1.20.4 |
| Fabric Loader | 0.18.1 (client/server launch), gradle `loader_version=0.15.10` |
| Fabric API (runtime) | 0.97.3+1.20.4 (mods dir); gradle compile `fabric_version=0.92.1+1.20.4` |
| Java | OpenJDK 17.0.17 (`/usr/lib/jvm/java-17-openjdk-amd64`) |
| UTD mod | `1.4.0-road-ecology` (deployed jar name) |
| Baritone (client) | 1.10.4 single combined `baritone-api-fabric-1.10.4.jar` (loads; Dec 4 client log) |
| Companions | architectury 11.1.17, fabric-api 0.97.3, Jade 13.3.1, JustQuests 0.5.3, scriptor 1.2.1 |

Companion jar hashes are identical across `assets/`, `runtime/server/mods/` and
`runtime/client_utd/mods/` (verified in prior preflight).

**Deployed-jar provenance caveat (resolved by rebuild):** the previously deployed
`runtime/server/mods/utdmod-1.4.0-road-ecology.jar` (sha256 `60873519…`, size `3,015,938`) was
built 2026-12-02, i.e. **before** later working-tree harness edits (e.g.
`ServerConsoleTestCommands.java` modified 2026-12-04). It therefore did not represent the current
tree. Run 1 uses a fresh build from the current tree; the resulting sha256/size are recorded in the
evidence package and the same jar is deployed to both server and client.

## 5. Evidence already accepted for S1–S2 (reused, not rerun)

| Stage | Record |
|---|---|
| S1-A/B/C/D | `analysis/AWE_LIVE_VALIDATION/STAGE1/S1-*.md` + `STAGE1/screenshots/` |
| S2-A/B/C/D/E | `analysis/AWE_LIVE_VALIDATION/STAGE2/S2-*.md` |

These are accepted by reference. They are not regenerated merely to raise the evidence count.

## 6. Milestones M1–M5 (reviewed; not rerun)

| Milestone | Substance | Status |
|---|---|---|
| M1 | Disturbance bus (G-01 integration-actuation delivery) | closed/tested |
| M2 | Substrate ↔ ecology redesign, final closure audits | closed |
| M3 | Headless weather dynamics + scheduler verification | closed (headless) |
| M4 | Coverage matrices, AWE-7 reference re-adopted | closed (`MILESTONE_4/MILESTONE_4_IMPLEMENTATION_REPORT.md`) |
| M5 | Live-campaign readiness; harness zero-block regression documented | `M5_CLOSED — LIVE_CAMPAIGN_READY` (`MILESTONE_5/MILESTONE_5_IMPLEMENTATION_REPORT.md`) |

M1–M5 are engineering/offline milestones. They do not satisfy the S3-B live gate and are not
re-executed.

## 7. Telemetry behaviour when the client is closed

All three telemetry channels are **server-side** and independent of any client connection:

- `SemanticTelemetry` — server tick thread → bounded queue → daemon writer →
  `runtime/server/utd_logs/semantic_telemetry/<session>/semantic.jsonl`.
- `ExperimentLogger` — `runtime/server/logs/utd_experiments/<runId>/experiment.jsonl`
  (20-tick snapshots).
- `CausalMutationTelemetry` — `runtime/server/utd_logs/causal_mutations/<session>/mutations.jsonl`.

Therefore closing the client does **not** stop server telemetry; the dedicated server continues
recording while ticking. Enabling flags in the config: `semantic_telemetry_enabled=true`,
`semantic_telemetry_persist=true`, `causal_telemetry_enabled=true`,
`causal_experiment_id=UTD_CAUSAL_ATTRIBUTION_002`.

## 8. Raw telemetry deletion (housekeeping, prior session)

Deleted only **raw runtime dumps** from previous sessions, not report evidence:

- `runtime/server/utd_logs/semantic_telemetry` (13 G)
- `runtime/server/logs/utd_experiments` (4 G)
- `runtime/server/utd_logs/causal_mutations` (467 M)

`analysis/AWE_LIVE_VALIDATION` dropped from 19 G → ~1.1 G; disk free rose to ~59 G. No `.md`,
`.json` census, `.csv` summary or prior report was deleted. Historical audit evidence under
`S3B_*`, `STAGE*`, `MILESTONE_*`, `OFFLINE_COMPLETION` is preserved.

## 9. Outstanding experiments (post-S3-B order)

- Stage 3: S3-B full gate (immediate), S3-C…S3-G, additional S3-H+ actuator coverage
  (village / particle_visual / settlement / mob_behavior), ANCIENT ecological treatment,
  weather onset/cessation/attribution, resource regeneration, terrain wear, actuator interference
  and safety.
- Stage 4: S4-A…S4-E, S4-F (active integration/interpretation lifecycle), S4-G (chunk lifecycle /
  dimension isolation).
- Stage 5: S5-A…S5-H (JustQuests path, Scriptor registration/execution, Jade tooltip,
  optional-dependency matrix, every mob-conditioning band, event delivery, SubstrateSourceRegistry
  enforcement).
- Stage 6: S6-A (long-duration), S6-B (OD-01 performance), S6-C (demo readiness), S6-D if defined.

## 10. Exact S3-B starting procedure (fresh world)

1. Create a **fresh** disposable world with a recorded seed and a new `level-name` (do not reuse
   `world_s3b_fresh`, which has an evolved/degraded region and weather history). Back up
   `server.properties` before editing.
2. Start the dedicated server (protocol §10.1), confirm `Done (` and RCON on
   `127.0.0.1:25575` / `awelive`.
3. Launch the client (`UTD_USERNAME=Dev`, server `localhost:25565`), confirm join.
4. Apply the §12 spawn baseline: verify acceptable biome, read player coords via
   `data get entity Dev Pos`, locate a forest/savanna/plains near spawn, `tp` + `setworldspawn`.
5. Establish a treatment region and an **independent** control region in the same biome, separated
   by at least one region boundary.
6. Record pre-intervention surface censuses (per-chunk surface blocks + cover) for both regions and
   the initial regional/local substrate/ecology state.
7. Issue `/utdharness start mining minecraft:oak_log 100` (dominant log type in the chosen biome).
   Record the harness id; wait for terminal state; read `/utdharness report <id>` and independently
   confirm removals via the server-side block ledger.
8. Record the FORESTRY disturbance type and EXPOSE_DIRT treatment (coarse dirt, not gravel),
   cover thinning, dead-bush thresholds, pattern irregularity.
9. Continue cutting to `SEVERELY_DEGRADED`; record the surface evolution.
10. Stop cutting, leave, return after ≥5000 ticks; record recovery staging (ground before cover).
11. Exercise ANCIENT explicitly against the source rule `maturity > 2.25 && age > 3200` (strict
    both sides; M/D ignored), confirm selection/application and that the independent control does
    not receive it; confirm player-placed blocks are not overwritten.
12. Capture screenshots and exact before/after block states. Save/reload to confirm persistence.

Acceptance for S3-B is exactly as in `live_campaign` §S3-B (coarse dirt not gravel; no gravel in
forestry; dead bush only at STRAINED+; irregular pattern; recovery begins within 2000 ticks;
staged recovery; control unchanged).

## 11. Automation capabilities available

- Dedicated server launcher: `runtime/server/start_server.sh`.
- Client launcher: `runtime/launch_client_local.py` (`UTD_USERNAME`, `UTD_SERVER`).
- RCON client: `runtime/rcon.py` (25575/`awelive`).
- Helpers: `runtime/s3_lib.py`, `s3_surface_census.py`, `s3b_fix_monitor.py`.
- X11: `DISPLAY=:0`, `xdotool`, `xclip`, `import`, `setsid` present.
- Harness: server-side `ExperimentHarnessManager`, client-linked Baritone via
  `HarnessInterventionClient` + `ClientLinkedHarnessInterventionRunner`; independent measurement via
  `InterventionBlockLedger` (`PlayerBlockBreakEvents.AFTER`).

## 12. Known discrepancies / blockers carried forward

1. **Prior live mining run failed the independent count** (`utd-1-mining`: FAILED, 3600-tick
   protocol timeout, `observed_removals=0`) even though Baritone logged a mine task. Two causes are
   consistent with the evidence and are addressed by rebuilding + fresh targeted setup:
   (a) the deployed jar predated the latest harness edits; (b) the requested `oak_log` may not have
   existed inside the target chunk (Baritone can accept a task, wander, and end without breaking the
   requested block in-chunk), and the client's completion path only reports COMPLETED after it has
   observed the executor active. A forest biome will be selected and the target chunk verified to
   contain the dominant log type before starting.
2. **`[UTD] Rejected agent registration for agent0: no pending reservation`** is emitted by the
   *legacy research-agent* path (`ResearchClientAgentManager`), not the client-linked harness
   (`HarnessInterventionRegistry`). It is benign for S3-B but is recorded as a known warning.
3. **Deployed jar provenance** — resolved by rebuild from the current tree; not inherited.
4. **Memory pressure** — 7.6 GiB total, ~1.5 GiB available before preflight; idle Gradle daemon
   stopped to free RAM before launch. Server `-Xmx3G` + client `-Xmx2G` will be monitored; if the
   JVM thrashes, the run is recorded BLOCKED rather than declared a model failure.
5. **Baritone packaging** — the client uses a single combined `baritone-api-fabric-1.10.4.jar`,
   which loads (`baritone 1.10.4` in the Dec 4 client log), contradicting the protocol's "api +
   standalone pair" wording. Non-blocking; recorded only.
6. **Launcher `NATIVES` path** does not exist; launch falls back to `/tmp/utd_client_natives`, which
   worked on Dec 4. Non-blocking.

## 13. Verdict of this preflight

Repository, versions, approved configuration and automation are coherent enough to launch. The
prior S3-B attempt is not treated as a PASS; its evidence remains visible. Run 1 proceeds to a
fresh-world S3-B gate with a rebuilt jar from the current tree, and every result is recorded in the
campaign evidence directory with an explicit PASS/FAIL/BLOCKED/INCONCLUSIVE/NOT EXERCISED verdict.
No model parameter is tuned to make an experiment pass.
