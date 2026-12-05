# Ecological Dynamics Derivation — Substrate-Coupled Succession

Status: **DESIGN DERIVATION** (mathematics of the proposal; no production code changed)
Recorded: 2026-12-04
Companion: `ECOLOGICAL_ARCHITECTURE_REDESIGN.md`
Evidence tags: `[SOURCE]`, `[DERIVATION]`, `[OBSERVATION]`, `[DESIGN]` as defined there.

> All simulations in §9 are **design simulations of the proposed equations**, not production
> evidence. They used a Python reimplementation of the proposal; no Java class was executed and no
> Minecraft run was launched. The deployed baseline's own numbers are quoted only as
> `[OBSERVATION]` and are labelled as such.

---

## 1. Symbols

| Symbol | Meaning | Domain |
|---|---|---|
| `U` | normalized disturbance energy for one step (`weight/REFERENCE`, capped) | `[0, 2.0]` |
| `H` | leaky disturbance history | `[0,1]` |
| `D` | recoverable structural scar | `[0,4]` |
| `R` | recovery ladder | `[0,4]` |
| `P` | biological capital | `[0,1]` |
| `S_e` | ecological resilience | `[0,1]` |
| `A, M, D_sub, E, S_sub` | substrate activation, memory, field depth, extent, structural resistance | as source |
| `χ` | susceptibility modifier | `[0.5,1.5]` |
| `P_max` | carrying capacity | `[P_min,1]` |
| `S*` | resilience target | `[0,1]` |
| `q` | recovery gate | `[0,1]` |
| `Δt` | local step interval | seconds |

Normalized substrate inputs `[DESIGN]`:

```
Â = A/(1+A)          M̂ = M/(1+M)          D̂ = D_sub/(1+D_sub)
```

`E` and `S_sub` are already in `[0,1]` in the source (`SubstrateState.java:268-279`; `S` clamped in
the field step).

---

## 2. Modifier equations

`[DESIGN]`

```
χ   = clamp(1 + α_A·Â + α_E·E − α_S·S_e − α_D·D̂ − α_M·M̂, 0.5, 1.5)      (2.1)
P_max = clamp(P0 + a_M·M̂ + a_D·D̂ − a_E·E, P_min, 1)                     (2.2)
S*  = clamp(s0 + s_P·P + s_M·M̂ + s_D·D̂ + s_S·S_sub − s_H·H − s_E·E, 0, 1) (2.3)
```

Properties used below:

- `χ ∈ [0.5,1.5]` by construction; it is continuous and monotone in each input.
- `P_max ∈ [P_min,1]` with `P_min=0.05>0`; `P_max` is monotone increasing in M and D_sub, decreasing
  in E.
- `S* ∈ [0,1]`; monotone increasing in P, M, D_sub, S_sub, decreasing in H and E.

These are the only substrate→ecology edges. No other source variable is read.

---

## 3. State equations

`[DESIGN]` For one local step of length `Δt`:

### 3.1 Disturbance history

```
H' = H·e^(−Δt/τ_H) + (1−H)·(1 − e^(−η_H·U))                              (3.1)
```

This is a convex combination of the decayed history and `1`, hence `H' ∈ [0,1]` whenever
`H ∈ [0,1]`. In continuous form (`Δt→0`, `U` a rate):

```
dH/dt = −H/τ_H + (1−H)·η_H·U                                             (3.2)
```

### 3.2 Damage

```
ΔD = (1 − D/4)·[1 − exp(−U·(κ_u + κ_h·H)·χ·(1 − ρ_e·S_e))]                (3.3)
D' = clamp(D + ΔD, 0, 4)
```

`ΔD ≥ 0`; the factor `(1−D/4)` vanishes at `D=4`, so `D` cannot exceed 4. The exponential is the
unique bounded saturating response with `ΔD→0` as `U→0` and `ΔD→(1−D/4)` as `U→∞`.

The history term `κ_h·H` is the **memory of past disturbance**: the same event does more damage to
already-disturbed ground. This is the mechanism that makes repeated events accumulate superlinearly
at first and then saturate.

### 3.3 Recovery gate

```
q = clamp(1 − H/H_q, 0, 1)                                                (3.4)
```

Recovery is fully suppressed while `H ≥ H_q` and linearly restored below it. This replaces the
inert `recoveryQualified()` patch (`SuccessionModel.java:236`, zero production call sites) with a
continuous, state-based gate.

### 3.4 Biological capital

```
P' = clamp(P + κ_P·q·(P_max − P)·Δt − κ_L·U·P, 0, 1)                     (3.5)
```

- Growth is logistic toward `P_max` with rate `κ_P`.
- Disturbance destroys capital in proportion to `U` and current `P`.
- Because `P_max ≥ P_min > 0`, capital can always regrow once `q>0`; there is no absorbing barren
  state.

### 3.5 Scar repair

```
D' = clamp(D − κ_D·q·P·D·Δt, 0, 4)                                       (3.6)
```

First-order in `D` (proportional repair), gated by `q` and capital `P`. At `D=0` repair is zero;
at `D>0` it is strictly negative when `qP>0`, so `D` cannot increase during recovery.

### 3.6 Recovery ladder

```
R' = clamp(R + κ_R·q·P·(1 − R/4)·Δt, 0, 4)                               (3.7)
```

`R` advances only through the gate; `(1−R/4)` bounds it. On renewed disturbance `R` is reset to 0
(§3.7), matching the existing "renewed disturbance interrupts recovery" semantics
(`SuccessionModel.java:402-403`).

### 3.7 Event reset

```
if U > 0:
    R ← 0
    P ← P·(1 − κ_L·U)          (already in 3.5)
    H ← H'                     (3.1)
```

### 3.8 Resilience

```
S_e' = clamp(S_e + (S* − S_e)·(1 − e^(−Δt/τ_S)), 0, 1)                   (3.8)
```

This is a first-order relaxation to a **bounded target**, not an additive ratchet. It replaces the
current `S_e ← S_e + increment·0.08` (`SuccessionModel.java:425`) that drives stability to 1.0.

### 3.9 Stage

`[SOURCE]` Stage remains a pure function of `D`/`R` via the existing `degradationStageFor` and
`recoveryStageFor` threshold functions (`SuccessionModel.java:260-299`). No threshold is changed.

---

## 4. Timescales

`[DERIVATION]` With the proposed parameters:

| Process | Law | Time constant / e-fold |
|---|---|---|
| History decay | `e^(−Δt/τ_H)` | `τ_H = 90 s` |
| Capital regrowth | `κ_P(P_max−P)` | `1/κ_P = 45 s` |
| Scar repair | `κ_D·q·P·D` | `1/(κ_D·q·P) ≈ 107 s` at `q=1, P=0.42` |
| Recovery ladder | `κ_R·q·P·(1−R/4)` | `1/κ_R = 20 s` near `R=0` |
| Resilience | `e^(−Δt/τ_S)` | `τ_S = 30 s` |

At the observed local cadence (mean 15.85 ticks, median 16 ticks → `1.262 steps/s`,
`[OBSERVATION]` session-00), `Δt ≈ 0.79 s` per step. The design simulations used `Δt = 0.8 s`.

---

## 5. Equilibria

### 5.1 Quiet equilibrium

`[DERIVATION]` Set `U=0`. Then `H→0`, `q→1`, and:

```
P* = P_max = clamp(P0 + a_M·M̂ + a_D·D̂ − a_E·E, P_min, 1)
D* = 0
R* = 4  (then the existing completion rule resets R=0 and sets HEALTHY)
S_e* = S* = clamp(s0 + s_P·P* + s_M·M̂ + s_D·D̂ + s_S·S_sub − s_H·0 − s_E·E, 0, 1)
```

The quiet equilibrium is healthy but **not necessarily pristine**: legacy `E` lowers `P*` and
`S_e*`, so a heavily stripped landscape recovers to a lower condition. This is property E.

### 5.2 Sustained-pressure equilibrium

`[DERIVATION]` For constant event rate `U` (continuous form, eq. 3.2):

```
H* = η_H·τ_H·U / (1 + η_H·τ_H·U)                                         (5.1)
```

With `η_H=1.5`, `τ_H=90`, `U=0.1489` (one average tree):

```
H* = 1.5·90·0.1489 / (1 + 1.5·90·0.1489) = 20.10 / 21.10 = 0.953
```

Since `H* = 0.953 ≫ H_q = 0.30`, `q*=0`: **sustained delivery suppresses recovery entirely**. The
scar then accumulates until the `(1−D/4)` factor saturates it.

The threshold rate below which recovery can still operate is:

```
U_q = H_q / (η_H·τ_H·(1 − H_q)) = 0.30 / (135·0.70) = 3.17e−3                  (5.2)
```

This is a *rate* in the same normalized units as `U` per second. Any realistic event delivery
exceeds it, which is why property C (structural persistence) holds under pressure and property D
(real recovery) requires a genuine quiet period.

### 5.3 Boundedness

`[DERIVATION]`

- **H**: eq. 3.1 is a convex combination of two values in `[0,1]` (the decayed `H` and `1`), so
  `H' ∈ [0,1]`.
- **D**: `ΔD ≥ 0` and `ΔD = 0` at `D=4`; repair is `−κ_D q P D Δt ≤ 0`, and `D'≥0` because the
  repair magnitude is at most `D` for finite `Δt` and `κ_D q P Δt ≤ 1` under the step budget. If a
  larger step is supplied, the clamp enforces `[0,4]`.
- **P**: growth term is `κ_P q (P_max−P)Δt`, which points toward `P_max`; loss term is
  `κ_L U P ≥ 0`; clamp enforces `[0,1]`.
- **R**: growth `κ_R q P (1−R/4)Δt ≥ 0` and vanishes at `R=4`; reset sets 0; clamp enforces `[0,4]`.
- **S_e**: eq. 3.8 is a convex combination of `S_e` and `S*`, both in `[0,1]`, so `S_e'∈[0,1]`.

Therefore the closed state vector `(H,D,R,P,S_e)` is forward-invariant in
`[0,1]×[0,4]×[0,4]×[0,1]×[0,1]`. The 200,000-step randomized test in §9.5 recorded zero
violations.

---

## 6. Property proofs

### A. Isolated disturbance does not shatter the unit

`[DERIVATION]` For one tree, `U = 1.0/6.0 = 0.1667`. Starting from `D=0`, `H=0`, and the default
substrate state used in the design simulation (`A=0, M=0.2, D_sub=0.05, E=0, S_sub=0.5`):

```
Â=0, M̂=0.1667, D̂=0.0476
χ = 1 + 0 − 0.30·0.5 − 0.20·0.0476 − 0.15·0.1667 = 0.8155
ΔD = 1 − exp(−0.1667·1.2·0.8155·(1 − 0.5·0.5))
   = 1 − exp(−0.1223) = 0.1151
```

The design simulation measured a peak `D = 0.1150` (rounding), below the first degradation
threshold `1.0`. One tree cannot reach `SEVERELY_DEGRADED` (threshold 3.0). This is the intended
"isolated disturbance is visible but not catastrophic" behaviour.

### B. Repeated events accumulate

`[DERIVATION]` While `H > H_q`, `q=0`, so repair is zero and each event adds

```
ΔD_k = (1 − D_k/4)·[1 − exp(−U·(κ_u + κ_h·H_k)·χ·(1 − ρ_e·S_e))]
```

The `(1−D/4)` factor makes the increments decrease as `D` rises but remain positive until `D=4`.
A sequence of `n` events therefore reaches any `D<4` in finite `n`. The design simulation at
`0.14 trees/s` (one average tree every 9 local steps) reached `D≥3` after 22 trees / 158 s. This is
the qualitative repair of the deployed model, where the per-event gain `0.1489` was smaller than
the recovery drain `0.1598` and *no* periodic delivery with `T≥2` could accumulate
(`S3B_REACHABILITY_ANALYSIS.md`).

### C. Structural persistence

`[DERIVATION]` From §5.2, any sustained rate above `U_q=3.17e−3` holds `H>H_q` and therefore
`q=0`; eq. 3.6 then gives `D'=D`, so the scar does not decay while pressure persists. Legacy `E`
additionally lowers `P_max` (eq. 2.2), so even after pressure stops the repair rate `κ_D q P D` is
smaller. The design simulation confirms slower recovery at `E=0.8` (§9.4).

### D. Real recovery

`[DERIVATION]` After the last event, `H` decays exponentially with `τ_H=90 s`; within
`τ_H·ln(H_q/H_0)` seconds `q>0`. Then `P→P_max>0` and `D` decays as `κ_D q P D`, which is
first-order and reaches any `ε>0` in finite time. `R` advances to 4 and the existing completion
rule sets `HEALTHY`. The design simulation reached `D<1` at 6,912 ticks after a 30-tree burst
(normal substrate) and fully recovered to `D≈0`.

### E. Quiet-period history matters but is not permanent

`[DERIVATION]` `H` is a leaky integrator, so the *duration* and *recency* of quiet matter: a short
quiet after heavy disturbance leaves `H` above `H_q` and delays recovery, while a long quiet erases
`H`. `E` is monotone and never decays, so cumulative physical removal permanently lowers `P_max` and
`S*` — but only to the bounded floor `P_min=0.05`, not to zero. Thus history is remembered, but the
system is not permanently dead.

### F. Bounded stability, no ratchet

`[DERIVATION]` Eq. 3.8 is a contraction toward `S*∈[0,1]`. Unlike the deployed
`S_e ← S_e + increment·0.08` (`SuccessionModel.java:425`), there is no term that can push `S_e`
above 1 or keep it there independently of the substrate. A quiet period raises `S_e` only to `S*`,
which is itself lowered by `H` and `E`; a new disturbance lowers `S*` through `−s_H·H` and the
relaxation follows. The deployed armouring observation — live `S_e=0.0667 ≈ 0.1667·(1−0.6·0.9989)`
— cannot occur because `S_e` is no longer an accumulator.

### G. Locality

`[DERIVATION]` The state is keyed by `(world, chunk)` and `U` is the energy delivered to that chunk.
Neighbour terms are bounded by `NEIGHBOUR_INFLUENCE_MAX` and gated to undisturbed healthier ground
(`SuccessionModel.java:376-389`), so a disturbance cannot strip an unrelated chunk. The only
non-local terms are explicit, bounded diffusion of propagules and disturbance.

### H. No runaway collapse

`[DERIVATION]` All five state variables are forward-invariant (§5.3). `P_min>0` guarantees
`P_max≥P_min` and thus a positive recovery rate whenever `q>0`. `q` becomes positive in finite time
after the last event because `H` decays exponentially. Therefore the system always leaves the
damaged state after a finite quiet period; there is no absorbing collapse. The `D≤4` cap and the
`S_e∈[0,1]` cap bound the response.

---

## 7. Coupling-loop analysis

### 7.1 Ecology → substrate

`[SOURCE]` `EndogenousCoupling` adds at most

```
ΔM ≤ 4.0e−4 · F_M · (1 − M/M_max)      per 0.25 s step
ΔD ≤ 4.0e−5 · F_D · (1 − D/D_max)      per 0.25 s step
ΔS ≤ 2.0e−4 · F_S · (1 − S)            per 0.25 s step (optional, disabled by default)
```

(`EndogenousCoupling.java:62-76,128-198`). `F_M, F_D, F_S ∈ [0,1]`.

### 7.2 Substrate → ecology

`[DERIVATION]` The partial derivatives of the modifiers are bounded:

```
|∂χ/∂M̂| ≤ α_M = 0.15       |∂χ/∂D̂| ≤ α_D = 0.20
|∂P_max/∂M̂| ≤ a_M = 0.35   |∂P_max/∂D̂| ≤ a_D = 0.25
|∂S*/∂M̂| ≤ s_M = 0.20      |∂S*/∂D̂| ≤ s_D = 0.20
```

### 7.3 Loop gain

`[DERIVATION]` A conservative one-step loop gain is the product of the largest substrate increment
and the largest ecological sensitivity:

```
L_M ≤ 4.0e−4 · 0.35 = 1.4e−4
L_D ≤ 4.0e−5 · 0.25 = 1.0e−5
```

Both are far below 1. The loop is therefore a contraction in the quiet state; perturbations decay.
The only potentially positive-feedback path is `E → lower P_max → more damage → more E`, but
**ecology never produces E** (`[SOURCE]` E is incremented only by `ChunkTensionManager.addPhysicalExtent`
at `:69,110`). The loop does not close, so there is no runaway collapse. This is the architectural
reason E must remain distinct from D and must not be driven by ecological damage.

### 7.4 Why not let E be produced by ecology

`[DESIGN]` If ecological damage increased E, the `E → P_max↓ → damage↑` path would close with a
positive sign, and the boundedness proof in §5.3 would no longer guarantee a finite quiet
equilibrium. Keeping E external preserves the monotone-ledger semantics of the deployed code and
the stability argument.

---

## 8. Numerical design simulations

`[DESIGN]` All runs use the proposed equations with `Δt=0.8 s` and the default substrate
`(A,M,D_sub,E,S_sub)=(0,0.2,0.05,0,0.5)` unless stated. They are not production evidence.

### 8.1 Isolated tree

| Quantity | Value |
|---|---:|
| Peak `D` | 0.1150 |
| Final `D` | 0.0001 |
| Final `P` | 0.4202 |
| Final `S_e` | 0.3649 |
| Steps to `D<0.05` | 172 (≈2,752 ticks) |

### 8.2 Repeated delivery at 0.14 trees/s

One event of energy `0.1489` every 9 local steps. This uses the observed average per-tree gain
scale as the event energy; the isolated-tree run in §8.1 uses the exact first-log energy `0.1667`.

| Quantity | Value |
|---|---:|
| First `D≥3` | step 198 |
| Trees to `D≥3` | 22 |
| Time to `D≥3` | 158.4 s |
| `D<3` after quiet | step 245 (3,920 ticks) |
| `D<2` after quiet | step 326 (5,216 ticks) |
| `D<1` after quiet | step 432 (6,912 ticks) |
| Final `D` | 0.0000 |

### 8.3 Legacy extent `E=0.8`

Same 40-tree sequence, substrate `(0,0,0,0.8,0.5)`.

| Quantity | Value |
|---|---:|
| First `D≥3` | step 162 (18 trees, 129.6 s) |
| `D<3` | step 313 (5,008 ticks) |
| `D<2` | step 450 (7,200 ticks) |
| `D<1` | step 660 (10,560 ticks) |
| Final `P` | 0.1900 |
| Final `S_e` | 0.0815 |

Legacy extent makes the scar form slightly sooner and recover substantially slower, and leaves a
lower final capital/resilience. This is property E in numbers.

### 8.4 Recovery onset

After a 40-tree sequence, the first step with `D` decreasing occurred at step 96 — i.e. recovery
begins as soon as `H` falls below `H_q`, within the designed latency, not after an artificial
300–1,300 tick delay.

### 8.5 Boundedness stress test

200,000 steps with random `U ∈ {0,0.02,0.1667,0.2667,0.5,1.0,2.0}` and random substrate inputs in
their domains: **0 violations** of `H∈[0,1]`, `D∈[0,4]`, `R∈[0,4]`, `P∈[0,1]`, `S_e∈[0,1]`.

---

## 9. Comparison with the deployed model

| Property | Deployed `[SOURCE/OBSERVATION]` | Proposed `[DERIVATION/DESIGN]` |
|---|---|---|
| Per-event damage | `energy·(1−0.6S)`; one tree `0.1489` at `S≈0.5` | saturating, history-amplified; one tree `≈0.115` peak |
| Recovery | additive `0.25·support·P`, drain `0.1598` | first-order `κ_D q P D`, gate `q(H)` |
| Stability | additive ratchet to 1.0 | bounded relaxation to `S*` |
| Substrate coupling | one scalar `recoverySupport` | `χ`, `P_max`, `S*` from A/M/D/E |
| Periodic accumulation | impossible for `T≥2` (`g<d`) | possible while `H>H_q` |
| Bounded | `D` clamped, `S_e` clamped but ratcheted | all five variables forward-invariant |

---

## 10. Unresolved derivation questions

`[DESIGN]`
- The damage law uses `H` *before* the event (`H0`) in the simulation. Whether to use pre- or
  post-event `H` changes the first-event damage by `O(η_H U)`; the pre-event choice is the
  conservative one and should be fixed explicitly in implementation.
- The recovery gate `q` is linear below `H_q`. A smooth (e.g. `1−tanh`) gate would avoid a kink at
  `H_q`; the linear form is chosen for testability.
- `κ_L·U` can exceed 1 for `U>1`; the simulation clamps `P` at 0, but the implementation should use
  `P·exp(−κ_L U)` or clamp the loss factor to `[0,1]` to keep the map monotone.
- The choice `P_min=0.05` is a design floor, not a calibrated value.

---

## 11. References

- `src/main/java/com/utdmod/ecology/SuccessionModel.java:314-435`
- `src/main/java/com/utdmod/ecology/SuccessionState.java:34-56`
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java:1481-1487,1600-1767`
- `src/main/java/com/utdmod/coupling/EndogenousCoupling.java:62-76,128-198`
- `src/main/java/com/utdmod/tension/SubstrateState.java:268-279`
- `src/main/java/com/utdmod/tension/ParameterSet.java:117,186,204`
- `src/main/java/com/utdmod/tension/ChunkTensionManager.java:69,110`
- `analysis/AWE_LIVE_VALIDATION/SESSIONS/session-00/S3B_DIAGNOSIS_RUN1.md`
- `analysis/AWE_LIVE_VALIDATION/S3B_ARCHITECTURAL_REACHABILITY_AUDIT/AUDIT_REPORT.md`
