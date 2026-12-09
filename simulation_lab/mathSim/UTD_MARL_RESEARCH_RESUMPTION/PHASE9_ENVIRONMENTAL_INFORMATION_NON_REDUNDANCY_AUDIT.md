# PHASE 9 — Environmental Information Non-Redundancy Audit

**Type:** Theoretical / mathematical audit. **No simulation. No training. No Minecraft. No commit.** **Substrate frozen.**
**Evidence class:** ANALYTICAL (derived from source-level equations), with cross-checks against the frozen empirical record (Parts 1–11).
**Status:** COMPLETE — verdict **Outcome B** (existing architecture insufficient *as wired*; a justified readout extension is required).

Source of truth read at source level for this audit:

- `scripts/java_faithful_substrate.py` — the five-field substrate core (bit-identical to Java, max \|Δ\| = 0.0).
- `scripts/faithful_marl_env.py` — the receiver-visible readout (observation, reward, resource).
- `scripts/phase8_stage3_env.py` — the Stage-3 W2 coupling hook (the mechanism whose failure Stage 3B confirmed).

> Purpose. The programme spent Phases 4–8 on **accessibility**, **reward design**, and **PPO learning** before establishing whether the substrate can carry any **non-redundant** (information-bearing) signal for those efforts to exploit. Phase 9 reverses that order: it asks, from the equations, whether such a signal can exist at all.

---

## Part 0 — Governing question

> Can the existing five-field substrate encode environmental information that is **causally distinguishable from aggregate resource or fertility effects**, and is **receiver-relevant** through the shared substrate — or is every such effect provably a function of aggregate magnitude?

Three terms are kept strictly separate throughout (per the owner's framing):

| Term | Meaning |
|---|---|
| **Persistence** | can environmental modifications survive a delay? |
| **Causal influence** | can modifications affect subsequent environmental evolution? |
| **Information specificity** | can the modification communicate something an *unmodified or unstructured* environment cannot? |

---

## Part 1 — Freeze record (Step 1)

The M-based coordination pathway is hereby declared a **completed experimental branch**. The following are frozen, preserved, and are **not** retroactively reinterpreted. This audit adds analysis; it does not alter any prior conclusion.

| # | Finding (frozen) | Report | Verdict |
|---|---|---|---|
| 1 | Phase 3 — causal substrate memory (`M → A` response, conditioned ≈1.7× fresh) | `causal_memory_results.json` | CONFIRMED (substrate carries history) |
| 2 | Phase 4 — learned stigmergy | Part 5 | NEGATIVE |
| 3 | Phase 5 — incentive alignment / causal learning | Part 6 | NEGATIVE |
| 4 | Phase 6 — mobile-agent accessibility + causal utility | Parts 7, `PHASE6_*` | NEGATIVE (production + behavioural blindness) |
| 5 | Phase 7 — dwell audit + memory informativeness | Part 8, `PHASE7_*` | NEGATIVE (dwell ≤ 42% of 40-epoch gate; →6 orders of magnitude below harvest) |
| 6 | Phase 8 Stage 2 — trace-production under alternative interaction models | Part 9 | NEGATIVE (no mobile policy forms a trace) |
| 7 | Phase 8 Stage 3 — W2 ecological benefit | Part 10 | PARTIAL: causal channel exists (**+10.51**, 16/16) but **amount-driven, not content-driven** |
| 8 | Phase 8 Stage 3B — spatial specificity | Part 11 | NEGATIVE (permuted/uniform surrogates match or beat intact) |

**Freeze rules (non-negotiable).** Do not modify the frozen substrate. Do not change M formation, qualification, decay, transport, diffusion, coupling, integration, thresholds, gates, or the impulse model. Do not reinterpret any negative above. All Phase-9 output is **additive**. No parameter is to be tuned to manufacture a positive result.

**Freeze conclusion (one sentence).** The substrate **persists** environmental modification (finding 1) and that modification has **causal influence** (findings 1, 7); what has never been established is **information specificity** (findings 2–8 all negative on the receiver-relevant, content-bearing dimension).

---

## Part 2 — What information the substrate can carry (Step 2)

### 2.1 The three properties, settled from source

| Property | Evidence | Status |
|---|---|---|
| **Persistence** | M survives the 250-step hand-off (end `M_max ≈ 0.028` vs peak 0.031); `memoryDecayRate = 0.0002`; `v3FieldDepthDecay = 2e-5`; S recenters over ~6 h | **YES** |
| **Causal influence** | Phase 3 (M changes subsequent A); Stage 3 (`intact − ablation = +10.51`, 16/16) | **YES** |
| **Information specificity** | Stage 3B: intact − permute `= −3.04` (0/8 seeds favour intact); uniform `−14.58` | **NOT ESTABLISHED** |

### 2.2 The state, the observation, and the readout (the three distinct objects)

These are frequently conflated. They are not the same thing.

**(i) Substrate state** — per cell `c`: five fields `(A, M, D, B, S)` **plus six hidden accumulators** `h = (memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE)`, plus the transport scalar and the harness resource `r_c`.

**(ii) Receiver observation** (32-dim, `_obs_single`):

```
[A, M, D, B, S, resource_norm]  for the agent cell and its 4 von-Neumann neighbours   (6×5 = 30)
+ normalised position                                                              (2)
```

**The six hidden accumulators are NOT in the observation.**

**(iii) Receiver readout** (what the reward/environment actually reads, `step`, `faithful_marl_env`):

```
reward      = survival
            + harvest_yield · [action == HARVEST]                         (local, resource)
            + (−0.5)·max(0, ΔD)                                           (local, D)
            + 0.3·M · [A < 0.01 ∧ M > 0.1]                                (local, M∧A joint)
resource'   = clip( r + resource_regen_rate · 1/(1 + A + D),  …,  cap )   (local, A∧D joint)
```

Every readout term is **local (single-cell)**, **memoryless (Markov in the instantaneous fields)**, and, where summed over the episode, **symmetric (order-independent)**. This is the structural fact that drives the whole audit.

### 2.3 The three-level information decomposition

| Level | Definition | Frozen evidence |
|---|---|---|
| **M-dependent modification** | M changes environmental properties | YES (Part 10) |
| **Magnitude-dependent benefit** | more M ⇒ more benefit | YES — this is *all* that was ever shown (Part 10) |
| **Spatially-structured benefit** | the *arrangement* of M matters | **Stage 3B: NO** |
| **Information-specific benefit** | arrangement encodes receiver-relevant info beyond magnitude/resource | **Stage 3B: NO** (and cannot be reached by a separable readout — Part 3) |
| *Learned stigmergic coordination* | an agent learns to exploit that info | out of scope (no training) |

---

## Part 3 — Phase 9 non-redundancy audit (Step 3)

### 3.1 What each field can represent

| Field | Symbol | Timescale | What it can encode | Readout-visible? |
|---|---|---|---|---|
| Activation | A | fast (steps) | recent-excitation, instantaneous disturbance; gradient carries flow direction | YES (obs, regen, recovery indicator) |
| Memory | M | slow (`0.0002`) | *accumulated qualifying work* (gated ≥10 s of A≥0.012), sharpened by anti-diffusion | YES (obs, recovery reward, W2) |
| Field Depth | D | slow (`2e-5`) | *persistent worked/open structure*; capacity itself set by M (`dynamic_dmax = Dmax + M/(1+M)`) | YES (obs, ΔD reward, regen inhibition) |
| Baseline | B | slow, region-pulled | *regional norm / background level* (Moore-neighbourhood pull) | YES (obs) |
| Structural Resistance | S | ultra-slow (recenter ~6 h) | *long-horizon project history* (gated by stability∧coherence); **gates external input** `external·(1−ρS)` | YES (obs) |
| **hidden** h | — | mixed | timers/burst/exposures — **encode history, NOT observed** | **NO** |

**Key structural observation.** M is *not* an independent memory channel: it is **coupled** to the others by construction — `dynamic_dmax ∝ M` (M sets D capacity), `baselineLocalMemoryWeight = 0.45` (M drives B), `organisation = min(M/(1+M), D/(1+D))` (M gates S build), and `_accumulate_edge_flux` multiplies conductance by `(1 + 2·M/(M+0.1))` (M modulates transport). So M's *influence* is multi-field; but M's *own readout* (recovery reward `0.3·M·[·]`, and W2 `g(M)`) is per-cell scalar.

### 3.2 Symmetries — what the architecture provably forbids

The dynamics (`Grid.integrate`, `Stencil.from_neighbors`, transport, Moore pull) are invariant under two symmetry groups:

**(a) Dihedral group D₄.** The von-Neumann stencil and Moore neighbourhood are symmetric under the 4×4 square's rotations/reflections (interior cells; boundary handled identically). Hence dynamics commute with D₄: `F(D₄·x) = D₄·F(x)`.

> **Consequence.** A rotation/reflection of a trace, **with a correspondingly transformed receiver and start**, is *exactly* redundant — identical reward. Stage 3B kept the receiver fixed, so the dihedral test measured only *alignment*; it found alignment contributes `≈ −2.7` (0/5 favour intact), i.e. **no positive alignment information**.

**(b) Cell permutation is NOT a symmetry** (transport/diffusion/erosion couple neighbours). So permuting the M field *does* change the internal evolution — this is why the audit cannot simply declare all arrangement effects null; it must locate where arrangement survives to the readout.

### 3.3 The Readout-Redundancy Theorem (the core result)

**Setup.** Under the Stage-3 W2 coupling, the per-cell resource update is `r_c' = min(cap, r_c + rate·inh_c·(1+κ_R·g(M_c)))`, with `cap = initial·(1+κ_M·g(M_c))` and `g` a fixed scalar function of the **cell-local** M. There is **no cross-cell term** in the readout.

**Claim (structural redundancy).** Define the *aggregate fertility injection* `J(E) = Σ_c φ(M_c)`, `φ = κ·g`. `J` is a **symmetric function of the M-multiset** and is therefore **exactly invariant under any permutation/rotation/reflection of the M field**. The receiver's reward `R` is, to first order, a monotone function of `J` and the (permutation-followed) resource geography; the only non-invariant part of `R` is a **policy-mediated second-order residual** (the policy observes neighbours, so arrangement can nudge decisions).

**Proof sketch.** Each cell's resource trajectory depends only on its own `M_c` and its own harvest history; summing `φ(M_c)` over cells is multiset-only; a bijection on cells preserves the multiset. ∎

**Empirical confirmation (already in the frozen record).** Stage 3B: permutation preserves `Σ g(M)` to 1 ULP (`max |Δ| = 2.22e-16`), and the receiver reward residual is `−3.04` out of `≈1268` (**0.24 %**), with sign *against* intact. The first-order term is arrangement-invariant; the residual is negligible and non-positive.

**Corollary — necessary conditions for non-redundancy.** A receiver-relevant readout can carry spatial/history information **only if** it is not of the separable form above; specifically it must include at least one of:

| | Property | Example of the operator required |
|---|---|---|
| **N1** | **non-locality** (couples ≥ 2 cells) | `Stencil.memoryGradient`, `∇²M`, transport flux `(nA−A)` |
| **N2** | **multi-field non-separability** (joint ≥ 2 fields) | `inh = 1/(1+A+D)`, `organisation = min(M/(1+M), D/(1+D))` |
| **N3** | **history dependence** (non-Markov) | the hidden accumulators `h` |
| **N4** | **a slow field ≠ M** (D/B/S) not a function of M | `ΔD`, regional `B`, `S` |

If a readout satisfies **none** of N1–N4 for the M signal, it is **provably arrangement-blind** — which is exactly the Stage-3 wiring. **This is why Stage 3B's negative was not an accident of one grid: it was structurally guaranteed before the experiment ran.**

### 3.4 Distinguishability: can two aggregate-equal configurations differ in dynamics?

**Yes — the state has non-redundant degrees of freedom.** Let `E1, E2` share equal aggregates `(ΣM, ΣD, ΣA, Σr, mean B, mean S)` but differ in arrangement and/or hidden history `h`. Then:

- **Transport** `∝ conductance·(nA − A)` with `conductance` depending on **both** endpoints' (A, M) ⇒ different arrangement ⇒ different A-flux ⇒ different subsequent A pattern.
- **Erosion** `= 0.45·min(1,|∇²A|+|∇²M|) + 0.35·min(1,|∇A|+|∇M|) + 0.20·curvature` ⇒ arrangement-roughness drives D-decay ⇒ different D pattern.
- **Baseline** `regional_pull = (B̄_neighbours − B)·0.002` ⇒ neighbourhood arrangement matters.
- **Hidden history** `h` ⇒ two states with *identical observation* at time t can evolve differently (see 3.5, M4).

So `E1 ≠ E2` **can** diverge under `F`. The question is **not** "can the substrate distinguish them" (yes) but **"can the receiver's readout expose that distinction to reward"** (currently: no, per 3.3).

### 3.5 Candidates derived strictly from the existing equations

Each candidate below is an **existing operator**, not a new mechanism. Each is stated with an independent falsifiable prediction and its ablation.

**M1 — Structure-coupled fertility via the existing erosion/gradient operator (N1).**
The substrate already computes `_field_erosion` from `|∇M|, |∇²M|`. Route the ecological coupling through **structural roughness** rather than raw `M_c`:
`φ(M) → φ_struct = g(M_c) · (1 + λ·|∇M|_c)` (or `φ = g(M_c + λ·min(1,|∇M|_c))`).
*Physical reading:* worked ground that is *bounded by* worked ground (a structurally coherent patch) is ecologically different from the same amount of M scattered as isolated specks — a structure/edge effect, not a magnitude effect.
*Prediction:* two M fields with the **same multiset** (hence identical `Σg(M)`) but different `Σ|∇M|` yield different receiver reward, sign stable across ≥8 arrangements.
*Ablation:* replace `|∇M|` by its cellwise mean ⇒ effect vanishes.

**M2 — Transport-mediated A-field coupling (N1, indirection).**
M's arrangement already modulates the A-transport conductance (`1 + 2·M/(M+0.1)`), changing the A field under a fixed impulse schedule, hence changing `inh = 1/(1+A+D)`, hence resource recovery. Use the **existing** A/D regen pathway (drop the direct `g(M)` term).
*Prediction:* aggregate-equal M arrangements produce different A patterns under identical harvesting ⇒ different resource geography ⇒ different reward.
*Ablation:* zero the memory-influence factor `v2MemoryInfluence` ⇒ arrangement effect collapses to the (already known redundant) magnitude effect.

**M3 — Multi-field joint readout (N2).**
The recovery reward `0.3·M·[A<0.01 ∧ M>0.1]` is already a **joint (M∧A)** term. A readout that depends on the **joint distribution** of (M, D) — e.g. via the existing `organisation = min(M/(1+M), D/(1+D))` or `dynamic_dmax` — is not reducible to `ΣM`.
*Prediction:* two configs with equal `ΣM` and `ΣD` but different joint (M,D) correlation produce different achievable reward.
*Ablation:* replace the joint term by `f(ΣM)+f(ΣD)` ⇒ effect vanishes.

**M4 — History / hidden-accumulator readout (N3).**
The observation omits `h = (memTimer, stabTimer, burst, aExp, fExp, extent)`. Two states with **identical observation** can carry different `h` and therefore different gates (`memoryFormationGate`, `stabilityFormationGate`) and different future dynamics. This is genuine **non-Markov** information.
*Prediction:* pairs of states observation-identical but `h`-different yield different future trajectories (and, if a **memory-bearing** receiver exists, different reward).
*Ablation:* zero `h` in one copy ⇒ difference vanishes.
*Constraint:* exploiting M4 requires a receiver with memory (learning); with the frozen **memoryless** scripted receivers it is unobservable. Flagged as out-of-scope for an immediate readout and reserved for any future trained phase.

### 3.6 The obstruction (precise)

> **The missing mathematical property is a non-separable receiver-utility readout.** Every receiver-visible term in the frozen environment is **local, Markov, and (when summed over the episode) symmetric**; the M signal specifically enters only through **per-cell scalar** `φ(M_c)`. By the Readout-Redundancy Theorem, such a readout is **provably invariant, to first order, under any rearrangement of the M field**. Therefore **no existing readout can express M's arrangement**, and no amount of the *same* coupling — at any κ — can convert M's structure into receiver-relevant information. The N1–N4 operators that *could* carry non-redundant structure **exist in the substrate** (erosion, transport, joint minima, hidden `h`) but **none is wired into the receiver's reward**.

---

## Part 4 — Mathematical acceptance criterion (Step 4)

Register this **before** any implementation. It is designed to prevent a Stage-3B-style ambiguity, in which the "control" secretly changed the aggregate (`uniform` changed `Σg` via concavity).

### 4.1 Non-Redundancy Acceptance Criterion (NRAC)

A candidate mechanism passes **iff** there exist two configurations `E_intact` and `E_surrogate` such that **all** hold:

1. **Aggregate equality (exact, by construction).** The designated aggregate invariants are equal within `≤ 1e-12`:
   `Σ_c M_c`, `Σ_c D_c`, `Σ_c A_c`, total resource mass `Σ_c r_c`, mean `B`, mean `S`.
   *(A permutation/bijection gives this exactly; the surrogate must not change the multiset.)*
2. **Information difference (witnessed).** `E_intact` and `E_surrogate` differ in the structural property `P` (N1: `Σ|∇M|` / `∇²M` norm; N2: joint (M,D) divergence; N3: `h` divergence), with a recorded witness value and a `P`-null surrogate.
3. **Response difference (causal, replicated).** `max_π R(E_intact) − max_π R(E_surrogate)` has a 95% CI **excluding zero**, with a **stable sign** across `≥ 8` independent structure realizations *and* `≥ 2` receiver policies — and the difference **vanishes under the P-ablation** (replacing the N-operator by its non-structural surrogate).
4. **No side-channel.** The receiver observes no variable that encodes `P` except through the shared substrate/observation; no communication variable is added.
5. **Resource neutrality.** The difference is **not** explained by total resource mass, regeneration, or capacity — checked by explicit accounting (the Stage-3/3B ledger).

NRAC corrects Stage 3B by requiring (1) to hold to machine precision (ruling out concavity-style aggregate leakage) and by making the `P`-ablation in (3) the decisive causal test, rather than a mere sign comparison.

### 4.2 Required controls (each candidate)

| Control | Purpose |
|---|---|
| `P`-null surrogate | same multiset, `P` destroyed (e.g. permutation for N1-layout) |
| `P`-ablation | replace the N-operator with its cellwise mean (removes structure, keeps magnitude) |
| magnitude-matched separable | the Stage-3 style `φ(M_c)` — must **fail** to reproduce the effect |
| fresh / zero-M | baseline |
| hidden-`h` equalization (for N3) | prove non-Markov causality |

### 4.3 Pre-registration

The comparison hierarchy (primary: `E_intact` vs `P`-null; secondary: `P`-ablation, magnitude-matched, fresh, zero-M), the seed set, the receiver set, and the aggregate-invariant list are fixed **before** execution. No favourable-seed selection; all seeds reported.

---

## Part 5 — Outcome decision (Step 5)

### 5.1 Outcome

> **OUTCOME B — the existing architecture needs a justified readout extension.**

**Why not C (cannot support).** The state space provably contains non-redundant degrees of freedom (§3.4): transport, diffusion, erosion, the Moore baseline pull, and the six hidden accumulators all make aggregate-equal configurations diverge under `F`. The architecture is **not** fundamentally incapable of carrying structure — so closing the pathway on capability grounds would be wrong.

**Why not A (sufficient as-is).** No **existing receiver-visible readout** satisfies any of N1–N4 for the M signal. Every reward/environment term is local, Markov, and symmetric; the M term is per-cell scalar. The Readout-Redundancy Theorem makes M's arrangement **provably invisible to reward** under the current wiring. Hence the frozen baseline, unchanged, **cannot** deliver information specificity — this is a *structural* result, not a tuning gap.

**Why B.** The obstruction is exactly one missing mathematical property (§3.6): **a non-separable (non-local and/or history-dependent) receiver-utility readout**. The substrate already computes the required operators; they are simply not connected to reward. The remedy is therefore an **extension of the readout**, derived from **existing** equations — not a new field, not coefficient inflation, not an arbitrary bonus.

### 5.2 The extension (derived, not invented)

**"Structure-coupled fertility readout" (SCFR).** Replace the Stage-3 separable coupling `φ(M_c) = κ·g(M_c)` by a coupling whose argument is an **existing spatial/multi-field operator**:

```
φ_SCFR(c) = κ · g( M_c ) · ( 1 + λ · min(1, |∇M|_c) )          # N1: erosion/gradient operator
          ( option N2:  φ_SCFR(c) = κ · g( organisation_c )  with organisation = min(M/(1+M), D/(1+D)) )
```

`|∇M|_c` is `Stencil.memoryGradient` (already computed). `λ ≥ 0` is a *structure* weight, not a magnitude dial: at `λ = 0` the readout **reduces exactly to the frozen Stage-3 coupling** (so the extension is a strict, falsifiable generalization, and AC-V-style baseline equivalence is preserved at `λ = 0`).

**Independent falsifiable predictions (pre-registered):**

1. Multiset-equal M fields with different `Σ|∇M|` give **different** receiver reward, sign stable across ≥8 arrangements.
2. The effect **vanishes** when `|∇M|` is replaced by its cellwise mean (`P`-ablation).
3. The effect is **not** reproduced by any magnitude-matched separable surrogate (Stage-3 style) — i.e. it beats the failure mode of Part 10.
4. Uniform/patch-null M (minimal `|∇M|`) sits at the **minimum**; effect is monotone in `Σ|∇M|`.
5. Resource accounting stays **neutral** (no faucet; mass balance holds; cap never approached).

If prediction 1–3 fail, **the information-specificity pathway closes** honestly (Outcome C for M specifically), and the programme should not manufacture a mechanism to keep it alive.

### 5.3 Limitations of this audit

- Analytical, not empirical. It **proves** redundancy for separable readouts and **identifies** which non-separable operators exist; it does **not** establish that any extension will produce a **practically detectable** effect size (the substrate is diffusive and may homogenise structure faster than a receiver can exploit it).
- Single grid (4×4) and the frozen operating point; D₄/transport arguments assume the interior stencil and are boundary-limited on 4×4.
- The hidden-accumulator channel (N3) requires a **memory-bearing** receiver; it cannot be tested with the current memoryless scripted policies and is reserved for any future trained phase.
- This audit does **not** disprove Phase-3 substrate memory and does **not** prove stigmergy impossible in UTD. It localises the gap to the **readout**, not the substrate.

### 5.4 One-line scientific statement

> The five-field substrate persists information and its modifications have causal influence, but **M's spatial structure is provably invisible to the receiver's reward under the current separable readout** (Readout-Redundancy Theorem; Stage-3B confirmed). The missing property is a **non-separable, non-local/history-dependent receiver-utility readout**; the substrate already computes the needed operators (gradient, Laplacian, transport flux, joint field minima, hidden accumulators), so a **readout extension (SCFR)** with pre-registered falsifiable predictions is the scientifically justified next step — and if those predictions fail, the M-information pathway should be closed rather than tuned.

---

## Deliverables & integrity

| Artifact | Status |
|---|---|
| `PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md` | this file (new) |
| `RESUMPTION_FINDINGS_REPORT.md` | additive Part 12 appended (Parts 1–11 preserved) |

No simulation was built or run. No training. No Minecraft. No commit/push. Substrate, impulse model, thresholds, gates and reward architecture untouched. All Phase-9 output is **additive**; no negative was reinterpreted. Evidence class: **ANALYTICAL** (source-level derivations) cross-checked against the frozen empirical record (Parts 1–11).

---

## Addendum (post-review, 2026-12-08) — correction to the SCFR proposal

Owner review identified a **confound** in the SCFR formula as first written. This addendum corrects it; it does **not** rewrite the audit and does **not** reinterpret any empirical negative. Full corrected specification: `PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md`.

**The problem.** `φ_SCFR(c) = κ·g(M_c)·(1 + λ·h_c)` with `h_c = min(1,|∇M|_c)` is **not** permutation-neutral:

```
Σ_c φ_SCFR(c) = κ·Σ_c g(M_c)  +  κ·λ·Σ_c g(M_c)·h_c
                            └──────────────────────┘
                            arrangement-dependent ⇒ changes total fertility
```

Two configurations with the same M-multiset (hence same `Σg`) but different arrangement produce **different total fertility**, so a receiver could benefit merely from *more aggregate fertility*, not from structure. This is exactly the class of confound Stage 3B exposed (`uniform` changed `Σg` via concavity).

**The correction — a mass-conserving variant (registered alongside, not replacing, the original).**

```
φ_SCFR-A(c) = κ·g(M_c)·(1 + λ·h_c)                               # ORIGINAL (registered, NOT neutral — kept & reported separately)
φ_SCFR-B(c) = κ·g(M_c)·(1 + λ·(h_c − h̄_g))                      # MASS-CONSERVING (aggregate-neutral)
              h_c = min(1, |∇M|_c)          (Stencil.memoryGradient)
              h̄_g = Σ_c g(M_c)·h_c / Σ_c g(M_c)                   # g-weighted structure mean over the coupling domain
```

**Neutrality (exact, over the same eligible cells / coupling domain `C`):**

```
Σ_{c∈C} φ_SCFR-B(c) = κ·Σ g_c + κ·λ·( Σ g_c h_c − h̄_g·Σ g_c ) = κ·Σ g_c     ∎
```

SCFR-B **redistributes** the fertility contribution by structure while holding the aggregate `κ·Σg(M_c)` **exactly** fixed. It is non-negative provided **λ ∈ [0,1]** (since `h_c − h̄_g ∈ [−1,1]`). At **λ = 0** both A and B reduce **exactly** to the frozen Stage-3 readout `κ·g(M_c)`.

**Consequences adopted for Phase 10.**
1. The original formula is retained and **separately identified** as **SCFR-A**; its aggregate change is quantified and it is **not** used for the primary structural comparison.
2. The **primary** structural comparison uses **SCFR-B** (aggregate-neutral).
3. This conclusion folds into the NRAC requirement (1) — exact aggregate equality — and becomes mandatory in the Phase 10 specification before any implementation.
