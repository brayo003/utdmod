# Phase 14I — Autonomous Discovery Bottleneck Isolation

Generated: 2026-12-15T03:42:08Z
Git HEAD: 02ff40d80219067bfb628231492b307c33d8d39c (unchanged: True)
Production files unchanged: True

## 1. What Phase 14I investigated

Phase 14I isolates why autonomous agents in UTD-MARL fail to discover and exploit the production substrate's delayed recovery mechanism. It separates sequence generation, delayed-credit assignment, and policy learning/retention, and reports the earliest verified bottleneck. It does not force a successful result and does not change production mechanics.

## 2. What previous experiments established

| Phase | Finding |
|---|---|
| Phase 14 (feedforward PPO) | No 76-step REST sequence; recovery 0; p(REST) collapsed. |
| Phase 14G (sticky wrapper) | Gate reachable under forced persistence; voluntary REST did not increase; no economic success. |
| Phase 14H (recurrent PPO) | Best training REST run 5–8; 0 qualifying runs; 0 recovery; argmax pure HARVEST. |

## 3. Headline

**Earliest verified bottleneck:** POLICY_RETENTION_FAILURE
**Classifications:** POLICY_RETENTION_FAILURE

## 4. Stage A — Production positive control

Passed: **True**

| Seed | M at REST start | A at REST end | Recovery events | Total recovery | Gain over local |
|---|---:|---:|---:|---:|---:|
| 0 | 0.6583 | 0.00215 | 66 | 12.5926 | -2.4089 |

The scripted schedule built memory above threshold, drove activation below 0.01, and received production payouts. This validates environment integration, not autonomous discovery or economic superiority.

## 5. Stage B — Sequence generation

| Approach | Seed | Best max REST run | Qualifying (≥76) | Recovery events | Recovery reward |
|---|---:|---:|---|---:|---:|
| B1 | 0 | 8 | False | 0 | 0.000 |
| B2 | 0 | 144 | True | 499 | 71.942 |
| B1 | 1 | 5 | False | 0 | 0.000 |
| B2 | 1 | 192 | True | 19 | 1.424 |
| B1 | 2 | 8 | False | 0 | 0.000 |
| B2 | 2 | 128 | True | 367 | 52.186 |

Classification: **SEQUENCE_GENERATION_SUCCESS**

Event A (a long REST run exists), event B (the production gate is reached), and event C (recovery reward is received) are recorded separately in the raw Stage B records. A qualifying run is not treated as proof of payout.

## 6. Stage C — Delayed-reward credit assignment

Status: complete
Full production traces loaded: 5
Label source(s): ['substrate_delta_activation_proxy']
Mean REST advantage: 12.966
Mean effective discount at first recovery: 0.0397
Mean normalization suppression ratio: -0.0430
Mean SNR, zero baseline: 4.874
Mean SNR, noisy critic: 0.009
Classification: **CREDIT_SIGNAL_POSITIVE**

| Trace | Labels | First recovery | Discount at recovery | Norm. suppression | SNR zero | SNR noisy |
|---|---|---:|---:|---:|---:|---:|
| train_b1_sticky_095.npz:ep1 | substrate_delta_activation_proxy | 482 | 0.0893 | 0.0053 | 1.693 | -0.010 |
| train_b1_sticky_095.npz:ep7 | substrate_delta_activation_proxy | 653 | 0.0379 | 0.0216 | 8.502 | -0.020 |
| train_b1_sticky_095.npz:ep8 | substrate_delta_activation_proxy | 784 | 0.0196 | -0.1165 | 2.252 | -0.001 |
| train_b1_sticky_095.npz:ep13 | substrate_delta_activation_proxy | 763 | 0.0218 | -0.1430 | 3.581 | 0.002 |
| train_b1_sticky_095.npz:ep15 | substrate_delta_activation_proxy | 700 | 0.0299 | 0.0175 | 8.344 | 0.075 |

Phase 14G traces do not store per-step actions. Where action labels are absent, REST-like labels are derived from production activation dynamics (no-input decay vs input rise); this proxy cannot distinguish REST from MOVE. The label source is recorded per trace. Discounting and normalisation figures are derived from the measured reward sequence and GAE recursion.

## 7. Stage D — Learning and retention

Exploration mode: B2

| Seed | Best training max REST run | Qualifying | Recovery events | Recovery reward |
|---|---:|---|---:|---:|
| 0 | 144 | True | 499 | 71.942 |
| 1 | 192 | True | 19 | 1.424 |
| 2 | 128 | True | 367 | 52.186 |

Any training recovery: True
Best training max REST run overall: 192

## 8. Final unassisted deterministic evaluation

| Seed | Intact total | Intact recovery | Zeroed recovery | Local harvest | Gain | Outcome | Held-out totals |
|---|---:|---:|---:|---:|---:|---|---|
| 0 | 87.894 | 0.000 | 0.000 | 87.995 | -0.101 | E | wide_patch=87.894, two_patches=53.199, scarce_patch=59.132 |
| 1 | 87.995 | 0.000 | 0.000 | 87.995 | 0.000 | E | wide_patch=87.995, two_patches=29.676, scarce_patch=34.676 |
| 2 | 55.992 | 0.000 | 0.000 | 87.995 | -32.004 | E | wide_patch=55.992, two_patches=15.192, scarce_patch=20.643 |

Mean intact total: 77.294
Mean intact recovery: 0.000
Mean zeroed recovery: 0.000
Mean local harvest: 87.995
Mean gain over local: -10.702
Mean substrate-dependence gap: 0.000
Any success (all three claims): False

Evaluation uses deterministic argmax, zeroed recurrent state per episode, and no exploration assistance. Conditions include intact, zeroed, permuted, M-ablation, local harvest, and held-out layouts.

## 9. Required classifications

- **POLICY_RETENTION_FAILURE**

## 10. Earliest verified bottleneck and failure type

The earliest verified bottleneck is **POLICY_RETENTION_FAILURE**. Classifications are reported independently; more than one may apply. Measured quantities are the substrate traces, reward sequences, GAE outputs, training histories and deterministic evaluation records. Interpretations are labelled as such in the sections above.

## 11. Does the evidence support changing the agent architecture?

Exploration generated qualifying experience, but the unassisted deterministic policy did not reproduce recovery. The evidence points to a learning/retention problem rather than an inability to construct the substrate state; a larger or better-shaped learning budget for the selected mechanism is justified before changing the environment.

## 12. Are UTD production changes justified?

No production change is justified by this evidence. Recovery thresholds, activation and memory dynamics, payout, harvest reward, regeneration, movement, geometry, observation semantics and the local-harvest baseline were preserved and hashed.

## 13. Next experiment

Hold the exploration mechanism fixed, extend the learning budget, and measure whether the unassisted argmax policy retains recovery. Add a training-time retention probe at each checkpoint, not just at the end.

## 14. Historical comparison

| Experiment | Mean total | Recovery |
|---|---:|---:|
| Phase 14 feedforward PPO | 59.31 | 0.00 |
| Phase 14G final (sticky exploration) | 34.67 | 0.00 |
| Phase 14H recurrent PPO | 87.995 | 0.00 |
| Local harvest | ~88.00 | 0.00 |
| Phase 12D scripted self-return (not learned) | per-agent gain 35.99 | > 0 |

## 15. Integrity

Production files unchanged: True
Changed files: []
External persistence wrapper: absent (no Explorer import in learning or evaluation).
