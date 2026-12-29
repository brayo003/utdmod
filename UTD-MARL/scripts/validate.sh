#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
echo "[validate] python: $("$PY" --version 2>&1)"
"$PY" -m utd_marl info
"$PY" -m utd_marl config reference >/dev/null
"$PY" -m utd_marl config training >/dev/null
"$PY" -m utd_marl config evaluation >/dev/null
"$PY" -m utd_marl config experimental >/dev/null
echo "[validate] running unittest suite"
"$PY" -m unittest discover -s tests -v
echo "[validate] running examples"
for example in examples/*.py; do
  echo "[validate] $example"
  "$PY" "$example"
done
if [ -f INTEGRITY_MANIFEST.json ]; then
  echo "[validate] verifying integrity manifest"
  "$PY" scripts/compute_manifest.py --verify
fi
echo "[validate] OK"
