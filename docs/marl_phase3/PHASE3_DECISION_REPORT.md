# Phase 3 Decision Report

**Task:** Phase 2 diagnostic audit and headless multi-agent validation preparation.  
**Result status:** Diagnostic/design task complete; **no Phase 3 implementation code created**;
**not ready for live Minecraft validation**.

## 1. Executive decision

1. Phase 2's implementation, Java parity, artifact provenance, and headless Java causal
   integration succeeded, but its central scientific claim is not established: B (full UTD)
   did not outperform A (combat-only) or C (masked substrate) on held-out headless combat
   reward/kill.
2. Phase 2's underperformance is traceable to **confirmed defects/failure modes**—notably
   greedy FIRE-without-LOS collapse (B seeds 2002/2005), stochastic-vs-greedy training metric
   mismatch, synthetic exposure saturation (57.5–58.9% of steps at exposure=1), redundant
   observations with no independent causal pathway for memory/depth/baseline/structural
   resistance/presence/positions, and selected-policy retreat/withheld-fire pathology—plus
   experimental-design limitations and a genuine negative result for the specific Phase 2
   protocol. The evidence does not show that UTD information is intrinsically harmful or
   unable to help in a valid environment.
3. The current Phase 2 headless environment is **inadequate for the intended Phase 3
   questions**. It can test input sensitivity to current substrate features and immediate
   synthetic exposure-modulated combat, but it cannot test cross-agent transfer, environmental
   history/retention, multi-agent coordination, or consequential utility of shared information
   because none of those mechanisms exist.
4. Additional mechanisms are required: a Java-authoritative runtime multi-agent substrate
   loop using production paths, pre-registered non-saturated multi-channel causal substrate
   mechanics (including persistent/history signal), independent agents with shared/collective
   objectives, retention/time-gap scenarios and controls, and anti-pathology evaluation
   instrumentation. These are specified in `PHASE3_IMPLEMENTATION_PLAN.md` and
   `PHASE3_EXPERIMENT_PROTOCOL.md`.
5. Implementation should proceed only as a separately authorized, staged build of the new
   headless Phase 3 environment/harness in an additive namespace; do not retrain Phase 2 or
   overwrite its frozen model first. The current task intentionally made **no code changes**
   beyond new Phase 3 documentation.
6. **Live Minecraft validation is not ready.** Current evidence provides no demonstrated
   headless performance benefit or valid multi-agent benefit, and the selected Phase 2 policy
   has confirmed greedy behavioral pathologies. Any live testing now would be exploratory
   and is not justified as confirmatory validation. Live-game claims require a separate
   authorized live protocol and remain **`REQUIRES LIVE VALIDATION`**.

## 2. Evidence classification summary

Classifications are used strictly: `IMPLEMENTED` = code/artifact exists; `TESTED` = tests
actually executed and passed; `HEADLESS-VALIDATED` = verified in headless Java/Python
pipeline/experiment; `EMPIRICALLY SUPPORTED` = supported by data against controls/stated
criteria; `NOT ESTABLISHED` = insufficient/untested/invalid evidence; `REQUIRES LIVE
VALIDATION` = Minecraft/live behavior/transfer.

| Claim / finding | Classification | Evidence / qualification |
|---|---|---|
| Phase 1/2 contracts, Java/Python policy pipeline, frozen artifact, parity, opt-in Java integration, headless causal Java chain | **IMPLEMENTED**, **TESTED**, **HEADLESS-VALIDATED** | Phase 2 docs/artifacts; Phase 3 rerun tests: Python all 4 scripts pass (pytest 7 passed), Java Phase 2 3 suites/10 tests pass, full build 215 suites/1731 tests 0 failures/errors/skips, exit 0; hashes verified unchanged |
| B policy function reads substrate input (sensitivity) | **EMPIRICALLY SUPPORTED** (headless) | Fixed-state zero changes 45.95% actions, shuffle 28.22%; D remove/shuffle effects; C control delta exactly 0 |
| B outperforms A/C on held-out headless combat reward/kill | **NOT ESTABLISHED** (empirically contradicted in Phase 2) | B 18.060 vs A 21.194/C 19.521; B−A −3.133, CI [−6.727, 0.460], dz −1.083; scenario-paired CI [−4.797, −1.469] negative |
| Phase 2 phenotype attributable to confirmed greedy invalid-FIRE collapse / training-vs-greedy mismatch | **EMPIRICALLY SUPPORTED** (Phase 2 evidence) | B2002 last-100 stochastic 20.48 vs greedy 14.29; 171 FIRE-no-LOS/205 blocks; held-out worst episodes −92.94/−89.48; B2005 47 FIRE-no-LOS; A/C zero |
| Phase 2 synthetic exposure saturation/narrow causal pathway/feature redundancy and unused memory/depth/baseline | **EMPIRICALLY SUPPORTED** (diagnostic findings) | 57.5%/58.9% steps exposure=1; lag-1 autocorr 0.996; memory ablation 0.000 all B seeds; only activation-derived exposure enters dynamics; resource all zero; 20/30 scales clamped at 50 |
| Selected B_seed2001 behavior is optimal / healthy | **NOT ESTABLISHED** (evidence negative) | Fires on 60.0% of LOS+fire-ready states vs A 92.9%/C 90.4%; retreat 59.8%; more damage taken than A selected |
| UTD information provides useful historical/environmental retention in Phase 2 env | **NOT ESTABLISHED** | Memory/field-depth/baseline nearly unused; future exposure R² increment from all substrate only +0.006 at h=5/20; no history-retention mechanism |
| Substrate interventions establish decision quality or consequential benefit | **NOT ESTABLISHED** | D_remove mixed/negative (paired −14.060, CI crosses 0), D_shuffle ≈ baseline (+0.140), D_env decoupled confounded (−48.097), C control null |
| Intrinsic UTD impossibility / UTD cannot benefit agents | **NOT ESTABLISHED** | Phase 2 curriculum/observation/deployment defects confound attribution; no valid test of UTD history/shared-agent utility |
| Current headless environment adequate for Phase 3 A–D benefits (single-agent, cross-agent, history/retention, coordination, shared utility) | **NOT ESTABLISHED / inadequate** | Gap analysis: only single-agent immediate substrate sensitivity and limited synthetic combat testable; no runtime agent→substrate→agent loop, no history/retention, no multi-agent/collective task |
| Phase 3 Experiments A–D protocol and implementation plan | **IMPLEMENTED** as documentation/design only | `PHASE3_EXPERIMENT_PROTOCOL.md`, `PHASE3_IMPLEMENTATION_PLAN.md`; no Phase 3 environment/code/training exists yet |
| Phase 3 headless multi-agent benefit (Experiments A–D outcomes) | **NOT ESTABLISHED** | Not executed; protocol/plan only |
| Live Minecraft combat/collective benefit, transfer, safety/readiness | **NOT ESTABLISHED** for absence of live evidence; **REQUIRES LIVE VALIDATION** for any positive/negative live claim | No Minecraft launch/live testing; headless results cannot establish live behavior |

## 3. Answers to required decision questions

### 3.1 What has been established?

- **Established/implemented/tested:** Phase 1/2 contracts, Java-authoritative trace path,
  deterministic NumPy policy artifacts, Java parity, opt-in Java controller integration, and
  a headless Java causal integration chain exist and pass existing tests (recorded actual
  commands/exits/counts in `PHASE3_STATE_AUDIT.md`).
- **Established empirically (headless):** Phase 2 B policies are sensitive to substrate input;
  Phase 2 B did not outperform A/C on held-out combat; B seeds 2002/2005 exhibit catastrophic
  greedy FIRE-without-LOS loops; the stochastic training metric hides deterministic collapse;
  synthetic trace exposure is saturated/slow; substrate features are redundant and memory/
  depth/baseline are nearly unused; only activation-derived exposure has an environmental
  causal pathway; selected B has a retreat/withheld-fire pathology.
- **Established as diagnosis:** Phase 2's negative result cannot be interpreted as a clean
  test of UTD value because of the confirmed mechanism/observation/training-evaluation
  defects above.
- **Established as design:** Phase 3 Experiments A–D protocol and a concrete staged
  Java-authoritative implementation plan are defined with matched controls, seeds, held-out
  separation, practical thresholds, CIs/effect sizes, and explicit falsification rules.

### 3.2 What remains unproven?

- Whether informative UTD substrate features (especially persistent/history/shared-agent
  information) can improve single-agent decisions in a valid causal headless environment.
- Whether Agent A can convey consequential information to independent Agent B through the
  production Java substrate without direct messaging, and improve a collective objective.
- Whether environmental history persists usefully across retention intervals and whether
  longer retention helps or hurts.
- Whether multiple independent agents achieve genuine UTD-mediated coordination rather than
  coincidental responses to shared external state.
- Whether Phase 2 B underperformance is solely due to defects/curriculum/optimization or also
  reflects an intrinsic limitation of UTD conditioning; and whether a corrected Phase 3
  policy can outperform controls.
- Any Minecraft live gameplay/transfer/collective benefit or live safety readiness.
- All Phase 3 experimental outcomes (no Phase 3 environment or training has been built/run).

### 3.3 Is the existing headless environment adequate?

**No for the intended UTD collective-benefit claims.** It is adequate only as a limited
diagnostic testbed for current-feature input sensitivity, immediate synthetic
exposure-modulated single-agent combat, Java/Python contract parity, and headless Java
integration plumbing. It lacks runtime multi-agent shared-substrate dynamics, causal
history/retention, independent agents, collective objectives, coordination controls, and
non-degenerate causal pathways for most substrate channels; its synthetic exposure coupling
saturates and cannot substantiate the central Phase 3 research question. Full mapping is in
`HEADLESS_VALIDATION_GAP_ANALYSIS.md`.

### 3.4 Should implementation proceed?

- **Yes, in a gated, separately authorized next stage—but only the new Phase 3 headless
  harness/environment plan, not speculative retuning of Phase 2 and not live testing.**
- Preserve all Phase 1/2 files, models, checkpoints, traces, docs, and production substrate
  unchanged. Build the additive Java-authoritative Phase 3 harness, versioned contracts,
  calibrated causal task mechanics, multi-agent/retention mechanisms, tests, frozen protocol,
  then run Experiments A–D as specified.
- Do not begin by retraining Phase 2 or overwriting its frozen model; do not modify UTD
  equations/coefficients/integration/state semantics or production substrate implementation.
- If analysis of the planned experiments supports a benefit, revisit live readiness with a
  separate protocol; if negative, report it honestly as a valid headless result (with protocol
  limitations) rather than tuning until positive.

### 3.5 Live Minecraft readiness recommendation

**Recommendation: NOT READY for live Minecraft validation.**  
Reasons: (1) no demonstrated headless combat benefit from UTD conditioning; (2) confirmed
greedy invalid-action/LOS collapse and behavioral pathologies in Phase 2 policies; (3) current
headless environment cannot yet test the intended multi-agent/history/shared-information
benefits; (4) headless evidence is not live Minecraft evidence; and (5) live execution,
world/entity testing, and math/production substrate changes are outside this task's
authorization. Live claims remain **`REQUIRES LIVE VALIDATION`**. Any future live testing
requires a separately approved protocol, explicit authorization, baseline/provenance
preservation, and safety/fail-closed criteria.

## 4. Actual changes and test evidence in this task

- **Implemented:** only the six required Phase 3 documentation files under `docs/marl_phase3/`:
  `PHASE3_STATE_AUDIT.md`, `PHASE2_FAILURE_DIAGNOSIS.md`, `HEADLESS_VALIDATION_GAP_ANALYSIS.md`,
  `PHASE3_EXPERIMENT_PROTOCOL.md`, `PHASE3_IMPLEMENTATION_PLAN.md`, `PHASE3_DECISION_REPORT.md`.
- **Not implemented:** no Phase 3 Java/Python code, environment, configs, traces, training,
  checkpoints, or artifacts; no Phase 2 retraining or overwrites; no production substrate or
  Phase 1/2 code changes; no Minecraft launch/live testing; no commit/push/merge/reset/publish.
- **Tests actually executed:** recorded with exact commands, exits, counts, failures/skips,
  and hashes in `PHASE3_STATE_AUDIT.md`. Summary: Python pytest 7 passed (exit 0); all four
  Phase 2 Python test scripts exit 0 with expected PASS outputs; Java Phase 2 targeted tests
  exit 0 (3 suites, 10 tests, 0 failures/errors/skips); full offline Gradle build exit 0
  (215 suites, 1731 tests, 0 failures/errors/skips). Frozen artifacts and historical hashes
  verified unchanged.

## 5. Reproducibility note for diagnostic statistics

All Phase 2 diagnostic statistics in `PHASE2_FAILURE_DIAGNOSIS.md` were independently
recomputed from the frozen files under `simulation_lab/marl_phase2/` using the exact
definitions in `phase2_core.py`/`combat_env.py`/`evaluate_phase2.py` (feature correlation on
present chunk-samples, fixed-state feature ablations on deterministic held-out B rollouts,
greedy replay on the recorded last-100 training episode seeds, OLS future-exposure
prediction on held-out traces, and action/blocked distributions from per-seed eval files).
No raw data were altered or imputed; missing/unsupported `resource_norm` is reported as the
documented all-zero sentinel, not treated as a learned signal.
