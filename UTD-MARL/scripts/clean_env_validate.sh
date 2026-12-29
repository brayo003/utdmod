#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="${PYTHON:-python3}"
WHEEL="$(ls -1 dist/utd_marl-*.whl 2>/dev/null | head -1 || true)"
if [ -z "$WHEEL" ]; then
  echo "[clean] no wheel found; building wheel first"
  "$PY" -m pip wheel . --no-deps --no-build-isolation -w dist
  WHEEL="$(ls -1 dist/utd_marl-*.whl | head -1)"
fi
WHEEL="$(cd "$(dirname "$WHEEL")" && pwd)/$(basename "$WHEEL")"
TMPBASE="${TMPDIR:-/tmp/opencode}"
mkdir -p "$TMPBASE"
WORK="$(mktemp -d "$TMPBASE/utd_marl_clean_XXXXXX")"
VENV="$WORK/venv"
LOG="$WORK/clean_env.log"
OUT="$ROOT/clean_env_validation.json"
SYSTEM_SITE="${UTD_CLEAN_VENV_SYSTEM_SITE:-1}"
echo "[clean] workdir=$WORK venv=$VENV" | tee "$LOG"
if [ "$SYSTEM_SITE" = "1" ]; then
  "$PY" -m venv --system-site-packages "$VENV" >>"$LOG" 2>&1
  DEP_MODE="host_system_site_packages (offline environment; scientific dependencies supplied by system site)"
else
  "$PY" -m venv "$VENV" >>"$LOG" 2>&1
  DEP_MODE="isolated venv dependency resolution"
fi
PYBIN="$VENV/bin/python"
OVERALL=0
# Avoid leaking source tree into the clean run.
unset PYTHONPATH
INSTALL_OK=0
"$PYBIN" -m pip install --disable-pip-version-check --no-deps "$WHEEL" >>"$LOG" 2>&1 && INSTALL_OK=1
IMPORT_OK=0
IMPORT_LOCATION=""
if [ "$INSTALL_OK" = "1" ]; then
  IMPORT_LOCATION="$("$PYBIN" - <<'PY' 2>>"$LOG" || true
import os, utd_marl
print(os.path.realpath(utd_marl.__file__))
PY
)"
  if [ -n "$IMPORT_LOCATION" ] && [[ "$IMPORT_LOCATION" == "$(realpath "$VENV")"* ]]; then
    IMPORT_OK=1
  fi
fi
TESTS_OK=0; EXAMPLES_OK=0; CLI_OK=0
if [ "$IMPORT_OK" = "1" ]; then
  "$PYBIN" -m utd_marl info >"$WORK/cli_info.json" 2>>"$LOG" && CLI_OK=1
  "$PYBIN" -m unittest discover -s tests -v >>"$LOG" 2>&1 && TESTS_OK=1
  EXAMPLES_OK=1
  for example in examples/*.py; do
    "$PYBIN" "$example" >>"$LOG" 2>&1 || EXAMPLES_OK=0
  done
fi
[ "$INSTALL_OK" = "1" ] && [ "$IMPORT_OK" = "1" ] && [ "$CLI_OK" = "1" ] && [ "$TESTS_OK" = "1" ] && [ "$EXAMPLES_OK" = "1" ] && OVERALL=1
"$PY" - "$OUT" "$WHEEL" "$VENV" "$IMPORT_LOCATION" "$DEP_MODE" "$INSTALL_OK" "$IMPORT_OK" "$CLI_OK" "$TESTS_OK" "$EXAMPLES_OK" "$OVERALL" "$LOG" "$SYSTEM_SITE" <<'PY'
import datetime, hashlib, json, os, platform, subprocess, sys
out, wheel, venv, import_location, dep_mode, inst, imp, cli, tests, examples, overall, log, sys_site = sys.argv[1:]
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20), b''): h.update(c)
    return h.hexdigest()
pybin=os.path.join(venv,'bin','python')
def ver(cmd):
    try: return subprocess.check_output([pybin,'-c',cmd], stderr=subprocess.STDOUT, text=True).strip()
    except Exception as e: return f"error: {e}"
log_text=open(log,encoding='utf-8',errors='replace').read()
data={
 "schema":"utd_marl.clean_env_validation/1",
 "generated_utc":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
 "wheel":os.path.basename(wheel),
 "wheel_sha256":sha(wheel),
 "wheel_size_bytes":os.path.getsize(wheel),
 "venv_path":venv,
 "venv_system_site_packages": sys_site=='1',
 "dependency_resolution_mode":dep_mode,
 "install_command":f"pip install --no-deps {os.path.basename(wheel)}",
 "install_succeeded": inst=='1',
 "import_from_venv_site_packages": imp=='1',
 "import_location":import_location,
 "cli_info_succeeded": cli=='1',
 "tests_succeeded": tests=='1',
 "examples_succeeded": examples=='1',
 "overall_pass": overall=='1',
 "python_version":ver("import sys; print(sys.version.split()[0])"),
 "numpy_version":ver("import numpy; print(numpy.__version__)"),
 "numba_version":ver("import numba; print(numba.__version__)"),
 "platform":platform.platform(),
 "log_excerpt":log_text[-4000:],
 "notes":"Clean temporary virtual environment install validation. In this offline host scientific runtime dependencies (numpy/numba) are exposed via --system-site-packages; the utd-marl wheel itself is installed with --no-deps and imported from the venv, not from the source tree. Set UTD_CLEAN_VENV_SYSTEM_SITE=0 to attempt fully isolated dependency resolution (requires network or local wheelhouse)."
}
open(out,'w',encoding='utf-8').write(json.dumps(data,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:data[k] for k in ('overall_pass','install_succeeded','import_from_venv_site_packages','cli_info_succeeded','tests_succeeded','examples_succeeded','import_location','dependency_resolution_mode')},indent=2))
sys.exit(0 if overall=='1' else 1)
PY
RC=$?
echo "[clean] log: $LOG"
exit $RC
