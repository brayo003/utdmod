# Troubleshooting

## `ModuleNotFoundError: utd_marl`

Install the package (`pip install .` or the wheel), or set `PYTHONPATH=src` when
running from the source tree. Running examples from the repository root without
either will not find the `src/` layout.

## Numba / TBB warning

You may see a Numba warning about the TBB threading layer being disabled (e.g.
TBB interface version mismatch). It is non-fatal; Numba falls back to another
threading layer and tests still run. For reproducible single-thread runs, set:

```bash
export NUMBA_NUM_THREADS=1
export OMP_NUM_THREADS=1
```

Accelerated backend validation and tests do not require multi-threaded Numba.

## First accelerated call is slow

`AccelGrid` JIT-compiles with Numba on first use. Subsequent runs use cache.
Small examples/tests can take several seconds on a new environment; this is
expected. If disk cache is not writable, Numba still compiles in memory.

## `RuntimeError: accelerated backend digest mismatch`

The packaged `accelerated_substrate.py` bytes do not match the adopted SHA-256
`3a6033ecc...`. Do not bypass this check in reference work. Either restore the
canonical file from the source tree/archive, or use `backend="reference"` for
diagnostics only. If you are intentionally testing a new backend, give it a
separate module and pin.

## `ValueError: experimental profile is a disabled template`

`load_config("experimental")` is for inspection. `validate_config` requires
`allow_experimental=True` for that template; `UTDEnvironment` can load it only
because all future controls are validated to remain disabled. To actually add
a control, create a new explicitly unvalidated experimental profile/module; do
not activate it in reference/training/evaluation.

## `NotImplementedError` on environment snapshot

Environment snapshot/restore supports only shared-substrate arms without
`shadow_sender`. For private arm B or shadow instrumentation, capture the
individual grids/states through `env.unwrapped` explicitly in your experiment.

## Snapshot restore mismatch

Ensure `format` is `utd_marl.substrate.snapshot/1` or
`utd_marl.environment.snapshot/1`, arm/backend/grid match, and all 13 cell
fields are present. Restoring into the reference backend from an accelerated
snapshot is supported for tests because state fields are authoritative; backend
identity in the snapshot is informational in that path. Environment restore
still requires arm and backend match.

## `AssertionError` in `test_canonical_parity`

The packaged canonical file was modified or incorrectly copied. Re-copy the six
files byte-for-byte from
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/` and update nothing else
unless intentionally creating a new backend (which must not replace the pinned
files).

## Validation can't find `pytest`

The test suite uses Python's standard `unittest`; `pytest` is optional. Run:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Clean environment install fails / no network

Core dependencies are `numpy` and `numba`. If the venv cannot download wheels,
pre-install them from the existing environment or use a local wheelhouse via
`PIP_FIND_LINKS`/`PIP_NO_INDEX`; the validation script records exact status in
`clean_env_validation.json`. Do not fake clean-env success by silently using
the source tree instead of the installed wheel; the script removes `PYTHONPATH`
and checks `utd_marl.__file__` is inside the temporary venv.

## Historical evidence confusion

- All `evidence/reports/*_FINAL_REPORT.md` are preserved historical reports.
- `stage5e_derived_identification_rates.json` is not an original summary; it
  was recomputed from episode files because Stage 5E lacks `FINAL_REPORT.md`
  and `D3_removal/summary.json`.
- Gate C remains NOT PASSED; Stage 5B exploitation was not demonstrated.
  Passing package tests validates software preservation, not scientific
  superiority claims.
