# SUBSTRATE SEMANTIC CONTRACT

Recorded: 2026-12-03. Working tree: `defect-correction-baseline` @ `a63713e` (+ in-flight
A-1/succession owner changes). Source of truth: the production Java implementation
(`src/main/java/com/utdmod/tension/`), cross-checked against
`docs/architecture_audit/EQUATIONS.md`, `docs/SUBSTRATE_AUDIT.md`, and the S3-B forensic
audit. Where the documentation and the code disagree, this contract states both and marks
the disagreement.

This document fixes the **intended meaning** of the five fields so that Phase 2–6 changes
can be judged against it. It is a contract, not a redesign: the intended semantics are the
ones already documented by the project, restated precisely, with the implementation
deviations explicitly registered.

---

## 0. Integration frame (all fields share it)

- Integration cadence: every 5 server ticks (0.25 s of game time = `INTEGRATION_DT_SECONDS`).
  One Euler step per cadence. **The derivative increments are applied per step, not
  multiplied by dt** (`SubstrateState.applyUnifiedFieldStep`: `activation = prevA + dA`).
  All "rate" coefficients below therefore have units *per 0.25 s step*.
- External input per step = sum of all instantaneous impulses queued during the 5 ticks
  (`consumeInstantaneousImpulse`), plus (if `substrateGameplayTuningEnabled`, **false by
  default**) a local-tension feedback bias.
- Impulse sources (per event, before rate escalation): mining 0.008–0.14 by block type
  (stone 0.042, diamond 0.11), forestry 0.025 mature / 0.015 young (+ 0.42× to 4 cardinal
  neighbours), combat 0.015–0.2, movement 0.0015–0.0035 per tick (×2 under A-1: 0.003–0.0070).
- Mining rate escalation: `applied = base · (1 + 0.12 · recentRate)` — **unbounded**
  (defect D-8).
- Hard clamp on A, M, D, B at `v2ClampMax = 4.0`; S clamped [0,1].

## 1. Activation (A) — fast excitation

**Intended meaning.** Short-term local excitation produced by player activity. The fastest
field; responds within steps, dissipates in seconds-to-a-minute.

**Equation (production, `FieldDerivative.computeUnified`).**

- `effectiveExternal = external · (1 − 0.60·S)` (structural-resistance attenuation).
- `susceptibility = 0.15 + 0.35·M/(1+M) + 0.20·D/(1+D) + 0.20·B/(1+B) + aspectGain·gate`
- `dA = responseGain · effectiveExternal · susceptibility`
  `+ 0.75·(transport + 0.35·v3DepthTransportGain·∇²A)`
  `− [(0.015 + 0.025·M̂ + 0.020·D̂)·A + 0.04·A²]`
  with `responseGain = 0.70 + 0.20·M̂ + 0.15·D̂` (M̂ = M/(1+M), D̂ = D/(1+D)).

**Formation/decay.** Formed by impulses and inbound transport; decays linearly in A
(coefficient ≥ 0.015/step ≈ 6%/s at rest) plus quadratic saturation `0.04·A²`.
Observed (campaign): A half-peak 325 ticks ≈ 16 s; ~0 after 60 s.

**Couplings.** A drives memory qualification, depth ledger (low-pass exposure E_A),
baseline local drive, transport. Nothing drives A except external input, transport and the
susceptibility terms.

**Save/load.** `sActivation`, `sPeakActivation`; exposures `sActivationExposure`.

**Downstream.** Region formation threshold, chunk classification, interpretation
`activationNorm`, weather, spawn modifiers, vegetation stress (via interpretation),
`GrassWearActuator`, telemetry.

**Verdict vs. semantics: consistent.** A is correctly fast and bounded. The formation
failure is not in A's equation but in the *mapping from real disturbances to A*
(campaign max A 0.0194 < memory threshold 0.02 under recorded human-scale mining; see
defect D-1).

## 2. Memory (M) — intermediate historical trace

**Intended meaning.** Persistent record of sustained activation. Intermediate timescale:
days, not seconds (formation under sustained activity), not months. Must form under
realistic sustained disturbance and decay on a timescale slower than A, faster than D.

**Equation (production).**

- Formation gate: A must be ≥ `memoryFormationThreshold` (currently **0.02**)
  *continuously* for `memoryQualificationSeconds = 10 s` (40 steps), then ramps over 5 s
  (`rampGate`); a single spike does not form M.
- Formation term: `computeMemoryFormation(A,B,D)` = `memoryFormationGain (0.02) ·
  (A − θ_M)₊/(1 + (A − θ_M)₊) · (1 + 0.8·min(1, D/(1+D)))`, multiplied by
  peak-strength factor `(0.30 + 0.70·A-peak-strength)` and the qualification gate, and
  logistic saturation `(1 − M/2.0)`.
- Decay: `−0.4 · memoryDecayRate · D-retention · M · (2 + 3·(1−min(1,A))) ·
  (0.3 + 0.7·(1 − (M/2)²))` with `memoryDecayRate = 2.0E-4/step`, D-retention
  `1/(1+0.8·D)`. Active chunks forget up to 5× faster.
- Spatial: anti-diffusion (sharpening, gated on A) + diffusion `0.25·memoryDiffusionGain·∇²M`.
- Optional AWE-3 endogenous source (off unless an ecological provider supplies a signal).

**Measured decay (forensic audit, production-faithful).** Effective half-life 435–980 s
game time (7–16 min ≈ 0.36–0.8 in-game days); M ≥ ecological gate 0.0417 for 985 s
(100-block burst) to 4,585 s (saturating excavation).

**Save/load.** `sMemory`, `sMemoryTimer`.

**Downstream.** Vegetation authorization gate (`MIN_MEMORY = 0.04`), establishment score
(0.20 weight), woody cover gate (0.12), interpretation `memoryNorm`, susceptibility terms,
readiness, region maturity, weather, spawn/loot modifiers, telemetry.

**Verdict vs. semantics: two defects.**

- **D-1 (formation failure, CONFIRMED).** Campaign A never reached θ_M = 0.02 (max
  0.0194), so **M = 0 everywhere for 88 in-game days**. The intended "intermediate
  historical trace" never engaged. The threshold was lowered 0.05 → 0.02 with the claim
  "0.5 bps stone now forms memory", but the campaign's real disturbance mix (sparse
  movement-weighted mining) still does not reach it.
- **D-2 (timescale inversion, CONFIRMED).** The intended hierarchy is A < M < D, but M's
  effective half-life (7–16 min) is *shorter* than needed for an intermediate trace and the
  ecological gate keyed on M expires at ~3.8 in-game days while D's structural history
  survives ~5.5. M is used as the *authorization for recovery* — the opposite of
  "intermediate trace" semantics.

## 3. Field Depth (D) — slow structural consolidation

**Intended meaning.** Long-term structural consolidation of disturbance: the record that
"something substantial happened here", outlasting M, decaying over weeks.

**Equation (production).**

- Growth: bounded ledger `ledger·growthFactor` with
  `growthFactor = max(0, 1 − D/(Dmax + 0.9·M̂))` (`Dmax = 2.0`), Dmax dynamic with memory.
  Ledger terms (per step): `0.0002·Â_exp + 0.00005·M̂ + 0.0001·flowSat +
  0.00008·aspectSat + 0.002·organization·activityGate + 0.00005·baseline·persistence`.
- Decay: `v3FieldDepthDecay (2.0E-5) · D + depthSelfDamping (1.0E-4) · D +
  depthErosionGain·erosion·D/(0.25+D)` — **D-proportional decay, i.e. exponential**,
  effective rate 1.2E-4/step ≈ 4.8E-4/s. The in-source comment "~5 min half-life" is
  wrong; actual 90% recovery ≈ 4.5 in-game days, ≈ 0 by ~30.
- Spatial diffusion `v3FieldDepthDiffusionGain·∇²D`; optional AWE-3 endogenous source.

**Verdict vs. semantics: partial defect.**

- **D-3 (D can never be meaningfully "slow" relative to M in practice, CONFIRMED by
  reconstruction).** Because M never forms (D-1), the ledger's memory term contributes
  nothing; historical D max was 0.025 (vs Dmax 2.0). Even in the reconstructed saturating
  case, D ≥ 0.10 lasts only ~5.5 in-game days and reaches 0 by ~30 days — the "months of
  structural history" implied by "long-term consolidation" is not supported by any
  timescale in the model. The longest intrinsic timescale anywhere is S's 6 h recenter.
- **D-4 (extent not encoded, CONFIRMED).** 20%/50%/90% excavation saturate identically
  (M 1.986 vs 1.987; D +9%). The substrate encodes *rate*, not *volume or extent*. This
  motivates the separate bounded extent state E (Phase 3).

## 4. Baseline (B) — slowly adapting equilibrium

**Intended meaning (from README/EQUATIONS).** Slowly adapting equilibrium state toward
which the local field relaxes; the "rest level" of a developed chunk.

**Equation (production).** `localDrive = gain·(0.25·Â + 0.45·M̂ + 0.30·D̂)`-weighted
saturating local drive + regional pull `(B_region − B)·rate` − relaxation/self-damping.

**Measured.** B is a fast tracker (e-fold ≈ 16 s) of A/M/D with no independent persistence;
historical B ≤ 0.005.

**Verdict vs. semantics: mild deviation, do not correct now (per directive: B is not to be
redefined to compensate for M/D defects).** Registered as **D-5** (B's documented "slowly
adapting" role is not expressed; in practice B ≈ 0 always). Any future fix belongs to the
B equation itself, out of scope unless it blocks the M/D corrections. It does not: B's
influence on A/M/D is only through weak susceptibility terms.

## 5. Structural Resistance (S) — organization-dependent consolidation

**Intended meaning (from README).** Organisation-dependent field consolidation; grows when
M and D are elevated under stable coherent conditions, damaged by large discrete impulses
and burst-rate excess, recenters toward the neutral value 0.5. **Not a calmness
variable**: undisturbed = neutral 0.5.

**Equation (production).** `dS = 0.0015·min(M̂, D̂)·stabilityGate·coherenceGate·(1−S) −
(S − 0.5)·sRecenterRate − 12·(impulse − 0.06)₊² − 1.5·(burst − 0.04)₊²`.
Elevated S requires ≥ 0.03 M and ≥ 0.05 D — unreachable while D-1 holds. Recenter
timescale 6 h game time (18 in-game days to ~90%).

**Verdict vs. semantics: consistent in form, vacuous in practice.** Because M never
formed and D maxed at 0.025, S = 0.5 constant throughout the campaign. **D-6**: S's
stability precondition (`sStableMemoryMin = 0.03`, `sStableDepthMin = 0.05`) is
unreachable under the D-1 regime. No equation change required; D-1/D-3 fixes restore S's
operating range. S also participates in the persistence defect only indirectly.

## 6. Spatial transport

`SubstrateTransport` computes pairwise net flux over a bounded stencil (radius
`1 + floor(v3FieldDepthRadius·D-eff)`, grows with D), non-cancelling absolute throughput
for the depth ledger, and local incoming modifiers. Anti-diffusion sharpens M while A is
present; diffusion smooths. Verdict: **consistent** with documented "inter-chunk flux
moved by the spatial stencil". Not modified by this campaign except where E requires an
attribution channel.

## 7. Interpretation and normalization (contract layer)

- `deepHistory = clamp(D/1.0, 0, 1)` (`DepthNormalization`, schema v1, D_REFERENCE = 1.0).
  Raw D may exceed 1; deepHistory saturates. **Consequence for Phase 5:** the ecological
  gate `MIN_DEEP_HISTORY = 0.10` corresponds to raw D ≥ 0.10.
- `activationNorm`, `memoryNorm` use saturating `x/(1+x)` maps; interpretation engine
  produces semantic channels (`deepHistory`, `memory`, `activation`, stress,
  prosperity...) consumed by all actuators.
- Local tension T(x): weighted observable over A/M/D/readiness (`SubstrateObservationModel
  .computeLocalTension`).

## 8. Save/load representation

Chunk record NBT keys (contract-versioned, `FIELD_CONTRACT_VERSION`, quarantine on
unsupported version): `sActivation sMemory sTransport sFieldDepth sBaseline sExternalInput
sReadiness sRadius sCapacity sPeakActivation sConvergence sResistance sMemoryTimer
sStabilityTimer sBurstEwma sActivationExposure sFlowExposure`, plus `state miningRate
cPeak cLv stormActive lastAccessMs tExposure tAxisX tAxisZ spatialTraffic modal`.
Legacy v1 records migrate (missing keys → 0 / load-time defaults, never fabricated
substrate values).

## 9. Persistence lifecycle (four concepts, currently conflated)

1. **Simulation-time evolution** — only loaded chunks integrate.
2. **Unloaded-chunk retention** — state freezes (no decay while unloaded).
3. **Shutdown/restart** — NBT persists; current code restores persisted wall-clock
   `lastAccessMs` (verified: `fromNbt` does NOT `touch`; campaign commit `6a997755` did
   `touch(pos)` on load — the "D3 fix").
4. **Archival/deletion** — `pruneInactive(45 min wall-clock)` with 4–6 h guards for
   high-tension/contaminated chunks.

**Defect D-7 (CONFIRMED).** Retention TTL is **wall-clock** (`System.currentTimeMillis`)
and the persisted timestamp survives restart, so (a) server downtime counts against the
45 min budget, (b) after a > 45 min restart every unvisited chunk is pruned immediately,
(c) a chunk unloaded 44 min then revisited keeps state, but the same chunk across a
restart loses it. Player absence destroys substrate history silently. The campaign code's
D3 touch-on-load was itself only a partial patch (it reset the TTL clock on every
restart, making the TTL "since last load").

## 10. Ecological authorization (consumption of M/D)

`VegetationEstablishment.isSubstrateAuthorised(deepHistory, memory, stress)` requires
**both** `deepHistory ≥ 0.10` **and** `memory ≥ 0.04`. Score: 0.30 deepHistory + 0.20
memory + 0.10 activation + local ecology terms − stress penalty. Woody additionally needs
deepHistory ≥ 0.55, memory ≥ 0.12.

**Intended semantics (Phase 5 directive):** D = *whether sufficient structural history
exists* (authorization); M = contribution to *establishment scoring* (intermediate trace,
not an unconditional gate); recent A/disturbance = *calmness* gate; local vegetation
condition/soil/propagules = suitability.

**Defect D-2 (ecological face, CONFIRMED).** M is an unconditional authorization gate
while being the first state to expire: historically disturbed but currently calm
locations can never recover (M cannot regenerate passively; AWE-3 endogenous path
disabled). Campaign: 1.9 M evaluations, zero establishments. Also **D-9**: the gate does
not consult *recent activity* at all — a chunk being actively strip-mined right now is
"authorized" as long as stale M/D persist (subject only to `MAX_STRESS` via interpretation,
which is A-based but not a calmness gate on current disturbance).

## 11. Registered defects (summary — the correction targets)

| ID | Statement | Status |
|----|-----------|--------|
| D-1 | M cannot form under realistic campaign disturbance (A max 0.0194 < θ_M 0.02) | CONFIRMED (telemetry + source) |
| D-2 | M is an unconditional ecological gate but decays before D; recovery structurally impossible; no recent-activity calmness gate | CONFIRMED |
| D-3 | D's absolute timescale (≤ 30 in-game days; 4.5-day 90% recovery) does not express "long-term structural consolidation" outlasting M | CONFIRMED (reconstruction) |
| D-4 | No field encodes cumulative physical disturbance extent (rate-saturating only) | CONFIRMED |
| D-5 | B never expresses its documented slow-adaptation role (fast tracker, ≈ 0) | CONFIRMED; out of scope (do not redefine B) |
| D-6 | S's elevated-build preconditions (M ≥ 0.03, D ≥ 0.05) unreachable under D-1 | CONFIRMED; resolves via D-1/D-3 fixes |
| D-7 | Retention TTL is wall-clock and survives restart; downtime and absence destroy history | CONFIRMED (both current and 6a997755 behaviours verified in source) |
| D-8 | Mining rate multiplier `1 + 0.12·rate` unbounded | CONFIRMED |
| D-9 | No recent-disturbance calmness input in authorization | CONFIRMED |
| D-10 | EQUATIONS.md documents θ_M = 0.05 while production is 0.02 (documentation/code drift) | CONFIRMED |

## 12. Invariants and regression requirements

1. Five-field architecture preserved; B and S semantics unchanged (D-5 explicitly deferred).
2. A single impulse event still increments A monotonically (no negative A).
3. Zero-input trajectory: all fields non-increasing at rest (decay-only); no spontaneous
   formation (ZeroInputBaselineTest must keep passing).
4. Save/load round-trip bit-preserves all five fields + auxiliaries (timers, exposures,
   S). E, once added, joins this invariant.
5. NBT backward compatibility: v1–v3 records load with migration; unknown future versions
   quarantine (never crash).
6. Determinism: identical impulse sequences → identical trajectories (replay parity).
7. Telemetry gating: telemetry off ⇒ no allocation on the field path.
8. Clamps: A,M,D,B ∈ [0,4], S ∈ [0,1], E ∈ [0, Emax] (to be defined).
9. Spatial transport bounded stencil; no unbounded flux growth.
10. Cross-language parity (Python lab) where the parity test covers it.

## 13. Acceptance of this contract

Phases 2–5 must resolve D-1, D-2, D-3, D-4, D-7, D-8, D-9, D-10 within the semantics fixed
above. D-5 and D-6 are recorded but out of scope (D-6 resolves as a side effect). Any
change that cannot be justified against this contract is rejected.
