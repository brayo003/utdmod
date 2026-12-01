# AWE-7 — Validation Report

**Code revision:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (baseline HEAD; no commit created)
**Date:** 2026-11-19
**Harness:** `runAwe7Validation` → `com.utdmod.ecology.Awe7Evidence`
**Result:** `checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS`

## 1. Roadmap scope and traceability

`demo/slim/uul` §AWE-7 (lines 1041–1062) requires:

> Integrate all preceding systems. Run a no-player experiment using a newly initialized world state.
> The experiment must include: (1) autonomous initialization, (2) environmental process evolution,
> (3) endogenous substrate coupling, (4) spatial interaction, (5) field interpretation,
> (6) actuator evaluation or a controlled actuator integration harness, (7) persistence,
> (8) dormant evolution. The experiment must run without player-generated impulses.

Acceptance: the complete autonomous causal chain is demonstrated numerically, with reproducible
evidence and no dependence on player input.

`demo/slim/skim` §12 S1–S10 supplies the succession experiments already evidenced under AWE-2.5;
§14 places AWE-7 after AWE-6. AWE-7 does not re-scope S1–S10.

## 2. Initial repository state

| Item | Value |
|---|---|
| HEAD | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Branch | `main` |
| Working-tree entries before AWE-7 | `410` |
| Stashes | `2` |
| Minecraft launched | No |
| Live world created/modified | No |

Pre-existing AWE-1..6 work was treated as protected. No reset, clean, stash, revert, checkout,
delete, rename, commit, push or branch change was performed.

## 3. Architecture and implementation

AWE-7 adds one validation harness and one Gradle task. It does not add a simulation mechanism, a
parallel store, a second engine or a new substrate authority. The full design is in
`AWE7_ARCHITECTURE.md`; the file-level change record is in `AWE7_IMPLEMENTATION_REPORT.md`.

## 4. Exact production files changed

**Production source changed: none.** `src/main/java` is untouched.

Additive harness/tooling files:

- `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java` (new);
- `simulation_lab/reference/java/com/utdmod/reference/ReferenceSelfTest.java` (adapter allowlist only);
- `build.gradle` (`runAwe7Validation` task);
- `analysis/AWE1_INITIALIZATION/AWE_PROGRAM_STATUS.md` (status record);
- `analysis/AWE7_*.md`, `analysis/AWE7_VALIDATION/`, `analysis/AWE7_MANIFEST.sha256`.

## 5. Tests added or modified

- New deterministic integrated test: `Awe7Evidence`, run by `./gradlew runAwe7Validation`.
- Existing reference self-test modified only to add `Awe7Evidence.java` to the already-documented
  constructor-bypassed adapter list; it still rejects launch tokens such as `new ServerWorld(`,
  `new MinecraftServer(`, `startServer(` and Fabric loader access.
- No production test was changed. No production behaviour was changed, so no new unit test is
  claimed as production coverage.

## 6. Validation results by acceptance criterion

Evidence file: `analysis/AWE7_VALIDATION/chain.csv`.

| Criterion | Checks | Verdict | Numerical evidence |
|---|---|---|---|
| Integrated experiment exists and runs | setup + run | **PASS** | 9 chunks, 60 simulated seconds |
| 1. Autonomous initialization | 4 | **PASS** | 9/9 initialized; deterministic; finite |
| 2. Environmental process evolution | 3 | **PASS** | 9/9 changed; max initial delta `1.042641e-01`; tick `7200` exactly |
| 3. Endogenous substrate coupling | 4 | **PASS** | one-step Memory gain `8.889835e-05`; Depth gain `4.663691e-06`; production provider installed |
| 4. Spatial interaction | 3 | **PASS** | on/off max environmental delta `2.588955e-02`; litter total `3.338363` |
| 5. Field interpretation | 3 | **PASS** | finite, bounded, deep-history varies across the field |
| 6. Actuator evaluation | 3 PASS + 1 NOT EXERCISED | **PASS** | `evaluations=9 plans=9`; `missing_local_state=0`; block placement **NOT EXERCISED** |
| 7. Persistence | 2 | **PASS** | 9 units round-trip; continuation delta `0.0` |
| 8. Dormant evolution | 5 | **PASS** | bounded to `120 s`/`240` slices; remainder `3600` ticks; `300.0 s` accounted in 3 invocations; active-vs-dormant delta `2.212903e-04` |
| No player impulses | 3 | **PASS** | no impulse/traversal/traffic/player API; pending impulses empty; mining/traversal/storm zero |
| Reproducibility | 1 | **PASS** | repeat-run SHA-256 identical `a0163ec5…e1810f` |
| Bounds and finiteness | 3 | **PASS** | no NaN/infinity; environment in `[0,1]`; substrate non-negative |
| Long-run stability | 1 | **PASS** | 30 simulated dormant minutes remain bounded |
| Performance measured | 2 | **PASS** | see §8 |

### Causal controls

Evidence file: `analysis/AWE7_VALIDATION/causality.csv`.

| Control | Result |
|---|---|
| Endogenous off/on, identical state and one step | Memory `0.1499520 → 0.1500409`; Depth `0.1202285 → 0.1202331` |
| Spatial off/on, identical initialization and 60 s | max environment delta `2.588955e-02` |
| No-player input | pending impulses `0`; mining rate `0`; traversal `0`; storm `false`; state still evolved |

The controls establish that the observed substrate and environmental changes are attributable to the
endogenous and spatial pathways, not to a hidden external driver.

## 7. Regression: AWE-0 through AWE-6

Commands and results:

| Check | Result |
|---|---|
| Full test suite | **PASS** — `1,131` tests, `0` failures, `0` errors, `0` skipped |
| Reference self-test | **PASS** — `16/16` |
| Phase 2 arithmetic | **PASS** — `14/14` |
| Production parity | **PASS** — `28/28`, maxAbs `5.551e-17`, maxRel `3.779e-15` |
| Phase 3 (regions, paths, persistence, actuators, events, experiments) | **PASS** — `1,731` checks, `0` failures |
| AWE-1 initialization harness | **PASS** — `result=PASS` |
| AWE-2 validation | **PASS** — `result=PASS` |
| AWE-2.5 validation | **PASS** — `result=PASS` |
| AWE-3 validation | **FAIL (2 of 37)** — stage-scoped guards only, same as AWE-6 closure; see below |
| AWE-4 validation | **PASS** — `59/59` |
| AWE-5 validation | **PASS** — `90` checks, `0` failures |
| AWE-6 validation | **PASS** — `49` checks: `48` PASS, `1` NOT EXERCISED |

Writing harnesses were rerun in `/tmp/opencode/awe7-regression`, a disposable copy of the current
tree, so historical evidence under `analysis/` was not rewritten.

### AWE-3 stage-scoped guards

Rerun against the current tree, AWE-3 reports `checks=37 failures=2`:

- `C12_awe25_regression.production_sources_unchanged` — `SuccessionProcess.java` changed later under
  AWE-4 (documented at AWE-4 closure), not by AWE-7.
- `C13_persistence.no_new_nbt_keys` — AWE-6 added the documented `tbase` migration marker, so the
  AWE-2.5 exact-key assertion is superseded.

All 35 other AWE-3 checks pass, including every behavioural check. The guards were not weakened or
refreshed. AWE-6's `SUMMARY.txt` still prints `awe7=NOT IMPLEMENTED` because it is a frozen stage
record; that line is not a current status statement.

## 8. Performance and resource bounds

Evidence file: `analysis/AWE7_VALIDATION/performance.csv`. These are headless microbenchmarks, **not**
TPS/MSPT measurements.

| Workload | Iterations | ns/step | ns/chunk-step |
|---|---:|---:|---:|
| Integrated step, 1 chunk | 200 | `2.423e+05` | `2.423e+05` |
| Integrated step, 9 chunks | 200 | `2.195e+06` | `2.438e+05` |
| Persistence NBT construction, 9 units | 500 | `1.798e+05` ns/write | — |

Scaling is approximately linear in chunk count. Persistence serialized size is `3,641` bytes for the
nine-unit stage state (`3,559` bytes for the local-unit list). No unbounded work, allocation loop or
new resource bound was introduced. The existing AWE-6 bounds
(`120 s` catch-up, `0.5 s` slice, `240` slices) are unchanged.

## 9. Persistence and lifecycle

Evidence files: `analysis/AWE7_VALIDATION/persistence.csv`, `chain.csv`.

- All nine local units round-trip through the `RegionPersistentState` schema-2 local-unit contract.
- World key, chunk coordinates, environmental values, succession maturity and both timestamps survive.
- A serialized unit advances exactly like the live unit over 5 simulated minutes (delta `0.0`).
- A 300-second dormant gap is drained in three bounded invocations; processed time sums to exactly
  `300.0 s`; the final timestamp is exact.
- A 30-minute dormant run remains finite and in range.
- No new NBT key or schema change was introduced by AWE-7.

## 10. Manifest verification

`analysis/AWE7_MANIFEST.sha256` lists every AWE-7 report, evidence file and per-file digest, the
harness, the modified self-test, `build.gradle` and the status file. It is verified after the final
status update. Each evidence file also has its own `.sha256` entry in
`analysis/AWE7_VALIDATION/`.

Historical manifests were verified, not refreshed:

| Manifest | Result | Expected additive mismatches |
|---|---|---|
| AWE-2 | `18/22` | status file, `LocalEcologyState.java`, `RegionEcologyManager.java`, `build.gradle` |
| AWE-2.5 | `23/28` | status file, `SuccessionProcess.java` (AWE-4), `LocalEcologyState.java`, `RegionEcologyManager.java`, `build.gradle` |
| AWE-3 | `35/39` | status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java` (AWE-5/AWE-7 adapter allowlist), `build.gradle` |
| AWE-4 | `30/34` | status file, `RegionEcologyManager.java`, `ReferenceSelfTest.java`, `build.gradle` |
| AWE-5 | `30/34` | status file, `RegionEcologyManager.java` (AWE-6), `ReferenceSelfTest.java`, `build.gradle` |
| AWE-6 | `32/33` before AWE-7 status update; `31/33` after | `build.gradle`; then the status file |

No historical evidence file was rewritten to make these results disappear.

## 11. Frozen campaign integrity

Verified in place, read-only:

| Campaign | Result |
|---|---|
| `validation/UTD_ROAD_ECOLOGY_CLOSURE/` | **125/125 OK** |
| `validation/UTD_ROAD_ECOLOGY_RESIDUALS_20261118/` | **18/18 OK** |
| `validation/UTD_ECOLOGICAL_VISUAL_20261117/` | **98/99 OK** — pre-existing mutable `tools/logs/latest.log` mismatch only |

No frozen campaign file was modified.

## 12. Git and working-tree integrity

- HEAD unchanged: `6a997755b235f5bd84590bc8d583b8cd8560973e`.
- Branch unchanged: `main`.
- Stashes unchanged: `2`.
- No commit, push, reset, clean, stash, revert or checkout.
- No unrelated file deleted or renamed.
- Minecraft was not launched and no live world was created or modified.

## 13. Explicit limitations and NOT EXERCISED items

Evidence file: `analysis/AWE7_VALIDATION/limitations.csv`.

| Item | Verdict | Reason |
|---|---|---|
| Fabric `END_SERVER_TICK` dispatch | **NOT EXERCISED** | Requires a running Minecraft server |
| Real `MinecraftServer` / `ServerWorld` | **NOT EXERCISED** | Headless constructor-bypassed adapter only |
| Context sampling from live blocks/biomes | **NOT EXERCISED** | Block/biome registry is not available headlessly |
| Chunk unload/reload | **NOT EXERCISED** | Requires a live server |
| Server restart / world-save continuation | **NOT EXERCISED** | Requires a live server |
| Real block placement / visual regrowth | **NOT EXERCISED** | Actuator decision path evaluated; block registry not initialisable |
| Player-visible behaviour | **NOT EXERCISED** | No client or player |
| Live TPS/MSPT | **NOT EXERCISED** | Microbenchmark is not a runtime measurement |
| AWE-8 scaling gate | **NOT IMPLEMENTED** | Out of AWE-7 scope |

Remaining live procedure: start a disposable Minecraft server with the mod, place no player input,
allow the region tick to run, then verify chunk unload/reload and restart continuation, observe
actuator placement, and measure server tick timing. This was not performed and is not claimed.

## 14. Final verdict

**AWE-7 engineering and headless production-path validation: PASS.**

All eight required chain items are exercised, each has numerical evidence, the no-player condition is
both structurally and numerically checked, the result is reproducible, and the relevant AWE-0..6
regressions pass except the two documented AWE-3 stage-scoped guards. Live Minecraft validation is
**NOT EXERCISED** and is not claimed.
