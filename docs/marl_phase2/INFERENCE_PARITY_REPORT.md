# Inference Parity Report

## Frozen artifact
- Artifact: `simulation_lab/marl_phase2/artifacts/phase2_B_seed2001.model.json`
  SHA-256 `cebe20a14325242481344796c37bc1852e7b26ae6b0d721d7a9e322b2f10d61e`, 63621 bytes.
- Java resource: `src/main/resources/com/utdmod/marl/phase2/phase2_B_seed2001.model.json`
  byte-identical, same SHA-256 (verified by `test_export_reference.py` and Java
  `Phase2InferenceParityTest`).
- Parameters SHA-256: `f8098415f74e523ba2e78864cfee1fe10c04ad883866c9c345877fdd49472ec1`.
- Source checkpoint: `simulation_lab/marl_phase2/results/checkpoints/B_seed2001.model.json`
  SHA-256 `af7a30d0d3405faf62f27952e55a063df17469a20fe6c056c9630a6af3cd68a3`.
- Provenance manifest: `simulation_lab/marl_phase2/artifacts/provenance.json`
  SHA-256 `10a3cb5f229a3387c6590d7d3a521d4a539be490d75f04b2da648afa0b8a6e90`.
- Companion schemas/metadata: `action_schema_phase1_v1.json`,
  `observation_schema_phase2_combat_v1.json`, `observation_schema_phase2_full_v1.json`,
  `model_metadata.json` (all hashes recorded in `provenance.json`).

Artifact fields: schema `utd-marl-phase2-model-v1`, version 1, model_type
`mlp_tanh_linear_softmax`, model_id `phase2_B_seed2001_mlp_tanh_softmax_v1`,
model_version `phase2-v1`, observation schema
`utd-minecraft-skeleton-phase2-full-obs-v1` (55-D), action schema
`utd-minecraft-skeleton-action-v1`, hidden_size 32, numeric_dtype float64, condition B,
training_seed 2001, input_offset/input_scale, W1 (32x55), b1 (32), W2 (7x32), b2 (7),
Wv (32), bv (1), output selection metadata, selection rationale, provenance, parameters
SHA-256. No Stage 5E parameters are used (`stage5e_parameters_used=false`,
`stage5e_policy_modified=false`, `utd_equations_modified=false`,
`minecraft_launched=false`).

## Architecture, normalization, precision, output selection
- Inference: `x_norm = (x - input_offset) * input_scale` (float64, overflow-checked);
  `h = tanh(W1 @ x_norm + b1)`; `logits = W2 @ h + b2`; value `= Wv @ h + bv`;
  softmax with max shift and exp shifted clipped to `[-60, 60]`; greedy argmax with
  lowest-index tie-break (HOLD wins exact ties).
- Input validation: exact schema match, exact dimension (55 for full, 18 for combat),
  all finite features, finite normalized values/logits/probabilities; typed
  `Phase2InferenceException` reasons; model loader rejects wrong schema/version/type,
  wrong action schema, unsupported observation schema/dimension, wrong dtype, hidden bounds,
  mismatched vector/matrix dimensions, non-finite parameters, malformed JSON.
- Normalization statistics were fit on **training traces only**; combat/positions/presence
  identity-scaled; model artifact carries exact offset/scale.

## Independent Python reference
`simulation_lab/marl_phase2/scripts/phase2_core.py` implements an independent NumPy float64
reference (`infer_model_doc`) with the same documented math; `scripts/reference_inference.py`
runs the corpus and verifies tolerances and invalid-input behavior. Reference does not read the
Java implementation's internals.

Corpus: `simulation_lab/marl_phase2/corpus/reference_corpus.json`
SHA-256 `f06037b166673322018faa57622f505547f881b584352533593937fc11762673`.
Contents: 52 valid cases (both combat 18-D and full 55-D, including rollout, boundary,
extreme values, masked/substrate-zero, across action behaviors), 4 exact-tie cases, and 5
invalid cases (wrong dimension/schema, non-finite, malformed artifact/inputs).
`reference_inference.py` result: `Python reference Phase 2 PASS: 61 cases, tol=1e-09`.

## Java parity implementation
`com.utdmod.marl.phase2.Phase2ObservationContract/Phase2Observation/Phase2Inference/
Phase2PolicyModel/Phase2MlpSkeletonPolicy`. Java parity test
`Phase2InferenceParityTest` covers:
- bundled artifact hash/resource byte identity, schemas, separate model identity from Stage 5E;
- all 52 valid corpus cases: probabilities within `1e-9`; logits/value within
  `max(1e-9, |expected| * logit_relative_tolerance)` (relative tolerance from corpus);
  expected action exact; probability sum 1 within `1e-12`;
- exact-tie fixture (W2 rows and b2 zeroed in corpus override -> all logits exactly equal,
  avoiding floating-point summation-order tie ambiguity): Java selects lowest action ID 0
  (HOLD) on all 4 tie cases, logits equal within `1e-12`;
- invalid cases: NaN/Inf observations, wrong schema, wrong dimension, malformed/truncated
  model documents rejected fail-closed with typed exceptions; null policy/observation/model
  handled;
- controller gate rejects incompatible schema policy without invoking it and catches a
  throwing policy -> HOLD fallback.

## Tolerances and justification
Absolute tolerance `1e-9` for probabilities and logits baseline reflects float64 CPU math with
identical operation order; relative tolerance on logits/value accounts for Hamiltonian/BLAS
summation-order differences in matrix-vector products at large magnitudes. Exact action
equality is required for corpus/tie cases; the tie fixture is constructed to have exactly
equal logits so lowest-index selection is deterministic across summation orders. No tolerance
excuses a semantic difference: schema/dimension/finiteness/tie/action checks are exact.

## Commands and results
| Command | Exit | Result |
|---|---:|---|
| `python3 simulation_lab/marl_phase2/scripts/export_phase2_model.py` | 0 | Exported artifact/resource/schemas/metadata/provenance/corpus; hashes verified |
| `python3 simulation_lab/marl_phase2/scripts/reference_inference.py` | 0 | 61 cases pass at tol 1e-9 |
| `python3 simulation_lab/marl_phase2/tests/test_export_reference.py` | 0 | Hash/resource/Stage5E/reference tests PASS |
| `python3 simulation_lab/marl_phase2/tests/test_substrate_parity.py` | 0 | 6 Java fixtures + 2 trace banks validated |
| `./gradlew test --tests 'com.utdmod.marl.phase2.*' --offline --console=plain` | 0 | 10 tests, 3 suites, 0 failures/errors/skips |
| `./gradlew build --offline --console=plain` | 0 | BUILD SUCCESSFUL; 215 suites, 1731 tests, 0 failures/errors/skips |

## Limitations
Parity is established on the documented corpus (52 valid + 4 tie + invalid cases), controller
inference, and substrate fixtures in this headless environment—not on live Minecraft entity
state. Target-health normalization difference between headless (18) and live Java target max
health is documented in the contract audit.
