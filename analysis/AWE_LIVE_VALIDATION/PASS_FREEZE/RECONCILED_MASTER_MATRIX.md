# RECONCILED_MASTER_MATRIX — UTD Live Campaign (Stages 1–6)

**Reconciliation timestamp:** 2026-12-06 EAT · **HEAD:** `93ae4cc` · **Branch:** `defect-correction-baseline`
**Method:** read-only reconciliation of the authoritative ledgers
(`COMPREHENSIVE_CAMPAIGN_CONTINUATION/ACCEPTANCE_MATRIX.md`, `EXPERIMENT_INDEX.md`,
`MASTER_REPORT.md`, `DEPENDENCY_AND_BLOCKER_REGISTER.md`), the Stage 1–3 reports and the
governing `demo/slim/live_campaign`. **No historical verdict was rewritten; no result was
upgraded.**

Status vocabulary: `PASS` · `FAIL` · `PARTIAL` · `INCONCLUSIVE` · `BLOCKED` · `NOT EXERCISED`.
A `PASS` means its actual acceptance criteria were satisfied — at the recorded scope where a
limitation is attached (see `PASS_FREEZE_MANIFEST.md` §3).

Column key:
**(3)** latest authoritative verdict · **(4)** historical verdict if different (Run-1 vs continuation) ·
**(6)** frozen in the PASS freeze? · **(9)** can proceed **without** correcting another failure? ·
**(10)** reason for suspension.

---

## Master matrix (40 experiments)

### Stage 1 — Initialization and baseline

| ID | Original acceptance criteria | Latest | Historical | Frozen | Evidence | Outstanding criteria | Dependencies | Independent? | Suspension |
|---|---|---|---|---|---|---|---|---|---|
| S1-A | Server starts; all 8 actuators registered; no crash | PASS | PASS (prior) | **YES** | `STAGE1/S1-A.md` | — | — | — | — |
| S1-B | Boots with each companion absent; no crash | PASS | PASS (prior) | **YES** | `STAGE1/S1-B.md` | — | — | — | — |
| S1-C | Jade/provider matches authoritative state | PASS | PASS (prior) | **YES** | `STAGE1/S1-C.md` + screenshots | L1 pixels (ledger) | — | — | — |
| S1-D | Baseline performance measured; no invented threshold | PASS | PASS (prior) | **YES** | `STAGE1/S1-D.md` | OD-01 threshold (separate) | OD-01 (owner) | — | — |

### Stage 2 — Substrate and autonomous development

| ID | Original acceptance criteria | Latest | Historical | Frozen | Evidence | Outstanding criteria | Dependencies | Independent? | Suspension |
|---|---|---|---|---|---|---|---|---|---|
| S2-A | Deterministic init (two same-seed worlds identical) | PASS | PASS (prior) | **YES** | `STAGE2/S2-A.md` | — | — | — | — |
| S2-B | Loaded autonomous dev; unloaded control static | PASS | PASS (prior) | **YES** | `STAGE2/S2-B.md` | — | — | — | — |
| S2-C | Endogenous coupling > matched control | PASS¹ | PASS (prior) | **YES** | `STAGE2/S2-C.md` | "depth grows faster" NOT demonstrated; Condition C not executed | — | — | — |
| S2-D | Spatial gradient across adjacent chunks | PASS¹ | PASS (prior) | **YES** | `STAGE2/S2-D.md` | G-13 rectangular-edge acceptance | G-13 (owner) | — | — |
| S2-E | Perturbation→activation within rate limit; recovery | PASS¹ | PASS (prior) | **YES** | `STAGE2/S2-E.md` | ecological `localDisturbance` increase NOT demonstrated | — | — | — |

### Stage 3 — Ecology and actuators

| ID | Original acceptance criteria | Latest | Historical | Frozen | Evidence | Outstanding criteria | Dependencies | Independent? | Suspension |
|---|---|---|---|---|---|---|---|---|---|
| S3-A | Bounded vegetation placement; control clean | PASS | PASS | **YES** | `STAGE3/S3-A.md` | — | — | — | — |
| S3-B | Forestry severity→SEVERELY_DEGRADED→GRAVEL/COARSE within 2000 t; independent control; ancient | **FAIL** (rerun4 partial) | FAIL | no | `CAMPAIGN_EVIDENCE/S3-B/`, `S3B_RERUN4/`, `S3B_FINAL_VERDICT.md` | full recovery gate; control independence; ancient | A9 (F) | **NO** | preserved failure — owner decision |
| S3-C | Mining & forestry produce a distinguishable degraded surface | **FAIL** | FAIL | no | `EXPERIMENTS/S3-C_mining_vs_forestry.md` | both arms fail to advance; reachability | A9 + A10 | **NO** | preserved failure — Category B |
| S3-D | Path forms along walked route; persists after reload | PASS | PASS | **YES** | `EXPERIMENTS/S3-D_terrain_wear.md` | A7/A8 findings (non-blocking) | — | — | — |
| S3-E | Ore deposits under gate; host restrictions respected | PASS (live) | not exercised | **YES** | `EXPERIMENTS/S3-E_resource_regeneration.md` | deposits only in first ~1.5 h | OBS-4 (resolved) | — | — |
| S3-F | Disturbance→regional rain/thunder transitions observable | INCONCLUSIVE | not exercised | no | `EXPERIMENTS/S3-F_weather_coupling.md` | transition never exercised; obs gap | A11/A15 (E) | — | inconclusive |
| S3-G | Combined actuators: no conflicting block toggling; structures intact | **FAIL** (safety PASS) | not exercised | no | `EXPERIMENTS/S3-G_actuator_interference.md` | "no-toggling" criterion FAILED (A12) | A12 (F) | **NO** | preserved failure — Category B |
| S3-H | `mob_behavior` registration+dispatch; disabled default; enabled output | PARTIAL | not exercised | no | `EXPERIMENTS/S3-H_mob_behavior.md` | enabled conditioning output BLOCKED | A13 (G) | partial | suspended (A13) |
| S3-I | `village` registration+dispatch; trigger; output | PASS¹ | not exercised | **YES** | `EXPERIMENTS/S3-I_village.md` | COLLAPSE/TRADE/MIGRATION/… branches NOT EXERCISED | A9 (to reach STRAINED) | — | — |
| S3-J | `particle_visual` registration+dispatch; trigger; spawn; rendered | PARTIAL PASS | not exercised | no | `EXPERIMENTS/S3-J_particle_visual.md` | rendered visual NOT VERIFIED; negative control degenerate | semantic (F) | partial | suspended (E/F) |
| S3-K | `weather` registration; per-chunk dispatch; world-level transitions | BLOCKED / INCONCLUSIVE | not exercised | no | `EXPERIMENTS/S3-K_weather.md` | per-chunk path hard-skipped; effect not isolable | A14/A15 (F/E) | **NO** | suspended |
| S3-L | Ancient ecological treatment via the succession path | NOT EXERCISED | not exercised | no | (none) | not reached | A9 succession path | **NO** | suspended |

### Stage 4 — Persistence, dormancy and lifecycle

| ID | Original acceptance criteria | Latest | Historical | Frozen | Evidence | Outstanding criteria | Dependencies | Independent? | Suspension |
|---|---|---|---|---|---|---|---|---|---|
| S4-A | Unloaded region evolves; dormancy writes contract; unload event + 3 durations + control | PARTIAL | not exercised | no | `EXPERIMENTS/S4-A_dormant_evolution.md` | unload-event, 3 durations, control | OBS-3 (F, owner) | **YES** | — |
| S4-B | Four-region (GROWING/DORMANT/STRAINED/ANCIENT) persistence across restart | PARTIAL | not exercised | no | `EXPERIMENTS/S4-B_S4-C_persistence.md` | STRAINED/ANCIENT/GROWING regions | A9 (need STRAINED) | **NO** | suspended |
| S4-C | Save/reload restores the evolved state (not re-init) | PASS | not exercised | **YES** | `EXPERIMENTS/S4-B_S4-C_persistence.md` | single DORMANT region only (scope) | — | — | — |
| S4-D | Restart during pending work captured | INCONCLUSIVE | not exercised | no | `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md` | epoch telemetry to confirm in-flight | OBS-1 (E, instrumentation) | **NO** | suspended (obs) |
| S4-E | Region identity through split/merge | NOT EXERCISED | not exercised | no | (none) | not run | — | **YES** | — |
| S4-F | Scheduler/epoch/interpretation observable; no partial commit | PARTIAL | not exercised | no | `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md` | epoch/backlog/abort telemetry absent | OBS-1 (E) | **NO** | suspended (obs) |
| S4-G | Chunk lifecycle & dimension isolation | PARTIAL / INCONCLUSIVE | not exercised | no | `EXPERIMENTS/S4-D-F-G_lifecycle_dimension.md` | per-dimension view absent | OBS-2 (E) | **NO** | suspended (obs) |

### Stage 5 — Companion integrations and public API

| ID | Original acceptance criteria | Latest | Historical | Frozen | Evidence | Outstanding criteria | Dependencies | Independent? | Suspension |
|---|---|---|---|---|---|---|---|---|---|
| S5-A | JustQuests evaluation + actuation | PASS | not exercised | **YES** | `EXPERIMENTS/S5-A_justquests.md` | — | — | — | — |
| S5-B | Scriptor registration + word execution | PASS | not exercised | **YES** | `EXPERIMENTS/S5-B_scriptor.md` | `CHUNK_UNLOADED`/`UNREGISTERED_SOURCE` source-verified only | — | — | — |
| S5-C | Jade tooltip cross-reference | PASS¹ | not exercised | **YES** | `EXPERIMENTS/S5-C_jade.md` | L1 pixels not captured | — | — | — |
| S5-D | 8-config optional-dependency matrix | PASS¹ (reduced subset) | not exercised | **YES** | `EXPERIMENTS/S5-D_optional_dependency.md` | C2/C3/C4 NOT EXERCISED | G-14 | — | — |
| S5-E | Mob attribute mapping | BLOCKED | not exercised | no | (ref. `S3-H_mob_behavior.md`) | not runnable | A13 (G) | **NO** | suspended |
| S5-F | Mob causal chain | BLOCKED | not exercised | no | (ref. `S3-H_mob_behavior.md`) | not runnable | A13 (G) | **NO** | suspended |
| S5-G | Event-system live delivery | BLOCKED | not exercised | no | mechanism unit-covered (`UTDEventProviderTest`, `RegionLifecycleEventTest`) | needs a diagnostic-listener build | source change (separate approval) | **NO** | suspended |
| S5-H | SubstrateSourceRegistry enforcement | PASS | not exercised | **YES** | `EXPERIMENTS/S5-H_registry.md` | `UNREGISTERED_SOURCE` not live | — | — | — |

### Stage 6 — Long-duration and combined operation

| ID | Original acceptance criteria | Latest | Historical | Frozen | Evidence | Outstanding criteria | Dependencies | Independent? | Suspension |
|---|---|---|---|---|---|---|---|---|---|
| S6-A | Long-duration endurance (sustained operation) | NOT EXERCISED | not exercised | no | (none) | not run | — | **YES** | — |
| S6-B | Combined load under an approved MSPT threshold | NOT EXERCISED | not exercised | no | (none) | threshold unset | OD-01 (owner) | **NO** | suspended (OD-01) |
| S6-C | Demonstration walkthrough | NOT EXERCISED | not exercised | no | (none) | not run | — | **YES** | — |
| S6-D | Per-sample scheduler/workload fields (Amendment H) | NOT EXERCISED | not exercised | no | (none) | not run | OBS-1 (scheduler telemetry) | **NO** | suspended (obs) |

¹ **PASS frozen at recorded scope** (carries a preserved limitation). These are **not** upgrades.

---

## Category A — outstanding experiments eligible for the next independent phase

These are PARTIAL / INCONCLUSIVE / BLOCKED / NOT EXERCISED experiments that can still produce
useful independent evidence **without** changing simulation semantics or repairing an existing
failure.

**A-1. Runnable now (no unresolved-defect dependency, no source change):**
- **S4-A** — complete the unload-event, the three observation durations, and the independent
  control (must be >400 blocks from world spawn; spawn-chunk retention lesson).
- **S4-E** — region identity through split/merge (harness scenario; no semantics change).
- **S6-A** — long-duration endurance run.
- **S6-C** — demonstration walkthrough.

**A-2. Runnable only with a separately-approved change / owner decision (currently suspended):**
- **S4-D**, **S4-F**, **S6-D** — need explicit epoch/backlog/abort scheduler telemetry (OBS-1;
  instrumentation = separate approval).
- **S4-G** — needs a dimension-scoped command view or a second-dimension region (OBS-2).
- **S3-J** (rendered-visual portion) — needs client-side pixel capture (observability only).
- **S6-B** — needs the OD-01 MSPT threshold (owner decision).
- **S3-K** — needs a decision on the design-skipped per-chunk `weather` path (A14) and an
  isolable weather baseline (A15).

**A-3. Suspended — depend on a known failure (do NOT run as if independent):**
- **S3-L**, **S4-B** (R3/R4 arms) — require a `SEVERELY_DEGRADED`/`ANCIENT` region reachable only
  via the A9 succession path (blocked by S3-B).
- **S5-E**, **S5-F** — blocked by A13 (`mob_conditioning_enabled=false`; no live toggle).
- **S5-G** — blocked (requires a diagnostic-listener build).

## Category B — known failures (preserved, not to be repeated)

- **S3-B** — forestry surface gate not reached within the bound; class F (+ partial D);
  needs an owner architectural decision (accept FAIL vs sanction a model change).
- **S3-C** — mining vs forestry could not produce a distinguishable degraded surface; classes
  F + D; reproduces the S3-B stage-advance blocker at EARLY_DISTURBANCE and adds reachability.
- **S3-G** — combined-actuator "no-toggling" criterion failed (40 positions toggled, anomaly
  A12; safety PASS, 18/18 wool intact); class F.

Preserve their evidence. Do not rerun them merely to obtain another result. They belong in the
later consolidated defect-resolution programme (`DEFERRED DEFECT RESOLUTION`).

---

## Counts (of 40 Stage 1–6 experiments)

| Status | Count | Experiments |
|---|---|---|
| PASS (frozen) | **19** | S1-A/B/C/D, S2-A/B/C/D/E, S3-A/D/E/I, S4-C, S5-A/B/C/D/H |
| FAIL (preserved) | **3** | S3-B, S3-C, S3-G |
| PARTIAL | **6** | S3-H, S3-J, S4-A, S4-B, S4-F, S4-G |
| INCONCLUSIVE | **2** | S3-F, S4-D |
| BLOCKED | **4** | S3-K, S5-E, S5-F, S5-G |
| NOT EXERCISED | **6** | S3-L, S4-E, S6-A, S6-B, S6-C, S6-D |

**Run-outcome retention:** where multiple runs produced different outcomes these are kept
distinct and not collapsed — e.g. **S3-B**: original run **FAIL**, rerun-4 **partial**
(uniform-degradation fix confirmed live, gate still not PASSed); **S4-B**: batch-1 **PARTIAL**
(single DORMANT region) vs the full four-region matrix still outstanding.

**Global note:** a global PASS must not be issued while any mandatory criterion is FAIL or
NOT EXERCISED (see `demo/slim/live_campaign` §15 and the appended amendment).
