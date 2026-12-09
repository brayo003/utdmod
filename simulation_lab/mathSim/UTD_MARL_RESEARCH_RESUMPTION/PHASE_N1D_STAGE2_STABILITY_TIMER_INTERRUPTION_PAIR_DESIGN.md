# N1-D STAGE 2 — STABILITY-TIMER INTERRUPTION-PAIR DESIGN

> ## STATUS: **FROZEN (Rev 3.1)** — design frozen; Stage-3 pilot execution authorized separately by the owner.
> **Target:** `stabilityTimerSeconds` (primary); `memoryTimerSeconds` (secondary contrast only).
> **Substrate modifications:** **prohibited**. No simulation is run by this document; it *designs*.
> **Authored against:** [PHASE_N1D_STAGE1_STABILITY_TIMER_SOURCE_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_STAGE1_STABILITY_TIMER_SOURCE_AUDIT.md)
> (Stage 1, read-only) and the frozen substrate `java_faithful_substrate.py` (sha256 `52bacdac…`, unmodified).
>
> **Intended endpoint:** one final, bounded test of stability-timer history retention *before* the
> project proceeds to agent integration. Stage 2 does not authorize pilot execution, confirmatory
> execution, substrate modification, or agent training.

**Revision log**

- **Rev 1** — initial design draft (corrections: horizon arithmetic `400 steps = 100 s`; inert vs
  saturated; agent-reconstructibility as a separate claim; `stabilityTimerSeconds` primary).
- **Rev 2** — resolved four design issues (R1 four conditions + hidden-variable enumeration; R2 horizon
  vs common-tail; R3 B1/B2 families; R4 retained-vs-functional + downstream probe).
- **Rev 3** — four final amendments required by review before a Stage-2 freeze:
  **(a)** the C1–C3⇒C4 implication is corrected — C4 is now **independently measured** (§3.1) and
  given a **threshold-safe short-probe** definition (§3.5) distinct from the §10 test; **(b)** a
  **verification boundary** is retained on the hidden-variable enumeration (§3.2); **(c)** the
  threshold conflict is resolved — threshold *rules* freeze here, *values* freeze at Stage 5, and
  **Stage 3 no longer classifies pairs as clean/confounded** (§3.3.1); **(d)** the worked timing
  budgets are completed with `τ_pre, τ_int, τ_rec, τ_c`, the reset window, and the common-sequence
  start step (§4.3). Also adds the operational definition of equal **input inventory** (§2.3) and
  clarifies **generation yield vs the D-12 confirmatory floor** (§6, §13).
- **Rev 3.1 (this revision)** — resolves a blocking dependency inconsistency in §3.3.1: `τ_X, F_X, ε_dyn`
  are Stage-3-derived, but `Δ_min` measures *decodability* and therefore **cannot** come from Stage-3
  distributions (Stage 3 excludes interpreter testing). `Δ_min` is now an **explicitly separate,
  pre-registered Stage-5 input** (item 4, §3.3.1); Stage 3 reports generation yield as a function of the
  **observed timer-difference distribution** rather than gating on the provisional `8 steps` (Q4, §6.1).
  No other section changes.

---

## 1. Hypothesis

Two trajectories can arrive at sufficiently similar present-state fields \(P\) while retaining
**different values of `stabilityTimerSeconds`**, because their prior histories differ.

The timer's dependence on **`burstEwma`** — in addition to present-state reset drivers — gives it a
stronger claim to independently retained **input-history** information than `memoryTimerSeconds`,
which is determined by the activation trajectory alone (`[SRC]` Stage-1 §2.1–2.2).

The experiment tests whether such a difference is **recoverable from the timer after conditioning on
the present state**. It does **not** assume that this information is unavailable to an agent with
access to its complete observation and action history (Claim D, §8).

---

## 2. Experimental conditions

Two histories with the **same total input inventory** and the **same final common input sequence**:

- **H-CONTINUOUS:** a sustained qualifying history without interruption.
- **H-INTERRUPTED:** a history containing a controlled interruption that resets the stability timer,
  followed by the **same** final qualifying sequence used in H-CONTINUOUS.

### 2.1 The reset must be verified, not assumed

The stability condition (source-defined, `[SRC]` [java_faithful_substrate.py#L562-L566](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L562-L566)):

```
stable = (prevA ∈ [0.08, 1.0]) ∧ (prevM ≥ 0.03) ∧ (prevD ≥ 0.05) ∧ (burstEwma < 0.04)
```

The interruption must **actually falsify one conjunct** and drive the timer to `0.0`. Do **not** assume
a reduced input resets the timer. Two candidate reset mechanisms (developed as **separate families**
in §9), each to be recorded as an actual event:

- **B1 (burst reset):** a controlled impulse raising `burstEwma ≥ 0.04`. Margin is thin —
  `IMPULSE = 0.037` sits **just below** `sBurstRateThreshold = 0.04` (`[SRC]` [run_n1d_pilot.py#L55](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py#L55), [java_faithful_substrate.py#L77](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L77)); a sustained harvest approaches but does not exceed it, so a reset requires a **deliberate burst** above 0.04.
- **B2 (state reset):** a drop that pushes `prevA < 0.08`, or `prevM < 0.03`, or `prevD < 0.05`.

### 2.2 The common final sequence must be legal

The final common sequence must satisfy **all** continuation conjuncts, **including `burstEwma < 0.04`**,
so it neither resets nor (in Regime I) crosses qualification for the wrong member. It must be applied
**byte-identically** to both members (same steps, same sites, same amplitude).

### 2.3 Operational definition of "equal input inventory"

The hypothesis requires equal total input **inventory** and an identical final common sequence. Because
"equal inventory" is otherwise ambiguous, it is defined by which dimensions are **constrained** and
which are **intentionally allowed to differ**.

**Constrained equal (must hold):**

- **I-1** the final common sequence is **byte-identical** (same steps, sites, amplitudes);
- **I-2** the **per-site cumulative input** over the whole schedule is equal — `Σ_t input(site, t)`
  equal for every site — which subsumes equal total magnitude **and** equal spatial distribution;
- **I-3** the **site set** is identical (fixed pools).

**Intentionally allowed to differ (recorded as covariates):**

- **V-1** the **temporal distribution** of input (where in time the interruption sits), and, for B1,
  its **temporal concentration** (a burst);
- **V-2** the resulting **timer value(s)**.

The **sole intended manipulation is temporal**. A pair can hold equal totals while differing in
temporal (and, for B1, instantaneous-amplitude) distribution, so the design does **not** claim the
inventories are identical in every respect: it constrains the aggregate and spatial dimensions, and
**records** the temporal dimension. A positive result must not be attributable to an *unconstrained*
input difference — hence C3 (§3.2) and the B1/B2 family separation (§9). B1's burst changes temporal
concentration **and** activates the gate-independent `rate_loss` pathway, so B1 pairs are the most
exposed to this confound.

---

## 3. Regime structure and the four dynamical-equivalence conditions — **[resolves R1]**

### 3.1 Four distinct conditions (the core correction)

Earlier text stated *"equal gate ⇒ identical P dynamics at the measurement point."* That implication
is **too strong** and is hereby withdrawn. Four different conditions must be kept separate:

| # | Condition | Exact meaning | How verified |
|---|---|---|---|
| **C1** | **Equal stability-gate output** | `stabilityFormationGate₁ = stabilityFormationGate₂` | read both gate values at measurement |
| **C2** | **Matched present-state fields** | `P₁ ≈ P₂` (`A,M,D,B,S,transport`) | frozen P-only matcher (§5) |
| **C3** | **Matched remaining dynamically relevant hidden variables** | every X accumulator *other than* `stabilityTimerSeconds` agrees within a pre-registered tolerance | measure `burstEwma, activationExposure, flowExposure, extentE, memoryTimerSeconds` at measurement |
| **C4** | **Equivalent subsequent dynamics** | `Ṗ₁ ≈ Ṗ₂` under an identical continuation | short dynamic probe: compare the two trajectories' per-field time-derivatives over the shared sequence |

**Logical structure (corrected in Rev 3).** `C1 ⇏ C2` (equal gate says nothing about the fields);
`C2 ⇏ C3` (P matching says nothing about the X accumulators). Critically, **`C1 ∧ C2 ∧ C3 ⇏ C4`**:
C1–C3 are increasingly stringent *controls that support a C4 test*; they **do not imply** C4. C4 is an
**empirical property that must be measured**. Even when every listed variable agrees within tolerance,
numerical differences, **omitted (unenumerated) state**, or differences in the substrate's effective
inputs can still produce derivative differences. Therefore:

> **G₁ = G₂ ⇏ Ṗ₁ = Ṗ₂**, and **C1 ∧ C2 ∧ C3 does not imply C4** — C4 is *measured*, not derived.

This matters because a positive historical-decoding result obtained under `C1 ∧ C2` could otherwise be
attributed to a **co-varying hidden variable** (`burstEwma`, `activationExposure`, `flowExposure`,
`extentE`, or `memoryTimerSeconds`) rather than to `stabilityTimerSeconds`. The C4 test is a **short,
threshold-safe probe** defined in §3.5; its stopping rule ensures it cannot silently become the latent
gate-divergence test (§10).

### 3.2 Every dynamically relevant hidden variable (source-grounded)

`P = {activation, memory, fieldDepth, baseline, structuralResistance, transport}`
`X = {memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE}`
(`[SRC]` [run_n1d_pilot.py#L58-L60](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py#L58-L60)).

A read-only sweep of every read-site of the X fields shows that **all six are dynamically relevant** —
each perturbs at least one P-derivative (`[SRC]` [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py)):

| Hidden variable | P-derivative pathway(s) | Source lines |
|---|---|---|
| `memoryTimerSeconds` | `→ memoryFormationGate → formation·gate → dM` | [#L555-L560](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L555-L560), [#L398-L400](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L398-L400) |
| `stabilityTimerSeconds` | `→ stabilityFormationGate → organization_build → dS` | [#L571-L572](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L571-L572), [#L461-L462](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L461-L462) |
| `burstEwma` | **(a)** stability reset driver (condition only); **(b)** `burst_excess = max(0, burstEwma−0.04) → rate_loss = 1.5·excess² → dS` — **independent of the gate** | [#L566](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L566), [#L459-L460](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L459-L460) |
| `activationExposure` | `→ a_exp_sat → depth ledger → dD` (gain 2.0e-4) | [#L422-L429](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L422-L429), [#L443](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L443) |
| `flowExposure` | `→ flow_sat → depth ledger → dD` (gain 1.0e-4) | [#L423-L431](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L423-L431), [#L443](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L443) |
| `extentE` | `→ ctx.extent → depth ledger → dD` (gain 1.5e-4) | [#L433](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L433), [#L443](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L443) |

**Two consequences that shape the design.**

1. **`burstEwma` has a second, gate-independent pathway.** Because `rate_loss` depends only on the
   *excess* above 0.04, this pathway is **exactly zero for both members** whenever both are below
   0.04 (`rate_loss = 1.5·max(0, burstEwma−0.04)² = 0`). So in Regime I (which requires
   `burstEwma < 0.04` to keep the timer accumulating), the `burstEwma → dS` confound is *neutralized
   at that instant by construction* — **but only while both remain below threshold**. During a B1
   burst it is active for one member and not the other.
2. **The `dD` confound is not threshold-gated.** `activationExposure`, `flowExposure`, and `extentE`
   enter the depth ledger continuously, so they perturb `dD` continuously. Even when P is matched to
   tolerance and both gates are equal, differing hidden `aExp/fExp/extentE` can drive divergent
   future `D`. These must therefore be **matched or bounded** (C3), not assumed equal.

> Present-state-derived, non-accumulator quantities (e.g. `coherenceGate`, `regionalBaselineTarget`,
> `aspectExposure`, stencil neighbours) are functions of the matched fields and the shared input /
> site geometry; they are covered by P matching **provided the site alignment and field ordering are
> identical** (§5). They are not free hidden state.

**Verification boundary (retained).** This enumeration is derived from the Stage-1 read-only source
sweep ([PHASE_N1D_STAGE1…](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_STAGE1_STABILITY_TIMER_SOURCE_AUDIT.md),
§2, §4). Its **completeness is an audit claim, not a proof**: it establishes that the six listed X
fields are dynamically relevant, but it does **not** by itself guarantee no *other* state or
effective-input term was overlooked. The statement that C1–C3 are sufficient attribution controls is
therefore **conditional on that enumeration being complete**. Stage 2 was assessed against the design
text; an independent re-read of the frozen Python that formally certifies enumeration completeness is
**not** claimed here, and would be required before C3 is treated as exhaustive.

### 3.3 Precise definition of a **valid Regime I pair**

A pair may be labelled a *clean* Regime I pair for the purpose of attributing a decoded difference to
`stabilityTimerSeconds` **iff all of C1–C6 hold**:

- **C1** equal stability-gate output (both `0` for I-a; both `1` for I-b);
- **C2** all six P fields matched within the frozen tolerances (per-field, §5);
- **C3** all other dynamically relevant hidden variables matched within pre-registered tolerance
  `τ_X` — i.e. `burstEwma, activationExposure, flowExposure, extentE, memoryTimerSeconds` agree
  within `τ_X`, **or** their combined P-derivative contribution is shown to be below a
  pre-registered influence floor (`F_X`);
- **C4** dynamic agreement: under the shared continuation, `|Ṗ₁ − Ṗ₂|` stays within a pre-registered
  dynamic tolerance;
- **C5** **signal present:** `stabilityTimerSeconds` differs by at least a pre-registered minimum
  `Δ_min` (otherwise there is nothing to decode);
- **C6** measured as one **independent schedule-level** unit (§6).

A pair satisfying `C1, C2, C5` but **not** `C3` is a **confounded** pair: it is recorded and reported
separately and is **never pooled** with clean pairs. A positive decoding result on a confounded pair
cannot be attributed to the timer without controlling for the co-varying hidden variables.

### 3.3.1 Numerical thresholds — resolution of the Rev-2 conflict (blocking)

Rev-2 asserted both *"`C5` and `Δ_min` are fixed before the pilot"* **and** *"the Stage-3 pilot fixes
feasible values."* Those are incompatible: `τ_X`, `F_X`, `Δ_min`, and the C4 tolerance `ε_dyn` **decide
whether a pair is clean**, so they must not be selected after seeing which pairs retain a signal.
Resolution (binding):

1. **Threshold *rules* (functional form) are frozen here.** Threshold *values* are frozen at **Stage 5**.
   Three of the four (`τ_X, F_X, ε_dyn`) are computed from a **pre-registered deterministic function of
   the Stage-3 covariate distributions only**; that function **must not reference** history labels,
   timer differences, or which pairs retain signal. The fourth, `Δ_min`, is **not** a Stage-3-derived
   quantity — it measures *decodability* by a decoding instrument, which Stage 3 does not test — so it is
   supplied as a **separately specified, pre-registered input to Stage 5** (item 4 below). No threshold
   value may be selected after observing which pairs retain a signal.
2. **Stage 3 does not assign clean/confounded status.** It reports the joint distributions of
   (per-field P residuals, hidden-variable spreads, timer differences) and a generation-yield estimate
   (§6). Clean/confounded labels are assigned only **after** the thresholds are frozen (Stage 5).
3. Provisional *rules* (anchor values illustrative only; final values re-derived from data):

   | Threshold | Rule | Provisional anchor |
   |---|---|---|
   | `τ_X,k` (hidden match tol.) | `q · MAD_k` — `MAD_k` = pilot median-absolute-deviation of hidden variable `k` across schedules; `q` fixed at freeze | `q = 0.10` |
   | `F_X` (influence floor) | a floor on the **combined** non-target hidden contribution to each P-derivative | ≈ substrate numerical floor `EPS_ABS = 1e-9`; final = measured per-step dispersion |
   | `Δ_min` (min signal) | **separately specified Stage-5 input** — *not* Stage-3-derived: the minimum timer difference an authorized interpreter can decode above its measured noise floor, fixed by a pre-registered interpreter-noise characterization | provisional `8 steps = 2 s` (illustrative only; **not** an acceptance threshold) |
   | `ε_dyn` (C4 tol.) | derivative-difference dispersion measured on **matched null pairs** (no intended manipulation) | derived at Stage 5 |

**`Δ_min` dependency (binding, resolves the Rev-3.1 blocker).** `Δ_min` bounds *decodability*, a property
of the decoding instrument, not of the Stage-3 substrate distributions. It is therefore an **explicitly
separate input to Stage 5**, derived from a pre-registered interpreter-noise characterization and frozen
at Stage 5 **before** any confirmatory clean/confounded labelling. Stage 3 must **not** attempt to derive
or justify a `Δ_min` value, and must **not** treat the provisional `8 steps` as an acceptance threshold:
it reports generation yield as a function of the **observed timer-difference distribution** (§6.1). The
final yield is recomputed once `Δ_min` is frozen at Stage 5.

If the rules for `τ_X, F_X, ε_dyn` cannot be justified from Stage-3 distributions, **Stage 3 remains a
pure distribution/feasibility measurement** and no pair is ever labelled clean.

### 3.4 Regime I and Regime II

- **Regime I-a (sub-threshold, preferred):** both timers `< 120 s ⇒ both gates = 0`; different raw
  values; no reset during the final sequence. *(Gate-inert, NOT saturated.)*
- **Regime I-b (saturated):** both timers `≥ 300 s ⇒ both gates = 1`; different raw values.
- **Regime II (gate-live, secondary):** one timer in the qualification/ramp region, the other in a
  different gate regime ⇒ different present-state dynamics ⇒ a **functional** effect **and** an
  irreducible present-state matching problem. Do **not** pool Regime II with the primary equal-gate
  Δ-history analysis; a failed match there is **not** evidence against historical information.

### 3.5 The short C4 probe (threshold-safe — must not become the §10 test)

C4 is measured over a **short** continuation whose **stopping rule guarantees no member crosses its
gate threshold during the probe**:

```
τ_probe  <  120 s − max_i t_meas,i          (Regime I-a: both timers sub-threshold at measurement)
```

- For the §4.3 I-a budget (`max_i t_meas,i = 100 s`), the bound is `τ_probe < 20 s` (80 steps); use a
  margin (provisional `τ_probe ≤ 60 steps = 15 s`) so **no** member reaches 120 s.
- Over the probe, compare `Ṗ₁` and `Ṗ₂` **per field** and report the maximum discrepancy against
  `ε_dyn` (§3.3.1). This measures **initial dynamical agreement** under the shared input.
- The probe **stops before any threshold crossing.** Any continuation that deliberately lets a timer
  cross qualification is the **separate** §10 downstream probe, whose output is the **latent functional
  consequence**. C4 and §10 must **not** be merged: a crossing-threshold divergence is a *finding*
  (latent consequence), **not** a C4 failure. Confusing the two would misclassify latent functional
  coupling as a failure of initial dynamical matching.

---

## 4. Timing — total horizon vs common-tail duration — **[resolves R2]**

Source timestep `Δt = 0.25 s` (`[SRC]` [java_faithful_substrate.py#L84](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L84)) ⇒ **4 steps = 1 s**.

| Event | Elapsed | Steps |
|---|---:|---:|
| Stability qualification begins (`gate > 0`) | 120 s | 480 |
| Stability ramp completes (`gate = 1`) | 300 s | 1,200 |
| Memory qualification / saturation (contrast) | 10 s / 15 s | 40 / 60 |

**Correction.** The Rev-1 phrase *"480 steps (120 s)"* for Regime I-a conflated the **qualification
threshold** with a **total-horizon prescription**. A 480-step *total* horizon does **not** imply a
480-step *common sequence*. The six quantities below are now specified separately and are **not**
interchangeable.

### 4.1 The six quantities (must be reported independently)

| Symbol | Quantity | Notes |
|---|---|---|
| `T` | **total experiment duration** | identical for both members (same measurement step) |
| `τ_pre` | **pre-interruption qualifying duration** | shared prefix before any interruption |
| `τ_int` | **interruption duration** | `0` for H-CONTINUOUS |
| `τ_rec` | **post-interruption re-qualification duration** | `0` for H-CONTINUOUS; ≥0 for H-INTERRUPTED |
| `τ_c` | **common final-sequence duration** | the byte-identical tail; chosen for P convergence |
| `t_start,i` | **timer value at start of the common sequence** | member-specific; *is* the retained difference source |
| `t_meas,i` | **timer value at measurement** | `= t_start,i + τ_c` **if** the member qualifies continuously over the tail |

Relation (steps): `T = Q + I + R + C`, with `τ_pre = Q·Δt`, `τ_int = I·Δt`, `τ_rec = R·Δt`,
`τ_c = C·Δt` (`Δt = 0.25 s`). Both members share the **same `T`** and the **same `C`**; the
**common sequence begins at step `T − C`**. For H-CONTINUOUS, `I = R = 0`. For H-INTERRUPTED the timer
is driven to `0` within the interruption window `[Q, Q+I)` (the exact reset step is the first step at
which a conjunct fails); then `t_start,INT ≤ R·Δt` (equality only if the stability band is restored
immediately at the window's end).

### 4.2 Constraint equations

Because a continuously-qualifying member accumulates `1 s` of timer per `1 s` elapsed:

```
t_meas,i = t_start,i + τ_c                     (i ∈ {CONT, INT}; if qualifying over the tail)

Regime I-a:  max_i t_meas,i  <  120 s          (⇒ both gates = 0)
Regime I-b:  min_i t_meas,i  ≥  300 s          (⇒ both gates = 1)
Regime II :  t_meas crosses the 120 s (or 300 s) boundary between the members
```

**Key corollary.** If H-CONTINUOUS qualifies from step 0, then `t_start,CONT = T − τ_c` and therefore
`t_meas,CONT = T`. So for Regime I-a:

> **`T < 120 s` (i.e. `T < 480 steps`).** The existing 400-step (100 s) apparatus is therefore
> **already admissible for Regime I-a** — the longer horizon is required **only** for I-b (≥1200 steps)
> and Regime II (>480 steps). The retained difference is then set by the interruption time,
> `t_meas,CONT − t_meas,INT = (time since reset)`, not by lengthening `T`.

### 4.3 Worked budgets (pre-registration candidates; to be frozen at Stage 5)

Segment lengths in the form `steps (seconds)`; `Δt = 0.25 s`. The common sequence begins at step `T − C`.

| Regime | Member | `Q = τ_pre` | `I = τ_int` | `R = τ_rec` | `C = τ_c` | interruption window | `t_start` | `t_meas` | gate |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| **I-a** | CONT | 300 (75) | 0 | 0 | 100 (25) | — | 75 s | 100 s | 0 |
| **I-a** | INT | 200 (50) | 40 (10) | 60 (15) | 100 (25) | [200, 240) | 15 s | 40 s | 0 |
| **II** | CONT | 700 (175) | 0 | 0 | 200 (50) | — | 175 s | 225 s | 0.58 |
| **II** | INT | 560 (140) | 40 (10) | 100 (25) | 200 (50) | [560, 600) | 25 s | 75 s | 0 |
| **I-b** | CONT | 1400 (350) | 0 | 0 | 200 (50) | — | 350 s | 400 s | 1 |
| **I-b** | INT | 150 (37.5) | 50 (12.5) | 1200 (300) | 200 (50) | [150, 200) | 300 s | 350 s | 1 |

All budgets are **candidates**; the Stage-3 pilot fixes feasible values subject to the §4.2
constraints and the §4.4 sustainability risk. The **reset step** is the first step of the interruption
window at which a conjunct fails (for B1, the step at which `burstEwma` first reaches `≥ 0.04`; for B2,
the step at which `A/M/D` leaves band).

### 4.4 Central construction risk (OPEN — Stage-3 pilot must resolve it)

The stability band requires `prevA ∈ [0.08, 1.0]` **while** `burstEwma < 0.04`. With `IMPULSE = 0.037`
this is a **thin margin**: continuous harvesting holds `burstEwma` just below 0.04, while resting lets
`A` decay below 0.08. **Whether the band can be sustained for ≥ 120 s (or ≥ 300 s) at a site is not
established read-only.** If the band cannot be held that long, Regimes I-b and II may be
**unreachable**; that outcome is a *feasibility* result (§12), not evidence against historical
information.

---

## 5. Present-state and hidden-state matching

### 5.1 P matching (frozen, unchanged)

Use the **frozen P-only matcher** (`[SRC]` [run_n1d_pilot.py#L63-L80](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py#L63-L80)).

- Timer values and **all** X variables remain inaccessible to matching (`test_matcher_blindness`).
- Use the **existing frozen P-field definitions and matching metrics**; do **not** loosen tolerances
  after examining timer differences.
- Report **each P-field residual separately**, alongside the joint match result; report **peak
  displacement** and **spatial-correlation** requirements independently.
- Preserve **site alignment and field ordering**; **record failed pairs** rather than replacing them
  adaptively. The matcher must not use the history label, timer value, or any X-derived quantity.

### 5.2 Hidden-state control (new — C3)

Independently of the (blind) matcher, **measure and record** the other five X accumulators at the
measurement point, and compute their combined contribution to the P-derivatives where they act:

- `burstEwma` — record value; compute `rate_loss = 1.5·max(0, burstEwma−0.04)²` for each member;
- `activationExposure`, `flowExposure`, `extentE` — record; compute their ledger terms `→ dD`;
- `memoryTimerSeconds` — record; compute its gate.

Classify the pair per §3.3 (clean vs confounded). This step **does not feed the matcher**; it is a
post-hoc attribution control that runs on quantities the matcher is forbidden to see.

---

## 6. Independent experimental units

The experimental unit is an **independently generated history schedule** — not a grid cell, a repeated
observation, or a spatial copy. Generate schedules using independently varied interruption
characteristics: **duration**, **timing**, **pre-interruption qualifying duration**, and **input
amplitude** where the frozen protocol permits.

Use a **fixed, pre-registered generator and seed policy**. Repeated measurements or tails from one
schedule remain in the **same statistical partition** (grouped splits by schedule identity; both
members of a pair stay on the same side). The confirmatory design must satisfy the **D-12 ≥ 8
independent held-out examples per class** requirement.

**Proposed generator (pre-registration candidate).** Each schedule is the tuple
`(reset_family ∈ {B1,B2}, t_interrupt, duration_interrupt, pre_qualifying_duration, amplitude)`, drawn
from a fixed grid with a fixed seed; the site set is fixed (e.g. the frozen row-8 pools
`[run_n1d_pilot.py#L83-L85](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py#L83-L85)`),
so identity is carried by the time-schedule, not by position. **B1 and B2 schedules occupy separate
families and are never pooled** (§9.3).

### 6.1 Generation yield vs the D-12 confirmatory floor

These are related but **not identical** requirements, and must not be conflated:

- **Stage 3 (feasibility)** *estimates the generation yield* — how many **independent schedules**
  produce a structurally qualifying pair (band sustained, reset fired, P matched) — reported as a
  function of the **observed timer-difference distribution**, *not* gated by any provisional `Δ_min`
  value (§3.3.1). It does **not** produce held-out study examples, does **not** label pairs clean, and
  does **not** finalise the yield; the final yield is recomputed once `Δ_min` is frozen at Stage 5.
- **D-12 (confirmatory)** requires **≥ 8 independent held-out examples per class** for the eventual
  analysis, partitioned by schedule identity.

**Non-independence rule (binding).** Repeated tails, spatial sites, and the two members of a pair are
**not** independent schedules. A large number of *records* does not compensate for a small number of
independent *histories* — the prior AE feasibility analysis produced 188 records from only **17
independent schedules**, so its effective unit was 17, not 188. Stage 3 reports the **schedule count**
as the yield, never the record count.

---

## 7. Measurements

For every generated pair, record:

1. history-schedule identity, class, and reset family (B1/B2);
2. **actual reset-condition events** (which conjunct fired, at which step);
3. the §4.1 quantities: `T, τ_pre, τ_int, τ_rec, τ_c, t_start,i, t_meas,i`;
4. `burstEwma` at start-of-common and at measurement (both members);
5. `activationExposure`, `flowExposure`, `extentE`, `memoryTimerSeconds` at measurement (both members);
6. **gate output** for both trajectories (`stabilityFormationGate`);
7. **all P-field matching residuals** (per field) and the joint P-match outcome;
8. timer difference at measurement and whether it survives **without** a subsequent reset;
9. the **C3 hidden-state controls** — per-variable spread and the §5.2 influence terms — reported as
   **distributions only** (clean/confounded labels are deferred to Stage 5, §3.3.1);
10. Regime membership (I-a / I-b / II); for Regime I, the **C4** derivative-agreement residual measured
    by the **short probe** (§3.5), reported **separately** from the §10 downstream `Δt_crossing`.

Do **not** interpret a surviving raw timer difference as proof of independent historical information
until present-state matching (§5.1) **and** the C3 hidden-state control (§5.2) are both established.
In Stage 3, record only covariate/timer **distributions and yield** (§6.1); do **not** assign
clean/confounded labels.

---

## 8. Claims and outcome interpretation — **[resolves R4]**

### 8.1 Distinct claims

| Claim | Statement | Established by |
|---|---|---|
| **A — snapshot-level retention** | a matched P configuration retains a measurable timer difference associated with the prior history | Regime I construction + measurement |
| **B — snapshot-level decoding** | a permitted interpreter recovers the history class from the timer after conditioning on P | separately reviewed interpreter-feasibility stage |
| **C — immediate functional consequence** | a standardised subsequent input produces different substrate responses *now* because the gates differ | Regime II / gate-live probe |
| **D — agent-level non-reconstructibility** | an agent **cannot** reconstruct the timer from its own observation/action history | a **separate** receiver-information analysis |

**Claim D is not established by Claims A–C.** `stabilityTimerSeconds` depends on `burstEwma`, which is
**absent from the 32-dim observation**; a receiver with sufficient state/input access *might*
reconstruct it, but that is **not demonstrated**. Snapshot-level and agent-unavailable information are
**different objects**.

### 8.2 Retained vs functional — three outcomes (the added distinction)

A different timer value with matched P is **not** a single result; interpretation depends on the gate
behaviour **now** and **later**:

| Observable outcome | Interpretation |
|---|---|
| different timer, **P matched**, **gates equal**, **C3 clean** | **snapshot-level historical retention** (strongest; attributable to the timer) |
| different timer, **P matched**, **gates equal**, **C3 confounded** | retention entangled with a co-varying hidden variable — **cannot** be attributed to the timer without controlling for `burstEwma/aExp/fExp/extentE/memTimer` |
| different timer, **P matched**, **gates differ now** | **immediate functional consequence** (Regime II; pooled separately) |
| different timer, **P matched**, **gates equal now**, different future crossing | **latent future functional consequence** → measured by the **separate downstream probe** (§10) |
| timer differs but interpreter cannot decode it | **retention without demonstrated recoverability** |

> Two sub-threshold timers can have **equal gates at measurement** yet **cross the 120 s threshold at
> different future times**. That latent divergence is a **legitimate but distinct** question; it must
> **not** be recorded as an immediate gate-live effect, and it must **not** be folded into the Regime I
> decoding result.

---

## 9. Reset mechanisms as separate feasibility families — **[resolves R3]**

B1 and B2 are **separate experimental families**. They impose **different state disturbances** and must
**not** be mixed in a single Δ-history pool.

### 9.1 B1 — burst reset: five sequential feasibility requirements

For a deliberate burst to be a *valid* B1 reset that leaves a measurable retained difference, **all
five must hold, in order**. The pilot must verify each; failure of any one is a feasibility result, not
evidence about historical information.

| # | Requirement | Source |
|---|---|---|
| B1-1 | the burst raises `burstEwma` to `≥ 0.04` (**crosses** the threshold) | [#L547-L548](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L547-L548) |
| B1-2 | that sample **actually resets** `stabilityTimerSeconds` to `0.0` | [#L562-L570](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L562-L570) |
| B1-3 | afterwards `burstEwma` **falls back below 0.04** (else the timer can never re-accumulate) | τ = 5 s decay, [#L547-L548](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L547-L548) |
| B1-4 | the other conjuncts are **restored** (`A ∈ [0.08,1.0]`, `M ≥ 0.03`, `D ≥ 0.05`) | [#L562-L566](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L562-L566) |
| B1-5 | **enough** re-accumulation time remains to reach `Δ_min` at measurement, **while** keeping `t_meas` inside the regime band (§4.2) | design constraint |

**Attribution warning.** While `burstEwma ≥ 0.04`, the gate-independent `rate_loss → dS` pathway is
**active** (`[SRC]` [#L459-L460](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L459-L460)). B1 is therefore intrinsically a **state-disturbing** reset: it changes `burstEwma` *and* perturbs `dS`. This is exactly why C3 must be checked on B1 pairs.

### 9.2 B2 — state reset: separate family

B2 resets the timer through a *different* conjunct (`A < 0.08`, or `M < 0.03`, or `D < 0.05`). It does
**not** require a burst, so it leaves `burstEwma` comparatively undisturbed — but it perturbs whichever
field conjunct it uses (dropping `A` also perturbs `dA`, `dD`, transport, …). B2 therefore carries its
**own** disturbance profile. Its feasibility requirements mirror B1-2 … B1-5 with the state-conjunct in
place of the burst.

### 9.3 Separation rule

- Every schedule is tagged with its family; **B1 and B2 results are reported separately** and are
  **never pooled**.
- A family that fails its feasibility checklist is recorded as **infeasible**, not as negative evidence.
- Do **not** substitute one family for the other after seeing results.

---

## 10. Downstream test for latent gate divergence — **[new; item 5]**

A **separate, secondary** probe, run **after** the measurement state is retained, tests the latent
future divergence flagged in §8.2. It is **not** part of the Regime I decoding result.

**Procedure.** From the retained state, apply a **standardised qualifying sequence** (byte-identical to
both members), and record the step at which each member's `stabilityFormationGate` first departs
from `0` (crosses 120 s). Report:

```
Δt_crossing = t_cross,2 − t_cross,1        (members with t_meas unequal)
```

**Rules.**

- Report `Δt_crossing` **separately** from the Regime I retention/decoding result.
- Interpret it as a **latent future functional consequence** (Claim C-latent), **not** an immediate
  gate-live effect.
- Meaningful only when both members were **gate-inert with different timers** at measurement.
- Same standardization and blindness rules as §5; no tuning after observing outcomes.

---

## 11. Stage-2 exit criteria

Stage 2 is complete when the design specifies:

- the exact interruption and continuation schedules (§2, §6);
- the operational **input-inventory** definition — constrained vs allowed-to-differ (§2.3);
- the qualifying/reset conditions used to generate each history (§2.1) and the **B1 five-step /
  B2 checklist** (§9);
- the **four conditions C1–C4** (with C4 *measured*, not implied) and the **clean/confounded
  definition C1–C6** (§3);
- the **threshold rules** for `τ_X, F_X, ε_dyn` (§3.3.1), the **separate Stage-5 input** definition for
  `Δ_min` (§3.3.1), and the **short C4-probe** stopping rule that keeps it below the qualification
  threshold (§3.5);
- the Regime I / Regime II classification, including hidden-state control (§3, §5.2);
- the **six timing quantities** `T, τ_pre, τ_int, τ_rec, τ_c, t_start, t_meas` and their constraint
  equations (§4);
- the fixed P-only matching procedure (§5.1);
- the independent schedule-generation and partitioning strategy, with B1/B2 families separated (§6, §9)
  and the **yield vs D-12** non-independence rule (§6.1);
- the measurements and failure classifications (§7);
- the boundary between snapshot-level and agent-level information (§8);
- the **separate downstream gate-divergence probe** (§10).

**Stage-3 scope (tightly bounded).** Stage 3 is a **distribution/feasibility pilot** answering only
*"can the required pairs actually be generated, and at what yield?"* — i.e. can the band be sustained,
does the reset fire, do members reconverge in P, and what are the measured distributions (P residuals,
hidden-variable spreads, timer differences) needed to freeze the §3.3.1 `τ_X, F_X, ε_dyn` thresholds.
`Δ_min` is **not** a Stage-3 output (separate Stage-5 input, §3.3.1), so Stage 3 reports yield as a
function of the observed timer-difference distribution. It does **not**
classify pairs clean/confounded, does **not** run an interpreter, does **not** attempt to prove the
temporal-information hypothesis, and does **not** freeze the confirmatory design.

Stage 2 does **not** authorize pilot execution, confirmatory execution, substrate modification, or
agent training.

---

## 12. Decision rule

- If **Regime I pairs cannot be generated**, classify as feasibility failure or inconclusive
  **according to the cause** (band unreachable / reset not firing / P not matching).
- If **clean matched pairs retain different timers**, proceed to a **separately reviewed
  interpreter-feasibility stage** (Claim B).
- If only **confounded** pairs are obtainable, report retention **without** timer attribution.
- If the **timer difference disappears before measurement**, do **not** claim the substrate lacks all
  historical information.
- If **Regime II produces unmatched P fields**, report the functional coupling and the matching failure
  **separately**.
- Do **not** expand into additional accumulator investigations merely to rescue an unsuccessful
  stability-timer design.

---

## 13. Open questions carried to Stage 3 (pilot)

| # | Question | Blocking? |
|---|---|---|
| Q1 | Can the stability band (`burstEwma < 0.04` ∧ `A ∈ [0.08,1.0]` ∧ `M ≥ 0.03` ∧ `D ≥ 0.05`) be sustained ≥ 120 s (and ≥ 300 s) at a site? | yes — gates I-b and II |
| Q2 | Does a controlled interruption (B1 **or** B2) verifiably reset the timer, and do the members reconverge in P? | yes |
| Q3 | For each family, do B1-1…B1-5 (or the B2 analogue) hold in sequence? | yes — family feasibility |
| Q4 | How many **independent schedules** produce a *structurally* qualifying pair (band sustained, reset fired, P matched), expressed as a **yield-vs-timer-difference distribution** — *not* gated by the provisional `Δ_min`, and not a final acceptance threshold? — **yield only**; no clean/confounded labelling; final yield recomputed once `Δ_min` is frozen at Stage 5 | yes — D-12 seed estimate (§6.1) |
| Q5 | Do the other hidden variables (`burstEwma, aExp, fExp, extentE, memTimer`) co-vary with the timer difference strongly enough to confound C3? | yes — attribution |
| Q6 | Is a surviving timer difference gate-live or inert at measurement? | no — classification only |
| Q7 | Are the §3.3.1 threshold rules for `τ_X, F_X, ε_dyn` derivable from the measured Stage-3 **distributions** without referencing timer-difference outcomes? (`Δ_min` is **exempt** — it is a separate Stage-5 input, §3.3.1) | yes — else Stage 3 stays distribution-only (§3.3.1) |
| Q8 | How far do the constrained inventory (per-site totals) and the allowed-to-differ **temporal** distribution (V-1) diverge across B1/B2, and does V-1 co-vary with the timer? | yes — attribution (§2.3) |

---

*End of Stage-2 design (Rev 3.1). FROZEN. Stage-3 pilot execution authorized separately by the owner (2026-12-09). Additive; no other artifact modified.*
