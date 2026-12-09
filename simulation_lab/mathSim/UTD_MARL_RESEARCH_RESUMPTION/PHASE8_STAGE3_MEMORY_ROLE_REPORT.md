# PHASE 8 — Stage 3 Report
### W2 Successional Fertility — does persistent memory perform a genuine ecological role for an *independent* receiver?

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Script:** [run_phase8_stage3_memory_role.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_phase8_stage3_memory_role.py)
**Env extension:** [phase8_stage3_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/phase8_stage3_env.py)
**Raw output:** [stage3_memory_role.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/stage3_memory_role.json)
**Authority:** the frozen zero-divergence port [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py) (== Java production, max |Δ| = 0.0) remains the reference. No substrate equation, coefficient, threshold or gate was changed. No impulse-model change. No Minecraft. No training (Stage 5 is gated). Additive only.

---

## 0. Authorized scope (owner decision, "proceed to Stage 3")

Stage 3 investigates **W2 successional fertility independently** of the failed W1 alternatives, under explicit constraints:

- **Do NOT change the impulse model** — baseline impulse preserved. ✔ (Stage-3 env uses a plain `FaithfulMARLEnv` regen hook; `impulse_magnitude` is applied unconditionally on HARVEST exactly as in production.)
- **Controlled producer → receiver experiments.** ✔ (§2)
- **M develops only through the established mechanism.** ✔ (M forms via the frozen substrate gate during the producer segment; the coupling never touches M.)
- **Ecological coupling: M modifies local fertility / regeneration / capacity.** ✔ (§2 formula)
- **Measure whether the receiver obtains a genuine task-level benefit.** ✔ (§3, §5)
- **Six conditions retained: intact / M-ablation / sham-M / fresh / resource-matched / position-matched.** ✔ (§2)
- **Five measurement levels: production / persistence / detection / behaviour / reward.** ✔ (§3)
- **Account for total resource mass and regeneration; prevent an unrestricted resource faucet.** ✔ (§8)
- **Pre-register saturation and decay behaviour.** ✔ (§2)
- **Crucial test: the *receiver* benefits from **another** agent's trace — not the producer from its own modification.** ✔ (§2, §5)

---

## 1. Validity (AC-V)

`verify_baseline_equivalence_stage3()` — both invariants hold **bit-for-bit** (`max |Δ| = 0.0` on all 11 state fields, reward, resource):

| Configuration | max field Δ | max reward Δ | max resource Δ | verdict |
|---|---|---|---|---|
| all extensions OFF | 0.0 | 0.0 | 0.0 | **bit-identical** |
| coupling ON with κ = 0 | 0.0 | 0.0 | 0.0 | **bit-identical** |

The producer segment also reproduces the frozen Phase-6/Stage-2 producer trace exactly: `patrol_dwell10`, 500 epochs → **peak M = 0.03102** (Phase-6 reference `max_cell_M` = 0.031024). The hand-off environment is frozen into a deep snapshot and reused by **every** receiver run, so producer footprint, depletion and M are **identical across all six conditions** — the only variable is the ecological coupling the receiver experiences.

---

## 2. Experimental design

**Producer.** `patrol_dwell10`, single agent, 500 epochs (125 s), **coupling OFF** → identical hand-off for all conditions. Depletes its worked cells (pristine total 1600 → hand-off total **1201.1**; harvested **436.6**, of which ~37.6 returned via ordinary regen). Hot-spot cell = **(0, 2)**, M = 0.031.

**Hand-off.** Substrate footprint (A, M, D, B, S + timers) and resource depletion are frozen. The producer leaves; an **independent** receiver then arrives.

**Receiver.** Frozen scripted policy (no training this stage), `RECEIVER_STEPS = 250`, started from **each of the 16 grid cells** (16 deterministic replicates per condition). Primary receiver = `resource_greedy` (the realistic mobile forager, mirroring PPO/HARVESTing agents). Secondary = `myopic_dwell`. The succession coupling is switched on **during the receiver segment only**.

**Ecological coupling (W2, the only new mechanism).** Applied to the harness resource step (NOT the substrate):

```
g(M_eff)         = M_eff / (M_eff + M_ref)          # saturating, g(0)=0, bounded by 1
resource_capacity = initial_resource · (1 + κ_M · g(M_eff))
regen            = resource_regen_rate · inh · (1 + κ_R · g(M_eff)),   inh = 1/(1 + A + D)
```

**Pre-registered operating point / saturation / decay.** `κ_M = κ_R = 1.0`, `M_ref = 0.05`. Because `g` saturates, standing resource per cell is bounded by `initial·(1+κ_M) = 200/cell`, and the regen rate by `rate·(1+κ_R)`. The coupling is therefore **bounded, not a faucet**; it decays only via `g(M)` as M decays through the ordinary substrate rate. A κ-sweep {0, 0.5, 1, 2, 5} characterises the effect size (no best-κ cherry-picking).

**Six conditions** (the coupling *input* `M_eff` is the single controlled variable):

| Condition | Producer | Coupling | `M_eff` delivered to the ecology |
|---|---|---|---|
| **intact** | yes | ON | real substrate M (spatial pattern) |
| **m_ablation** | yes | ON | `0` (M removed from the coupling → reference ecology) |
| **sham_m** | yes | ON | fixed spatial **permutation** of M (same value multiset, pattern destroyed; seed varied per replicate) |
| **fresh** | no | OFF | pristine (resource = 100/cell, M = 0) |
| **resource_matched** | yes | ON | `uniform(mean M)` (same aggregate fertility, **no** spatial pattern) |
| **position_matched** | yes | ON | real M, receiver starts at the producer hot-spot (0,2) |

---

## 3. Five measurement levels (never conflated)

1. **Production** — producer `peak M = 0.03102`; a genuine trace forms (≥ 0.01).
2. **Persistence** — M survives the hand-off and the whole receiver segment (`end_M_max ≈ 0.0284` for all producer conditions); the producer's own trace is still present when the receiver arrives.
3. **Detection** — the receiver *does* encounter an altered opportunity, but only slightly: mean resource in its observation window: intact **23.03** vs ablation **22.90** vs sham **23.93** vs resource-matched **24.77** vs fresh **34.71**.
4. **Behaviour** — the receiver's action distribution changes: `TV(intact, ablation) = 0.0335`, `TV(intact, fresh) = 0.107`; moves 58.9 vs 58.5.
5. **Reward** — the receiver's task reward (harvest units); see §4–§5.

---

## 4. Condition matrix (primary receiver, `resource_greedy`, mean over 16 start cells)

| Condition | receiver reward | harvest units | window resource | moves | end M |
|---|---|---|---|---|---|
| intact | **1268.23** | 1265.73 | 23.03 | 58.9 | 0.02840 |
| m_ablation | 1257.72 | 1255.22 | 22.90 | 58.5 | 0.02834 |
| sham_m | **1270.08** | 1267.59 | 23.93 | 57.3 | 0.02837 |
| fresh | **1648.25** | 1645.75 | 34.71 | 44.0 | 0.00001 |
| resource_matched | **1282.81** | 1280.31 | 24.77 | 53.2 | 0.02834 |
| position_matched | 1265.83 | 1263.34 | 23.50 | 58.0 | 0.02875 |

---

## 5. The decisive result — M's role exists, but requires only M's *amount*, not its *content*

Paired contrasts (primary receiver, 16 matched start cells):

| Contrast | mean Δ reward | std | positive / 16 |
|---|---|---|---|
| intact − m_ablation | **+10.51** | 1.82 | **16 / 16** |
| intact − sham_m | **−1.86** | 3.01 | 4 / 16 |
| intact − resource_matched | **−14.58** | 3.49 | 0 / 16 |
| intact − fresh | −380.02 | 2.31 | 0 / 16 |
| position_matched (intact − ablation @ hot-spot) | +8.28 | — | — |

**Advantage over M-ablation** (the causal effect of the coupling, per surrogate):

| Surrogate of M | advantage over ablation |
|---|---|
| **intact** (real M pattern) | **+10.51** |
| sham_m (permuted pattern) | **+12.36** |
| resource_matched (uniform mean) | **+25.09** |

**Reading.** The succession coupling **does** give an independent receiver a small, repeatable reward advantage over M-ablation (**+10.51**, 16/16 for the realistic forager). So a genuine *causal* pathway **M → fertility → receiver outcome** now exists — the effect is not imaginary, and it vanishes exactly when M is removed from the coupling (m-ablation). **But** the advantage is **not** specific to M's information content:

- a **pattern-free permutation** of M (sham) reproduces it, slightly larger (**+12.36 > +10.51**);
- a **uniform mean-M** surrogate (resource-matched) reproduces it, much larger (**+25.09**).

This is structural, not noise: `g` is **concave**, so *concentrating* the same M on a few cells (the real pattern) yields **less total fertility** than *spreading* it (uniform). The real spatial pattern is therefore not merely redundant — it is **sub-optimal** for aggregate fertility on this grid.

**Consequence:** M still lacks a **non-redundant** functional role. Any positive-M surrogate — even a constant — does as well or better. The trace's *placement* carries no usable information about where food will be.

## 5a. Policy-dependence of the sign (secondary receiver)

The effect is **not robust in sign** across receiver policies. For `myopic_dwell` the intact−ablation gap is **negative**: intact **727.5** vs ablation **1077.5** (i.e. −350.0), while non-M surrogates are also lower. The altered ecology can therefore *harm* a dwelling forager as easily as help a roaming one. Any claim of a "genuine task-level benefit" must be qualified by the receiver's policy.

---

## 6. κ sweep (primary receiver) — the benefit is amount-driven

| κ (κ_M = κ_R) | intact reward | ablation reward | gap mean | gap std | positive / 16 |
|---|---|---|---|---|---|
| 0.0 | 1257.72 | 1257.72 | +0.00 | 0.00 | 0/16 |
| 0.5 | 1263.79 | 1257.72 | +6.07 | 2.54 | 16/16 |
| 1.0 | 1268.23 | 1257.72 | +10.51 | 1.82 | 16/16 |
| 2.0 | 1275.21 | 1257.72 | +17.49 | 2.33 | 16/16 |
| 5.0 | 1297.99 | 1257.72 | +40.27 | 4.29 | 16/16 |

The gap scales monotonically with the *amount* of fertility added — confirming the mechanism is a magnitude effect, consistent with §5. It is not a pattern effect at any strength tested.

---

## 7. Resource accounting / anti-faucet check

- Pristine total **1600** → hand-off **1201.1** (producer removed a net 398.9).
- Receiver ends with ~10 total; it strips the grid to near-zero, so extra regen translates directly into extra harvest.
- The coupling's capacity cap (`200/cell`) was never approached; highest observed per-condition end-total ≈ 13. The mechanism added ~10.5 reward units at the operating point — **~2.7 % of the producer's 398.9-unit depletion**.
- **Conclusion:** the coupling is bounded and behaves like succession (slow refill of worked ground), **not** an unbounded faucet.

**Producer vs receiver separation.** The producer's *own* benefit from M is ~0 (the coupling is OFF during production; the reward's `recovery` term is inert because M ≪ 0.1). The measured +10.51 is a purely **delayed, receiver-side** benefit — which is exactly the object Stage 3 was asked to isolate.

---

## 8. Verdict

Acceptance for a *defensible* ecological role requires all of: (AC-2) intact > ablation, sized & repeatable; (AC-3) the advantage **requires M's real pattern** (sham does not reproduce it); (AC-4) it **survives** the resource-matched control.

| Criterion | Result | Evidence |
|---|---|---|
| AC-2 (role vs ablation, sized, repeatable) | **MET** | +10.51 reward, 16/16 positive |
| AC-3 (advantage requires M's *content*) | **NOT MET** | sham advantage +12.36 ≥ intact +10.51 |
| AC-4 (survives resource-matched) | **NOT MET** | uniform-mean advantage +25.09 > intact +10.51 |
| AC-5 (behaviour change) | MET (small, policy-dependent) | TV = 0.0335 |
| **OVERALL role established** | **NOT MET** | AC-3 ∧ AC-4 both fail |

**Honest finding (precise negative).** W2 successional fertility *does* create a real, causal `M → fertility → receiver-reward` channel that is absent under M-ablation. However, the benefit is **driven entirely by the aggregate amount of M** used as coupling input, **not by M's spatial content**: a permuted surrogate matches it and a uniform mean surrogate beats it (concave saturation). M therefore still has **no non-redundant functional role** — a constant fertility term would reproduce the whole effect. No parameter was tuned to force a pass; the negative is the result of the controlled comparison the owner specified.

This also answers the two explicit owner asks:
- *"Establish that M-ablation removes the ecological effect."* → **Partially:** ablation removes the +10.51 (so *some* M magnitude is required), but the effect is reproduced by non-M surrogates, so it is not M-specific.
- *"Establish that sham-M does not reproduce it."* → **NOT established:** sham-M *does* reproduce (indeed slightly exceeds) it.

---

## 9. Bearing on the programme

- The **production** link is satisfied (Stage 2 controls + the established patrol producer form a trace).
- The **functional-role** link now has a *mechanism* (a causal environmental pathway) but **fails non-redundancy** — the same barrier Phase 4–7 identified, now shown to persist even when M is given a resource function. Making M *do more* is not enough; M must do something the other four fields **cannot**.
- Per the owner's plan, Stage 4 (integrate interaction + memory) and Stage 5 (train to exploit traces) remain **conditional**. The Stage-3 precondition — a causal, *beneficial-to-an-independent-receiver* ecological effect — is only weakly and non-specifically satisfied, so training should **not** be started on this basis. The next scientifically justified step is a **non-redundancy design** (a role for M that no other field and no M-independent surrogate can supply), not a larger κ and not training.

---

## 10. Provenance / reproducibility

- Substrate: frozen, unchanged; AC-V bit-identical (0.0) proven in-run.
- Impulse model: unchanged (baseline). No Stage-2 impulse/dwell knob is present in Stage 3.
- Producers: 1 deterministic (500 epochs); one frozen hand-off snapshot reused by all receiver runs.
- Receivers: frozen scripted policies; 16 deterministic start-cell replicates; 1 shared hand-off.
- Raw: `stage3_memory_role.json` (config, AC-V, producer, 12 condition aggregates, contrasts, behaviour, detection, resource accounting, κ sweep, acceptance).
- Reproduce: `python run_phase8_stage3_memory_role.py` (from the `scripts/` directory).
- Evidence class: **SIMULATION-OBSERVED** (bit-identical AC-V; frozen hand-off; deterministic policies over 16 positions; κ sweep). Not trained; no substrate change; no Minecraft.
