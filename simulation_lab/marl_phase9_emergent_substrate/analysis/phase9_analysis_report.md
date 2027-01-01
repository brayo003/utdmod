# Phase 9 Automated Analysis Tables

- Script version: `phase9-analysis-v1`
- Generated UTC: `2027-01-01T12:07:11Z`
- Model parameters SHA-256: `3f4f76be0c7c54774cd6ce5609b55b4f0bb9d855ff560d76ce4c9c0ef6d2604e`
- Eval seed start: `9400000`, episodes/condition: `200`

## Condition / Ablation Results

| Condition | N | B accuracy | A accuracy | Both accuracy | Delta B vs FULL | B APPROACH | B RETREAT |
|---|---:|---:|---:|---:|---:|---:|---:|
| FULL | 200 | 1.000 | 1.000 | 1.000 | +0.000 | 0.490 | 0.510 |
| ORDINARY_ONLY | 200 | 0.510 | 1.000 | 0.510 | -0.490 | 0.000 | 1.000 |
| LEDGER_ONLY | 200 | 1.000 | 1.000 | 1.000 | +0.000 | 0.490 | 0.510 |
| SUBSTRATE_ONLY | 200 | 1.000 | 1.000 | 1.000 | +0.000 | 0.490 | 0.510 |
| SUBSTRATE_DISABLED | 200 | 0.510 | 1.000 | 0.510 | -0.490 | 0.000 | 1.000 |
| SPATIALLY_SCRAMBLED | 200 | 0.510 | 1.000 | 0.510 | -0.490 | 0.000 | 1.000 |
| SPATIAL_REVERSAL | 200 | 0.000 | 1.000 | 0.000 | -1.000 | 0.510 | 0.490 |
| FROZEN_SUBSTRATE | 200 | 0.510 | 1.000 | 0.510 | -0.490 | 0.000 | 1.000 |
| EXPIRY_DECAY | 200 | 0.510 | 1.000 | 0.510 | -0.490 | 0.000 | 1.000 |

## Layout Generalization (FULL)

| Layout | N | B accuracy | Both accuracy |
|---|---:|---:|---:|
| default | 200 | 1.000 | 1.000 |
| translated | 200 | 1.000 | 1.000 |
| rotated | 200 | 1.000 | 1.000 |

## Persistence / Receiver Delay (FULL)

| Blank delay steps | Delay ticks | B accuracy |
|---:|---:|---:|
| 0 | 0 | 1.000 |
| 1 | 5 | 1.000 |
| 2 | 10 | 1.000 |
| 4 | 20 | 1.000 |
| 8 | 40 | 1.000 |
| 16 | 80 | 0.520 |
| 24 | 120 | 0.520 |

## Counterfactual Sender Disturbance (forced A action)

| Mode | Forced A=HOLD B APPROACH | Forced A=APPROACH B APPROACH | Forced A=RETREAT B APPROACH | Response range | Receiver responds |
|---|---:|---:|---:|---:|---|
| FULL | 0.000 | 1.000 | 0.000 | 1.000 | YES |
| SUBSTRATE_DISABLED | 0.000 | 0.000 | 0.000 | 0.000 | NO |
| ORDINARY_ONLY | 0.000 | 0.000 | 0.000 | 0.000 | NO |
| LEDGER_ONLY | 0.000 | 1.000 | 0.000 | 1.000 | YES |
| SUBSTRATE_ONLY | 0.000 | 1.000 | 0.000 | 1.000 | YES |

## Causal Summary

- `full_substrate_accuracy`: 1.0
- `ordinary_only_accuracy`: 0.51
- `substrate_disabled_accuracy`: 0.51
- `ledger_only_accuracy`: 1.0
- `substrate_only_accuracy`: 1.0
- `scrambled_accuracy`: 0.51
- `spatial_reversal_accuracy`: 0.0
- `frozen_accuracy`: 0.51
- `expiry_decay_accuracy`: 0.51
- `substrate_dependence_delta_full_minus_disabled`: 0.49
- `counterfactual_response_modes`: {'FULL': True, 'SUBSTRATE_DISABLED': False, 'ORDINARY_ONLY': False, 'LEDGER_ONLY': True, 'SUBSTRATE_ONLY': True}
- `receiver_delay_accuracy`: {'0': 1.0, '1': 1.0, '2': 1.0, '4': 1.0, '8': 1.0, '16': 0.52, '24': 0.52}

## Python/Java Inference Parity

- Samples: 200
- Action mismatches: 0
- Max probability abs diff: 6.494804694057166e-15
- Max value abs diff: 1.637578961322106e-14
- Passed: True
