# Phase 7 — Claim Verdicts
## Run 2026-10-24T23-47-31

Verdict codes: VERIFIED | PARTIALLY VERIFIED | CONTRADICTED | NOT TESTED | NOT DETERMINABLE

---

## Claim 1: Real gameplay events reach the intended production entry point.

**Verdict: VERIFIED**

Evidence: `TensionEvents.java` registers `PlayerBlockBreakEvents.AFTER` which routes directly to `ResearchPerturbationBridge`. 874 MINING and 2940 MOVEMENT perturbations appear in the JSONL, each timestamped to specific ticks and chunks. The telemetry confirms events traveled from Minecraft hook → bridge → impulse storage.

Confidence: HIGH

---

## Claim 2: The intended general impulse is applied exactly once.

**Verdict: PARTIALLY VERIFIED**

Evidence: `addInstantaneousImpulse()` accumulates with `Double::sum`. `consumeInstantaneousImpulse()` removes and returns the value atomically at integration time. Movement impulse magnitudes are correctly logged and appear once per perturbation event.

Counterevidence: Mining impulse magnitude = 0.0 in all telemetry records; the actual impulse via `addMiningTension()` is unlogged. Cannot verify mining impulse application count from telemetry. A secondary fallback path in `TensionServerTick.trackPlayerMovement()` could double-inject for bots with disabled perturbation types, though no confirmed instance of this was found in this run.

Confidence: MEDIUM

---

## Claim 3: The production equations update the state according to their declared rules.

**Verdict: PARTIALLY VERIFIED**

Evidence: Python reimplementation of `FieldDerivative.computeUnified()` passes 8/8 independent fixtures. Observed chunk trajectory (A peaks, decays, memory accumulates, depth grows slowly) is consistent with the implemented equations.

Counterevidence: `v2ActivationDecay=0.45` is documented as the activation decay parameter but is not used in the equation. Documentation and configuration are inconsistent with the actual dissipation expression. `substrate_field_depth_decay` in config (1×10⁻⁴) differs from the ParameterSet default (2×10⁻⁵) used at runtime.

Confidence: MEDIUM

---

## Claim 4: The state remains within intended bounds.

**Verdict: PARTIALLY VERIFIED**

Evidence: No values exceed v2ClampMax=4.0. No non-finite values detected. Max observed A=1.013, max M=1.728, max D=1.516, all well below 4.0.

Counterevidence: Field depth reached 2.56 (cover sheet), exceeding `configured_substrate_clamp_max=1.5`. The operative clamp (4.0) was respected, but the config-advertised limit was not. Whether 2.56 is "intended" depends on which parameter the documentation refers to.

Confidence: HIGH (for operative clamp); LOW (for config-stated clamp)

---

## Claim 5: Memory responds to activity and recovers as designed.

**Verdict: PARTIALLY VERIFIED**

Evidence: Memory is 0 at tick 20, remains 0 until A crosses 0.02 (tick ~1567), then rises continuously to 1.728 by tick 30000. Memory is correctly gated by the activation threshold. Memory does not recover (decay) noticeably during the run — consistent with the slow decay rate (0.0002).

Counterevidence: Recovery behavior untested because the run does not include a long zero-input relaxation phase. The deprecated `v2MemoryDecay=0.001` field exists but is unused; the operative decay is 0.0002 via `computeMemoryDecayRate()`.

Confidence: MEDIUM

---

## Claim 6: Spatial transport changes neighboring chunks.

**Verdict: PARTIALLY VERIFIED**

Evidence: 339 unique chunks appear in the JSONL despite all perturbations targeting only chunk (15,-2). Transport values are non-zero in recorded snapshots. Neighboring chunks show elevated activation. `SubstrateTransport.computeIncoming()` is implemented correctly (reads from snapshot, not post-update state).

Counterevidence: Telemetry does not log individual transport events. Cannot rule out that neighbor chunk activity is caused by baseline drift rather than transport from (15,-2). A definitive transport test requires a chunk with confirmed zero direct input that nevertheless changes state.

Confidence: MEDIUM

---

## Claim 7: The system distinguishes ordinary activity from exceptional disturbance.

**Verdict: PARTIALLY VERIFIED**

Evidence: Two STRAINED regions formed (T(x) ≥ 0.35 threshold). Pre-perturbation state was STABLE (T(x) near zero). The system correctly classified the perturbed chunk differently from unperturbed chunks.

Counterevidence: FRACTURED and DECOUPLED thresholds were not crossed. The experiment did not push the system to higher disturbance levels, so the upper classification bands are untested.

Confidence: MEDIUM

---

## Claim 8: Interpretation scores remain differentiated rather than constantly saturating.

**Verdict: PARTIALLY VERIFIED**

Evidence: ecological_stress does vary above its resting value (~0.55) during high-activity periods. Weather was triggered once by the threshold condition. Two regions maintained distinct STRAINED classification from the rest of the world.

Counterevidence: Most interpretation scores cluster very tightly near resting values across 15,879 sampled snapshots. corridor_strength = 0.0 throughout. The compression from raw state (A peaked at 1.0) to interpretation scores (ecological_stress peaked ~0.58) is severe. The scores are technically differentiated but the range is narrow.

Confidence: MEDIUM

---

## Claim 9: Gameplay intents correspond to meaningful state conditions.

**Verdict: PARTIALLY VERIFIED**

Evidence: Weather intent `START_RAIN` fired when `aggregated stress with moderate stability` was detected — this is a real threshold condition computed from interpretation scores. The condition was genuinely met at that point in the run.

Counterevidence: The dominant actuator intent was `THRESHOLD_NOT_MET` throughout most of the run. Most chunks most of the time did not trigger action. Whether the threshold values produce "meaningful" distinctions is a design question beyond pure verification.

Confidence: MEDIUM

---

## Claim 10: Actuators cause actual gameplay changes.

**Verdict: PARTIALLY VERIFIED**

Evidence: resource_regeneration produced ~2,654 block placements (0.83% of invocations). settlement_structure produced ~391 placements (0.12%). weather_regional triggered one rain event. mob_behavior modified 36,655 mob attributes (11.5%).

Counterevidence: grass_wear produced zero world changes (0/317,672). village produced zero world changes (0/317,672). particle_visual's 317,672 "successes" are packet dispatches with no human receiver. Total genuinely verified world changes: ≤3,046 of 1,913,503 invocations (0.16%).

Confidence: MEDIUM

---

## Claim 11: Visual effects are visible and spatially appropriate.

**Verdict: NOT DETERMINABLE FROM AVAILABLE DATA**

Evidence: Particle packets were sent.

Counterevidence: No human Minecraft client was connected. Visibility cannot be determined from server-side telemetry. The spatial appropriateness of particle positions cannot be verified without client-side observation.

Confidence: N/A

---

## Claim 12: The state persists for its intended duration.

**Verdict: PARTIALLY VERIFIED**

Evidence: Memory persisted for 28,000+ ticks after first formation. Depth rebuilt and reached 0.63 by tick 30000 despite an intermediate collapse to zero. Baseline maintained elevated values throughout.

Counterevidence: "Intended duration" is parameter-dependent and not precisely defined in the documentation. Cannot test persistence beyond the 30,414-tick run window.

Confidence: MEDIUM

---

## Claim 13: The state survives save and reload.

**Verdict: NOT TESTED**

Evidence: ChunkTensionData serialization code is present and includes D1/D2/D3 robustness fixes.

Counterevidence: Run ended by server_stop; no reload event in this experiment.

Confidence: N/A

---

## Claim 14: The system supports stable or organized regions, not only disturbance.

**Verdict: PARTIALLY VERIFIED**

Evidence: Two persistent STRAINED regions at run end, mean tension 0.46 and 0.38. Region membership remained relatively stable from tick 24000 to 30414. The substrate maintained a quasi-steady memory-dominated plateau rather than decaying to baseline.

Counterevidence: Both regions formed around the single perturbed chunk (15,-2). True autonomous spatial self-organization would require multiple independent foci. Whether the observed region structure is "organization" or simply the footprint of a single bot is debatable.

Confidence: MEDIUM

---

## Claim 15: The telemetry is adequate to reproduce and evaluate the experiment.

**Verdict: PARTIALLY VERIFIED**

Evidence: Full JSONL (799MB) captures all perturbation, substrate, and actuator records. Configuration fully logged. Substrate state trajectory is reconstructible from snapshots.

Counterevidence: Mining impulse magnitudes missing. git_commit=unknown. Working tree dirty. Substrate snapshots in ZIP are sampled. Actuator success definitions inconsistent. Cannot fully close the input→state→effect loop from telemetry alone.

Confidence: MEDIUM

---

## Claim 16: The experiment is reproducible from the repository and recorded configuration.

**Verdict: NOT DETERMINABLE FROM AVAILABLE DATA**

Evidence: Configuration fully recorded. Bot seed recorded (0). Substrate determinism noted.

Counterevidence: git_commit=unknown; working tree dirty. Ecology block mutations and TTL pruning use wall-clock time (explicitly noted as non-deterministic). Source revision unknown. Cannot guarantee reproduction.

Confidence: LOW

---

## Summary Table

| # | Claim | Verdict | Confidence |
|---|---|---|---|
| 1 | Events reach production entry point | VERIFIED | HIGH |
| 2 | Impulse applied exactly once | PARTIALLY VERIFIED | MEDIUM |
| 3 | Equations implement declared rules | PARTIALLY VERIFIED | MEDIUM |
| 4 | State within intended bounds | PARTIALLY VERIFIED | HIGH/LOW |
| 5 | Memory responds and recovers | PARTIALLY VERIFIED | MEDIUM |
| 6 | Spatial transport changes neighbors | PARTIALLY VERIFIED | MEDIUM |
| 7 | Distinguishes ordinary vs exceptional | PARTIALLY VERIFIED | MEDIUM |
| 8 | Interpretation scores differentiated | PARTIALLY VERIFIED | MEDIUM |
| 9 | Intents correspond to state conditions | PARTIALLY VERIFIED | MEDIUM |
| 10 | Actuators cause world changes | PARTIALLY VERIFIED | MEDIUM |
| 11 | Visual effects visible | NOT DETERMINABLE | N/A |
| 12 | State persists intended duration | PARTIALLY VERIFIED | MEDIUM |
| 13 | State survives save/reload | NOT TESTED | N/A |
| 14 | Supports organized regions | PARTIALLY VERIFIED | MEDIUM |
| 15 | Telemetry adequate for reproduction | PARTIALLY VERIFIED | MEDIUM |
| 16 | Experiment reproducible | NOT DETERMINABLE | LOW |

**Verdicts: 1 VERIFIED, 11 PARTIALLY VERIFIED, 2 NOT DETERMINABLE, 2 NOT TESTED, 0 CONTRADICTED.**
