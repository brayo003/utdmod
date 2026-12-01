# Residual investigation summary — UTD road–ecology

Campaign: `UTD_ROAD_ECOLOGY_RESIDUALS_20261118`
Frozen source campaign: `validation/UTD_ROAD_ECOLOGY_CLOSURE/` (manifest
`37f02b257669cfc52138bb06837721cc54fe53772591f97585ad00a58cba703f`, **unmodified**)
Repo: `/home/lenovo/Git/new_world`, HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`

This campaign investigates the three residuals that the frozen road–ecology closure disclosed
rather than repaired. It is **read-only** with respect to the frozen campaign, the frozen world
and the repository source. No coefficient, threshold, block or save was changed. No gameplay
server was started; the work is a re-analysis of frozen snapshots, the frozen ledger, the frozen
`level.dat`, and the current source constants.

---

## 1. Compact verdicts

| Residual | Original frozen statement | New verdict | What changed |
|---|---|---|---|
| **R1** — `dirt → grass_block` at `(916, 69, -268)` | "unexplained"; disclosed, not claimed | **INCONCLUSIVE** — mechanism identified, intermediate state not captured | The column is exactly the `ResourceRegenerationActuator` probe for chunk `(57,-17)`. Road wear is the only coarse-dirt writer, the actuator the only active grass writer. The chain is deductively consistent, but no snapshot caught the transient coarse. |
| **R2** — one road-stage band column `(884, -268)` | "never received a band write; left unsampled"; `33/34` PASS | **INCONCLUSIVE** — original explanation **FAIL**, corrected census **PASS** | Cursor data shows the cell was sampled. The column is also an actuator probe (`chunk (55,-17)`). The frozen `[0.65,0.80)` band is narrower than the production coarse target (`material ≥ 0.65`). Corrected census: 63/65 coarse, 141/141 path; 7 misses, 5 structurally ineligible (tree-trunk surface), 2 actuator probes. |
| **R3** — regional stage stayed `HEALTHY` | "cannot lift ... inside one step"; regional excursion NOT EXERCISED | **NOT EXERCISED** — arithmetic verified, original wording partly corrected | One step at full stability is mathematically impossible (2.0 cap × 0.4 resistance = 0.8 < 1.0). At stability 0.5 it needs 71.4 blocks per 0.2 s step = 357 blocks/s. But *sustained* mining at 1 block/s for ~68 s (stability 0.5) or ~108 s (stability 1.0) would accumulate; intermittent bursts are erased by recovery. |

No PASS is claimed for any gameplay sequence that was not directly observed.

---

## 2. The unified finding (new)

R1 and R2 are not independent anomalies. **Both residual columns are the fixed
resource-regeneration probe columns of their chunks:**

```
chunk (57,-17) start (912,-272) -> probe (916,-268)   [R1 column]
chunk (55,-17) start (880,-272) -> probe (884,-268)   [R2 column]
```

`ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl`
(`ResourceRegenerationActuator.java:753–769`) scans `y = 60..99` at
`(chunkStartX + 4, chunkStartZ + 4)`, converts the first `COARSE_DIRT` to `GRASS_BLOCK`, and
returns. It has **no road-ownership check**.

`RoadWearModel.compositionFor` (`RoadWearModel.java:217–219`) writes `COARSE_DIRT` as one of the
two durable `ESTABLISHED_ROAD` materials. `TerrainMutationSafety` classifies only `DIRT_PATH` as
`ROAD_SURFACE`; `COARSE_DIRT` is "natural, recoverable ground" (`TerrainMutationSafety.java:84,
104, 127–128`). So the coarse half of a mature road is not road-owned, and the actuator can
revert it at the one column per chunk it probes.

The consequence is a **one-block grass hole at the probe column of any road chunk whose probe
column's composition target is `COARSE_DIRT`**. The hole is invisible to before/after diffs when
the baseline was already grass (R2), and appears as a single "unexplained" net change when the
baseline was dirt (R1).

This is a genuine defect candidate. **It was not repaired here**: the frozen evidence must remain
a record of the original behaviour, and the task was investigation. A repair belongs in a
separate campaign with its own pre-change record, guarded write and regression test.

---

## 3. Engineering vs gameplay

| Domain | Result |
|---|---|
| Engineering (arithmetic, census, code-path elimination) | Reproduced from source constants and frozen data; see `R1/r1_verification.json`, `R2/r2_verification.json`, `R3/r3_verification.json`. |
| Gameplay (live world) | No new gameplay was run. R1/R2 rely on frozen gameplay snapshots; R3 relies on frozen gameplay samples. No new PASS is claimed. |

---

## 4. What is still open

1. **Direct intermediate evidence** for R1/R2: a per-write or per-tick log at the probe columns
   would turn the inferred chain into an observed one. The frozen campaign has no such log.
2. **The ownership repair**: decide whether a road-owned `COARSE_DIRT` should be classified as a
   road surface (and therefore never restored), or whether the actuator should consult the road
   stage. Either way, add a regression test.
3. **A staged regional excursion** for R3: a continuous, uninterrupted mining burst of the
   required duration, sampling the regional line *during* the burst, in an isolated world.
4. **Cross-run flower baseline** (from the separate visual campaign) remains unexplained; it is
   out of scope for this residual campaign and is not touched here.

---

## 5. Integrity

* The frozen campaign was read only. Its manifest hash is unchanged:
  `37f02b257669cfc52138bb06837721cc54fe53772591f97585ad00a58cba703f`.
* No file under `validation/UTD_ROAD_ECOLOGY_CLOSURE/` was created, modified or deleted by this
  campaign.
* No repository source was modified by this campaign. The only expected source edits in the
  working tree are from the earlier visual campaign
  (`RegionEcologyManager.java`, `VisualPattern.java`, `RegionEcologyVisualWiringTest.java`).
* `EVIDENCE_MANIFEST.sha256` covers every file in this directory except itself; `sha256sum -c`
  verifies it.

---

## 6. File map

| File | Content |
|---|---|
| `PREFLIGHT.txt`, `logs/PREFLIGHT.txt` | pre-change record and scope |
| `R1/R1_ANALYSIS.md` | full R1 analysis and verdict |
| `R1/r1_verification.json` | machine-readable R1 evidence |
| `R2/R2_ANALYSIS.md` | full R2 analysis, corrected D4 census, verdict |
| `R2/r2_verification.json` | machine-readable R2 evidence |
| `R3/R3_ANALYSIS.md` | full R3 arithmetic, sustained model, verdict |
| `R3/r3_verification.json` | machine-readable R3 evidence |
| `tools/verify_residuals.py` | reproduces every number from frozen inputs + source |
| `tools/analyze_campaign.py`, `measure.py`, `anvil.py`, `site_scan.py`, `nbtread.py` | read-only readers copied from the frozen campaign |
| `logs/VERIFICATION_RUN.txt` | command, input hashes, tool hashes, output, emitted-evidence hashes |
| `EVIDENCE_INDEX.md` | per-file index |
| `EVIDENCE_MANIFEST.sha256` | SHA-256 of every other file |
