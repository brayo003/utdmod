# PHASE 9.1 — INTEGRATION REPORT (G-01, G-17, G-22)

## 1. Provenance

| Field | Value |
|---|---|
| Date/time | 2026-11-16 → 2026-11-17 |
| Source commit | `6a997755b235f5bd84590bc8d583b8cd8560973e` |
| Candidate JAR | SHA-256 `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` |
| MC / Fabric | MC 1.20.4; Fabric Loader 0.15.10; Fabric API `0.92.1+1.20.4` |

## 2. G-01 — Real third-party Fabric mod integration — **BLOCKED**

**What exists (implementation presence only).** UTD exposes `com/utdmod/api/UTDEnvironmentApi` and a
documented integration route, plus an *example* adapter described in
`docs/release/API_AND_INTEGRATION.md`. `build.gradle` keeps Baritone as `modCompileOnly` with a
reflective factory so the core runtime does not hard-depend on it (no runtime NPE from a missing
optional mod).

**What is NOT demonstrated.** A **real, third-party** mod was not wired to a genuine adapter and no
event was shown to arrive at UTD with the adapter enabled and reverting to baseline when disabled.
The execution prompt is explicit: *"Do not fabricate a third-party integration using a local mock
and call it real."* A local mock/example adapter is therefore **not** counted as closure.

**Why blocked.** No release-compatible third-party mod was selected and licensed/wired into the
disposable server for a controlled enabled/disabled A/B in this environment.

**What would close it.** Install one small, legitimate MC 1.20.4 / Fabric 0.15.x mod; implement a
minimal adapter against its real event API; capture (a) adapter disabled → baseline, (b) adapter
enabled → expected event reaches UTD, (c) dependency/version/config recorded. **Type: environmental
limitation (missing dependency selection), not a code defect.**

## 3. G-17 — Multiplayer concurrency — **BLOCKED**

**Required**: a controlled server with **at least two clients** to test simultaneous movement and
region interactions (server-authoritative state, no duplicate region creation, no conflicting
counters, no cross-player attribution errors, no concurrent persistence corruption, consistent
client-visible state).

**Status**: BLOCKED — no second client environment was available. The headless battery used a single
protocol client (mineflayer). Two-client execution was not attempted and is not reported as a pass.

**Type**: environmental limitation. **What would close it**: run two concurrent clients against the
disposable server and capture the five concurrency checks above.

## 4. G-22 — Baritone invalid-command tab-completer NPE — **DEFERRED (third-party)**

**Assessment.** The reported tab-completer `NullPointerException` originates in the **third-party
Baritone** command/tab-completion path, not in UTD's own command registration. UTD only interops with
Baritone reflectively and does not own its tab-completer. Per the prompt, no unrelated UTD code was
modified to conceal a third-party defect.

**Status**: DEFERRED (third-party). Not reproduced at runtime in this pass.

**What would close it.** Reproduce against a build that includes Baritone, capture the exact
component and stack frames, and confirm attribution; if UTD's reflective bridge is implicated,
narrow the guard there. **Type: external dependency.**

## 5. Integration summary

| Gap | Status | Category |
|---|---|---|
| G-01 real third-party integration | BLOCKED | environmental limitation |
| G-17 multiplayer concurrency | BLOCKED | environmental limitation |
| G-22 Baritone NPE | DEFERRED | external dependency |

No third-party behaviour was asserted from synthetic substitutes, and no core UTD runtime change was
made that would require a test mod to be present.
