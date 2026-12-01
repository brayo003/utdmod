# Evidence assessment — UTD live campaign

**Date:** 2026-11-29 (UTC)
**Method:** direct inspection of the governing specification, stage reports, raw logs, censuses and
telemetry. Report summaries were not treated as primary evidence.
**Historical evidence modified by this task:** none.

---

## 1. How evidence was judged

A criterion was classified `EXISTING_VALID_EVIDENCE` only when all of the following held:

1. a live artifact exists (log, census, telemetry, screenshot or command output), not merely a
   narrative claim;
2. the artifact corresponds to the criterion's procedure and control;
3. recorded deviations preserve the criterion's intent;
4. the acceptance elements are present, not inferred.

Where an element is missing, the criterion is `EXISTING_INCOMPLETE_EVIDENCE` or a gap. Where the
only blocker is a live run, it is `RUNTIME_REQUIRED`. Where the implementation cannot produce the
condition, it is `IMPLEMENTATION_GAP` or `HARNESS_GAP`.

No criterion was upgraded because a later report said "PASS". The old matrix's labels were checked
against the underlying evidence.

---

## 2. Stage 1 — runtime smoke tests

| Criterion | Evidence inspected | Assessment |
|---|---|---|
| S1-A | `STAGE1/S1-A.md`, `runtime/server/logs/S1A_startup.log` | Valid. Ready state, 8 actuators, all 3 companions, clean post-fix rerun. |
| S1-B | `STAGE1/S1-B.md`, per-case server logs | Valid. JustQuests/Scriptor/Jade removed one at a time; clean start and stop each time. Covers three of the eight S5-D configurations. |
| S1-C | `STAGE1/S1-C.md`, tooltip capture, `/utdserver chunkinfo` output | Valid for the state-provider cross-reference. The tooltip is entity-targeted, not block-targeted; broader field coverage is assessed at S5-C. |
| S1-D | `STAGE1/S1-D.md`, `/utdserver perf` windows | Valid as a measurement. No numeric pass/fail threshold was invented. |

**Stage 1 conclusion:** no rerun needed for S1-A..S1-D. S1-C does not close S5-C.

---

## 3. Stage 2 — autonomous substrate and ecology

### 3.1 S2-A — deterministic initialization

Two fresh worlds with the same seed produced identical substrate and ecology at the compared
chunk. The recorded deviation (fresh worlds instead of the already-populated `WORLD_A`) preserves
the criterion's intent: a fresh-world initial state is exactly what determinism requires.
**Valid.**

### 3.2 S2-B — loaded autonomous development

The developed chunk F advanced by 0.318 M with 129 real placements; the unloaded control remained
bit-identical; the heartbeat was every 1,200 ticks. **Valid.**

### 3.3 S2-C — endogenous coupling with matched control

What is evidenced:

- derived GM: F 0.651, C 0.664, B 0.391, D 0.207 at A=0;
- substrate observables and succession state recorded over time;
- a matched control was preserved.

What is not evidenced:

- **Condition C was not constructible.** No runtime surface exposes the GM/GD inputs or values.
  Adding a diagnostic command mid-experiment would have been a production change and was correctly
  avoided.
- **GD was not isolable.**
- **F is approximately C (0.6% apart), not F>C as the experiment expected.** The report records
  this rather than hiding it.

**Classification:** `HARNESS_GAP` (observability/control constructibility), not a valid PASS.

### 3.4 S2-D — spatial ecological differentiation

What is evidenced:

- strip gradient 0.431 / 0.367 / 0.338 across the three chunks;
- propagule pressure 6 -> 1,262;
- litter transport 0.0014 -> 0.0715;
- the middle chunk reached an intermediate value.

What is not evidenced:

- **the "no artificial rectangular edges" requirement.** Region boundaries are chunk-granular by
  design, so the expected irregularity was not demonstrated.

**Classification:** `EXISTING_INCOMPLETE_EVIDENCE`. The gradient and transport are real; the edge
requirement is open.

### 3.5 S2-E — controlled perturbation and recovery

What is evidenced:

- substrate activation +0.0326 within 5 ticks in the within-5-tick probe;
- proportional response (observed/predicted 0.977 / 0.999);
- the control showed no step;
- recovery from 0.0458 to 3.1e-5;
- `RATE_LIMITED` verified live.

What is not evidenced:

- **ecological `localDisturbance`.** The integration actuation path does not call the ecological
  `recordHistory` path, so the ecological disturbance signal was never demonstrated. This is a
  wiring gap, not a measurement accident.

**Classification:** `IMPLEMENTATION_GAP`. The substrate half is valid; the ecological half is not.

---

## 4. Stage 3 — physical world effects

### 4.1 S3-A — vegetation actuator placement

3 `short_grass` placements at game ticks 17,305 (x2) and 18,505; 1,200-tick cooldown respected;
the control chunk produced 0 decisions. **Valid.**

### 4.2 S3-B — evidence ledger

| Iteration | Result | Status |
|---|---|---|
| Original build | Surface treatment PASS; recovery FAIL — permanent `STRAINED` latch (`age > 900`, stress 20, lifetime `treesCut >= 28`) | Historical; superseded |
| Addendum A correction | `RECOVERY` engaged (1,223 `REGION_RECOVERING`; stress 18 -> 0) but `visual_restored=0` after ~20,331 ticks | Historical; superseded |
| R2 transition-zone rule | 3,124 `REGION_RECOVERING`; `visual_restored=0`; all 7 censuses byte-identical; contrast gate never fired because the lock was uniform | Historical; superseded |
| Rule N + RERUN4 | 2,162 accepted `coarse_dirt -> grass_block` mutations; 2,138 columns; 54 chunks; `visual_restored=1978`, `visual_regrown=2036`, `visual_exposed=0`; target `-20,-13` coarse 64 -> 39, covers 0 -> 16 | **Confirmed fixed; full gate outstanding** |
| Full gate (fresh cut + independent control) | Pre-existing attempt invalid: `Regions=0`, harness timeouts, empty censuses, failed exports | **Not a valid attempt** |

Why S3-B is not PASS:

1. first ground restoration at tick 2,168 vs the literal 2,000-tick bound (168 over);
2. the control was not independent;
3. RERUN4 was a preserved-state rerun, not a fresh forestry cut.

These are gate requirements, not semantic defects. The owner may accept a documented deviation, but
this audit does not do so on the owner's behalf.

### 4.3 S3-C..S3-G

All are unexercised. The implementation surfaces exist (mining/forestry treatments, grass wear,
resource regeneration, weather coordinator, eight actuators), and no blocker was found in source.
They are `RUNTIME_REQUIRED`, not `IMPLEMENTATION_GAP`.

### 4.4 Amendment C — individual actuator coverage

`FieldActuatorRegistry.initialize()` registers exactly eight actuators:

```
mob_behavior, village, weather, resource_regeneration,
particle_visual, grass_wear, settlement_structure, ecological_vegetation
```

S3-A covers `ecological_vegetation`. S3-G is the combined interference test, not individual
coverage. There is no dedicated evidence for `village`, `particle_visual`, `settlement_structure`
or `mob_behavior`. These are S3-H..S3-K and are `RUNTIME_REQUIRED`.

`particle_visual` additionally requires a client and recorded rendering or an authoritative
dispatch observation. It cannot be closed headlessly.

### 4.5 Amendment D — ancient treatment

`RegionEcologyManager.applyAncient()` exists and is wired. RERUN4 did not reach the source-defined
maturity threshold: maturity 1.06 against 2.25, so `ANCIENT` was never selected. This is
`RUNTIME_REQUIRED` with a recorded NOT OBSERVED attempt. Do not infer that reaching a mature-looking
region means the ancient treatment executed.

---

## 5. Stage 4 — lifecycle and structural integrity

`STAGE4/` exists but is empty. All seven criteria (S4-A..S4-E plus amendment E's S4-F and S4-G)
are `RUNTIME_REQUIRED`.

The implementation surfaces needed by these criteria exist:

- `ProductionEpochScheduler`, `BoundedInterpretationScheduler`, `IntegrationEpoch`;
- `ChunkTensionData` load/unload hooks;
- `RegionManager` persistence and atomic publication;
- `ExperimentLogger` session reset on world load.

No implementation gap was found for Stage 4. The gap is live execution and, for S4-F/S4-G, the
need to observe scheduler internals during shutdown/restart.

---

## 6. Stage 5 — companions, mobs and API

`STAGE5/` exists but is empty.

Pre-steps are verified in `PRE_CAMPAIGN_FINDINGS.md`:

- JustQuests driver interval 5 ticks, `END_SERVER_TICK` hook, four objective types;
- Scriptor registration and four words;
- mob band-to-attribute mapping;
- companion versions.

Live matrices are unexercised:

| Criterion | Assessment |
|---|---|
| S5-A JustQuests | `RUNTIME_REQUIRED` |
| S5-B Scriptor | `RUNTIME_REQUIRED` |
| S5-C Jade | `IMPLEMENTATION_GAP`: entity-only tooltip; no block target; no coupling field |
| S5-D optional matrix | `EXISTING_INCOMPLETE_EVIDENCE`: S1-B covers 3 absent-companion configs + all-present; UTD-alone and single-companion-only are missing |
| S5-E/F mob conditioning | `RUNTIME_REQUIRED` |
| S5-G events | `RUNTIME_REQUIRED`; six event types are declared and all six have production emit sites |
| S5-H source registry | `EXISTING_INCOMPLETE_EVIDENCE`; `RATE_LIMITED` verified in S2-E; `UNREGISTERED_SOURCE` and post-window acceptance missing |
| S5-I state provider | `RUNTIME_REQUIRED`; seven methods exist, no method-by-method live matrix |
| S5-J event provider | `RUNTIME_REQUIRED`; six types, no per-type live delivery matrix |
| S5-K actuation rejection | `RUNTIME_REQUIRED`; seven source-defined reasons, no live rejection matrix |
| S5-L mob bands | `RUNTIME_REQUIRED`; seven bands, no per-band trigger/mechanical/reversal matrix |

---

## 7. Stage 6 and process criteria

| Criterion | Assessment |
|---|---|
| S6-A sustained operation | `RUNTIME_REQUIRED` |
| S6-B performance under load | `RUNTIME_REQUIRED`; owner must set the MSPT threshold (OD-01) |
| S6-C demonstration walkthrough | `RUNTIME_REQUIRED` |
| S6-D scheduler/workload measurements | `HARNESS_GAP`; current telemetry does not emit work units, committed epochs, staleness, superseded/completed jobs, backlogs, or `TickBudgetDiagnostics` per sample |
| PROV-1 build/repository provenance | `EXISTING_INCOMPLETE_EVIDENCE`; HEAD/branch/dirty tree/UTD JAR hashes recorded; per-companion and Baritone SHA-256 are not in one authoritative table |
| PROV-2 evidence manifest | `IMPLEMENTATION_GAP`; no `AWE_LIVE_MANIFEST.sha256` exists |
| SOURCE-1 source inspection | `EXISTING_VALID_EVIDENCE`; `PRE_CAMPAIGN_FINDINGS.md` covers the required components |
| EXEC-1 execution-mode contradiction | `EXISTING_VALID_EVIDENCE`; authorization is unambiguous at the top of the governing document |
| COV-1 final coverage rule | `IMPLEMENTATION_GAP`; criterion-level map exists now, but per-actuator/API/event/band matrices do not |

---

## 8. Pre-existing final-gate attempt — forensic note

Path: `analysis/AWE_LIVE_VALIDATION/S3B_FINAL_GATE_CLEARANCE/`
World: `analysis/AWE_LIVE_VALIDATION/runtime/server/world_s3b_final`
Server log: 1,387,778 lines.

Observed:

- server reached `Done (65.558s)`, player `Dev` joined, RCON sessions were used;
- `[FIELD] ... Regions=0` throughout, including the final sample at tick 2,110,480;
- `utd-1-mining` timed out at tick 1,839,207 after 24 removals;
- `utd-2-mining` timed out at tick 1,891,435 after 0 removals;
- `baseline/`, `census/`, `monitor/`, `telemetry/` are empty;
- shutdown exports failed:
  `Failed to export metadata/configuration/build info/manifest/cover sheet/summary/actuator counts/perturbation counts/region summary`.

Interpretation:

- This is an incomplete, invalid gate attempt. It does not evidence recovery, a control, or a
  fresh cut.
- `Regions=0` and the mining timeouts are a harness/runtime symptom that must be diagnosed before
  the next gate. They are not evidence that the Rule N fix failed.
- The export cascade is explained by the session directory being absent at shutdown. The export
  path now re-creates the directory; this is fixed in `ExperimentLogger`.

Do not edit this directory. If it is referenced later, cite it as an invalid attempt.

---

## 9. Evidence quality rules applied

1. A report's PASS label was not accepted without the underlying artifact.
2. A recorded deviation was accepted only if it preserved the criterion's intent.
3. A later corrected build did not retroactively make an earlier failed iteration valid.
4. A confirmed semantic fix did not automatically clear the full gate.
5. A missing control was not replaced by a nearby observation.
6. A missing diagnostic surface was treated as a harness gap, not as a failed experiment.
7. A preserved-state rerun was not treated as a fresh disturbance.
8. Prose-only evidence was not retro-fitted into the machine evaluator.

---

## 10. Resume log

Append dated entries here after each live session. Do not rewrite earlier entries.

### Template

```
### <session id> — <date>
- Campaign context: id=..., stage=..., criterion=...
- Build: <jar path> SHA-256 <hash>, HEAD <commit>, dirty=<yes/no>
- World: <name>, seed <seed>
- Criteria attempted: ...
- Evidence bundle: analysis/AWE_LIVE_VALIDATION/CAMPAIGN_EVIDENCE/<criterion>/
- Verdict: PASS / FAIL / UNVERIFIED / BLOCKED / NOT EXERCISED
- Reason: ...
- Deviations: ...
- New defects/gaps: ...
- Next action: ...
```

### Entries

_None yet. The audit that created this file performed no live execution._
