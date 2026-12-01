# Phase 9 — Final Report

**Release verdict:** **CONDITIONAL**
**Artifact:** `utdmod-1.3.jar` (2,599,147 bytes), SHA-256
`afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**Platform:** Minecraft 1.20.4, Fabric Loader 0.18.1, Fabric API 0.92.1+1.20.4, Java 17
**Phase window:** 2026-11-16 (Stage 1 through Stage 7)
**HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged; no commit, stage or push)

The release is conditional because seven blocking gaps remain: real third-party integration,
two-region concurrent persistence, live region split/merge, natural-terrain path formation, two
separate client resource defects, and the release-facing documentation set. The core mechanics worked in headless,
live-server, graphical-client and vanilla-comparison testing. Nothing below converts an untested
item into a pass.

---

## 1. Executive summary

Phase 9 set out to finish release hardening on top of the Phase 8 baseline, which had one failed
gate (regional durability), one untested gate (graphical client), and a movement path model that
could not reach its own thresholds.

**Closed in Phase 9**

- Replaced the per-tick movement-impulse path mechanism with a persisted **traversal-exposure
  ledger** measured in block distance. One chunk pass = 15.918, two passes = 31.765, threshold
  31.0. Live and graphical dirt paths confirmed.
- Implemented durable **regional persistence** (`world/data/utd_region_state.dat`) for identity,
  age, maturity and counters; stop/restart and chunk unload/reload verified live.
- Fixed **forestry attribution**: one four-log tree = one `mature_tree` + three `felled_log`
  (before the fix it counted four trees). Verified live and in the graphical client.
- Implemented **fire/placement counters** with next-tick confirmation, **first-entry exploration**,
  and teleport suppression.
- Added a public read API (`UTDEnvironmentApi`), an example companion adapter, and three operator
  commands (`utdserver walk|regions|chunkinfo`).
- Measured integration cost, ran a 35.5-minute UTD soak, and a matched 30-minute vanilla baseline.
- Validated the release JAR in a real graphical Fabric client with 58 mods, driven by Baritone,
  with the user observing.

**Not closed**

- Real third-party mod integration (offline; deferred).
- Two simultaneous regions persisted live; true live split/merge.
- Natural-terrain path formation.
- Post-fix per-invocation resource-regeneration distribution; UTD MSPT percentiles.
- Client `sounds.json` invalid and missing `tension_stabilizer` model.
- Install/command/API docs, index refresh, changelog, stale `START_HERE.md`.
- No human hand-input playtest (Baritone input was the agreed method).

## 2. What was delivered

| Area | Main source |
|---|---|
| Traversal ledger and teleport/discontinuity handling | `tension/ChunkTensionData.java`, `core/TensionServerTick.java` |
| Path gate and actuator wiring | `field/GrassWearActuator.java` |
| Forestry labels, dedup, counter producers | `event/TensionEvents.java` |
| Durable region state | `core/RegionPersistentState.java`, `core/RegionManager.java` |
| Exploration and research wiring | `research/ResearchPerturbationBridge.java`, `research/PerturbationType.java`, `research/AspectContributionTable.java` |
| Interpretation exposure for exploration/movement state | `interpretation/ChunkInterpretation.java`, `interpretation/InterpretationService.java` |
| Public API and example adapter | `api/UTDEnvironmentApi.java`, `api/example/CompanionCropGrowthAdapter.java` |
| Operator commands | `command/ServerConsoleTestCommands.java` |
| Tests added/updated | `TraversalLedgerTest`, `TraversalWearDirectionTest`, `PathGateTelemetryTest`, `RegionPersistentStateTest`, `MovementDiscontinuityTest`, `UTDEnvironmentApiTest`, `CompanionCropGrowthAdapterTest` |

No new third-party runtime dependency was added. No CLASS D ecology or experimental world
mutation was activated.

## 3. Verification pyramid

| Layer | Result |
|---|---|
| Headless unit/integration suite | **723 tests, 104 classes, 0 failures, 0 errors, 0 skipped** |
| Reference contract gate | **16/16 units**, 631 PATH checks, 0 failures |
| Production parity gate | **28/28 manifest**, SHA `33074a60ac7ba7670e0fde46651ea076bf5657f6ddc8b1f87a5a2dc4a63bd32f` |
| Phase 2 arithmetic gate | **14/14** |
| Phase 3 gate | 6 groups, **failures=0** |
| Live Fabric server | Movement, persistence, forestry, counters, exploration, restart |
| Real graphical client | Path and forestry consequences visible; HUD renders |
| Vanilla comparison | 30-minute matched idle baseline; 19.991 TPS, 0 warnings |

## 4. Release-critical gate matrix

| # | Gate | Verdict | Report |
|---:|---|---|---|
| 1 | Traversal model implemented and headlessly tested | PASS | 4 |
| 2 | Live repeated-route dirt path | PASS | 5, 17, 18 |
| 3 | Single-pass negative control | PASS | 5 |
| 4 | Regional identity/age/history survives restart | PASS | 8, 17 |
| 5 | Two simultaneous regions persisted live | **NOT TESTED** | 8, 22 |
| 6 | Live region split and merge | **NOT TESTED** | 8, 22 |
| 7 | Forestry one-tree attribution | PASS | 9, 18 |
| 8 | Fire and placement counters | PASS | 10 |
| 9 | Exploration first-entry and teleport suppression | PASS | 10 |
| 10 | Hysteresis value assessment | COMPLETE (no unvalidated bistability added) | 11 |
| 11 | Resource-regeneration cause identified and fix safe | PASS; post-fix distribution NOT TESTED | 12 |
| 12 | Performance at idle and under load | PASS aggregate; MSPT NOT TESTED | 13, 14 |
| 13 | Mixin compatibility | PASS (only `SpawnHelperMixin` active) | 15 |
| 14 | Phase 8 termination classified; Phase 9 clean shutdowns | PASS; historical cause UNRESOLVED | 16 |
| 15 | Server-side gameplay loop | PASS | 17 |
| 16 | Graphical client consequences | PASS with 2 resource defects; formed-region/natural-terrain NOT TESTED | 18 |
| 17 | Public API usable | PASS with documented limits | 19 |
| 18 | Real third-party mod integration | **BLOCKED / DEFERRED** | 20 |
| 19 | Documentation and release review | **FAIL** | 21 |
| 20 | Vanilla idle comparison | PASS; matched stress comparison NOT TESTED | 14 |

A machine-readable roll-up is in `SUMMARY.json`.

## 5. Release decision

**CONDITIONAL.** The mechanics that were tested are coherent, reproducible and supported by
independent block/state checks. The build is suitable for controlled testing and internal
evaluation. It is not suitable for an unconditional public release because:

1. **Interoperability is unproven with a real third-party mod** (G-01). An API and example
   adapter are delivered, but no external mod was run against them.
2. **The regional-durability claim is only single-region** (G-02, G-03). Concurrent regions and
   topology changes were not staged live.
3. **Path formation is only proven on flat test terrain** (G-04).
4. **The graphical client rejects all custom UTD sounds and shows the missing-model placeholder
   for `tension_stabilizer`** (G-05, G-06).
5. **The documentation does not let a new operator install, configure or discover the commands**
   (G-07).

To flip the verdict to PASS: close G-01 through G-07, rebuild, re-run the headless suite and gates,
record the new JAR hash, and re-run the live and graphical checks against that hash. G-08 through
G-17 can remain as disclosed limitations if the release notes state them.

## 6. Evidence integrity

- All measured values in the 23 reports are separated from interpretation.
- Live conclusions were checked against world blocks or persisted region state, not only logs.
- The graphical gate used the real client; the automation method (Baritone input) is disclosed.
- Historical Phase 1–8 reports were not edited. The Phase 8 evidence directory is untracked in
  Git and was left untouched; reconciliation is in report 2.
- No credentials, RCON password or private operational details appear in the reports.
- The validated server and client JAR hashes match the built artifact.

## 7. Repository state

| Item | Value |
|---|---|
| HEAD before Phase 9 | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| HEAD after Phase 9 | `6a997755b235f5bd84590bc8d583b8cd8560973e` (unchanged) |
| Working tree | dirty, Phase 9 changes uncommitted |
| Porcelain entries | **293** |
| Staging by Phase 9 | none (10 documentation rename/delete entries were already staged in the initial tree and were left untouched) |
| Commit / push / history rewrite | none |
| Historical Phase 1–8 artifacts | unmodified |

The dirty tree includes pre-existing user work that predates Phase 9; Phase 9 preserved it. Source
files touched by Phase 9 are listed in §2 and were last modified 2026-11-15 22:24 – 2026-11-16 04:59 UTC.

## 8. How to reproduce the key checks

```bash
# headless
./gradlew test
./gradlew verifyReference verifyProductionParity verifyPhase2Arithmetic verifyPhase3

# artifact
sha256sum build/libs/utdmod-1.3.jar
# expect afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a

# live server (disposable world)
# walk a corridor twice, then:
utdserver chunkinfo <chunkX> <chunkZ>
# expect exposure >= 31.0, eligible=true, and dirt_path blocks at y=95

# persistence
utdserver regions        # note identity/age/maturity/counters
# stop, restart, re-enter the area, repeat
```

The graphical validation used SKLauncher with the Fabric 1.20.4 profile, the final JAR in
`mods/`, Baritone 1.10.7, and `localhost:25565`. The exact launcher-command correction is in
report 18.

## 9. Final recommendation

Ship **1.3-rc1** for controlled testing with the conditional verdict, the remaining-gaps register,
and the two client resource defects called out in the release notes. Do not label it a stable
public release until G-01 through G-07 are closed. The movement, regional, forestry, counter,
exploration and performance work is sufficiently evidenced for that controlled release; the
unproven items are clearly bounded and have concrete remediation.
