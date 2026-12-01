# S3-B — Post-Implementation Live Recovery Validation

**Stage:** 3 (Physical world effects)
**Experiment:** Single controlled, additive S3-B recovery validation on the
newly verified implementation (Rules N, M, R)
**Build under test:** `utdmod-1.4.0-road-ecology.jar`, SHA-256
`61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d`,
build `20261124_124410`
**Commit baseline:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (dirty tree; the
owner-approved N/M/R corrections are uncommitted, as authorized)
**World:** `runtime/server/world_s3b_postlive1` — a fresh disposable copy of the
preserved `world_b` defective state
**Date:** 2026-11-24 (EAT)
**Authority:** the owner authorization recorded at the top of `check.txt`
(post-implementation S3-B live recovery validation)
**Verdict:** **FAIL** — the required surface recovery is not demonstrated by the
persisted terrain census. (Control region preserved: PASS.)

> This report is additive. It neither replaces nor rescores
> `STAGE3/S3-B.md` (original, FAIL — SOURCE-BUG) or
> `STAGE3/S3-B_corrected.md` (two corrected reruns, FAIL — RESIDUAL
> SOURCE-BUG). All prior evidence and verdicts remain in place.

---

## 1. Build and JAR provenance

| Item | Value | Check |
|---|---|---|
| Authorized JAR (source) | `build/libs/utdmod-1.4.0-road-ecology.jar` | `61a47d98…` ✓ matches authorization |
| Deployed runtime JAR | `runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `61a47d98…` ✓ identical to source |
| Stale JAR replaced | previous runtime mod `545616ba…` (rerun-2 build) | backed up to `mods/utdmod-1.4.0-road-ecology.jar.bak-s3bimpl` before deployment |
| Minecraft / loader | 1.20.4 / Fabric loader 0.18.1 | `server.properties`, boot log |
| Java | OpenJDK 17.0.17 (`-Xmx3G -Xms1G`) | boot log |
| Commit baseline | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `git rev-parse HEAD` ✓ |

The load banner confirmed `utdmod 1.4.0-road-ecology` and no stale/different
JAR was loaded (`Done (12.927s)!`, RCON live). Provenance matched; the run
proceeded.

---

## 2. Original-world preservation verification

| Item | Value |
|---|---|
| `world_b/data/utd_region_state.dat` before copy | `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` |
| `world_b/data/utd_region_state.dat` after run | `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` (identical) |

The original `world_b` was never opened by the server and is unchanged. The
experiment ran only against the disposable copy.

---

## 3. Disposable-world identity

| Item | Value |
|---|---|
| Copy | `runtime/server/world_s3b_postlive1` (fresh copy of `world_b`) |
| Region-state at copy time | `b817a477…` (identical to `world_b`) |
| `level-name` | `world_s3b_postlive1` (unique; no `utd-1..4` reuse) |
| Region-state after run | `90b7a8218ca5f6f7bca91a9e6e0b3d677afdaccffbd9f09bb8536d332b9df96a` (the copy persisted its own run — expected) |
| Loaded regions | 2 (identity 1 = 79 chunks; identity 2 = 1 chunk) — within the 64-region cap |

---

## 4. Initial-condition census (§4 precondition)

Persisted local units at boot (read from the copy before disturbance/at t0):

- `schemaVersion 2`, `localUnits 127`, `regions 2`
- Stage histogram: **`{FRACTURED: 126, HEALTHY: 1}`**; units with
  `degradation > 0`: **126**
- Uniform degraded signature — 126 units at
  `stage=FRACTURED deg=4.000 rec=0.000 ground=1.000 veg=0.000 regen=0.000 stab=0.000`

Region 1 (hydrated): `identity=1 chunks=79 age≈48,803 maturity≈1.1970
state=STRAINED trees=47 mined=505 stress=0`, centroid `-21.03,-10.86`,
members spanning `x∈[-26,-15]`, `z∈[-15,-6]`. Region 2: 1 chunk, `DORMANT`.

**Precondition satisfied:** the target contains a sufficiently extensive,
uniformly-degraded interior (126 contiguous FRACTURED units) to exercise Rule N.
No source code or acceptance criterion was altered to obtain it.

Baseline surface census, target chunk `(-20,-13)` @ gt **986,691**:
`coarse_dirt 64, grass_block 183, cobblestone 1, dirt 1, unknown 7; covers {}`.

---

## 5. Experiment tick timeline

| Event | Gametime | Wall (EAT) |
|---|---|---|
| Server boot (world_s3b_postlive1) | — | 16:34:02 |
| Precondition / t0 diag | 983,644 | 16:34 |
| **t0 — recovery clock start** | **985,583** | 16:36 |
| Baseline target census `(-20,-13)` | 986,691 | 16:37 |
| Baseline control census `(-12,-11)` | 987,872 | 16:38 |
| Mid diag | 988,863 | 16:39 |
| Mid target census `(-20,-13)` | 989,649 | 16:39 |
| Final diag | 1,001,312 | 16:49 |
| Final target census `(-20,-13)` | 1,002,300 | 16:50 |
| Final control census `(-12,-11)` | 1,003,488 | 16:51 |
| Server last log / "Can't keep up!" | ≈ last processed tick | 16:51:53 |
| Host reset terminated the server | — | ≈ 17:06–17:07 |

- **Onset window** (`t0 + 2,000`) ended at gametime **987,583**.
- **Prescribed 5,000-tick window** ended at gametime **990,583**.
- The final target census is at `t0 + 16,717` ticks — **≈3.3× the 5,000-tick
  window and ≈8.4× the 2,000-tick onset requirement**.

---

## 6. Disturbance cessation record

This run tests recovery of the **preserved defective state**; no new
disturbance (no cut, no harness) was issued during the run, so there is no
discrete cutting event to cease. Consistent with the two corrected reruns, the
"disturbance cessation" boundary is the start of observation of the
already-degraded region:

- **t0 = gametime 985,583** (recorded at control setup, before the t0 censuses).
- No player, harness or instrumentation disturbance was applied afterwards.
- The recovery-only isolation of reruns 1–2 was preserved.

---

## 7. Recovery onset measurements

| Measurement (t0 → final) | Target chunk `(-20,-13)` |
|---|---|
| Surface census @ gt 986,691 (t0+1,108) | 64 coarse_dirt, 183 grass_block, 1 cobblestone, 1 dirt, 7 unknown; covers `{}` |
| Surface census @ gt 989,649 (t0+4,066, mid) | **identical** to t0 |
| Surface census @ gt 1,002,300 (t0+16,717, final) | **63 coarse_dirt, 184 grass_block, 1 cobblestone, 1 dirt, 7 unknown; covers `{}`** |

**No recovery onset is observable in the persisted surface.** Across 16,717
ticks the target chunk changed by a net **−1 coarse_dirt / +1 grass_block** —
i.e. essentially nothing. The uniform coarse-dirt scar did not begin reverting
to grass within the 2,000-tick onset window (nor within the 5,000-tick window,
nor within the full ≈16,700-tick run).

Live process counters (supplementary only, §7): `visual_restored` rose
0 → 2 → 11 → 45 and `visual_regrown` 1 → 3 → 7 → 32 during the run, while
`visual_scars` stayed 0. These paths are **not** sufficient to establish PASS;
the authoritative, persisted surface census above shows no restoration at the
target.

---

## 8. Per-unit diagnostic measurements

The implementation does move the **local succession state** off `FRACTURED`
(an improvement over the corrected reruns, where it did not):

| Snapshot | Stage histogram (127 units) | Target `(-20,-13)` local unit |
|---|---|---|
| Boot (t0) | FRACTURED 126, HEALTHY 1 | FRACTURED; deg 4.000, rec 0.000, ground 1.000, veg 0.000, regen 0.000, stab 0.000 |
| Mid (gt ≈ 988,863) | **FRACTURED 83, EARLY_RECOVERY 43, HEALTHY 1** | EARLY_RECOVERY; deg 3.9113, rec 0.1267, ground 0.9747, veg 0.0380, regen 1.0000, stab 0.0101 |
| Final (gt ≈ 1,001,312) | **FRACTURED 79, EARLY_RECOVERY 47, HEALTHY 1** | EARLY_RECOVERY; deg 3.7911, rec 0.2984, ground 0.9403, veg 0.0895, regen 1.0000, stab 0.0239 |

So the local model now (a) lets units leave `FRACTURED` into `EARLY_RECOVERY`
and (b) slowly advances `recover`/`ground`/`veg` on the target unit. However,
after 16,717 ticks the target local unit is still at `recover = 0.30` with
`ground = 0.94` (mostly bare) and `degradation = 3.79` — recovery is orders of
magnitude too slow to satisfy a 2,000-tick criterion, and it has **not** yet
produced visible terrain restoration in the target chunk.

Per-unit availability limitation: the harness exposes the persisted local-unit
records (`utd_region_state.dat`) and the process-session counters, but **not**
per-unit raw/applied neighbour pressure, fresh-vs-historical disturbance energy,
or the selected branch/action per unit in this build. The fresh-decay (Rule M)
and spread-only (Rule N) intermediates therefore could not be logged per unit
during this experiment, and no production source was modified to add
instrumentation (per §6).

---

## 9. Persisted terrain changes

Synopsis (authoritative — persisted chunk surface censuses via
`s3_surface_census.py`):

| Chunk | Baseline (gt) | Final (gt) | Net change |
|---|---|---|---|
| Target `(-20,-13)` | gt 986,691: 64 coarse / 183 grass / 1 cobble / 1 dirt / 7 unknown | gt 1,002,300: **63 coarse / 184 grass** / 1 cobble / 1 dirt / 7 unknown | **−1 coarse, +1 grass** (no meaningful restoration) |
| Control `(-12,-11)` | gt 987,872: 6 dirt / 241 grass / 9 unknown; covers fern 7, short_grass 1 | gt 1,003,488: **identical** | **none (unchanged)** |

No gravel appeared in the target (0 gravel throughout). No dead_bush persisted
in the censused chunk (`visual_dead_bush` process counter = 1, supplementary).

---

## 10. Control-region comparison

The control chunk `(-12,-11)` (force-loaded as a 3×3 block area, `x∈[-13,-11]`,
`z∈[-12,-10]`) lies **outside** region 1 (region-1 members span `x∈[-26,-15]`)
and formed no region of its own (region total remained 2). It received no
disturbance and registered as a healthy, grass-dominated surface.

- t0: 241 grass_block, 6 dirt, 9 unknown; covers fern 7, short_grass 1
- final: **byte-identical** (241 grass_block, 6 dirt, 9 unknown; covers fern 7,
  short_grass 1)

**Control region unchanged: PASS.** (This is a genuine independent control,
unlike the `(-24,-12)` chunk used in earlier S3-B records, which had been
absorbed into region 1.)

---

## 11. Acceptance criteria (S3-B, unchanged)

| # | Acceptance item | Verdict | Evidence |
|---|---|---|---|
| 1 | `COARSE_DIRT` appears where `GRASS_BLOCK` was exposed (not `GRAVEL`) | **PASS (inherited, preserved)** | Original censuses; this run added no new exposures and did not alter the scar family |
| 2 | `GRAVEL` does not appear in the forestry area | **PASS (for censused chunk)** | 0 gravel in the target chunk at t0 and final |
| 3 | `DEAD_BUSH` appears at `STRAINED+`, not at `HEALTHY` | **NOT DEMONSTRATED (persistent)** | `visual_dead_bush` counter = 1 (process-global); no dead_bush persisted in the censused chunk |
| 4 | Pattern is irregular (patchy, not rectangular) | **PASS (inherited)** | Original 64/21/11 coarse pattern; no rectangular pattern introduced |
| 5 | **Recovery begins within 2,000 ticks of disturbance stopping** | **FAIL** | Target chunk surface census essentially unchanged (64→63 coarse_dirt) after 16,717 ticks (≈8.4× the window); `visual_restored` is supplementary and cannot establish PASS |
| 6 | **Recovery visibly staged: ground before cover** | **FAIL (blocked on #5)** | No ground restored at the target, so no staging is observable; target covers remain `{}` |
| 7 | Control area unchanged | **PASS** | Independent control `(-12,-11)` byte-identical from t0 to final |

**Overall: FAIL** (recovery half not demonstrated by persisted terrain census).
The control and the inherited surface-treatment items pass; the decisive
recovery items (#5, #6) fail.

---

## 12. Evidence paths and hashes

All under `analysis/AWE_LIVE_VALIDATION/` unless noted.

| Artifact | SHA-256 |
|---|---|
| `S3B_POST_IMPL_LIVE/postlive1_precondition_localunits.txt` (gt 983,644) | `df828806bbe84da4cd0ac40df57e92f383a62fad5bb1c8fa937cdcf686a1c9dd` |
| `S3B_POST_IMPL_LIVE/postlive1_regioninfo.txt` | `b8d768c72079422d52ea2566ee34a1a6b7a1f7962f72395c639051fe8efb0f86` |
| `S3B_POST_IMPL_LIVE/S3Bpostlive1_t0_diag.txt` | `7d4e343263093c70504dec1c8857a22916b73147992400945233e44d560994f3` |
| `S3B_POST_IMPL_LIVE/postlive1_control_setup.txt` (t0 = 985,583) | `f943cab4e40bfa5053bdcb34efa5ce794bcb9c6bcbf90848c759adec78519934` |
| `S3B_POST_IMPL_LIVE/postlive1_census_t0_m20_m13.json` (gt 986,691) | `7e60ecc76698e0004f0aa357745f7d852f15d29b40cdfc2599359cbb3c55f58e` |
| `S3B_POST_IMPL_LIVE/postlive1_census_t0_control_m12_m11.json` (gt 987,872) | `b0a73f342ea7ff0cb82f088573f73e4071b2955e78fa0edb8c5f126ba80f78d9` |
| `S3B_POST_IMPL_LIVE/postlive1_mid0_diag.txt` (gt 988,863) | `fc160328b6008c58d093dfe78d6fca2a557fd0602c863080f7e9c83dea4d5b95` |
| `S3B_POST_IMPL_LIVE/postlive1_census_mid_m20_m13.json` (gt 989,649) | `ce8764028092d5b5266f28345f56d86d479c80152a36f9446a8d23d5f804d466` |
| `S3B_POST_IMPL_LIVE/postlive1_live_localunits_mid.txt` | `ad152590d84805ccd3c400e03ef8f963dde53cd727e9c1d7ee21e6306fdc1a5c` |
| `S3B_POST_IMPL_LIVE/postlive1_final_diag.txt` (gt 1,001,312) | `952108887ca61e0d2da9f2ba01cb65f02153270b65863b5ca8d430331917dddf` |
| `S3B_POST_IMPL_LIVE/postlive1_live_localunits_final.txt` | `4a85c44b352016d3c96be4585dd32d07a9a7110c86cf15fc7ce89cfd3c99e23e` |
| `S3B_POST_IMPL_LIVE/postlive1_census_final_m20_m13.json` (gt 1,002,300) | `10a7dd9cb8d1350020fd771d3abb97ff2b257650065f7ecd7b9d6761cb479d2c` |
| `S3B_POST_IMPL_LIVE/postlive1_census_final_control_m12_m11.json` (gt 1,003,488) | `b65f0133b9c1eb84eb2dc27b237879d37de6e70e826dc728b47b59516ee9d38e` |
| `runtime/server/logs/S3Bpostlive1_server.log` (811,156 bytes) | `8e51e50367071b62cdcb11d77851dde6e9689e74f4ee7890b85ff70895cb6da1` |
| `runtime/server/world_s3b_postlive1/data/utd_region_state.dat` (final) | `90b7a8218ca5f6f7bca91a9e6e0b3d677afdaccffbd9f09bb8536d332b9df96a` |
| `runtime/server/world_b/data/utd_region_state.dat` (original, preserved) | `b817a477e6baa17768919c14a794256332eb02a6217d5052555944e23c56c1ef` |
| Build JAR `build/libs/utdmod-1.4.0-road-ecology.jar` | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` |
| Deployed `runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `61a47d9836dbbc95fe207164903ba78e9b125e83722f35385c97554acd85f52d` |
| Run telemetry `runtime/server/logs/utd_experiments/2026-11-24T16-33-50/experiment.jsonl` | 991,651,632 bytes (≈992 MB); retained in place, not hashed here to avoid disk pressure |

No historical record was overwritten, renamed, deleted or regenerated. No
commit or push was made. `build/libs/…-sources.jar` and all prior S3-B evidence
are untouched.

---

## 13. Runtime performance and loaded-region maximum

| Metric | Value |
|---|---|
| Loaded regions (max) | **2** (region 1 = 79 chunks; region 2 = 1 chunk) — within the 64-region cap |
| Max chunks in a region | 79 |
| Force-loaded chunks | 32 (region) + 9 (control) = 41 |
| Retained local units | 127 |
| Region steps by final diag | 4,601 (4,597 regions processed) |
| Local succession updates by final diag | 6,895 |
| `blocks_applied` by final diag | 279 (whole session) |
| Server TPS warning | `Can't keep up! … Running 12438ms or 248 ticks behind` near the end (host under heavy load) |
| Host conditions | disk **100% full** (~3 GB free), swap/zram pressure, load average > 7; a host reset terminated the server at ≈17:06 |

---

## 14. Deviations and missing measurements

1. **Host reset (material deviation).** The dedicated server process was
   terminated by a host/sandbox reset at ≈17:06, not by a clean
   `save-all`/`stop`. This did **not** affect the decisive result: the run had
   already exceeded the 5,000-tick window by ≈3.3× and the 2,000-tick onset by
   ≈8.4× with the target surface essentially unchanged. The interrupted world
   was a disposable copy; `world_b` is untouched.
2. **Per-unit intermediates unavailable.** Raw/applied neighbour pressure,
   fresh vs. historical disturbance energy, and the per-unit selected
   branch/action were not exposed by the harness for this build and were not
   added (no source modification during the experiment). Only persisted
   local-unit fields and process-session counters were available.
3. **Capture provenance of the two final censuses.** The "final" target and
   control census files were produced by the live run near its end
   (gt 1,002,300 / 1,003,488). They are internally consistent with the final
   diagnostic (`gt 1,001,312`) and the persisted transaction. All evidence is
   retained verbatim.
4. **Resource constraint.** Disk was at 100% throughout; the run's telemetry
   reached ≈992 MB. No historical evidence was removed to make room, per the
   preservation directive.
5. No acceptance criterion, equation, coefficient, rate or threshold was
   changed. No tuning was performed to force PASS. The observed failure is
   recorded as evidence.

---

## Verdict

**FAIL** — every applicable S3-B acceptance criterion for recovery is not
demonstrated: the degraded target did not begin surface recovery within 2,000
ticks (nor within 5,000, nor within ≈16,700 ticks); coarse dirt was not restored
to grass block at the target; and the required staged ground-before-cover
behaviour is therefore unobservable. The control region and the inherited
surface-treatment items pass.

The implementation (Rules N, M, R) does improve the **local succession state**
(126 FRACTURED → 79 FRACTURED + 47 EARLY_RECOVERY, with the target unit's
`recover` advancing 0.00 → 0.30), but this did not translate into persisted
terrain restoration in the target chunk within the prescribed window.

Stopping here and awaiting owner review. The campaign remains suspended beyond
this single authorized validation. No commit, push, production deployment or
further stage was performed.
