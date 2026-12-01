# S3-B — Forestry disturbance surface treatment

**Stage:** 3 (Physical world effects)
**World:** `world_b` (seed `awe_live_stage3_20261122`, seed value `430983785`)
**Date:** 2026-11-23 → 2026-11-24 (UTC)
**JAR:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`d586d92d4509e65f184c5130e5258e0bfda5127f241ac55977cd57d16b891278`,
build id `20261121_072857`
**Verdict:** **FAIL — SOURCE-BUG** (recovery acceptance item)

**Raw evidence (preserved, not regenerated):**
- `runtime/S3B_census_pre.json` — pre-disturbance chunk `(-20,-12)` @ gt 34219
- `runtime/S3B_census_mid.json`, `S3B_census_mid_-20_-13.json`
- `runtime/S3B_census_pre_-21_-11.json` — pre-disturbance target of `utd-4`
- `runtime/S3B_census_rec1_-20_-13.json`, `_rec1_-20_-14.json`, `_rec1_-19_-13.json`
- `runtime/S3B_census_control_-24_-12.json`
- `runtime/S3B_baseline.json`, `runtime/S3B_monitor.jsonl`
- `runtime/server/logs/utd_harness/utd-{1..4}-mining/{record.json,report.md}`
- `runtime/server/logs/utd_experiments/2026-11-23T14-48-21/experiment.jsonl`
- `runtime/server/logs/S3_session.log`
- `screenshots/S3B_00_joined.png` … `S3B_03_chattest2.png`
- `DEFECT_REPORT.md` — root-cause investigation

---

## 1. Method

1. Located a forest test area around chunk `(-20,-12)` in `world_b` and recorded
   its full surface census before any cutting.
2. Used the research harness (client + Baritone) to cut oak logs inside the
   target region, and kept cutting through consecutive runs until the region
   reached `STRAINED` with severity-4 surface scars.
3. Recorded UTD's treatment outcome from the surface census and the
   `perturbation_applied` / `actuator_decision` telemetry.
4. Stopped cutting, left the region alone for >10,000 ticks, then re-censused
   the degraded chunks and the control.
5. Cross-checked the result against production source (`DEFECT_REPORT.md`).

The harness reported `FAILED` for runs `utd-2`, `utd-3`, `utd-4` because the
client Baritone did not self-terminate at the requested count; the server's
3600-tick intervention timeout aborted each run. This is a client/harness
integration observation, not a UTD simulation defect. The server's own ledger
still verified the removals, so the intervention data is usable.

---

## 2. Region and harness record

| Item | Value |
|---|---|
| Region identity | 1 |
| Disturbance | forestry (oak logs); `utd-4` target chunk `(-21,-11)` |
| `utd-2-mining` | FAILED (timeout); ledger 33 oak logs in target chunk |
| `utd-3-mining` | FAILED (timeout); ledger 0 in target chunk, 219 felled + 48 mature trees elsewhere |
| `utd-4-mining` | FAILED (timeout); ledger **10 removed / 10 requested / verified=true**, tick 58935→62533 |
| Region size during S3-B | 1 → 29 chunks (genuine forestry perturbation) |
| Region at gt ≈ 77,613 | `chunks=29 trees=41 mined=229 state=STRAINED stress=20 maturity=0.3794` |
| Region at gt ≈ 941,728 | `chunks=79 trees=47 mined=505 state=STRAINED stress=20 maturity=1.1952 age=46707` |

`utd-4` ended at tick 62533; the recovery census at gt 72841 is therefore
**10,308 ticks after the last cutting**.

---

## 3. Surface result — forestry treatment is EXPOSE_DIRT

Pre-disturbance (gt 34219, chunk `-20,-12`):

| Material | Count |
|---|---|
| `grass_block` | 236 |
| `dirt` | 5 |
| `coarse_dirt` | **0** |
| covers (`short_grass`, `fern`) | 44 + 9 |

Post-disturbance / recovery window:

| Census (gt) | chunk | `grass_block` | `coarse_dirt` | `gravel` | `cobblestone` | covers |
|---|---|---|---|---|---|---|
| 45093 | `-20,-13` | 186 | **63** | 0 | 1 | 1 short grass |
| 72841 | `-20,-13` | 183 | **64** | 0 | 1 | **0** |
| 73722 | `-20,-14` | 222 | **21** | 0 | 6 | **0** |
| 74597 | `-19,-13` | 233 | **11** | 0 | 1 | **0** |
| 75665 | `-24,-12` (control) | 252 | **0** | 0 | 0 | 8 short grass |

- **COARSE_DIRT appeared where grass was exposed** (64, 21, 11 columns), exactly
  the `EXPOSE_DIRT` → `COARSE_DIRT` mapping (`bareGroundFor(EXPOSE_DIRT)`).
- **GRAVEL is absent in every censused chunk** (0), confirming the forestry path,
  not the mining path (`EXPOSE_GRAVEL` → `GRAVEL`).
- **COBBLESTONE scars are present** (1, 6, 1), which means `applyFractured`
  (severity index ≥ 4) executed on some columns; this is the severity-4 rubble
  accent, not the mining treatment.
- **Pattern is irregular**: coarse dirt is interspersed with 183–233 grass
  columns per chunk, and the transitional band (cover thinning) separates bare
  patches from intact grass. It is not a rectangular field.
- **Dead bush**: the process-global counter `visual_dead_bush` is non-zero
  (1805 at the S3-B observation, 10719 later), proving
  `setBlockState(DEAD_BUSH)` executed; however, **no dead bush persisted in any
  censused chunk**. The counter is not treated as proof of persistent placement.
- **Control**: at the time of the observation (gt 75665) `(-24,-12)` had no
  coarse dirt, no rubble and 8 short grass — unchanged. (The control chunk was
  later absorbed into the growing region 1; that does not change the
  contemporaneous control result.)

---

## 4. Recovery result — the failure

The campaign requires **recovery to begin within 2,000 ticks of disturbance
stopping** and to be visibly staged (ground before cover).

- 10,308 ticks after cutting stopped, the three degraded chunks still held
  96 `coarse_dirt` columns and **zero cover**; no ground was restored.
- The session log contains **0** `REGION_COOLING`, **0** `REGION_REHEALED`,
  and **0** `REGION_RECOVERING region=1` events after the region stress reached
  20. Recovery policy never engaged for region 1.
- Region 1 has been `STRAINED stress=20` continuously from gt ≈ 70,000 to
  gt ≈ 934,000.

Root cause (verified in `DEFECT_REPORT.md`):

1. `Region.getState()` returns `STRAINED` for **any region with `age > 900`**
   (`Region.java:272`). Age increments once per 20-tick refresh and never
   decreases. Region 1 switched `DORMANT → STRAINED` at age 901 with
   `meanT = 0.118` and `maturity = 0.105`, i.e. only the age clause could have
   fired, and it never switched back.
2. While `STRAINED`, stress increases +1 per surface column
   (`RegionEcologyManager.java:1481-1482`; up to 4 per 4-tick region step) and
   is decremented only by a `RECOVERY` policy or a `GROWING`/`DORMANT` state.
   `selectPolicy` returns `STRAINED` whenever `currentStress >= 8`
   (`:1690`), so the `currentStress < 4` recovery branch (`:1695`) is
   unreachable. Stress is clamped at 20 and stays there.
3. Independently, `treesCut >= 28` with `meanMemory > 0.05` also forces
   `STRAINED` (`:1690`); the region had lifetime `trees=47` and
   `meanMem=0.6572`.

This is a simulation-semantics defect under Section 13.2. No fix was applied.

---

## 5. Acceptance table

| Acceptance item | Result | Evidence |
|---|---|---|
| COARSE_DIRT appears where GRASS_BLOCK was exposed (not GRAVEL) | **PASS** | 64 / 21 / 11 coarse dirt columns post-disturbance; 0 pre |
| GRAVEL does NOT appear | **PASS** | 0 gravel in `-20,-13`, `-20,-14`, `-19,-13`, control |
| DEAD_BUSH appears at STRAINED+ severity, not at HEALTHY | **NOT DEMONSTRATED (persistent)** | `visual_dead_bush` counter non-zero, but 0 dead bush in censused chunks; counter is process-global |
| Pattern is irregular (patchy, not rectangular) | **PASS** | coarse dirt interspersed with 183–233 grass; transitional cover band |
| Recovery begins within 2,000 ticks of disturbance stopping | **FAIL** | coarse dirt + 0 cover at +10,308 ticks; 0 recovery-policy events for region 1 |
| Recovery is visibly staged (ground before cover) | **FAIL** | no ground restoration occurred, so no staging is observable |
| Control area unchanged | **PASS (at observation time)** | gt 75665 `(-24,-12)`: 252 grass, 2 dirt, 8 short grass, no coarse/rubble |

**Overall S3-B: FAIL — SOURCE-BUG.** The surface-treatment half of S3-B is
demonstrated; the recovery half is not, for a source-level reason.

---

## 6. Disposition

- S3-B recorded as **FAIL — SOURCE-BUG**.
- Run 1 **STOPPED** under Section 13.2.
- S3-C … S3-G **SUSPENDED**; Stages 4–6 **NOT EXECUTED**; Run 2 **NOT STARTED**.
- Worlds and all historical evidence preserved.
- Owner decision required before any correction or continuation.

---

## 7. Post-script (2026-11-24) — corrected-build rerun

The owner later approved a combined substrate-gated correction (see
`../DEFECT_REPORT.md` Addendum A and `../PROVENANCE.md`). The corrected build was
rerun against a disposable copy of this world's exact defective state.

**The verdict above is unchanged.** The corrected rerun is a new experiment and
is recorded separately in `S3-B_corrected.md`: **FAIL — SOURCE-BUG (residual R2,
spatial degradation lock)**. Recovery policy engaged (1,223
`REGION_RECOVERING`; stress 18 → 0), but `visual_restored` stayed 0 over
≈20,331 ticks and the coarse scar did not change. Run 1 remains stopped.
