# PHASE 6 — Stage D: Causal Utility of Mobile-Agent Traces (DECISIVE)

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN (zero-divergence port). **Receiver:** a PPO policy trained once on the unmodified env and then **frozen** (weights identical across every condition, so no behavioural change can be attributed to additional training).
**Raw evidence:** `scripts/phase6_stageD_causal_utility.json` · **Script:** `scripts/run_phase6_stageD_causal_utility.py`
**Evidence class:** **SIMULATION-OBSERVED** — substrate response is deterministic (exact); the behavioural measure is a frozen policy evaluated over **3 independent receiver seeds** (independent replications of the *receiver*, not correlated repeats of the substrate).

---

## D.0 Purpose

Test whether a trace produced by a **real mobile-agent trajectory** causes a **causal** change in (a) the substrate and (b) a second agent's **behaviour** under the *existing* observation and action architecture. Report `R_trace − R_control` and `P(a|trace) − P(a|control)` with `TV(P,Q) = ½ Σ_a |P(a) − Q(a)|`.

## D.1 Conditions

| condition | definition |
|---|---|
| `intact` | sender's actual modification present; probe on the max-M cell |
| `m_ablation` | sender's modification present but **M zeroed on every cell** |
| `sham` | sender's modification present; receiver's **observed** M channel replaced by a deterministic position pattern (not the genuine trace) |
| `fresh` | pristine substrate (baseline response) |
| `resource_matched` | pristine substrate, **sender's resource map** (isolates resource differences) |
| `position_matched` | sender's substrate, receiver placed on a **non-traced cell** (isolates probe location) |

**Receiver probe:** one-shot `P(a | probe-cell observation)` (primary) + a 40-step closed-loop action histogram (secondary). Frozen policy, `PPODiscreteActor(32→64→64→6)`, seeds {0,1,2}.

## D.2 `camp` sender — strong trace at probe cell `(0,2)`, intact M = 0.13824

| condition | M@probe | window M | A0 | substrate `dA_end` | ΔdA vs intact | **TV one-shot** | TV closed-loop |
|---|---|---|---|---|---|---|---|
| **intact** | 0.1382 | 0.1382 | 0.06981 | **+0.000367** | — | 0 | 0 |
| **m_ablation** | 0 | 0 | 0.06981 | **−0.003641** | **−0.004008** | **0.00635** | **0.0000** |
| sham | 0.1382 | 0.1382 | 0.06981 | +0.000367 | 0 | 0.04211 | 0.01667 |
| fresh | 0 | 0 | 0 | +0.017336 | +0.016969 | 0.14194 | 0.03333 |
| resource_matched | 0 | 0 | 0 | +0.017336 | +0.016969 | 0.01011 | 0.01667 |
| position_matched | 0.1382* | 1.76e-7 | 0.06981 | +0.000367 | 0 | 0.08935 | 0.02500 |

\* `position_matched` M@probe is the *substrate* value at the condition's probe cell; the receiver itself stands on the non-traced cell, where its **window M = 1.76e-7**.

## D.3 `resource_greedy` sender — realistic mobile trace at probe `(3,0)`, intact M = 8.45e-6

| condition | M@probe | window M | A0 | substrate `dA_end` | ΔdA vs intact | **TV one-shot** | TV closed-loop |
|---|---|---|---|---|---|---|---|
| **intact** | 8.45e-6 | 8.45e-6 | 0.002579 | +0.017301 | — | 0 | 0 |
| **m_ablation** | 0 | 0 | 0.002579 | +0.017300 | **−3.7e-7** | **4.64e-7** | **0.0000** |
| sham | 8.45e-6 | 8.45e-6 | 0.002579 | +0.017301 | 0 | 0.03760 | 0.02500 |
| fresh | 0 | 0 | 0 | +0.017331 | +3.0e-5 | 0.44606 | 0.31667 |
| resource_matched | 0 | 0 | 0 | +0.017331 | +3.0e-5 | 0.00042 | 0.0000 |
| position_matched | 8.45e-6* | 3.32e-12 | 0.002579 | +0.017301 | 0 | 0.16747 | 0.07500 |

## D.4 Result 1 — Substrate-level causal memory: **CONFIRMED** (but only when a trace exists)

For `camp`, removing only M **flips the sign** of the substrate's response to an identical impulse
(`dA_end`: intact **+0.000367** → m_ablation **−0.003641**, Δ = **0.004008**). M therefore causally carries environmental history into the substrate's future dynamics — replicating the Phase-3 result on the frozen port.

For `resource_greedy` (M = 8.45e-6) the substrate response is **identical** with and without M (Δ = 3.7e-7): a mobile trace is too small to be causally detectable in the substrate.

## D.5 Result 2 — Behavioural response to M: **NOT OBSERVED** (the decisive finding)

The **frozen** receiver's action distribution changes by **TV = 0.00635** (camp) and **TV = 4.64e-7** (resource_greedy) when the genuine M field is ablated. In the closed loop the shift is exactly **0**.

**This is smaller than the receiver's own seed-to-seed variability.** One-shot probability of the dominant action (HARVEST), per receiver seed:

| condition (camp) | seed 0 | seed 1 | seed 2 | mean ± std |
|---|---|---|---|---|
| intact | 0.6748 | 0.7368 | 0.6569 | 0.6895 ± 0.0342 |
| m_ablation | 0.6866 | 0.7422 | 0.6547 | 0.6945 ± 0.0362 |

The intact↔M-ablation difference (≈0.005) is **~7× smaller** than the 0.034 seed standard deviation. The receiver is **behaviourally M-blind**.

## D.6 Result 3 — What the receiver *does* respond to (and the confound)

- The receiver responds strongly to the **fresh vs conditioned** contrast (camp TV = 0.142; greedy TV = 0.446), but the **resource-matched control removes most of it** (camp 0.0101; greedy 0.00042). The response is driven by **resource availability** (reward-relevant), not by M.
- The **sham** condition produces a *larger* TV than genuine M-ablation (`sham` 0.042 vs `m_ablation` 0.006 for camp). The receiver shows a small sensitivity to *any* M-shaped input but **does not track genuine M causally** — the Phase-5 **metric confound** (M_sensitivity ≈ 0.11–0.16 even in M-blind agents) is reconfirmed here at the action-distribution level.
- **position_matched** (TV 0.089 / 0.167) confirms the receiver uses the position channel, as designed.

## D.7 `R_trace − R_control` (return contrast)

- The **only** production-reward coupling to M is `r += reward_recovery·M·[A<0.01 ∧ M>0.1]`. That gate is **structurally unreachable** (Stage A; Part 5/6 of the findings report): A < 0.01 is never satisfied while M > 0.1. Hence the production `R_trace − R_control` attributable to M is **≈ 0 by gate-unreachability**, independent of the trace.
- A **joint-outcome** return under the multi-agent objective was **NOT EXERCISED**. The protocol forbids launching a Phase-6 PPO campaign, and no Phase-5 `.pt` checkpoints exist on disk. **Exact missing capability:** a frozen multi-agent checkpoint + a permitted joint-outcome evaluation harness. Given Result 2 (behavioural M-sensitivity ≈ 0), there is **no behavioural channel** through which the trace could change joint performance even if such a run were made.

## D.8 Controls / quality checks

- **Initial-state contamination:** every condition is built from a *copy* of the sender snapshot (or pristine `State()`); the one-shot observation is taken before any receiver action.
- **Resource depletion / spatial confounding:** isolated by `resource_matched` / `position_matched` — both show the receiver is resource- and position-driven, not M-driven.
- **Observation leakage / direct communication:** none — agents never share state except through the substrate; separate env instances.
- **Statistical honesty:** the substrate response is deterministic (exact). The behavioural measure is reported per-seed with mean ± std; **no significance is manufactured** — the M effect is explicitly *smaller* than cross-seed noise.

## D.9 Stage-D conclusion

> The causal chain **substrate-modification → substrate-memory** is intact for a *camping* trace (M causally shifts the substrate response by 0.004). But the chain **memory → receiver behaviour** is broken: a frozen receiver changes its action distribution by <1% (camp) / ~0% (mobile) when the genuine M is removed — below its own seed variability. The receiver is **behaviourally M-blind**; it acts on resource and position. No `R_trace − R_control` attributable to M is reachable through the production reward (dead gate).

---
*Stage E classifies this into the protocol's Outcomes A–D.*
