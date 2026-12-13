# B6 Trace Transfer v1 — Sender-Created Trace Exploitability Test
## Registered Experiment Specification

**Status:** REGISTERED (pre-execution). Becomes binding when committed. Supersedes nothing.
**Oracle V2 standing:** Oracle V2 Outcome O0 is preserved exactly. This experiment tests the
single-eligible-cell economic opportunity that V2's four-cell O0 criterion did not test.
**Isolation:** All new code and artifacts live in `multi_agent/b6_trace_transfer_v1/`.
No production env, reward, substrate, B5/B5.1/Stage-2b-D artifact or checkpoint is modified.

---

## 1. Scientific question

Test the following causal chain:

1. Sender performs HARVEST actions in the shared UTD environment.
2. Those actions create a spatially structured substrate footprint (M at the target cell; A/D/B at
   neighboring cells) that persists after the sender rests.
3. A receiver observing only its local 32-D observation (A, M, D, B, S, resource_norm at self + 4
   neighbours + normalised position) can discover and navigate to the trace.
4. The receiver obtains greater total return by exploiting that footprint than by following the
   matched no-sender baseline.

The primary economic question: is **one eligible cell** (A < 0.01, M > 0.1) sufficient to
produce a productive receiver advantage, even though Oracle V2's registered four-cell criterion
was not met?

---

## 2. Relationship to Oracle V2

Oracle V2 O0 established: no dwell value yields ≥4 radius-3 cells with A<0.01 and M≥0.5 in ≥7/8
configurations. That criterion is correct and preserved.

However, O0 does not bound the economic value of the **one** eligible cell that was found. The
O0 viability criterion was designed to ensure the receiver could navigate to one of four cells
without privileged knowledge. This experiment tests whether a **privileged oracle** can exploit
one cell, and whether a **learned receiver** can discover it.

Economic calculation (from ORACLE_V2_CALIBRATION.json):

| T_dwell | Eligible window | M_at_target_final | Recovery/step (avg) | Oracle DELTA vs baseline |
|---------|----------------|-------------------|---------------------|--------------------------|
| 300 | steps 384–719 (336 steps) | 0.470 | ~0.145 | +5.5 |
| 400 | steps 484–799 (316 steps) | 0.704 | ~0.181 | **+24.2** |

Both are positive. T_dwell=400 is selected as the primary dwell value.

---

## 3. Shared controls (unchanged from production)

| control | value | source |
|---------|-------|--------|
| environment | `b51_obs_adapter.make_b51_env("A", w2=W2)` | `b51_obs_adapter.py` |
| grid / agents / horizon | 32×32 / 2 / 800 steps | `b51_common.py` |
| harvest_yield | 0.1 | `make_ma_env` default |
| impulse_magnitude | 0.12 | `make_ma_env` default |
| resource_regen_rate | 0.02 | `make_ma_env` default |
| W2 coupling | kappa_cap=0.5, kappa_regen=1.0, M_ref=0.05 | `b51_common.W2` |
| reward | production: r = 0.01 + 1.0·yield·[H] − 0.5·ΔD + 0.3·M·[A<0.01∧M>0.1] | `ma_env.py:270–290` |
| observation | 32-D: 5 blocks × [A,M,D,B,S,res_norm] + pos | `ma_env.py` |
| initial condition | IC-0: blank substrate (A=M=D=B=0, S=0.5, resource=100) | `oracle_v2_common.init_ic0` |
| sender schedule | DwellThenRestSender(target, T_dwell=400) | `oracle_v2_common.py` |
| registered configurations | 8 (target, receiver_start) pairs from V2 spec | `ORACLE_V2_EXPERIMENT_SPEC.json` |

**Forbidden changes (registered):** no increase of M, no obs scaling, no change to recovery
threshold or reward_recovery, no mem_incentive, no beta change, no diffusion/coupling change, no
harvest-reward change, no new shaping.

---

## 4. Source audit findings (Items A–F)

**Item A — Exact arm interventions:**
- Full obs: `obs_mode="full"` — all 5 substrate fields visible.
- Resource-only: `obs_mode="resource_only"` — substrate fields zeroed in obs, resource visible.
- M-ablation: `obs_mode="m_ablation"` — only M zeroed; A, D, B, S remain visible.
- Scramble: `B51DirectMEnv(scramble_m_obs=True)` — M in obs spatially permuted, substrate intact.

**Item B — Arm C scramble scope:**
- B6 Arm F (scramble) uses `B51DirectMEnv(scramble_m_obs=True)`: permutes M in the **receiver
  observation** only. Physical substrate and W2 coupling are unchanged.
- NOTE: W2 also modifies resource regen using real M. Observation scramble does NOT remove the
  W2/resource route. This channel is documented and not controlled in Arm F.

**Item C — M-ablation:** `obs_mode="m_ablation"` zeroes obs[b×6+1] (M) only. A, D, B, S remain
visible at indices b×6+{0,2,3,4} for each block b.

**Item D — CRITICAL: Sender suppression and resource isolation:**
`suppress_agents=(0,)` withholds substrate impulse only. **Resource depletion by the suppressed
sender still occurs** (the `resource[y,x] -= yv` line is not gated on suppress). For a true
no-sender baseline, the B6 no-sender arm uses a sender that RESTSs (never HARVESTs), eliminating
both impulse and resource depletion. Arm B in this spec implements this correctly.

**Item E — Private substrate and resource sharing:**
In `substrate_mode="private"`, each agent has an independent AccelGrid but the **resource field
is shared**. W2 coupling uses the mean M of private grids. Regen inhibition uses mean activation
and depth. This experiment does not use the private-substrate arm; the shared/no-sender contrast
is cleaner.

**Item F — Reward formula, timing, eligibility, observation layout:** Confirmed as above.

---

## 5. No-sender arm implementation

Arm B (NO_SENDER_FOOTPRINT) uses a sender that RESTSs for all 800 steps. This removes both:
- substrate impulse (no HARVEST → no external_input), and
- resource depletion (REST does not reduce resource field).

This is the correct implementation of the no-sender control, addressing Item D.

---

## 6. Experimental arms

All arms use matched initial conditions (IC-0), matched receiver starts, the same sender
schedule, the same episode horizon (800 steps), and the same evaluation configurations.

| Arm | Label | Sender | Receiver obs | Purpose |
|-----|-------|--------|--------------|---------|
| A | SENDER_TRACE_FULL | DwellThenRestSender(T=400) | full (all 5 fields) | Primary treatment |
| B | NO_SENDER_FOOTPRINT | RestSender (REST always) | full | Causal control |
| C | SENDER_TRACE_RESOURCE_ONLY | DwellThenRestSender(T=400) | resource_only | Substrate-blind |
| D | SENDER_TRACE_M_ABLATION | DwellThenRestSender(T=400) | m_ablation (A/D/B/S visible) | M-specific test |
| E | SENDER_TRACE_PRIVILEGED_ORACLE | DwellThenRestSender(T=400) | raw env state (privileged) | Economic bound |
| F | SENDER_TRACE_OBS_SCRAMBLE | DwellThenRestSender(T=400) | full + M-obs permuted | Spatial-info control |

Arms C and D are **not** identical: C zeroes all 5 substrate fields in obs; D zeroes only M.

---

## 7. Feasibility gate (pre-training)

**Gate E (privileged oracle):** Run Arm E (R3EconomicBound) across all 8 configurations.
If R3 does not achieve a productive advantage over Arm B baseline (mean delta > 0, positive in
≥5/8 configurations), the task has no demonstrated economic opportunity. STOP.

**Gate E threshold (registered):** mean(R3_total − B_total) ≥ 5.0, positive in ≥5/8 configs.

If Gate E passes, proceed to scripted-sender + learned receiver.

---

## 8. Hypotheses

**H1 — Sender trace formation:** The sender creates at least one recovery-eligible location
(A < 0.01, M > 0.1) persisting for ≥50 steps.

**H2 — Economic feasibility:** R3 (privileged oracle) achieves mean advantage ≥5.0 over Arm B
baseline across the 8 registered configurations.

**H3 — Receiver exploitation:** The learned full-observation receiver (Arm A) achieves a
productive advantage over the resource-only receiver (Arm C) in held-out evaluation.

**H4 — Causal sender dependence:** Arm A advantage over Arm B is positive and statistically
significant (registered test).

**H5 — Spatial information:** Arm A advantage over Arm F (scramble) is positive; establishing
that spatial M organization contributes beyond the W2/resource route already documented.

---

## 9. Training and evaluation

**Receiver training:**
- Policy: PPO (ppo_architecture.py, `24b6b1c2...`), sender is scripted (DwellThenRestSender).
- Training seeds: {200, 201, 202, 203, 204, 205, 206, 207} (8 seeds).
- Configurations: randomized from the 8 registered configs (cycle through configs per episode).
- Budget: 300 episodes × 800 steps per seed.
- Arms trained: A (full obs), C (resource_only), D (m_ablation).

**Evaluation:**
- Eval seeds: {1200, 1201, 1202, 1203, 1204, 1205, 1206, 1207} (held-out, independent).
- Eval configurations: all 8 registered configs (held-out positions).
- Eval budget: 1 episode per (arm, eval_seed, config) = 8 × 8 = 64 episodes per arm.
- Policy pairing: eval_seed 1200+i ↔ training seed 200+i.

**Primary endpoint:** R_total = r_harvest + r_recovery, summed over 800 steps, survival excluded.

**Practical-effect threshold (registered):** mean(A_total − B_total) ≥ 2.0 (2.5% of harvest
ceiling 80.0), positive in ≥5/8 eval seeds.

**Statistical test:** paired one-sided sign-flip permutation over 8 eval seeds; exact enumeration
(2^8 = 256 patterns); one-tailed p ≤ 0.05.

**Holm family (m=3):**
1. H4: Arm A vs Arm B (causal sender dependence)
2. H3: Arm A vs Arm C (substrate vs resource-only)
3. H5: Arm A vs Arm F (spatial information)

**Failure criteria:**
- If Gate E fails: STOP, record as INFEASIBLE.
- If 0/8 eval seeds show Arm A > Arm B: record NO_EVIDENCE (receiver exploitation not established).

---

## 10. Determinism note

The DwellThenRestSender is deterministic given target and T_dwell. The receiver policy is
stochastic (sampled) for training and primary evaluation. Greedy companion is secondary.

---

## 11. Execution stages

1. Stage 0: source hash verification (this spec).
2. Stage 1: registration commit (this file + spec.json + hash manifest).
3. Stage 2: fidelity verification (IC-0 blank confirmed; sender bit-identical to V2).
4. Stage 3: feasibility gate — Arm E (privileged oracle) vs Arm B.
5. Stage 4 (conditional on Gate E pass): train receiver arms A, C, D.
6. Stage 5: full arm evaluation A/B/C/D/E/F across eval seeds.
7. Stage 6: analysis, decision, report.

If any source discrepancy or implementation defect affects the registered test, STOP and report.

---

## 12. Artifacts to be produced

- `b6_common.py` — env factory, arm definitions, sender/receiver classes, episode runner
- `b6_oracle_gate.py` — Stage 3 feasibility gate
- `b6_train.py` — receiver training (Stage 4)
- `b6_eval.py` — full evaluation (Stage 5)
- `B6_TRACE_TRANSFER_REPORT.md` — final report
- `B6_TRACE_TRANSFER_DECISION.json` — decision
- `B6_TRACE_TRANSFER_RAW_RESULTS.json` — per-episode raw data
- `B6_TRACE_TRANSFER_INTEGRITY.json` — hash verification

**Date registered:** 2026-12-13
