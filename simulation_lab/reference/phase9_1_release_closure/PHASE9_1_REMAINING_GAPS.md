# PHASE 9.1 — REMAINING GAPS

Every item below is **unresolved** or only **partially** resolved. For each: (1) what remains
unresolved, (2) why, (3) type (code defect / missing test / environmental limitation / intentional
design), (4) the exact evidence that would close it.

Nothing here was promoted to PASS. No acceptance criterion was lowered.

---

## BLOCKED

### G-01 — Real third-party Fabric mod integration
1. **Unresolved**: no real third-party mod was wired to a genuine UTD adapter; enabled/disabled
   event delivery was not demonstrated.
2. **Why**: no release-compatible third-party mod was selected and licensed/wired for a controlled
   A/B in this environment. A local mock/example adapter does **not** satisfy the prompt.
3. **Type**: environmental limitation (missing dependency selection).
4. **Evidence to close**: one small valid MC-1.20.4/Fabric mod + adapter; capture (a) disabled →
   baseline, (b) enabled → expected event reaches UTD, (c) dependency/version/config recorded.

### G-17 — Multiplayer concurrency
1. **Unresolved**: no ≥2-client concurrency test (duplicate-region, counter-conflict, cross-player
   attribution, concurrent-persistence-corruption, client-state-consistency checks).
2. **Why**: no second client environment available.
3. **Type**: environmental limitation.
4. **Evidence to close**: two concurrent clients on the disposable server + the five checks above.

### G-19 — Human hand-input playtest
1. **Unresolved**: no actual keyboard/mouse gameplay (walk/sprint/mine/interact/region feedback).
2. **Why**: the execution environment has no interactive human input.
3. **Type**: environmental limitation. (Automation is explicitly **not** reported as human input.)
4. **Evidence to close**: a record of a human hand-input session, distinguishing human-tested from
   automated behaviours.

---

## NOT TESTED (graphical rendering)

### G-11 — Formed-region HUD validation
1. **Unresolved**: the formed-region HUD was not visually validated (region count/identity, visibility
   on formation, update on state change, post-restart behaviour, absence of stale values).
2. **Why**: a graphical client was not launched in this pass.
3. **Type**: missing test (code present).
4. **Evidence to close**: screenshots + log from a graphical client showing the HUD before/after
   region formation and across a restart.

### G-18 — HUD density and terminology review
1. **Unresolved**: no rendered review at normal and compact resolution.
2. **Why**: same as G-11 (no graphical client).
3. **Type**: missing test.
4. **Evidence to close**: screenshots at two resolutions with the terminology/layout assessment.

---

## NOT TESTED (implementation present; runtime/visual/workload validation outstanding)

### G-04 — Natural-terrain path formation
1. **Unresolved**: traversal **exposure** on natural terrain is demonstrated, but movement-created
   **path/road formation** was not produced headlessly (corridor/road ≈0, `eligible=false`).
2. **Why**: the headless traversal session did not accumulate sufficient eligibility on natural
   terrain within the run; the formation threshold was not otherwise forced (correctly, per spec).
3. **Type**: missing runtime demonstration (no defect observed).
4. **Evidence to close**: a natural-terrain session (longer human-like traversal) in which eligible
   chunks accrue and path blocks are produced, with coordinates/telemetry/blocks recorded.

### G-05 — `sounds.json`
1. **Unresolved**: source defect fixed; graphical resource-load acceptance not captured.
2. **Why**: no graphical client launched.
3. **Type**: missing client validation (code fix verified in source).
4. **Evidence to close**: client resource-loading log showing custom sound events accepted with no
   JSON/resource errors.

### G-06 — `tension_stabilizer` model + texture
1. **Unresolved**: model + texture added; in-client rendering not validated.
2. **Why**: no graphical client launched.
3. **Type**: missing client validation (assets verified present).
4. **Evidence to close**: screenshots of the item in inventory and held.

### G-10 — Forced crop-regeneration stress
1. **Unresolved**: the crop probe ran and timing was collected, but the intended crop-regeneration
   **eligibility was not reached** (`block-present=true` but `age` conditions unmet → `eligible=false`).
2. **Why**: the constructed plot did not satisfy the crop eligibility gate during the run.
3. **Type**: missing test (harness ran; workload not exercised).
4. **Evidence to close**: a plot that reaches eligibility with observed regeneration invocations,
   correct counters, and the timing distribution.

---

## DEFERRED (intentional)

### G-21 — Phase 8 termination cause
1. **Unresolved**: the original termination cause remains **UNKNOWN**.
2. **Why**: available logs/crash records are insufficient; non-recurrence is not proof of cause.
3. **Type**: insufficient evidence (intentional preservation as UNKNOWN).
4. **Evidence to close**: a reproducible termination with a captured crash report / JVM exit record.

### G-22 — Baritone tab-completer NPE
1. **Unresolved**: attributed to the third-party Baritone tab-completer path; not reproduced at runtime.
2. **Why**: Baritone is a third-party optional dependency; the environment did not run a Baritone
   build for reproduction.
3. **Type**: external dependency.
4. **Evidence to close**: reproduction on a Baritone-inclusive build with the exact component and
   stack frames captured, confirming attribution.

---

## Resolved (for contrast — see the matrix for evidence)

PASS: G-02, G-03, G-07, G-08*, G-09*, G-12, G-13*, G-14, G-15, G-16, G-20, G-23, G-24, G-25.

`*` denotes a PASS with a disclosed scope note: G-08 retains a measured ≈612 ms residual single
invocation; G-09 has no matched-vanilla **stress** comparison; G-13 did not separately instrument an
alternating walk/sprint corridor.

## Verdict

These unresolved items are material to a release decision, so the Phase 9.1 verdict is **CONDITIONAL**,
not PASS.
