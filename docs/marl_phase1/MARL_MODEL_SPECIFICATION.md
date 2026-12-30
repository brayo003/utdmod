# MARL Model Specification

## Identity and type
- **Model ID:** `stage5e_A_seed2000_B_receiver_two_head_v1`
- **Schema:** `utd-marl-model-v1`, version 1
- **Type:** `two_head_linear_softmax` (two separate linear classifiers sharing one 32-D observation)
- **Observation schema:** `utd-marl-historical-obs-v1` (dimension 32)
- **Action schema:** `utd-marl-historical-action-v1`
- **Numeric arithmetic:** float64 (`double` in Java)
- **Artifact:** `simulation_lab/marl_phase1/artifacts/receiver_seed2000_B.model.json` (SHA-256 `74fd9164d39583f51b0cd15d506c8898abb660c49d217c6ee1ab2158e659a65a`)
- **Packaged resource:** `/com/utdmod/marl/receiver_seed2000_B.model.json`

## Parameters
| Tensor | Shape | Meaning |
|---|---|---|
| `weights_direction` (`Wd`) | 4 × 32 | direction head logits |
| `bias_direction` (`bd`) | 4 | direction head bias |
| `weights_exploit` (`We`) | 2 × 32 | exploit head logits |
| `bias_exploit` (`be`) | 2 | exploit head bias |

Weights and biases were copied unchanged from the protocol-selected NPZ (`0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc`). No synthetic weights are present in this model. The synthetic tie fixture exists only inside `corpus/reference_corpus.json` for tie-breaking tests.

## Inference rule
For each head independently, with observation `obs` (32 finite doubles):

1. `z = W @ obs + b`
2. `z = z - max(z)`
3. `e = exp(clip(z, -20.0, 20.0))`
4. `p = e / sum(e)`
5. Greedy action = `argmax(p)`, lowest index wins exact ties (NumPy `argmax` semantics).

No temperature, sampling, exploration noise, or runtime parameter mutation is applied. The heads are independent:
- direction head index → `N,S,E,W` → historical environment actions `2,3,4,5`;
- exploit head index → `HARVEST,REST` → environment actions `0,1`.

Historical rollout context: one committed direction move followed by an exploit action repeated for the protocol exploit steps. There is no targeting/LOS/combat action.

## Metadata
The artifact embeds provenance metadata: source checkpoint path and SHA-256, experiment A, seed 2000, condition B, role receiver, protocol seeds, baseline 1.7809326783906, seen updates 2560, historical environment and policy class paths, extraction note, and protocol-position selection rule.

## Fail-closed validation
The Java loader (`MarlModel`) rejects:
- missing/malformed JSON or non-object root;
- wrong `schema`, `schema_version`, `model_type`;
- blank identity/schema fields;
- dimensions other than 32/4/2;
- observation/action schema IDs other than the historical v1 IDs;
- missing arrays, wrong row/column lengths, non-numeric or non-finite weights/biases;
- non-finite metadata baseline or missing metadata seed/condition/provenance.

Inference (`TwoHeadInference`) rejects null model/observation, wrong observation dimension, non-finite observation values, non-finite logits, and invalid softmax denominators/probabilities with typed `MarlInferenceException` reasons.
