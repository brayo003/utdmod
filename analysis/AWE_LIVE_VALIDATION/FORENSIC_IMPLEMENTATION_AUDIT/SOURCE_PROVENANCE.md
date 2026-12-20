# SOURCE_PROVENANCE.md
## UTD Forensic Implementation Audit — Source Provenance

**Audit date**: 2026-12-16  
**Auditor**: Kiro (implementation-level forensic inspection)

---

## 1. Repository State

| Item | Value |
|------|-------|
| Branch | `defect-correction-baseline` |
| HEAD commit | `316fbffda474d90546cb9016e69de7b84278f557` |
| Commit message | "Add phase14g–phase14i multi-agent simulation directories" |
| Working tree | **Clean** — `nothing to commit, working tree clean` |
| Remote | `git@github.com:brayo003/utdmod.git` (origin) |
| Java source files | 243 under `src/main/java` |
| Test source files | 200 test suites under `src/test/java` |

---

## 2. Build Artifacts

| File | SHA-256 |
|------|---------|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` |
| `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `8c756dcb561eb65146c97e6629cc9460f18417aba4bb27f3de8c00f6b9689d7d` |

Build artifact date: 2026-12-05 06:04.

---

## 3. Deployed Minecraft Installation

`run/mods/` contains **only** `baritone.jar` (SHA-256: `161bbb72...`).

The UTD production JAR (`utdmod-1.4.0-road-ecology.jar`) is **not** deployed in `run/mods/`. It lives in `build/libs/` only. For the mod to run in-game it must be explicitly copied to `run/mods/`.

The campaign evidence in `analysis/AWE_LIVE_VALIDATION/PROVENANCE.md` records two earlier JAR SHA-256 hashes (rerun 1: `ac118d7e...`, rerun 2: `54561...`). These are **different** from the current build artifact. This means the campaign runs used JAR builds that pre-date the current HEAD. The current JAR at HEAD was built on 2026-12-05.

---

## 4. Test Results

**Last recorded run**: UP-TO-DATE cache (Gradle, 2026-12-16)  
**Total tests**: 1,659 — 0 failures, 0 errors, 0 skipped  

Milestone 2 Final Closure Report records 1,597 tests at the time of that report.  
Milestone 3 records 1,631 tests after adding 49 weather tests.  
Current HEAD has 1,659 — 28 more than the Milestone 3 count. These are additional tests added between the milestone and the current commit.

---

## 5. Branch Comparison: `defect-correction-baseline` vs `main`

The external analysis states: "Changed files under src/ = 0". This is **wrong**.

Correct finding from direct inspection:

```
git diff --stat main..defect-correction-baseline -- src/
314 files changed, 51,939 insertions(+), 1,642 deletions(-)
```

`defect-correction-baseline` is **ahead** of `main` by 314 files. All production source, all tests, the entire succession model, the disturbance bus, the weather coordinator corrections, the epoch scheduler — everything described in the milestone reports — exists **only** in `defect-correction-baseline`, not in `main`.

The external analysis was comparing the wrong direction (main against defect-correction-baseline instead of defect-correction-baseline against main) or was viewing the GitHub UI which may show no changes from main's perspective since main doesn't have these files.

---

## 6. Milestone Report Reconciliation

| Milestone report | Claimed test count | Source changes described | Verified in source? |
|-----------------|-------------------|-------------------------|---------------------|
| Milestone 1 (disturbance bus) | Not recorded | DisturbanceBus, RegionPersistentState | ✅ Both present, fully implemented |
| Milestone 2 (succession H-recurrence fix) | 1,597 | SuccessionModel.recover() R_COMPLETE fix | ✅ Fix present (Stage.MATURE_RECOVERY path) |
| Milestone 3 (weather START_RAIN fix) | 1,631 | RegionalWeatherCoordinator testability boundary | ✅ WeatherState/WeatherEventSink/applyDecision present |
| Current HEAD | 1,659 | — | ✅ Builds clean |

All three milestone changes are confirmed in the actual source. The reports accurately describe the production code.

---

## 7. Summary of Provenance Issues

1. **JAR identity gap**: The campaign runs used JAR builds (SHA-256 `ac118d7e...` / `54561...`) that do not match the current build artifact (`c62004a8...`). No single JAR can be verified as "the JAR deployed for all campaign runs."

2. **Branch naming confusion**: The external analysis read the GitHub branch comparison backward. The `defect-correction-baseline` branch contains all 314 changed source files; `main` does not. This is not a documentation issue — it caused the external analysis to claim zero source changes where there are actually 51k+ insertions.

3. **Working tree is clean**: No uncommitted source exists. What is described in the milestone reports is committed and verifiable.

4. **No UTD JAR in `run/mods/`**: For any live Minecraft validation to use the current source, the JAR must be rebuilt and manually copied.
