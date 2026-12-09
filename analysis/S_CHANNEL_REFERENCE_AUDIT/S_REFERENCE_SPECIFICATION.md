# S_REFERENCE_SPECIFICATION.md

**UTD-MARL — S-Channel Reference Specification**
Isolated audit location: `analysis/S_CHANNEL_REFERENCE_AUDIT/`
Status: read-only reconstruction. No production file was modified.

---

## 0. How to read this document

The specification is split into three **mutually non-substitutable** categories, exactly as required:

- **A. Theoretical specification** — what the project's own theory/comments say S *is* and *should do*.
- **B. Implementation specification** — what the Java and Python code *actually compute*.
- **C. Empirical specification** — what the archived telemetry *demonstrates*.

An implementation's behaviour is **not** treated as proof of the intended theory, and Python is **not** assumed equal to Java. Where the three disagree, the disagreement is recorded, not resolved.

Sources inspected (all read-only):

| Tag | File | Role |
|-----|------|------|
| J-FD | `src/main/java/com/utdmod/tension/FieldDerivative.java` | canonical dS / dA / dM / dD / dB, `computeFieldErosion`, `computeFieldOrganization`, `computeMemoryFormation` |
| J-SS | `src/main/java/com/utdmod/tension/SubstrateState.java` | `applyUnifiedFieldStep` (timers, burst EWMA, update ordering), `rampGate`, init |
| J-PS | `src/main/java/com/utdmod/tension/ParameterSet.java` | all production constants |
| J-CTX | `src/main/java/com/utdmod/tension/FieldStepContext.java` | gate-carrying context |
| P-ENV | `simulation_lab/mathSim/utd_marl_env.py` | MARL env; `_integrate_chunk`, `_ramp_gate` |
| P-SIM | `simulation_lab/utd_substrate_sim.py` | legacy V0 reference sim; `Params`, `make_params`, `step` |
| J-EXP | `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | `substrate_snapshot` schema |
| TELEM | `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/utd_experiments/*/experiment.jsonl` | 9 archived runs |
| DOC-PARITY | `simulation_lab/mathSim/JAVA_PYTHON_FIDELITY_AUDIT/*` | prior Jan-2026 parity audit (commit `78c0776`, superseded) |
| HARNESS | `analysis/S_CHANNEL_REFERENCE_AUDIT/harness/S_REFERENCE_TESTS.py` | this audit's isolated harness |

Where a claim cannot be uniquely reconstructed, it is marked **[INCOMPLETE]**.

---

## 1. Intended meaning of S (Category A)

Source: `J-FD` class javadoc, lines 67–68:

> *"S — structural resistance: grows with organisation, damaged by large external inputs, attenuates external input but not transport."*

Operationally S is the substrate's **resistance to new disturbance**: a slow, organisation-gated integrity that (a) accumulates only while the field is "organised" and calm, (b) is actively *damaged* by bursty input, and (c) feeds back to *attenuate* future external forcing of A via `effectiveExternal = external · (1 − sResistanceRho·S)` (`J-FD` A-head).

The legacy Python reference (`P-SIM` module docstring, line 51) states the *expected lifecycle*:

> *"S: near 0 in fresh regions; grows over sessions after M and D are established."*

**Theory vs implementation note.** The theoretical lifecycle claim ("grows over sessions after M and D are established") is a *weak* claim — it says M and D maturation is necessary. The implementation adds a **strong** requirement (a continuous stability window) that the theory narrative never mentions. This mismatch is developed in §12 and in `S_FAILURE_ANALYSIS.md`.

---

## 2. Neutral state and initialization (A / B)

- **A (theory):** S neutral is defined as the field-contract neutral, meaning "no structural resistance accumulated yet".
- **B (implementation):**
  - Java: `this.structuralResistance = 0.5; // field-contract neutral` (`J-SS` line 71); `ParameterSet.sNeutral = 0.5`.
  - Python MARL env: **divergent** — `init_structural: float = 0.0` (constructor default) and dataclass default `S: float = 0.0` (`P-ENV`). The env therefore starts S at **0.0**, not 0.5.
  - Legacy `P-SIM`: starts near 0 by design (docstring "near 0 in fresh regions").

**Consequence:** the two Python artefacts do **not** share a neutral. Java and the updated MARL env also differ at t=0 (0.5 vs 0.0). See `JAVA_PYTHON_PARITY_REPORT.md`.

---

## 3. Formation mechanism (B)

`J-FD` lines 241–256 (exact):

```java
double organisation = Math.min(M / (1.0 + M), D / (1.0 + D));
double impulse = ctx.discreteImpulse;
double impulseExcess = Math.max(0.0, impulse - parameters.sImpulseThreshold);
double impulseLoss = parameters.sImpulseGain * impulseExcess * impulseExcess;
double burstExcess = Math.max(0.0, ctx.burstEwma - parameters.sBurstRateThreshold);
double rateLoss = parameters.sBurstGain * burstExcess * burstExcess;
double organizationBuild = parameters.sBuildGain
        * organisation * ctx.stabilityFormationGate
        * ctx.coherenceGate * (1.0 - S);
double recenter = -(S - parameters.sNeutral) * parameters.sRecenterRate;
double dS = organizationBuild + recenter - impulseLoss - rateLoss;
```

So S has **four additive terms**: an organisation **build** (gated), a **recenter** pull toward 0.5, an **impulse damage** (quadratic above 0.06), and a **burst-rate damage** (quadratic above 0.04). Only `organizationBuild` can raise S above neutral.

---

## 4. Qualification conditions (B)

The build term is multiplied by **two production gates** computed in `J-SS.applyUnifiedFieldStep` (lines 262–342):

1. `stabilityFormationGate = rampGate(stabilityTimerSeconds, 120.0, 180.0)`
2. `coherenceGate = 1 / (1 + disorder)`

and `stabilityTimerSeconds` accumulates **only** while the four-condition predicate `stable` holds (where `prevA/prevM/prevD` are pre-step values and `burstEwma` is post-update):

```
stable ≡ (prevA ≥ 0.08) ∧ (prevA ≤ 1.0) ∧ (prevM ≥ 0.03) ∧ (prevD ≥ 0.05) ∧ (burstEwma < 0.04)
```

If `stable` is false, `stabilityTimerSeconds` is **reset to 0**. Therefore the build gate is **zero unless the conjunction holds continuously for 120 s of game time** (480 integration steps at dt = 0.25 s), then linearly ramps to 1.0 over a further 180 s.

`rampGate` (`J-SS` lines 352–358):

```java
if (timerSeconds < qualifySeconds) return 0.0;
return Math.min(1.0, (timerSeconds - qualifySeconds) / max(1e-6, rampSeconds));
```

`coherenceGate ∈ [0.5, 1]` because `disorder = computeFieldErosion(...)` is clamped to [0,1]; for an isolated unit with zero neighbours disorder = 0 → gate = 1.

---

## 5. Accumulation mechanism (B)

- Gain constant `sBuildGain = 0.0015` (`J-PS`).
- Multiplicative ceiling `(1 − S)` → asymptotic approach to S = 1.
- Organisation driver `min(M/(1+M), D/(1+D))` → S can only build when **both** M and D are non-trivial (the weaker of the two dominates).
- Because `1 − S` uses the pre-step S, and recenter pulls toward 0.5, the "pure build" growth rate at S = 0.5 is `0.0015 · organisation · gate · coherence · 0.5`.

Under the minimal qualifying input found by the harness (`external = 0.012/step`, sustained), S rose from 0.5 to a plateau of ≈ 0.623 over 2250 s — see Test B in `S_REFERENCE_AUDIT_FINAL_REPORT.md`.

---

## 6. Response to burst activity (B)

Two independent damage channels (both quadratic, asymmetric with the build):

| Channel | Constant | Threshold | Behaviour |
|---------|----------|-----------|-----------|
| `impulseLoss` | `sImpulseGain = 12.0` | `sImpulseThreshold = 0.060` | per-step instantaneous impulse damage |
| `rateLoss` | `sBurstGain = 1.5` | `sBurstRateThreshold = 0.04` | damage from the burst **EWMA** |

Burst EWMA (`J-SS`): `burstEwma += (impulse − burstEwma) · min(1, dt/5.0)`, α = 0.05.

**Critical numeric asymmetry:** the burst-rate threshold (0.04) is **below the single-block stone-break impulse (0.042)**. A single break moves the EWMA by only `0.042·0.05 = 0.0021`, but a *sustained* break cadence drives the EWMA toward 0.042 > 0.04, at which point `rateLoss > 0` **and** `stable` becomes false simultaneously. Thus moderate/high continuous activity both (i) prevents build and (ii) actively drives S *downward*. (Tests D and E demonstrate S driven to exactly 0.0.)

---

## 7. Decay and recentering (B)

The only "decay" of S is `recenter = −(S − sNeutral)·sRecenterRate`, with

```
sRecenterRate = 1.0 / (6.0 * 3600.0 / 0.25) ≈ 1.1574e-5  per step
```

i.e. the gap to 0.5 is closed exponentially with time-constant ≈ 6 h of game time. Test F confirms this is exact (`PASS`).

Note: recenter is a **pull toward neutral from both sides** — it is not "decay to zero". Combined with the damage channels, a disturbed substrate above 0.5 relaxes slowly down to 0.5; a substrate below 0.5 (driven down by burst damage) relaxes slowly up to 0.5. There is **no term that pulls S below neutral** other than the two damage channels.

---

## 8. Relationship with activation, memory, depth, coherence (B)

```
A  → gates the stability predicate (need 0.08 ≤ A ≤ 1.0) and drives M formation
M  → enters organisation = min(M/(1+M), D/(1+D)); prerequisite M ≥ 0.03 for stability
D  → enters organisation; prerequisite D ≥ 0.05 for stability
B  → does not enter dS directly (enters only via its effect on A/M/D)
S  → feeds back into A only: effectiveExternal = external·(1 − 0.6·S)
coherence = 1/(1+disorder), disorder from computeFieldErosion(A,B,D, stencil, external, transport)
burstEwma = EWMA of impulse; gates stability and drives rateLoss
```

So S is **downstream** of A/M/D (needs them for stability and organisation) and **upstream** of A (attenuates forcing). It does **not** feed M, D, or B directly.

---

## 9. Persistence characteristics (B)

- `J-SS`: `memoryTimerSeconds`, `stabilityTimerSeconds`, `burstEwma` are serialised (NBT) and restored; the **gates** (`stabilityFormationGate`, `coherenceGate`, `memoryFormationGate`) are recomputed transiently each step from the restored timers.
- S itself is persisted as a field.
- `ExperimentLogger.logSubstrateSnapshot` (`J-EXP`) writes per-chunk `substrate_snapshot` every 20 ticks (and per-step for diagnostic chunks), including `structural_resistance`, `memory_timer_seconds`, `stability_timer_seconds`, `burst_ewma`.
- **[INCOMPLETE]** The exact NBT key names / backward-compatibility initialisation of the *timers* were not re-verified in this audit; `AWE-3 / Defect A16` notes an unresolved class-E persistence anomaly (only region identities {1,2} reloaded). Not resolved here.

---

## 10. Expected response to sustained / intermittent / absent inputs (A → B)

| Input regime | Expected by theory narrative | Actual implementation behaviour (harness) |
|--------------|------------------------------|-------------------------------------------|
| **Absent** | S stays neutral | S = 0.5 exactly (Test A, PASS) — *unless* S was previously driven off neutral, in which case it recenters at ≈1.16e-5/step (Test F). |
| **Sustained, sub-threshold, qualifying** | S should grow "over sessions after M and D established" | S **forms** but only for input ≤ ~0.012/step held **continuously**; requires ≈697 s before `stable` first holds and ≈817 s before S>0.5 (Test B). |
| **Sustained, moderate (impulse ≥ 0.04)** | (unspecified) | S is **driven down to 0.0** by `rateLoss`; no build (Test D/E). |
| **Intermittent** | (unspecified) | Stability timer resets each pause; never reaches 120 s; **S inert** (Test C). |

---

## 11. Theoretical and implementation provenance of every parameter (A / B)

All S parameters come from `ParameterSet.java` (`J-PS`); their *provenance* is source-level (no derivation document was found for the S thresholds specifically):

| Parameter | Value | Source | Notes on provenance |
|-----------|-------|--------|---------------------|
| `sNeutral` | 0.5 | `J-PS` | "field-contract neutral" |
| `sBuildGain` | 0.0015 | `J-PS` | no derivation doc found |
| `sImpulseGain` | 12.0 | `J-PS` | quadratic impulse damage |
| `sImpulseThreshold` | 0.060 | `J-PS` | ≈ diamond-break scale |
| `sBurstGain` | 1.5 | `J-PS` | quadratic rate damage |
| `sBurstRateThreshold` | 0.04 | `J-PS` | **below single stone-break impulse 0.042** |
| `sBurstEwmaTauSeconds` | 5.0 | `J-PS` | α = 0.05 |
| `sRecenterRate` | 1/(6·3600/0.25) ≈ 1.157e-5 | `J-PS` | ~6 h game-time recenter |
| `sStabilityQualificationSeconds` | 120.0 | `J-PS` | sustained-stable requirement |
| `sStabilityRampSeconds` | 180.0 | `J-PS` | linear ramp |
| `sStableActivationMin` | 0.08 | `J-PS` | lower A window |
| `sStableActivationMax` | 1.0 | `J-PS` | upper A window |
| `sStableMemoryMin` | 0.03 | `J-PS` | |
| `sStableDepthMin` | 0.05 | `J-PS` | |
| `sResistanceRho` | 0.60 | `J-PS` | A attenuation |

Deprecated S fields still present but **unused in dS**: `sGrowthTimescale=2000.0`, `sDamageTimescale=50.0`, `sDamageThreshold=0.05`, `sDecayRate=0.00005`. They survive from an earlier formulation (the Jan-2026 `DOC-PARITY` audit shows the **legacy Python** still applied `sDecayRate` in dS; the current Java does **not**). This is a historical provenance residue, not an active term.

AWE-3 adds an optional additive term `gS` under `EndogenousCoupling`, but it is **disabled** by default (`UTDConfig.substrateEcologicalStructuralResistanceEnabled = false`).

---

## 12. Unresolved ambiguity or contradiction (A vs B vs C)

1. **Neutral-state contradiction across implementations.** Java neutral = 0.5; `P-ENV` initialises S = 0.0; `P-SIM` docstring says "near 0 in fresh regions". The three artefacts disagree on what "fresh" means.
2. **Theory-vs-implementation lifecycle mismatch.** The narrative ("grows over sessions once M and D are established") implies ordinary sustained play should eventually form S. The implementation additionally requires a **continuously-held** 120 s stability window with A ∈ [0.08,1] while burst < 0.04 — a regime ordinary discrete mining does not produce (Category C evidence). **[This is the central ambiguity.]**
3. **Threshold antagonism.** `sBurstRateThreshold (0.04) < single stone-break impulse (0.042)`, so the *act of qualifying* risks tripping the same threshold that blocks qualification and drives S down.
4. **Missing derivation.** No theoretical document was found that derives the S build/damage/threshold constants; they are implementation-defined. **[INCOMPLETE]** for §11 provenance.
5. **Provenance of the running JAR is incomplete** (`git_dirty=true`, `class_fingerprint_comparison=COMPARISON_NOT_POSSIBLE`, `provenance_complete=false`). The source read here is taken as authoritative but cannot be *proven* bit-identical to the running binary.

---

*End of S_REFERENCE_SPECIFICATION.md — theory (A), implementation (B) and empirical (C) kept separate; contradictions recorded, not silently resolved.*
