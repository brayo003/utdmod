# PHASE 7 — Q2a: Is Memory (M) Informative About Anything the Agent Values?

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Substrate:** FROZEN zero-divergence port. **No equation, coefficient, threshold, decay, transport, stencil, ordering, gate, or production reward was changed.** No training. No Minecraft. No commit/push. Additive only.
**Script:** [run_phase7_stageQ2a_informativeness.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase7_stageQ2a_informativeness.py) · **Raw (incl. every sample):** [phase7_stageQ2a_informativeness.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase7_stageQ2a_informativeness.json)

---

## 1. Question

Phase 6 showed the receiver is behaviourally M-blind. Q2a asks the deeper, reward-side question:

> **Does M carry a causal signal about outcomes the agent's reward depends on — beyond the fields the agent already observes (A, D, B, resource)?**

This is the decisive either/or for the "reward-objective" hypothesis: if M has **no** unique reward-relevant information, then *no* reward design (arbitrary or principled) can make it useful — i.e. Outcome D is fundamental, not a reward-design defect.

## 2. Design (causal, matched, no training)

1. **Sample real states.** Run the realistic mobile trajectories (Phase-6 Stage-B set: `camp`, `intermittent2`, `patrol_dwell10/3`, `move_harvest_alt`, `resource_greedy`, `random`×4 seeds) on the unmodified env; snapshot the **whole grid + resources** every 25 steps → **200 snapshots** → **3,200 (snapshot, probe-cell) samples**.
2. **Three branches, identical except M** (the causal control; action is a fixed `HARVEST` at the probe cell for `H = 8` epochs = 2.0 s):
   - `intact` — real M and its formation timer;
   - `m_ablation` — `do(M := 0, memoryTimer := 0)` (removes memory **and** its formation history);
   - `sham` — `M := 0.5·(0.5 + 0.5·sin(1.7x + 2.3y))` (information-void pattern; Phase-5/6 control).
3. **Causal effect of M** = `Y_intact − Y_m_ablation` (paired, identical actions). **Specificity control** = `Y_intact − Y_sham`.
4. **Redundancy test** — observational incremental `R²` of M beyond `[A, D, B, resource]`.

`H = 8 < 40` epochs, so the ablated branch cannot re-form M within the probe.

## 3. Results

### 3.1 Global paired causal effect (intact − m_ablation)

| outcome | mean | std | min | max |
|---|---|---|---|---|
| `Δresource` | **−1.04e-06** | 6.5e-06 | −1.10e-04 | +3.60e-06 |
| `ΔA` | +4.81e-05 | 2.8e-04 | −5.4e-07 | +5.12e-03 |
| `ΔD` | −1.11e-05 | 5.2e-05 | −7.76e-04 | +1.6e-10 |
| `ΔM` | +1.42e-03 | 9.1e-03 | 0.0 | +1.86e-01 |
| **`Δreward`** | **+3.09e-06** | 1.5e-05 | −1.13e-05 | +1.92e-04 |

### 3.2 Specificity control (intact − sham)

| outcome | mean | std |
|---|---|---|
| `Δresource` | +5.71e-04 | 5.1e-04 |
| `ΔA` | −8.24e-03 | 5.3e-03 |
| `ΔD` | +2.60e-04 | 5.0e-04 |
| **`Δreward`** | **−5.82e-02** | 6.1e-02 |

### 3.3 M-binned causal effect on reward

| M₀ bin | n | mean M₀ | ΔA (intact−abl) | ΔD (intact−abl) | **Δreward (intact−abl)** | Δreward (intact−sham) |
|---|---|---|---|---|---|---|
| [0, 1e-9) | 2000 | 2.1e-11 | +8.8e-10 | −3.7e-11 | +1.1e-11 | −7.54e-02 |
| [1e-9, 0.01) | 1084 | 5.8e-04 | +2.4e-05 | −1.1e-05 | +4.70e-06 | −3.26e-02 |
| [0.01, 0.05) | 102 | 2.0e-02 | +7.9e-04 | −1.5e-04 | +3.57e-05 | +3.78e-05 |
| [0.05, 0.2) | 14 | 1.1e-01 | +3.4e-03 | −6.0e-04 | +8.18e-05 | −3.51e-04 |

### 3.4 Redundancy test — incremental R² of M beyond `[A, D, B, resource]`

| target (intact outcome) | n | R² base | R² full | **ΔR²** |
|---|---|---|---|---|
| `resource` | 3200 | 0.7379 | 0.7381 | **+0.00018** |
| `A` | 3200 | 0.9840 | 0.9922 | +0.00820 |
| `D` | 3200 | 0.9999 | 0.9999 | +0.00001 |
| `reward` | 3200 | 0.9741 | 0.9742 | **+0.00002** |
| `reward` (M>0 cells only) | 1532 | 1.0000 | 1.0000 | **+0.00000** |

Recovery-gate firing steps: **intact = 0, ablated = 0**.

## 4. Findings

1. **M's causal effect on the agent's own reward is negligible.** Under identical actions, removing M changes reward by **≈ 3e-6** on average (and at most **≈ 8e-5** even on the strongest traces, M ≈ 0.11). The reward scale is dominated by harvest yield (**≈ +10/step**). M's reward reach is **~6 orders of magnitude below** the dominant term.

2. **This is structural, not incidental.** M can only enter the reward through the **degradation** term (`−0.5·max(0, ΔD)`), because the only other coupling — `reward_recovery·M·[A<0.01 ∧ M>0.1]` — **never fired** (0/3200 intact samples). Since M's causal effect on D is ~1e-5, its reward effect is bounded to ~1e-5. No horizon or scale change can lift this: the *coefficient-weighted reach* of M into the reward is intrinsically tiny.

3. **M is observationally redundant.** Adding M to `[A, D, B, resource]` improves reward prediction by **ΔR² = 0.00002** overall and **0.00000** among M>0 cells. The agent can already infer everything M might convey from fields it observes directly. (M helps predict A slightly, ΔR² = 0.008, but that carries no reward consequence.)

4. **The sham control proves the information is not what matters.** Perturbing M with an *information-void* pattern changes reward by **−5.8e-02** — **far larger** than the real M (−3e-6). If M's *content* were useful, the real signal would dominate. It does not.

## 5. Verdict (Q2a)

**M is NOT informative about anything the agent values.** It carries (i) a negligible causal reward effect (~3e-6, ≈6 orders below the dominant reward), and (ii) **zero unique information** beyond the fields the agent already observes (ΔR² ≈ 0 for reward). Therefore **no principled, non-arbitrary reward objective can make M useful**, and any objective that *did* would be arbitrary shaping — precisely what the protocol forbids.

→ **Outcome D is fundamental, not a reward-design defect.**

Evidence class: **SIMULATION-OBSERVED** (deterministic causal branches; 3,200 matched samples; 4 random seeds; paired design; sham and redundancy controls).
