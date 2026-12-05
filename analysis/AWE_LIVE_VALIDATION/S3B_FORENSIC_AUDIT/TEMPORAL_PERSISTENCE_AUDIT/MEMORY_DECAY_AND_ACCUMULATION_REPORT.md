# MEMORY DECAY AND ACCUMULATION REPORT
## S3-B Forensic Audit — Phase C (and Phase D activation timing)

---

## 1. Memory equation (verified from source)

`FieldDerivative.java:106–130` (identical campaign `6a997755` ↔ HEAD `a63713ef` on the
uncoupled path):

```
dM = saturation + forgetting + anti-diffusion + diffusionM

saturation = (1 − M/Mmax) × memoryFormation(A, D) × (0.30 + 0.70×peakStrength) × gate
memoryFormation(A, D) = 0.02 × (A−0.02)/(1+(A−0.02)) × (1 + 0.8×min(1, D̂))
                     [zero unless A > 0.02]

forgetting = −0.4 × [0.0002/(1 + 0.8×D)] × M × [2+3(1−A)] × [0.3+0.7(1−(M/2)²)]
```

Isolated chunk (zero Laplacian): peakStrength = 0, so formation is multiplied by 0.30.

## 2. Accumulation audit

| Question | Answer | Evidence |
|---|---|---|
| Mining → memory | **Indirectly only.** Mining injects A impulses; M forms only if A is sustained ≥ 0.02 for ≥ 10 s. A single stone impulse (0.042 × multiplier) produces dA ≈ 0.0044 — below the 0.02 threshold. Sustained mining (≥ ~1 block per 5-tick step, or diamond ore) can raise A above 0.02 and start formation. | Source: `ChunkTensionManager.addMiningTension`, `FieldDerivative.computeMemoryFormation`, `SubstrateState.applyUnifiedFieldStep` (qualification timer). **Historically observed: 531 mining events produced no memory anywhere.** |
| Forestry → memory | Same mechanism; impulse 0.0085 (mature tree) even smaller. Single trees cannot form memory in isolation. | Source: `addForestryTension`. Historical: 2,840 forestry events → M = 0. |
| Other disturbances → memory | Movement (0.0015/event), exploration, combat, ritual, sleep-relief (negative) — all via the same activation gate. | Source: `ResearchPerturbationBridge.applyLocalPerturbation` |
| Additive? | Formation is additive per step but **saturating** via (1 − M/Mmax). | Equation above |
| Depends on A? | Yes, multiplicatively (gate + drive + shape). | Equation above |
| Depends on D? | Yes, both ways: D **accelerates formation** (retention gain) and **slows decay** (1/(1+0.8D) factor, up to 2.6× at D=2). | Equation above |
| Can M rise without new disturbance? | Only while A ≥ 0.02 remains sustained; A decays in seconds, so no. After input stops, M monotonically decays. | Simulator-verified |
| Continuous decay? | Yes, every step, unconditionally (gate affects formation only, not forgetting). | Equation above |
| Decay depends on A/M/D/S? | A (activity factor 5 at A=0 → 2 at A≥1: memory decays *fastest when the chunk is quiet*), M (shape factor), D (retention). Not S, not environment. | Equation above |
| Minimum floor? | 0 (clamped). No floor above zero. | `SubstrateState.applyUnifiedFieldStep` |
| Can M be reset? | Only by decay; no discrete reset. | Source |
| Persisted across save/reload? | Yes (full NBT persistence incl. qualification timer). | `ChunkTensionData.writeNbt/fromNbt` |
| Transported between chunks? | Only weak spatial sharpening/diffusion of the M field (gains 0.15×formationGain anti-diffusion, 0.25×0.002 diffusion). Memory does not flow as a conserved quantity. | `FieldDerivative.java:113–120` |

## 3. Half-life (nonlinear, verified numerically)

The decay is **not pure exponential**: the activity factor, M-shape factor, and D-retention
all vary along the trajectory. Equivalent measures (production-integrator reconstruction,
campaign parameters):

| Initial condition | M₀ | t(M→0.5·M₀) | t(M→0.25·M₀) | t(M→0.1·M₀) | t(M→0.05·M₀) |
|---|---:|---:|---:|---:|---:|
| Small M, D=0, A=0 (pure rest) | 0.10 | 434.8 s | 1,000 s | 1,670 s | 2,070 s |
| After 100-block burst (D=0.04) | 0.098 | 881 s | 1,335 s | 1,929 s | 2,376 s |
| After near-total excavation (D≈2) | 1.987 | ≈815 s* | ≈1,700 s | 3,600 s | 4,300 s |

*The large-M case decays through a changing shape factor; the numbers are the exact crossings
from the logged trajectory (`LONG_TERM_STATE_TRAJECTORIES.csv`).

**In in-game units: memory half-life ≈ 0.36–0.8 in-game days (7–16 minutes of game time).**

The source comment "memory half-life ~12 min at rest" (`ParameterSet:226`) is consistent with
the D-elevated case.

## 4. Time above the ecological memory threshold

The vegetation gate uses *semantic* memory M/(1+M) ≥ 0.04, i.e. **raw M ≥ 0.04167**
(`VegetationEstablishment.MIN_MEMORY`, verified). Time for M to fall below 0.0417:

| Disturbance | M peak | Time above 0.0417 (game s) | in-game days |
|---|---:|---:|---:|
| 100-block burst (25 s at 4 blocks/s) | 0.098 | **985 s** | **0.82** |
| Near-total excavation (22,118 blocks) | 1.987 | **4,585 s** | **3.82** |

After that, ecological establishment is permanently memory-ineligible until new sustained
disturbance re-forms M.

## 5. Phase D — activation timing (for contrast)

| Event | Time to peak A | t(10% of peak) | Return to baseline |
|---|---|---|---|
| Single stone impulse | 1 step (0.25 s) | — | A never exceeds ~0.004; decays below 1e-4 within ~30 s |
| 100-block sustained burst | ~3 s | 20.3 s | A ≈ 0 within ~60 s |
| Near-total excavation | ~1.5 s (equilibrium ~1.57) | 10.3 s | seconds after last block |

Activation returns to baseline **while M and D remain elevated** (by construction: M decays
over ~minutes, D over ~days, A over ~seconds). The observed half-peak time at the historical
mining chunk (-24,-13) was 325 ticks (16 s game), consistent with the reconstructed
dissipation once the sparse impulse rate is accounted for.

## 6. Historical campaign observations (CONFIRMED)

- **M = 0.00000 for all 266 chunks, for the entire 88-day campaign.**
- Max A anywhere: 0.0194 (chunk -24,-13) — below the 0.02 memory-formation threshold.
- The memory subsystem never engaged. All memory *persistence* numbers in this audit are
  mathematical reconstructions; the campaign provides no observed memory decay curve.

## 7. Answer to "does memory accumulate from repeated disturbances"

From `INTER_EVENT_INTERVAL_ANALYSIS.csv` (5 × 100-block bursts, 4 blocks/s):

| Interval | Peak M | Peak D | Regime |
|---|---:|---:|---|
| 1 in-game min | 1.052 | 0.365 | full accumulation |
| 5 in-game min | 1.075 | 0.378 | full accumulation |
| 30 in-game min | 0.959 | 0.384 | full accumulation |
| 1 in-game hour | 0.750 | 0.372 | strong accumulation |
| 6 in-game hours | 0.454 | 0.321 | partial accumulation |
| 1 in-game day | 0.169 | 0.172 | partial accumulation |
| 7 in-game days | 0.101 | 0.043 | isolated events |
| 30 in-game days | 0.100 | 0.040 | isolated events |

The substrate treats events as cumulative for intervals up to **~6 in-game hours** and as
isolated events at intervals ≥ **~1 in-game day** (a single burst forms M ≈ 0.10 which decays
below 0.04 within ~16 min). The effective forgetting interval for memory is ~30 in-game
minutes to 1 in-game day; for depth it is longer (~1 in-game day, since D decays more slowly).
