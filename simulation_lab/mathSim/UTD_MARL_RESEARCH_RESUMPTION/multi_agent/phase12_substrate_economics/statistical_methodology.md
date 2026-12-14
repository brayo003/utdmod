# Phase 12 — Statistical Methodology (Deliverable 6)

**Phase:** 12 — Substrate Interaction Economics and Viability Audit
**Scope:** Phase G. Define the true experimental unit, separate deterministic from stochastic
replication, state exactly what population (if any) an inference applies to, and report descriptive
statistics for every configuration.

---

## 1. The true experimental unit

The production environment is **deterministic** given (initial state, seed, scripted action
sequence). Every Phase-12 episode uses:

- fixed `grid = (32,32)`, `steps = 800`, `seed = 0`, and `impulse/regen/resource` at their
  registered production values;
- fixed, scripted policies (no learning, no exploration);
- fixed initial positions.

Therefore **one configuration = one deterministic trajectory**. The 800 timesteps within an episode
are **not independent observations**; they are a single autocorrelated path. Treating timesteps as
samples would be a pseudo-replication error.

**Experimental unit of this audit = one (geometry, schedule, resource) configuration.** Repeated
timesteps are *within-unit* observations. Repeated runs of the same configuration are **deterministic
replications** (bit-identical), not stochastic replications.

An explicit deterministic-replication invariance check is available: the `local_stat` arm is run in
multiple phases (`phase_D2`, `phase_F`, `p12_selfcondition_control`) with identical configuration and
returns bit-identical totals (`87.99534677106438`) — `test_phase12_analysis` and the coupling test
corroborate this (`phase_F` coupling-on/off identical to 15 significant figures).

---

## 2. What was and was not randomized

- **Not randomized:** the configurations. The eight geometries inherited from the previous audit, the
  dwell values, and the resource levels are **fixed deterministic choices**, not a random sample.
- **Not randomized:** the sender/receiver schedules. They are **scripted, documented** plans (§
  constraints: no learned communication protocol, no artificial channel).

Consequently the eight fixed geometries **must not** be described as a sample from a larger
population, and the previous t-confidence / bootstrap intervals **must not** be reused as population
intervals. This audit does not compute them.

---

## 3. What inferential tests are (and are not) used

| test | used? | justification |
|---|---|---|
| paired sign-flip permutation | **no** | the unit is a deterministic configuration, not an independent seed; exchangeability under `H0` is not established for fixed geometries |
| t / bootstrap confidence intervals | **no** | no defensible sampling model; would manufacture spurious precision |
| exact sign / rank counts | **no** | N too small and non-random for a defensible population claim |

Where a sign-symmetry or exchangeability assumption would be required, it is **not** invoked. No
p-value is reported because **there is no defensible inferential population**. Per spec §8, the audit
reports **descriptive** results instead of manufacturing significance.

**What *is* asserted** is the existence of an **exact arithmetic identity** (the reward identity,
`max_abs_residual = 0.0`) and **exact paired differences** between arms under matched initial
conditions and matched horizons. These are measurements, not statistical inferences.

---

## 4. Descriptive summaries (per family, not a population)

The following describe the *tested* configurations only. They are not estimates of any larger
population.

### Break-even margin `trace − local` (sequential, dwell 400), R ∈ {100, 10, 1}
`{+42.27201240555961, +44.46689960385213, +53.00298673330337}`
min `+42.2720`, max `+53.0030`, mean `+46.5806`, median `+44.4669`, sd `5.6167` (n = 3, descriptive).

### Sender-attributable margin `trace − self_own` (sequential, dwell 400), R ∈ {100, 10, 1}
`{+4.759042630030493, +4.7590426300303506, +4.759042630030365}`
min `+4.759043`, max `+4.759043`, mean `+4.759043`, median `+4.759043`, sd `≈ 6.3e-14` (n = 3).
→ **effectively constant across resource regimes** (an activation-timing residual).

### Joint sender-attributable margin `receiver_joint − receiver_suppress`, R ∈ {100, 1}
`{+37.97256680997219, +37.97256680997221}` min `+37.9726`, max `+37.9726` (n = 2).

### Joint receiver gain vs self `receiver_joint − receiver_self`, R ∈ {100, 1}
`{+38.6241320289747, +27.518527703718533}` min `+27.5185`, max `+38.6241` (n = 2).

All values are exact deterministic measurements; the dispersions above reflect **configuration
differences**, not sampling noise.

---

## 5. Causal-identification status (kept honest)

- The sender-suppression control (`suppress_agents=(0,)`) changes **only** agent 0's impulse; it
  preserves agent 1's movement, occupancy, collision, resource depletion, and timing. Verified by
  construction (the env field is the registered one) and corroborated by the fact that the receiver's
  harvest/positional quantities are unchanged between an arm and its suppressed twin except through
  the memory field.
- The estimand is reported as **"the sender-impulse-attributable difference in receiver recovery
  reward under the tested matched-action conditions"** — a total contrast under matched conditions,
  **not** a claim that "memory alone" caused the effect.
- Coupling-off repeat (`phase_F`): the trace-recovery delta is **identical** with and without the W2
  resource coupling (`35.245020629045335` both) → the effect does **not** travel through the W2
  succession-fertility channel in this configuration.
- Counterfactual shadow-field differences are **not** interpreted as universally additive causal
  decompositions; they are configuration-specific.

---

## 6. Statement of scope

> All Phase-12 numbers are **deterministic measurements on fixed configurations**. They establish
> **mechanism** and **feasibility** (does a regime exist, and by how much), **not** the frequency with
> which such regimes occur in a deployment. No population-level frequency, mean, or variance is
> claimed. Where a conclusion depends on sign symmetry or exchangeability, that assumption is stated
> and **not** relied upon.
