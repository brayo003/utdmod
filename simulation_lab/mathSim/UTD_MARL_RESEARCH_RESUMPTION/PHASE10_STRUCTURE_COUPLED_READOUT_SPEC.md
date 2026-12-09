# PHASE 10 — Structure-Coupled Readout Validation (SCFR)
## Experimental Specification (registered before implementation)

**Type:** Registered experimental specification. **Not yet implemented. Not yet run.**
**Evidence class sought:** EMPIRICAL (isolated harness), with an ANALYTICAL reduction check.
**Authorization status (current):**
- Theoretical direction — **APPROVED** (Outcome B, N1/SCFR first).
- Aggregate-neutrality folded into the specification — **THIS DOCUMENT**.
- **Implementation — NOT AUTHORIZED.**
- **PPO training — NOT AUTHORIZED.**
- **Substrate equation changes — NOT AUTHORIZED.**
- Minecraft launches — NOT AUTHORIZED.

**Controlling inputs:**
- Owner Phase-10 decision message (Outcome B; N1/SCFR first; 16×16 minimum; aggregate-neutrality required before implementation; closure rule).
- `PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md` (§3 Readout-Redundancy Theorem; §4 NRAC; §5 Outcome B + the **Addendum** that registers the SCFR-A / SCFR-B correction).

**Non-negotiable freeze (carried forward, unchanged):**
- Substrate, impulse model, M formation, qualification, decay, transport, diffusion, erosion, coupling, integration, thresholds and gates are **frozen**. No substrate equation change.
- No new communication channel. No arbitrary reward bonus. No coefficient inflation.
- All new mechanisms are **isolated** and **default-OFF** (`λ = 0` reproduces the frozen baseline exactly).
- All output is **additive**; no prior negative is reinterpreted.

---

## Part 0 — Governing question and milestone

> **Governing question.** Can the *existing* substrate's spatial structure influence a receiver's outcome through a **non-redundant, causally identifiable** readout — i.e. without any artificial communication channel and without changing the substrate?

**Milestone objective (one sentence).** Determine whether replacing the frozen separable Stage-3 coupling `φ(M_c) = κ·g(M_c)` by a **structure-coupled** readout derived from an existing operator (`Stencil.memoryGradient`) yields a receiver-response difference that (a) is **aggregate-neutral**, (b) **vanishes under the appropriate structural ablation**, and (c) leaves the substrate evolution **identical** between readout conditions.

**Explicitly NOT the objective.** This phase does **not** train agents (no PPO). It does **not** modify substrate equations. It does **not** attempt to make the effect "work"; it attempts to **falsify** whether structure is consequential.

**The principle being enforced (owner):** *"We must discover whether the substrate can carry non-redundant information before attempting to teach agents to use that information."* If SCFR fails the aggregate-neutrality controls, **N1 is closed**, not tuned.

---

## Part 1 — What is held fixed

| Object | State | Note |
|---|---|---|
| Substrate dynamics `Grid.integrate` | FROZEN | five fields + six hidden accumulators, `dt=0.25 s` |
| `Stencil.from_neighbors` (incl. `memoryGradient`) | FROZEN | already computed every step; read-only source of `h_c` |
| Impulse model (`impulse_magnitude = 0.037`) | FROZEN | unchanged |
| Reward architecture | FROZEN | not touched by SCFR; SCFR acts on the **resource regeneration/capacity** step only |
| Observation vector (32-dim) | FROZEN | SCFR adds **no** observation channel |
| Receiver policies | FROZEN scripted (memoryless) | no learning in Phase 10 |
| W2 operating point | FROZEN | `κ_M = κ_R = 1.0`, `M_ref = 0.05`, `initial_resource = 100`, `cap = 200/cell` |

**Only** the argument of the ecological coupling `g(·)` is replaced (per Part 2), and only inside an **isolated** harness subclass. The substrate sees nothing different.

---

## Part 2 — The readout extension (N1 / SCFR): A and B registered separately

### 2.1 The existing operator (N1)

The substrate already computes, per cell `c`:

```
h_c = min( 1 , |∇M|_c )        |∇M|_c = Stencil.memoryGradient at c
                                            = max over von-Neumann in-grid neighbours of |nM − M_c|
```

`h_c ∈ [0, 1]`, `h_c = 0` where M is locally flat (uniform / interior of a plateau), `h_c → 1` at sharp M edges. This is an **existing** substrate quantity; Phase 10 introduces no new operator.

### 2.2 The coupling weight (two registered variants)

Replace the frozen per-cell weight `g(M_c)` by a **structure-coupled weight** `G(c)`, in **both** the capacity and regeneration channels:

```
cap_boost(c)   = 1 + κ_M · G(c)                       (κ_M = 1.0)
regen_boost(c) = 1 + κ_R · G(c)                       (κ_R = 1.0)
```

with:

```
SCFR-A  (ORIGINAL — registered, aggregate-CHANGING):
    G_A(c) = g(M_c) · ( 1 + λ · h_c )

SCFR-B  (CORRECTED — MASS-CONSERVING, aggregate-NEUTRAL):
    G_B(c) = g(M_c) · ( 1 + λ · ( h_c − h̄_g ) )
             h̄_g = Σ_{c∈C} g(M_c)·h_c  /  Σ_{c∈C} g(M_c)      (g-weighted structure mean over the coupling domain C)
```

`g(M) = M / (M + M_ref)` (frozen, concave).

**Both variants are retained and identified.** The original proposal is **not** silently replaced (owner instruction). SCFR-A is quantified and reported; SCFR-B is used for the **primary** structural comparison.

### 2.3 Reduction to the frozen Stage-3 mechanism (exact)

At **λ = 0**: `G_A(c) = G_B(c) = g(M_c)` for every cell, since the bracket is `1` (`G_A`) and `1 + 0·(…) = 1` (`G_B`). Hence the readout is **bit-identical** to the frozen Stage-3 W2 coupling; env fields, rewards and resources reduce exactly (`max |Δ| = 0.0`). This is **AC-0**.

### 2.4 Aggregate neutrality of SCFR-B (exact, analytical)

Over the **same** coupling domain `C` (here: every grid cell; the harness applies the boost to all cells), and using the **same** eligible-cell set for intact and surrogate:

```
Σ_{c∈C} G_B(c) = Σ_{c∈C} g(M_c)  +  λ · ( Σ_{c∈C} g(M_c) h_c  −  h̄_g · Σ_{c∈C} g(M_c) )
              = Σ_{c∈C} g(M_c)  +  λ · ( Σ g_c h_c  −  Σ g_c h_c )
              = Σ_{c∈C} g(M_c)                                       ∎
```

So SCFR-B **redistributes** the fertility contribution according to local structure while holding the aggregate `Σ g(M_c)` **exactly** fixed. SCFR-A does **not**: `Σ G_A = Σ g_c + λ·Σ g_c h_c`, whose second term is arrangement-dependent (this is the confound). Therefore:

- **Primary structural comparison uses SCFR-B.**
- SCFR-A's aggregate change `Σ G_A − Σ G_B = λ·Σ g_c h_c` is **measured and reported** for every condition (no comparison is drawn from A).

### 2.5 Bounds and pre-registered λ domain

- `h_c ∈ [0,1]`, `h̄_g ∈ [0,1]` ⇒ `h_c − h̄_g ∈ [−1, 1]`.
- **Non-negativity and boundedness of SCFR-B hold for λ ∈ [0, 1]** (bracket `∈ [1−λ, 1+λ] ⊂ [0, 2]`).
- **Pre-registered primary λ = 1.0** (the upper bound of the admissible domain — the strongest admissible structural signal; **not** selected post hoc).
- **Pre-registered descriptive sweep λ ∈ {0.25, 0.5, 1.0}** — reported in full; **no λ is chosen by outcome**.
- `λ` is a **structure weight only**, not a magnitude dial (it does not touch `κ_M`, `κ_R`, `M_ref`, `initial_resource`, or the substrate).

> *Open item for owner confirmation (Part 12): the primary λ and the sweep set.*

---

## Part 3 — Structural operator and coupling domain

- **Operator:** `h_c = min(1, |∇M|_c)`, `|∇M|_c = Stencil.memoryGradient` (von-Neumann max-abs-difference, already computed).
- **Coupling domain `C`:** all cells `(x,y)` of the grid. `h̄_g` is computed over `C` with the **same** field `M` used in the coupling. Intact and surrogate share `C` and the eligible set so that §2.4 holds.
- **Boundary handling:** identical in **mathematical form** to the substrate stencil — `memoryGradient` uses only in-grid neighbours (boundary cells have fewer neighbours). No new boundary rule is introduced; no clamping of the readout is added.
- **Definition of `M` used for `h_c`:** the **real** substrate `M` field of the producing world (`Stage3Env.real_M_field()`), independent of the surrogacy applied to `M_eff`. This separates *what M drives the coupling* (`M_eff`) from *what structure the readout reads* (`∇` of real M where the mechanism is "real").

---

## Part 4 — Grid resolution decision

| Grid | Decision | Role |
|---|---|---|
| 4 × 4 | **Preserved as reference** | must remain runnable, unaltered; the frozen Stage-3/3B reference point |
| 8 × 8 | Useful preliminary validation | optional pre-check only |
| **16 × 16** | **Preferred minimum — PRIMARY experimental grid** | 256 cells; room for distinguishable structures; reduced boundary dominance |
| 32 × 32 | Preferred if computationally affordable | optional, same protocol |

**Resolution rules (mandatory).**
1. **Preserve the 4×4 reference experiment** — do not delete or overwrite it.
2. **Validate baseline equivalence at the new resolution before comparing anything.** At `λ = 0`, the 16×16 SCFR harness must reproduce the reference `FaithfulMARLEnv` (same grid) bit-for-bit (`max |Δ| = 0.0` on fields, rewards, resources) — this is **AC-0 at 16×16**.
3. **Boundary conditions identical in mathematical form** across resolutions (in-grid-only neighbour stencil; no new padding).
4. **No absolute cross-resolution comparison.** Outcomes are compared **within** a resolution (intact vs surrogate at the same grid). 4×4 and 16×16 results are **not** treated as directly interchangeable, because grid size changes transport/spatial scales.

---

## Part 5 — Experimental conditions (the comparison matrix)

Each condition is a **readout configuration** applied to a **producer world**. The producer world (substrate evolution, impulse schedule, harvesting) is **identical** across conditions — only the readout's `M_eff`/structure term changes.

### 5.1 Primary axis (structurally diagnostic)

| ID | Readout | `M_eff` / structure | Purpose |
|---|---|---|---|
| `I` | **SCFR-B, intact** | `M_eff = M`, structure `h_c` real | intact structure |
| `N` | **SCFR-B, P-null** | same M **multiset**; structure destroyed by a **cell permutation** (seed-fixed) | removes arrangement, conserves `ΣM`/`Σg` exactly |
| `A` | **SCFR-B, P-ablation** | `h_c` replaced by its g-weighted cellwise mean `h̄_g` ⇒ `G_B = g(M_c)` | removes the N1 operator; must reproduce the **magnitude-only** result |

> The decisive causal test is **`I` vs `A`** (does the *structure term* matter?) and **`I` vs `N`** (does *arrangement* matter at equal multiset?). See Part 8.

### 5.2 Secondary / control axis

| ID | Readout | Purpose |
|---|---|---|
| `SB0` | **SCFR-B, `λ = 0`** | reduction check (AC-0); must equal frozen Stage-3 |
| `SA` | **SCFR-A, intact** (`λ ∈ {0.25,0.5,1.0}`) | quantify the aggregate-changing original; report only |
| `MAG` | magnitude-matched **separable** `φ(M_c) = κ·g(M_c)` | Stage-3 style; must **fail** to reproduce any structure effect |
| `UNI` | uniform `M_eff = mean(M)` | magnitude/homogeneity control (F ≡ G, see 5.3) |
| `FRESH` | no producer (no trace) | baseline |
| `ZERO` | `M_eff = 0` (M-ablation) | baseline |

### 5.3 Known identity to respect

`uniform_magnitude` and `resource_matched` are **numerically identical objects** (F ≡ G, established in Stage 3B). They are reported as one condition; **do not** present them as two distinct controls.

### 5.4 Non-invariance note (why `N` is not trivially null)

Rotation/reflection (D₄) leaves the readout **exactly** invariant when the receiver/start transform too, so the dihedral axis measures *alignment only*. **Cell permutation is NOT a symmetry** of the substrate (transport/diffusion/erosion couple neighbours) — so the permutation surrogate changes the *internal evolution* while preserving the M-multiset. This is exactly the property that makes `N` the correct P-null for N1. Aggregate neutrality (Part 8, AC-1) applies to the **readout aggregate at the producer snapshot**, not to the (necessarily different) subsequent internal evolution — Part 8 AC-2 governs the substrate-evolution requirement.

---

## Part 6 — Receiver protocol

- **Policies:** frozen **scripted** memoryless receivers (e.g. the Phase-6/7 receiver set), **≥ 2** distinct policies. Examples: `random`, `greedy-harvest`, `dwell-then-harvest`.
- **No learning.** No PPO, no gradient updates. The receiver observes the **frozen 32-dim** observation; SCFR adds **no** observation channel.
- **Start placement:** **16 fixed start cells** (paired subsamples), identical across conditions.
- **Episode:** fixed length; identical producer trajectory fed to the receiver in every condition (paired design).
- **Collision/movement/harvest rules:** identical to the frozen env (unmodified).

---

## Part 7 — Statistical design

- **Replication units:** structure realizations (permutation seeds) + receiver policy. The substrate + producer are **deterministic**, so there is **no substrate-noise axis**; the only stochasticity is the surrogate layout and the scripted policy.
- **Structure realizations:** **≥ 8** independent permutation layouts for condition `N` (all reported; **no favourable-seed selection**).
- **Policies:** **≥ 2**.
- **Statistic:** paired per-start-cell receiver total reward; report `Δ = R(I) − R(control)` with a **95% CI**, per policy and pooled.
- **Pass requires:** CI **excluding zero** with a **stable sign** across ≥ 8 realizations **and** ≥ 2 policies (NRAC-3).

---

## Part 8 — Phase 10 acceptance criteria

All criteria use the **16×16** primary grid (4×4 reference preserved). All are evaluated with SCFR-B unless stated.

| ID | Criterion | Method | Pass condition |
|---|---|---|---|
| **AC-0** | **Exact reduction to the frozen Stage-3 mechanism at `λ = 0`** | run `SB0` vs frozen `FaithfulMARLEnv`; also `λ=0` 16×16 vs reference | fields + rewards + resources bit-identical `max |Δ| = 0.0` |
| **AC-1** | **Aggregate fertility neutrality (primary structural comparison)** | check `Σ_{c∈C} G_B(c)` for `I` vs `N` vs `A` at the producer snapshot; plus `ΣM`, `Σg`, total resource mass, capacity mass, mean B, mean S | `Σ G_B` equal to **≤ 1e-12**; aggregate invariants equal to **≤ 1e-12** |
| **AC-2** | **Identical substrate evolution between readout conditions** | compare all five fields + six hidden accumulators + transport scalar across `I`, `N`, `A` step-by-step | `max |Δ| = 0.0` (readout must not perturb the substrate) |
| **AC-3** | **Demonstrable structural differences in the M field** | witness values `Σ g_c h_c`, `Σ h_c`, `Σ|∇M|`, distribution of `h_c`, `‖∇²M‖` for `I` vs `N` | witnessed difference recorded and non-trivial (`Σ g_c h_c` differs by a recorded margin); `I` uses the real layout |
| **AC-4** | **Receiver response difference: intact vs structure-ablated** | `Δ = R(I) − R(A)` (and `R(I) − R(N)`), ≥8 realizations × ≥2 policies | 95% CI excludes zero; sign stable (NRAC-3) |
| **AC-5** | **Elimination of the response difference under the appropriate structural ablation** | same `Δ` computed with the N1 operator replaced by its cellwise mean (`A`) | `R(I) − R(A) ⇒ 0` within CI (structurally, `A ≡ MAG`) |
| **AC-6** | **Resource accounting excludes depletion/regeneration artifacts** | Stage-3/3B-style ledger: harvest outflow, regen inflow, cap violations, mass balance per cell and total | no faucet; mass balance holds; `cap` never approached; difference not attributable to total resource mass |
| **AC-7** | **SCFR-A aggregate change quantified (reporting)** | `Σ G_A − Σ G_B` per condition and `Σ G_A` vs `Σ g_c` | reported for all conditions; **SCFR-A not used for primary comparison** |

**Acceptance logic.**

- **AC-0 and AC-1 are preconditions** (must hold before any of AC-3…AC-6 are interpreted).
- **The decisive causal pair is AC-4 ⇒ AC-5:** a structure effect must appear (`I` vs `A`) **and** disappear when the N1 operator is ablated. If AC-4 passes but AC-5 fails (effect **survives** ablation), the cause is **not isolated** — do **not** claim SCFR.
- **AC-2** guarantees any AC-4 difference is a **readout** effect, not a substrate divergence.
- **AC-6** guarantees the effect is not a resource-faucet artifact.

---

## Part 9 — Resource accounting protocol

For every condition and every step, record and reconcile:

1. **Harvest outflow** `Σ Δ(resource)` attributable to harvesting.
2. **Regeneration inflow** `Σ regen` (with `regen_boost` from the condition's `G`).
3. **Capacity audit** `resource ≤ cap` at every cell (with a tolerance); count cap-hits.
4. **Mass balance** `resource(t+1) − resource(t) = inflow − outflow` (exact, given the clipping).
5. **Aggregate neutrality** `Σ G_B` (AC-1) and `Σ G_A` (AC-7) per snapshot.

The AC-6 verdict is **PASS** only if no condition acts as a net resource faucet (mass balance closes) and the difference is not explained by total resource mass/capacity/regen.

---

## Part 10 — Interpretation ladder (pre-registered)

| Level | Observation | Reading |
|---|---|---|
| **L0** | AC-0/AC-1/AC-2 fail | harness invalid — fix construction only, no scientific claim |
| **L1** | AC-4 pass, AC-5 fail (survives ablation) | cause **not isolated**; do **not** claim SCFR (owner rule) |
| **L2** | AC-4 pass, AC-5 pass, but AC-6 fails | effect is a resource-faucet artifact, not structure |
| **L3** | AC-4 pass, AC-5 pass, AC-6 pass | **structure is consequential** to the receiver through the existing operator — N1 supported |
| **L4** | AC-4 fail (no response difference) | **N1 closed** (structure not consequential at this operating point) |

---

## Part 11 — Closure rules (pre-registered, non-negotiable)

1. **If the structural effect survives the appropriate structural ablation** (`I` vs `A` / `I` vs `N` difference persists after replacing `h_c` by its mean) → **cause not isolated**; SCFR is **not** reported as supported.
2. **If SCFR fails under the aggregate-neutrality controls** (AC-1 or AC-5 fail, or the residual is an artifact) → **close N1**; do **not** tune `λ`, `κ`, `M_ref`, grid, seeds, or policies to manufacture a pass.
3. **No favourable-seed / favourable-λ selection.** All seeds and all registered λ reported.
4. **Do not proceed to N2/N3** unless N1 passes or a specific, documented reason indicates N1 is under-determined at 16×16.
5. **Stage 4 (integration) and Stage 5 (training)** remain **blocked** until a non-redundant functional role is established.

---

## Part 12 — Pre-registration ledger, open items, deliverables

### 12.1 Pre-registered fixed choices

| Item | Value |
|---|---|
| Extension | **N1 / SCFR** — replace `g(M_c)` by `G(c)` in cap+regen channels |
| Primary variant | **SCFR-B** (mass-conserving) |
| Reported-only variant | **SCFR-A** (original) |
| Operator | `h_c = min(1, Stencil.memoryGradient)` |
| Coupling domain `C` | all grid cells |
| Primary grid | **16×16** (4×4 reference preserved) |
| Operating point | `κ_M = κ_R = 1.0`, `M_ref = 0.05`, `initial_resource = 100`, `cap = 200/cell` |
| Primary λ | **1.0** (pre-registered, not post-hoc) |
| λ sweep (descriptive) | `{0.25, 0.5, 1.0}` |
| Structure realizations | **≥ 8** permutation seeds (all reported) |
| Policies | **≥ 2** frozen scripted memoryless receivers |
| Start cells | **16** fixed, paired |
| Comparison hierarchy | primary `I` vs `A` (N1-ablation) and `I` vs `N` (P-null); secondary `MAG`, `UNI(≡F≡G)`, `FRESH`, `ZERO`, `SA` |

### 12.2 Open items awaiting owner confirmation (before implementation)

1. **Primary λ and sweep set** — proposed `1.0` primary, `{0.25,0.5,1.0}` sweep (Part 2.5). *Amend if a different pre-registered λ is preferred.*
2. **The ≥ 8 structure realizations** — proposed: fixed permutation seeds `{1..8}` (recorded), single canonical layout per seed.
3. **The ≥ 2 receiver policies** — proposed: `random` and `greedy-harvest` (Phase-6/7 receiver set); add `dwell-then-harvest` if desired.

### 12.3 Deliverables (on authorization)

| Artifact | Path |
|---|---|
| Isolated harness (default-OFF; `λ=0` ≡ frozen) | `scripts/phase10_scfr_env.py` |
| Runner (matrix + stats + AC block + ledger) | `scripts/run_phase10_scfr.py` |
| Raw output | `scripts/phase10_scfr.json` |
| Report | `PHASE10_STRUCTURE_COUPLED_READOUT_REPORT.md` |
| Additive findings | append **Part 13** to `RESUMPTION_FINDINGS_REPORT.md` |

### 12.4 Execution protocol (once authorized)

`inspect → plan → approve → implement → run → report`. The runner must:
1. Reproduce the frozen reference **without overwriting** it (tempdir).
2. Prove **AC-0** (λ=0 reduction) and **AC-2** (substrate invariance) **before** reporting any effect.
3. Prove **AC-1** (aggregate neutrality) at machine precision `≤ 1e-12`.
4. Emit the full condition matrix, the ledger, and the AC verdict table.
5. Report **all** seeds and **all** λ; select none post hoc.

---

## Part 13 — One-line scientific statement

> Phase 10 tests **N1/SCFR** — the single most isolated non-redundancy extension — by routing the frozen ecological coupling through the **existing** `Stencil.memoryGradient`, using the **aggregate-neutral** mass-conserving form (`SCFR-B`) as the primary comparison while retaining the original (`SCFR-A`) as a separately identified, reported candidate; the test passes only if a receiver-response difference appears between intact and structure-ablated readouts, **vanishes under the N1 ablation**, and holds under identical substrate evolution, aggregate neutrality (`≤ 1e-12`), and closed resource accounting — and if it fails those controls, **N1 is closed rather than tuned**.

**Implementation is NOT authorized by this document.** This specification exists solely to fold aggregate-neutrality (and the A/B distinction, the 16×16 grid, and the closure rules) into the experimental design, as directed. Await owner approval before writing any Phase-10 code or running any Phase-10 experiment.
