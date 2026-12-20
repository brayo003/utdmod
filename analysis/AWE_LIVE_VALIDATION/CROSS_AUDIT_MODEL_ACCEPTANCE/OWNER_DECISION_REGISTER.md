# OWNER_DECISION_REGISTER

**Status:** open. No production change, fix, tuning, JAR replacement, or campaign-world mutation
has been performed. Each item below is **OWNER DECISION REQUIRED** before any implementation.

**Evidence base:** `SOURCE_BASELINE_AND_PROVENANCE.md`, `FORENSIC_AUDIT_RECONCILIATION.md`,
`SUCCESSION_MODEL_ACCEPTANCE_REVIEW.md`, `TIMESTEP_DIMENSIONAL_ANALYSIS.md`,
`LOW_RATE_DISTURBANCE_REPRODUCTION.md`, `LATENCY_PREDICATE_DESIGN_VERDICT.md`,
`ACTUATOR_ARBITRATION_REVIEW.md`, and `simulation/` validation/results.

---

## Decision A — Succession timestep semantics

**Question:** What should `dt` mean in `SuccessionModel.update`?

**Facts (SOURCE FACT / REPRODUCED):**
- `NOMINAL_DT = 0.8`; `dt = 0.8 * (dtTicks / 4.0)` for positive `dtTicks`.
- At 20 TPS, physical elapsed is `dtTicks / 20`, so the formula computes `dt = 0.2 * dtTicks`,
  exactly **4× physical elapsed** at every positive cadence (4/8/16/64 ticks).
- Region scheduler processes one region every 4 ticks round-robin; for `N` regions the revisit is
  every `4N` ticks. Both physical interval and computed `dt` scale with `N`, preserving the 4×
  ratio.
- Design archive records design step `dt = 0.8 s` and observed mean `0.7925 s`.
- `SuccessionModelTest` comments treat 4 ticks as 0.8 s. Minecraft is 20 TPS, where 4 ticks is
  0.2 s.
- `0.2 s` is **not established** by existing evidence as the intended correction.
- Behavior is materially different: at 0.10 trees/s sustained for 3600 s, `CUR` stays HEALTHY
  while `PHY` becomes FRACTURED; D1 onset threshold is 0.106743 vs 0.026834 trees/s.

**Options:**
- **A1 — Elapsed-physical-time semantics.** Treat `dt` as seconds of real elapsed time at 20 TPS
  (`dtTicks / 20`, i.e. 0.2 s for 4 ticks), and revise/reinterpret `NOMINAL_DT`, tests, comments,
  and any calibration assumptions. This is a model behavior change relative to current production.
- **A2 — Scaled-model-step semantics.** Retain the current `0.8`-per-4-tick model step as a
  deliberate model-time convention, explicitly document that it is 4× physical elapsed time, and
  reconcile the design archive/test convention with that statement. No numerical behavior change.
- **A3 — Explicit alternative mapping.** Owner specifies a different documented mapping (e.g.
  model step tied to actual region revisit interval, or a new nominal step) and states the
  recalibration/acceptance implications before implementation.

**Decision A status:** **OWNER DECISION REQUIRED.** No default selected by this audit.

**Evidence required before implementation:** chosen semantics and mapping; cadence sweep
(4/8/16/64) expectations; updated design/test documentation; acceptance criteria for stage timing,
H decay, recovery onset, and low-rate boundary; full test-suite impact review. If A1 or A3 changes
behavior, all affected coefficients/thresholds must be revisited only after separate owner
approval; this audit did not tune anything.

---

## Decision B — Recovery-latency predicate: retire, wire, or retain as debt

**Question:** What should happen to `recoveryQualified()` / `recoveryLatencyTicks()` /
`disturbanceFreeTicks()`, which are dead in production?

**Facts (SOURCE FACT / DESIGN STATEMENT):**
- Zero production call sites; recovery is gated only by `q(H)`.
- Predicate arrived already inert in commit `93ae4cc`; it was never wired in committed history.
- `lastDisturbanceTick` is written/persisted but never read on the recovery path.
- Design archive explicitly records it as inert and recommends CP-8 retire it; no owner
  ratification record was located.
- Comments and tests imply latency is active, giving false assurance.
- Diagnostic wiring changes both low-rate accumulation and recovery timing: core onset 65 s vs
  12 s; D1 threshold ~0.0596 vs ~0.1067 trees/s; sustained 0.10/s becomes FRACTURED with wiring,
  while 0.05/s stays HEALTHY. It is a model change, not a pure recovery delay, and not a defect
  fix by itself.

**Options:**
- **B1 — Retire/cleanup (design-recommended).** Remove or explicitly retire the dead predicate
  and stale comments/tests; document `q(H)` as the sole recovery gate. No runtime behavior change
  if implemented as cleanup; owner ratification needed because design records show no sign-off.
- **B2 — Wire latency as active policy.** Implement `recoveryQualified` in the recovery branch,
  ensure `lastDisturbanceTick` lifecycle/persistence is correct across unload/reload/restart, and
  update tests/acceptance. This is a deliberate model behavior change with more low-rate
  accumulation and delayed recovery. CP-6 becomes mandatory.
- **B3 — Retain as-is temporarily with documented debt.** Leave code/docs unchanged but record
  the dead predicate and false test/comment assurance as known acceptance debt, bounded until a
  later decision. No behavior change; risk of continued misleading documentation.

**Decision B status:** **OWNER DECISION REQUIRED.** This audit does not recommend wiring latency
as a "bug fix"; it records B1 as the design-archive recommendation and B2/B3 as alternatives
requiring explicit ratification.

**Evidence required before implementation:** owner selection; if B1, proof of no behavioral
change (recurrence validation + full test suite) and doc/test cleanup; if B2, persistence tests
for `lastDisturbanceTick` across restart/unload, first-update/lifecycle tests, updated low-rate and
recovery acceptance, and a controlled live campaign; if B3, a dated/debt-owner entry and a trigger
for resolution.

---

## Decision C — Low-rate disturbance acceptance

**Question:** Is the current low-rate behavior intended and acceptable, or does it require a model
change?

**Facts (REPRODUCED, independent validation):**
- Current production (`CUR`) at 0.10 trees/s, 600 s on + 1800 s quiet: never reaches
  `EARLY_DISTURBANCE`; maxD `0.1167`.
- Sustained 3600 s at 0.05 and 0.10 trees/s: stays HEALTHY (`final D ≈ 0.0749 / 0.0667`); at
  0.14/0.50 becomes FRACTURED.
- Production D1–D4 onset thresholds: `0.106743 / 0.106816 / 0.106925 / 0.107023` trees/s.
- `PHY` (physical `dt`) thresholds: `0.026834 / 0.031667 / 0.041667 / 0.051667`, and FRACTURED at
  all 0.05/0.10/0.14/0.50 sustained rates.
- `CUR+LAT` thresholds ~0.0596; 0.10 sustained becomes FRACTURED, 0.05 remains HEALTHY.
- Starting state and stored H/D change outcomes; 60/60 intermittent at 0.14 trees/s stays
  unfractured in `CUR` but becomes FRACTURED in `PHY`.
- Campaign has no controlled low-rate live succession run; statuses unchanged.

**Options:**
- **C1 — Accept current low-rate behavior under the chosen A/B semantics.** Document the boundary
  (≤~0.10 trees/s in the tested protocol remains HEALTHY), state why that matches intended
  selective-logging absorption, and add regression tests/design notes. No model change.
- **C2 — Require lower-rate accumulation (model change).** After A/B decisions, specify a target
  response (rates/durations/stages) and make a deliberate model change. This must not be done by
  ad-hoc coefficient tuning; it needs a design/acceptance basis and owner-approved calibration.
- **C3 — Gather further evidence first.** Run a controlled live protocol at low rates (including
  ≤0.05, 0.10, 0.14 trees/s; fixed duration; starting states; cadence/support) before accepting or
  changing the model. No production change meanwhile.

**Decision C status:** **OWNER DECISION REQUIRED.** Current evidence cannot label the low-rate
blind spot either "intended" or "defect" without the owner's A/B model semantics and intended
selective-logging behavior.

**Evidence required before implementation/acceptance:** chosen intended behavior and acceptance
range; a protocol fixed before measurement; independent simulator re-run under that protocol;
full tests; live campaign evidence at the chosen rates; explicit statement of whether `C1` is a
documentation/acceptance decision or `C2` is a model change.

---

## Decision D — Actuator arbitration policy (DIRT / COARSE_DIRT)

**Question:** When road wear and ecological recovery both act on a transitional soil column, which
policy owns it?

**Facts (SOURCE FACT / LIVE EVIDENCE):**
- S3-G: 367 causal mutation records, 162 distinct positions, **40 positions modified by both**
  ground restoration and road wear; max 9 toggles at one position; S3-G FAIL on no-toggling.
- `DIRT_PATH` is protected; `DIRT` and `COARSE_DIRT` are not. Restoration writes
  `DIRT/COARSE_DIRT → GRASS_BLOCK`; road wear writes `GRASS_BLOCK → DIRT/DIRT_PATH` and
  `DIRT → DIRT_PATH`.
- No shared arbitration state is consulted; both systems run on the server thread without a
  defined priority. The prior audit recommends a durable-wear check before restoration (D1 below)
  but did not implement it.

**Options (descriptive labels to avoid prior letter collisions):**
- **D1 — Road durable-wear claim suppresses restoration while claimed.** Ecology checks
  `SpatialTrafficLedger` cell / `durableWear` before restoring; skip while wear is non-zero (or at
  an owner-defined threshold). Prior audit's concrete recommendation; requires ledger threading.
- **D2 — Time-based ownership handoff.** Road owns while traffic/durable wear is active; after a
  specified quiet interval or wear decay, ecology may reclaim; traffic can re-claim. Requires
  explicit interval/threshold and persistence.
- **D3 — Suppress road wear while ecology is actively degraded/recovering.** Road actuator reads
  local succession state and skips while recovery/degradation conditions hold. Adds ecology
  dependency to road wear.
- **D4 — Explicit priority/cooldown rule (owner-specified).** A different deterministic policy;
  "last writer wins" alone is not acceptable because the live toggling is repeatable.

**Decision D status:** **OWNER DECISION REQUIRED.** This audit does not select or implement a
policy. The earlier audit's D1-style durable-wear recommendation is available but unratified and
untested against COARSE_DIRT/vertical/cell-mapping edge cases.

**Evidence required before implementation:** owner-selected policy and precise thresholds;
position→ledger-cell mapping contract; deterministic headless S3-G replay covering DIRT,
COARSE_DIRT, GRASS_BLOCK, DIRT_PATH and both call orders; live 5000-tick S3-G replay with
no-toggling acceptance; structure-safety/no-exception regression; full test suite; performance
check; campaign-status update only after live re-run.

---

## Cross-decision dependencies and sequencing

1. **Decision A first.** It determines whether the existing low-rate behavior (Decision C) is
   measured against a physical-time or model-step baseline, and whether `PHY`/`PHY+LAT`
   diagnostics are relevant acceptance references.
2. **Decision B second (or jointly with A).** Latency wiring changes the low-rate boundary and
   recovery timing; it must not be used to paper over an unresolved timestep.
3. **Decision C after A/B.** Acceptance or model change for low-rate reachability should be stated
   against the chosen baseline and a fixed protocol.
4. **Decision D is independent of A/B/C** for implementation planning but shares the no-production-
   change constraint. It addresses a confirmed live FAIL and should not be conflated with the
   succession-timestep model question.

## What is explicitly not decided/performed here

- No production code, equation, coefficient, threshold, or config default was changed.
- No JAR was rebuilt/replaced, no campaign world mutated, no Git commit/push made.
- No fix implementation, no tuning to force low-rate or concentration outcomes, no latency
  reintroduction.
- No original audit report was rewritten.
