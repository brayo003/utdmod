# B5 — Multi-Agent Substrate-Mediated Information Transfer
## Campaign Preflight Report (implementation + readiness)

**Project:** UTD / SXC-IGC
**Governing preregistration:** `MULTI_AGENT_B5_PREREGISTRATION.md`, **Rev 3.2** (+ provenance erratum PE-1)
**Evidence ledger:** `UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md`
**Machine-readable artifact:** `multi_agent/stage_b5_campaign_preflight.json`
**Date (UTC):** 2026-12-12
**Status:** Preflight **PASS** (15/15). Confirmatory campaign **NOT launched** — awaiting explicit authorization (§13).

---

## 1. Implementation summary

The registered B5 confirmatory experiment is implemented **additively** in a single new module,
`multi_agent/ma_campaign.py`. It imports every frozen source **read-only** and orchestrates:

| Capability | Where |
|---|---|
| Registered arm orchestration (A / B / C / D2 / D1; frozen R\* reference) | `make_env_for`, `_unit`, `build_plan` |
| Scripted sender + P-B receiver rollout with telemetry | `campaign_rollout` |
| Estimators `T_recv`, `D_recv_harvest`, `D_recv`, `D_coll` | `t_recv`, `d_recv_harvest`, `d_recv`, `d_coll` |
| B5a pre-outcome null calibration (`stage_b5_thresholds.json`) | `null_calibration`, `write_thresholds` |
| Registered statistics (paired sign-flip + Holm over `{G3,G4,G5}`) | `evaluate_gates`, `evidence_tier`, `_persistence` |
| Atomic per-unit persistence + resume | `run_unit`, `run_campaign`, `load_records`, `_completed_unit` |
| Bounded readiness preflight | `preflight` (+ `_pf_*` helpers) |

The module has **two modes**. `--mode preflight` (executed here) is bounded and non-registered.
`--mode campaign` **raises `SystemExit`** and cannot run until the authorization gate is lifted (§13).

The preflight exercised the two R-claims as **separate** quantities throughout:
`T_recv` (R1, behavioural reception) is never conflated with `D_recv_harvest` (R2, productive
exploitation), and `r_recovery` is never counted as harvested acquisition (§6, §9).

### Implementation-audit findings (from the mandatory repository audit)

**Reusable, validated components (reused, not duplicated):**
- `ma_env.make_ma_env` (arms A/B/C/D via `ARM_SPECS`; `suppress_agents`, `shadow_sender`, `obs_mode`).
- `ma_runner.configure_runtime`, `assign_roles`, `restore_episode_two`, `env_state_hash`, `resource_hash`.
- `ma_sender.ScriptedSender`, `deposit_probe`, `receiver_harvest_reachability`, `load_frozen_receiver`.
- `ma_receiver_train._load_trained_policy` (Rev 3.2 P-B checkpoints).
- `stagec_analysis.signflip_pvalue`, `holm`, `per_run_displacement`.
- `stagec_env.morans_i`; frozen config helpers from `stage2b_b_ppo`.

**Missing functionality that was implemented (all additive):** campaign arm orchestration; the
registered estimators; B5a null calibration; the paired sign-flip + Holm decision layer; atomic
persistence with manifest-content resume; and the bounded preflight.

**Exact receiver identities (Rev 3.2, §D5-7):** primary receiver = P-B six-action variant
(`ma_six_action_receiver_pb_v1`), checkpoints `pb_seed{500..505}.pt`; optional reference =
frozen Gate-2 five-action actor (`ACT_MAP=[REST,N,S,E,W]`, HARVEST structurally unreachable).

**Registered arms:** A (shared real substrate), B (private substrates), C (M-only scramble,
`coupling_input="shuffle"`), D2 (sender impulse withheld, `suppress_agents=(sender,)`),
D1 (sender-only shadow, diagnostic). **Registered estimators:** `T_recv`, `D_recv_harvest`, `D_recv`,
`D_coll`. **Registered thresholds:** `m_TV=0.05`, `α=0.05`, Holms family `{G3,G4,G5}`, G1 `ΔM≥1e-9`,
G2 `≥5.1489e-6`; B5a-derived `m_R=3×SD_null`.

**Prereg-vs-code discrepancies / ambiguities — flagged, not silently resolved:**
- **A1 — receiver↔eval-seed map.** Rev 3.2 fixes six eval seeds `{1000..1005}` and six P-B
  policies `{500..505}` but does not name the pairing. **Registered reading adopted:** `1000+i ↔ 500+i`
  (preserves receiver diversity across units). `train_seed_for` implements this exactly for the
  registered range and wraps modulo for preflight probes only.
- **A5 — persistence "retained" criterion.** §8 has Arm-A persistence runs at delays `{40,80,160}`
  but no matched sender-absent control at those delays. **Registered reading adopted:** "retained" =
  delayed receiver `r_harvest` still exceeds the deposit-off (`A_without`) null mean by `m_R`.

---

## 2. Files added

| Path | Nature |
|---|---|
| `multi_agent/ma_campaign.py` | NEW — the additive B5 campaign + preflight implementation |
| `multi_agent/stage_b5_campaign_preflight.json` | NEW — preflight evidence artifact (this report's machine-readable companion) |
| `multi_agent/campaign_preflight_runs/` | NEW — bounded probe outputs (short horizons; non-registered seeds) |

No other files were created.

## 3. Files modified — protected-file confirmation

**No protected file was modified.** The only tracked-file modification anywhere in the repository
(`git status`) is `diagnostics/UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md`, which was updated in the
**prior** session (Revision 10) and is outside this task. This session added only the new files in §2
and did not edit any existing source.

Explicitly **unchanged** (read-only): frozen substrate, Java-faithful substrate, accelerated Numba
backend, PPO architecture, frozen PPO harness, Gate-2 artifacts/checkpoints, the Rev 3.2 receiver
checkpoints, and all existing evidence artifacts. No substrate equation, coupling coefficient,
numerical integration, field initialisation, grid resolution, boundary condition, frozen RNG
semantics, Numba setting, `parallel=True`, threading setting, or torch numerical setting was touched.

## 4. Frozen-source integrity results

`PF1_frozen_integrity` computed the SHA-256 of every protected file and compared against the
established records — **all 7 match** (`pass=True`, `changed={}`):

| File | SHA-256 | Match |
|---|---|---|
| `faithful_marl_env.py` | `e06d3878…77377` | ✅ |
| `java_faithful_substrate.py` | `52bacdac…3a9a5` | ✅ |
| `phase8_stage3_env.py` | `6bb4f5f1…dbaca7` | ✅ |
| `accelerated_substrate.py` | `3a6033ec…aad13` | ✅ |
| `stagec_backend.py` | `39b1481d…cbe5e` | ✅ |
| `ppo_architecture.py` | `24b6b1c2…9a4b9` | ✅ |
| `stage2b_b_ppo.py` | `50e3cb73…dd0da` | ✅ |

Backend activation recorded: `accelerated`, `accel_sha256=3a6033ec…aad13`, `torch_threads=1`. The
Gate-2 checkpoint `diagnostics/stage2b_d_gate2_runs/armA_seed0/latest.ckpt.pt` =
`8760b4ff041ea0da0a5c80375575ad2a2f209723a9c92e30be7a7c75663261be` (unchanged).

## 5. Receiver checkpoint integrity

`PF2_receiver_integrity`: all **12** Rev 3.2 receiver checkpoints match their recorded SHA-256
(`pass=True`) — `pb_seed{500..505}.pt` and `ctr_seed{500..505}.pt`. `PF3_pb_receiver_load` confirms the
P-B receiver loads with `n_actions=6`, `action_map=None`, identity `ma_six_action_receiver_pb_v1`, and
checkpoint `pb_seed500.pt`. `PF15` re-runs the established `ma_b5_preflight` P1–P8 checks in-process —
**all pass**, including P8 (P-B initialisation: feature extractor identical to frozen; nav rows copied
to env-action indices; HARVEST row independently initialised; frozen checkpoint SHA unchanged).

## 6. Arm validation results

| Check | Result | Evidence |
|---|---|---|
| **HARVEST reachable (6-action)** | ✅ | `harvest_reachability`: 20/20 applied; campaign rollout `harvest_fraction=0.967`, `receiver_r_harvest=11.6`, sender 120 harvests |
| **Frozen R\* reference** | ✅ | 5 actions, `receiver_never_harvests=True` (R1 only) — reference, not equivalent |
| **Arm A — deposit + W2 active** | ✅ | deposit effect vs control `+0.2009`, localised; W2 `res_real − res_zero = +89.31` |
| **Arm B — private isolation** | ✅ | two independent grids, `shares_memory=False`, peer grid hash unchanged, owner grid written |
| **Arm C — M-only scramble** | ✅ | multiset preserved; Moran's I `0.693 → −0.0079` (null `−0.00098`) → structure destroyed |
| **Arm D2 — sender impulse withheld** | ✅ | suppressed M-hash **==** no-deposit control hash; active deposit hash **≠** control |
| **Arm D1 — shadow diagnostic** | ✅ | residual localised at sender cell `2.76e-3` vs far cell `5.4e-49` (provisional/diagnostic only) |
| **Paired-seed matching** | ✅ | identical initial-state hash across arms per direction (`3956ae7b…`) |

D1 is retained as a **diagnostic cross-check only** (not an exact nonlinear decomposition). D2 is the
clean primary and removes the sender's **full** environmental footprint (incl. downstream
resource-mediated consequences), not the substrate channel alone (D5-4).

## 7. Estimator validation

`PF10_estimators` built a small synthetic record set (2 probe seeds × 2 directions × 4 blocks) and
exercised every registered estimator end-to-end. All estimates are finite and the harvest/recovery
separation invariant holds (`pass=True`):

- `T_recv` (A_with vs A_without): OK, finite.
- `T_recv` (A_with vs C): OK, finite.
- `D_recv_harvest` (A_with − A_without, key `receiver_r_harvest`): OK, finite.
- `D_recv` (recovery proxy, key `receiver_r_recovery`): OK, finite, **reported separately**.
- `D_coll` (A_with vs B, collective recovery reward): OK, finite.
- `null_calibration`: produced SD_null values from deposit-off blocks only.

Every record carries both `receiver_r_harvest` and `receiver_r_recovery`; **recovery is never counted
as harvested acquisition**. Estimators derive their seed set from the records actually present (for
the registered campaign this is exactly the registered `SEEDS`), so a probe can never silently
substitute seeds.

## 8. Statistical-analysis validation

- **Unit of analysis** = paired `(seed, direction)`; per-seed value = mean over the two directions
  (`_paired_delta_matrix`, `d_coll`). n = 6.
- **Primary test** = one-sided upper-tail paired **sign-flip** permutation test
  (`stagec_analysis.signflip_pvalue`, full 2⁶ enumeration) with **Holm–Bonferroni** over `{G3,G4,G5}`
  at `α=0.05` (`stagec_analysis.holm`). Smallest achievable corrected p = `3·2⁻⁶ = 0.046875`.
- **Mechanism/persistence gates** G1/G2/G7 are computed but **excluded** from the Holm family.
- **B5a null calibration** (`null_calibration`/`write_thresholds`) is wired to derive `m_R = 3×SD_null`
  from **deposit-off data only** and to be written **before** any treatment rollout is inspected.
- **Evidence tiers** (§7.3): Tier 1/2/3, `NO EVIDENCE`, `INCONCLUSIVE` (`evidence_tier`).
- No threshold was changed; no contrast dropped; no seed selected; no exploratory statistic promoted
  to confirmatory. Preflight outcomes were **not** used to alter any scientific threshold.

## 9. Runtime estimate (from measured throughput)

Direct measurement on this host (Arm A, registered 800-step episodes, single thread, accelerated
backend): **≈ 91.6 policy steps/s (≈ 0.115 episodes/s)**. This is lower than the §8 B4-pilot figure
(`153.7` steps/s) recorded when the budget was derived; the estimate below uses the **measured** value.

## 10. Campaign budget and expected completion time

| Block | Composition | Episodes |
|---|---|---|
| A_with (treatment) | 6 seeds × 2 dir | 12 |
| A_without (D2 counterfactual; = null) | 6 seeds × 2 dir | 12 |
| B (private) | 6 seeds × 2 dir | 12 |
| C (M-only scramble) | 6 seeds × 2 dir | 12 |
| D1 (shadow cross-check) | 6 seeds × 1 dir | 6 |
| Persistence (G7) | delays {40,80,160} × 6 × 1 dir | 18 |
| Observability probe (secondary) | {full, m_ablation} × 6 × 1 dir | 12 |
| **Total** | | **84** |

- **Steps:** 84 × 800 = **67,200**.
- **Estimated wall time:** 67,200 ÷ 91.6 ≈ **733 s ≈ 12.2 min**, plus per-unit env/checkpoint overhead
  → **≈ 13–15 min** expected.
- This is **within the §8 engineering ceiling (~1 hour)**; the registered fallback order is therefore
  **not triggered**. If a future run did exceed the ceiling, only the registered fallback order would
  apply (drop D1 → persistence `{80,160}` → observability `{full}` → mark affected non-primary blocks
  INCONCLUSIVE); the primary family is never reduced.
- Budget is **not** silently altered. Resume skips completed units, so the campaign is interruption-safe.

## 11. All deviations

1. **Receiver↔eval-seed map (A1).** Now **frozen** as prereg §15 / Rev **3.2-C**: `1000+i ↔ 500+i`
   (documented here because Rev 3.2 did not name it). Frozen **before** any treatment episode.
2. **Persistence "retained" criterion (A5).** Now **fixed as an operational definition** (prereg §15 /
   Rev **3.2-C**): delayed receiver harvest reward > deposit-off (`A_without`) null mean + `m_R`. It is an
   operational definition, not a direct measurement of the isolated sender contribution at each delay.
3. **Preflight seed/horizon.** The bounded preflight uses a **non-registered** seed (7) and short
   horizons (120 steps); no registered treatment contrast was computed.
4. **Throughput.** Measured ≈ 91.6 steps/s vs the §8-pilot 153.7 steps/s (a runtime deviation only; the
   registered episode budget is unchanged).
5. **No registered execution deviation yet** — the campaign itself has not run. Any future deviation
   (worker count, interruption/resume) will be logged in the ledger per §10.
6. **D-B5-0…D-B5-5** (§12 of the preregistration) remain as recorded; nothing added or removed.

## 12. Remaining risks

- **R1 — Receiver heterogeneity (A1).** The exact receiver↔seed pairing is an interpretation of Rev 3.2;
  a permutation test over 6 units is sensitive to which policy sits in which seed. Mitigation: the
  pairing is fixed **before** any treatment inspection and documented above.
- **R2 — Committed-write semantics of D2.** Arm D2 withholds the sender's substrate impulse but the
  sender still depletes resource; G3 therefore tests the sender's **full environmental footprint**
  (D5-4), not the substrate channel alone. Reported explicitly, never as a pure substrate-only effect.
- **R3 — Resource-mediated only.** The primary receiver is `resource_only`; direct-M perception is
  **not** established (D5-5). B5 claims are resource-mediated only.
- **R4 — Throughput lower than the §8 pilot.** Expected runtime ≈ 13–15 min, still within the ceiling;
  low risk to the registered budget.
- **R5 — Arm C is M-only** (D5-3); results say nothing about the joint A/M/D/B/S permutation.

## 13. Exact command that would launch the registered B5 campaign

Run only under explicit authorization (§13). **Authorization granted 2026-12-12 (Rev 3.2-C); campaign launched.**

```bash
cd /home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION
python multi_agent/ma_campaign.py --mode campaign --authorized
```

(`--mode campaign` **without** `--authorized` still raises `SystemExit` and writes nothing; a separate
output directory can be selected with `--outdir multi_agent/campaign_runs`.)

---

### Scientific interpretation boundary (binding on all B5 reporting)

- Receiver learning **capability** is established under Rev 3.2 — it is **not** the B5 result.
- A receiver **action response** is not automatically **productive exploitation**.
- Productive exploitation is not automatically proof of **substrate-mediated information transfer**.
- A shared-substrate effect is not automatically proof that **M spatial organization** carries information.
- **Resource-mediated** reception is not **direct M-field observation**.
- **Scripted sender + learned receiver** is not **learned sender–receiver coordination** (that is B6).
- B5 success does **not** establish general intelligence, consciousness, or unrestricted autonomy.

**Hard stop.** Awaiting explicit authorization before executing the registered B5 campaign. B6 is out of scope.
