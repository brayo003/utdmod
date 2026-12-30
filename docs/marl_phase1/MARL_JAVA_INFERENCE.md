# MARL Java Inference

## Purpose
Pure, deterministic Java forward pass for the frozen Stage 5E two-head linear policy, validated against the independent Python reference corpus. There is no training, sampling, device dependency, or mutable model state.

## Classes (`src/main/java/com/utdmod/marl/`)
- `MarlModel` — parses/validates the versioned JSON model from the bundled resource `/com/utdmod/marl/receiver_seed2000_B.model.json` or a supplied `Reader`/`JsonObject`. Exposes immutable metadata and defensive copies of weights/biases.
- `MarlModelException` — malformed/missing/incompatible model artifact.
- `MarlInferenceException` — typed inference failure (`NULL_MODEL`, `NULL_OBSERVATION`, `DIMENSION_MISMATCH`, `NON_FINITE_OBSERVATION`, `NON_FINITE_LOGITS`, `NON_FINITE_PROBABILITY`).
- `MarlInferenceResult` — immutable logits, probabilities, greedy head actions and timing.
- `TwoHeadInference` — static `infer(model, observation)` implementing exactly:
  `z = W @ obs + b`; `z -= max(z)`; `e = exp(clip(z, -20, 20))`; `p = e / sum(e)`; lowest-index argmax.
- `HistoricalObservationContract` / `HistoricalActionContract` — historical schema constants and validation/mapping.
- `RecoveredSkeletonPolicy` — exposes the frozen model and historical parity inference (`inferHistorical`) while intentionally failing the Minecraft controller compatibility gate; `decide(...)` returns `HOLD` with diagnostic `RECOVERED_POLICY_INCOMPATIBLE`.

## Determinism and arithmetic
- All weights, biases, observation and intermediate values are Java `double` (float64).
- Both heads use independent softmaxes over the shared observation.
- No randomness, no sampling, no caching of outputs, no runtime parameter updates.
- Scan order is fixed row-major. Java sequential summation can differ from NumPy BLAS by tiny ULP amounts; parity is therefore verified against the corpus tolerance `1e-9` for probabilities/actions, with relative `1e-12` checks on logits in the test.

## Loading
- `MarlModel.loadBundled()` loads the packaged resource; missing resource throws `MarlModelException`.
- Model validation checks schema string/version, model type, dimensions (32/4/2), historical schema IDs, matrix/vector shapes, finite numeric values and metadata provenance.
- The packaged resource was verified byte-identical to the generated artifact in both Python provenance tests and Java tests.

## Verification
- Python pure reference: `reference_inference.py` → 27/27 cases pass (`23` recovered + `4` tie fixture), tolerance `1e-9`.
- Java: `MarlModelInferenceTest` (7 tests) loads the bundled model, checks metadata and resource byte identity, matches all 23 recovered cases and 4 tie cases, rejects invalid inputs/malformed artifacts, verifies compatibility gate and historical direct parity.
- Headless causal test invokes the recovered policy through the controller and confirms it always yields `FALLBACK`/`HOLD` with `POLICY_INCOMPATIBLE`.

## Scope boundary
Direct Java inference is available and tested for historical observations. It is **not** wired to fabricate skeleton combat actions from the incompatible historical policy. Any Minecraft-compatible skeleton policy would require a separately trained/defined compatible policy, which is outside Phase 1.
