# PHASE 8 — Two-Workstream Technical Design Specification
### Interaction-Model Accessibility  +  Defensible Functional Role for Memory

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Status:** DESIGN ONLY — no implementation, no training, no substrate change.
**Authority:** the frozen zero-divergence port [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py) (== Java production, max |Δ| = 0.0) remains the **reference implementation**.
**Relationship to prior work:** additive. Phases 3–7 are **not** reopened; their negative results stand. This spec defines a *new interaction architecture* and a *new functional role for memory*, to be causally tested.

---

## 0. Why this spec exists (the gap it targets)

The chain the project must satisfy is six links:

| # | Link | Status entering Phase 8 |
|---|---|---|
| 1 | Agent A performs ordinary task activity | ✅ observed |
| 2 | That activity produces a substrate trace | ⚠️ only for *stationary* agents (Q1) |
| 3 | The trace persists (modification is durable) | ✅ Phase 3 / 6 |
| 4 | M carries a **consequential** environmental signal | ❌ M is redundant & reward-irrelevant (Q2a) |
| 5 | Agent B changes behaviour without direct comms | ❌ receiver is M-blind (Phase 6 D) |
| 6 | The change yields a **causal, non-replicable** collective benefit | ❌ not exercised |

Phases 4–7 localised the breaks at **link 2** (production, an interaction-model mismatch) and **link 4** (utility, a missing functional role). This spec addresses exactly those two, as **two coordinated but independently identifiable workstreams**.

---

## 1. Governing constraints (non-negotiable)

1. **Substrate equations are frozen.** No change to any of the five field equations, coupling coefficients, formation thresholds, decay rates, transport coefficients, spatial stencils, integration ordering, or the S/stability/coherence/burst gates. `java_faithful_substrate.py` stays the untouched reference.
2. **Baseline preserved as reference.** Every new mechanism is **default-OFF**; with all extensions off, behaviour must reproduce the Phase-6/7 baselines bit-for-bit.
3. **Extensions are explicit and additive.** New M→task couplings are declared architectural extensions, never "corrections" to the substrate.
4. **No arbitrary M reward.** We will **not** add a reward term that pays an agent for touching/observing M. Any benefit must arrive through a **defensible environmental function** (resource availability, recovery, spatial foraging efficiency) — M's role is *environmental*, the agent's reward stays task-based.
5. **No premature PPO campaign.** Training (Stage 6) is gated on Stages 2–5 passing with controls.
6. **Evidence discipline.** Keep raw machine-readable records; every metric traceable to observations; distinguish production / persistence / detection / behaviour / reward; do not treat missing measurements as zero; no commit/push; no Minecraft; additive reports only.

---

## 2. Configuration surface (what becomes a variable)

All new knobs live in the **MARL harness** ([faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py)), never in the substrate. Proposed defaults = baseline behaviour.

```
InteractionModel:
  # Workstream 1 — dwell economics  (default: baseline)
  dwell_mode          : {"baseline","travel_cost","renewable_site"}   = "baseline"
  move_cost           : float  >= 0        # reward penalty per MOVE        (default 0.0)
  renewable_fraction  : float in [0,1]     # fraction of cells that are renewable sites (default 0.0)
  renewable_rate      : float  >= 0        # per-step flow regen while occupied (default 0.0)

  # Workstream 1 — impulse interface  (default: baseline)
  impulse_mode        : {"baseline","yield_proportional","sustained_accrual"} = "baseline"
  impulse_magnitude   : float              # baseline 0.037  (knob, not equation)
  impulse_per_yield   : float  >= 0        # B1: impulse = impulse_per_yield * yield (default = baseline mag / yield)
  impulse_accrual     : float  >= 0        # B2: impulse *= (1 + accrual * consecutive_harvests), capped
  impulse_cap         : float

  # Workstream 2 — functional role of M  (default: OFF => reference)
  memory_coupling     : {"off","succession_fertility"}                = "off"
  coupling_kappa_cap  : float  >= 0        # capacity boost   κ_M
  coupling_kappa_regen: float  >= 0        # regen boost      κ_R
  coupling_M_ref      : float  > 0         # saturation scale M_ref / M50
```

**Identifiability rule:** in any experiment **exactly one** group is toggled on at a time during Stages 2 and 4. Integration (Stage 5) is the *only* stage that enables both.

---

## 3. Workstream 1 — Change the agent–substrate interaction model

**Problem (from Q1):** the memory gate needs **40 consecutive epochs (10.0 s) of single-cell occupancy** with `prevA ≥ memoryFormationThreshold (0.012)`; any drop → `memoryTimerSeconds := 0`. Every *moving* policy has gate-hit rate **exactly 0.0**; the realistic forager `resource_greedy` peaks at **11 epochs (2.75 s)** — **~3.6× short**. Only `camp`/`intermittent2` (never relocate) trip it.

The two sub-levers must remain **separately identifiable**.

### 3.1 W1-A — Dwell incentives (behavioural incentives)

> **Goal:** make *remaining in an area* economically optimal through the environment's **actual foraging dynamics** — **no M bonus**.

**Candidate mechanisms (test independently; select in Stage 2):**

- **A1 — Travel-cost area-restricted foraging.** Add an explicit `move_cost ≥ 0` (a legitimate foraging cost: relocation is not free) while keeping patches rich (`initial_resource`, `harvest_yield` unchanged). *Economic basis:* Charnov's Marginal Value Theorem — with costly travel and rich, slowly-renewing patches, staying (and re-harvesting regrowth) beats relocating. Dwelling becomes an *emergent optimum*, not a bonus.
- **A2 — Renewable-site foraging.** Deterministically designate `renewable_fraction` of cells as **renewable sites** that regenerate at `renewable_rate` **while occupied** (a tending-a-site dynamic; harvest of the local flow requires presence). *Economic basis:* real renewable resource patches (a spring, a fruiting stand, a trap line) reward residency.
- **A3 — Successional rotation** (deferred; couples to W2): worked cells recover only after being rested, and recover *richer* if previously worked. Rewards *return visits* rather than pure dwell; flagged because it overlaps W2's mechanism and must not double-count.

**Parameters:** `dwell_mode`, `move_cost`, `renewable_fraction`, `renewable_rate` (all default-OFF = baseline).

**Hypothesis (H1-A):** under A1 or A2, the reward-optimal *mobile* policy voluntarily dwells ≥ 40 epochs at productive cells as one mode of foraging behaviour, **without any M term in the reward**.

**Controls for W1-A:** baseline interaction; resource-matched; dwell disabled; and a *shuffled-economics* control (same resource totals, no residency advantage) to confirm the effect is the incentive, not added resource.

**Acceptance (W1-A):** at least one **mobile, relocating** policy exhibits gate-satisfying dwell (≥ 40 consecutive epochs with `A ≥ threshold`) as a *consequence of the economics*; verified by toggling `dwell_mode` off → dwell reverts to < 40 epochs. Distinguish "dwells because forced" from "dwells because optimal" (compare achieved reward).

### 3.2 W1-B — Impulse accessibility (action→substrate interface)

> **Goal:** a *realistic action* can produce a **stronger or more concentrated substrate impulse** — *without* changing substrate equations.

**Mechanism candidates:**
- **B1 — Yield-proportional impulse:** `impulse = impulse_per_yield · yield`. Rationale: working richer ground churns more substrate. Default reproduces `impulse_magnitude / harvest_yield`.
- **B2 — Sustained-work accrual:** impulse on a cell grows with consecutive harvests there (`× (1 + impulse_accrual·k)`, capped). Rationale: sustained effort concentrates disturbance.
- **B3 — Dedicated work action** (7th action, larger impulse, reduced/no yield). Higher cost (changes the action space); held as a fallback only.

**Critical analytic note (pre-registered):** the formation gate is **temporal**, not magnitude-based. A stronger impulse **cannot** reach `memoryTimerSeconds = 10 s` by itself; it raises `A` and **lengthens the post-harvest window during which `A` stays ≥ 0.012 across brief relocations**. So W1-B's *only* legitimate effect is to let a **moderately-dwelling** mobile agent keep the timer accruing — it cannot manufacture a trace from pure mobility. Any observed trace must be attributed to the *dwell × impulse interaction*, not to impulse alone.

**Parameters:** `impulse_mode`, `impulse_magnitude`, `impulse_per_yield`, `impulse_accrual`, `impulse_cap`.

**Hypothesis (H1-B):** with W1-B, a relocating policy that harvests at moderate cadence maintains `prevA ≥ 0.012` across move epochs long enough to saturate the timer, producing traces without literal camping. **Isolated (no dwell incentive) this is expected to be insufficient** — the negative is a valid, pre-registered outcome.

**Controls for W1-B:** baseline impulse; dwell-incentive off; magnitude sweep.

**Acceptance (W1-B):** a quantified map of `(impulse_magnitude × harvest cadence) → memoryTimerSeconds reached`; plus a clear statement whether B alone changes the *binary* gate-hit outcome for any realistic mobile policy.

### 3.3 W1 output artifacts
`stage2_interaction_models.json` (per-mechanism dwell distributions, gate-hit rates, peak M, reward), `PHASE8_STAGE2_INTERACTION_REPORT.md`.

---

## 4. Workstream 2 — Give memory a defensible functional role

**Problem (from Q2a):** M is (i) causally negligible for reward (Δreward ≈ **3e-6** vs **+10** harvest), and (ii) **observationally redundant** (incremental R² for reward **≈ 0.00002**, and **0.00000** among M>0 cells). Since M adds *no unique information*, no reward design — arbitrary or principled — can make it useful. **Therefore M must acquire a role that is non-redundant by construction.**

### 4.1 The architectural extension

**W2 — Successional fertility (recommended candidate):** couple M to the *environment*, not to the reward.

```
resource_capacity(x,y) = initial_resource · (1 + κ_M · g(M))
regen(x,y)             = resource_regen_rate · inh · (1 + κ_R · g(M)),   inh = 1/(1+A+D)
g(M)                   = M / (M + M_ref)          # saturating, g(0)=0  ⇒ reference recovered at off
```

*Ecological basis:* **secondary succession** — ground that has been disturbed/worked (which is exactly what raises M) subsequently **recovers faster and to a higher carrying capacity** once rested. This is a standard, defensible succession model; the trace *is* the marker of prior disturbance.

With `κ_M = κ_R = 0` the environment is **identical** to the reference. This is an **explicit extension**, not a substrate correction, and it is **not** an M-reward: the agent still earns only the task reward (harvest), and M's influence is *environmental* (where/how fast food returns).

**Alternative candidates (register, lower priority):**
- **W2-β — M as a depletion warning** (negative spatial signal: avoid recently-worked, slow-to-recover cells). *Risk:* likely fails the non-redundancy requirement, since A/D also mark recent activity (Q2a) — flag as expected-to-fail unless made the *only* long-lived marker.
- **W2-γ — M-gated recovery harvest** (resting a high-M cell releases a one-time yield). *Risk:* drifts toward an M-bonus; only admissible if the release is itself a *resource* dynamic, not a reward term.

### 4.2 The causal architecture to test (the 6-link chain, made concrete)

> A works a site → M rises → on rest, the site's fertility rises with M (succession) → B, *reading M in its observation*, re-tends the site → B harvests the recovered richness → **joint yield exceeds a fresh/matched control, and the advantage disappears under M-ablation and is not reproduced by sham-M.**

**Parameters:** `memory_coupling`, `coupling_kappa_cap`, `coupling_kappa_regen`, `coupling_M_ref`.

**Hypotheses:**
- **H2-1:** intact M produces a **measurable, causally-attributable** reward advantage via the resource channel.
- **H2-2:** `m_ablation` removes that advantage (coupling collapses with M→0).
- **H2-3:** `sham-M` (observed M replaced by an information-void pattern while *real* dynamics persist) **does not** reproduce the advantage — i.e. the benefit requires M's **content**, not its mere presence.

### 4.3 Controls (mandatory, per programme)
intact · m_ablation · sham-M · no-trace (fresh env) · **resource-matched** (equalise standing resource) · **position-matched** (equalise location).

### 4.4 Acceptance (W2)
The reward advantage of `intact` over `m_ablation` is **significant, sized, and reproducible**; `sham-M` provides **no** advantage; `resource-matched`/`position-matched` cannot explain it. If the advantage vanishes under ablation *and* sham fails to reproduce it, and it survives the matched controls → M has a **defensible, non-replicable functional role**. If not → record the precise missing capability (do not tune to force a pass).

### 4.5 W2 output artifacts
`stage4_memory_role.json`, `PHASE8_STAGE4_MEMORY_ROLE_REPORT.md`.

---

## 5. Identifiability matrix

| Experiment | W1-A dwell | W1-B impulse | W2 coupling | Establishes |
|---|---|---|---|---|
| Stage 2 | isolated on | off | off | mobile trace production from *interaction* alone |
| Stage 2 | off | isolated on | off | impulse interface reach (expected limited) |
| Stage 4 | off | off | isolated on | M's functional role, no production confound |
| Stage 5 | on | on | on | production **and** consumption jointly |
| Stage 6/7 | on | on | on | learned exploitation + robustness |

---

## 6. Execution plan (maps to the programme's Stages 1–7)

| Stage | Work | Required evidence | Artifact |
|---|---|---|---|
| 1 | **This spec** — specify dwell & impulse mechanisms, and M's role | Mechanisms feasible & independently testable | this file |
| 2 | Test **trace production** under the alternative interaction models | Mobile agents form traces during realistic behaviour | `stage2_interaction_models.json`, report |
| 3 | Specify M's **functional role** (succession coupling) | A measurable causal pathway M → task utility | §4 of this spec |
| 4 | Test that pathway: **intact / M-ablation / sham-M** | M gives a genuine, **non-replicable** benefit | `stage4_memory_role.json`, report |
| 5 | **Integrate** both mechanisms | Production **and** consumption work together | `stage5_integrated.json`, report |
| 6 | **Train independent agents** | Learned behaviour exploits traces **without direct communication** | checkpoints, `stage6_learning.json` |
| 7 | **Replicate** across seeds/configs | Effect robust, not a single-run result | `stage7_robustness.json` |

**Stage-6 integrity requirement:** the *only* channel between agents is the substrate. No shared reward (unless a matched control demands it), no message passing, no shared memory, no observation leakage (verified by an intentional "sealed-channel" run where M is masked → effect must disappear).

---

## 7. Metrics (five levels — never conflated)

1. **Trace production** — peak M, mean M at visited/neighbour cells, spatial extent, time-to-peak.
2. **Trace persistence** — duration above level; decay after departure.
3. **Receiver detection** — M within the **actual** observation window (own + 4 von-Neumann).
4. **Behavioural response** — action-distribution shift, `TV(P_intact, P_control) = ½Σ|P(a)−Q(a)|`.
5. **Reward / joint outcome** — `R_intact − R_control`, `ΔR²` of M beyond [A,D,B,resource], and **joint** return.

*Standing rule:* "an agent standing over a trace is **not** evidence of stigmergy; a changed policy response is **not** sufficient. The response must improve task performance, and the improvement must vanish under the appropriate causal ablation."

---

## 8. Overall acceptance criteria (all must hold for a positive)

- **AC-V (validity):** with all extensions off, behaviour is bit-identical to the Phase-6/7 baselines.
- **AC-1 (production):** a realistic **mobile** policy forms M ≥ **0.01** (≥ ~1 order of magnitude of dwell-class traces) attributable to a W1 lever (lever-off ⇒ M → ~0).
- **AC-2 (role):** `intact − m_ablation` yields a **sized, significant** reward advantage.
- **AC-3 (non-replicability):** `sham-M` fails to reproduce the advantage.
- **AC-4 (matched controls):** the advantage survives resource-matched and position-matched controls.
- **AC-5 (behaviour):** a frozen receiver shows `TV` **above its own seed noise** in the informative vs control condition.
- **AC-6 (joint benefit):** the joint outcome improves and the improvement is causally dependent on the trace (vanishes under ablation).
- **AC-7 (robustness):** AC-1–AC-6 replicate across ≥ 5 seeds and ≥ 2 configurations.

---

## 9. Pre-registered risks & expected negatives (do not tune to force a pass)

1. **Impulse alone cannot bypass the temporal gate** (§3.2) — an anticipated negative for W1-B in isolation.
2. **Dwell incentives may not produce a *reward-optimal* dweller** — if travellers still win, record it.
3. **Succession coupling may be exploitable by non-learned scripts** — if a trivial rule captures the whole benefit, that bounds the *learning* claim (report it).
4. **Sham-M may accidentally reproduce the benefit** if the coupling responds to *observed* rather than *real* M — a design error that must be caught and corrected, not accepted.
5. **Behavioural shift may not survive training** — policy drift may erase the sensitivity (Phase-5 precedent).
6. **Redundancy may persist** — if the other four fields already encode the succession signal, M stays redundant; measure `ΔR²` again and report honestly.

---

## 10. Non-goals

- No substrate-equation, coefficient, threshold, decay, transport, stencil, or gate change.
- No reward term that pays for touching/observing M.
- No new PPO campaign before Stages 2–5 pass.
- No re-litigation of Phase 3–7; those records are preserved unchanged.
- No commit, push, or Minecraft launch without explicit authorization.

---

## 11. Change control

Any deviation from this spec (new mechanism, parameter range, or acceptance threshold) is recorded as an **additive amendment** in this file's Appendix, with the reason and the date, before the corresponding experiment runs. The reference implementation and all prior reports remain unmodified.
