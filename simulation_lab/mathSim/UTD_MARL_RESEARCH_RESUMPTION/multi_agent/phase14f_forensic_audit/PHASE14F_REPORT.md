# Phase 14F — Forensic Audit of Autonomous Discovery Failure

Generated: 2026-12-14T12:58:00Z (read-only audit of the completed Phase 14 campaign)

Scope: determine, from existing code, logs, checkpoints, summaries and production substrate sources only, why Phase 14 PPO learned substrate-dependent behaviour but did not discover UTD self-conditioning. No production or Phase 14 file was modified, no training was launched, no report of Phase 14 was regenerated. All numbers below are labelled **[observed]** (read from recorded artifacts), **[reproduced]** (recomputed from recorded artifacts/checkpoints in read-only scripts), or **[deduced]** (arithmetic from audited equations).

---

## 1. Evidence inventory and integrity

- Campaign command (manifest): `--stage all --updates 40 --updates-multi 20 --episodes-per-update 1 --seed 0`; log ends `EXIT=0` **[observed]**.
- PHASE14_MANIFEST.json source hashes recomputed and matched for all six Phase 14 sources **[observed]**; report/summary/log/checkpoint hashes recorded in PHASE14F_MANIFEST.json **[reproduced]**.
- Checkpoint sets: `14a` (2 updates), `14b_full`, `14b_resource` (40 updates each), `14d/agent{0,1}` (20 updates each), each with `update_001.pt` and `update_final.pt`; checkpoints contain actor/critic/optimizer state and configs but no rollout buffers **[observed]**.
- Production modules read (not executed for training): `sce_env.py` (reward + gate), `accelerated_substrate.py` (bound AccelGrid, sha256 prefix 3a6033ec), `java_faithful_substrate.py` (parameter defaults), `b51_obs_adapter.py` (observation layout), `ppo_architecture_repaired.py` (PPO/GAE), Phase 12D harness and `p12_common.py` constants **[observed]**.
- Missing evidence: per-step learned-rollout observation vectors are not persisted (summary stores aggregates, action indices and positions), so REST-probability conditioning was measured on layout-faithful probe observations reconstructed from the audited observation layout (method and validation in §4) **[reproduced]**. No pheromone-arm checkpoint was saved (evaluation and histories only) **[observed]**.

## 2. Activation and recovery mechanism (audit item 3)

Production reward per agent per step **[observed source]**: `r = 0.01 + 1.0*yield − 0.5*max(0, ΔDepth) + 0.3*M if (A < 0.01 and M > 0.1) else 0`, evaluated after substrate integration at the agent's current cell.

Substrate arithmetic **[deduced from audited equations]**:

- Harvest deposits impulse 0.12 per step; equilibrium activation under continuous harvest ≈ 0.4 (quadratic dissipation `0.04A² + (0.015 + 0.025·M/(1+M) + 0.020·D/(1+D))A`).
- With harvesting stopped, activation decays at ≈ 0.015–0.03 per step, so falling from ≈ 0.4 to below 0.01 takes ≈ 74–122 steps. Scripted dwell traces recorded 76, 82, 84, 83 consecutive rests before the first recovery for prior-harvest lengths 100, 200, 300, 500 **[observed]** — inside the deduced band.
- The interval is trajectory-dependent (it grew with prior harvest length because larger M raises the dissipation susceptibility term); the invariant property is that eligibility is decay-limited at a scale of tens of steps, never immediate **[deduced + observed]**.
- Payout begins at the eligibility step itself (no second delay) and then recurs **every** subsequent step at `0.3*M` **[observed source]**; resuming harvest re-closes the gate within about one step **[deduced]**.
- Memory formation needs sustained activation (timer qualifies after 40 steps above A ≥ 0.012, ramp 20 steps); during rest, activation drops below that threshold within a few steps, so M is effectively frozen and persists far beyond the horizon (decay-rate scale ~2e-4) **[deduced]**.
- Distinct thresholds, not one number **[observed + deduced]**: physical gate A < 0.01; earliest observed eligibility 76 rests; first payout = eligibility step; **profitability is separate** — resting beats harvesting only while `0.3*M > 0.1` (M > 1/3), so the profitable programme requires ≳250 prior harvest steps on one cell before the dwell (dwell-200 total 77.40 < local-harvest 88.00; dwell-300 total 107.40 > 88.00) **[observed]**. The Phase 14 report's phrase "83 steps before the first recovery reward" is eligibility latency, not the minimum profitable dwell; the profitable dwell is eligibility latency **plus** the prior-harvest accumulation requirement **[audit correction]**.

Verdict A — the gate functions exactly as the production equations specify. It is not defective; it imposes a structural reward-timing property: the recovery reward for rest behaviour arrives no earlier than ~76 steps after the behaviour begins, and only after a long accumulation phase.

## 3. Recorded behavioural evidence (audit items 4–6)

**[observed]** across every recorded learned rollout (14B intact and resource-only evaluations, all 14C ablation views, all 14E held-out/low-resource/shifted-start/first-vs-final evaluations, and all three 14D causal-test rollouts): `rest_steps = 0`, `eligible_steps = 0`, `recovery = 0.0`. Training histories: `mean_recovery = 0.0` in all 40 UTD updates, all 2×20 two-agent updates, and both 14A smoke updates. The recovery reward never once entered the experience stream **[observed]**.

Training dynamics **[observed]**: UTD arm entropy 1.734 → 1.368 against the uniform maximum 1.792 (no collapse), |approx_kl| typically ≤ 0.02, actor weight deltas 0.012–0.056 per update, critic loss 8.0 → 0.95, returns 21.9 → 46.2. The resource-only arm reached the scripted optimum (training return 62.28; evaluation total 87.995 = 800/800 harvest steps). PPO optimisation was healthy and did learn substrate-*observation*-dependent behaviour: intact total 59.31 vs zeroed-substrate total 8.00 (all 800 steps movement under zeroed observation), permuted-M total 32.61 **[observed]**.

## 4. Checkpoint policy forensics (primary diagnostic)

Method **[reproduced]**: actor and critic networks were rebuilt in isolation from each checkpoint's state dicts and evaluated on 35 layout-faithful probe observations spanning harvest states, dwell states with activation swept 0.3 → 0.005, gate-eligible states (A = 0.004, M ∈ {0.1, 0.3, 0.6}), neighbour-with-memory states, and substrate-zeroed states. The probe method is validated by the recorded evaluation action histograms: the resource-arm actor argmaxes HARVEST on 35/35 probes and its recorded eval harvests 800/800 steps; the full-observation final actor argmaxes movement actions on substrate-zeroed probes and its recorded zeroed eval moves 800/800 steps; the 14D agent-1 actor is harvest-dominant and its recorded eval is the 87.995 harvest optimum.

Findings:

| Checkpoint | mean p(REST) | max p(REST) | eligible-state p(REST) | entropy over probes |
|---|---|---|---|---|
| 14b_full after update 1 | 0.290 | 0.310 | 0.290–0.302 | 1.567 |
| 14b_full final | 0.0107 | 0.0517 | 0.008–0.010 | 1.296 |
| 14b_resource final | 0.089 | 0.108 | 0.081–0.093 | 1.393 |
| 14d agent0 final | 0.0157 | 0.0658 | 0.012–0.014 | 0.423 (collapsed) |
| 14d agent1 final | 0.109 | 0.168 | 0.096–0.110 | 1.190 |

- p(REST) is flat in activation across 0.3 → 0.005 at every checkpoint and rises only mildly in memory: no trained policy state differentiates a near-eligible rest state from an unproductive one **[reproduced]** — expected, since no recovery event ever supplied gradient toward such differentiation.
- p(REST) fell from ≈ 0.22–0.31 after the first update to ≈ 0.01–0.11 at final on identical probe states, including gate-eligible states: PPO actively suppressed REST over training (rest yields 0.01 survival versus the harvest alternative ≈ 0.11 per step, so Monte-Carlo advantages penalise rest sequences monotonically until a recovery event is sampled — which never happened) **[reproduced + deduced]**.
- Sustained-REST reachability, reported as an optimistic bound `max p(REST)^76` rather than `mean^n` **[reproduced]**: update-1 policy 2.2e-39; final UTD policy 1.7e-98; 14D agent1 final 1.5e-59. Even a perfectly uniform policy gives ≈ 1.1e-59, and the expected longest REST run inside the whole 32,000-transition campaign at p ≈ 0.25 is ≈ 7 steps. The required 76–84-step run was unreachable by chance at every point in training.
- Policy change was real and meaningful: 14b_full u1→final actor max|ΔW| 0.127, probe argmax agreement 20/35; 14D agents diverged strongly from each other (argmax agreement 2/35, actor max|ΔW| 0.836) **[reproduced]**.

Verdict B — exploration failure, verified at both sampling and probability levels: the required behaviour was never sampled, and the policy's conditional REST probability never made the sequence reachable.

## 5. Temporal credit assignment (audit item 5)

**[observed/reproduced]** γ = 0.995 and λ = 1.0 were selected from real Phase 12D schedule traces replayed through the production environment (selection rule recorded in the summary; rejected γ = 0.99 because 0.99^500 ≈ 0.0066 breaches the 0.05 retention floor; rejected λ ∈ {0.95…0.999}). γ^500 = 0.0816 ≥ floor; minimum discounted self-return advantage over local harvest = 0.911.

- GAE verification: the repaired buffer matches an independent GAE reference on a delayed reward spike and on concatenated terminal episodes; the truncation flag zeroes the bootstrap (a quirk), and Phase 14 sidesteps it by buffering whole 800-step episodes with done only on the final step **[observed]**. With λ = 1 the advantage is Monte-Carlo, so the credit horizon is independent of the critic **[deduced]**.
- A hypothetical recovery reward at delay ≈ 80 steps would retain γ^80 ≈ 0.67 of its value in the initiating action's advantage **[deduced]**: credit propagation is adequate.
- Critic diagnostics: capacity probe on the scripted trace reached MSE 41.9 from 695.4 but did not beat the constant-return baseline (53.2; correlation 0.504) **[observed]**; checkpoint critic values separate harvest/dwell/eligible probe classes by less than one value unit **[reproduced]**. The critic is a weak baseline, but with λ = 1 this degrades variance, not the horizon; it cannot be the reason recovery credit failed, because no recovery reward ever existed to credit.

Verdict C/D — credit assignment is mathematically sound and adequate for the delay in question; it is unexercised, not broken. The critic is weak (baseline-only role); its residual effect on advantage noise is a secondary, unresolved factor, not a demonstrated bottleneck.

## 6. Observation and architecture (audit item 7)

**[observed layout]** the 32-D observation is five blocks (self + von-Neumann neighbours) of `[A, M, D, B, S, res_norm]` plus position indices; own-cell activation and memory are visible at every step.

- For the dwell strategy the observation is sufficient: during an on-cell rest the decaying activation is itself a progress signal, and M is visible, so a feed-forward policy conditioned on (A, M, resource) can represent "continue resting while A falls and M remains high" **[deduced]**. Recurrence is not required for this behaviour class.
- For a leave-and-return strategy the observation is weaker: deposit cells outside the one-cell radius are invisible and there is no deposit-map or recurrent memory, so returning depends on position indices and re-encounter **[deduced]**.
- The trained policy nonetheless uses substrate observation strongly (intact 59.31 vs zeroed 8.00 vs permuted-M 32.61) **[observed]** — substrate-dependence and self-conditioning are distinct, and only the former was demonstrated.

Verdict E — the observation and feed-forward architecture are sufficient for the resting-dwell discovery in principle; their demonstrated limitation is for return strategies, which were never sampled, so that limitation is untested. The primary failure is not representation.

## 7. Pheromone comparison (audit item 8)

Matched elements **[observed source]**: grid, movement/collision rules, harvest yield, deposit quantum 0.12, reward coefficients, observation width, action space, PPO trainer/architecture/budget, γ/λ/seed. Unmatched differences: recovery gate `P > 0.1` with no activation-decay wait; no degradation reward term; constant uninhibited regeneration; pheromone persistence ~20 steps (evaporation 0.05) versus long-lived M; substrate observation channels structurally zero apart from the pheromone slot.

Recorded contrast **[observed]**: pheromone total 142.03 with recovery 54.02; UTD total 59.31 with recovery 0.00; pheromone training `mean_recovery > 0` from update 1 (5.09) under the same near-uniform initial entropy, while UTD recovery stayed 0 across all 40 updates. The pheromone evaluation shows `eligible_steps = 800`, `rest_steps = 0`, `harvest_steps = 800`, and its zeroed-observation control scores exactly the intact total (142.03): its recovery accrues concurrently with harvesting and is not conditioned on the memory observation.

Verdict G — the total-score gap (−82.72) is **consistent with** the activation-gate explanation but is not causally isolated to it (reward-structure, regeneration, persistence and observation-content confounds remain). The clean, isolated forensic finding is reward-timing discoverability: with the gate removed, the recovery reward entered the experience stream within the first stochastic episode under an identical trainer; with the gate present, it never entered in 32,000 transitions. The Phase 14 report's own framing ("discoverability contrast, not a pure efficiency ranking") is accurate and is preserved.

## 8. Multi-agent results (audit item 9)

**[observed]** Neither 14D agent produced recovery in any update or evaluation. The agents diverged (argmax agreement 2/35 on probes; actor max|ΔW| 0.836); agent 1 converged to the harvest-every-step optimum (evaluation total 87.995, identical to the scripted local-harvest baseline); agent 0's entropy collapsed to 0.423 — the only entropy collapse anywhere in Phase 14. The partner causal test executed correctly (action-matched replay reproduced both agents' positions exactly), but both partner-gain measures are 0.0 with a zero recovery baseline, so the suppression test is uninformative about partner exploitation rather than negative evidence about it. Phase 14 neither supports nor undermines the Phase 12D controlled-schedule mutual-viability findings, which answer a different question (prescribed schedules versus autonomous discovery).

Verdict H — partner-dependent substrate exploitation was not discovered; the causal test was structurally sound but had nothing to detect.

## 9. Failure-chain reconstruction (audit item 10)

`exploration → REST sequence → activation decay → eligibility → payout → critic attribution → PPO update`

| Link | Classification | Evidence |
|---|---|---|
| Policy can assign REST probability | verified functioning | p(REST) 0.22–0.31 after update 1 on all probe states |
| 76–84-step REST sequence sampled | **verified failure (primary)** | rest_steps 0 everywhere; reachability bounds ≤ 2.2e-39 even at the most REST-friendly checkpoint; expected longest run ≈ 7 steps |
| Activation decays during rest | verified functioning | scripted dwell traces 76/82/84/83 rests to first payout, inside the deduced decay band |
| Eligibility → payout | verified functioning | payout begins at the eligibility step and recurs each step |
| Profitability of the discovered strategy | functioning but gated behind accumulation | dwell-200 total 77.40 < local 88.00; dwell-300 107.40 > 88.00 |
| Credit propagation to earlier rests | functioning but unexercised | γ^80 ≈ 0.67 retention; λ = 1 MC advantages; no recovery reward ever entered a buffer |
| Critic recovery-value representation | weak / unresolved (secondary) | capacity probe MSE 41.9 vs constant 53.2, corr 0.50; probe values differ by <1 unit across state classes |
| PPO reinforcement of rest | **verified contributor (secondary)** | p(REST) suppressed from ≈0.29 to ≈0.01 across training on identical states, including gate-eligible states |
| Observation sufficiency | functioning for dwell; limited for return | own-cell A/M visible every step; deposit cells beyond radius invisible |

Earliest failing link: sampling of the sustained REST sequence. Contributing mechanism: PPO's reward-myopic pressure monotonically down-weighted REST between updates, shrinking even the theoretical reachability over training (bound fell from 2.2e-39 to 1.7e-98). Substrate-design context: the gate additionally couples profitability to a ≳250-step prior harvest accumulation, which lengthens the exact behavioural programme a policy must stumble upon.

## 10. Final classifications (audit item 11)

| Question | Verdict | Confidence | Main uncertainty |
|---|---|---|---|
| A. Activation mechanism functioning per equations | Yes | high | none material |
| B. Sufficient exploration of sustained REST | **No — verified failure** | high | probe observations are layout-faithful reconstructions, not stored rollout vectors (validated against recorded action histograms) |
| C. Correct delayed-credit assignment | Yes (adequate, unexercised) | high | none material |
| D. Critic can represent delayed recovery value | Weak; baseline-only role under λ=1 | medium | residual advantage-noise effect unquantified |
| E. Observation/architecture sufficiency | Sufficient for dwell; limited for return strategies | medium | return-strategy limitation untested (never sampled) |
| F. PPO dynamics suppressed useful behaviour | Yes — REST suppression verified; entropy collapse only in 14D agent0 | high | whether higher entropy would have altered outcomes is untested |
| G. Pheromone advantage attributable to the gate | Consistent, **not causally isolated**; isolated finding is reward-timing discoverability | high | confounds enumerated (degradation term, regeneration, persistence, observation content) |
| H. Partner-dependent exploitation discovered | No; suppression test uninformative | high | none material |

## 11. Recommendation (audit items 12–14)

Primary decision — **Option 2: retain the production substrate and the architecture; change the exploration methodology.** The verified primary bottleneck is that the 76–84-step rest programme is unreachable under per-step independent sampling (bounds ≤ 2.2e-39 at the most favourable checkpoint, and PPO then shrank p(REST) further), while every other mechanism in the chain — credit, gate, payout, observation for dwell — functions. A justified next experiment (Phase 14G proposal, not executed here) would test temporally correlated exploration under the unchanged production environment and unchanged judges: action-persistence / sticky-action sampling or temporally extended macro-actions (e.g., k-step action repetition), a stronger or annealed entropy schedule with REST-run-length monitoring per update, and optionally a demonstration curriculum that only shortens *sampling*, not the substrate (e.g., seeded exploration episodes), with the existing three-part judge and REST-run-length histograms as pre-registered diagnostics.

Secondary, staged only if Option 2 exhausts its budget — **Option 1 (recurrence/temporal memory)** is not indicated for the dwell strategy (A and M are visible each step) but is the natural next probe for leave-and-return exploitation, whose observation limitation is real yet untested. **Option 3 (credit)** is not indicated: credit retention at the relevant delay is ≈ 0.67 and advantages are Monte-Carlo. **Option 4 (gate revision)** is not justified by this audit: the gate functions as specified, its learning cost is an exploration/timing property, and its dynamical role (separating short-lived excitation from persistent memory before recovery pays) is precisely what distinguishes UTD from a pheromone memory — the pheromone arm shows what is lost when it is removed. Any future gate study should be framed as a design trade-off analysis with the gate's persistence semantics made explicit, not as a defect repair. **Option 5** is not reached: the obstacle is quantitatively characterised and plausibly addressable at the exploration layer.

The production UTD substrate should remain unchanged at this time.

## 12. Restriction compliance

Read-only held throughout: Git state recorded before and after (HEAD 83766d17e10d08e3a78b69059d26be710ec1c279, clean tree apart from this new audit directory); no training, Minecraft launch, checkpoint write, or Phase 14 file modification; Phase 14 source/report/summary/log/checkpoint hashes verified unchanged after the audit (see PHASE14F_MANIFEST.json). Diagnostics that could not be computed from stored evidence (per-step learned-rollout observation vectors; pheromone-arm checkpoints) are recorded as unavailable with their substitutes and validation stated.
