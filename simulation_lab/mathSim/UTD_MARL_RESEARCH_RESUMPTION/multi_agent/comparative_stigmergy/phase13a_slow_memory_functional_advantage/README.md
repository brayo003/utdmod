# Phase 13A — Slow-Memory Functional Advantage

Isolated fixed-policy experiment testing whether UTD's slow, threshold-gated memory gives a
task-functional advantage in patchy, regenerating resource foraging, compared with A1/A2
pheromone, B environmental stigmergy, no substrate D, and a cheap explicit timestamp
baseline.

## Read in this order

1. `PHASE13A_RESEARCH_PLAN.md` — pre-registered questions, design, outcomes, decision rule.
2. `PHASE13A_IMPLEMENTATION_AUDIT.md` — exactly what code/config is under test.
3. `PHASE13A_ENVIRONMENT_SPECIFICATION.md` — E1–E4, R1–R4, maps, economics.
4. `PHASE13A_POLICY_SPECIFICATION.md` — observation interface, P1–P4, timestamp baseline.
5. `PHASE13A_VALIDATION_REPORT.md` — fairness and integrity checks.
6. `PHASE13A_FIXED_POLICY_RESULTS.md` — measured results.
7. `PHASE13A_MECHANISTIC_ATTRIBUTION.md` — memory dynamics and ablations.
8. `PHASE13A_STATISTICAL_REPORT.md` — paired tests, CIs, effect sizes, sensitivity.
9. `PHASE13A_FINAL_REPORT.md` — explicit A–E conclusion and PPO gate decision.

## Reproduce

```bash
cd phase13a_slow_memory_functional_advantage

# Pre-main trace calibration (already run; fixed constants in phase13a_common.py)
python calibrate_observation.py

# Fairness/integrity checks
python run_validation.py

# Main fixed-policy experiment: 3,840 episodes
python run_fixed_policy.py --tag main

# Mechanistic trajectories
python run_fixed_policy.py --tag mechanistic \
  --backends A1,A2,B,C --envs E2_patchy,E3_dynamic \
  --regens R2_slow,R4_rapid \
  --policies P2_depletion_aware,P4_memory_revisitation \
  --seeds 13001,13002,13003,13004 --trajectory

# Ablations (run once per arm)
python run_fixed_policy.py --tag ablation_intact --ablation intact \
  --backends A1,A2,B,C --envs E2_patchy,E3_dynamic \
  --regens R2_slow,R4_rapid \
  --policies P2_depletion_aware,P4_memory_revisitation \
  --seeds 13001,13002,13003,13004,13005,13006
# repeat with: --tag ablation_zero --ablation zero
#              --tag ablation_permute --ablation permute
#              --tag ablation_uniform --ablation uniform

python run_attribution.py
python analyze_ablation.py
python analyze_results.py --tag main
python summarize_secondary.py
python decide_conclusion.py
python make_report_tables.py
python make_manifests.py
python make_reports.py
python make_manifests.py   # final pass includes the generated reports
```

Or run all stages in order with `./run_all.sh`.

## Boundaries

No production equations, coefficients, reward equations, or Phase 12A/12B artifacts were
changed. No commits, no Minecraft, no new dependencies, no PPO training.
