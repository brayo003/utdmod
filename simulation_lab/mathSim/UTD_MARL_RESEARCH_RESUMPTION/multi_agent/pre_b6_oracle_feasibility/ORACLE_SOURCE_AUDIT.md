# ORACLE SOURCE AUDIT — Pre-B6 Oracle Feasibility Diagnostic

**Stage:** 0 (read-only). **Status:** COMPLETE.
**Scope:** Establish, from source code and existing artifacts only (no assumptions, no
production edits, no execution), the facts required to design the Pre-B6 Oracle Feasibility
Diagnostic (propositions P1/P2/P3; arms A–F; endpoints; controls).
**Date:** 2026-12-13. **Base dir:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`.

> This document is the machine-readable audit's human companion. `ORACLE_SOURCE_AUDIT.json`
> carries the same content structurally. **No production file was modified** to produce it.

---

## 0. Reward economics — the "first i will need you to adress this" item

**User claim under audit:** *"reading a neighbour's trace must be worth at least the local
harvest the agent forgoes. Currently it is worth ~10,000× less, so no learning algorithm — and
no observation ablation — will produce trace-following."*

**Verdict: DIRECTIONALLY CONFIRMED — with one material precision.**

The production reward has exactly one M-linked term. In the **two-agent production configuration
that B5.1 / Stage 2b-D / B6 actually run**, for any *mobile / trace-following* policy that term
evaluates to **exactly 0** (M ≈ 1e-5 ≪ gate 0.1). The qualitative conclusion ("no learning
algorithm can be incentivised to *follow the trace* by the direct reward channel") therefore
holds — and is in fact *stronger* than the "10,000×" phrasing: the direct incentive for a moving
agent is not merely small, it is **identically zero**.

**Precision caveat (NOT VERIFIED for the two-agent config).** The gate is *closed for mobile
policies*, but it is **not structurally unreachable in general**: the trace-formation study shows
a **near-stationary camper** (uninterrupted single-cell harvesting, no gap ≥ 5 epochs) reaches
M = 0.1235@400 and 0.2808@800 (`RESUMPTION_FINDINGS_REPORT.md` Part 6 §7.1). So a *camping* policy
can open the gate. However (a) camping is the opposite of trace-following, and (b) the Stage-A
evidence (`§6.1`) was measured at the **single-agent** impulse 0.037 / 500 steps, whereas the
two-agent production uses impulse 0.12 / 800 steps. **Gate reachability in the two-agent
production config is therefore an empirical question the diagnostic must measure directly
(`recovery_eligible` counts), not assume.**

The exact multiple "~10,000×" is also a **cross-scale artifact** and must be stated precisely:

| quantity | value | source |
|---|---|---|
| direct M-reward term in production | `reward_recovery · M`, gated by `[A<0.01 ∧ M>0.1]` | `faithful_marl_env.FaithfulMARLEnv.step` L148–149; `ma_env.MATwoAgentEnv.step` L279–280 |
| `reward_recovery` | **0.3** | `faithful_marl_env.FaithfulMARLEnv.__init__` L49 |
| gate reachability (mobile policies) | **closed** — a *mobile* cell has M ≈ **1e-5 ≪ 0.1** | `RESUMPTION_FINDINGS_REPORT.md` §6.5, Part 6 §7.2 |
| gate reachability (camping policy) | **can open** — uninterrupted camper M = 0.1235@400, 0.2808@800 | `RESUMPTION_FINDINGS_REPORT.md` Part 6 §7.1 |
| ⇒ direct M-reward for a *mobile / trace-following* receiver | **exactly 0.0** | consequence of the closed gate |
| opportunity cost of forfeiting one harvest | `reward_resource · harvest_yield = 1.0 · 0.1 = **0.1**` | `faithful_marl_env` defaults + **`ma_env.make_ma_env(harvest_yield=0.1)`** L326; `b51_obs_adapter.make_b51_env(... harvest_yield=0.1)` L161; `stage2b_b_ppo.YIELD=0.1` L55 |
| the "~+10" figure in the report | uses the **single-agent** `FaithfulMARLEnv` default `harvest_yield=10.0` | `faithful_marl_env.__init__` L50 default; `RESUMPTION_FINDINGS_REPORT.md` §6.5 ("forfeiting a harvest (≈ +10)") |

**Interpretation.** The report's §6.5 computes the gap as `BETA·M` = 80 · 1e-5 = **8e-4**
against an opportunity cost of **+10** (⇒ ~1.2e4 ≈ "10,000×"). That +10 is the **single-agent
Phase-5 script** scale (`harvest_yield=10.0`). The **two-agent production** scale is
`harvest_yield=0.1` (confirmed in `ma_env.make_ma_env`, `b51_obs_adapter.make_b51_env`, and
`stage2b_b_ppo.YIELD`). On the production scale:
- the *direct* term for a mobile receiver is `reward_recovery·M·[gate]` = **0** (gate closed)
  ⇒ harvesting (≤ +0.1/step) strictly dominates trace-following (0/step);
- if one (counterfactually) removed only the gate but kept `reward_recovery=0.3`, a mobile trace
  M≈1e-5 pays 3e-6 vs 0.1 forgone ⇒ ≈3e4× — same order as the quoted figure.

Either way the **policy-relevant fact is unchanged**: the direct reward channel cannot make
trace-following attractive, and **no observation ablation can create an incentive** (an ablation
changes what the policy *sees*, not what it is *paid*). This is consistent with B5.1's
`NO EVIDENCE` verdict.

**The one channel that is NOT dead** is *indirect*: the W2 succession-fertility coupling makes a
trace-laden cell regrow resource faster / to a higher cap (see §C7 below). That is a **future
resource-availability** effect, not a reward term — and it is exactly what the Oracle Diagnostic
must test (P2/P3). `RESUMPTION_FINDINGS_REPORT.md` Parts 10–11 already show this channel is
**live but amount-driven, not pattern-driven** (intact−ablation +10.51, 16/16; intact−permute
−3.04). **Consequence for the diagnostic:** it must not touch the reward; it must probe whether
the *indirect* resource pathway can be exploited.

---

## A. Required per-step reward decomposition (determination #1)

`faithful_marl_env.FaithfulMARLEnv.step` (L139–161) and the two-agent override
`ma_env.MATwoAgentEnv.step` (L269–292) are structurally identical:

```text
r_survival = reward_survival                                  (= 0.01, every step)
r_harvest  = reward_resource * yields[i]      if action==HARVEST  (= 1.0 * min(harvest_yield, resource_here))
r_degrade  = reward_degradation * max(0, ΔD)                  (= -0.5 * max(0, fieldDepth_post - fieldDepth_pre))
r_recovery = reward_recovery * M              if (activation<0.01 AND memory>0.1)   (= 0.3 * M, gated)
R          = r_survival + r_harvest + r_degrade + r_recovery
```
Per-step components are published read-only in `env.last_records[i]` with keys
`harvest, degradation, recovery, survival, total, yield, res_here, M_here, A_here,
recovery_eligible` (L152–160 / L283–291). **Evidence: LIVE SOURCE READ.** Confidence: HIGH.

---

## B. Source-audit table (required format)

| # | Claim | Exact source file · function | Actual implementation | Evidence | Confidence / unresolved |
|---|---|---|---|---|---|
| 1 | Observation is 32-D = 5 blocks×6 + pos; each block `[A,M,D,B,S,res_norm]` | `faithful_marl_env.py` · `_block` L168–179, `_obs_single` L181–191; `ma_env.py` · `_block_on` L131–140, `_obs_single` L142–154 | `b = [activation, memory, fieldDepth, baseline, structuralResistance, res_norm]`; blocks = self,N,S,W,E; `pos=(x/(w-1), y/(h-1))`; `res_norm = resource/initial_resource` | source read; `b51_obs_adapter.obs_layout()` | HIGH |
| 2 | M observed at absolute indices (1,7,13,19,25) | `b51_common.py` · `M_OBS_INDICES` L63; `b51_obs_adapter.obs_M_channel` L62–66 | per-block field index 1 ⇒ `6*b+1` | source read | HIGH |
| 3 | `m_ablation` zeroes only `b[1]`; `resource_only` zeroes `b[0..4]` | `faithful_marl_env.py` L175–178; `ma_env.py` L136–139 | `m_ablation: b[1]=0`; `resource_only: b[0]=b[1]=b[2]=b[3]=b[4]=0` (res_norm kept) | source read; `field_ablation_lib` docstring | HIGH |
| 4 | Reward stars exactly as listed in A | see §A | see §A | source read | HIGH |
| 5 | Direct M-reward gate `[A<0.01 ∧ M>0.1]` is **closed for mobile/trace-following** policies (open for campers) | `faithful_marl_env.py` L148; `ma_env.py` L279; `RESUMPTION_FINDINGS_REPORT.md` §6.1, Part 6 §7.1 | `eligible = (A<0.01 and M>0.1)`; mobile M ≈1e-5 ⇒ `recovery_eligible=False`; camper M 0.1235@400/0.2808@800 ⇒ can be True | §6.1: recovery share 0.000%, eligible 0 for random/scripted_harvest/scripted_m_rest/ppo_full (single-agent, 500 steps); Part 6 §7.1 camping frontier | HIGH (mobile); UNRESOLVED (two-agent production config) |
| 6 | Two-agent production uses `harvest_yield=0.1` (not 10.0) | `ma_env.py` · `make_ma_env` L326; `b51_obs_adapter.py` · `make_b51_env` L161; `stage2b_b_ppo.py` L55 `YIELD=0.1` | `harvest_yield=0.1`; `reward_resource=1.0` ⇒ max +0.1 per HARVEST | source read | HIGH — **this is the scale correction to the "10,000×" figure (§0)** |
| 7 | M affects resource **capacity and regeneration** via W2 (indirect) | `phase8_stage3_env.py` (`g_saturating`, `coupling_M_field`); `ma_env.py` · `_coupling_m_eff` L157–178, `step` L252–267 | `g=M/(M+M_ref)`; `cap=initial·(1+κ_cap·g)`; `add=regen_rate·inh·(1+κ_regen·g)`; `inh=1/(1+A+D)` | source read; `W2={κ_cap:0.5,κ_regen:1.0,M_ref:0.05}` in `b51_common` L54 | HIGH |
| 8 | `coupling` is ON by default in the B5.1/2b-D env path | `b51_obs_adapter.make_b51_env` L142 default `coupling=True`; `b51_common.W2`; `ma_env.make_ma_env` L327 default `coupling=True` | W2 coupling active with registered κ | source read | HIGH |
| 9 | A and D inhibit resource regen directly; B and S do not enter the resource equation | `faithful_marl_env.py` L134 (`inh=1/(1+A+D)`); `ma_env.py` L264; `java_faithful_substrate._memory_formation` L348–354 (uses `baseline`) | regen inhibition depends on `A` and `D` only; `B` (baseline) and `S` (structuralResistance) influence substrate *transport/formation* but not the resource `inh` term | source read | MEDIUM-HIGH (S's full reach into transport is via `_transport_modifier`; not a resource equation) |
| 10 | All five fields are observable to the agent | §B.1 | `b[0..4]` = A,M,D,B,S | source read | HIGH |
| 11 | Sender deposits an M trace (impulse) at its harvest cell | `ma_sender.ScriptedSender`; `b51_sender` (impulse 0.12, extent 1.0); `ma_env.step` L219–221 | on HARVEST, `ext[(x,y)] += impulse_magnitude(=0.12)`, `imp[(x,y)] += 1`; routed into `grid.integrate` | source read; `b51_sender` §"impulse_magnitude": 0.12 | HIGH |
| 12 | The deposited trace **persists** for the episode (time survival OK) | `java_faithful_substrate.py` · `_memory_decay_rate` L357–359, `memoryDecayRate=0.0002` | decay ≈ 0.0002/epoch (further reduced by depth retention) ⇒ half-life ≈ 3.5e3 epochs ≫ 800-step horizon | source read; §6.5 (camped trace persists, 0.18@800) | HIGH |
| 13 | But at a **mobile** cell the trace is ≈1e-5 (magnitude problem, not survival) | `RESUMPTION_FINDINGS_REPORT.md` §6.5, Part 4/6 | `move_harvest_alt` peak 0.0013, `resource_greedy` 8.45e-6; camp 0.1826 | report tables | HIGH |
| 14 | `A_with` vs `A_without` removes the sender's **complete** footprint | `b51_eval._condition_env` L188–193 (`suppress=(sender,)` for sender_mode "withheld"); `ma_env.step` L219, L243–244 | `suppress_agents=(sender,)` skips the sender's impulse **and** its `ext`/`imp` routing ⇒ no sender trace and no downstream resource coupling from it | source read; `b51_eval` docstring "ATTRIBUTION (Rev 2)" | HIGH |
| 15 | M-specific attribution is `A_m_ablation` (observation-only), NOT `A_without` | `b51_common.CONFIRMATORY_CONTRASTS` L109–113; `b51_eval` docstring | `A_with` vs `A_m_ablation` zeroes observed M only (substrate/reward untouched); `A_with` vs `A_without` removes total footprint | source read | HIGH |
| 16 | Spatial-M attribution is `C_scramble` (obs permutation), vs B5's coupling-only shuffle | `b51_obs_adapter.B51DirectMEnv._scrambled_M_field` L113–130; `b51_eval.EVAL_RUNS` (`C_scramble`, `C_coupling_shuffle`) | `_scrambled_M_field` permutes the M field with a fixed `RandomState(scramble_seed)` permutation; multiset preserved, structure destroyed; applied **only** in `_block_on` (observation) | source read | HIGH |
| 17 | A "sender residual M" channel exists to separate sender-created from natural M | `ma_env.MATwoAgentEnv.sender_residual_m` L309–317 (`shadow_sender`) | maintains a shadow grid receiving only sender impulses; returns `shared_M − shadow_M` | source read | HIGH |
| 18 | R2 (productive harvest) **excludes** recovery; recovery reported separately | `b51_eval._eval_rollout` L164–168, L177 | accumulates `rh += r["harvest"]`, `rec += r["recovery"]`, `tot += r["total"]` as separate fields; `r_harvest` is the R2 endpoint | source read | HIGH |
| 19 | Episode restore is deterministic and seed-matched | `ma_runner.restore_episode_two` L127–138 | re-seeds torch `ACTION_BASE + 10_000·seed + ep_key`; places sender at target, receiver at start | source read | HIGH |
| 20 | Registered seeds & pairing | `b51_common` L73–75, `train_seed_for` L195–198 | EVAL `{1100..1105}` ↔ TRAIN `{700..705}`; 9-cell OPPORTUNITY lattice `{8,16,24}²` | source read | HIGH |
| 21 | B5.1 outcome already negative on the M channel | `diagnostics/MULTI_AGENT_B5_1_RESULTS.md` | C1 (`M_specific_productive`) p=0.59375 ⇒ hierarchy stops at C1; receiver harvest ~72.5–72.9 across M-present/removed/scrambled | artifact read | HIGH |
| 22 | W2 channel is live but amount-driven, not spatial | `RESUMPTION_FINDINGS_REPORT.md` Part 10 (intact−ablation +10.51, 16/16) & Part 11 (intact−permute −3.04, 0/8) | coupling is causal but `g` is concave ⇒ scrambling/permuting lowers the amount of `g` | report tables | HIGH |

---

## C. The seven mandatory source determinations

**#1 Exact per-step reward components.** See §A. `r ∈ {survival 0.01, harvest ≤0.1, degradation ≤0, recovery gated→0}`.
LIVE SOURCE. HIGH.

**#2 Is the M-dependent recovery gate reachable?** **Conditional.** `eligible = (A<0.01 ∧ M>0.1)`.
- For **mobile / trace-following** policies: **closed** (M ≈ 1e-5 ≪ 0.1). Across
  random/scripted_harvest/scripted_m_rest/ppo_full the eligible count is **0** and recovery share is
  **0.000%** (`RESUMPTION_FINDINGS_REPORT.md` §6.1) — but that run used the single-agent impulse 0.037 / 500 steps.
- For a **near-stationary camper** (uninterrupted single-cell activation, no gap ≥ 5 epochs):
  **can open** (M = 0.1235@400, 0.2808@800; Part 6 §7.1).
**Verdict: closed for trace-following; reachability in the two-agent production config (impulse 0.12 /
800 steps) is NOT VERIFIED and must be measured directly.** MEDIUM (mobile-closed = HIGH;
camping-open = HIGH; two-agent-config = UNRESOLVED).

**#3 Does M affect resource capacity/regeneration/harvest indirectly?** **Yes — capacity and
regeneration** (W2). `g=M/(M+M_ref)`; `cap=initial·(1+κ_cap·g)`; `regen=regen_rate·inh·(1+κ_regen·g)`.
It does **not** enter the harvest *yield* equation directly (yield = `min(harvest_yield, resource_here)`),
so any M→productivity effect is via **future resource availability**, not M→yield. **CONFIRMED (indirect
channel live).** HIGH.

**#4 Do A,M,D,B,S affect resource availability or observations?** All five are **observed**
(`b[0..4]`). Resource availability: `A` and `D` inhibit regen via `inh=1/(1+A+D)`; `M` boosts
cap/regen via W2; `B` (baseline) and `S` (structuralResistance) act through substrate
transport/formation (`_transport_modifier`, `_memory_formation`) but **not** directly on the
resource equation. **CONFIRMED.** MEDIUM-HIGH for S's exact downstream reach.

**#5 Does the sender's trace survive long enough to be encountered?** **Time: yes.** `memoryDecayRate=0.0002`
⇒ half-life ≈3.5e3 epochs ≫ 800-step horizon; a camped trace persists (0.18@800). **Magnitude: the
problem** — a mobile sender's trace is ≈1e-5, below the recovery gate and near the observation floor.
The sender in B5.1 harvests a **fixed target** `(16,16)` and the receiver starts at `(16,20)` (4 cells
away, ~4 steps) ⇒ spatially encounterable. **CONFIRMED: survives; magnitude is the binding issue.** HIGH.

**#6 Do existing controls remove the sender's complete footprint or only selected effects?**
- `A_without` (sender `suppress_agents`): removes the sender's **complete** environmental footprint
  (impulse AND its downstream resource-capacity effect) — a **total-footprint** control, NOT a pure
  M ablation (documented in `b51_eval` "ATTRIBUTION (Rev 2)").
- `A_m_ablation`: observation-only; **M hidden, substrate/reward unchanged** — the M-specific
  *observation* control.
- `C_scramble`: observation-only; M field permuted (multiset preserved) — the spatial-M control.
- `sender_residual_m()`: shared M minus sender-only shadow M — separates sender from natural M.
**CONFIRMED: the two families are distinct and must not be conflated.** HIGH.

**#7 Is recovery reward in R2 or separate?** **Separate.** `b51_eval._eval_rollout` accumulates
`r_harvest` (R2), `r_recovery`, `r_total` as distinct fields. R2 = `r_harvest`. **CONFIRMED.** HIGH.

---

## D. Available re-usable production implementations (for the diagnostic wrapper)

| need | production API | file |
|---|---|---|
| two-agent env | `ma_env.make_ma_env(arm, seed, …)`; `b51_obs_adapter.make_b51_env(kind, seed, …)` | `ma_env.py`, `b51_obs_adapter.py` |
| observation layout / M channel | `b51_obs_adapter.obs_M_channel`, `obs_layout` | `b51_obs_adapter.py` |
| deterministic episode restore | `ma_runner.restore_episode_two(env, snap, positions, seed, ep_key)` | `ma_runner.py` |
| frozen snapshot | `stage2b_b_ppo.build_snapshot`, `_env_state_hash`, `_resource_hash` | `stage2b_b_ppo.py` |
| scripted sender | `ma_sender.ScriptedSender(target)`; `b51_sender.eval_target` | `ma_sender.py`, `b51_sender.py` |
| R2/recovery accounting | `b51_eval._eval_rollout` (fields `r_harvest`, `r_recovery`) | `b51_eval.py` |
| simulation-based alignment / labels | `stage3_sim`, `OPERATIONNEXT` logs | `OPERATIONNEXT` |
| W2 coupling field | `phase8_stage3_env.Stage3Env.coupling_M_field`, `g_saturating` | `phase8_stage3_env.py` |

---

## E. Provenance (SHA-256, read-only; frozen at audit time)

```
334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5  multi_agent/ma_env.py
cc5971c6ce03d16f9bd8238fb9b4283e83f627e51fc26cbbba509b63e33da667  multi_agent/ma_sender.py
8ba8b53ed9bd068a8eb8e37600852639df43d41a3209c5f87894e435f1ea8223  multi_agent/ma_runner.py
129f9bcf79f758389f29f4e783ca6be8eb3ba2b7c76b63a6c125e64233ba1216  multi_agent/b5_1_direct_m/b51_common.py
14dbdfdf037230e612df4e9d2091f3cda8fc6e2a71e653d355a0c734eed37234  multi_agent/b5_1_direct_m/b51_obs_adapter.py
ab21c5bb10ff26161b2abec1cea90fa654de2dac0314bc2d84b823d17574ff0c  multi_agent/b5_1_direct_m/b51_sender.py
439dd022436d2dad1f3ef981b4e26f0dbb2e75d508b0c75f8c1cb7c76cc501d3  multi_agent/b5_1_direct_m/b51_eval.py
e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377  UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py
52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5  UTD_STAGE_C_CALIBRATION/scripts/java_faithful_substrate.py
6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7  scripts/phase8_stage3_env.py
6b30c338ba7e59d746f8029509be53de19e7862253c8eb5a7107a92713f53c72  scripts/phase5_env.py
50e3cb735504a873626f1037f2f2651d19f7ada5586958cee8f86e31291dd0da  diagnostics/stage2b_b_ppo.py
```

## F. Unresolved ambiguities / blockers

1. **"10,000×" scale.** Resolved as a cross-scale artifact (§0). No blocker; the diagnostic must
   be designed around the **indirect W2** channel, not the direct (dead) reward term.
2. **Gate reachability in the two-agent production config — UNRESOLVED (open).** The single-agent
   evidence (M ≈ 0.083 < 0.1 @500 steps, impulse 0.037) cannot be assumed to transfer to the
   two-agent config (impulse 0.12, 800 steps), where a camper can exceed 0.1. **Not a design
   blocker**, but Stage 3 must **measure `recovery_eligible` directly** rather than assume.
3. **Arm C/D (oracle) expected-yield viability.** Whether the full-information oracle can obtain a
   *productive* (harvest-YIELD, not total-reward) advantage is exactly the untested question — no
   source resolves it; it is the diagnostic's job.
4. **`A2`/alternative-impulse DRAFT negative.** The report shows the realistic forager forms no
   trace under any alternative interaction model — consistent with §0, not a blocker.

## G. Stage-0 conclusion

All required facts are established from source. **The reward economics are as the user states for a
*mobile / trace-following* agent: the direct M-reward is exactly 0 (gate closed), so no learning
algorithm can be incentivised to follow the trace by the direct reward — and no observation
ablation can change that. The "10,000×" figure is a cross-scale artifact, and the gate *is* openable
by a camper (though camping ≠ trace-following) — so two-agent gate reachability is to be measured,
not assumed. The only potentially exploitable channel is the indirect W2 M→resource-capacity
coupling.** No production file was changed. Stage 1 (protocol registration) may now proceed.
