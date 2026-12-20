# FINAL_OWNER_DECISION_AND_IMPLEMENTATION_VERDICT

**Date:** 2026-12-17  
**Baseline commit:** `316fbffda474d90546cb9016e69de7b84278f557`  
**Branch:** `defect-correction-baseline`  
**Commit/push made:** none

## 1. Decision outcomes

| Decision | Outcome | Basis |
|---|---|---|
| **A — Timestep semantics** | **Resolved & implemented:** `dt` is physical elapsed seconds (`dtTicks / 20`); `NOMINAL_DT = 0.8` retained only as fallback | Design archive: observed local cadence 15.85 ticks → `Δt ≈ 0.79 s`; design step `0.8 s`; `T = 9` steps at `0.14/s`; recovery onset scale. Old formula was 4× physical time. |
| **B — Recovery-latency predicate** | **Resolved & implemented:** inert predicate/constants retired; `q(H)` remains sole recovery gate | Design archive CP-8 / implementation plan / final design decisions explicitly recommend retiring the never-wired predicate; no contrary requirement; runtime behavior unchanged. |
| **C — Low-rate acceptance** | **Resolved (criteria established):** under corrected physical timestep the low-rate blind spot disappears and behaviour matches design accumulation; explicit four-regime acceptance criteria and tests documented; no coefficient change | Post-A simulator + automated tests; design periodic-accumulation rationale. |
| **D — Terrain actuator arbitration** | **OWNER APPROVAL REQUIRED — not implemented:** recommended D1 durable-wear claim policy documented (road wear > ecology restoration while `durableWear` claim holds), awaiting selection/threshold approval | Confirmed live S3-G ping-pong, but existing `TerrainMutationSafety` contract explicitly lets both systems reclaim `DIRT`/`COARSE_DIRT`; no design-archive arbitration policy. |

## 2. Changes actually implemented

Tracked production change:
- `src/main/java/com/utdmod/ecology/SuccessionModel.java`
  - Decision A: `TICKS_PER_SECOND = 20.0`; `dt = dtTicks / TICKS_PER_SECOND` for positive gaps;
    fallback `NOMINAL_DT`; comments updated.
  - Decision B: removed dead latency constants/methods and stale rationale comment.

Tracked test changes:
- `src/test/java/com/utdmod/ecology/SuccessionModelTest.java` — updated to physical-time semantics;
  no tests removed or weakened.
- `src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java` — javadoc only.
- `src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java` — new (5 tests).

New analysis/simulation deliverables:
- `analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/` (this report set and copied/updated
  simulation package with deterministic results).

## 3. Changes deliberately NOT implemented

- Decision D durable-wear arbitration (no priority rule, no ledger threading) — awaits owner.
- Any coefficient/threshold/weight/cap recalibration.
- Any DisturbanceBus, substrate, weather, scheduler or disturbance-weight change.
- Any live deployment, runtime JAR replacement, campaign-world mutation, or campaign status update.
- Minor unreachable-branch cleanup in `SuccessionModel.update` (unrelated scope).

## 4. Automated tests passed (fresh)

- Full suite: **1,664 tests, 0 failures, 0 errors, 0 skipped** (201 XML files),
  `2026-12-17T01:53:27Z`–`01:54:14Z`, forced with `--rerun-tasks`.
- Succession model: 23/23 pass; new decision-closure tests: 5/5 pass; state/NBT: 13/13 pass;
  disturbance-tick persistence: 3/3 pass.
- Independent recurrence comparison: **34,792 update calls, 0 failures**, bit-exact; coverage
  `RECOVER=2144`, `DEGRADE=16738`, `HOLD=15906`, `MATURE=3`, `NULL_STATE=1`.
- Structured transitions, hysteresis, clamping/non-finite, NBT round-trip, timestep edge,
  fuzz/backward-tick, low-rate reproduction, recovery and existing road-protection tests all pass.

## 5. Build and JAR

- Build result: **BUILD SUCCESSFUL**.
- `build/libs/utdmod-1.4.0-road-ecology.jar`
  - SHA-256 `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`
  - Provenance: commit `316fbff...`, dirty=true (uncommitted implementation), source files=414.
- Preserved deployed runtime copies remain unchanged at
  `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605`.

## 6. Live validation

**NOT PERFORMED.** `LIVE_VALIDATION_REPORT.md` is intentionally omitted.

Reasons (per the authoritative root `gameplay_protocol.md` read in full, including §10 dedicated
server, §11 resume and §12 spawn baseline):

1. Live execution requires deploying the exact tested artifact into the Minecraft runtime
   (`runtime/server/mods` and `runtime/client_utd/mods`) and following the dedicated-server +
   repo-local client flow with RCON, X11 window focus, screenshots, fresh-world/spawn preparation
   and a new campaign record. The protocol's recorded verified build hash
   (`9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f`) differs from both the
   preserved baseline (`c62004a8...`) and the new artifact (`f2ac66c2...`).
2. This task did not authorize replacing preserved runtime JAR copies or mutating/creating live
   worlds outside an established approved live campaign record, and the headless session cannot
   satisfy the protocol's visual/X11/window verification and interactive evidence requirements.
3. Per the task instruction, live validation was not improvised and historical PASS statuses were
   not transferred to the new build.

All non-live validation listed in §4 was executed fresh. Live status for the new build remains
**NOT TESTED**; historical campaign statuses remain unchanged (including S3-G FAIL).

## 7. Remaining defects / risks / open items

1. **Decision D (open owner decision):** `DIRT`/`COARSE_DIRT` road-vs-ecology toggling remains
   unmitigated until the owner approves an arbitration policy (see
   `DECISION_D_ACTUATOR_ARBITRATION_POLICY.md`). S3-G remains FAIL.
2. **Live validation of the new build required before claiming gameplay acceptance:** succession
   cadence, low-rate behaviour, persistence across restart and actuator interaction must be
   re-verified live with the exact deployed artifact per protocol.
3. **Calibration:** rates/thresholds remain documented as provisional; Decision A restored the
   design time base but no recalibration was authorized. If live evidence later shows mismatch,
   that is a separate owner-approved change.
4. **Minor unreachable branch** in `SuccessionModel.update` remains; no behavioral impact,
   confirmed unreachable.
5. **Non-finite/negative disturbance semantics** remain as previously documented; unchanged and
   out of scope.
6. **CP-8 formal sign-off:** retirement follows the design archive's explicit recommendation and
   preserves behavior (dead code removal); if the owner wants formal ratification, it can be
   recorded without code impact.

## 8. Git / working-tree final state

```
 M src/main/java/com/utdmod/ecology/SuccessionModel.java
 M src/test/java/com/utdmod/ecology/LocalEcologyStateDisturbanceTickTest.java
 M src/test/java/com/utdmod/ecology/SuccessionModelTest.java
?? src/test/java/com/utdmod/ecology/DecisionClosureSuccessionTest.java
?? analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/
?? analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/
?? analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/
```

- No commit or push was made.
- Original forensic/cross-audit reports and campaign evidence were not modified.
- Deployed runtime JAR copies and campaign worlds were not touched.
