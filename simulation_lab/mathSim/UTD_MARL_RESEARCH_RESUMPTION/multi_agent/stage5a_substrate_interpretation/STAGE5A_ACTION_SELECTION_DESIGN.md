# STAGE 5A — Information-Guided Action-Selection Experiment (design only)

**Task:** Stage 5A Phase V. **Kind:** experiment *design*. **Do NOT execute.** **Date:** 2026-12-13.
Separates **interpretation** from **economic incentives**: reward differences must not pre-encode the
correct decision.

Evidence tags: OBSERVED / RECOMPUTED / MODEL-BASED / UNKNOWN.

---

## 1. Core idea

Construct **matched decision situations** in which the *only* thing that varies is the **substrate
state the agent observes**, and in which the **correct action is defined by an independently recorded
environmental outcome** (ground truth), not by the reward. This isolates the agent's ability to *use*
substrate information to decide.

---

## 2. Decision situations (registered task family)

Each item presents the receiver with **two otherwise-matched candidate cells** that differ only in UTD
history, and asks it to choose the one that better satisfies a **registered, externally-recorded
criterion**:

| Task | Decision | Ground-truth criterion (from recorded future) |
|---|---|---|
| **D1 persist** | choose the cell predicted to **retain memory** | which cell's M stays `> 0.1` longer at `t + H` |
| **D2 decay** | choose the cell predicted to undergo **activation decay** | which cell's A falls `< 0.01` sooner |
| **D3 transition** | choose the neighbourhood predicted to support a **specified substrate transition** (e.g. M formation) | which cell reaches formation first |
| **D4 matched-history** | choose between two cells with **similar local M but different joint state** | which one's future differs (recorded) |

Ground truth for every item is fixed **before** the agent acts, from the recorded environment rollout.
The reward is **identical for both choices** in the instrumented item (see §6) so that no reward
gradient reveals the answer.

---

## 3. Observation conditions (controls)

| Arm | Observation | Purpose |
|---|---|---|
| **FULL** | all five fields + neighbours + position | joint-substrate interpretation |
| **RESOURCE_ONLY** | `res_norm` + position only | floor; tests reward-proxy shortcut |
| **M_ONLY** | M at self + neighbours (+ position) | is M enough? |
| **SCRAMBLED_M** | full obs but M spatially permuted (multiset preserved) | is the **spatial structure** of M used? |
| **MASKED_FIELD** | full obs with one of A/D/B/S zeroed | per-field dependence |
| **COUNTERFACTUAL_SWAP** | observation from a **different** matched state, action mechanics identical | tests whether the *decision* follows the *substrate*, not position/reward |

Arms use the **same interface dimension (32)** and the **same architecture**; only information content
changes. `SCRAMBLED_M` reuses the production M-observation permutation (`b51_obs_adapter`) — an
**interface** intervention, not a substrate change.

---

## 4. Counterfactual design (identification)

- **Paired counterfactual items:** for each pair of matched states `(s, s′)`, present each in two
  instrumented items `(s left)`, `(s′ left)` and the mirrored arrangement. If the agent's choice
  **follows the substrate content** (not the spatial position of the buttons), accuracy is invariant to
  the arrangement. This removes positional response bias.
- **Counterfactual observation swap:** feed the observation of state `s` while the environment is in
  state `s′` (both states are physically admissible/matched in resource and geometry). The correct
  answer is defined by the **observed** state → tests whether the decision is driven by observation.
- **Limitation:** if a swapped observation corresponds to a **physically impossible** substrate state
  (e.g. M>0 but the true dynamics cannot produce it), the item is **flagged impossible and excluded** —
  the design must not manufacture impossible states (required disclosure).

---

## 5. Variables

**Independent:** observation condition (FULL/RESOURCE_ONLY/M_ONLY/SCRAMBLED_M/MASKED_FIELD/SWAP);
joint-vs-single-field; spatial arrangement (substrate-content-matched).
**Dependent:** choice accuracy (primary); choice consistency across mirrored arrangements; balanced
accuracy; per-condition; log loss (if probabilistic); reaction sanity (no degenerate single-action
collapse).
**Ground truth:** recorded future outcome per item (D1–D4).

---

## 6. Confound controls (explicit)

1. **Reward decoupled from correctness** in instrumented items (identical reward for both choices) — so
   a correct choice cannot be explained by reward gradient.
2. **Resource held constant** across the two candidate cells (or balanced), so `res_norm` cannot be the
   shortcut.
3. **Position controlled** (mirrored arrangements) so the agent cannot pass by always choosing a side.
4. **Action set held constant** across items.
5. **Observation-intervention vs substrate-intervention** clearly labelled (all controls here are
   **observation-path**; none alter physics).
6. **Matched-M pairs** to isolate joint-field information from M alone (Task A analogue).

---

## 7. Statistical approach

- Unit = an **independent agent seed** (and, where multiple items, treat an agent's item-accuracy as its
  observation). Pairing by matched `(s, s′)`.
- Primary test: **exact paired sign-flip permutation** over independent seeds (N ≥ 6 → min p = 1/64).
- Report CIs; **fixed-sequence or Holm** for the small condition family.
- **Model-selection never on the final test items.**
- Chance level = 0.5 per 2-alternative item; report the **count of items** so power is transparent.

---

## 8. Decision thresholds (registered)

- **Interpretation PASS:** choice accuracy on the **strongest single-field/resource baseline** is
  significantly exceeded by a **joint/neighbourhood** condition, **and** accuracy on `SCRAMBLED_M` /
  `COUNTERFACTUAL_SWAP` **falls to ~chance** (proving the decision tracks the *substrate content*, not a
  shortcut).
- **INCONCLUSIVE:** effect present but arrangement/swap controls not passed, or seed count below the
  exact-test floor.
- **FAIL:** joint ≤ best single-field/resource baseline, or accuracy explained by position/reward.

This design deliberately **separates** the two Stage-5A axes: a PASS here is about
**information-guided decisions**, and says nothing on its own about **economic productivity** (§ Phase VI).

---

## 9. Execution requirements (for a future, separately-authorized stage)

- **Preconditions:** a frozen interface hash-set (see manifest); recorded ground-truth items generated
  from **existing** trajectories (or controlled in-memory states) with **no new RL training** for the
  interpretation reads.
- If a *learned* decision-maker is eventually tested, it must be **trained separately** with a
  registered protocol; this document does **not** authorize training.
- **Stop conditions:** abort if source hashes drift; abort if instrumented items cannot decouple reward
  from correctness; never launch Minecraft; never modify production.
- **Deliverables (future):** frozen item set (JSON), observation-condition runner, per-seed accuracies,
  permutation results, integrity manifest.

**This is a design document only. Nothing here was executed.**
