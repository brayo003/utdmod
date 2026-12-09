# JAVA_PYTHON_PARITY_REPORT.md

Java↔Python comparison of the S mechanism and its dependencies. Read-only; identically
initialised states and identical input sequences were used where the implementations permit.

Models compared:

- **J-REF** — this audit's faithful Java single-cell transcription
  (`FieldDerivative.computeUnified` + `SubstrateState.applyUnifiedFieldStep` + `ParameterSet`).
- **P-ENV** — faithful transcription of `simulation_lab/mathSim/utd_marl_env.py#_integrate_chunk`
  (the MARL environment), using `Params` from `simulation_lab/utd_substrate_sim.py`.
- **P-SIM** — legacy `utd_substrate_sim.py` single-cell `step` (V0 reference; superseded).

Parity classes: **Equivalent · Numerically different but functionally equivalent ·
Behaviourally different · Missing from one · Impossible to compare**.

---

## 1. Controlled parity run (identical input)

Constant `external = 0.05` per step, 3000 steps, both starting from A=M=D=B=S=0 (Python
neutral) with S neutralised only where noted. Final and max absolute intermediate differences:

| Variable | Java final | Python final | abs diff (final) | abs diff (max) | Class |
|----------|-----------:|-------------:|-----------------:|---------------:|-------|
| A | 0.418088 | 0.445419 | 0.027331 | **0.077384** | Behaviourally different (same direction) |
| M | 1.711314 | 1.893355 | 0.182041 | **0.399919** | Behaviourally different |
| D | 0.891815 | 2.625243 | 1.733428 | **2.208245** | **Behaviourally different (≈3× larger in Python)** |
| B | 0.793597 | 1.117744 | 0.324147 | **0.627847** | Behaviourally different |
| S | 0.066434 | 0.066434 | 0.000000 | 0.000000 | Equivalent **at this input** |
| burstEwma | 0.05 | 0.05 | 0.0 | 0.0 | Equivalent |
| stabilityTimer | 0.0 | 0.0 | 0.0 | 0.0 | Equivalent |

> **Important caveat on the S agreement.** S matched *bit-for-bit* only because at
> `external = 0.05` the burst EWMA reaches 0.05 ≥ 0.04, so in **both** models `stable` is
> false, `stabilityFormationGate = 0`, `organizationBuild = 0`, and S evolves purely through
> identical `recenter` and `rateLoss` terms. **This is coincidental agreement, not mechanism
> parity.** Where the gate is active (Java Test B), the Python model would diverge because its
> M/D/B differ by up to 2.2 absolute units.

---

## 2. Difference inventory (by required axis)

1. **Initialization — Behaviourally different.** Java S neutral = 0.5; `P-ENV`
   `init_structural = 0.0`, dataclass default `S = 0.0`; `P-SIM` "near 0".
2. **Update ordering — Equivalent.** Both update the burst EWMA before the stability test,
   compute the stability timer from pre-step A/M/D, and evaluate derivatives from the
   pre-step state.
3. **Time-step duration — Equivalent.** `dt = 0.25 s` (= `INTEGRATION_DT_SECONDS`) in both.
4. **Stability-timer progression — Equivalent.** `+dt if stable else 0`, identical predicate
   *shape* (but see ¶9 on the memory threshold that feeds it indirectly).
5. **Qualification logic — Equivalent in structure, threshold-divergent in one input.**
   Same `0.08 ≤ A ≤ 1.0`, `M ≥ 0.03`, `D ≥ 0.05`, `burst < 0.04`. However the **memory
   threshold** differs (`0.012` Java vs `0.02` Python), which changes *when* M forms and
   therefore whether `M ≥ 0.03` is met.
6. **Ramp-gate calculation — Equivalent.** `rampGate` is identical (120 s / 180 s).
7. **Coherence calculation — Equivalent for isolated cells**; both yield gate = 1 with no
   neighbours. For multi-cell cases the Java formula (`computeFieldErosion`) and the Python
   neighbour-laplacian formula are structurally similar but were **not** exhaustively
   compared — **Impossible to compare** without equal neighbourhood inputs.
8. **Memory & depth dependencies — Behaviourally different.** S depends on M and D through
   `organisation`; Python's M and D diverge from Java (D especially, ≈3×). No S parity is
   possible whenever the build gate is active.
9. **Burst measurement and decay — Equivalent.** Same α = 0.05, same threshold 0.04.
10. **Formation gain — Equivalent** (`sBuildGain = 0.0015`, same `organisation`, `(1−S)`).
11. **Structural-resistance loss — Equivalent** (same `sImpulseGain/Threshold`,
    `sBurstGain/RateThreshold`).
12. **Recentring — Equivalent** (same `sRecenterRate`).
13. **Numerical precision — Equivalent at the level measured** (differences above are
    structural, not floating-point noise).
14. **Clamping / boundary handling — Behaviourally different.** Java clamps A/M/D/B to
    `v2ClampMax = 4.0` (config-declared 1.5, effective 4.0); Python clamps to `p.clampMax`.
    Structurally equal, but the underlying variables reach different values.
15. **Persistence & state restoration — Impossible to compare.** Java timers are NBT-persisted;
    the Python env timers are in-memory only (episode-scoped). Different persistence semantics.

---

## 3. The single most consequential divergence: the D equation

- **Java** computes `dD` from the **depth ledger** (`depthLedgerActivationGain`, exposure
  EWMAs, organisation, extent, baseline — see `S_REFERENCE_EQUATIONS.md` §6).
- **Python MARL** (`utd_marl_env._integrate_chunk`) computes `dD` from the **legacy** form:
  `depth_growth = organization·actGate·(v3FieldDepthGain+depthGrowthGain)·growthFactor`
  plus a `coupling_d` term.

At `external = 0.05` this produced **D = 0.89 (Java) vs D = 2.63 (Python)**. Because S's
stability gate requires `D ≥ 0.05` and the build uses `min(M/(1+M), D/(1+D))`, the Python
environment reaches the S-relevant regime **far more easily** than production Java. Any MARL
conclusion of the form "S should have formed" is therefore **not transferable** to the live
game.

---

## 4. P-SIM (legacy V0) — additional divergences

- Hardcodes `stabilityGate = 1.0` and `coherenceGate = 1.0` ("single-cell, no lapse ⇒ assume
  stable").
- Uses `external` directly as the impulse (no burst EWMA path).
- Retained the deprecated `sDecayRate` term in dS that current Java no longer uses.

Class: **Behaviourally different / Missing from one.** `P-SIM` is a *more permissive* S than
production and must not be used as the reference.

---

## 5. What the Python MARL environment omits (with consequence)

| Omission / simplification | Consequence for research |
|---------------------------|--------------------------|
| Legacy D ledger (see §3) | D over-reported ⇒ S regime artificially reachable |
| `memoryFormationThreshold = 0.02` (vs 0.012) | M formation delayed relative to Java |
| Legacy B head coefficients | B trajectory differs ⇒ A susceptibility differs |
| S init 0.0 (vs 0.5) | Start state off-neutral; recenter pulls up, not down |
| No NBT persistence of timers | Episodes cannot inherit a partially-charged stability window |
| Single-agent local disorder = 0 | Coherence gate never attenuates in the isolated-cell analysis |

**Net: the Python MARL environment is a structurally similar but numerically non-equivalent
implementation of S.** It is *not* safe to treat Python S behaviour as evidence about Java S
behaviour, in either direction.

---

## 6. Bottom line

- Java and Python **agree** on the S *formula, gates, ramps, burst EWMA, and recenter*.
- They **disagree** on the quantities that decide *whether the gate fires* (M, D, B) and on
  the S neutral state.
- The apparent S "parity" in the controlled run is an artefact of an inactive gate.
- **Behaviourally different** is the correct classification for the S *system as a whole*;
  only the individual S equations are **Equivalent**.

---

*End of JAVA_PYTHON_PARITY_REPORT.md*
