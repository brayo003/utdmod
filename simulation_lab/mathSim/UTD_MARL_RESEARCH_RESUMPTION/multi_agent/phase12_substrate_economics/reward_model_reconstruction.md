# Phase 12 — Reward Model Reconstruction (Deliverable 2)

**Phase:** 12 — Substrate Interaction Economics and Viability Audit
**Scope:** Reconstruct the reward / opportunity-cost model *independently from source*, verify it
empirically, and derive the exact break-even condition. Read-only w.r.t. all frozen production code.
**Evidence file:** `results/phase12_results.json` → `phase_A`, `phase_C`.

---

## 1. Source of truth

The reward is produced by the frozen production env, `scripts/faithful_marl_env.py` (`step()`), and
re-exposed by the multi-agent wrapper (`multi_agent/ma_env.py`) as the per-agent record
`env.last_records[i]`. The Phase-A reconstruction reads the *per-step record fields* directly
(`total, harvest, recovery, survival, degradation, yield, A_here, M_here, recovery_eligible, action`)
rather than trusting any summary, and re-derives the identity for every step.

Verified file hashes (Phase-12 preflight, `meta.source_integrity`):

| source | sha256 (16) | purpose |
|---|---|---|
| `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b` | production reward + substrate step |
| `multi_agent/ma_env.py` | `334dfd09f45f0526` | 2-agent wrapper, `last_records` |
| `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733` | W2 succession-fertility coupling |
| `scripts/java_faithful_substrate.py` | `52bacdac6565ed5c` | reference substrate numerics |
| `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813` | accelerated backend |
| (+ 5 further registered sources, all `ok=true`) | | |

`meta.source_integrity.all_ok = true` for all 10 registered sources.

---

## 2. The verified reward functional

```
r_i(t) = 0.01 · survival
       + 1.0 · min(0.1, res_here(t)) · [action_i(t) = HARVEST]
       − 0.5 · max(0, D_post − D_pre)
       + 0.3 · M_here(t) · [ A_here(t) < 0.01  ∧  M_here(t) > 0.1 ]
```

Registered constants (production config, `meta.production_config`):

| constant | value | role |
|---|---|---|
| `reward_survival` | `0.01` | per-step survival bonus |
| `reward_resource` | `1.0` | multiplier on harvested yield |
| `harvest_yield` (cap) | `0.1` | per-step harvest cap |
| `reward_degradation` | `−0.5` | penalty on structural-degradation increase |
| `reward_recovery` | `0.3` | multiplier on substrate memory while eligible |
| `gate_A` | `0.01` | recovery requires `A_here < gate_A` |
| `gate_M` | `0.1` | recovery requires `M_here > gate_M` |

Other production config: `grid = (32,32)`, `steps = 800`, `impulse (A per HARVEST) = 0.12`,
`regen = 0.02`, `initial_resource = 100.0`, W2 `{kappa_cap=0.5, kappa_regen=1.0, M_ref=0.05}`.

### Empirical verification (Phase A)

A 60-step mixed-action episode (`seq = [HARVEST, REST, MOVE_E, MOVE_W, REST, HARVEST, MOVE_N]`,
both agents offset) produced **120 per-agent records**. Results (`phase_A.empirical_verification`):

- `n_records = 120`
- `identity_ok = true`, `max_abs_residual = 0.0`  → `total ≡ survival + harvest + degradation + recovery`
- `harvest_ok = true` → `harvest = 1.0·yield` iff `action = HARVEST`
- `recovery_ok = true` → `recovery_eligible ≡ (A_here < 0.01 ∧ M_here > 0.1)`, and `recovery = 0.3·M` iff eligible
- `survival_ok = true` → `survival = 0.01` every step
- `degrade_ok = true` → `degradation ≤ 0`

The identity residual is **exactly 0.0** (float64), so the reconstructed functional is exact, not
approximate.

---

## 3. Per-action decomposition

| action | immediate reward | delayed effect | opportunity cost | state deps | eligibility |
|---|---|---|---|---|---|
| `HARVEST` | `1.0·min(0.1, res_here)` | deposits `A += 0.12` (impulse) → **closes recovery gate here** for this and subsequent steps; deposits `M` (memory) | forgoes recovery at this cell this step | `res_here` | `yield > 0` to earn harvest reward |
| `REST` | `0.3·M_here` if `(A<0.01 ∧ M>0.1)` else `0` | none (deposits nothing; `A` decays, gate opens) | forgoes `1.0·min(0.1,res)` harvest | `M_here, A_here` | `A<0.01 ∧ M>0.1` |
| `MOVE_*` | `0.3·M_dest` if `(A_dest<0.01 ∧ M_dest>0.1)` else `0` | changes access to other cells' traces | forgoes harvest **and** recovery at origin | destination `M,A` | destination `A<0.01 ∧ M>0.1` |

### Mutual exclusivity (the key structural fact)

`HARVEST` raises `A` at the harvesting cell by `impulse = 0.12`. The recovery gate requires
`A < 0.01`. Therefore **harvest and recovery cannot both be collected at the same cell in the same
step**: harvesting closes the gate for that step, and the gate re-opens only after `A` decays
(~80 steps, see `spatial_accessibility_analysis.md`). The receiver thus faces a *per-step, per-cell
binary choice* between two income sources.

---

## 4. Analytical break-even derivation

At a full cell (`res ≥ 0.1`, the abundant default) the receiver chooses, per resting step:

```
HARVEST :  0.1                       per step
REST    :  0.3 · M_here              per step   (when eligible)
```

Resting at the trace cell is weakly better iff

```
0.3 · M_here  >  0.1        ⟺        M_here  >  1/3   (≈ 0.3333)
```

**Per-step break-even condition: `M > 1/3`.** (`phase_C.per_step_break_even.abundant_resource_M_threshold
= 0.33333333333333337`.)

This replaces the earlier, incorrect full-horizon framing (`Σ M ≥ 0.1·800/0.3 = 266.67`). That framing
silently assumed the receiver could *not* harvest during non-rest steps. It can: movement and waiting
steps are spent harvesting at `0.1`/step at any resource-bearing cell, so they incur **no per-step
opportunity loss** while resource remains. The binding constraint is therefore purely the per-step
comparison `M > 1/3`.

With `reward_resource = 1.0` and `reward_recovery = 0.3`, no coefficient change is required for this
condition to be satisfiable: memory saturation (`M ≈ 2.0`, see below) is well above `1/3`. So
`phase_C.question_7_competitive_without_coefficient_change = true`.

---

## 5. The four opportunity-cost components (kept separate)

Per the spec's "Important distinction", these are reported as distinct quantities and never merged:

| component | definition | regime measured |
|---|---|---|
| **gross recovery reward** | `Σ 0.3·M_here` while resting eligible | `trace_hrest.recovery` |
| **forgone harvest reward** | `0.1 × (rest steps)` that could have been harvest steps | `0.1 × trace_hrest.rest_steps` |
| **movement opportunity cost** | `0.1 × (move steps)` forgone while relocating | `0.1 × trace_hrest.move_steps` (4 steps → 0.4) |
| **eligibility losses** | steps spent at the trace cell while `A ≥ 0.01` (gate still closed) | `(rest_steps − eligible_steps)` |
| **total receiver return** | the received `total` | `trace_hrest.total` |
| **sender's own return** | the sender agent's `total` | `accounting_sender_*` |
| **combined return** | sender + receiver `total` | `combined_*` |

Sender benefit and receiver benefit are **not** treated as interchangeable
(see `sender_receiver_accounting.md`); additional recovery reward is **not** treated as automatically
equivalent to net economic benefit (see `break_even_analysis.md`).

---

## 6. Achievable memory (`M`) vs deposit effort

`phase_C.achievable_M_vs_dwell` (measured, not assumed):

| dwell (steps) | peak M, 1 depositor | peak M, 2 depositors |
|---|---|---|
| 150 | 0.2648646599 | 0.4953500572 |
| 200 | 0.4015636729 | 0.7231192605 |
| 250 | 0.5403065038 | 0.9352729389 |
| 300 | 0.6765466986 | 1.1269259635 |
| 400 | 0.9306667485 | 1.4458973746 |
| 800 | 1.6247288505 | 2.0926286875 |

- `best_achievable_M = 2.0926286875` (2 depositors, full horizon)
- `memoryMaximum_bound = 2.0` (soft/saturation reference; observed slightly above it)
- **First single-sender dwell exceeding `M > 1/3`: `200` steps** (peak `0.4016`).
- At the short dwell used by the previous audit (150), peak `M = 0.2649 < 1/3` → recovery rate
  `0.3·0.2649 = 0.0795`/step **< 0.1**/step harvest. That is exactly why the previous short-dwell
  TRACE strategy was economically inferior.

---

## 7. What Phase A establishes

1. The reward functional is **exactly** reconstructed and empirically verified (`residual = 0.0`).
2. Harvest (`0.1`/step) and recovery (`0.3·M`/step) are **mutually exclusive** at a cell/step.
3. The break-even condition is the **per-step** inequality `M > 1/3`.
4. `M > 1/3` is **reachable** with unchanged coefficients (single sender at dwell ≥ 200; saturation `≈ 2.0`).
5. At the previous audit's dwell of 150 the trace was **below** break-even, explaining the previously
   reported inferiority — a dwell/time artefact, not a coefficient ceiling.

> These are point measurements under deterministic fixed geometries; they are not population
> estimates (see `statistical_methodology.md`).
