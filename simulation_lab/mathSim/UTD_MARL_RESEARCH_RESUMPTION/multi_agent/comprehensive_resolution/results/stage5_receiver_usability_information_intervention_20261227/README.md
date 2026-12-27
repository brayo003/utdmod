# Stage 5 Receiver Usability-Information Intervention (2026-12-27)

Isolated matched experiment testing whether an explicit decision-time
target-usability bit improves receiver usable-target harvesting in the frozen
`stage5_pilot_v2` platform.

## Conditions

- `A_CURRENT`: existing pilot-v2 `UTD_RAW` 32-d observation, log preprocessing.
- `B_USABILITY_INFORMATION`: same 32-d prefix + one pre-step target-usability bit
  (`1` iff target `A < 0.01 and M > 0.1`), obs_dim 33.
- `C_SHUFFLED_USABILITY_CONTROL`: same 33-d input; extra bit is an independently
  generated, deterministic shuffled Bernoulli stream with fixed marginal
  `p=0.89375` (exactly 715 ones per 800 decisions), seeded from
  `(split, training_seed, config_id, distance)` and independent of state/action/reward.
- `D_PRIVILEGED_REFERENCE`: existing pilot-v2 `PRIVILEGED` 32-d observation and
  identity preprocessing.

Everything else is matched (frozen substrate/dynamics, sender schedule, target
generation, reward mode `target_harvest_shaped`, PPO hyperparameters, 24 training
episodes x 800 steps per seed, matched seeds `955001..955005`, deterministic
evaluation on held-out `C1v..C8v` at distance 6 for 800 steps). B/C differ in
architecture only by the documented first-linear-layer input width 32 -> 33.

## Required deliverables

| File | Content |
|---|---|
| `FINAL_REPORT.md` | Findings, verdict, nine required answers, limitations |
| `experiment_config.json` | Pre-registered design, seeds, budgets, endpoints, decision rule |
| `implementation_manifest.json` | Code/source hashes, runtime, commands, isolation statement |
| `event_accounting_validation.json` | Pre-run event accounting tests and raw cross-checks |
| `raw_results/` | Per-condition/seed training records and evaluation raw NPZ + JSON records |
| `seed_summary.json` | Per-seed metrics, explicit denominators, raw recomputation check |
| `condition_comparison.json` | Condition summaries, paired seed statistics, verdict |
| `action_probability_analysis.json` | Action probabilities/action shares at explicit state sets |
| `integrity_manifest.json` | Hashes of all deliverables/artifacts and protected evidence trees |
| `preflight_validation.json` | Pre-training intervention preflight checks |
| `c_marginal_preflight.json` | Environment-only C marginal calibration |
| `pre_run_git_state.json` | Initial Git branch/commit/status snapshot before main run |

## Reproduction

From `multi_agent/comprehensive_resolution`:

```bash
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
       MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/opencode/numba_cache
bash results/stage5_receiver_usability_information_intervention_20261227/run_preflight.sh
WORKERS=2 bash results/stage5_receiver_usability_information_intervention_20261227/run_training.sh
WORKERS=2 bash results/stage5_receiver_usability_information_intervention_20261227/run_evaluation.sh
bash results/stage5_receiver_usability_information_intervention_20261227/build_reports.sh
```

Or run the complete pipeline with `bash reproduce_experiment.sh` (worker count
defaults to 2; memory-limited host has ~1.3 GB available RAM).

## Directory layout

- `experiment_code/`: `common.py`, `accounting.py`, `usability_env.py`,
  `usability_receiver.py`, `preflight_checks.py`, `run_training.py`,
  `run_eval.py`, `aggregate.py`, `build_integrity.py`.
- `checkpoints/<condition>/seed<seed>.pt`: trained receiver checkpoints.
- `raw_results/<condition>/seed<seed>/training_episodes/*.npz`,
  `training_record.json`, `eval_episodes/*.npz`, `eval_record.json`.
- `raw_results/training_summary.json`, `raw_results/evaluation_summary.json`.
- `logs/`: training/evaluation/preflight logs.

## Scope / integrity

No existing source file, substrate equation/coefficient/threshold, reward
function, action space, training budget, historical checkpoint/raw record, prior
audit directory, Git history, branch, or commit was modified. The only tracked
modification in the worktree (`results/stage5_receiver_action_selection_audit_20261226/FEASIBILITY_REPORT.md`)
and unrelated untracked directories pre-existed this experiment. Stage 5 Gate C
remains **NOT PASSED**; this experiment is not a Gate C confirmation. See
`FINAL_REPORT.md` and `integrity_manifest.json`.
