# BASELINE_AND_EVIDENCE_INTEGRITY.md
## Post-Live-Validation Forensic Audit

**Audit date**: 2026-12-17  
**Baseline commit**: `316fbffda474d90546cb9016e69de7b84278f557` (defect-correction-baseline)  
**Working tree**: 3 tracked files modified (Decision A/B implementation), 4 untracked directories  
**No commit or push made**

---

## 1. JAR Identity

| Item | SHA-256 | Status |
|------|---------|--------|
| New deployed JAR (`f2ac66c2...`) | `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947` | Verified — matches `live_evidence/deployment/jar_sha256_after_deploy.txt` |
| Preserved old JAR (`c62004a8...`) | `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` | Preserved as `.bak-preserved-c62004a8-20261217` |
| Current `build/libs/` JAR | `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947` | Matches deployed |

**Finding**: the JAR deployed for the live campaign is the Decision A/B implementation (`f2ac66c2...`). The old `c62004a8...` JAR is preserved and unchanged. No protocol hash (`9677fb9d...`) matched either; that hash appears to have been recorded from a different build moment and is not attributable to any file in the current repository.

---

## 2. Live Campaign Shutdown

Evidence from `live_evidence/logs/`:
- `causal_session_cmt-1797473091647.json`: `"interrupted": false`
- `shutdown_stop_response.txt`: `save-all flush` confirmed, `All dimensions are saved` logged
- Server and client JVM processes confirmed stopped  
- World snapshot: `live_evidence/world_snapshot/world_owner_decision_live_20261217.tar.gz`

**Finding**: clean shutdown confirmed. No data loss or truncation.

---

## 3. Evidence File Integrity

All evidence files are present and consistent with the run record:

| Evidence item | Present | Internally consistent |
|--------------|---------|----------------------|
| Harness reports utd-1 through utd-5 | ✅ | ✅ |
| S3-B baseline + post censuses (chunks -1,-1 and -2,-1) | ✅ | ✅ |
| S3-B telemetry extract with stage transitions | ✅ | ✅ |
| S3-B monitor consoles (4 intervals) | ✅ | ✅ |
| S3-C baseline + post censuses | ✅ | ✅ |
| S3-C mutations analysis | ✅ | ✅ |
| S3-C overlap/toggle analysis | ✅ | ✅ |
| S3-G window stdout + post/mutation analysis | ✅ | ✅ |
| Full causal session log | ✅ (cmt-1797473091647) | ✅ |
| Screenshots 01–09 | ✅ | ✅ |
| Server startup and full runtime logs | ✅ | ✅ |
| Unknown block reclassification | ✅ | ✅ |

**Minor discrepancy**: the causal mutations extract uses session ID `cat-1797473091647` in the telemetry extract header but `cmt-1797473091647` in the filesystem path. These refer to the same session; the telemetry extract was generated from the same session file. No data conflict.

---

## 4. World Conditions

From `setup_and_spawn_baseline.txt`:
- Spawn: `[-4.5, 77.0, -6.5]`, biome: `minecraft:forest` (0 blocks away)
- Nearest plains: 71 blocks away; nearest birch forest: 249 blocks away
- **The entire test area is a dense oak forest biome**

This is critical context for the surface-selection investigation: the target chunks (-1,-1), (-2,-1), (-2,-2) are all in an oak forest with full canopy cover. The world seed is `20261205`.

---

## 5. Baritone Runtime Configuration

From `live_evidence/scenarios/client_baritone_fix_notes.txt`:
- Initial state: both `baritone-api-fabric-1.10.4.jar` and `baritone-standalone-fabric-1.10.4.jar` present
- Standalone jar caused duplicate mod-id crash (utd-1 `API_INCOMPATIBLE`)
- Fix: standalone moved to `.bak-duplicate-modid`; `baritone-api-fabric-1.10.4.jar` retained
- utd-2 through utd-5: Baritone API available; pathfinding active but repeatedly unable to complete targets

---

## 6. Production Files Not Modified During Campaign

- No `.java` files in `src/main/` changed during the campaign
- No `utd-mod-config.properties` values changed  
- No campaign worlds from prior runs modified
- No prior audit report overwritten
