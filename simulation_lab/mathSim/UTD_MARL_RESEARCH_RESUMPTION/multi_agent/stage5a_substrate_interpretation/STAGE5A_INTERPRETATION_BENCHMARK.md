# STAGE 5A — Substrate Interpretation Benchmark (design)

**Task:** Stage 5A Phase II/III. **Kind:** benchmark *design* using existing recorded data / controlled
in-memory representations. **NOT executed.** **Date:** 2026-12-13.

Purpose: establish **whether the information needed for meaningful interpretation is present and
learnable through the existing 32-D interface** — *not* to maximize benchmark performance.

Evidence tags: OBSERVED / RECOMPUTED / MODEL-BASED / UNKNOWN.

---

## 1. Design constraints (from Phase I)

- Observation is **radius-1 von-Neumann, instantaneous, non-standardized** — the benchmark must use
  **this** interface; it must **not** enlarge the radius to make tasks easier.
- Substrate fields are raw; because `A ≪ M` and `S ≈ const`, the benchmark must report per-field results
  so that a "joint" win is not silently an "M-only" win.
- `res_norm` is a substrate proxy → a **resource-only** baseline is mandatory on every task.

---

## 2. Task A — State discrimination

**Question:** can the agent distinguish UTD configurations with different *joint* characteristics?

**Label source (ground truth):** the substrate-generation parameters (which field was stimulated,
count of peaks, amplitude), recorded at data-generation time — **not** derived post hoc.

**Registered condition families (controlled, in-memory where needed):**
- High-A / low-M; Low-A / high-M; High-D / moderate-M; High-S / low-A (**note: S≡0.5 in existing N1
  data — see §7**); similar-M but different joint `(A,D,B,S)`.

**Metric:** balanced accuracy (primary), accuracy, macro-F1; per-field vs joint contrast.
**Critical control:** matched-M pairs (identical M, different joint state) → separates "joint matters"
from "M only".

**Observable within the interface?** Joint distinctions are observable **iff** they differ within the
5-cell cross. A distinction that requires a ≥2-cell view is **NOT observable** by construction.

---

## 3. Task B — Temporal-state interpretation

**Question:** do *current* observations predict **subsequent** substrate evolution?

**Registered targets:** future M persistence; future A decay; memory formation; structural
consolidation (D); baseline adaptation (B); change in neighbouring states (`dM`).

**Labels:** computed from consecutive recorded windows of existing trajectories (target = next-window
value/Δ). **Horizon:** registered per target (e.g. `dM` over one window, matching N1-C).

**Metric:** regression MAE and R² (primary for Δ targets); classification accuracy/balanced accuracy +
log loss where discretized.

**Critical control:** a **persistence-only** predictor (predict "no change") as the trivial baseline;
and the **instantaneous** interface means the model must infer dynamics from the current cross alone —
this is exactly the information-availability question.

**Do NOT** confuse predictive correlation with causal understanding (no intervention here).

---

## 4. Task C — Spatial interpretation

**Question:** can the agent distinguish spatially meaningful configurations through radius 1?

**Registered families:** one isolated memory peak; two separated peaks; three separated peaks; a
concentrated vs diffuse trace; a local M peak with high vs low neighbouring A; **similar local M with
different neighbourhood configuration**.

**Observable subset (must be reported explicitly):** only distinctions that manifest **within the
self+4-neighbour cross** are testable. Distinctions involving ≥2-cell spacing are **NOT observable** —
and the benchmark must **state this** rather than silently passing them.

**Metric:** balanced accuracy; confusion structure across families.

---

## 5. Task D — Source and history ambiguity

**Question:** can the interface distinguish states by **who/ how** created them?

**Cases:** (i) one agent; (ii) a different agent; (iii) repeated local activity; (iv) spatial transport.

**Fundamental finding (from Phase I):** the interface encodes **no source bit** (`sender_state_present =
False`; no deposition time, no id). Therefore:

> **If the physical substrate state is identical, source identity is fundamentally unobservable
> through this interface.** The benchmark must treat source discrimination as a **state-classification**
> problem: it can only succeed when the *state itself* differs (e.g. transport produces a broader A
> shoulder). It must **not** claim creator identification from identical states.

**Metric:** accuracy on (state-defeatable) source labels; plus an explicit **"identical-state" control**
where two sources produce byte-identical states → expected accuracy = 0.5 (chance). *This is a
falsification control, not a capability target.*

---

## 6. Baselines (required, all six)

| # | Baseline | Purpose |
|---|---|---|
| 1 | Constant / majority predictor | floor |
| 2 | **Resource-only** (only `res_norm` + position) | bound substrate-proxy leakage |
| 3 | **M-only** (M at self+neighbours) | the "trace" hypothesis alone |
| 4 | Individual-field (A-only, D-only, B-only, S-only) | per-variable info |
| 5 | Joint-field (all five, self cell) | does joint help over best single |
| 6 | Neighbourhood-context (self + 4 neighbours) | does spatial context help (N1-C analogue) |

All baselines share the **same model class and budget** (e.g. logistic/ridge/kNN with fixed
hyperparameters) so contrasts reflect **information**, not capacity.

---

## 7. Metrics, splitting, leakage

**Metrics:** balanced accuracy + accuracy + log loss (classification); MAE + R² (regression);
calibration (reliability) where probabilistic.

**Data splitting (mandatory):**
- **Trajectory-level / seed-level separation** — never split adjacent time steps of one trajectory
  across train/test and call it generalization.
- **Neighbour-leakage control:** because observations overlap spatially, hold out **contiguous
  regions/conditions**, not random cells, so that neighbouring observations do not leak between splits.
- **Model selection** must **not** use the final test set.

---

## 8. Missing evidence (explicit)

| Requirement | Status |
|---|---|
| Independent **trajectories** for interpretation labels | **UNKNOWN** — existing N1 data are *conditions*, not policy trajectories; B5/B5.1 dumps are *rewards/action frequencies*, not stored observation–label pairs. |
| Stored per-step observation vectors with substrate labels | **NOT FOUND** in the artifacts located |
| Source/creator labels for Task D | **NOT FOUND** (interface has no source bit; labels would need generation-time metadata) |
| Enough held-out cells for **intermediate** M band (N1-C analogue) | **NOT FOUND** (N1-C intermediate INCONCLUSIVE) |
| `S`-varying conditions | **NOT FOUND** (S≡0.5 in N1) |

**Consequence:** Tasks A/C can be partially addressed with **controlled in-memory representations**
(deterministic construction from the production substrate functions — *design-time*, no new
simulation runs); Tasks B/D and any **policy-level** claim are **INCONCLUSIVE** on existing data alone.

---

## 9. Decision rule for the benchmark

- A task is **SUPPORTED** only if a *joint/context* baseline beats the **strongest single-field and
  resource-only** baseline on **held-out, trajectory-separated** data with a CI excluding zero.
- If data are insufficient → **INCONCLUSIVE** (per §8), never a positive.
- A "joint beats M" result with `S` constant and `A` numerically tiny must be reported as **fragile**
  unless the A/D/B channel is shown to carry the increment.
