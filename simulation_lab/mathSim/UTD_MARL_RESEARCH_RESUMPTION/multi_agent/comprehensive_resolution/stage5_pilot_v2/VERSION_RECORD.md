# Stage 5 Pilot v2 Versioned Record

This file records every pilot configuration change, reason, expected effect, observed outcome, and retained consequence. It is additive and does not modify original Stage 5 artifacts.

## v2.0 - initial corrective pilot

| Item | Value |
|---|---|
| Version | `stage5_pilot_v2.0` |
| Conditions | `UTD_RAW`, `SCALAR`, `BLIND`, `SCRAMBLED`, `SCRAMBLED_RANDOM`, `PRIVILEGED`, `UTD_RAW_ORIG_NORM`, `SCALAR_ORIG_NORM` |
| Seeds | `952001, 952002, 952003` |
| Reward modes | `original`, `target_harvest_only` |
| Interventions | `V2-I1` target-only harvest reward; `V2-I2` log preprocessing with identity scaler |
| Held-out validation | C1v-C8v by central reflection `(x,y)->(31-x,31-y)`; snapshots SHA-256 `915408a2ef111578bca8c4a28c7ce07f1f4d52a8d08330f80769dd50adc88b80` |
| Retained consequence | Pilot 1 functional isolation passed for reward and observation interfaces; Pilot 2 exploratory learning failed under sparse target-only reward (0/8 validation discoveries for PRIVILEGED, UTD_RAW, SCALAR, BLIND at 24 episodes) |

## v2.1 - added dense target-approach credit assignment

| Item | Value |
|---|---|
| Version | `stage5_pilot_v2.1` |
| Change | Added `V2-I3` potential-based target-distance shaping `r_shape = 0.10*(d_pre - d_post)`; new reward mode `target_harvest_shaped` |
| Reason | Pilot 2 under v2.0 showed that removing off-target harvest reward left no dense target-approach signal; even PRIVILEGED with explicit target delta failed at 24 episodes (objective 8.00, 0/8 discoveries). This is a credit-assignment/exploration blocker, not an observation-information result. |
| Expected effect | Dense target-approach credit should allow conditions with target-direction information to learn navigation while preserving target-only harvest reward; BLIND/SCRAMBLED controls should not gain a systematic target-navigation advantage on held-out reflected configs. |
| Coefficient selection | Exploratory PRIVILEGED sweep at 24 episodes: c=0.10 gave val objective 35.93, 2/8 discoveries, 99.75 at-target steps; c=0.25/0.50/1.00 did not improve further. c=0.10 retained as smallest tested coefficient with target-directed behavior. |
| Retained consequence | Pilot 2 confirmed PPO learning capability for PRIVILEGED (target-directed movement, oscillation around target); exploratory 48-episode SCALAR began target-directed harvesting (1/8 validation configs); UTD_RAW still failed at 48 episodes. Final matched 24-episode Pilot 3 uses v2.1 across 3 seeds and 6 conditions with held-out validation. |
| Final outcome | See `STAGE5_PILOT_EXECUTION_REPORT.md`, `STAGE5_PILOT_STATISTICS.json`, and `STAGE5_MEGA_RUN_READINESS.md`. |

## Protected evidence

Original Stage 5 implementation, results, report, statistics, and integrity manifest were not modified. Original report and manifest SHA-256 values are verified unchanged by `scripts/stage5_pilot_v2_tests.py` and `STAGE5_PILOT_INTEGRITY_MANIFEST.json`.
