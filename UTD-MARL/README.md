# UTD-MARL Research Package

Standalone, reproducible package for the validated UTD-MARL substrate and
multi-agent environment stack, together with a read-only evidence package for
the historical research results.

**Version:** `0.1.0`  
**Release status:** `PACKAGE_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`  
(see `HANDOFF_TO_NEXT_AGENT.md` for the final validation record)

## What is preserved

The canonical research implementation is copied **byte-identically** into
`src/utd_marl/_canonical/`:

| Module | Original source | SHA-256 |
| --- | --- | --- |
| `java_faithful_substrate.py` | `scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `accelerated_substrate.py` | `accelerated_backend/accelerated_substrate.py` | `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13` |
| `stagec_backend.py` | `accelerated_backend/stagec_backend.py` | `39b1481d8f2fd91985fb7daa63aeb455621aaafae365e81a49ff68a3be4cbe5e` |
| `faithful_marl_env.py` | `scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |
| `phase8_stage3_env.py` | `scripts/phase8_stage3_env.py` | `6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7` |
| `ma_env.py` | `multi_agent/ma_env.py` | `334dfd09f45f052600d1b54790a72ea192971dada57af8c75346dc090098ead5` |

No UTD equation, coefficient, integration order, state variable, observation,
reward, action encoding, or validated condition was changed. The original
repository files were not modified.

## Install

Python 3.10+ is required. Core runtime dependencies are `numpy` and `numba`.

```bash
python -m pip install .
# or from the built wheel
python -m pip install dist/utd_marl-0.1.0-py3-none-any.whl
```

For development without installing:

```bash
PYTHONPATH=src python examples/01_substrate_basics.py
```

## Quick start

```python
from utd_marl import Substrate, UTDEnvironment, RandomAgent

sub = Substrate(grid_size=(8, 8), backend="accelerated")
sub.apply_interaction((3, 4), impulse=0.12, extent=1.0)
print(sub.get_state((3, 4))["activation"])

env = UTDEnvironment(config="reference", arm="A", seed=0,
                     grid_size=(8, 8), n_agents=2, max_steps=50)
obs = env.reset()
agent = RandomAgent(seed=1)
obs, rewards, dones, info = env.step([agent.act(o) for o in obs])
```

Run the four self-contained examples:

```bash
PYTHONPATH=src python examples/01_substrate_basics.py
PYTHONPATH=src python examples/02_single_agent_environment.py
PYTHONPATH=src python examples/03_two_agent_transfer.py
PYTHONPATH=src python examples/04_custom_environment.py
```

## Configuration profiles

Bundled data-only profiles live in `src/utd_marl/configs/`:

- `reference`: validated reference environment; explicit `coupling=false`,
  production reward/action/observation invariants, no unvalidated controls.
- `training`: Stage 5D-style four-agent long-horizon envelope (4 agents, 8000
  steps), same model invariants; does not ship a trainer.
- `evaluation`: short two-agent evaluation envelope.
- `experimental`: disabled, unimplemented template listing future controls and
  their warnings. It is inspectable but not an active runtime profile.

See `docs/CONFIGURATION_REFERENCE.md` for all keys.

## Validation

```bash
scripts/validate.sh          # tests + examples + config and digest checks
scripts/build_release.sh     # sdist + wheel + archive + manifests
scripts/clean_env_validate.sh # independent temporary virtual environment test
```

The validation suite checks canonical byte parity, pinned digests, reference vs
accelerated bit-identical dynamics, substrate/environment snapshot round-trips,
configuration invariants, deterministic rollout digests, examples, and agent
interfaces.

## Evidence and honest scope

Key historical reports, frozen protocols, and selected summaries are preserved
read-only under `evidence/`. Start with:

- `evidence/CLAIM_LEDGER.md` — evidence-level classification of every claim.
- `docs/RESEARCH_EVIDENCE.md` — narrative summary with exact numbers.
- `docs/KNOWN_LIMITATIONS.md` — unresolved issues and historical gaps.
- `PACKAGE_AUDIT.md` — audit of what was copied, wrapped, and excluded.

Important limitations are not hidden:

- Gate C remains **NOT PASSED**; Stage 5B is **EXPLOITATION_NOT_DEMONSTRATED**.
- Stage 5C/5D scheduled-trace endpoints do not establish learned depositors,
  concurrent coordination, or general stigmergy superiority.
- Stage 5E has no historical `FINAL_REPORT.md`; `D3_removal` lacks a historical
  `summary.json`. D3 identification rates were derived read-only from existing
  episode files and are labeled as derived.
- Stage 5E D3 shows retained directional information after decay/removal, but
  practical return thresholds were not met for decay_200/decay_600. The
  reference configuration was not tuned to hide this.
- Stage 6/7/7A evidence is restricted to information content/persistence and a
  decision-classification task, not agent awareness, cognition, or general
  behavioral agency.
- Minecraft integration is documented only; no mod changes, launches, or
  Minecraft validation were performed.
- Historical raw datasets are referenced, not copied in bulk.

## Package layout

```text
UTD-MARL/
├── README.md, PACKAGE_AUDIT.md, HANDOFF_TO_NEXT_AGENT.md, LICENSE
├── pyproject.toml
├── src/utd_marl/
│   ├── _canonical/            byte-identical canonical modules
│   ├── configs/               reference/training/evaluation/experimental JSON
│   ├── substrate.py           Substrate interface
│   ├── environment.py         UTDEnvironment adapter
│   ├── agents.py              Agent protocol examples
│   ├── config.py, cli.py, interfaces.py
├── examples/                  runnable examples 1–4
├── tests/                     automated unittest suite
├── docs/                      full documentation suite
├── evidence/                  preserved reports/protocols/summaries
└── scripts/                   validation/build/clean-env scripts
```
