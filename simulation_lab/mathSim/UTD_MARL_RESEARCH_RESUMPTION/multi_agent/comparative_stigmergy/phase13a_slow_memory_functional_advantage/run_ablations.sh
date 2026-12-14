#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

COMMON=(--backends A1,A2,B,C
        --envs E2_patchy,E3_dynamic
        --regens R2_slow,R4_rapid
        --policies P2_depletion_aware,P4_memory_revisitation
        --seeds 13001,13002,13003,13004,13005,13006)

for ab in intact zero permute uniform; do
  python run_fixed_policy.py --tag "ablation_${ab}" --ablation "${ab}" "${COMMON[@]}" --jobs 3 \
    > "logs/ablation_${ab}_console.log" 2>&1
done

python analyze_ablation.py > logs/analyze_ablation_console.log 2>&1
python run_attribution.py > logs/run_attribution_console.log 2>&1
