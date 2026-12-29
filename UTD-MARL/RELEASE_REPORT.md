# UTD-MARL Release Report

**Release:** 0.1.0  
**Date:** 2026-12-29  
**Verdict:** `PACKAGE_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`

## A. Original implementation

The validated research implementation lives in
`simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`:

- `scripts/java_faithful_substrate.py` — frozen Python replica of the Java UTD
  production core (`JParams`, `State`, `Grid.integrate`).
- `accelerated_backend/accelerated_substrate.py` — adopted Numba `AccelGrid`
  backend, digest-pinned and validated bit-identical.
- `accelerated_backend/stagec_backend.py` — verified runtime backend activation.
- `scripts/faithful_marl_env.py` — base MARL environment (32-D observation,
  6 actions, reward decomposition, resource bookkeeping).
- `scripts/phase8_stage3_env.py` — optional coupling layer (default off).
- `multi_agent/ma_env.py` — `MATwoAgentEnv` / `make_ma_env` arms A–D.

The original repository and historical directories were not modified, moved,
or regenerated.

## B. Packaging changes

All changes are in the new isolated `UTD-MARL/` tree:

- Six canonical modules copied byte-identically to
  `src/utd_marl/_canonical/` with a `sys.path` bootstrap so absolute imports
  resolve unmodified.
- Stable wrappers `Substrate`, `UTDEnvironment`, `Agent` implementations,
  config validation, JSON snapshots, CLI, and protocols.
- Bundled profiles: `reference`, `training`, `evaluation`, disabled
  `experimental` template.
- Four runnable examples, 24 automated unittest tests, validation/build/clean-env
  scripts, full docs suite, read-only evidence copies, claim ledger, derived D3
  identification-rate summary, integrity/artifact manifests, wheel, sdist, and
  source archive.
- No historical raw bulk data (~1.1 GB / tens of thousands episode files) was
  copied; selected reports/protocols/summaries are preserved with original path
  provenance in `evidence/evidence_index.json`.

## C. Mathematical preservation

- Canonical SHA-256 digests unchanged and pinned in tests:
  - `java_faithful_substrate.py` `52bacdac...c3a9a5`
  - `accelerated_substrate.py` `3a6033ec...4aad13`
  - `stagec_backend.py` `39b1481d...cbe5e`
  - `faithful_marl_env.py` `e06d3878...737377`
  - `phase8_stage3_env.py` `6bb4f5f1...dbaca7`
  - `ma_env.py` `334dfd09...98ead5`
- Reference vs accelerated small-grid substrate and environment lockstep tests
  show bit-identical states/observations/rewards.
- No equation, coefficient, integration order, state field, observation order,
  reward coefficient, action encoding, recovery threshold, or validated
  condition changed.
- Reference config explicitly sets `coupling=false` (matching Stage 5C/5D/5E)
  and leaves all future controls disabled.

## D. Installation

Python >=3.10, dependencies `numpy>=1.24`, `numba>=0.57`.

```bash
python -m pip install .
# wheel
python -m pip install dist/utd_marl-0.1.0-py3-none-any.whl
```

Offline-safe local wheel build used:
`python -m pip wheel . --no-deps --no-build-isolation -w dist`.
No network dependency is required to install the built wheel when
numpy/numba are already available.

## E. Validation

`scripts/validate.sh` succeeded:

- Config validation for all four profiles (experimental inspected safely as
  disabled template).
- 24/24 unit/integration/regression tests passed (canonical parity, hashes,
  bit-identical backend lockstep, snapshots, observations, agents, examples,
  deterministic digests, reference invariants).
- All four examples ran successfully.
- Integrity manifest verified (87 files at time of source validation; see final
  manifest for exact count after release report inclusion).
- Canonical source bytes compared equal to original tree where present.

## F. Independent clean-environment installation

`scripts/clean_env_validate.sh` created a fresh temporary virtual environment
at `/tmp/opencode/utd_marl_clean_*`, installed
`utd_marl-0.1.0-py3-none-any.whl` with `--no-deps`, removed `PYTHONPATH`, and
verified the imported package resolved from the venv site-packages, not the
source tree.

Results recorded in `clean_env_validation.json`:

- install, venv import, CLI, 24/24 tests, and all four examples: **passed**
  (`overall_pass: true`).
- Environment: Python 3.10.12, numpy 1.26.4, numba 0.67.0, Linux x86_64.
- **Scope note:** because the host is offline and no local dependency wheelhouse
  was available, the fresh venv was created with `--system-site-packages` to
  expose numpy/numba; the utd-marl wheel itself was installed into the venv and
  imported exclusively from there. This is an independent package install test
  with host-supplied scientific dependencies, not a fully network-isolated
  dependency-resolution test.

## G. Release artifacts (locations, sizes)

Authoritative sizes/SHA-256 are in `dist/ARTIFACT_MANIFEST.json`.

| Artifact | Location | Approx. size |
| --- | --- | ---: |
| Python wheel | `dist/utd_marl-0.1.0-py3-none-any.whl` | ~56 KB |
| sdist | `dist/utd_marl-0.1.0.tar.gz` | ~189 KB |
| full source/evidence archive | `dist/UTD-MARL-0.1.0-source.tar.gz` | ~200 KB |
| integrity manifest | `INTEGRITY_MANIFEST.json` | ~20 KB |
| artifact manifest | `dist/ARTIFACT_MANIFEST.json` | <1 KB |
| clean-env record | `clean_env_validation.json` | ~5 KB |

## H. Known limitations

- Gate C remains **NOT PASSED**; Stage 5B exploitation not demonstrated.
- Stage 5C/5D/5E limits: one-seed/row translation dependence, failed learned
  depositor, depth-2 gap below margin, depth-3 gone, no UTD-specific concurrent
  coordination gain, task-scoped pheromone superiority only.
- Stage 5E is historically incomplete (no final report; D3_removal missing
  summary JSON); derived identification rates are labeled as derived. D3 decay
  practical return thresholds not met despite retained identification; reference
  not tuned to hide this.
- Stage 6 structural attribution not established; Stage 6/7/7A do not establish
  awareness, cognition, agency, biological memory, or universal utility.
- No trainer/checkpoints bundled; environment snapshot/restore restricted to
  shared non-shadow arms; accelerated backend requires Numba; raw historical
  datasets absent; no Minecraft changes or runtime validation; clean-env
  dependency resolution used host system-site-packages offline.

## I. Next-agent entry point

Start with `HANDOFF_TO_NEXT_AGENT.md`, then `README.md`,
`docs/ARCHITECTURE.md`, `docs/KNOWN_LIMITATIONS.md`, and
`evidence/CLAIM_LEDGER.md`. Run `scripts/validate.sh`; keep canonical files
untouched and preserve evidence read-only.

## J. Verdict

**`PACKAGE_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**

Software packaging, documentation, tests, integrity manifests, build artifacts,
and clean temporary-venv installation/validation succeeded with the documented
offline dependency caveat. Scientific limitations and historical evidence gaps
are preserved explicitly and were not hidden or tuned away.
