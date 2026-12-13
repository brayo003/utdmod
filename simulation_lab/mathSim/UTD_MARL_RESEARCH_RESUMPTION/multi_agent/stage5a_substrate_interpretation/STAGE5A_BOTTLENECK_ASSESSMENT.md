# STAGE 5A — Bottleneck Assessment (+ Phase IV interpretation audit, Phase VI matrix, Phase VIII adversarial review)

**Task:** Stage 5A Phases IV, VI, VII, VIII. **Kind:** read-only. **Date:** 2026-12-13.

Verdict semantics (stated explicitly): for each bottleneck hypothesis,
**PASS = the evidence supports this as a current bottleneck**, **FAIL = evidence argues against it /
not a bottleneck**, **INCONCLUSIVE = conflicting or partial evidence**, **NOT TESTED = no experiment
exists to decide it**.

---

## Phase IV — Can existing checkpoints establish interpretation? (design audit, no training)

Existing evidence is **evaluation-time only** (reward / action frequency), never a
**representation probe**. Applying the eight registered questions to the located artifacts:

| # | Question | Available evidence | Answer |
|---|---|---|---|
| 1 | Behaviour changes when substrate obs changes (others controlled)? | B5.1: `A_with` vs `A_m_ablation` → R2 p = 0.59375, HARVEST frac 0.907 vs 0.908 | **NO** (for that receiver) |
| 2 | Responds differently to high-M vs high-A? | not separated in any artifact | **NOT TESTED** |
| 3 | Responds to neighbouring substrate states? | not separated | **NOT TESTED** |
| 4 | Exploits temporal persistence? | interface is instantaneous; no test | **NOT TESTED** |
| 5 | Uses D or S meaningfully? | `S≡0.5` in N1; no test | **NOT TESTED** (S likely uninformative) |
| 6 | Explained by resource-only correlations? | B5.1 `resource_only` arm ≈ full arm (72.4–76.3 r_harvest); harvest-dominated behaviour | **PLAUSIBLY YES** |
| 7 | Does spatial scramble eliminate the advantage? | B5.1 `C_scramble` ≈ `A_with` (no advantage to remove) | **N/A — no advantage existed** |
| 8 | Does M-only obs reproduce the full-substrate effect? | no M-only policy arm exists | **NOT TESTED** |

**Distinctions (required):** existing checkpoints demonstrate at most **absence of observation
sensitivity** (B5.1). They do **not** establish **predictive representation**, **policy dependence**, or
**causal information use**. A policy changing output when an observation changes would **not** by itself
prove interpretation; conversely B5.1's insensitivity does **not** prove the substrate is
uninterpretable — it may reflect the **economic** bottleneck (G) already known from B6.

**Minimum future diagnostic (specified):** a **frozen-checkpoint sensitivity probe** — feed controlled,
matched observation perturbations (M high/low, A high/low, neighbour-swap) to existing checkpoints and
measure action-distribution shifts **with no retraining** — plus the Phase V action-selection design.

---

## Phase VI — Separate comprehension from economic productivity (two independent axes)

| Interpretation axis | Economic-productivity axis | Cell meaning |
|---|---|---|
| FAIL / INCONCLUSIVE | FAIL | **Neither capability demonstrated** |

- **Interpretation axis = INCONCLUSIVE**: information is present (N1) but no policy-level interpretation
  evidence exists; the decisive probes (Phase IV #2–#5, #8) are NOT TESTED.
- **Economic axis = FAIL**: B6 (sender-attributable +0.0028 ≪ 5.0; self-trace dominance +36.87) and
  B5.1 (NO EVIDENCE) are **economic** negatives.
- **Do not combine** the axes. A positive Stage 2b-D (not achieved; 2b-D incomplete) would **not**
  automatically mean comprehension; a negative B5.1/B6 **must not** be read as comprehension failure.

---

## Phase VII — Bottleneck classification (independent)

### A. Substrate information bottleneck — **FAIL** (not a bottleneck)
N1-B (joint fields beat M-alone, Δ = +0.375, CI excludes 0) and N1-C (neighbour context predicts `dM`,
Δ = +0.242 low band) show the substrate **does** contain predictive information. Caveat: increment
attributable to `transport`/context, absolute level (0.75) below trivial baseline (0.958).

### B. Observation-interface bottleneck — **PASS** (structural bottleneck present; causal role INCONCLUSIVE)
Radius-1, instantaneous, non-standardized (`A ≪ M`), out-of-grid = zeros, **no source bit** (Phase I).
These **certainly** discard information (≥2-cell structure, diagonals, history, source). Whether this
**causes** the observed negatives is **INCONCLUSIVE** (confounded with C/G).

### C. Representation bottleneck — **INCONCLUSIVE**
B5.1 insensitivity is consistent with — but does not establish — a representation failure; no probe was
run. N1 shows the information is *learnable in principle* by a hand-built estimator, not by the policy.

### D. Temporal-learning bottleneck — **NOT TESTED**
The interface is instantaneous; no experiment tests use of persistence/delay.

### E. Spatial-reasoning bottleneck — **INCONCLUSIVE**
N1-C shows neighbourhood structure is predictive; B5.1 scramble produced no behavioural change, but that
is equally explained by G (economics). Not separable with existing data.

### F. Action-selection bottleneck — **NOT TESTED**
No information-guided action-selection experiment exists (Phase V is a design only).

### G. Economic bottleneck — **PASS** (demonstrated)
Recovery reward is creator-agnostic and gated (`M>0.1`), deposition is zero-yield-independent, and the
receiver self-conditions (+36.87) — the productive incentive for trace-following is absent (B6, B5.1).
This is the **strongest demonstrated** bottleneck.

### H. Attribution bottleneck — **PASS as an inherent limit; resolution NOT TESTED**
The interface carries **no source information**, so **creator identity is fundamentally unobservable
when states are identical** (Phase I, Task D). The *experimental* attribution question (sender-caused
vs self-caused) is addressed by the Stage 4 design but is **not yet executed**.

**Summary:** information **exists** (A not a bottleneck) and is **compressed** (B) but the limiting
factors for *productive coordination* are **G (economics, demonstrated)** and the **untested
interpretation stages C/E/F**; **H** is an inherent interface property.

---

## Phase VIII — Adversarial review

| Challenge | Finding |
|---|---|
| Is the 32-D observation sufficient for the tested tasks? | Sufficient for radius-1/instantaneous tasks; **insufficient** for ≥2-cell structure and temporal dynamics (Phase I). |
| Does `resource_norm` create misleading correlations? | **Yes, risk** — it correlates with recent activity (depletion/deposition) and is a required baseline everywhere. |
| Are substrate fields redundant/complementary? | `S` is **redundant** (≡0.5); `transport`/context are **complementary** (N1-B). A/D/B usefulness **UNKNOWN**. |
| Do temporal samples leak across splits? | **Risk** — must split by trajectory/contiguous regions; adjacent-step splitting is forbidden (Phase II §7). |
| Are spatial patterns distinguishable at radius 1? | Only those within the 5-cell cross; others **not observable** — must be reported, not assumed. |
| Do existing checkpoints provide genuine evidence of interpretation? | **No** — evaluation-time only; no probe (Phase IV). |
| Does the benchmark test real decisions or pattern recognition? | Undetermined by design intent; the **action-selection** experiment (Phase V) is what tests decisions, and is **not run**. |
| Could prediction succeed through a shortcut? | Possible via `res_norm`/position → mitigated by resource-only baseline + swap controls. |
| Does the action-selection test have an independently established correct answer? | Yes **by design** (recorded ground truth), **not yet generated**. |
| Any experiment changing physical substrate dynamics? | **No** — all proposed controls are observation-path; explicitly labelled. |
| Do conclusions exceed available sample size? | **Risk** — existing n=6 designs have exact floors (1/64) that under-power Holm families; stated. |

**No negative result was concealed; no missing evidence was converted into a positive result.**

---

## Unresolved questions (carried forward)

1. Is the observed negative primarily **B (interface)** or **G (economics)** or **C/E (representation)**? → **UNKNOWN**.
2. Does `A` carry usable information despite its numerical smallness? → **UNKNOWN**.
3. Can a frozen checkpoint's actions be shifted by matched substrate perturbations? → **UNKNOWN** (minimum probe needed).
4. Does neighbourhood structure matter to a *policy* (not just a regressor)? → **UNKNOWN**.
