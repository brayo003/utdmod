# Design Closure and Mathematical Correction Audit

Status: **READ-ONLY DESIGN CLOSURE / CORRECTION AUDIT**
Recorded: 2026-12-04
Repository: `/home/lenovo/Git/new_world`
Branch: `defect-correction-baseline`
HEAD: `a63713efcdd286e643ed9a331043da7b9556f75f`
Remote: `git@github.com:brayo003/utdmod.git`

This document closes the mathematical and architectural gaps in the six ecological redesign
deliverables before implementation. It creates no production change, no coefficient or threshold
change, no JAR build or replacement, no Minecraft launch, and no Git state change. It creates exactly
one file: this document. The six existing deliverables are not modified.

Evidence tags used throughout:

| Tag | Meaning |
|---|---|
| `[SOURCE]` | Read directly from production source, the committed tree, the deployed artifact, or the persisted NBT schema at the cited path/line. |
| `[OBSERVATION]` | Measured from a recorded run, replay artifact, or an inspection of an existing artifact. Not a live validation. |
| `[DERIVATION]` | Mathematical consequence of the cited source equations, parameters, or the corrected design equations. |
| `[DESIGN]` | A proposal or contract in this document; not implemented and not production evidence. |
| `[UNRESOLVED]` | A named decision that requires owner approval before implementation. |

No statement below promotes a design assumption into a source fact. Design simulations are labelled
`[DESIGN]`/`[DERIVATION]` and are not production evidence. No headless test is treated as a live
Minecraft validation.

---

## 0. Correction ledger

`[DERIVATION]` The six documents contain the following material errors or under-specifications. Each
is corrected in the section named in the last column. The original documents are not edited; this
ledger is the authoritative correction.

| # | Six-document claim | Corrected claim | Section |
|---|---|---|---|
| 1 | `U = 0.1489` is a continuous disturbance rate; `H* = 0.953`. | `U_event = 0.1489` is per-event energy; `lambda = 0.14 /s`; `U_dot = 0.020846 /s`; continuous `H* = 0.7378`; discrete `T = 9` `H* = 0.7602`. The old `0.953` used event energy as a rate. | §3 |
| 2 | Quiet time alone ratchets ecological stability. | The ratchet is per disturbance/recovery cycle, driven by the full recovery increment awarded when a small scar is clamped to zero. Recovery stops when `D = 0`, so quiet time alone stops adding stability. | §5 |
| 3 | Raising `RAIN_STABILITY_STOP` from `0.80` to `0.90` makes release easier. | Raising the stop makes `stability < stop` easier to satisfy while raining, so rain is held longer; release becomes harder. Stress-only release or a rescaled stability observable is required. | §10 |
| 4 | One `consumedThroughSequence` high-water mark is exactly-once for both regional and local consumers. | A single high-water mark cannot represent two asynchronous consumers. Use independent `regionalAck`/`localAck` per `(world, chunk)`, or one atomic dispatcher that applies both before one acknowledgement. | §6 |
| 5 | `groundDisturbance` can be reused as `H` with no schema migration. | `groundDisturbance` is physical ground disturbance; `H` is leaky disturbance history. The semantics are not interchangeable. Use a schema version plus a separate `hist` field, or a documented reset; direct reuse is unsafe. | §7 |
| 6 | `E` lowers carrying capacity and resilience; the loop is non-runaway. | The existing indirect path `E -> field depth -> capacity/resilience` opposes the proposed direct `E` effects. At `E = 0` the net derivatives are `dchi/dE = -0.05`, `dP_max/dE = +0.1125`, `dS*/dE = +0.05`, with sign flips at `E ~ 0.094` and `E = 0.2`. The same physical removal is double-counted with opposite signs. | §8 |
| 7 | A loop-gain product below one proves contraction of the coupled system. | A product of one substrate increment and one ecological sensitivity is not a Jacobian or a contraction certificate. Boundedness is established; local asymptotic stability is numerically indicated; contraction is retracted; global convergence remains unproven. | §9 |
| 8 | `0.653 trees/s` is the operative break-even. | It is the mean-drift break-even of a reduced Bernoulli model with fixed gain and drain, not the exact production recurrence. Zero severe crossings in 30,000 runs give a 95% upper bound of about `1e-4`, not a mathematical zero. | §11 |
| 9 | The two ladders can be left unchanged until a later unification. | Ownership of condition, composition, soil maturity, surface actuation, and shared-packet consumption must be explicit before implementation. | §12 |
| 10 | "The deployed JAR" is unambiguous. | The deployed session-01 artifact is `60873519...`; the current `build/libs` artifact is `31dc8d23...` and contains uncommitted working-tree features. The two must not be conflated. | §1 |

---

## 1. Source provenance

### 1.1 Repository state

`[SOURCE]` The following was read from the local repository on 2026-12-04:

| Item | Value |
|---|---|
| Repository | `/home/lenovo/Git/new_world` |
| Branch | `defect-correction-baseline` |
| HEAD | `a63713efcdd286e643ed9a331043da7b9556f75f` |
| HEAD subject | `Remove MARL_LEARNING from repository root` |
| Remote | `git@github.com:brayo003/utdmod.git` (fetch and push) |
| Modified tracked files | **30** |
| Untracked entries | **18** (`??` entries, including the six-document directory) |

`[SOURCE]` The 30 modified tracked files and 18 untracked entries were preserved. This audit created
only `analysis/AWE_LIVE_VALIDATION/ECOLOGICAL_REDESIGN_2026-12/DESIGN_CLOSURE_CORRECTIONS.md`, inside
an already-untracked directory, and did not stage, commit, reset, stash, checkout, rebase, build, or
replace any artifact.

`[OBSERVATION]` The pre-existing dirty state includes the six-document directory and the source files
that carry the uncommitted extent ledger, recovery-latency patch, and pending-disturbance queue. Those
working-tree changes are the subject of several six-document claims; they are not committed HEAD.

### 1.2 Three distinct artifacts

`[SOURCE]` The audit distinguishes three artifacts that the six documents sometimes treat as one:

| Artifact | Identity | Contains extent `E`? | Contains `lastDisturbanceTick`? | Contains `recoveryQualified`? | Contains pending queue? |
|---|---|---|---|---|---|
| Committed HEAD | `a63713ef...` | No | No | No | No |
| Working tree | dirty, on `a63713e` | Yes | Yes | Yes | Yes |
| Deployed session-01 JAR | `60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e`, build `20261130_173305`, recorded commit `6a997755...`, `dirty=true` | No | No | No | No |
| Current local build | `build/libs/utdmod-1.4.0-road-ecology.jar`, SHA-256 `31dc8d23dfc466b29ddd308fe9d1a419509dfd9ceca19d20a2c62a37e44be24f`, built 2026-12-04 05:36 | Yes | Yes | Yes | Yes |

`[SOURCE]` The deployed session-01 artifact is present at
`analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` and its client
counterpart at `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar`;
both hash to `60873519...`. The current `build/libs` JAR is a newer local build from the dirty working
tree and is **not** the deployed baseline. Any statement about "the deployed JAR" in this document
means the `60873519...` session-01 artifact unless stated otherwise.

`[SOURCE]` Inspection of the deployed `60873519...` artifact with `javap`/`strings` confirms:

- `SuccessionModel` has constants `STABILITY_RESISTANCE = 0.6`, `STABILITY_LOSS_RATE = 0.10`,
  `RECOVERY_RATE = 0.25`, `RECOVERY_DEGRADATION_RELIEF = 0.7`, `STABILITY_RESTORE_RATE = 0.08`, and a
  `degrade(SuccessionState, double)` / `recover(SuccessionState, double)` pair with no tick argument.
- `SuccessionState` has no `lastDisturbanceTick` field and no `KEY_LAST_DISTURBANCE`.
- `SubstrateState` and `ParameterSet` have no `extentE`, `extentK`, or `depthLedgerExtentGain`.
- `RegionEcologyManager` has `consumeFreshDisturbance` and regional `lastDisturbance`, but no
  `pendingDisturbances` map.
- `RegionalWeatherCoordinator` has the same rain/thunder constants recorded in
  `WEATHER_THRESHOLD_ANALYSIS.md`.

`[SOURCE]` Inspection of the current `build/libs` artifact `31dc8d23...` confirms the opposite for the
uncommitted features: it contains `lastDisturbanceTick`, `recoveryQualified`,
`RECOVERY_LATENCY_BASE_TICKS`, `pendingDisturbances`, `extentE`, `extentK`, and
`depthLedgerExtentGain`. It is a working-tree build and must not be used as evidence about the
deployed baseline.

### 1.3 Claim-by-claim provenance

`[SOURCE]` The following table states where each critical claim actually lives. Line numbers are the
working-tree lines when the working tree has the feature; HEAD lines are given where the feature is
committed.

| Claim | Committed HEAD | Working tree | Deployed `60873519` | Tag |
|---|---|---|---|---|
| `degrade()` subtracts `energy * 1.0 * (1 - 0.6*S)` | `SuccessionModel.java:325` | `SuccessionModel.java:391` | Present (javap constants) | `[SOURCE]` |
| `recover()` adds `0.25*support*P`, drains `0.7*increment`, adds `increment*0.08` stability | `SuccessionModel.java:340` | `SuccessionModel.java:407` | Present (javap constants) | `[SOURCE]` |
| Recovery completion at `R >= 4` or `D <= 0`, then `R=0,D=0,HEALTHY` | `SuccessionModel.java:358` | `SuccessionModel.java:427-434` | Present | `[SOURCE]` |
| `update()` branches on `energy > 0` else `support > 0 && D > 0` else hold | `SuccessionModel.java:314-340` | `SuccessionModel.java:314-340` | Present | `[SOURCE]` |
| `lastDisturbanceTick` field and NBT key | Absent | `SuccessionState.java:56,214,232,270` | Absent | `[SOURCE]` |
| `recoveryQualified()` / recovery-latency patch | Absent | `SuccessionModel.java:174-240` (patch), zero production call sites | Absent | `[SOURCE]` |
| `LocalEcologyState.copy()` / `fromNbt()` omit `lastDisturbanceTick` | Not applicable (field absent) | `LocalEcologyState.java:193-211,255-264` | Not applicable (field absent) | `[SOURCE]` |
| Pending queue, LRU 256, claim drains | Absent | `RegionEcologyManager.java:193-199,621-752` | Absent | `[SOURCE]` |
| `recoverySupport` scalar from mean tension / low-tension counter | `RegionEcologyManager.java:1414,1553` | `RegionEcologyManager.java:1481-1487,1620` | Present | `[SOURCE]` |
| Regional and local `SuccessionModel.update` call sites | `RegionEcologyManager.java:1555,1670` | `RegionEcologyManager.java:1622,1737` | Present | `[SOURCE]` |
| `consumeFreshDisturbance()` local accumulator | `RegionEcologyManager.java:1664` | `RegionEcologyManager.java:1731` | Present | `[SOURCE]` |
| E extent ledger `E <- 1-(1-E)exp(-dX/K)`, `K=10000` | Absent | `SubstrateState.java:47,268-278,557`; `ParameterSet.java:204` | Absent | `[SOURCE]` |
| E -> depth term `depthLedgerExtentGain * ctx.extent`, gain `1.5e-4` | Absent | `FieldDerivative.java:210`; `ParameterSet.java:186` | Absent | `[SOURCE]` |
| `EndogenousCoupling` gains `4e-4` (M), `4e-5` (D), `2e-4` (S) | `EndogenousCoupling.java:62-76` | Same | Present | `[SOURCE]` |
| B intentionally excluded from endogenous coupling | `EndogenousCoupling.java:29-35` | Same | Present | `[SOURCE]` |
| Weather predicate and constants | `RegionalWeatherCoordinator.java:26-71` | Same | Present | `[SOURCE]` |
| `START_RAIN` logged on every RAIN decision, not per transition | `RegionalWeatherCoordinator.java:126-135` | Same | Present | `[SOURCE]` |
| `SuccessionProcess` owns cover/soil pulse | `SuccessionProcess.java:149-217,226-260` | Same | Present | `[SOURCE]` |
| `EQUATIONS.md` says `E_sat = 500` linear | Section absent at HEAD | Added by dirty diff at `EQUATIONS.md:147`; contradicts `K=10000` | Not in JAR | `[SOURCE]` |

`[DERIVATION]` The most important provenance consequence is that the recovery-latency patch,
`lastDisturbanceTick`, the pending queue, and the entire E ledger are **working-tree-only**. The six
documents correctly describe them as "not deployed as-is" in some places, but their line citations
point into the dirty tree. Any implementation plan that assumes those symbols exist at HEAD or in the
deployed JAR is wrong until the working-tree changes are committed or re-applied.

`[SOURCE]` `EQUATIONS.md` is itself modified in the working tree. The `E_sat = 500` linear formula is
a dirty-document addition, not a HEAD fact. The production code uses the saturating exponential with
`K = 10000` (`SubstrateState.java:268-278`). This is a documentation defect to be fixed by CP-8, not a
production equation change.

---

## 2. Corrected equations and units

### 2.1 Separate event energy, frequency, and flux

`[SOURCE]` The source delivers disturbance as a per-event energy: `DisturbanceInterpreter` maps an
event type to a weight, divides by `REFERENCE = 6.0`, and caps the accumulated per-step energy at
`MAX_PER_STEP = 2.0`. A first log is `1.0/6.0 = 0.1667`; the observed average per-tree gain is
`0.1489`.

`[DERIVATION]` The following quantities must not be conflated:

| Symbol | Meaning | Units | Observed / design value |
|---|---|---|---|
| `U_event` | normalized energy delivered by one event | dimensionless energy | `0.1489` average; `0.1667` first log |
| `lambda` | event frequency | events per second | `0.14 /s` observed |
| `U_dot` | normalized energy flux | energy per second | `lambda * U_event = 0.020846 /s` |
| `Delta_t` | local step interval | seconds | `0.8` design; `0.7925` observed mean |
| `T` | steps between events | steps | `1/(lambda * Delta_t) = 8.93 ~ 9` |

`[DERIVATION]` `U_event` is not a rate. The six-document derivation plugged `U = 0.1489` directly into
a continuous `dH/dt` equation, which implicitly delivered one tree's energy every second. That is
`1/(lambda * Delta_t) ~ 7.1` times too fast. The correct flux is `U_dot = 0.020846 /s`.

### 2.2 Canonical corrected equations

`[DESIGN]` The following are the canonical equations for the closure. They replace the two separate
`D` assignments and the additive stability update. The state is
`x = (H, D, R, P, S)` with `H,S in [0,1]`, `D,R in [0,4]`, `P in [0,1]`. The substrate sample is
`s = (A, M, D_sub, E, S_sub)`, constant over one local step.

Normalized substrate inputs:

```
A_hat = A/(1+A)        M_hat = M/(1+M)        D_hat = D_eco/(1+D_eco)
```

`[DESIGN]` `D_eco` is the extent-adjusted depth defined in §8. If the owner does not adopt the
extent adjustment, `D_eco = D_sub`, but then the E double-count in §8 remains.

Modifiers, evaluated once per step:

```
chi_pre = clamp(1 + alpha_A*A_hat + alpha_E*E - alpha_S*S_pre
                  - alpha_D*D_hat - alpha_M*M_hat, 0.5, 1.5)              (2.1)
P_max   = clamp(P0 + a_M*M_hat + a_D*D_hat - a_E*E, P_min, 1)              (2.2)
S_star  = clamp(s0 + s_P*P_next + s_M*M_hat + s_D*D_hat + s_S*S_sub
                  - s_H*H_next - s_E*E, 0, 1)                              (2.3)
```

`[DESIGN]` `chi_pre` uses pre-event resilience `S_pre` because it is the resistance at the moment of
impact. `P_max` is substrate-only. `S_star` uses post-event history `H_next` and post-growth capital
`P_next` because the resilience target is evaluated after the event.

Disturbance history (one formula covers event and quiet steps because `U_event = 0` gives the decay
term only):

```
H_next = H*exp(-Delta_t/tau_H) + (1-H)*(1 - exp(-eta_H*U_event))           (2.4)
```

Damage, using pre-event history and pre-event resilience:

```
Delta_D = (1 - D/4) * [1 - exp(-U_event*(kappa_u + kappa_h*H)
                                  *chi_pre*(1 - rho_e*S_pre))]             (2.5)
D_damage = clamp(D + Delta_D, 0, 4)
```

Capital loss, using a bounded exponential map that remains valid when `kappa_L*U_event > 1`:

```
P_loss = P * exp(-kappa_L*U_event)                                        (2.6)
```

Recovery gate, evaluated on post-event history:

```
q = clamp(1 - H_next/H_q, 0, 1)                                           (2.7)
```

Capital growth, exact relaxation toward `P_max`:

```
P_next = P_max + (P_loss - P_max) * exp(-kappa_P*q*Delta_t)               (2.8)
```

Scar repair, exact first-order decay of the post-damage scar:

```
D_next = D_damage * exp(-kappa_D*q*P_next*Delta_t)                        (2.9)
```

Recovery ladder, exact bounded advance:

```
R_reset = 0 if U_event > 0 else R                                        (2.10)
R_next  = 4 - (4 - R_reset) * exp(-kappa_R*q*P_next*Delta_t/4)            (2.11)
```

Resilience, exact relaxation toward the bounded target:

```
S_next = S_star + (S - S_star) * exp(-Delta_t/tau_S)                      (2.12)
```

`[DESIGN]` The completion rule must be explicit because eqs. 2.9 and 2.11 are asymptotic and never
reach `D = 0` or `R = 4` exactly. Use `D_COMPLETE = 1e-3` and `R_COMPLETE = 4 - 1e-3`; when either is
met, set `D = 0`, `R = 0`, `stage = HEALTHY`. This preserves the deployed "recovery complete" meaning
without a Zeno loop. The exact epsilon is an owner decision (§14).

### 2.3 Unit and timing audit

`[DERIVATION]` The design simulation used `Delta_t = 0.8 s` and one event of `U_event = 0.1489` every
9 steps. That is an event interval of `7.2 s`, consistent with the observed `1/0.14 = 7.14 s` and with
9 steps at the observed `0.7925 s` mean. The simulation therefore used the correct per-event units.

`[DERIVATION]` The written derivation did not. Its §5.2 substituted `U = 0.1489` into the continuous
equilibrium, which is equivalent to `U_dot = 0.1489 /s`, a factor `0.1489/0.020846 = 7.14` too large.
The simulation is the correct unit reference; the text is the error.

`[DESIGN]` The isolated-tree simulation uses the exact first-log energy `0.1667`; the repeated-delivery
simulation uses the observed average `0.1489`. This is a deliberate distinction, not a unit
inconsistency. It is still a reduced model: it uses one average event energy rather than the actual
event-type distribution.

`[DERIVATION]` The correct conversions are:

```
U_dot   = lambda * U_event
lambda  = U_dot / U_event
U_event = U_dot / lambda
T       = 1/(lambda*Delta_t)
```

### 2.4 Forward invariance of the corrected equations

`[DERIVATION]` Each corrected map is bounded and deterministic:

- `H_next` is a convex combination of `H*exp(-Delta_t/tau_H)` and `1`, both in `[0,1]`.
- `Delta_D >= 0`; the factor `(1-D/4)` vanishes at `D=4`; the repair factor `exp(-...)` is in `(0,1]`,
  so `D_next in [0,4]`.
- `P_loss in (0,P]`; `P_next` is a convex combination of `P_loss` and `P_max`, both in `[0,1]`.
- `R_next` is a convex combination of `R_reset` and `4`; both in `[0,4]`.
- `S_next` is a convex combination of `S` and `S_star`; both in `[0,1]`.

`[DERIVATION]` Therefore the closed state vector is forward-invariant in
`[0,1] x [0,4] x [0,4] x [0,1] x [0,1]`. The maps are continuous except for the documented clamps and
the `U_event > 0` reset switch, which are piecewise-continuous.

---

## 3. Corrected disturbance-history equilibrium

### 3.1 Continuous equilibrium using flux

`[DERIVATION]` From eq. 2.4 with `U_event` replaced by a flux `U_dot` and `Delta_t -> 0`:

```
dH/dt = -H/tau_H + (1-H)*eta_H*U_dot                                     (3.1)
```

Setting `dH/dt = 0`:

```
H* = eta_H*tau_H*U_dot / (1 + eta_H*tau_H*U_dot)                          (3.2)
```

`[DERIVATION]` With `eta_H = 1.5`, `tau_H = 90 s`, `U_dot = 0.020846 /s`:

```
eta_H*tau_H*U_dot = 1.5*90*0.020846 = 2.81421
H* = 2.81421/(1 + 2.81421) = 0.73782
```

`[DERIVATION]` The old `H* = 0.953` came from using `U_event = 0.1489` as if it were `U_dot`:

```
1.5*90*0.1489 = 20.1015
H*_old = 20.1015/21.1015 = 0.95261
```

That value is arithmetically correct for a flux of `0.1489 /s`, but that flux is not the observed
delivery. The corrected continuous equilibrium is `0.7378`.

### 3.2 Discrete equilibrium with event impulses and quiet-step decay

`[DERIVATION]` The implementation delivers discrete events. Let `T` be the number of local steps
between events, with the event on the last step. Let:

```
a = exp(-Delta_t/tau_H) = exp(-0.8/90) = 0.9911505
b = 1 - exp(-eta_H*U_event) = 1 - exp(-1.5*0.1489) = 0.2001651
```

`[DERIVATION]` Over one cycle, `T-1` quiet steps multiply `H` by `a^(T-1)`, then the event step maps
`H -> b + H*(a-b)`. The post-event fixed point is:

```
H*_discrete = b / [1 - a^T + a^(T-1)*b]                                  (3.3)
```

`[DERIVATION]` With `T = 9`:

```
a^9 = 0.92313
a^8 = 0.93141
H*_discrete = 0.200165 / (1 - 0.92313 + 0.93141*0.200165)
            = 0.200165 / (0.07687 + 0.18644)
            = 0.76019
```

`[DERIVATION]` The discrete equilibrium `0.7602` is slightly higher than the continuous `0.7378`
because the same average energy is delivered in concentrated impulses. The discrete value is the one
that matches the implementation.

`[DERIVATION]` If the exact first-log energy `0.1667` is used instead of the average, `b = 0.22130` and
`H*_discrete = 0.7820` at `T = 9`. Both values are far above `H_q = 0.30`.

### 3.3 Recovery-gate thresholds

`[DERIVATION]` Recovery is fully suppressed while `H >= H_q = 0.30`. The continuous flux threshold is:

```
U_dot_q = (H_q/(1-H_q)) / (eta_H*tau_H)
        = (0.30/0.70) / 135
        = 0.0031746 /s                                                   (3.4)
```

`[DERIVATION]` At the observed average event energy `U_event = 0.1489`, the continuous frequency
threshold is:

```
lambda_q = U_dot_q / U_event = 0.0031746 / 0.1489 = 0.021320 /s
```

which is one event every `46.9 s`. Equivalently, at `lambda = 0.14 /s`, the continuous event-energy
threshold is:

```
U_event_q = U_dot_q / lambda = 0.0031746 / 0.14 = 0.02268
```

`[DERIVATION]` The discrete thresholds are stricter because events are impulses. At `T = 9`, solve
eq. 3.3 for the event energy that gives `H* = H_q`:

```
b_q = H_q*(1 - a^T) / (1 - H_q*a^(T-1))
    = 0.30*0.07687 / (1 - 0.30*0.93141)
    = 0.03201
U_event_q = -ln(1 - b_q)/eta_H
          = -ln(0.96799)/1.5
          = 0.02169                                                     (3.5)
```

`[DERIVATION]` At `U_event = 0.1489`, the discrete interval threshold is `T = 99` steps, i.e. an event
interval of `99*0.8 = 79.2 s`. For `T < 99`, `H* > H_q`; at `T = 99`, `H* = 0.2992`, just below the
gate.

### 3.4 Does `H > H_q` still hold under observed delivery?

`[DERIVATION]` Yes. Under the observed `0.14 trees/s` and average event energy `0.1489`, the discrete
equilibrium is `0.7602`, which is `2.53x` the gate `0.30`. The continuous equilibrium is `0.7378`,
which is `2.46x` the gate. The qualitative conclusion of the six documents — sustained observed
delivery suppresses recovery — is correct. The numerical `0.953` is not.

`[DERIVATION]` The corrected statement is: recovery is suppressed whenever the event interval is below
about `79 s` (discrete, `T = 99`) or the flux is above `0.003175 /s` (continuous). The observed
interval is about `7.1 s`, an order of magnitude below the discrete threshold.

### 3.5 Simulation timing and units verification

`[OBSERVATION]` The design simulation in `ECOLOGICAL_DYNAMICS_DERIVATION.md` §8 used `Delta_t = 0.8 s`
and one event every 9 steps. Its timing is consistent with the observed `0.14 trees/s` and the
observed local cadence. Its event energy is the per-event average, not a rate. Therefore the
simulation is unit-consistent; only the written continuous §5.2 is wrong.

`[DESIGN]` The simulation is still not production evidence. It does not model the actual event-type
mix, the regional/local delivery split, the per-step cap, support, or the stability feedback. It is a
reduced design check.

| Quantity | Old text | Corrected | Basis |
|---|---:|---:|---|
| `U` used in continuous equilibrium | `0.1489` (treated as `/s`) | `U_dot = 0.020846 /s` | `[DERIVATION]` |
| Continuous `H*` | `0.953` | `0.7378` | eq. 3.2 |
| Discrete `H*`, `T = 9` | not reported | `0.7602` | eq. 3.3 |
| Continuous `U_dot` gate | `3.17e-3` (correct number, wrong units in text) | `0.0031746 /s` | eq. 3.4 |
| Continuous `lambda` gate | not reported | `0.02132 /s` (46.9 s interval) | eq. 3.4 |
| Discrete event-energy gate at `T = 9` | not reported | `0.02169` | eq. 3.5 |
| Discrete interval gate at `U_event = 0.1489` | not reported | `T = 99` steps (79.2 s) | eq. 3.3 |
| Conclusion `H > H_q` under observed delivery | valid | valid | `[DERIVATION]` |

---

## 4. One unambiguous update algorithm

### 4.1 Inputs and snapshot

`[DESIGN]` One local step has the following inputs:

| Input | Meaning | Domain |
|---|---|---|
| `H, D, R, P, S` | previous ecological state | `[0,1] x [0,4] x [0,4] x [0,1] x [0,1]` |
| `U_event` | fresh disturbance energy accumulated since the previous local step | `[0, 2.0]` |
| `A, M, D_sub, E, S_sub` | substrate sample, constant over the step | source domains |
| `Delta_t` | local step interval in seconds | `> 0`, normally `0.8` |

`[DESIGN]` The algorithm must not read the legacy decaying `localDisturbance()` memory as a dynamical
input. That memory is retained for treatment selection and observability only. Only fresh event
energy enters the state update. This matches the working-tree call site, which consumes
`freshDisturbance` and explicitly excludes the decaying memory
(`RegionEcologyManager.java:1713-1732`).

### 4.2 Deterministic ordering

`[DESIGN]` The following order is the only permitted order. It is deterministic, uses one substrate
sample, and writes the state once.

```
 1. Snapshot: H0=H, D0=D, R0=R, P0=P, S0=S.
 2. Compute A_hat, M_hat, D_hat. Compute chi_pre from eq. 2.1 using S0.
    Compute P_max from eq. 2.2.
 3. H1 = H0*exp(-dt/tau_H) + (1-H0)*(1-exp(-eta_H*U_event)).        [post-event history]
 4. D_damage = clamp(D0 + (1-D0/4)*[1-exp(-U_event*(kappa_u+kappa_h*H0)
                    *chi_pre*(1-rho_e*S0))], 0, 4).                  [pre-event H, pre-event S]
 5. P_loss = P0*exp(-kappa_L*U_event).                              [bounded capital loss]
 6. R_reset = 0 if U_event > 0 else R0.                             [event interrupts recovery]
 7. q = clamp(1 - H1/H_q, 0, 1).                                    [post-event gate]
 8. P1 = P_max + (P_loss - P_max)*exp(-kappa_P*q*dt).                [capital growth]
 9. D1 = D_damage*exp(-kappa_D*q*P1*dt).                             [scar repair]
10. R1 = 4 - (4 - R_reset)*exp(-kappa_R*q*P1*dt/4).                  [recovery ladder]
11. S_star = clamp(s0 + s_P*P1 + s_M*M_hat + s_D*D_hat + s_S*S_sub
                    - s_H*H1 - s_E*E, 0, 1).                         [post-event target]
12. S1 = S_star + (S0 - S_star)*exp(-dt/tau_S).                      [resilience relaxation]
13. If D1 <= D_COMPLETE or R1 >= R_COMPLETE:
        D1=0; R1=0; stage=HEALTHY.
    Else if U_event > 0 and D1 > 0:
        stage = degradationStageFor(D1, previous).
    Else if q > 0 and (D1 > 0 or R1 > 0):
        stage = recoveryStageFor(R1, previous).
    Else:
        stage = previous.
14. Clamp and write H1,D1,R1,P1,S1,stage once.
```

`[DESIGN]` The following choices are fixed by this algorithm:

| Question | Answer | Rationale |
|---|---|---|
| Does damage use pre- or post-event history? | **Pre-event** `H0` | The impact resistance is the state at the moment of impact; this is also what the design simulation used. |
| Does the recovery gate use pre- or post-event history? | **Post-event** `H1` | Recovery is evaluated after the event has loaded history. |
| Can damage and repair occur in the same step? | **Yes** | The model is continuous-time; damage uses pre-event state, repair uses post-damage `D` and post-event `q`. If `q=0`, repair is exactly zero. |
| Is `R` reset before or after repair? | **Reset before** the `R` advance | Renewed disturbance interrupts recovery; a same-step `R` advance is allowed only from zero if `q>0`. |
| Is capital lost before or after growth? | **Loss first, then growth** | Disturbance acts first; the same-step regrowth is small at `dt=0.8`. |
| Is resilience updated before or after stage? | **Before** stage | `S_star` uses post-event `H` and post-growth `P`; stage is a pure function of `D`/`R`. |
| When is the stage family chosen? | **After** `D`/`R` are final | Degradation family on an event step; recovery family on a quiet recovery step; hold otherwise. |

### 4.3 One final `D_next`

`[DESIGN]` The two incompatible assignments in the six documents are replaced by the single composition:

```
D_next = clamp(
            clamp(D + (1 - D/4)*[1 - exp(-U_event*(kappa_u + kappa_h*H_pre)
                                      *chi_pre*(1 - rho_e*S_pre))], 0, 4)
            * exp(-kappa_D*q*P_next*dt),
         0, 4)                                                             (4.1)
```

with the completion clamp of step 13. There is no second assignment to `D`. The first factor is
damage; the second is repair. If `U_event = 0`, the first factor is `D`; if `q = 0`, the second factor
is `1`.

### 4.4 Resolving `kappa_L*U > 1`

`[DERIVATION]` The six-document capital law `P' = P*(1 - kappa_L*U)` becomes negative when
`kappa_L*U > 1`. With `kappa_L = 1.0` and `U_event = 2.0`, the factor is `-1`, and a clamp to zero
silently destroys all capital. That is a discontinuous, non-monotone map at the clamp boundary.

`[DESIGN]` The canonical law is the exponential map of eq. 2.6:

```
P_loss = P * exp(-kappa_L*U_event)                                       (4.2)
```

Properties:

- `P_loss in (0, P]` for finite `U_event >= 0`; it never becomes negative.
- It is strictly decreasing in `U_event` and continuous.
- It preserves a positive capital floor, so a single event cannot create an absorbing barren state.
- At `U_event = 2.0`, `kappa_L = 1.0`, it retains `exp(-2) = 0.135` of capital.

`[DESIGN]` If the owner wants a stronger loss, the alternative is the documented clamp
`P_loss = P*max(0, 1 - kappa_L*U_event)`. That map is bounded and monotone but reaches zero at
`U_event = 1/kappa_L`; the new capital-growth law (eq. 2.8) can regrow from zero because
`P_max >= P_min > 0`, so zero is not absorbing. The exponential map is preferred because it is smooth
and strictly positive. The choice is an owner decision (§14).

### 4.5 Completion and stage

`[DERIVATION]` Eqs. 2.9 and 2.11 are asymptotic: `D` approaches zero and `R` approaches four but never
equals them in finite time. The deployed completion rule `R >= 4 || D <= 0`
(`SuccessionModel.java:427`) would therefore never fire under the new law. This is a real gap in the
six-document proposal.

`[DESIGN]` Use explicit completion thresholds:

```
D_COMPLETE = 1e-3
R_COMPLETE = 4 - 1e-3
if D_next <= D_COMPLETE or R_next >= R_COMPLETE:
    D_next = 0; R_next = 0; stage = HEALTHY
```

`[DESIGN]` The thresholds are far below the lowest stage threshold (`D = 1.0`), so they do not affect
stage classification. They only terminate the asymptotic tail. The exact values are an owner decision
(§14).

### 4.6 Determinism contract

`[DESIGN]` The implementation must satisfy:

- No randomness, no wall-clock reads, no iteration over hash-map order.
- One substrate sample per step; no mid-step substrate mutation.
- One state write per step, after all clamps.
- All inputs sanitized to their domains; non-finite inputs fall back to the previous state.
- The same `(state, U_event, substrate, Delta_t)` always produces the same next state.
- The legacy `recoverySupport` scalar is not an input to the canonical algorithm. If it is retained,
  it must be an explicit bounded multiplier on `kappa_P`, `kappa_D`, and `kappa_R`, documented as an
  extension, not silently mixed into `q`.

---

## 5. Stability-cycle derivation

### 5.1 Deployed equations

`[SOURCE]` The deployed `degrade()` and `recover()` (same equations at HEAD and in the deployed
`60873519...` artifact; working-tree lines shown) are:

```
degrade(e):
    resistance = 1 - 0.6*S
    D <- clamp(D + e*1.0*resistance, 0, 4)
    P <- clamp(P - e*0.30, 0, 1)
    S <- clamp(S - e*0.10, 0, 1)
    R <- 0

recover(support):
    increment = 0.25*support*P
    R <- clamp(R + increment, 0, 4)
    D <- clamp(D - increment*0.7, 0, 4)
    P <- clamp(P + support*0.25 + increment*0.25, 0, 1)
    S <- clamp(S + increment*0.08, 0, 1)
    if R >= 4 or D <= 0:
        R <- 0; D <- 0; stage <- HEALTHY
```

`[SOURCE]` `update()` calls `recover()` only when `energy == 0`, `support > 0`, and
`degradationProgress > 0` (`SuccessionModel.java:330-339`). Once `D = 0`, it returns `HOLD`. This is
the key fact that the six-document "quiet time ratchets stability" statement missed.

### 5.2 Net change over one small-scar cycle

`[DERIVATION]` Consider one event of energy `e`, then full recovery to `D = 0`, with `support = 1`
and pre-event capital `P0`. Immediately after `degrade`:

```
P_d = P0 - 0.30*e                    (for small e, before clamping)
D_d = e*(1 - 0.6*S0)
```

If `D_d <= 0.7*increment`, the first recovery step clears the scar and awards the full increment. The
increment is:

```
increment = 0.25*P_d = 0.25*(P0 - 0.30*e)
```

The stability change over the cycle is:

```
Delta_S = 0.08*increment - 0.10*e
        = 0.08*0.25*(P0 - 0.30*e) - 0.10*e
        = 0.02*P0 - 0.006*e - 0.10*e
        = 0.02*P0 - 0.106*e                                             (5.1)
```

`[DERIVATION]` The zero is at:

```
e* = 0.02*P0 / 0.106 = 0.18868*P0
```

For `P0 = 1`, `e* = 0.18868`. Below `e*`, the cycle is a net stability gain; above it, a net loss.

`[DERIVATION]` The small-scar clamp overshoot is the mechanism: when `D_d < 0.7*increment`, the full
`0.08*increment` is awarded even though the remaining scar was smaller than the drain. The stability
gain is not proportional to the actual scar. This is why even a tiny event can add about `0.02`
stability while costing only `0.10*e`.

### 5.3 Exact single-cycle table

`[DERIVATION]` Exact emulation of the deployed equations, starting from `S = 0.5`, `P = 1`, one event,
then recovery to `D = 0`:

| `e` | `D` after degrade | Recovery steps | `S` after cycle | `Delta_S` | Eq. 5.1 |
|---:|---:|---:|---:|---:|---:|
| `0.020` | `0.0140` | 1 | `0.517880` | `+0.017880` | `+0.017880` |
| `0.050` | `0.0350` | 1 | `0.514700` | `+0.014700` | `+0.014700` |
| `0.100` | `0.0700` | 1 | `0.509400` | `+0.009400` | `+0.009400` |
| `0.1489` | `0.1042` | 1 | `0.504217` | `+0.004217` | `+0.004217` |
| `0.1667` | `0.1167` | 1 | `0.502330` | `+0.002330` | `+0.002330` |
| `0.1887` | `0.1321` | 1 | `0.499998` | `-0.000002` | `-0.000002` |
| `0.2000` | `0.1400` | 1 | `0.498800` | `-0.001200` | `-0.001200` |

`[DERIVATION]` For `e <= 0.1667`, the net is positive and the cycle ratchets `S` upward. For
`e = 0.1887`, the one-step net is zero. For `e = 0.2`, the net is slightly negative.

### 5.4 Repeated cycles and saturation

`[DERIVATION]` Exact emulation of repeated full-recovery cycles, starting from `S = 0.5`, `P = 1`:

| `e` | Cycles to first `S = 1` | Long-run `S` (5,000 cycles) | Recovery steps at fixed point |
|---:|---:|---:|---:|
| `0.020` | 28 | `1.000000` | 1 |
| `0.050` | 35 | `1.000000` | 1 |
| `0.100` | 54 | `1.000000` | 1 |
| `0.1489` | 119 | `1.000000` | 1 |
| `0.1667` | 215 | `1.000000` | 1 |
| `0.1887` | not reached | `~0.489` (marginal) | 1 |
| `0.2000` | not reached | `0.300` | 1 |
| `0.2670` | not reached | `0.670` | 2 |
| `0.5000` | not reached | `0.580` | 2 |
| `1.0000` | not reached | `0.295` | 5 |
| `2.0000` | not reached | `0.33875` | 11 |

`[DERIVATION]` The long-run value is not monotone in `e`. The number of recovery steps is integer,
the capital dynamics differ per event, and the clamp awards a full increment whenever a step clears
the remaining scar. The map is piecewise, not a simple monotone ratchet. The six-document statement
"stability ratchets to 1.0" is true only for the small-event branch (`e <~ 0.17`); larger events
settle at intermediate values or slowly decline.

### 5.5 What causes the ratchet: cycles, not quiet time

`[DERIVATION]` The ratchet requires repeated disturbance/recovery cycles:

- A quiet step with `D = 0` does not call `recover()`, so it adds no stability.
- A quiet step with `D > 0` and `support > 0` adds stability, but it also reduces `D`; once `D = 0`,
  the addition stops.
- A new event recreates `D` and subtracts `0.10*e`; the next recovery can add up to `0.08*increment`.

Therefore "uninterrupted quiet time drives stability to 1.0" is false as stated. The correct
statement is: "repeated small disturbance/recovery cycles drive stability to 1.0, because each cycle
awards the full small-scar recovery increment while subtracting only `0.10*e`." Quiet time alone
converges to the stability value reached at the end of the last recovery and then stops.

`[OBSERVATION]` The observed `S = 0.9989` is more consistent with many small events than with 26
average trees:

- 26 trees at `e = 0.1489` every 9 steps give `S ~ 0.6096`.
- 26 trees at `e = 0.1667` give `S ~ 0.5606`.
- 26 small events at `e = 0.02` give `S ~ 0.9649`; 28 such cycles reach `1.0`.

`[DERIVATION]` This is a consistency hypothesis, not proof of the event mix or timeline. The recorded
run does not contain a per-event reconstruction sufficient to distinguish many small mining events
from a few larger ones. The armouring relation `S_eff = e*(1 - 0.6*S)` is a consistency check, not a
timeline proof.

### 5.6 Proposed relaxation-to-target law

`[DESIGN]` The proposed law of eq. 2.12 is a contraction toward a bounded target:

```
S_next = S_star + (S - S_star)*exp(-dt/tau_S)
```

`[DERIVATION]` It has no additive term and cannot exceed `[0,1]` if `S_star in [0,1]`. A quiet period
raises `S` only to `S_star`, which is itself lowered by `H` and `E`. A new disturbance lowers
`S_star` through `-s_H*H` and `-s_E*E`, and `S` relaxes toward it.

`[DESIGN]` The proposed model was tested with the design parameters under 26, 100, 500, and 2,000
events of `e = 0.1489` every 9 steps, followed by 1,000 quiet steps. The stability after the event
train was `~0.0013-0.0071`; after quiet it returned to `S_star ~ 0.3649`; there was no ratchet. This
is a design simulation, not production evidence. It confirms that replacing the additive law removes
the small-scar overshoot; it does not prove the proposed parameters are calibrated.

---

## 6. Corrected exactly-once packet contract

### 6.1 The conflict in the six-document proposal

`[SOURCE]` `DISTURBANCE_ACCOUNTING_AUDIT.md` §4.3 proposes one `consumedThroughSequence` high-water
mark per `(world, chunk)` and says both the regional and local paths consume the same packet, each
guarded by the same mark. `ECOLOGICAL_ARCHITECTURE_REDESIGN.md` §3.4 repeats the single high-water
design.

`[DERIVATION]` That design cannot be exactly-once for two asynchronous consumers:

- If the regional consumer advances the mark first, the local consumer sees
  `sequence <= consumedThroughSequence` and skips the packet. The local ladder loses the event.
- If the local consumer advances first, the regional counter loses the event.
- If both read the mark before either advances, both apply, which is correct only if neither crash
  occurs between apply and mark advance. A crash after one apply but before the mark advance causes a
  double count on replay.

`[DERIVATION]` A single high-water mark is valid only if "consume" is one atomic operation that
applies both stores. The regional and local ladders run at different cadences (regional every 4 ticks,
local about every 16 ticks), so they cannot be made atomic without coupling their schedules. The
single-mark design is therefore rejected.

### 6.2 Resolution: independent per-consumer acknowledgements

`[DESIGN]` Use independent acknowledgement state per consumer, keyed by `(world, chunk)`:

```
record ChunkKey(RegistryKey<World> world, ChunkPos chunk) {}

record ConsumerAck(long regionalThrough, long localThrough) {}

Map<ChunkKey, ConsumerAck> acks;          // persisted
Map<ChunkKey, Deque<DisturbancePacket>> pending;  // persisted, bounded
```

`[DESIGN]` Each consumer processes packets in ascending `sequence` for its chunk and skips
`sequence <= its own ack`. After applying a packet, the consumer persists its state and its ack in the
same atomic write. The packet is removed from `pending` only when **both** acks are at least its
sequence. This is the "independent acknowledgement" option from the task.

`[DESIGN]` The alternative is one atomic dispatcher that applies the regional counter and the local
accumulator in one transaction, then advances one mark. That is acceptable only if the two writes are
in the same persistent compound and the dispatcher is the only writer. Because the two ladders have
different cadences, the independent-ack design is recommended.

### 6.3 Packet schema

`[DESIGN]` The packet must carry enough identity to be replayed without re-deriving it:

```
record DisturbancePacket(
    long sequence,                 // monotonic per (world, chunk), assigned at accept
    RegistryKey<World> world,      // dimension identity, not just ChunkPos
    ChunkPos chunk,
    long worldTick,                // world.getTime() at the event
    EventType type,                // nullable for the integration boundary
    double energy,                 // weight/REFERENCE, clamped to [0, 2.0]
    boolean regionalCounter        // true if the type maps to a regional counter
) {}
```

`[SOURCE]` `ChunkPos` alone is insufficient: the working-tree pending map is keyed by `ChunkPos`, so
the same `(x,z)` in the Overworld and the Nether collides
(`RegionEcologyManager.java:193`). The packet and all ack maps must include the world key.

### 6.4 Required behaviours

`[DESIGN]` The contract must define all of the following. A design that omits any row is incomplete.

| Requirement | Contract |
|---|---|
| **Ordering** | Per `(world, chunk)`, `sequence` is monotonic at accept. Consumers process ascending sequence. Cross-chunk order is irrelevant. |
| **Idempotent replay** | A consumer skips `sequence <= its ack`. Apply and ack are persisted atomically per consumer. |
| **Crash/restart** | On load, replay `pending` packets with `sequence > ack` for each consumer. If state and ack are in the same compound, either both survive or neither does. |
| **Partial-consumer failure** | The healthy consumer may advance its own ack; the packet remains in `pending` until the failed consumer catches up. A stalled consumer is visible in telemetry. |
| **Claim-time drain** | `onChunksClaimed(world, chunks)` after `publishRegions` drains pending packets for newly owned chunks into both consumers, bounded per refresh. The packet is not removed until both acks pass. |
| **Dimension isolation** | `ChunkKey = (world, chunk)`. No `ChunkPos`-only map. |
| **Queue capacity** | Bounded per chunk and in total. Suggested `MAX_PENDING_CHUNKS = 4096`, `MAX_PACKETS_PER_CHUNK = 64`, `MAX_CLAIM_DRAIN_PER_REFRESH = 256`. |
| **Overflow** | Prefer aggregation that preserves energy and count. If a hard drop is unavoidable, emit `disturbance_overflow_total{reason=...}` and the lost energy; label it lossy. Never silently evict a whole chunk list. |
| **Coalescing** | Coalesce by `(world, chunk, type, worldTick)` only if the consumer replays the original multiplicity; see §6.5. |
| **Split/merge** | Acks are per chunk, so a split copies the chunk-keyed ack; a merge keeps each chunk's ack. Counters sum; intensive state is area-weighted; `lastDisturbanceTick = max`; pending packets move with their chunks once. |
| **Persistence** | Persist `pending` and `acks` with a schema version and a `timeBase` marker. Do not compare session ticks to world ticks. |

### 6.5 Coalescing is energy-preserving but not effect-preserving

`[DERIVATION]` The damage law is nonlinear and saturating. Two events of energy `e` do
`2*(1 - exp(-k*e))` damage, while one coalesced event of energy `2e` does `1 - exp(-2k*e)`. For small
`k*e`, the separate events do slightly more damage; for large `k*e`, the difference is larger. Total
energy is preserved by summation, but the ecological effect is not.

`[DESIGN]` Therefore:

- Do not coalesce two events into one packet and apply the sum as one event.
- Either keep a bounded list of individual energies per chunk and replay them in order, or store an
  aggregate `(energySum, count, type, earliestTick, latestTick)` and have the consumer replay
  `count` events of `energySum/count`. The equal-energy replay preserves total energy and the
  multiplicity; it is exact only if the original energies were equal, and is a documented
  approximation otherwise.
- If the queue is full and neither a list nor an aggregate can be stored, drop with telemetry and
  label the loss explicitly. A telemetry counter does not make a loss non-lossy.

### 6.6 Exactly-once claim

`[DESIGN]` The strongest honest claim is:

> **Exactly-once per consumer under atomic state-plus-ack persistence; at-least-once with idempotent
> deduplication otherwise.**

`[DERIVATION]` A cross-consumer "exactly-once" claim requires either a single atomic transaction that
updates both stores or a distributed commit protocol. The independent-ack design provides
exactly-once **per consumer**, not one global exactly-once event. The six-document claim that a single
high-water mark makes both paths exactly-once is retracted.

### 6.7 Persistence and crash details

`[DESIGN]` Persist, per `(world, chunk)`:

- `regionalThrough` and `localThrough` acks.
- The bounded pending packet list/aggregates.
- A `timeBase` marker and the `worldTick` of each packet.
- A schema version for the bus state.

`[DESIGN]` On load:

1. Validate `timeBase`. If it differs from the current base, migrate or reject; do not compare.
2. For each consumer, replay packets with `sequence > its ack` in ascending order.
3. Apply each packet to the consumer state and advance that consumer's ack in the same write.
4. Remove a packet only when both acks pass it.

`[DESIGN]` If the persistence layer cannot write state and ack atomically, the consumer must keep an
`appliedSequence` set (bounded by the pending window) and deduplicate on replay. Without that, a crash
between apply and ack double-counts. This is a hard requirement, not an optimization.

---

## 7. Persistence migration decision

### 7.1 Existing persisted meaning

`[SOURCE]` `SuccessionState` persists:

```
stage, degrade, recover, ground, veg, regen, stability, soil, updated
```

The working tree adds `lastDisturbance`, which the deployed `60873519...` artifact does not have. The
`ground` field is written by `degrade()` as `ground + energy*GROUND_DISTURBANCE_RATE` and by
`recover()` as `ground - increment*GROUND_RESTORE_RATE`, clamped to `[0,1]`
(`SuccessionModel.java:397,414`). It is a physical ground-disturbance level, not a leaky history.

`[DESIGN]` The proposed `H` is a leaky integrator with `tau_H = 90 s`, loading `eta_H*U_event`, and a
recovery gate at `H_q = 0.30`. It is not the same quantity.

### 7.2 Why direct reuse is unsafe

`[DERIVATION]` Keeping the same NBT key does not prove semantic compatibility:

- `ground` is restored by recovery; `H` decays with a different time constant and is not restored by
  the recovery branch.
- A legacy `ground = 0.8` could mean "recently dug" or "long-accumulated"; the two histories are not
  invertible from one scalar.
- Old code reads `ground` for visuals and treatment. If new code writes `H` into `ground`, a rollback
  changes the visible ground treatment and the recovery branch's `ground` restore.
- Telemetry and tests read `ground`; changing its meaning breaks attribution.

### 7.3 Options

| Option | Forward semantics | Rollback | Assessment |
|---|---|---|---|
| A. Schema version + separate `hist` field, keep `ground` | `H` read from `hist`; `ground` unchanged for visuals | Old code ignores `hist` and reads `ground`; but old code's `toNbt()` rewrites the compound and drops unknown keys, so `hist` is lost on an old-code save | **Recommended**, with a documented re-migration on re-upgrade |
| B. One-time transform `ground -> H` | `H` replaces `ground` | Old code interprets `H` as `ground`; semantics differ | Unsafe; reject |
| C. Separate `hist` field without a version | Same as A | Same as A; no version to drive future migrations | Acceptable but weaker than A |
| D. Reset `H = 0` on legacy load | Legacy units start recovery-eligible | Old code reads `ground` unchanged | Safe but loses history; acceptable fallback |

`[DESIGN]` **Decision: Option A.** Add a schema version and a separate `hist` field. Keep `ground` as
the physical/visual field. On legacy load, initialize `hist` from `ground` as a documented proxy:

```
if schemaVersion >= 2:
    H = hist (default 0)
else:
    H = clamp(ground, 0, 1)      // proxy, not identity
    hist = H
    schemaVersion = 2
```

`[DESIGN]` The proxy is monotone and bounded, so it is a safe initialization. A legacy `ground = 0.8`
starts with `H = 0.8`, which suppresses recovery for about `90*ln(0.8/0.3) = 88 s` of quiet; a legacy
`ground = 0` starts recovery-eligible. This is defensible but not exact.

### 7.4 Rollback compatibility

`[DERIVATION]` Rollback compatibility has two different meanings:

1. **Old code runs without error.** True: old code ignores `hist` and `sv` (extra NBT keys are
   tolerated) and reads `ground` as before.
2. **New state survives an old-code save.** False in general: old `SuccessionState.toNbt()` creates a
   new compound and writes only its known keys, so it drops `hist` and `sv`. On re-upgrade, `hist` is
   absent and the migration falls back to `ground` (or to zero, if the owner chooses the reset policy).

`[UNRESOLVED]` If the owner requires `hist` to survive a rollback, either (a) store it in a separate
persistent state/file that old code does not rewrite, or (b) patch the old code to preserve unknown
keys. Both are outside this read-only audit. Otherwise, accept re-migration from `ground` on
re-upgrade and document the loss of the exact H trajectory.

`[DESIGN]` Migration tests:

- Legacy compound with `ground=0.8`, no `hist`, no `sv` loads with `H=0.8`, `ground=0.8`.
- New compound with `sv=2`, `hist=0.4`, `ground=0.8` round-trips both values.
- Unknown `sv=3` falls back to the legacy proxy and logs a migration warning.
- Missing `stage` is recomputed from `D`/`R`.
- Old-code-style save (only known keys) then re-load yields `H=clamp(ground,0,1)`, not a crash.

---

## 8. Complete A/M/D/B/S/E coupling map

### 8.1 Ownership and edges

`[SOURCE]` The substrate state is `A` (activation), `M` (memory), `D_sub` (field depth), `B`
(baseline), `S_sub` (structural resistance), and `E` (extent). `E` is a monotone saturating ledger:

```
E_next = 1 - (1 - E)*exp(-Delta_X/K),   K = extentK = 10000
```

with no decay, no transport, and no derivative coupling into `A/M/B/S`
(`SubstrateState.java:40-47,268-278`). Its only field coupling is the depth ledger term
`depthLedgerExtentGain * ctx.extent` (`FieldDerivative.java:210`; gain `1.5e-4`,
`ParameterSet.java:186`).

`[DESIGN]` The complete ecological map is:

| Variable | Source semantics | Substrate -> ecology edge | Ecology -> substrate edge | Proposed role | Status |
|---|---|---|---|---|---|
| `A` | Activation; transient perturbation response | `chi` increases by `alpha_A*A_hat` | **None**; `EndogenousCoupling` deliberately excludes A | Acute susceptibility | Mapped |
| `M` | Memory; retained organic legacy | `chi` decreases by `alpha_M*M_hat`; `P_max` increases by `a_M*M_hat`; `S*` increases by `s_M*M_hat` | `memorySource = 4e-4*F_M*(1-M/M_max)` per 0.25 s; forcing `0.60*litter + 0.40*soilMaturity` | Recolonisation capital | Mapped |
| `D_sub` | Field depth; intensive structural field | `chi` decreases by `alpha_D*D_hat`; `P_max` increases by `a_D*D_hat`; `S*` increases by `s_D*D_hat` | `depthSource = 4e-5*F_D*(1-D/D_max)` per 0.25 s; forcing `0.65*soilMaturity + 0.35*woody` | Structural holding capacity | Mapped, but double-counted with E |
| `B` | Estimator-like regional baseline | **None** in the proposed modifiers | **None**; `EndogenousCoupling` deliberately excludes B | Baseline estimator, not a local resource | **Intentionally excluded**; see §8.4 |
| `S_sub` | Structural resistance | `S*` increases by `s_S*S_sub` | Optional `structuralResistanceSource = 2e-4*F_S*(1-S)` per 0.25 s, disabled by default | Physical structure supports resilience | Mapped, optional |
| `E` | Extent; monotone cumulative physical removal | Direct: `chi` up `alpha_E`, `P_max` down `a_E`, `S*` down `s_E`. Indirect: `E -> D_sub ->` `chi` down, `P_max` up, `S*` up | **None**; ecology never produces E | Cumulative physical removal, not D | **Double-count/opposition; fix required** |

`[SOURCE]` The `A` and `B` exclusions are explicit in `EndogenousCoupling`'s Javadoc
(`EndogenousCoupling.java:29-35`): A is a transient perturbation-response variable, and B is an
estimator-like regional baseline whose persistent-local-signal aggregation would be duplicated by an
ecological source. `[DESIGN]` The proposed modifiers also do not read B. This is a defensible
exclusion, not an omission.

### 8.2 E direct and indirect paths

`[DERIVATION]` The existing indirect path is:

```
E -> depth ledger -> D_sub -> (chi down, P_max up, S* up)
```

`[DERIVATION]` At the linearized depth equilibrium, ignoring erosion and diffusion:

```
D_eq ~ g_E*E / (v3FieldDepthDecay + depthSelfDamping)
     = 1.5e-4*E / (2e-5 + 1e-4)
     = 1.25*E                                                             (8.1)
```

so `D_hat = D_eq/(1+D_eq)` and `dD_hat/dE = 1.25/(1+1.25E)^2`.

`[DERIVATION]` The proposed direct path is:

```
E -> (chi up alpha_E, P_max down a_E, S* down s_E)
```

`[DERIVATION]` Combining direct and indirect terms:

```
dchi/dE   = alpha_E - alpha_D * 1.25/(1+1.25E)^2
dP_max/dE = -a_E    + a_D    * 1.25/(1+1.25E)^2
dS*/dE    = -s_E    + s_D    * 1.25/(1+1.25E)^2                            (8.2)
```

`[DERIVATION]` At `E = 0`, with the design coefficients
`alpha_E=0.20, alpha_D=0.20, a_E=0.20, a_D=0.25, s_E=0.20, s_D=0.20`:

```
dchi/dE   = 0.20 - 0.20*1.25 = -0.05
dP_max/dE = -0.20 + 0.25*1.25 = +0.1125
dS*/dE    = -0.20 + 0.20*1.25 = +0.05
```

`[DERIVATION]` These are the **opposite** of the intended directions for `P_max` and `S*`, and the
`chi` net is negative where the design intended positive. At low `E`, increasing extent makes the
site less susceptible, more carrying-capable, and more resilient. The same physical removal is
counted twice: once as a direct capacity/resilience loss, and once as a depth gain that ecology treats
as a positive structural resource.

`[DERIVATION]` Sign flips:

- `chi` and `S*`: `(1+1.25E)^2 = alpha_D*1.25/alpha_E = 0.25/0.20 = 1.25`, so
  `1+1.25E = 1.1180`, `E = 0.0944`.
- `P_max`: `(1+1.25E)^2 = a_D*1.25/a_E = 0.3125/0.20 = 1.5625`, so `1+1.25E = 1.25`,
  `E = 0.20`.

`[DERIVATION]` Therefore:

- `0 <= E < 0.094`: `chi` decreases, `P_max` increases, `S*` increases (all anti-degradation).
- `0.094 < E < 0.20`: `chi` increases and `S*` decreases (correct), but `P_max` still increases.
- `E > 0.20`: all three have the intended sign, but the net magnitudes are weakened by the opposing
  indirect path.

### 8.3 Recommended fix

`[DESIGN]` **Option 1 (recommended): extent-adjusted depth.** Ecology must read a depth that excludes
the depth attributable to E. The exact way is to maintain a parallel depth ledger without the
`depthLedgerExtentGain * E` term, or to integrate the extent-attributable depth separately and
subtract it:

```
D_eco = max(0, D_sub - D_extent)                                         (8.3)
D_hat = D_eco/(1+D_eco)
```

where `D_extent` is the solution of the same depth ledger with only the extent term. In the
steady-state approximation, `D_extent ~ 1.25*E`; the exact parallel ledger is preferred.

`[DERIVATION]` With `D_eco`, the indirect path is removed from the ecological modifiers. The net
derivatives become:

```
dchi/dE   = +alpha_E  = +0.20
dP_max/dE = -a_E      = -0.20
dS*/dE    = -s_E      = -0.20
```

These are monotone and correctly signed for all `E`. The direct path alone represents the ecological
effect of physical removal; the depth ledger still carries the physical depth effect for the
substrate, but ecology does not double-count it.

`[DESIGN]` **Option 2: raise the direct coefficients.** Set `alpha_E >= 0.25`, `a_E >= 0.3125`, and
`s_E >= 0.25`. Then the direct terms dominate the indirect terms at all `E` (the indirect magnitude is
largest at `E=0` and decreases), so the net signs are correct. The double counting remains, and the net
effect is weaker than the nominal coefficients; this is acceptable only if the owner wants a small net
E effect. Not recommended as the primary fix.

`[DESIGN]` **Option 3: remove the E -> depth term** by setting `depthLedgerExtentGain = 0`. This is a
production coefficient change and is outside this audit. It loses the intended physical depth effect
and is not recommended without a separate substrate review.

`[SOURCE]` E must remain a local, monotone physical-disturbance ledger. It is incremented only by
`ChunkTensionManager.addPhysicalExtent` (`:69,110`), never by ecological succession. It is not `D`:
`D` is a recoverable structural scar; `E` is cumulative physical removal. `[DESIGN]` The ecological
model must not write E, and no ecological variable may be added to E.

### 8.4 B exclusion

`[SOURCE]` B is an estimator-like regional baseline. `EndogenousCoupling` intentionally gives it no
endogenous source, because doing so would duplicate its existing persistent-local-signal aggregation
and create an unjustified feedback (`EndogenousCoupling.java:29-35`).

`[DESIGN]` B is not in `chi`, `P_max`, or `S*`. This is the correct default: B is a reference estimate,
not a local ecological resource. Adding B as a direct modifier would double-count the same persistent
signal already represented by M and D_sub.

`[UNRESOLVED]` If the owner wants B to have an ecological role, the only defensible one is a
**read-only normalization reference**: compare the local resilience or stress to a B-derived regional
baseline, without feeding B into the damage or capacity equations. A direct B modifier would require a
new derivation showing it is not collinear with M/D and does not double-count the baseline estimator.

---

## 9. Corrected coupling-stability assessment

### 9.1 The six-document loop-gain argument

`[DERIVATION]` `ECOLOGICAL_DYNAMICS_DERIVATION.md` §7.3 estimates:

```
L_M <= 4.0e-4 * 0.35 = 1.4e-4
L_D <= 4.0e-5 * 0.25 = 1.0e-5
```

and concludes that the loop is a contraction because both products are far below one.

`[DERIVATION]` That is not a contraction proof. A product of one substrate increment and one
ecological sensitivity bounds one edge of the coupled map; it does not bound the Jacobian of the full
system. It omits:

- The ecology's internal modes (`H` decay, `D` damage/repair, `P` growth, `R` advance, `S`
  relaxation).
- The substrate's internal modes (`M` decay, `D_sub` decay, `B` relaxation, `S_sub` recentering).
- The E -> D_sub -> ecology path and its opposition to the direct E path.
- The piecewise switches (`U_event > 0` versus quiet, completion reset, clamps).
- The time-scale mismatch: substrate increments are per 0.25 s, ecology steps are about 0.8 s.

`[DERIVATION]` A small loop gain does not by itself preclude a slow unstable mode if an internal block
has an eigenvalue above one. Here the internal blocks are stable, but that must be shown separately.

### 9.2 Block Jacobian structure

`[DERIVATION]` Write the one-step map as `F(x, y)` with ecology `x = (H,D,R,P,S)` and substrate
`y = (A,M,D_sub,B,S_sub)`. The Jacobian is:

```
J = [ dF_x/dx   dF_x/dy ]
    [ dF_y/dx   dF_y/dy ]                                               (9.1)
```

`[DERIVATION]` At the representative quiet state
`(A,M,D_sub,E,S_sub) = (0,0.2,0.05,0,0.5)`, `U_event = 0`, `D = 0`, `H = 0`:

```
A_hat = 0, M_hat = 0.1667, D_hat = 0.0476
chi = 0.96548 - 0.30*S
P_max = 0.42024
S* = 0.21785 + 0.35*P
```

`[DERIVATION]` The quiet ecology block is lower-triangular apart from the `P -> S` edge. Its
eigenvalues are:

| Mode | Eigenvalue (per 0.8 s step) | Time constant |
|---|---:|---:|
| `H` decay | `exp(-0.8/90) = 0.99115` | `90 s` |
| `D` repair | `exp(-(1/45)*1*0.42024*0.8) = 0.99256` | `~107 s` |
| `P` growth | `exp(-(1/45)*0.8) = 0.98238` | `45 s` |
| `R` advance | `exp(-(1/20)*0.42024*0.8/4) = 0.99581` | `~191 s` |
| `S` relaxation | `exp(-0.8/30) = 0.97368` | `30 s` |
| `P -> S` coupling | `0.35*(1 - 0.97368) = 0.00921` | n/a |

`[DERIVATION]` The spectral radius of the quiet ecology block is `0.99581` (the `R` mode). All modes
are stable, but the slowest ecology mode has a time constant of about `191 s`.

`[DERIVATION]` The substrate block is much slower. The memory effective decay is order `1e-4` per
second, the depth decay is `1.2e-4` per second, and the baseline self-damping is `0.01` per second.
Per 0.8 s step, these are approximately `0.9997`, `0.9999`, and `0.992`, respectively. The substrate
spectral radius is therefore close to `1` (order `0.9999`), with time constants of minutes to hours.

`[DERIVATION]` The coupling blocks are small: `dF_x/dy` has entries bounded by the modifier
coefficients (at most `0.35`) times the normalized-input derivatives (at most `1`); `dF_y/dx` has the
endogenous gains `4e-4`, `4e-5`, and `2e-4` times forcing derivatives. Their product is order `1e-4`
per step. The coupled spectral radius is close to the larger block radius (`0.9999`) plus an
`O(1e-4)` correction. Local asymptotic stability is therefore plausible, but the slow substrate mode
means convergence is slow and the coupling cannot be called a strong contraction.

### 9.3 Claims: what is established and what is not

| Property | Status | Basis |
|---|---|---|
| State boundedness | **Established** | Forward invariance of the corrected maps (§2.4). |
| Local asymptotic stability at the quiet equilibrium | **Numerically indicated, not proven globally** | The ecology block has spectral radius `< 1` at the representative state; the full coupled Jacobian has not been assembled analytically. |
| Contraction | **Retracted** | The loop-gain product is not a contraction certificate. No metric/norm proof exists; the slow substrate modes are near one. |
| Absence of an absorbing ecological collapse state | **Established** | `P_min > 0`, `P_max >= P_min`, `q > 0` in finite time after the last event, and capital growth can start from `P = 0` because `P_max > 0`. |
| Global convergence and uniqueness of equilibrium | **Unproven** | The map is piecewise (event/quiet, completion reset, clamps), and E is a monotone external shift. |
| Stability under repeated events and high E | **Unproven** | The Jacobian and the E double-count must be tested numerically. |

`[DERIVATION]` The correct summary is: the system is bounded and has no absorbing collapse; the quiet
equilibrium is locally stable in the linearized ecology block; the coupled system is not proven to be
a contraction; global convergence is not proven. The six-document sentence "No eigenvalue exceeds 1 in
the linearized quiet state because both sides are contraction maps" is too strong and is replaced by
the table above.

### 9.4 Numerical test required

`[DESIGN]` Before implementation claims stability, run:

1. **Full Jacobian sweep.** Finite-difference the one-step map at a grid of states: quiet; post-event;
   `E in {0, 0.5, 0.9}`; `S in {0.1, 0.5, 0.9}`; `D in {0, 1, 3.9}`; `P in {0.05, 0.5, 1}`;
   `H in {0, 0.3, 0.9}`. Compute the spectral radius of the full coupled Jacobian. Assert `< 1` for
   local stability; do not label it contraction.
2. **Boundedness stress.** `1,000,000` randomized steps over the full input domain; assert
   `H in [0,1]`, `D in [0,4]`, `R in [0,4]`, `P in [0,1]`, `S in [0,1]`.
3. **Coupled convergence.** `100,000` steps from perturbed initial conditions with fixed substrate;
   measure whether the state converges and at what rate. Report the slowest observed mode.
4. **No absorbing collapse.** Drive `D` to `4`, set `U_event = 0`, and confirm recovery to `D < 1`
   within the design time; repeat at `E = 0.9`.
5. **E monotonicity.** With the extent-adjusted depth, sweep `E` from `0` to `1` and assert
   `dchi/dE > 0`, `dP_max/dE < 0`, `dS*/dE < 0` numerically.
6. **No ecology -> E.** Instrument `SubstrateState.addPhysicalExtent` during ecological steps and
   assert zero calls.

`[DESIGN]` A passing headless test is not a live Minecraft validation. These tests establish numerical
properties of the model; they do not establish in-world behavior.

---

## 10. Corrected weather threshold recommendations

### 10.1 Exact production predicate

`[SOURCE]` `RegionalWeatherCoordinator.decide()` (`:49-71`) is, with strict `>` and `<`:

```
if meanEvidence < 0.05:
    NONE
if meanStress > (thundering ? 0.55 : 0.62)
   and meanActivation > 0.35
   and meanTransport > 0.12:
    THUNDER
if meanStress > (raining ? 0.30 : 0.38)
   and meanStability < (raining ? 0.80 : 0.72):
    RAIN
else:
    CLEAR
```

`[SOURCE]` While raining, `RAIN` is returned when `stress > 0.30 AND stability < 0.80`. To release,
the controller must make that conjunction false, i.e. `stress <= 0.30 OR stability >= 0.80`.

### 10.2 The direction error

`[DERIVATION]` Increasing `RAIN_STABILITY_STOP` from `0.80` to `0.90` changes the raining predicate to
`stress > 0.30 AND stability < 0.90`. Because `stability < 0.90` is easier to satisfy than
`stability < 0.80`, the conjunction is **harder** to make false. Rain is held longer; release is
harder, not easier.

`[DERIVATION]` The six-document recommendation to raise the stop to `0.90` "and state the same" is
therefore directionally wrong. Raising the stop makes the stability channel even more inactive; it
does not create a release path.

`[DERIVATION]` To make release easier via the stability channel, the stop must be **lowered** below the
observed stability, so that `stability < stop` becomes false when stability is high. The observed
stability is near `0.655` (median `0.6547`, maximum `0.6557`), so a stop of `0.60` makes the conjunct
false whenever stability is above `0.60`. That is C1, and it chatters. A stop between `0.60` and
`0.655` would be even more fragile. This is why the stability channel is not usable without
rescaling or a new observable.

### 10.3 Re-evaluation of C0-C5

`[OBSERVATION]` The replay results from `WEATHER_THRESHOLD_ANALYSIS.md` §5 are reproduced here with
the corrected interpretation. They are a deterministic replay of the source predicate over 12,259
sampled ticks, not a live run.

| ID | Start stress | Stop stress | Start stab | Stop stab | Transitions | Onsets | Stops | Wet after onset | Longest wet | Longest dry |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C0 current | 0.38 | 0.30 | 0.72 | 0.80 | 3 | 2 | 1 | **0.9916** | 10,803 | 1,295 |
| C1 stop-stability reachable | 0.38 | 0.30 | 0.72 | **0.60** | **8,242** | 4,121 | 4,121 | 0.2401 | 2,564 | 1,295 |
| C2 centered hysteresis | **0.55** | **0.45** | **0.70** | **0.65** | 2,951 | 1,476 | 1,475 | 0.3261 | 3,478 | 4,239 |
| C3 high start | **0.62** | **0.50** | 0.72 | 0.80 | **2** | 1 | 1 | 0.7970 | 3,728 | 6,816 |
| C4 narrow hysteresis | 0.38 | **0.36** | 0.72 | 0.80 | 3 | 2 | 1 | 0.9873 | 10,803 | 1,295 |
| C5 stability start lowered | 0.38 | 0.30 | **0.60** | **0.65** | 4 | 2 | 2 | 0.3360 | 3,615 | 7,188 |

`[DERIVATION]` Interpretation:

- **C0 latches.** Stability never reaches `0.80` (max `0.6557`), so `stability < 0.80` is always true
  while raining. Release depends entirely on `stress <= 0.30`, which occurs once in the sample. The
  result is 99.16% wet after onset.
- **C1 chatters.** Lowering the stop to `0.60` makes the stability conjunct false whenever stability
  is above `0.60`. Because stability hovers around `0.655`, it crosses `0.60` repeatedly, producing
  8,242 transitions. The latch is removed, but the controller is not usable.
- **C2 reduces chattering but still oscillates.** It produces 2,951 transitions and raises the start
  stress to `0.55`, which changes the intended moderate-stress policy.
- **C3 is clean but changes the policy.** It produces 2 transitions, but only by requiring
  `stress > 0.62` and delaying onset to tick 34,320. It is a high-stress-only policy, not the intended
  moderate-stress rain.
- **C4 still latches.** Narrowing the stress hysteresis to `0.38/0.36` does not help because the
  binding constraint is stress staying above the stop, not the width of the band.
- **C5 is a fragile replay result, not a viable candidate.** It produces 4 transitions in this sample,
  but the stability signal is near-constant at `0.655`; a small calibration shift moves it across
  `0.65` and reintroduces chatter. Four transitions is not evidence of robustness.

### 10.4 Corrected recommendation

`[DESIGN]` The corrected recommendation is:

1. **Keep the start thresholds** `RAIN_STRESS_START = 0.38` and `RAIN_STABILITY_START = 0.72`. Do not
   lower them to force S3-F.
2. **Do not raise `RAIN_STABILITY_STOP`.** Raising it makes release harder. The six-document
   `0.90` recommendation is withdrawn.
3. **Prefer a stress-only release** (`stress <= 0.30`) with an explicit dwell and cooldown, and
   document that the stability stop is inactive because the observed stability saturates below
   `0.80`. This is the most defensible option without a new observable.
4. **Alternatively, rescale or replace the stability observable** so a stop in the `0.60-0.70` range
   is meaningful and has variance. Candidates: stability relative to a regional baseline, a
   normalized recovery-capacity measure, or a different substrate-derived stability with a wider
   dynamic range. Re-run C1/C5 after rescaling; do not adopt C5 on the current signal.
5. **Add dwell and cooldown** for any release path. A decision must hold for a dwell period before
   actuation; after actuation, a cooldown blocks the opposite decision. Without them, any threshold
   near the stability mode chatters.
6. **Do not change production thresholds in this audit.** The values above are design candidates; the
   owner must approve any production change.
7. **Freeze vanilla weather** (`doWeatherCycle=false`) during attribution runs, or set
   `rainTime`/`thunderTime` explicitly; otherwise vanilla can override UTD and invalidate attribution.

`[DERIVATION]` The honest conclusion remains: the deployed controller does not demonstrate
hysteresis, and the regional layer it claims does not exist. C3 is the only clean tested configuration,
but it changes the policy to high-stress-only. S3-F is not passed.

### 10.5 World-level actuation limitation

`[SOURCE]` Minecraft weather is a world-level property (`ServerWorldProperties`). There is no vanilla
per-biome rain flag. The coordinator sets `setRaining`/`setThundering`; it never sets
`rainTime`/`thunderTime` (`RegionalWeatherCoordinator.java:109-149`).

`[DESIGN]` A quorum of regional evidence can control a world-level weather flag, but it does not
create per-region rain. The valid claim is: "the world flag was actuated by a quorum of regional
requests, and the request set is logged per region." The invalid claim is: "it rained in region A but
not region B." True per-region weather would require a client renderer or a modded weather layer,
which is out of scope.

### 10.6 Thunder reachability

`[OBSERVATION]` Thunder requires all of:

```
stress > 0.62 (0.55 if already thundering)
activation > 0.35
transport > 0.12
```

Recorded maxima: activation `0.0366` (replay) and `~0-0.013` (session report); transport `7.2e-6`
(replay) and `0.03-0.08` (session report). Both gates fail by one to four orders of magnitude.

`[DERIVATION]` Thunder is unreachable in Run 1 regardless of the stress threshold. Activation and
transport reachability must be evaluated independently; both fail. Do not lower
`THUNDER_ACTIVATION` or `THUNDER_TRANSPORT` to force thunder; that would fit the threshold to the run,
not validate the mechanism.

`[SOURCE]` The `thundering=1` observed later in `level.dat` was vanilla, not UTD
(`S3F_WEATHER_ATTRIBUTION.md` §3). No thunder validation is claimed.

---

## 11. Qualified S3-B reachability conclusion

### 11.1 What the reduced model is

`[DERIVATION]` The `0.653 trees/s` break-even comes from the reduced recurrence:

```
D_{k+1} = min(4, D_k + g)      with probability p       (a tree arrives this step)
D_{k+1} = max(0, D_k - d)      with probability 1 - p   (a quiet step)
```

with fixed `g = 0.1489`, fixed `d = 0.1598`, and Bernoulli one-tree arrivals. The mean drift is:

```
E[Delta_D] = p*g - (1-p)*d
p* = d/(g+d) = 0.1598/(0.1489+0.1598) = 0.51765
R* = c*p* = 1.262*0.51765 = 0.6533 trees/s                             (11.1)
```

`[DESIGN]` This is a **reduced-model mean-drift break-even**. It assumes:

- Fixed per-event gain `g`, independent of ecological stability.
- Fixed quiet-step drain `d`, independent of support and capital.
- One-tree Bernoulli arrivals, with no aggregation and no per-step cap.
- No `S`, `P`, `support`, `H`, or stage dependence.
- Constant local cadence `c = 1.262 steps/s`.
- No regional/local delivery split, no pending queue, no claim loss.

### 11.2 Why it is not the exact production recurrence

`[SOURCE]` The production equations are state-dependent:

- `degrade()` gain is `energy*(1 - 0.6*S)`, so `g` falls as stability rises. At `S -> 1`, `g` falls
  from `0.1489` to about `0.0667`, and the reduced break-even rises to about
  `1.262*0.1598/(0.0667+0.1598) = 0.890 trees/s`.
- `recover()` drain is `0.25*support*P*0.7`, so `d` depends on support and capital. The observed
  `0.1598` is a run average, not a constant.
- `update()` branches: an event step calls only `degrade()`; a quiet step with support and `D > 0`
  calls only `recover()`. Damage and repair do not occur in the same step in the deployed model.
- `D` is capped at `4`; per-step energy is capped at `2.0`; bursts aggregate.
- Regional and local ladders see disturbance through different mechanisms and can lose events
  (`DISTURBANCE_ACCOUNTING_AUDIT.md`).
- Local cadence varies (`15.85` ticks mean, `16` median).

`[DERIVATION]` Therefore `0.653` is not the exact production break-even. The exact break-even is a
state-dependent function of `S`, support, `P`, delivery, and caps, and is generally higher than
`0.653`; the `S -> 1` value is about `0.890`. The six-document label "operative mean-field break-even
for one-tree-per-step delivery" is correct only for the reduced model.

### 11.3 Monte Carlo confidence bound

`[OBSERVATION]` The 30,000-run Monte Carlo in `S3B_REACHABILITY_ANALYSIS.md` §6 used the reduced
recurrence, window `15,510` steps `~ 12,290 s`, `g=0.1489`, `d=0.1598`. At `0.14 trees/s` it recorded
`P(D>=1) = 0.0048` and zero severe crossings (`D>=3`).

`[DERIVATION]` Zero observed crossings is not a mathematical probability of zero. With `n = 30,000`
independent runs and zero events, the one-sided 95% upper bound is:

```
1 - 0.05^(1/n) = 1 - exp(ln(0.05)/30000) ~ 9.99e-5
```

The rule-of-three approximation gives `3/n = 1e-4`. So the correct statement is:

```
P(D>=3) <= ~1e-4 at 95% confidence at 0.14 trees/s
```

not `P(D>=3) = 0`.

`[DERIVATION]` For `P(D>=1) = 0.0048`, the binomial standard error is
`sqrt(0.0048*0.9952/30000) = 0.000399`; the approximate 95% confidence interval is
`0.0048 +/- 0.00078`.

### 11.4 Reconciliation with the source and the observed run

`[OBSERVATION]` The recorded first log gain is `0.1167`, which matches `g = 0.1667*(1 - 0.6*0.5)`
at `S = 0.5`. The observed average per-tree gain `0.1489` is higher because it includes larger trees
and logs and varying `S`. The observed full recovery drain `0.1598` is below the theoretical `0.175`
because support and capital are below one. These are consistent with the source equations.

`[OBSERVATION]` The recorded run had 26 trees over the window, observed delivery `~0.14 trees/s`,
final regional `stage=HEALTHY`, `degradation=0.0000`, `stability=0.9989`, and no
`SEVERELY_DEGRADED` transition. The reduced model predicts `P(D>=3) <= ~1e-4` and `P(D>=1) ~ 0.005`,
which is consistent with the observed `D=0`.

`[DERIVATION]` The observed `S=0.9989` is not explained by 26 average trees alone; §5.5 shows that 26
trees at `e=0.1489` give `S ~ 0.61`, while many small events can reach `S ~ 1`. This is a consistency
hypothesis, not a proof of the event mix.

### 11.5 Qualified conclusion

`[DERIVATION]` The qualified conclusion is:

1. `0.653 trees/s` is the **reduced-model mean-drift break-even**, not the exact production
   recurrence.
2. `1.354` is the `m -> infinity` burst asymptote `c*d/g`; it is not a general threshold.
3. Any periodic one-tree delivery with `T >= 2` cannot accumulate in the deployed model because
   `g < d`.
4. At the observed `0.14 trees/s`, the reduced model gives `P(D>=3) <= ~1e-4` at 95% confidence and
   `P(D>=1) ~ 0.005`; the empirical zero is not a proof of impossibility.
5. `SEVERELY_DEGRADED` is practically reachable only above about `0.55-0.60 trees/s` for
   one-tree-per-step delivery, or via clustered large bursts; at `S -> 1` the requirement rises to
   about `0.890 trees/s`.
6. **S3-B is not passed.** The pathway is intact; the delivery/drain balance is the defect.
7. Do not lower stage thresholds to force S3-B.
8. The new history-gated model changes the recurrence, so S3-B must be re-evaluated under the new
   equations. The old reduced-model break-even does not apply to the new model.

---

## 12. Two-ladder ownership contract

### 12.1 Current ownership

`[SOURCE]` The production code has two ecological ladders that consume the same local disturbance
pulse:

| Concern | Current owner | Evidence |
|---|---|---|
| Ecological condition: stage, `D`, `R`, `P`, `S`, `H` | `SuccessionModel` | `update`, `degrade`, `recover` |
| Vegetation composition: cover classes, litter, nutrients, complexity | `SuccessionProcess` / `EnvironmentalState` | `SuccessionProcess.step`, `applyDisturbance` |
| Soil maturity | `SuccessionProcess` writes `SuccessionState.soilMaturity` | `SuccessionProcess.stepOnce`, `applyDisturbance` |
| Surface actuation: stage and treatment | Condition (`SpatialEcology.effectiveStage`, `SurfaceTreatment`) | `RegionEcologyManager.java:1771-1774` |
| Disturbance input | Shared `activeDisturbance` | `RegionEcologyManager.java:1731-1738,1766-1767`; `DormantEvolution.java:163-176` |

`[SOURCE]` The local step consumes `freshDisturbance + gatedPressure` once, passes the same
`activeDisturbance` to `SuccessionModel.update`, and passes the same value to
`stepLocalEcology`/`DormantEvolution.step` for `SuccessionProcess.step`. The two ladders are therefore
already coupled by a shared input, but not by a shared state.

### 12.2 Contract

`[DESIGN]` The ownership contract is:

1. **Condition is authoritative.** `SuccessionModel` owns `H`, `D`, `R`, `P`, `S`, and `stage`. It is
   the authority for recovery eligibility, degradation stage, and surface treatment selection.
2. **Composition is owned by `SuccessionProcess`.** Cover classes, litter, nutrients, complexity, and
   their establishment/competition dynamics are owned by the environmental ladder.
3. **Soil maturity is owned by `SuccessionProcess`.** `SuccessionModel` may read `soilMaturity` as an
   input but must not write it. The field is stored in `SuccessionState` for persistence, but its
   writer is the environmental ladder.
4. **Surface actuation follows condition.** `SpatialEcology.effectiveStage` and `SurfaceTreatment` use
   the condition state. Composition may affect the vegetation layer, but it must not override the
   condition stage or treatment.
5. **Same packet, different state.** The bus delivers the same disturbance packet to both consumers
   once. `SuccessionModel` applies it to condition; `SuccessionProcess` applies it to composition and
   soil. Neither consumer may mutate the other's state.
6. **Divergence is allowed only in the composition subspace.** Condition and composition may differ
   within a bounded envelope; they may not disagree on impossible states.

### 12.3 Divergence envelope

`[DESIGN]` The following envelope prevents the two ladders from representing contradictory ecologies:

```
total cover      <= f(P)          // capital bounds the vegetation that can exist
tree cover       <= g(stage)      // no mature forest at high D or low stage
soil maturity    <= h(P, D)       // soil cannot exceed what capital and scar allow
bare ground      >= b(D)          // a scar implies exposed ground
```

`[DESIGN]` The exact functions are design choices. The principle is: **condition is a hard bound;
composition may lag but may not exceed it.** After both ladders step, clamp composition to the
envelope; never clamp condition to composition. This allows legitimate lag:

- Low condition with residual cover: a recently disturbed unit still has standing vegetation.
- High condition with low cover: a recovered unit has capital and soil but has not yet been colonised.

`[DESIGN]` Impossible states are rejected:

- `D = 4` with mature tree cover.
- `P = P_min` with full cover.
- `stage = HEALTHY` with bare ground above `b(0)`.

### 12.4 `vegetationCondition` conflict

`[SOURCE]` `SuccessionModel.degrade()` writes `vegetationCondition` down by `energy*0.45`;
`recover()` writes it up by `increment*0.30` (`SuccessionModel.java:398,415`). If composition is owned
by `SuccessionProcess`, this is a second writer of a vegetation-like variable.

`[UNRESOLVED]` The owner must choose:

- **Option A:** `vegetationCondition` remains a condition-owned visible scalar. Composition is
  separate; surface visuals use both. This preserves the current behavior but keeps two
  vegetation-like signals.
- **Option B (recommended for a unified ecology):** `vegetationCondition` becomes a read-only
  projection of composition, and `SuccessionModel` stops writing it. This removes the duplicate
  writer but changes the current condition equations and telemetry.

`[DESIGN]` Option B is cleaner if the owner wants one ecological model. Option A is lower-risk if the
owner wants to preserve the existing visual/treatment contract.

### 12.5 Soil maturity as an input

`[SOURCE]` `SuccessionProcess` writes `soilMaturity`; `SuccessionModel` does not currently write it.
The proposed `chi`, `P_max`, and `S*` do not read `soilMaturity`.

`[UNRESOLVED]` Should `soilMaturity` feed the ecological modifiers? The defensible options are:

- Keep it out of `chi`/`P_max`/`S*`; it remains a composition/soil variable. This is the current
  proposal and avoids another collinear input.
- Add it as a separate substrate-like input with its own coefficient, only after a derivation showing
  it is not collinear with `M` and `D_sub`.

`[DESIGN]` Do not add it silently. If added, it must be a named coefficient in the parameter set and a
tested edge in the coupling map.

### 12.6 Can the ladders diverge without violating ecology?

`[DERIVATION]` Yes, within the envelope. Divergence is expected because the ladders have different
time constants and different response laws: condition responds to damage/repair and the `q(H)` gate;
composition responds to establishment, competition, and soil gates. A unit can be condition-degraded
but composition-lush (lag), or condition-recovered but composition-sparse (colonisation lag). The
envelope prevents the divergence from becoming a contradiction.

`[DESIGN]` The contract is not a claim that the two ladders are unified. It is a claim that they are
**consistent**: condition is authoritative, composition is bounded by condition, and the same event is
consumed once by each.

---

## 13. Updated implementation sequence

`[DESIGN]` The six-document sequence is updated as follows. Each step is independently reviewable and
revertible; no step builds or replaces the deployed JAR until the owner authorizes it.

| Step | Package | Why now | Key acceptance |
|---:|---|---|---|
| 0 | **CP-0 provenance and build hygiene** | The deployed artifact `60873519...` and the current `build/libs` `31dc8d23...` are different. The implementation branch must start from the approved base and must not treat `build/libs` as the deployed baseline. | A recorded base commit, a recorded artifact hash, and a statement that no working-tree-only symbol is assumed present. |
| 1 | **CP-8 retire the inert latency patch and fix stale docs** | The `recoveryQualified()` patch is working-tree-only, has zero production call sites, and mixes clocks. `EQUATIONS.md` says `E_sat=500` linear, contradicting `K=10000`. | No inert recovery symbol; docs match `SubstrateState.java:268-278`. If the patch is retained instead, CP-6 becomes mandatory. |
| 2 | **CP-4 + CP-5 bus, claim, split/merge** | Calibration is meaningless on a lossy delivery channel. The bus must be correct before dynamics. | Independent per-consumer acks; dimension isolation; no silent overflow; replay idempotent; claim drain once; split/merge sums counters and weights intensive state. |
| 3 | **CP-1 + CP-2 + CP-3 dynamics, resilience, coupling** | The core model: one `D_next`, bounded resilience, `q(H)`, substrate modifiers, E double-count fix. | One algorithm; neutral substrate reproduces the uncoupled path; `S` relaxes to a bounded target; `H` units correct; E monotone; no ecology->E. |
| 4 | **CP-6 local persistence (conditional)** | Only if the latency patch is retained. If CP-8 retires it, `lastDisturbanceTick` is not part of the canonical model. | `copy()`/`fromNbt()` preserve the field; legacy saves load with 0. |
| 5 | **CP-7 weather release and arbitration** | Weather depends on stable substrate observables; it comes after the model and bus. | Start thresholds unchanged; release is stress-only or rescaled-stability with dwell/cooldown; world-level limitation documented; no thunder claim. |
| 6 | **Validation and calibration** | The model must be tested against production classes and a live harness, not mocks or design simulations. | 1e6-step boundedness; full Jacobian spectral radius <1; bus replay/crash; NBT migration/rollback; weather replay; S3-B re-evaluated under the new model. |

`[DESIGN]` Sequencing rationale:

- Provenance first, because the six documents cite working-tree lines as if they were deployed.
- Dead code/docs second, because they cause mis-citation and are low risk.
- Bus before dynamics, because a lossy channel would fit the wrong model.
- Dynamics before weather, because weather reads substrate observables that the model must stabilize.
- Validation last, but designed in parallel; a passing headless test is not a live validation.

`[DESIGN]` Each step must keep the existing suite green and must not change the deployed JAR. The
owner must authorize any production build.

---

## 14. Unresolved decisions requiring owner approval

`[UNRESOLVED]` The following decisions are named. The equations and contracts are coherent after the
corrections, but these choices change behavior or persistence and cannot be made by the implementer.

| # | Decision | Options | Recommendation |
|---:|---|---|---|
| 1 | **Parameter calibration** | Keep the design values; fit `kappa_u`, `kappa_h`, `H_q`, `kappa_L`, `kappa_P`, `kappa_D`, `kappa_R`, `tau_H`, `tau_S` to the live event mix | Keep the design values behind a flag, then calibrate against the fixed bus. Do not tune to a single run. |
| 2 | **Persistence schema** | Schema version + separate `hist`; one-time transform; separate field without version; reset `H=0` | Schema version + separate `hist`, with `hist=clamp(ground,0,1)` as a documented proxy. |
| 3 | **Rollback preservation of `hist`** | Accept that old code drops `hist` on save and re-migrate on re-upgrade; or store `hist` in a separate state/file; or patch old code to preserve unknown keys | Accept re-migration and document the loss of the exact H trajectory. A separate file is the only fully rollback-safe option, but it is out of scope. |
| 4 | **E coupling fix** | Extent-adjusted depth (`D_eco`); raise `alpha_E/a_E/s_E`; remove the E->depth term | Extent-adjusted depth. It removes the double count and makes the direct signs monotone. |
| 5 | **B role** | Keep B excluded; add a read-only baseline normalization; add a direct modifier | Keep B excluded. A direct modifier needs a new derivation showing it is not collinear with M/D. |
| 6 | **Weather release** | Stress-only; rescaled stability; new observable; C3 high-stress-only | Stress-only with dwell/cooldown, or rescaled stability after re-measuring. Do not raise `RAIN_STABILITY_STOP`. |
| 7 | **Dwell/cooldown values** | e.g. dwell 20 ticks, cooldown 600 ticks | Approve explicit values and test transitions over a replay. |
| 8 | **Two-ladder vegetation ownership** | `vegetationCondition` condition-owned; or read-only projection of composition | Read-only projection if the owner wants a unified ecology; condition-owned if preserving the current visual contract. |
| 9 | **Soil maturity input** | Keep out of `chi/P_max/S*`; add as a separate coefficient | Keep out until a collinearity derivation exists. |
| 10 | **Completion thresholds** | `D_COMPLETE=1e-3`, `R_COMPLETE=4-1e-3`; other values | Approve the values; they are below the stage thresholds and only terminate the asymptotic tail. |
| 11 | **Capital loss map** | Exponential `P*exp(-kappa_L*U)`; clamped linear `P*max(0,1-kappa_L*U)` | Exponential; it is smooth and strictly positive. |
| 12 | **Legacy `recoverySupport`** | Retire it; retain as a bounded multiplier on `kappa_P/kappa_D/kappa_R` | Retire it from the canonical algorithm; if retained, document it as an extension. |
| 13 | **Bus capacity and coalescing** | `MAX_PENDING_CHUNKS`, `MAX_PACKETS_PER_CHUNK`, aggregate-and-replay vs list | Approve the caps and the aggregate-with-count replay. A single summed packet is effect-lossy and must not be used. |
| 14 | **Latency patch** | Retire it (CP-8) or wire it and fix persistence (CP-6) | Retire it; the `q(H)` gate replaces it. |
| 15 | **S3-B re-evaluation** | Re-run under the new model; keep the old reduced-model claim; lower thresholds | Re-run under the new model. Do not lower stage thresholds. |
| 16 | **`R` ladder** | Keep as a separate variable; derive from `D`/`P` | Keep it for stage compatibility; the equations are specified. |

`[DESIGN]` No item above is silently decided by this audit. Each has a default recommendation, but the
owner must approve the behavior-changing choices before implementation.

---

## 15. Final gate

`[DERIVATION]` After the corrections in this document:

- The disturbance-history units are consistent: `U_event`, `lambda`, and `U_dot` are separated;
  continuous `H* = 0.7378`, discrete `T=9` `H* = 0.7602`; the old `0.953` is retracted.
- There is one `D_next` composition; damage and repair ordering is explicit; `kappa_L*U > 1` is
  resolved by a bounded exponential map.
- The stability ratchet is correctly attributed to repeated disturbance/recovery cycles and the
  small-scar clamp overshoot, not quiet time alone; the proposed relaxation law removes it.
- The bus contract uses independent per-consumer acks and explicitly labels lossy policies; the
  single high-water claim is retracted.
- Persistence uses a schema version plus a separate `hist` field, with a documented proxy migration
  and an explicit rollback limitation.
- The A/M/D/B/S/E map is complete; B is intentionally excluded; the E direct/indirect opposition and
  double count are derived; the extent-adjusted-depth fix is specified.
- Boundedness is established; local asymptotic stability is numerically indicated; contraction is
  retracted; global convergence remains unproven and has a numerical test.
- The weather direction error is corrected; the `0.90` recommendation is withdrawn; stress-only or
  rescaled stability with dwell/cooldown is the defensible path; no thunder claim.
- The S3-B `0.653 trees/s` is labelled reduced-model; the zero Monte Carlo crossings are reported as
  a confidence bound, not a mathematical zero.
- The two-ladder ownership contract is explicit.

`[UNRESOLVED]` Named design choices remain: calibration, persistence rollback, E fix, B role, weather
release, two-ladder vegetation ownership, completion thresholds, capital-loss map, legacy support, bus
capacity/coalescing, latency-patch retirement, and S3-B re-evaluation. These are listed in §14.

**Final verdict: READY WITH UNRESOLVED OWNER DECISIONS**

`[DESIGN]` The equations and implementation contracts are coherent, but the named design choices in
§14 require owner approval before coding. No implementation was performed in this task.
