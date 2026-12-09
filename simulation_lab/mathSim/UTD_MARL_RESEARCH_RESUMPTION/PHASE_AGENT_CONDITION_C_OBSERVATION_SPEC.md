# PHASE_AGENT_CONDITION_C_OBSERVATION_SPEC.md

**Project:** SXC-IGC / UTD
**Workstream:** UTD Agent Investigation — Condition C (Extended UTD observation)
**Status:** DRAFT — NOT AUTHORIZED
**Execution authorization:** NOT AUTHORIZED
**Parent:** [PHASE_AGENT_INVESTIGATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_AGENT_INVESTIGATION_SPEC.md) (Stage C), §3.3 (decision **D-4**)
**Prerequisite:** Stage B (frozen) passed; the A↔B investigation completed and reviewed; Condition C execution then separately authorized.

> **This document designs an observation contract; it runs nothing.** No observation change, no training,
> no substrate trajectory, and no agent execution is authorized by this draft. Condition C execution
> requires its own separate, explicit authorization after this specification is frozen.

**Revision log**

- **Rev 1** — initial draft. Defines the governing governance constraints, the NRAC requirement, candidate
  channels, a contract template, the information hypothesis and ablation requirements, and the freeze
  criteria for Condition C.

---

## 0. Purpose and governance

This document defines the **observation contract** for Condition C (the "Extended UTD" channel) of the
Stage C investigation, **independently** of Conditions A and B.

Governing constraints (from the **D-4** resolution of the parent specification):

1. The Condition C observation contract is developed **independently** (this document).
2. **Explicit justification is required under the NRAC** (§2). A channel that cannot clear the NRAC is
   not admissible.
3. The six hidden accumulators (`stabilityTimerSeconds`, `memoryTimerSeconds`, `burstEwma`,
   `activationExposure`, `flowExposure`, `extentE`) must **not** be exposed ad hoc — neither as a bundle
   nor as an unjustified set.
4. The **frozen substrate must not be modified** (SHA-256 `52bacdac…`).
5. The **A/B investigation completes first**; its results establish the training and measurement pipeline
   and the seed-noise-floor infrastructure.
6. Condition C is **evaluated only after** those results are reviewed.
7. Condition C **execution requires separate authorization**.

---

## 1. What Condition C tests

Condition C asks a **different** question from Conditions A and B:

- **A** — does conventional task information support baseline learning?
- **B** — does the existing **local, Markov** 32-dimensional UTD observation change learned behaviour?
- **C** — does **additional, non-redundant** substrate information (non-local spatial structure and/or
  historical state) change learned behaviour **beyond** Condition B?

**Structural rationale.** Per the Readout-Redundancy Theorem (Phase-9 audit), Condition B's local Markov
observation is aligned with exactly the class that *cannot* express the substrate's non-local/history
structure. Condition C is therefore the channel where the non-redundant hypothesis is actually testable;
a null H1 (A↔B) would localise the scientific question here rather than close it.

**Boundary.** Condition C tests **information content**, not "more features." Adding dimensions that are
functions of the present local aggregate adds no admissible information and is **not** a valid Condition C.

---

## 2. The NRAC requirement (governing admission test)

The project's **Non-Redundant Acceptance Criterion (NRAC)** governs admission of any Condition C channel:

> A mechanism must demonstrate a **different receiver response for identical aggregate conditions but
> different spatial/temporal information**.

**Operationalisation for an observation channel `R`.** `R` is **admissible** only if there exist two
substrate states `s₁, s₂` such that:

- `s₁` and `s₂` have **identical present local aggregates** for the fields already present in Condition B
  (i.e. `P(s₁) = P(s₂)` over the B-observed region), **and**
- `R(s₁) ≠ R(s₂)` in a way that produces a **measurable, reproducible difference** in the receiver's
  response, **and**
- this difference **collapses** under the matching information-removing ablation (§6).

**Refutation / inadmissibility.** `R` is inadmissible if it is (near-)perfectly rank-correlated with a
quantity already in `P` (as happened with `|∇M|` vs `M`, and `activationExposure` ≈ low-pass of `prevA`),
or if it is a deterministic function of the present local aggregate. Such channels add dimensions without
information and must be rejected before any run.

**Required reporting.** Distinguish **spatial association** (a field correlates with structure) from
**causal attribution** (the channel's information *causes* the receiver difference). Only the latter
satisfies the NRAC for Condition C.

---

## 3. Candidate channels

Each candidate below must be developed into a full contract (per §4) and must clear the NRAC (§2) before
admission. They are **not** authorized here; they are the design space.

### 3.1 Extended-radius (non-local) spatial readout

- **Description:** neighbourhood information within a declared radius `r > 1` (the B observation uses
  `r = 1` von Neumann only), encoded deterministically.
- **Admissible if:** two configurations with identical radius-1 local aggregates but different radius-`r`
  structure produce different readouts. (Directly targets the Redout-Redundancy boundary.)
- **Risks:** dimension growth with `r`; must declare encoding (e.g. fixed-order ring sampling, pooled
  statistics with declared definition) to keep determinism and ordering.

### 3.2 Single justified historical accumulator

- **Description:** exactly **one** named accumulator carried as history, with a stated information
  hypothesis — e.g. `stabilityTimerSeconds`, justified by the N1-D line of work.
- **Admissible if:** it carries input-history information **not** recoverable from the present local
  aggregate (`I(X; history | P) > 0` in the N1-D framing), i.e. it is **non-redundant** with `P`.
- **Risks:** the N1-D stability-timer feasibility pilot demonstrated timer **retention** but **failed
  P-field convergence**; carrying a single accumulator forward must therefore be justified on the
  information axis, not merely on retention. A bundle of accumulators is **forbidden** (constraint 3).

### 3.3 Structured joint-field (N2-like) readout

- **Description:** a declared **non-separable** readout of ≥2 fields (an N2-flavoured combined statistic
  that is not decomposable into independent per-field entries).
- **Admissible if:** the joint readout distinguishes states that no separable per-field function of the
  B-channel can distinguish.
- **Risks:** requires a precise definition of "non-separable"; risk of degenerating into a linear
  combination of fields already present.

| Candidate | Targets | Tie to existing evidence | Dimension risk |
|---|---|---|---|
| 3.1 radius-`r` non-local | non-local spatial structure | Redout-Redundancy boundary | grows with `r` |
| 3.2 single accumulator | input-history information | N1-D (retention yes; convergence no) | +1 |
| 3.3 joint-field (N2) | non-separable field structure | N2 taxonomy (no framework yet) | declared |

---

## 4. Contract template (to be completed for the selected channel)

The selected channel's contract **must** state, explicitly and unambiguously:

1. **Composition:** whether Condition C is **B + Δ** (the frozen 32-dim observation **plus** the extension)
   or a **replacement** readout. *(Decision C-1; default: `B + Δ`, so H2 tests the **marginal** value
   beyond local.)*
2. **Dimensionality:** total observation dimension, and Δ separately.
3. **Encoding:** exact per-entry definition, with deterministic ordering.
4. **Normalisation:** each entry's scale, commensurate with the existing fields.
5. **Boundary handling:** documented structural padding rule (consistent with Stage B §3.3, M-4);
   padding must be distinguishable from genuine measurements.
6. **Determinism:** the readout is a pure function of substrate state; no RNG.
7. **Non-mutation:** generating the observation does not mutate the frozen substrate.
8. **Field ordering and data type:** recorded in the execution manifest.
9. **Accumulator disclosure:** exactly which accumulator(s), if any, are included, and the NRAC
   justification for each. **No bundle.** The other accumulators remain excluded.

---

## 5. Information hypothesis and pre-registration

Before any Condition C data generation, the following must be pre-registered:

- The **information hypothesis** for the selected channel.
- The **predicted receiver effect** (a specified, metric-quantified behavioural difference vs Condition B).
- The **primary metric** and the **seed-noise floor** procedure (inherited from Stage C §8).
- The **falsification condition** (which observation would refute the channel's information claim).

---

## 6. Matching ablation

Every Condition C channel must ship with its **matching information-removing ablation**, pre-registered:

- radius-`r` channel → reduce to `r = 1` (collapse to Condition B).
- single accumulator → remove that single entry (zero it) while keeping the rest.
- joint-field channel → replace with its separable projection.

A Condition C effect that does **not** collapse under its matching ablation is a **confound**, not an
information effect (consistent with Stage C §7).

---

## 7. Determinism and reproducibility

- The readout is deterministic; the environment has no internal RNG (Stage B §6). Record any
  `torch`/`numpy` seeds used for training (inherited from Stage C §5).
- The frozen substrate SHA-256 must be verified before any run.
- The actor/critic first-layer dimension equals the observation dimension; instantiating networks for
  Condition C uses the declared dimension. The rest of the architecture mirrors Stage C §4.
- Record: composition, dimension, encoding, and the full observation contract in the execution manifest.

---

## 8. Acceptance / freeze criteria for the Condition C contract

- **CC-1** The channel clears the **NRAC** (§2): a constructed non-redundant distinction is demonstrated.
- **CC-2** The contract template (§4) is fully specified.
- **CC-3** Exactly the justified accumulator(s) are included; no bundle; the other accumulators excluded.
- **CC-4** The matching ablation (§6) is defined and pre-registered.
- **CC-5** The information hypothesis and falsification condition (§5) are pre-registered.
- **CC-6** The frozen substrate is unmodified; determinism and non-mutation are verified.
- **CC-7** Condition C execution is separately authorized **after** the A↔B results are reviewed.

---

## 9. Open items (to resolve before freezing this contract)

- **C-1** — Composition: `B + Δ` (extension) vs replacement readout. *(Default: `B + Δ`.)*
- **C-2** — Channel selection among §3.1 / §3.2 / §3.3 (or a justified alternative), with its NRAC argument.
- **C-3** — Declared dimensionality, encoding, and normalisation for the selected channel.
- **C-4** — The single justified accumulator, if channel §3.2 is selected, and its non-redundancy evidence.
- **C-5** — The construct that witnesses the NRAC (the `s₁, s₂` pair with equal `P`, different `R`).

---

## 10. Governance and freeze sequence

1. Review this specification.
2. Resolve C-1…C-5 and complete the contract template (§4).
3. Freeze this specification.
4. Complete and review the **A↔B** investigation (parent Stage C core).
5. Obtain separate explicit authorization for Condition C execution.
6. Execute Condition C; compare against Condition B; decide a verdict.

Condition C execution is **not** authorized by this document. Condition B remains the existing frozen
32-dimensional observation. N1/N2/N3 are not prerequisites, but this channel must connect to whichever
of N1/N2/N3 it draws its justification from.

---

**End of specification draft (Rev 1).**

**Current status:** DRAFT — NOT AUTHORIZED. Condition C execution is deferred until the A↔B investigation
completes and is separately authorized. Stage B (frozen) is the prerequisite.
