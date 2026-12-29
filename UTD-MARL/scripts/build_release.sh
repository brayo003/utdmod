#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"
rm -rf dist build src/*.egg-info
mkdir -p dist
echo "[build] building wheel (no build isolation, offline-safe)"
"$PY" -m pip wheel . --no-deps --no-build-isolation -w dist
echo "[build] building sdist"
"$PY" - <<'PY'
import setuptools.build_meta as meta
print(meta.build_sdist('dist'))
PY
echo "[build] refreshing integrity manifest"
"$PY" scripts/compute_manifest.py --write
echo "[build] creating source archive"
ARCHIVE="dist/UTD-MARL-0.1.0-source.tar.gz"
PARENT="$(dirname "$ROOT")"
NAME="$(basename "$ROOT")"
tar --exclude="$NAME/dist" --exclude="$NAME/build" --exclude="$NAME/src/utd_marl.egg-info" \
    --exclude='__pycache__' --exclude='*.pyc' --exclude='.pytest_cache' \
    -czf "$ARCHIVE" -C "$PARENT" "$NAME"
echo "[build] writing artifact manifest"
"$PY" scripts/compute_manifest.py --artifacts
ls -lh dist
