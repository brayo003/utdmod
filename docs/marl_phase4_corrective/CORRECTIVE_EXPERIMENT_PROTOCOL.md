# Corrective Experiment Protocol

**Protocol ID:** `utd-marl-phase4-corrective-protocol-v1`  
**Frozen config:** `simulation_lab/marl_phase4_corrective/configs/corrective_protocol_frozen.json`  
**Frozen config SHA-256:** `93b528098505c757afc01b4e5d0b07e9bd808eda57cd75650a66fb94f5094603`  
**Status:** frozen after dev/validation geometry verification and before corrective training and held-out evaluation.

## 1. Scope and preservation

This is a separate corrective headless extension for Task D and Task E. Original Phase 4
classes, protocol, checkpoints, evaluation/training outputs, analysis, provenance and reports
are untouched. Production Java UTD equations, coefficients, integration ordering and defaults
are unchanged. No Minecraft launch, live-world modification, direct messaging, private memory,
Python UTD implementation or synthetic exposure is used.

## 2. Conditions and geometry

Task D conditions: `B_SHARED`, `D_SOURCE_WRONG`, `D_RELAY_WRONG`, `D_BOTH_WRONG`,
`C_ABLATION`, `C_RELAY_CLEARED`, `C_RELAY_DELAYED`, `C_RELAY_IRRELEVANT`. Primary contrast:
`B_SHARED - D_RELAY_WRONG` (only relay contribution location differs).

Task E conditions: `B_SHARED`, `E_WRONG_MATCHED`, `E_ABLATION`, `E_CLEARED`, `E_DELAYED`,
`E_IRRELEVANT`, `E_ABSENT`, evaluated separately at d0–d3. Source `(0,0)`, receiver `(d,0)`,
mirrored sham `(2d,0)`, candidate window `x=-1..2d+1` at `z=0`. d0 is registered as a
co-located degenerate sham comparison. Primary contrast per distance:
`B_SHARED - E_WRONG_MATCHED`; secondary contrasts are the null/ablation/cleared/delayed/
irrelevant/absent controls. See `TASK_D_CONTROL_REDESIGN.md` and
`TASK_E_GEOMETRY_REDESIGN.md`.

## 3. Cohorts and anti-overfitting separation

- Geometry exploration/development cohort: base `1,800,000`, 64 scenarios (Task D/E).
- Validation cohort: base `1,900,000`, 64 scenarios (Task D/E); used only to check design and
  geometry, not for held-out selection.
- Corrective Task E training scenarios: base `1,700,000`, seeds `6101..6110`, 400 episodes
  per seed, scenario range `1,700,000 + (seed_index)*1000 + episode`.
- Corrective Task E normalization calibration: base `1,800,000` (offset `+100,000`), 32
  scenarios; probe-fit cohort base `+110,000`, 200 scenarios. Both disjoint from training,
  dev, validation and held-out, used only for normalization/probe fitting.
- New held-out cohort: base `2,000,000`. Task D: 200 scenarios (`2,000,000..2,000,199`).
  Task E: 100 scenarios (`2,000,000..2,000,099`) evaluated separately at each distance
  override 0, 1, 2, 3 (400 episodes per condition per seed; same 100 seeds paired across
  distances/conditions).
- Held-out scenarios were not inspected for geometry, sham, policy or task selection. The
  protocol was frozen before training and held-out evaluation.

## 4. Policy handling

Task D reuses frozen Phase 4 Task D B_SHARED A1/A2 checkpoints (seeds `4101..4110`, original
model schema, hashes verified against original frozen manifest). No retraining/fine-tuning in
place; no observation/action contract change.

Task E trains new corrective B_SHARED policies (10 seeds `6101..6110`, new schema
`utd-marl-phase4-corrective-model-v1`, 10-D/3-action unchanged contract, hidden 32, 400
episodes, batch 16, PPO/Actor-Critic settings identical to Phase 4: lr 0.0015, 4 epochs,
minibatch 64, clip 0.2, entropy 0.01, value 0.5, grad clip 5, immediate rewards). Final
checkpoint per seed; no early stopping/held-out selection. All control conditions are
evaluation-only under frozen policies. Existing Phase 4 Task E models are preserved and
evaluated only as a separate reuse diagnostic.

## 5. Evaluation modes and statistical protocol

- Primary: greedy evaluation across all 10 independent training seeds, 200 Task D scenarios /
  100 Task E scenarios per distance.
- Stochastic diagnostic: Task D all 10 seeds, Task E seeds `6101..6103`; reported separately.
- Primary unit: independent training seed (`n=10`), paired across conditions on identical
  scenarios. Report per-seed values, mean, median, paired difference, Cohen's dz, paired t
  95% CI, two-sided p-value, degenerate-zero-variance flag; scenario-level paired differences
  descriptive only.
- Multiplicity: primary contrast per task (Task E per distance) pre-registered; Holm–Bonferroni
  correction across secondary comparisons within each task/contrast family; all outcomes
  reported including null/negative/degenerate.
- Metrics: Task D A1 relay accuracy, A2 decision accuracy, joint success, A1/A2 individual
  reward, collective reward, relay contribution magnitude, receiver substrate signal, retrieval
  probe accuracy/balanced accuracy, action-change rate, invalid/blocked rates. Task E per
  distance: episode count, source contribution magnitude, published receiver activation and
  memory, substrate-only retrieval accuracy and balanced accuracy, receiver action accuracy,
  task success, reward, correct-vs-sham differences/CIs, seed variability.
- Retrieval probes: substrate-only ridge/logistic-like decoder fit on disjoint probe cohort
  training observations/labels and evaluated on held-out receiver substrate slices; separate
  from policy decision accuracy. Retrieval does not imply utility.
- Pre-registered MIDs: reward 0.20, success 0.10, retrieval accuracy 0.75 with balanced
  chance margin 0.20. Support requires point estimate ≥ MID, paired 95% CI lower > 0 and
  directional superiority over the matched control, plus retrieval threshold where claimed.
  Statistical significance alone is insufficient; negative results are preserved.

## 6. Required validation and provenance

Corrective Java tests, Python tests, parity fixtures, deterministic replay, policy
export/inference parity, original Phase 4 validation suite, full offline build, frozen
Phase 1/2/3/4 hash checks and corrective provenance manifest validation must pass/record exact
commands, exit codes, test counts and failures. Corrective provenance is written only to
`simulation_lab/marl_phase4_corrective/results/provenance.json`, never overwriting Phase 4
provenance.
