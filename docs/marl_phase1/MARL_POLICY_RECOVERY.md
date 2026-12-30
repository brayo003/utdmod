# MARL Policy Recovery

## Scope
Phase 1 headless recovery of one frozen Stage 5E policy. No training, fine-tuning, recalibration, parameter changes, checkpoint selection by test return, or historical-data modification was performed.

## Protocol-selected policy
| Field | Value |
|---|---|
| Source checkpoint | `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/comprehensive_resolution/results/stage5e_prepublication_validation_20261228/checkpoints/A/receiver_seed2000_B.npz` |
| Source SHA-256 | `0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc` |
| Experiment / role | A / receiver |
| Training seed | 2000 (first pre-registered seed; protocol seeds 2000,2100,…,2700) |
| Condition | B (full UTD observation; `apply_condition(B)` is identity) |
| Selection rule | Protocol position only: experiment A, first pre-registered seed, condition B receiver. **Not** highest test return. |
| Policy class | historical `stage5d_core.py::TwoHeadPolicy` |
| Environment | historical `faithful_marl_env.FaithfulMARLEnv` (32-D grid foraging/stigmergy) |
| Updates seen / baseline | 2560 / 1.7809326783906 |

The source NPZ was read read-only; its SHA-256 was checked before extraction. Keys were exactly `Wd, bd, We, be, baseline, seen, seed` with shapes `(4,32)`, `(4,)`, `(2,32)`, `(2,)`, scalars as expected.

## Extraction and generated artifacts
Script: `simulation_lab/marl_phase1/scripts/export_policy.py`

Generated under `simulation_lab/marl_phase1/`:

| Artifact | SHA-256 | Size (bytes) |
|---|---|---:|
| `artifacts/receiver_seed2000_B.model.json` | `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a` | 7741 |
| `artifacts/receiver_seed2000_B.metadata.json` | `5590abb5935ae7d66dca6dca602cb793879edd5da61cd8954f253781338e3201` | 1479 |
| `artifacts/observation_schema_historical_v1.json` | `6b2da00865a5ad298697651d073374567d87867ed15e111d472df6a982a7b29d` | 1504 |
| `artifacts/action_schema_historical_v1.json` | `2c24da998d6665d5629c88c2fffda45d3866b41b03548fa09220d2d3cd6fe670` | 1282 |
| `artifacts/observation_schema_minecraft_v1.json` | `7cd5d1246af6a4d51bda403b25576d048edd630e01773cc7ba498dd325f1467b` | 2104 |
| `artifacts/action_schema_minecraft_v1.json` | `e95d5fdedce415d7127cb4836f44c7d47f8020b74c49882b3adfadf996d8de20` | 2541 |
| `artifacts/provenance.json` | (hash in file inventory / on disk) | — |
| `corpus/reference_corpus.json` | `c5ba85029c427cbe75e136168d725a6fc823331a3aaa56a0de6bd6000728517b` | 37567 |

The model artifact was copied byte-identically to the packaged Java resource `src/main/resources/com/utdmod/marl/receiver_seed2000_B.model.json` (same SHA-256 `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a`).

`provenance.json` records the source path/SHA/size, selection rule, every generated artifact hash/size, the Java resource hash, and the constraints (`policy_fine_tuned=false`, `historical_data_modified=false`, `utd_equations_modified=false`, `microsoft_minecraft_launched=false`).

## Python reference corpus
`corpus/reference_corpus.json` contains:
- 23 recovered-model cases covering zero, small uniform, boundary values, extreme positive/negative/mixed inputs, single-feature inputs, corner positions and 12 deterministic random field-block observations;
- 4 synthetic tie fixture cases using a deliberately constructed equal-row model. The tie fixture is test input only and is **not** a recovered or trained policy.

`simulation_lab/marl_phase1/scripts/reference_inference.py` is an independent pure-Python implementation using the historical softmax formula. `test_reference.py` verifies source/artifact/provenance hashes and artifact parity; `reference_inference.py` checks all 27 cases at tolerance `1e-9`.

## Compatibility outcome
The recovered historical policy is **not** silently re-labeled as a Minecraft skeleton-combat policy. Its observation and action schemas fail the explicit compatibility gate:
- historical observation uses a `resource_norm` channel with no Java/Minecraft substrate equivalent and 32×32 grid positions, not local chunk positions;
- historical action space is `HARVEST/REST/MOVE_N/S/E/W`; it has no target selection, line-of-sight, aim, bow draw/fire, retreat or evade semantics.

Consequently `RecoveredSkeletonPolicy` always returns `HOLD` in the skeleton controller and is classified `POLICY_INCOMPATIBLE`. Direct parity inference on exact historical 32-D observations remains available and is tested in Java.

## Verification commands
| Command | Exit | Result |
|---|---:|---|
| `cd simulation_lab/marl_phase1/scripts && python3 export_policy.py` | 0 | frozen model + 23 recovered cases + 4 tie cases |
| `cd simulation_lab/marl_phase1/scripts && python3 test_reference.py` | 0 | `artifact/provenance/reference tests PASS` |
| `cd simulation_lab/marl_phase1/scripts && python3 reference_inference.py` | 0 | `Python reference corpus PASS: 27 cases, tolerance 1e-09` |
