#!/usr/bin/env bash
# End-to-end reproduction for the isolated Stage 5 usability-information intervention.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export NUMBA_CACHE_DIR=/tmp/opencode/numba_cache
WORKERS="${WORKERS:-2}"
bash "$ROOT/run_preflight.sh"
WORKERS="$WORKERS" bash "$ROOT/run_training.sh"
WORKERS="$WORKERS" bash "$ROOT/run_evaluation.sh"
bash "$ROOT/build_reports.sh"
