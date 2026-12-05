# UTD Milestone 3 — Weather Dynamics Implementation Specification

Status: SPECIFICATION (planning only; no production code, threshold, or JAR changed)
Recorded: 2026-12-04
Prerequisites: Milestone 2 CLOSED (MILESTONE_2_FINAL_CLOSURE_AUDIT.md)
Source authority: WEATHER_THRESHOLD_ANALYSIS.md, IMPLEMENTATION_AND_VALIDATION_PLAN.md

---

## 0. Purpose

This document specifies what must be implemented, verified, and validated for Milestone 3 to close.
It is written for a subsequent implementation agent who has not shared this analysis session.
Every threshold, equation, and ownership rule is sourced from the existing analysis documents.
No new thresholds or equations are introduced here.

---

## 1. What S3-F Established and What It Did Not

The previous S3-F live campaign produced the following verified evidence. It must be preserved
as historical evidence; S3-F is NOT claimed as passed.

What was demonstrated:
  - Rain onset occurred under high mean substrate stress (stress > 0.38 observed).
  - UTD reasserted rain in three forced-clear cycles with doWeatherCycle=false.
  - Vanilla weather control explained earlier rain under doWeatherCycle=true.

What was NOT demonstrated:
  - STOP_RAIN was never exercised (stability never reached 0.80; zero STOP_RAIN decisions).
  - Hysteresis was not demonstrated (no clean onset-cessation cycle).
  - Thunder was not demonstrated (activation and transport fail their gates by 1-4 orders of magnitude).
  - Regional weather actuation was not established (world-level flag only).

Milestone 3 must close all four gaps.

---

## 2. Production Architecture (Source Facts)

All facts in this section are read directly from production source or confirmed by the weather
threshold analysis. No inference or assumption.

### 2.1 Decision logic

Source: RegionalWeatherCoordinator.java lines 26-71.

Constants:

  RAIN_STRESS_START    = 0.38
  RAIN_STRESS_STOP     = 0.30
  RAIN_STABILITY_START = 0.72
  RAIN_STABILITY_STOP  = 0.80
  THUNDER_STRESS_START = 0.62
  THUNDER_STRESS_STOP  = 0.55
  THUNDER_ACTIVATION   = 0.35
  THUNDER_TRANSPORT    = 0.12
  MIN_WEATHER_EVIDENCE = 0.05

Decision predicate (using strict > and <):

  if evidence < 0.05: NONE
  if stress > (thundering ? 0.55 : 0.62)
     and activation > 0.35 and transport > 0.12: THUNDER
  if stress > (raining ? 0.30 : 0.38)
     and stability < (raining ? 0.80 : 0.72): RAIN
  else: CLEAR

### 2.2 Input aggregation

Source: RegionalWeatherCoordinator.java lines 73-104.

  meanStress     = mean(semantics.ecologicalStress)       over ALL loaded interpreted chunks
  meanStability  = mean(semantics.environmentalStability) over the same chunks
  meanActivation = mean(substrate.getActivation())
  meanTransport  = mean(substrate.getTransport())
  meanEvidence   = mean(SubstrateState.computeEvidence())

This is a single global mean, not a per-region mean. There is no regional arbitration layer.

### 2.3 Actuation

Source: RegionalWeatherCoordinator.java lines 114-149.

  setRaining(true/false) on ServerWorldProperties — world-level flag only.
  setThundering(true/false) on ServerWorldProperties — world-level flag only.
  rainTime and thunderTime are NEVER set by UTD.

START_RAIN is logged on EVERY RAIN decision (line 126-135), not only on transitions. Log-line
counts equal sample counts, not transition counts. This is the primary S3-F attribution error.

### 2.4 Semantic inputs

Source: SubstrateInterpretationEngine.java lines 43-46.

  ecologicalStress     = clamp01(evidence*readiness*0.55 + localGradient*8.0 + (1-capacity)*0.25)
  environmentalStability = clamp01((1-readiness)*0.45 + evidence*(capacity*0.35 + convergence*0.20))

### 2.5 Known S3-F signal distributions

Source: WEATHER_THRESHOLD_ANALYSIS.md, replay over 12,259 sampled ticks.

  Stability median: 0.6547, maximum: 0.6557 (range ≈ 0.001)
  RAIN_STABILITY_STOP = 0.80 is unreachable in this data.
  Activation maximum: 0.0366 vs THUNDER_ACTIVATION = 0.35 required.
  Transport maximum: 7.2e-6 vs THUNDER_TRANSPORT = 0.12 required.

---

## 3. Requirement A — Rain Activation

### A1. Governing equation and method

  Source method: RegionalWeatherCoordinator.decide()
  Condition: evidence >= MIN_WEATHER_EVIDENCE (0.05)
             AND stress > RAIN_STRESS_START (0.38)
             AND stability < RAIN_STABILITY_START (0.72)
  Action: setRaining(true)

### A2. Input variables and expected output

  Input: meanStress > 0.38, meanStability < 0.72, meanEvidence >= 0.05, not currently raining
  Expected output: raining=true, START_RAIN logged once on the transition tick

### A3. Preconditions

  doWeatherCycle=false (required to prevent vanilla override)
  At least one loaded interpreted chunk with evidence >= 0.05
  Current state: raining=false

### A4. Test method (headless)

  Construct a mock substrate state with stress=0.42, stability=0.65, evidence=0.10.
  Call RegionalWeatherCoordinator.decide() with raining=false, thundering=false.
  Assert decision == RAIN.
  Call again with stress=0.37 (below threshold).
  Assert decision != RAIN.

  Test class: RegionalWeatherCoordinatorTest (new)
  Method: rainStartsWhenStressExceedsThresholdAndStabilityBelowStart()
  Pass condition: decision==RAIN when stress>0.38 and stability<0.72; decision!=RAIN when stress<=0.38

### A5. Required telemetry

  weather_decision{type=START_RAIN, stress, stability, evidence} logged exactly once on onset.
  This is already emitted by line 126-135. Confirm it is logged on transition only, not every tick.
  If currently logged every RAIN decision (confirmed in §2.3), fix to log only on transitions.

### A6. Live validation required

  Yes. Must confirm rain onset occurs in a live Minecraft world under high-stress conditions
  with doWeatherCycle=false. Record stress, stability, evidence at onset tick.

---

## 4. Requirement B — Rain Cessation (STOP_RAIN)

### B1. Governing equation and method

  Source method: RegionalWeatherCoordinator.decide()
  While raining, CLEAR condition:
    stress <= RAIN_STRESS_STOP (0.30)  OR  stability >= RAIN_STABILITY_STOP (0.80)
  (The predicate is: RAIN fires if stress > 0.30 AND stability < 0.80; otherwise CLEAR when raining)

### B2. Input variables and expected output

  Input: meanStress <= 0.30 OR meanStability >= 0.80, raining=true
  Expected output: setRaining(false) called, STOP_RAIN logged

### B3. Precondition — STOP_RAIN reachability problem

  The S3-F analysis established that stability never exceeded 0.6557 in the observed data.
  RAIN_STABILITY_STOP=0.80 is currently unreachable through the stability channel.

  The stress channel (stress <= 0.30) IS reachable: it triggered once in S3-F at tick 26,080.

  Therefore cessation via stress is demonstrable; cessation via stability requires either:
    (a) a substrate configuration that drives stability above 0.80, or
    (b) an acknowledged limitation that the stability stop channel is inactive.

  The spec requires demonstrating cessation. Option (a) is preferred if achievable.
  Option (b) must be documented explicitly if stability cannot be driven above 0.80.

### B4. Test method (headless)

  Construct state with stress=0.28 (below RAIN_STRESS_STOP), stability=0.65.
  Call decide() with raining=true.
  Assert decision == CLEAR.

  Construct state with stress=0.35, stability=0.82 (above RAIN_STABILITY_STOP).
  Call decide() with raining=true.
  Assert decision == CLEAR.

  Construct state with stress=0.35, stability=0.65 (neither stop condition met).
  Call decide() with raining=true.
  Assert decision == RAIN (latch continues).

  Methods: rainStopsWhenStressFallsBelowStopThreshold(),
           rainStopsWhenStabilityExceedsStopThreshold(),
           rainLatchesBelowStopThresholds()
  Pass condition: each assertion holds deterministically.

### B5. Required telemetry

  weather_decision{type=STOP_RAIN, stress, stability, evidence} logged on cessation tick.
  Confirm that STOP_RAIN is emitted when setRaining(false) is called (line 137-146).

### B6. Live validation required

  Yes. Must demonstrate at least one complete onset-cessation cycle in a live world:
    raining=false → stress rises above 0.38 → raining=true (START_RAIN)
    → stress falls below 0.30 OR stability rises above 0.80 → raining=false (STOP_RAIN)
  Record the stress and stability values at both transitions.

---

## 5. Requirement C — Hysteresis

### C1. What hysteresis means here

  The activation threshold (0.38 stress) is strictly higher than the cessation threshold (0.30 stress).
  This means: once rain has started, it does not stop until stress falls a further 0.08 below
  the onset point. The stability channel is symmetric (start < 0.72, stop >= 0.80).

  The S3-F analysis identified that the stability stop at 0.80 is unreachable, making the stability
  channel unable to contribute to cessation. The stress channel is the only functional hysteresis axis.

### C2. Governing equations

  Onset (stress axis):   stress > 0.38 (not raining)
  Cessation (stress):    stress <= 0.30 (raining)
  Hysteresis band:       0.08 (0.38 - 0.30)

  Onset (stability):     stability < 0.72 (not raining)
  Cessation (stability): stability >= 0.80 (raining)
  Hysteresis band:       0.08 (0.80 - 0.72)

### C3. Test method (headless)

  Simulate a stress sweep from 0.25 to 0.45 to 0.25.
  Assert rain does not start until stress crosses 0.38 on the upswing.
  Assert rain does not stop until stress falls below 0.30 on the downswing.
  Assert no transitions in the band [0.30, 0.38].

  Method: hysteresisPreventsChattering()
  Pass condition: exactly 2 transitions (one onset, one cessation) across the full sweep.

### C4. Chatter prevention

  The existing thresholds provide 0.08 of hysteresis. This is sufficient if the stress signal
  varies smoothly. If stress oscillates within the band, the latch correctly holds.

  The S3-F analysis showed C0 (current config) produces only 3 transitions over 12,259 samples
  with the stress channel — no chatter. The stability channel cannot contribute chatter because
  it cannot reach 0.80.

  No new thresholds are introduced. The existing hysteresis is used as designed.

### C5. Live validation required

  Yes. The hysteresis must be demonstrated by a complete cycle (onset then cessation) in a live
  world, not just asserted from the threshold values.

---

## 6. Requirement D — Persistence

### D1. Weather state persistence

  Source: RegionalWeatherCoordinator.java sets raining/thundering on ServerWorldProperties.
  ServerWorldProperties is persisted as level.dat.
  UTD never sets rainTime or thunderTime.

  On server restart: Minecraft restores raining from level.dat. If UTD set raining=true before
  shutdown and doWeatherCycle=false, the flag survives restart.
  With doWeatherCycle=true: vanilla tickWeather runs on restart and can override the flag based
  on rainTime (which UTD does not set, so it defaults to 0 → immediate clear on first tick).

### D2. Substrate persistence interaction

  The substrate state driving weather decisions (stress, stability, evidence) is persisted in
  ChunkTensionData per chunk and in RegionPersistentState. These survive restart.
  On restart, the first weather evaluation tick uses the restored substrate values.
  Therefore the weather decision after restart should reproduce the pre-shutdown decision,
  provided doWeatherCycle=false.

### D3. Test method (headless)

  Simulate a save-restore cycle: set raining=true in world properties, serialize level.dat state,
  deserialize, confirm raining=true is restored.
  Then run one decide() tick with the same substrate state; confirm the decision is RAIN (latch
  continues).

  Pass condition: raining flag survives the round-trip and the subsequent decision is consistent.

### D4. Test method (live)

  With doWeatherCycle=false and raining=true (UTD-set):
    Restart the server.
    Confirm raining=true persists immediately after restart.
    Confirm UTD reasserts RAIN on the first evaluation tick if stress still > 0.30.

  With doWeatherCycle=true and raining=true (UTD-set):
    Restart the server.
    Confirm whether vanilla overrides or UTD reasserts (record the outcome).
    Document the interaction explicitly.

---

## 7. Requirement E — Vanilla Weather Separation

### E1. The problem

  With doWeatherCycle=true, vanilla tickWeather can set rainTime and thunderTime independently of
  UTD. UTD never writes these fields. The result: vanilla weather changes are indistinguishable
  from UTD weather changes unless controlled.

  S3-F confirmed: vanilla rain was observed under doWeatherCycle=true; with doWeatherCycle=false,
  UTD alone held raining=1 for the full probe window.

### E2. Test configuration requirements

  All Milestone 3 live validation runs must use doWeatherCycle=false.
  Any run with doWeatherCycle=true is for characterising vanilla interference, not for UTD validation.

### E3. Headless test requirement

  The headless RegionalWeatherCoordinatorTest must not read any game configuration. It must
  operate only on the substrate inputs and the decide() predicate, with no dependency on
  the doWeatherCycle flag (that flag only affects the live Minecraft loop).

### E4. Attribution discipline

  In live runs: before attributing a weather change to UTD, confirm:
    (a) doWeatherCycle=false, OR
    (b) the change happened at a tick where UTD's decide() returned RAIN or CLEAR and the
        setRaining() call was the first state-change since the last evaluation.
  Log the timestamp and stress/stability values at every setRaining() / setThundering() call.

### E5. START_RAIN logging fix

  Current behaviour (from source): START_RAIN is logged on every RAIN decision, not on
  transitions. This means 6,116 START_RAIN log lines over 33,700 ticks in S3-F — not 6,116
  onset events.

  Required fix: log START_RAIN only when the state transitions from not-raining to raining.
  Log CONTINUE_RAIN (or nothing) on subsequent RAIN decisions while already raining.
  This is a Milestone 3 implementation task; it is a one-line change in
  RegionalWeatherCoordinator.java.

  Acceptance criterion: in a live run with stable raining, START_RAIN log count equals the
  number of onset transitions, not the number of evaluation ticks.

---

## 8. Requirement F — Spatial Ownership

### F1. Architecture limitation (source fact)

  Minecraft weather is a world-level property (ServerWorldProperties). There is no vanilla
  per-region or per-biome rain flag. RegionalWeatherCoordinator sets one flag for the whole world.

  The existing implementation computes a global mean over all loaded interpreted chunks. There is
  no per-region request, arbitration, or quorum. "Regional weather" in the current architecture
  means world weather arbitrated from a single global mean.

### F2. What can and cannot be claimed

  CANNOT claim: rain was caused by region X specifically.
  CAN claim: the world-level rain decision was driven by global mean substrate values that
    reflect the substrate state across all loaded regions.

  Any test or validation report must use the second formulation, not the first.

### F3. Regional arbitration design (from WEATHER_THRESHOLD_ANALYSIS.md §7)

  The analysis document specifies a per-region request + evidence-weighted quorum + dwell/cooldown
  architecture (§7.1–7.4). This is a design proposal, not an implemented feature.

  Implementing regional arbitration is OPTIONAL for Milestone 3 closure but would remove the
  attribution limitation. If implemented, it requires:
    (a) Per-region hysteresis state (onset/cessation flags per region).
    (b) Per-region request (THUNDER / RAIN / CLEAR / NONE) with confidence weight.
    (c) Arbitration: W_RAIN / W_TOTAL >= threshold and W_RAIN >= absolute minimum.
    (d) Dwell P ticks before actuation; cooldown C ticks after actuation.
    (e) Tests for each layer independently.

  If NOT implemented in Milestone 3, the limitation must be documented explicitly:
    "Weather actuation uses a world-level flag driven by a global mean. Per-region attribution
    is not supported in this architecture. A regional arbitration layer is required to support it."

### F4. Required documentation in every Milestone 3 live report

  Every run report must state:
    doWeatherCycle setting, global mean stress at onset, global mean stress at cessation,
    number of loaded interpreted chunks at the time of each transition,
    whether regional arbitration was active.

---

## 9. Requirement G — Thunder

### G1. Reachability verdict (from WEATHER_THRESHOLD_ANALYSIS.md §6)

  Thunder requires ALL of:
    stress > 0.62 (or 0.55 if already thundering)
    activation > 0.35
    transport > 0.12

  Observed maxima in S3-F:
    Activation maximum: 0.0366 (THUNDER_ACTIVATION = 0.35 required; gap = 10x)
    Transport maximum: 7.2e-6 (THUNDER_TRANSPORT = 0.12 required; gap = 4 orders of magnitude)

  THUNDER IS UNREACHABLE in the S3-F substrate regime. Both activation and transport fail
  their gates by one to four orders of magnitude. The thundering=1 observed in level.dat during
  S3-F was vanilla, not UTD (confirmed in S3F_WEATHER_ATTRIBUTION.md §3).

### G2. Milestone 3 scope for thunder

  Option A (recommended): Document thunder as UNSUPPORTED in Milestone 3.
    State explicitly: "Thunder actuation is defined in RegionalWeatherCoordinator but its
    activation and transport preconditions are unreachable under the current substrate regime.
    Thunder validation is deferred until substrate parameter calibration can achieve
    activation > 0.35 and transport > 0.12."

  Option B (requires owner authorisation): Lower THUNDER_ACTIVATION and THUNDER_TRANSPORT
    to match achievable substrate values, re-run the analysis to verify the new thresholds
    are reachable, and add thunder to the validation scope.

  Do NOT lower thresholds to force thunder without owner authorisation. Do NOT claim thunder
  support without confirmed reachability.

  If Option A is selected, thunder tests are excluded from Milestone 3 acceptance criteria.
  If Option B is selected, the threshold changes must be documented as approved changes with
  evidence that the new values are reachable.

---

## 10. Acceptance Criteria

Each acceptance criterion maps to one of Requirements A–G. The pass/fail condition is stated
against directly observable quantities, not against inferred or proxy measurements.

### AC-1: Rain activation (Requirement A)

  Governing equation: decide() with stress > 0.38, stability < 0.72, evidence >= 0.05, raining=false
  Input variables: meanStress, meanStability, meanEvidence, raining flag
  Expected output: decision == RAIN, setRaining(true) called
  Precondition: doWeatherCycle=false for live tests
  Test method: headless RegionalWeatherCoordinatorTest.rainStartsWhenConditionsMet()
  Pass condition: decision==RAIN when (stress>0.38 AND stability<0.72 AND evidence>=0.05 AND !raining)
  Required telemetry: weather_decision{type=START_RAIN, stress, stability, evidence}
  Headless: required. Live: required.

### AC-2: Rain cessation via stress (Requirement B)

  Governing equation: decide() with stress <= 0.30, raining=true
  Input variables: meanStress, raining flag
  Expected output: decision == CLEAR, setRaining(false) called
  Precondition: raining=true (UTD-set), doWeatherCycle=false for live tests
  Test method: headless rainStopsWhenStressFallsBelowStopThreshold()
  Pass condition: decision==CLEAR when (stress<=0.30 AND raining==true)
  Required telemetry: weather_decision{type=STOP_RAIN, stress, stability, evidence}
  Headless: required. Live: required.

### AC-3: Rain cessation via stability (Requirement B)

  Governing equation: decide() with stability >= 0.80, raining=true
  Input variables: meanStability, raining flag
  Expected output: decision == CLEAR, setRaining(false) called
  Precondition: stability must reach 0.80 (see §4 — this may require substrate configuration)
  Test method: headless rainStopsWhenStabilityExceedsStopThreshold()
  Pass condition: decision==CLEAR when (stability>=0.80 AND raining==true)
  Headless: required. Live: required only if stability channel is reachable in practice;
    if not, document the limitation explicitly.

### AC-4: Hysteresis — no chatter in band (Requirement C)

  Governing equation: stress sweep 0.25 → 0.45 → 0.25 with 0.01 steps
  Input variables: meanStress (sweep), raining flag (stateful across calls)
  Expected output: exactly 2 transitions (onset at 0.38, cessation at 0.30)
  Precondition: stability < 0.72 throughout sweep (held constant)
  Test method: headless hysteresisPreventsChattering()
  Pass condition: transition count == 2; no transitions in [0.30, 0.38]
  Required telemetry: N/A (headless only)
  Headless: required. Live: not required separately (demonstrated by AC-2 live run).

### AC-5: Persistence across restart (Requirement D)

  Governing equation: level.dat raining flag + first decide() tick after restart
  Input variables: raining flag before shutdown, substrate state after restart
  Expected output: raining flag unchanged after restart; first decide() tick is consistent
  Precondition: doWeatherCycle=false
  Test method: live server restart test
  Pass condition: raining=true before shutdown → raining=true after restart → UTD reasserts RAIN
    on first evaluation tick if stress still > 0.30
  Headless: partial (round-trip of level.dat raining flag). Live: required.

### AC-6: Vanilla separation confirmed (Requirement E)

  Governing equation: N/A (procedural control)
  Input variables: doWeatherCycle setting, weather change timestamp
  Expected output: no vanilla weather changes observed during UTD validation runs
  Precondition: doWeatherCycle=false for all validation runs
  Test method: live; confirm no rainTime/thunderTime changes in level.dat during the run
  Pass condition: all raining flag changes are attributable to UTD decide() calls;
    no vanilla-driven changes observed
  Headless: not applicable. Live: required.

### AC-7: START_RAIN logging fix (Requirement E)

  Governing equation: RegionalWeatherCoordinator lines 126-135
  Input variables: raining flag transition
  Expected output: START_RAIN logged exactly once per onset transition, not once per RAIN decision
  Test method: headless; confirm log count after 100 consecutive RAIN decisions while already raining
  Pass condition: 0 START_RAIN logs if already raining at start of sequence; 1 START_RAIN log
    if raining=false at start
  Headless: required. Live: verified by observation during AC-2 live run.

### AC-8: Spatial ownership documented (Requirement F)

  Governing equation: N/A (documentation)
  Input variables: N/A
  Expected output: Milestone 3 live report explicitly states the global-mean-only limitation
  Pass condition: live report contains the sentence "Weather actuation uses a world-level flag
    driven by a global mean over all loaded interpreted chunks. Per-region attribution requires
    the regional arbitration layer, which is [implemented / not implemented] in this milestone."
  Headless: not applicable. Live: required (documentation).

### AC-9: Thunder scope declared (Requirement G)

  Governing equation: THUNDER_ACTIVATION=0.35, THUNDER_TRANSPORT=0.12 vs observed maxima
  Expected output: explicit declaration of thunder status
  Pass condition: Milestone 3 live report contains either
    (a) "Thunder is out of scope for Milestone 3; activation and transport preconditions are
        unreachable under the current substrate regime.", or
    (b) "Thunder thresholds were lowered to [values] by owner authorisation on [date]; activation
        and transport reach threshold under [conditions]." followed by live demonstration.
  Headless: not applicable. Live: required (documentation).

---

## 11. S3-F Evidence Gaps Explicitly Closed

This table maps each S3-F gap to the Milestone 3 acceptance criterion that closes it.

  Gap: STOP_RAIN never exercised            → AC-2 (stress cessation), AC-3 (stability cessation)
  Gap: Hysteresis not demonstrated           → AC-4 (headless), AC-2 live (complete cycle)
  Gap: Thunder not demonstrated              → AC-9 (scope declaration)
  Gap: Regional attribution not established  → AC-8 (limitation documented or layer implemented)
  Gap: Vanilla interference under doWeatherCycle=true → AC-6 (doWeatherCycle=false for all runs)
  Gap: START_RAIN logged every tick, not per transition → AC-7 (logging fix)

---

## 12. Implementation Order

Each item is independently revertible. No item requires a production deployment to test headlessly.
No item modifies coefficients, thresholds, or equations without explicit owner authorisation.

  Step 1: Fix START_RAIN logging to emit on transitions only.
    File: RegionalWeatherCoordinator.java
    Change: add a boolean previousRaining flag; emit START_RAIN only when raining transitions
      from false to true; emit STOP_RAIN only when raining transitions from true to false.
    Tests: AC-7 headless.
    Blocking: yes (required before live validation to get correct transition counts).

  Step 2: Write headless RegionalWeatherCoordinatorTest.
    Tests: AC-1, AC-2, AC-3, AC-4, AC-7.
    Requires no live Minecraft. No production source change beyond Step 1.
    Pass condition: all headless ACs green before proceeding to live validation.

  Step 3: Live validation run A — onset and cessation cycle.
    doWeatherCycle=false.
    Drive substrate stress above 0.38 (record onset), then allow stress to fall below 0.30 or
    drive stability above 0.80 (record cessation).
    Records: stress, stability, evidence at every transition tick.
    Closes: AC-1, AC-2, AC-4 live, AC-5 partial, AC-6.

  Step 4: Live validation run B — restart persistence.
    With raining=true (UTD-set) and doWeatherCycle=false:
    Stop the server. Restart. Confirm raining persists. Confirm UTD reasserts RAIN.
    Closes: AC-5.

  Step 5: Document thunder scope and spatial ownership limitation.
    Write the two required sentences in the Milestone 3 live report (AC-8, AC-9).
    If Option B for thunder is selected by owner, add substrate parameter changes and repeat
    threshold analysis before live validation.

  Step 6: Optionally implement regional arbitration layer (from WEATHER_THRESHOLD_ANALYSIS.md §7).
    If implemented: add per-region request, quorum, dwell, cooldown; add tests per layer.
    If not implemented: AC-8 pass condition is the documented limitation sentence.

---

## 13. Strict Scope Boundaries

The following are explicitly outside Milestone 3 scope:

  Do not modify RAIN_STRESS_START, RAIN_STRESS_STOP, RAIN_STABILITY_START, or RAIN_STABILITY_STOP
    without owner authorisation and evidence that the new values are reachable.
  Do not modify THUNDER_ACTIVATION or THUNDER_TRANSPORT without owner authorisation (Option B).
  Do not modify ecological succession, H recurrence, D-authoritative completion, or E coupling.
  Do not launch a live campaign as part of this specification — this is a planning document only.
  Do not begin Milestone 4 or Milestone 5.
  Do not modify the deployed JAR. Headless tests run against compiled sources, not the deployed JAR.

---

## 14. Deliverables Required for Milestone 3 Closure

  MILESTONE_3_WEATHER_DYNAMICS_LIVE_REPORT.md
    Contents: exact test commands, exact test results for all headless ACs, live run records
    with stress/stability/evidence at every transition tick, thunder scope declaration,
    spatial ownership statement, doWeatherCycle setting for each run, START_RAIN log count
    before and after the logging fix.

  Verdict: PASS — MILESTONE 3 CLOSED, or PARTIAL / FAIL with exact blockers identified.

The Milestone 3 specification is complete. The next authorised task is implementation of the
Milestone 3 items listed in Section 12, beginning with Step 1.
