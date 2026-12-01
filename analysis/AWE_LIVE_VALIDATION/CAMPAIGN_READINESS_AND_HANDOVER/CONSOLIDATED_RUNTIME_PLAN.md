# Consolidated runtime plan — UTD live campaign

**Date:** 2026-11-29 (UTC)
**Status:** proposal only. **No session in this plan was executed during the audit.**
**Authorization:** existing owner authorization for Run 1, disposable worlds, local Minecraft
1.20.4, no more than 64 loaded regions, stop at the end of Run 1.

---

## 1. Principles

1. **One blocker at a time.** Do not start Stage 3 in earnest until the S3-B full gate is cleared
   or explicitly accepted by the owner.
2. **Minimise launches without weakening controls.** Group experiments that can share a world and a
   server lifecycle. Split whenever a control would become ambiguous.
3. **Fresh world per destructive group.** Back up before each destructive sub-experiment.
4. **Every session deposits a structured bundle** under
   `analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/<criterion>/`.
5. **Record campaign context** in every launch:
   `-Dutd.campaign.id`, `-Dutd.campaign.stage`, `-Dutd.campaign.criterion`, `-Dutd.campaign.run_label`.
6. **No threshold tuning.** A failure is recorded, not rounded.
7. **No live run until the offline preflight passes.**

---

## 2. Session map

| Session | World | Criteria | Live? | Main dependency |
|---|---|---|---|---|
| R0 | none | offline preflight, instrumentation, provenance | No | current source |
| R1 | fresh `world_s3b_gate` | S3-B full gate | Yes | R0 |
| R2a | fresh `world_s3_effects` | S3-C, S3-D, S3-E, S3-H, S3-J, S3-K | Yes | R1 |
| R2b | `world_s3_effects` (continuation) | S3-F, S3-G | Yes | R2a |
| R2c | fresh `world_s3_ancient` | S3-I, S3-L | Yes | R1; long maturity |
| R3a | `WORLD_C` | S4-A, S4-C, S4-E | Yes | R1 |
| R3b | `WORLD_C` (restart cycle) | S4-B, S4-D, S4-F, S4-G | Yes | R3a |
| R4a | `WORLD_D` | S5-A, S5-B, S5-C, S5-D, S5-H | Yes | R1 |
| R4b | `WORLD_D` (enabled JAR restart) | S5-E, S5-F, S5-L | Yes | R4a |
| R4c | `WORLD_D` | S5-G, S5-I, S5-J, S5-K | Yes | R4a |
| R5a | fresh `WORLD_E` | S6-A, S6-B, S6-D | Yes | R3, R4, G-04 |
| R5b | `WORLD_E` (continuation) | S6-C | Yes | R5a |

This is **11 live sessions** instead of a per-criterion relaunch. The grouping is conservative:
each destructive or restart-dependent group has its own world lifecycle.

---

## 3. R0 — offline preflight (no Minecraft)

**Purpose.** Make the next live session trustworthy.

**Work.**

1. Re-read the governing spec and this package.
2. Record HEAD, branch, dirty-tree summary, UTD JAR SHA-256, Minecraft/Fabric/Java versions.
3. Build both the baseline and the mob-conditioning-enabled JAR from the same source; record both
   hashes and diff the single changed resource.
4. Implement or defer G-04 (S6-D telemetry). If deferred, S6-B/S6-D cannot be evaluated.
5. Decide G-01, G-02, G-03 and G-13 with the owner. Do not apply semantic changes unilaterally.
6. Run:
   ```bash
   ./gradlew test
   ./gradlew build -x test
   ./gradlew runCampaignEvidenceAudit
   ```
7. Prepare the `CAMPAIGN_EVIDENCE/` tree and a session log template.

**Exit criteria.** Tests pass; jar builds; hashes recorded; open semantic decisions either resolved
or explicitly deferred; no live Minecraft launched.

---

## 4. R1 — S3-B full gate (the current blocker)

**World.** Fresh disposable `world_s3b_gate`. Do not reuse `world_b`, `world_s2`, `world_s3b_r4`
or `world_s3b_final`.

**Criteria.** S3-B, S3-B-final-gate.

**Procedure.** Follow `RESUME_HERE.md` §3.2 exactly. In summary:

1. census treatment and control areas;
2. cut the dominant log type until `SEVERELY_DEGRADED` from forestry alone;
3. record surface treatment;
4. stop cutting; sample T0/+500/+1000/+1500/+2000/+5000;
5. independent control with a distinct region identity;
6. save/reload corroboration;
7. exact first-restoration tick versus the 2,000-tick bound.

**Evidence bundle.** `CAMPAIGN_EVIDENCE/S3-B/` and `CAMPAIGN_EVIDENCE/S3-B-final-gate/`.

**Duration.** One server session plus a save/reload; budget several hours including world
generation and maturity time.

**Stop conditions.** See `RESUME_HERE.md` §3.3. In particular: if `Regions=0` persists or the
harness mining task times out, stop and diagnose G-11 before retrying.

**Gate.** Do not start R2a until this passes or the owner accepts a documented deviation.

---

## 5. R2a — Stage 3 destructive effects

**World.** Fresh `world_s3_effects`. Back up before each destructive sub-experiment.

**Criteria.**

| Criterion | Experiment |
|---|---|
| S3-C | Mining area (gravel) vs forestry area (coarse dirt); visual and block-type comparison |
| S3-D | Repeated Baritone traversal; `DIRT_PATH` where threshold met; control route unworn; ledger survives reload |
| S3-E | Isolated 3×3×3 stone removal at Y=-10; ore regeneration depth; control area |
| S3-H | `village` actuator individual trigger/output/control |
| S3-J | `settlement_structure` actuator individual trigger/output/control |
| S3-K | `mob_behavior` actuator individual trigger/output/control |

**Evidence.** One bundle per criterion, plus an actuator coverage matrix row per actuator.

**Duration.** One long server session; S3-D requires at least 10 round-trips and S3-E requires a
sufficient regeneration interval.

**Stop conditions.** Any actuator overwrites the test structure or another actuator's block; any
runaway toggle loop; any exception; any control contamination.

---

## 6. R2b — weather and combined interference

**World.** Continuation of `world_s3_effects`.

**Criteria.** S3-F, S3-G.

**Procedure.**

- S3-F: at least 3 stress/activation/weather cycles; verify rain start/stop thresholds, thunder
  requires stress + activation + transport, hysteresis is real, weather tracks regional state.
- S3-G: all eight actuators simultaneously in one zone; 5,000 ticks; player-built 3×3 wool test
  structure; verify no overwrite, cooldowns, no toggling, each actuator fired at least once, no
  exceptions.

**Client.** Required for particle visual and player-built structure.

**Evidence.** `CAMPAIGN_EVIDENCE/S3-F/`, `CAMPAIGN_EVIDENCE/S3-G/`.

**Stop conditions.** Test structure modified; actuator interference; exception; weather responds to
global rather than regional state.

---

## 7. R2c — ancient treatment and particle visual

**World.** Fresh `world_s3_ancient`, long enough to reach the source-defined maturity threshold.

**Criteria.** S3-I, S3-L.

**Procedure.**

- S3-I: attach a client; record actual rendering or an authoritative dispatch observation for
  `particle_visual`.
- S3-L: drive a region to the source-defined ancient state; verify `applyAncient` is selected;
  record exact before/after block states and positions; adjacent non-ancient control unchanged; no
  player-placed blocks overwritten.

**Evidence.** `CAMPAIGN_EVIDENCE/S3-I/` (including `client_render_evidence.json`),
`CAMPAIGN_EVIDENCE/S3-L/`.

**Stop conditions.** Maturity never reaches the source threshold (record NOT OBSERVED, do not
lower the threshold); ancient treatment selected but no block change; player blocks overwritten.

---

## 8. R3a — Stage 4 lifecycle, part 1

**World.** `WORLD_C` (or a fresh equivalent if `WORLD_C` does not exist).

**Criteria.** S4-A, S4-C, S4-E.

**Procedure.**

- S4-A: develop a chunk, move far enough to confirm unload in the log, run three absence durations,
  return, compare against a force-loaded control.
- S4-C: use evolved state, save/reload, prove the state is preserved and differs from the S2-A
  initial state.
- S4-E: create a region, split it, record new identities and history handling, merge, record the
  contract-consistent result; save/restart after each step.

**Evidence.** One bundle per criterion; include load/unload log lines and region identity records.

**Stop conditions.** Chunk unload cannot be confirmed (record BLOCKED, do not proceed as if it
unloaded); history is silently zeroed without a documented contract.

---

## 9. R3b — Stage 4 lifecycle, part 2

**World.** Continuation of `WORLD_C`, with clean restart cycles.

**Criteria.** S4-B, S4-D, S4-F, S4-G.

**Procedure.**

- S4-B: four region states (GROWING/DORMANT/STRAINED/ANCIENT) across a clean stop/restart; compare
  every field.
- S4-D: trigger a region rebuild, restart during pending work, verify no partial publication, no
  orphan/duplicate chunk, no lost history.
- S4-F: observe `ProductionEpochScheduler` and `BoundedInterpretationScheduler`; verify no silent
  synchronous fallback, active epoch/job, no partial commit, no duplicate commit, coherent next
  epoch, accurate backlog/abort diagnostics.
- S4-G: chunk load/unload around an epoch; no duplicate processing or lost evolution; no
  cross-dimension contamination; independent per-dimension scheduler/publication state; correct
  cleanup.

**Evidence.** Bundles for S4-B/S4-D/S4-F/S4-G; include epoch ids and loaded/ticking status.

**Stop conditions.** Pending-work state cannot be reproduced deterministically (record BLOCKED);
partial epoch exposed; duplicate commit; cross-dimension contamination.

---

## 10. R4a — companions and tooltip

**World.** `WORLD_D`.

**Criteria.** S5-A, S5-B, S5-C, S5-D, S5-H.

**Procedure.**

- S5-A: all four JustQuests objective types, positive and negative cases, duplicate completion,
  completion actuation.
- S5-B: all four Scriptor words, rate limit, tension scaling, regional difference, graceful failure,
  unregistered source.
- S5-C: resolve G-03 first. If an owner-accepted deviation exists, cross-reference the entity
  tooltip against server ground truth for every shown field. Otherwise record BLOCKED.
- S5-D: run all eight configurations; record startup log and active ecology tick for each.
- S5-H: unregistered source, 5-tick rate limit, post-window acceptance.

**Evidence.** One bundle per criterion; S5-D needs one record per configuration.

**Stop conditions.** Companion crash; tooltip fabricates zeros; unregistered source accepted.

---

## 11. R4b — mob conditioning

**World.** `WORLD_D`, restarted with the conditioning-enabled JAR (same source, only the resource
changed).

**Criteria.** S5-E, S5-F, S5-L.

**Procedure.**

- S5-E: default-disabled baseline (no UTD modifiers); enable; verify exact modifier UUID,
  operation and value; remove trigger; verify removal not accumulation; 5 cycles.
- S5-F: mature low-stress region -> heavy disturbance -> attribute shift -> recovery; correlate
  with semantic values.
- S5-L: every band (AVOID/MIGRATE/EXPLORE/BREED/WANDER/STRESS/MODAL): trigger, mechanical change,
  reversal, no duplicate modifiers.

**Evidence.** Bundles per criterion, plus a band matrix.

**Stop conditions.** Modifier accumulation; attribute treated as proof of AI change without
observing the AI change; baseline JAR accidentally used for the enabled run.

---

## 12. R4c — events and public API

**World.** `WORLD_D`.

**Criteria.** S5-G, S5-I, S5-J, S5-K.

**Procedure.**

- S5-G: diagnostic listener for all six event types; payload and world tick; restart cleanup.
- S5-I: all seven state-provider methods, initialized/uninitialized/unloaded/dimension cases,
  authoritative correspondence, immutability, no fabricated neutral values.
- S5-J: every event type, trigger, delivery, payload, listener cleanup.
- S5-K: every source-defined rejection reason, with absence of unintended substrate change.

**Evidence.** Bundles per criterion, plus method/event/reason matrices.

**Stop conditions.** Event delivered after restart; fabricated snapshot values; rejection reason
mismatch; unintended substrate change on rejection.

---

## 13. R5a — sustained runtime, performance and scheduler

**World.** Fresh `WORLD_E`.

**Criteria.** S6-A, S6-B, S6-D.

**Procedure.**

- S6-A: force-load 20 chunks, run at least 20,000 ticks, sample every 1,000 ticks (TPS/MSPT, heap,
  active regions, loaded substrate states, cumulative mutations, exceptions, five fixed chunks).
- S6-B: five load configurations, 500-tick windows, median/p95/p99/max MSPT and TPS; report the
  first load exceeding 10 ms sustained; flag for owner review (OD-01).
- S6-D: per-sample scheduler/workload fields required by amendment H; report staleness
  distribution/max; do not invent a threshold.

**Dependency.** G-04 must be implemented first. Without it, S6-D is `HARNESS_GAP` and S6-B's
scheduler context is incomplete.

**Evidence.** Bundles per criterion; raw per-sample JSONL.

**Stop conditions.** TPS below 18 sustained; continuous heap growth; runaway mutation rate; orphan
regions; ecology frozen; exceptions after startup.

---

## 14. R5b — demonstration walkthrough

**World.** Continuation of `WORLD_E`.

**Criteria.** S6-C.

**Procedure.** One integrated session: forestry cut, leave 5,000 ticks, return; path formation,
coarse dirt/dead bush, edge regrowth, elevated stress, heavier weather, stressed mobs; adjacent
undisturbed forest calmer; Jade comparison; JustQuests objective; Scriptor spell; screenshots.

**Evidence.** Narrative plus screenshots under `CAMPAIGN_EVIDENCE/S6-C/`.

**Stop conditions.** Any component fails in the integrated session; record the failure rather than
editing the narrative.

---

## 15. Final evidence steps

After all sessions:

1. Resolve or record every open gap in `IMPLEMENTATION_AND_HARNESS_GAPS.md`.
2. Update `CRITERION_INVENTORY.csv` verdicts additively; do not rewrite history.
3. Run `./gradlew runCampaignEvidenceAudit` and attach the generated JSON/Markdown.
4. Generate `AWE_LIVE_MANIFEST.sha256` with the amendment-J command and verify every checksum.
5. Write the final report. Do not claim completion while any criterion is `RUNTIME_REQUIRED`,
   `UNVERIFIED`, `BLOCKED` or `NOT EXERCISED`.

---

## 16. What this plan does not do

- It does not authorise a 1,024-region run.
- It does not authorise a production or shared server.
- It does not authorise changing the model to pass a criterion.
- It does not treat a structural evaluator `PASS` as a scientific pass.
- It does not execute any session. Execution requires the next agent to follow
  `RESUME_HERE.md` and the governing specification.
