#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="$(cd "$ROOT/../.." && pwd)"
cd "$WORK"
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1
export NUMBA_CACHE_DIR=/tmp/opencode/numba_cache
WORKERS="${WORKERS:-2}"
exec python3 "$ROOT/experiment_code/run_training.py" --workers "$WORKERS" "$@"
