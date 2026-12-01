# PHASE 9.1 — EXECUTION SUMMARY

**Final verdict: CONDITIONAL**

Phase 9.1 is a **release-closure pass** on top of the Phase 9 baseline. No theoretical coefficient,
threshold, equation or established gameplay mechanic was changed. The pass (a) corrected the four
client/resource and crash-safety defects identified by the Phase 9 audit, (b) added the two
performance instrumentation facilities required to measure the historical tail, (c) rewrote the
release documentation set, and (d) ran the live headless validation battery that Phase 9 could not.

## 1. Provenance

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 (Africa/Nairobi) |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` (`main`) |
| Source-tree state | Dirty working tree; 10 pre-existing staged changes preserved (9 × `R100` archive moves, 1 deletion) |
| Candidate JAR | `build/libs/utdmod-1.3.1-phase9.1.jar` — SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| Sources JAR | `build/libs/utdmod-1.3.1-phase9.1-sources.jar` — SHA-256 `a3b131795e47082048b871648387e9dabb17e2c92d62aa1c6d110e4c704cc170` |
| Phase 9 baseline JAR | `build/libs/utdmod-1.3.jar` — SHA-256 `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a` (preserved) |
| Minecraft / Fabric | MC 1.20.4; Fabric Loader 0.15.10 (runtime 0.18.1); Fabric API compile `0.92.1+1.20.4`, server runtime `fabric-api-0.97.2+1.20.4.jar` |
| Java | Java 17 (`/usr/lib/jvm/java-17-openjdk-amd64`) |
| Reference world | `/tmp/utd91/server/world` (disposable headless server, RCON :25575) |

## 2. What changed (implementation, verified in source)

1. **`sounds.json`** — removed the invalid top-level `_comment` key that vanilla interpreted as a
   sound-event object and rejected (`Invalid sounds.json`), which had been disabling custom sounds.
2. **`tension_stabilizer` assets** — added `models/item/tension_stabilizer.json` and
   `textures/item/tension_stabilizer.png`.
3. **Atomic persistence** — `RegionPersistentState.save(File)` writes a temp file, forces it, and
   atomically moves it over `utd_region_state.dat` (non-atomic fallback retained).
4. **Future-schema downgrade safety** — a newer-schema file keeps its higher schema marker on
   re-emit so quarantined records are never silently reinterpreted by an older build.
5. **`TickTimeProfiler` (G-09)** — 60 s `[UTD-PERF] mspt …` distribution + `/utdserver perf`.
6. **`InvocationProfiler` (G-08)** — per-invocation distributions for `actuate`/`ore`/`crop`/`surface`.
7. **Formed-region HUD** — default HUD shows `Region <id> <STATE> <n> chunks age <n>`; the detailed
   research overlay is behind `H`.
8. **Mixin cleanup (G-20)** — six never-registered mixins removed; `SpawnHelperMixin` remains the
   only registered mixin.
9. **Release documentation** — `docs/release/*` set, rewritten `START_HERE.md`, archived debug text.

## 3. What was experimentally demonstrated (live headless)

| Gap | Result | Headline evidence |
|---|---|---|
| G-02 | PASS | `total=8` before → `total=8` after restart; two Overworld regions (identity 1 @8 chunks, identity 12 @5 chunks) restored |
| G-03 | PASS | runtime merge 3→2 (`{5,1,6}`→`{6,1}`); genuine re-split on reload (6 → 6+10) |
| G-04 | NOT TESTED (impl. present) | natural-terrain traversal exposure recorded; path _formation_ not produced headlessly |
| G-08 | PASS (tail disclosed) | idle/active per-invocation distributions; residual single-invocation max 612.84 ms |
| G-09 | PASS | idle MSPT max 1421.53 ms (startup spike) vs active max 64.06 ms; tps 20.000 |
| G-10 | NOT TESTED (impl. present) | crop probe ran; intended crop eligibility not met (`eligible=false`) |
| G-12 | PASS | 420 s soak; heap 5 MB→932 MB peak→≈500 MB settled |
| G-13 | PASS | walk-only vs sprint-only corridor exposure; control 0.000 |
| G-14 | PASS | two adjacent corridors independent; control chunk 0.000 |
| G-15 | PASS | schema 999 quarantine+preserve; schema 0→v1 |
| G-16 | PASS | SIGKILL mid-save left complete valid NBT, no truncation |
| G-23 | PASS | 43 timed RSS samples (min 1765228 kB, max 1916304 kB) |
| G-25 | PASS | Nether identity 14 + End identity 13 persisted across restart |

G-11, G-18 (graphical), G-19 (human input), G-17 (two-client), G-01 (third-party) were **not**
substituted with synthetic equivalents and are reported as NOT TESTED / BLOCKED.

## 4. Automated verification

- Full headless test suite: **725 tests across 104 classes, 0 failures, 0 errors** (Phase 9 baseline
  was 723/104; the +2 are the new persistence regression tests — atomic save, future-schema preservation).
- Gates: `verifyReference` 16/16 · `verifyPhase2Arithmetic` 14/14 · `verifyProductionParity`
  28/28 fixtures `status=PASS`, `CONTRACT OK entries=30 manifestSha256=d8c69645…` ·
  `verifyPhase3` `failures=0` (REGION 13/441, PATH 16/631, PERSISTENCE 12/98, ACTUATOR 4/71,
  EVENT 10/311, EXPERIMENT-FRAMEWORK 14/179; `readiness={READY=14}`). `BUILD SUCCESSFUL`.

## 5. Performance summary

- **G-09 idle** `count=2980 mean=9.932 median=7.450 p90=16.757 p95=21.372 p99=49.121 max=1421.532 tps=20.000 overrun50=28 warning100=4`.
- **G-09 active** `count=1214 mean=8.005 median=6.596 p90=15.057 p95=19.291 p99=27.512 max=64.058 overrun50=1 warning100=0`.
- **G-08 idle** actuate `count=5960 mean=200.030 max=31947.304 µs`; crop `mean=69.718 max=5269.058 µs`.
- **G-08 active** actuate `count=2818 mean=162.031 max=6051.319 µs`.
- **G-10 crop probe** actuate `max_us=612841.925`; crop `max_us=612391.608` — the residual tail.
- **G-12/G-23** soak 420 s, RSS 43 samples min 1765228 / max 1916304 kB, 65 GC pauses totalling
  4318.85 ms (max 506.01 ms).

Full distributions and the measurement-limitation discussion are in
`PHASE9_1_PERFORMANCE_REPORT.md`.

## 6. Why the verdict is CONDITIONAL (not PASS)

The remaining unresolved items are genuine and not downgraded:

- **G-01** third-party integration was not executed (BLOCKED — no wired release-compatible mod).
- **G-11/G-18** graphical HUD validation not performed (NOT TESTED — client not launched).
- **G-19** human hand-input playtest impossible in this environment (BLOCKED).
- **G-17** two-client multiplayer not executed (BLOCKED).
- **G-04** natural-terrain **path formation** not produced headlessly (only exposure demonstrated).
- **G-05/G-06** fixed in source but graphical resource/item validation outstanding.
- **G-10** intended crop-regeneration workload not reached.
- **G-21/G-22** preserved as UNKNOWN / third-party (DEFERRED).

Per §17 of the execution prompt, `PASS` requires *all* release-critical requirements implemented
**and** validated. That condition is not met, so the honest verdict is **CONDITIONAL**.

## 7. Evidence directory

```
simulation_lab/reference/phase9_1_release_closure/
  PHASE9_1_EXECUTION_SUMMARY.md      ← this file
  PHASE9_1_GAP_CLOSURE_MATRIX.md
  PHASE9_1_IMPLEMENTATION_CHANGES.md
  PHASE9_1_TEST_RESULTS.md
  PHASE9_1_LIVE_VALIDATION.md
  PHASE9_1_PERFORMANCE_REPORT.md
  PHASE9_1_PERSISTENCE_AND_RECOVERY.md
  PHASE9_1_INTEGRATION_REPORT.md
  PHASE9_1_DOCUMENTATION_REVIEW.md
  PHASE9_1_REMAINING_GAPS.md
  SUMMARY.json
  EVIDENCE_INDEX.md
  ARTIFACT_MANIFEST.json
  raw_logs/  timing/  screenshots/  hashes/
```
