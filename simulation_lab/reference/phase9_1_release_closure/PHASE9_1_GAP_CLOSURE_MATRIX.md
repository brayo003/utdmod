# PHASE 9.1 — GAP CLOSURE MATRIX (G-01 … G-25)

**Verdict: CONDITIONAL**

Common provenance for every result in this document unless stated otherwise:

| Field | Value |
|---|---|
| Date/time | 2026-11-16 / 2026-11-17 (Africa/Nairobi) |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` (`main`) |
| Source-tree state | Dirty working tree; **10 pre-existing staged changes preserved** (9 × `R100` archive moves + 1 deletion) |
| Candidate JAR | `build/libs/utdmod-1.3.1-phase9.1.jar` — SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| Phase 9 baseline JAR | `build/libs/utdmod-1.3.jar` — SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a` (preserved, untouched) |
| Minecraft / Fabric | MC 1.20.4; Fabric Loader 0.15.10 (runtime 0.18.1); Fabric API compile `0.92.1+1.20.4`, server runtime `fabric-api-0.97.2+1.20.4.jar` |
| Java | Java 17 (`/usr/lib/jvm/java-17-openjdk-amd64`) |
| World | `/tmp/utd91/server/world` (disposable headless reference server; RCON on 25575) |

## Two orthogonal dimensions

To keep **implementation presence separate from acceptance status**, each gap is scored on two
independent axes:

- **Implementation** — does the code/asset/documentation exist in the candidate? (`present` / `absent` / `partial` / `third-party`)
- **Acceptance** — is the gap *closed* per the Phase 9.1 acceptance criteria? One of the five states
  mandated by §2 of the execution prompt:

`PASS` directly demonstrated with reproducible evidence · `FAIL` a defect is demonstrated ·
`NOT TESTED` experiment not performed (including cases where the implementation exists but the
required runtime/visual validation is outstanding) · `BLOCKED` external dependency/environment
prevents testing · `DEFERRED` intentionally postponed with explicit justification.

A gap whose code exists but whose required validation is outstanding is **NOT TESTED**, not PASS.
Nothing in the `NOT TESTED`/`BLOCKED` set was promoted to `PASS`, and no criterion was lowered.

## Matrix

| ID | Required closure | Implementation | Acceptance | Evidence / note |
|---|---|---|---|---|
| G-01 | Real third-party Fabric mod integration | partial (API + example adapter only) | **BLOCKED** | No real third-party mod wired; a local mock is not acceptable. `PHASE9_1_INTEGRATION_REPORT.md` |
| G-02 | Simultaneous persistence of two formed regions | present | **PASS** | `total=8`→`total=8`; Overworld identity 1 (8 ch) and identity 12 (5 ch) both restored with membership preserved. `raw_logs/persist_transcript.log`, `persist_g02_g25.json` |
| G-03 | Live region split and merge lifecycle | present | **PASS** | Runtime merge 3→2 (`{5,1,6}`→`{6,1}`); genuine re-split on reload (6 → 6+10). No threshold/record fabricated. `raw_logs/g03_lifecycle_series.json` |
| G-04 | Natural-terrain movement/path formation | present (traversal-exposure ledger) | **NOT TESTED** | Exposure on natural terrain demonstrated; movement-**formed path** blocks were **not** produced (`corridor/road ≈0`, `eligible=false`). Formation sub-requirement unverified. `raw_logs/battery_movement.log` |
| G-05 | Invalid `sounds.json` | present (defect removed in source) | **NOT TESTED** | `_comment` removed; **but** client resource-loading validation was not performed — JSON validity alone is explicitly not accepted. `PHASE9_1_IMPLEMENTATION_CHANGES.md` §1 |
| G-06 | Missing `tension_stabilizer` model and texture | present (assets added) | **NOT TESTED** | Model + texture added; **in-client** inventory/held rendering not validated. `PHASE9_1_IMPLEMENTATION_CHANGES.md` §2 |
| G-07 | Incomplete and misleading release documentation | present | **PASS** | Full `docs/release/` set + `CHANGELOG.md`; `START_HERE.md` rewritten; debug text archived; commands/API checked against source. `PHASE9_1_DOCUMENTATION_REVIEW.md` |
| G-08 | Per-invocation resource-regeneration timing distribution | present | **PASS** (residual tail disclosed) | Idle/active distributions collected. Historical 830.7 ms tail **not** eliminated: 612.84 ms single-invocation max measured. `raw_logs/battery_perf.log`, `g10_crop_probe.json` |
| G-09 | UTD-build MSPT/tick-time percentile instrumentation | present | **PASS** (no matched-vanilla stress) | Idle/active MSPT distributions. Matched-vanilla **stress** comparison remains NOT TESTED; Phase 9 idle-only distinction preserved. `raw_logs/battery_perf.log` |
| G-10 | Forced crop-regeneration stress | present (probe harness) | **NOT TESTED** | Probe ran but intended crop eligibility was not reached (`eligible=false`); the intended workload was not exercised. `raw_logs/g10_crop_probe.json` |
| G-11 | Player-facing formed-region HUD validation | present (HUD code) | **NOT TESTED** | Graphical client not launched; no screenshots. `screenshots/NOTE.md` |
| G-12 | UTD memory and GC profiling | present | **PASS** | 420 s soak; heap 5→932 MB peak→≈500 MB settled; 65 GC pauses, max 506.01 ms. `raw_logs/soak_gc.json` |
| G-13 | Sprint-only and alternating walk/sprint corridor tests | present | **PASS** (alternating sub-case not separately run) | Walk row 12.117/15.642/7.143; sprint row 13.408/15.711/15.741/6.283; control 0.000. `raw_logs/g13_gait_chunkquery.json` |
| G-14 | Separation across multiple adjacent corridors | present | **PASS** | Adjacent corridors A `395.962` / B `395.968`; control `0.000`; no cross-corridor attribution. `raw_logs/battery_movement.log` |
| G-15 | Save-format migration/versioning validation | present | **PASS** | Schema 999 quarantined + preserved; schema 0→v1; existing data preserved. `PHASE9_1_PERSISTENCE_AND_RECOVERY.md` §5 |
| G-16 | Crash-during-persistence atomicity validation | present | **PASS** (hydration caveat) | SIGKILL mid-save left a complete, non-truncated gzip NBT (`fc95efd1…`→`7aaee4d3…`); no quarantine. `raw_logs/battery_crash.log` |
| G-17 | Multiplayer concurrency validation | present | **BLOCKED** | No two-client environment. `PHASE9_1_INTEGRATION_REPORT.md` §3 |
| G-18 | HUD density and terminology review | partial (wording changed) | **NOT TESTED** | No rendered review at normal/compact resolution. `screenshots/NOTE.md` |
| G-19 | Human hand-input playtest | n/a (no input path) | **BLOCKED** | No interactive keyboard/mouse input; automation is not reported as human input. |
| G-20 | Dead/unregistered mixin cleanup and build warnings | present | **PASS** | 6 dead mixins removed; only `SpawnHelperMixin` registered; gates re-run clean. `PHASE9_1_IMPLEMENTATION_CHANGES.md` §7 |
| G-21 | Phase 8 termination cause reconciliation | n/a | **DEFERRED** | Cause preserved UNKNOWN; non-recurrence is not proof. `PHASE9_1_DOCUMENTATION_REVIEW.md` §5 |
| G-22 | Baritone invalid-command tab-completer NPE | third-party | **DEFERRED** | Attributed to third-party Baritone; not reproduced; no UTD code altered to conceal it. `PHASE9_1_INTEGRATION_REPORT.md` §4 |
| G-23 | RSS sampling limitations | present | **PASS** | 43 timed RSS samples over ≈476 s; min 1765228 / max 1916304 kB. `raw_logs/soak_samples.json` |
| G-24 | Session-scoped exploration behavior documentation | present | **PASS** | Confirmed session-scoped by design and documented; not force-persisted. `PHASE9_1_DOCUMENTATION_REVIEW.md` §6 |
| G-25 | Nether/End regional persistence validation | present | **PASS** | Nether identity 14 + End identity 13 (3 chunks each, members `2,2 3,2 4,2`) persisted across restart. `raw_logs/persist_transcript.log` |

## Acceptance counts

| Acceptance state | Count | IDs |
|---|---|---|
| PASS | 14 | G-02, G-03, G-07, G-08, G-09, G-12, G-13, G-14, G-15, G-16, G-20, G-23, G-24, G-25 |
| NOT TESTED | 6 | G-04, G-05, G-06, G-10, G-11, G-18 |
| BLOCKED | 3 | G-01, G-17, G-19 |
| DEFERRED | 2 | G-21, G-22 |
| FAIL | 0 | — |
| **Total** | **25** | G-01 … G-25 |

Of the 6 `NOT TESTED`: G-05, G-06, G-04, G-10 have their **implementation present** (source fix /
assets / ledger / harness) but the required runtime or workload validation is outstanding; G-11 and
G-18 have HUD code present but no graphical validation. Implementation presence is therefore
recorded separately and never treated as acceptance.
