# PHASE 6 — FINAL VERDICT: Mobile-Agent Environmental Memory Accessibility & Causal Utility

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN — zero-divergence Python port of the Java production core. **No equation, coefficient, coupling, formation threshold, decay rate, transport coefficient, spatial stencil, integration ordering, stability/qualification gate, or production Java code was changed.** No Minecraft launch. No commit/push. All new artifacts are additive.
**Evidence:** Stage A `PHASE6_ACCESSIBILITY_BASELINE.md` · Stage B `PHASE6_TRACE_PRODUCTION_REPORT.md` · Stage C `PHASE6_RECEIVER_ACCESSIBILITY_REPORT.md` · Stage D `PHASE6_CAUSAL_UTILITY_REPORT.md`; raw JSON `phase6_stage{A,B,C,D}*.json`; scripts `run_phase6_stage{A,B,C,D}*.py`.

---

## 1. The eight required answers

| # | Question | Answer | Evidence class |
|---|---|---|---|
| 1 | **Can mobile agents generate M traces?** | Only if a cell is occupied **≥10 s continuously**. Stationary/camping agents: **yes**. Moving-harvest, greedy, and random mobile agents: **effectively no** (0 to 1e-5). | SIMULATION-OBSERVED |
| 2 | **How strong are those traces?** | camp **0.183**; patrol_dwell10 **0.031**; intermittent2 **0.051**; move_harvest_alt **0.002**; resource_greedy **1.0e-5**; random **0.0**. Bimodal, not unimodal. | SIMULATION-OBSERVED |
| 3 | **How long do they persist?** | A camping trace (M ≥ 0.03 over 5 cells) persists to **~400 s** of rest, dropping below 0.03 at **~800 s**. Decay is slow; persistence is **not** the limiter. | SIMULATION-OBSERVED |
| 4 | **Can another agent encounter them?** | Yes, when they exist: a receiver **on** the trace cell sees full M; one cell away sees **~1.5%** (single-cell-dominant). Mobile traces are **too small to encounter** (≈0). | SIMULATION-OBSERVED |
| 5 | **Can the receiver causally detect them?** | **Substrate: YES** for a camping trace (M-ablation flips the response: `dA_end` +0.000367 → −0.003641, Δ = **0.004008**). **Behaviour: NO** (TV = 0.006 camp, 4.6e-7 mobile). | SIMULATION-OBSERVED |
| 6 | **Does the receiver change its behaviour?** | **Effectively no.** Removing genuine M shifts the frozen policy's action distribution by <1% (camp) / ~0% (mobile) — **smaller than its own seed variability** (std ≈ 0.034). | SIMULATION-OBSERVED |
| 7 | **Does that change improve joint performance?** | **NOT EXERCISED** (a joint-outcome return needs a multi-agent run the protocol forbids). No behavioural channel exists: the only M reward coupling is the **dead** `[A<0.01 ∧ M>0.1]` gate, so `R_trace − R_control` attributable to M is ≈ 0 by construction. | NOT EXERCISED / implied-absent |
| 8 | **Dominant accessibility bottleneck?** | **Outcome D (behavioural utility failure)** for any trace that forms; **Outcome A (+ derived C)** for realistic mobile trajectories. **Outcome B is ruled out** as primary. | SIMULATION-OBSERVED |

## 2. Stage-E bottleneck classification

| Outcome | Definition | Verdict | Basis |
|---|---|---|---|
| **A — Trace production failure** | Mobile actions cannot form meaningful M. | **CONFIRMED (mobile regime)** | The memory-formation gate needs A ≥ 0.012 for **10 s continuous**; movement/mixed policies (greedy 1e-5, random 0, move-harvest 0.002) never hold a cell long enough. |
| **B — Persistence / encounter failure** | Traces form but decay/diffuse before encounter. | **NOT the bottleneck** | `camp` traces persist and remain accessible (5 cells ≥0.03) for up to ~400 s — well beyond any realistic encounter gap. |
| **C — Receiver observability failure** | Useful traces reach the receiver but are not represented in the observation. | **CONFIRMED (realistic mobile traces only)** | A mobile trace of **M ≈ 1e-5 ≈ 0** is below any usable signal in the observation. **Not** the case for `camp`, where M = 0.138 is a genuine, well-represented input. |
| **D — Behavioural utility failure** | The receiver observes/responds but it does not help coordination. | **CONFIRMED (dominant)** | Even a strong, observable, long-lived trace shifts frozen-receiver behaviour by <1% (below noise); the receiver is **M-agnostic**; the production reward's only M coupling is gate-dead. |

**Outcomes coexist.** The primary, decisive finding is **D**; **A** and its derived **C** explain *why D never even gets a chance* for ordinary mobile trajectories; **B** is explicitly not supported.

## 3. Where the causal chain breaks

```
mobile harvest impulse (0.037)
   └─> [gate: A≥0.012 for 10 s continuous]  ── BREAKS for any moving agent  ── Outcome A
         └─> M formed (only if stationary)  ── confirmed for camp
               └─> substrate causal memory (ΔdA = 0.004) ── CONFIRMED (Phase 3 replicated)
                     └─> receiver observes M (obs contains M) ── works for camp; invisible (~1e-5) for mobile ── Outcome C
                           └─> receiver policy acts on M  ── BREAKS: TV ≈ 0.006 / ~0  ── Outcome D (dominant)
                                 └─> joint benefit  ── no behavioural channel; reward gate dead
```

The chain is intact from *impulse → substrate memory*, and **breaks in two places**: (i) the **production** step only works for stationary agents (Outcome A), and (ii) the **consumption** step fails even when production and observability succeed (Outcome D).

## 4. Claim ledger

**ESTABLISHED**
- M formation requires ≥10 s continuous A ≥ 0.012 at one cell; any inter-harvest gap ≥ ~1.25 s (K ≥ 5 epochs) yields exactly M = 0.
- Camping agents form real traces (0.18); typical mobile/greedy/random agents form ≈0.
- Formed traces persist and stay accessible for hundreds of seconds (Outcome B not limiting).
- The substrate carries **causal** M-dependent memory (M-ablation ΔdA = 0.004 for camp) — Phase 3 replicated on the frozen port.
- A frozen PPO receiver is **behaviourally M-blind** (TV < 1%, below seed noise), responding instead to resource and position.

**CONTRADICTED**
- *"M ≈ 10⁻⁵ describes every mobile-agent trajectory."* → **Contradicted.** It is the *upper end* of the moving-policy class; random agents give exactly 0 and camping agents give 0.18. The distribution is bimodal.
- *"Persistent traces fail because they decay / stay spatially inaccessible before encounter."* → **Contradicted** as the primary bottleneck (Outcome B ruled out).

**UNRESOLVED / NOT EXERCISED**
- A multi-agent **joint-outcome return** contrast `R_trace − R_control` (blocked by the no-campaign constraint; no Phase-5 checkpoints exist). *Exact missing capability: a frozen multi-agent checkpoint + permitted joint-outcome harness.*
- Whether an **M-explicit learning objective** could make policies M-sensitive (a policy-learning question, out of Phase-6 scope).
- Whether a longer-horizon multi-agent regime would let real agents **choose to camp** (an interaction-model question).

## 5. Research decision (following from the measured bottleneck)

The bottleneck is **not** substrate coefficients, **not** decay/transport, and **not** a dead reward gate alone — it is:
1. **Trace production (A):** the existing mobile-agent interaction model (move-and-harvest) is **mismatched** to the substrate's memory-formation dynamics, which require ≥10 s of continuous single-cell activation. *This is an interaction/behavioural mismatch, not a substrate defect.*
2. **Behavioural utility (D):** even when production and observability succeed, the receiver's **policy objective provides no gradient toward M** — under the production reward the only M coupling is unreachable, and the dominant resource reward makes M economically irrelevant.

Accordingly, per the protocol's conditional branches:
- *"If the trace-production mechanism is inaccessible → determine whether the mobile interaction model is mismatched."* → **Yes; A confirms the mismatch (stationary requirement).**
- *"If receivers observe useful traces but do not respond → return to the learning architecture and investigate policy learning."* → **Yes; D says revisit the policy-learning objective.**

**Per the governing constraint, NO substrate coefficient change is recommended, and NO automatic PPO campaign is recommended.** The next research direction must follow from the bottleneck: investigate (i) the **policy-learning objective** — why the production reward gives no gradient toward M without arbitrary shaping — and (ii) the **interaction model** — whether realistic mobile behaviour can ever satisfy the 10 s stationary memory gate. Both are *learning/interaction* questions, not *substrate* changes.

## 6. Integrity statement

- Substrate frozen; parity baseline (max |Δ| = 0.0) preserved; no Java modified.
- All new experiments and reports are **additive**; Phase-3/4/5 artifacts preserved and unmodified.
- Missing measurements were **not** treated as zero (e.g. joint-outcome return is reported as NOT EXERCISED, not 0).
- Statistical honesty: the M-ablation behavioural effect (TV ≈ 0.006) is explicitly reported as **smaller than cross-seed noise (≈0.034)**; no significance is manufactured from correlated samples.
