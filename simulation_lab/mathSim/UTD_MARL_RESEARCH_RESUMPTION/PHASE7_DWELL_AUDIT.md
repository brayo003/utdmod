# PHASE 7 — Q1: Mobile-Agent Dwell-Time / Memory-Gate Satisfiability Audit

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN zero-divergence port (`java_faithful_substrate.py`). **No equation, coefficient, formation threshold, decay rate, transport coefficient, stencil, integration ordering, gate, or production Java was changed.** No training. No Minecraft. No commit/push. All artifacts additive.
**Script:** [run_phase7_stageQ1_dwell.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase7_stageQ1_dwell.py) · **Raw:** [phase7_stageQ1_dwell.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase7_stageQ1_dwell.json)

---

## 1. Question

Phase 6 showed that *mobile* agents produce ~0 M. Q1 makes that behavioural fact precise by asking:

> **How long do realistic policies actually dwell on a single cell, versus the substrate's fixed 10 s (40-epoch) continuous-occupancy requirement?**

The gate (unchanged, [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L555-L560)): `memoryTimerSeconds` accrues `dt = 0.25 s` **only** while the cell's previous-A ≥ `memoryFormationThreshold = 0.012`, and **resets to 0** on any drop. Formation is gated to 0 until the timer reaches `memoryQualificationSeconds = 10.0 s`. **Therefore a visit shorter than 40 consecutive epochs cannot form any memory, no matter its intensity.**

## 2. Design

Single agent, 4×4, `max_steps = 500`, UNMODIFIED [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py) on the frozen substrate. Policies are the exact Phase-6 Stage-B definitions (imported, not re-implemented). A *dwell* = a maximal run of identical consecutive agent positions. Deterministic policies run once (exact); `random` runs over 8 independent seeds.

## 3. Result — dwell-time vs the fixed gate

| policy | #seeds | max dwell (epochs) | max dwell (s) | gate-hit rate | time-fraction in gate-satisfying dwells | peak M |
|---|---|---|---|---|---|---|
| camp | 1 | 500 | **125.00** | **1.0000** | 1.0000 | 0.18261 |
| intermittent2 | 1 | 500 | **125.00** | **1.0000** | 1.0000 | 0.05103 |
| patrol_dwell_dwell10 | 1 | 11 | 2.75 | **0.0000** | 0.0000 | 0.03007 |
| patrol_dwell_dwell3 | 1 | 4 | 1.00 | **0.0000** | 0.0000 | 0.01862 |
| move_harvest_alt | 1 | 2 | 0.50 | **0.0000** | 0.0000 | 0.00215 |
| resource_greedy | 1 | 11 | 2.75 | **0.0000** | 0.0000 | **1.0e-5** |
| random | 8 | 17 | 4.25 | **0.0000** | 0.0000 | **0.0** |

(gate requirement = **40 epochs / 10.0 s**; `dt = 0.25 s`.)

## 4. Findings

1. **The gate is binary in "moves vs does not move."** Only the two policies that never leave the starting cell (`camp`, `intermittent2`) ever satisfy it — their dwell is the entire episode (500 epochs) and their gate-hit rate is **1.0**. Every *moving* policy has a gate-hit rate of **exactly 0.0**.

2. **No mobile policy comes close to the requirement.** The longest dwell of *any* mobile policy is **17 epochs (4.25 s, random)**; the realistic foraging policy `resource_greedy` peaks at **11 epochs (2.75 s)**. These are **27.5 %–42.5 % of the required 40 epochs**. The gate gap is **≥ 2.4× (best case) and ≈ 3.6× for a realistic forager**.

3. **The gate, not intensity, is binding.** Consistent with Phase 6, the M actually produced tracks the member of the "moves / does-not-move" split, *not* the amount of harvesting: `resource_greedy` harvests continually yet reaches only **1e-5 M**, while `intermittent2` (which rests half the time) reaches **0.051** — the difference is purely that it never relocates.

4. **This is a structural mismatch of the interaction model, not a measurement artifact.** The substrate's memory-formation design presupposes *sustained single-cell occupancy*. The mobile/foraging interaction model presupposes *relocation*. No realistic mobile trajectory bridges the two.

## 5. Verdict (Q1)

**Outcome A is confirmed as a quantified, behavioural fact, not an inference.** A mobile agent would need to dwell **~2.4×–3.6× longer than any realistic policy ever does** to trip the unchanged memory gate. Because this is a *behavioural/occupancy* gap in the frozen substrate's fixed requirement, the only levers are the **interaction model** (what agents are incentivised/able to do) or the **learning objective** — **not** any substrate coefficient (which the protocol forbids changing).

Evidence class: **SIMULATION-OBSERVED** (deterministic policies exact; `random` over 8 seeds).
