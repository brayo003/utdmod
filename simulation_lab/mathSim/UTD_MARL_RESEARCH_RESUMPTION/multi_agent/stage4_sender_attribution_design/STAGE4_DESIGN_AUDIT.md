# STAGE 4 — Adversarial Design Audit (RG-2 Sender Attribution)

**Purpose:** challenge the Stage 4 design before it is considered for registration. This document is
deliberately hostile to the design. It enumerates confounds, weaknesses and unresolved questions, and
states whether the design is **causally identifiable**.

Companion: `STAGE4_EXPERIMENT_DESIGN.md`, `STAGE4_PREREGISTRATION.json`, `STAGE4_DECISION.json`.

---

## A. Verdict summary

| Question | Finding |
|---|---|
| Is the design causally identifiable? | **PARTIALLY — for fixed-behavior (replay) attribution; NOT for adaptive policies.** |
| Does Arm B capture the strongest self-trace baseline? | **YES for fixed-behavior contrast; NO for adaptive contrast (trajectories diverge).** |
| Does Arm A grant the receiver extra time/resource? | **NO** (identical horizon/start; suppression preserves resource depletion). |
| Does sender departure change unrelated conditions? | **NO** — only occupancy and substrate presence change. |
| Can the receiver contaminate the sender measure? | **Possible in adaptive arms; eliminated in Arm E and in the replay decomposition.** |
| Is the target observable through the real interface? | **YES, but only at radius 1** (discovery cost is real). |
| Is the oracle genuinely comparable? | **YES as a declared benchmark; NOT proven optimal.** |
| Are independent seeds sufficient? | **Seeds are INERT under IC-0; independence must come from the 8 configurations.** |
| Would a positive result establish more than single-cell exploitation? | **NO.** |

---

## B. Confounds, ordered by severity

### B1 (SEVERE → mitigable) — Creator-agnostic reward + zero-yield deposition
The recovery reward pays on *any* high-M cell, and deposition is unconditional on yield. The receiver
can therefore self-build the trace. **Mitigation:** the primary estimand is **Arm A − Arm B** with
**fixed action-sequence replay** and sender impulse suppressed; the receiver's self-trace is present
and identical in both terms, so it cancels. **Residual risk:** if the replay is not truly
position-identical (see B2), attribution leaks.

### B2 (SEVERE) — Replay position divergence
The fixed-trajectory replay assumes the receiver's positions are identical across arms. This holds
only if (i) sender movement is identical and (ii) no new collision interactions arise. The park is
≥12 away, so no collision is expected, **but this is an assumption to be asserted, not assumed**:
the executor must verify `positions_A == positions_B` per step and **abort** if they diverge.
*Design change required:* register the position-equality assertion as a hard precondition.

### B3 (HIGH) — Adaptive arms are not a pure counterfactual
Once π reads M, Arm A and Arm B trajectories diverge; `Δ_adaptive` conflates (a) the sender's substrate
value and (b) the receiver's behavioral change. **Decision:** `Δ_adaptive` is **secondary only**.
The primary estimand holds behavior fixed.

### B4 (HIGH) — W2 regeneration is a second, harvest-side channel
Production coupling is ON. A high-M cell boosts resource capacity/regen, so the sender's trace can
raise the receiver's **harvest** reward — not only recovery. This is legitimately sender-attributable,
but if it is not decomposed, the "recovery attribution" claim is incomplete. **Mitigation:** the §5.2
replay decomposition naturally yields the full reward delta; the report must **separate the recovery
component from the harvest/regen component**. Do **not** claim the effect is "recovery-only".

### B5 (HIGH) — Time-to-readiness is not controllable without an intervention
The receiver can only exploit once `A<0.01`. If it arrives too early, it must wait (or it leaves), and
waiting changes opportunity cost. The design does not fix a single "arrival" schedule; it measures the
eligibility window. **Open question:** is the receiver allowed to harvest while waiting? If yes, the
opportunity cost is small (~navigation only); if no, the cost inflates. **Decision needed before
registration:** register the receiver's waiting policy explicitly. *Recommended:* permit harvesting
while waiting (production-faithful) and measure the window.

### B6 (MEDIUM) — Config-level (not subject-level) inference
`N = 8` fixed configurations give an exact floor of 1/256 but the unit is a *fixed configuration*, so
inference generalizes only to those 8 cells. This is defensible for a feasibility screen, but must be
stated: it is **not** a population-level effect estimate. A larger randomized target distribution is a
future registration.

### B7 (MEDIUM) — Discovery cost is not modeled in the estimand
The receiver observes M only at radius 1. In Arm A it must physically approach the trace. If the
receiver's π is not trace-seeking, Arm A gives it no benefit and Gate A fails for a **discovery**
reason, not an economic one. The design must therefore **also** report the privileged Arm E (which
knows the target) to separate "cannot find it" from "not worth finding it." Gate A is defined on the
primary (fixed π) contrast; Arm E bounds the best case.

### B8 (MEDIUM) — Sender dwell depletes target resource
During dwell the sender HARVESTs `T_dwell` times at the target, depleting its resource. This is
identical across arms (suppression preserves depletion), so it cancels in `Δ_sender`. But it means the
target is **resource-poor** at arrival, which interacts with B4 (W2 regen). Must be reported.

### B9 (LOW) — Arm D is an observation-path control, not substrate relocation
The scramble destroys spatial correspondence in the *observation*, leaving the substrate intact. It
therefore cannot separate "the receiver cannot use M spatially" from "the substrate does not carry
usable spatial information." **Mitigation offered:** the relocated-trace variant (deposit at a
non-goal cell) is registered as an alternative substrate-side control.

### B10 (LOW) — Degradation term
`r_degrade = -0.5·max(0, ΔD)`. If a receiver HARVESTs at its cell, D rises → penalty. In the fixed
replay both arms have identical actions → identical D → the term cancels. In adaptive arms it does not.

---

## C. Design weaknesses (self-criticism)

1. **The primary estimand may be trivially ≈0** for the same structural reason B6 failed: if the
   receiver's own trace saturates its reward, the sender's marginal contribution is near zero even
   with the target freed. The design does not *create* headroom; it only removes the occupancy
   blocker. This is the correct scientific question, but the prior is that Gate A may fail again.
2. **Single-cell scope** limits the scientific yield: a PASS would justify only a single-cell
   learned-receiver experiment, not distributed coordination.
3. **Replay control depends on an implementation detail** (`_suppress` with resource depletion outside
   the guard). If the production guard changes, the matched-baseline claim breaks. The source manifest
   hash check guards against silent drift.
4. **The oracle's optimality is not established** — it is a benchmark, not an upper bound.

---

## D. Unresolved questions (must be answered or explicitly carried)

1. Receiver waiting policy while `A≥0.01` (B5) — **unresolved; register before execution.**
2. Whether `T_dwell = 400` is the right dwell for RG-2 (reused from Oracle V2) or should be re-swept —
   **unresolved; re-sweeping multiplies configs and is out of scope for the minimal design.**
3. Whether the W2 harvest-side channel (B4) dominates the recovery channel — **unknown until run.**
4. Whether a relocated-trace Arm D is preferable to the observation scramble (B9) — **reviewer choice.**
5. Whether `n_agents > 2` (occupancy competition) changes Gate B — **unknown; out of scope.**

---

## E. Causal-identifiability statement (required)

- A **fixed-behavior** sender-attributable estimand **is identifiable** given the §5.2
  suppression + replay design, **conditional on** the per-step position-equality assertion (B2).
- The **adaptive** estimand is **not** a pure counterfactual and is reported as a total effect only.
- No **population-level** causal claim is supported with `N = 8` fixed configurations.
- No claim about **multi-cell** information propagation is supported.

**If the position-equality assertion (B2) fails in any config, that config is EXCLUDED and the
identifiability claim is restricted to the remaining configs.** If it fails in all configs, the design
is **not** causally identifiable and must be reported as such.
