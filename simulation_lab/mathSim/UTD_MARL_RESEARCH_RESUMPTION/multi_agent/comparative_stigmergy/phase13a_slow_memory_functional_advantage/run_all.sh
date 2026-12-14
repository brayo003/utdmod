#!/usr/bin/env bash
# Full Phase 13A reproduction.  Runs only isolated Phase 13A scripts; never trains PPO.
set -euo pipefail
cd "$(dirname "$0")"

python calibrate_observation.py > logs/calibration_console.log 2>&1
python run_validation.py > logs/validation_console.log 2>&1

python run_fixed_policy.py --tag main --jobs 3 > logs/main_console.log 2>&1

python run_fixed_policy.py --tag mechanistic \
  --backends A1,A2,B,C --envs E2_patchy,E3_dynamic \
  --regens R2_slow,R4_rapid \
  --policies P2_depletion_aware,P4_memory_revisitation \
  --seeds 13001,13002,13003,13004 --trajectory --jobs 1 \
  > logs/mechanistic_console.log 2>&1

./run_ablations.sh

python analyze_results.py --tag main > logs/analyze_main_console.log 2>&1
python summarize_secondary.py > logs/summarize_secondary_console.log 2>&1
python decide_conclusion.py > logs/decide_conclusion_console.log 2>&1
python make_report_tables.py > logs/make_report_tables_console.log 2>&1
python make_manifests.py > logs/make_manifests_console.log 2>&1
python make_reports.py > logs/make_reports_console.log 2>&1
# Final pass so the reproducibility manifest includes the generated reports.
python make_manifests.py > logs/make_manifests_console.log 2>&1
