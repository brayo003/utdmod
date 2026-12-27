"""Write the pre-registered experiment_manifest.json (before episode execution/training)."""
from __future__ import annotations

import json
from pathlib import Path

from stage7_common import (  # we'll create this next
    EXPERIMENT_DIR, DATE, RAW_DIR, EPISODE_DIR, SEED_CONFIGS, SEED_BY_ID, CONDITIONS,
    FOLLOW_OFFSETS, DECODER_TIME_OFFSETS, STATE_ATTRS, STATE_INDEX,
    OBS_FIELDS, PRODUCED_STATE_FIELDS, DIAGNOSTIC_FIELDS,
    substrate_features_from_obs, ordinary_features_from_obs, read_json, write_json,
    sha256_file,
)
from stage7_task_specification import TASK, EXPERIMENT_MANIFEST as TM, TRAIN_SEEDS_7, TEST_SEEDS_7, ORDINARY_BA_EXPECTED, SUBSTRATE_BA_EXPECTED
from stage7_receiver_specification import ARMS, MLP_INPUT_DIM, MLP_HIDDEN_DIMS, MLP_LEARNING_RATE, MLP_EPOCHS, MLP_BATCH_SIZE, MLP_RANDOM_STATE, MLP_DROPOUT, DECISION_TASK, ExperimentalArm

manifest = dict(
    artifact="stage7_experiment_manifest",
    experiment_id="stage7_independent_receiver_information_utility_20261227",
    date=DATE,
    status="pre_registered_before_episode_execution_and_training",
    objective="Independent test of whether an receiver given ordinary environmental observations plus interaction-generated substrate information achieves better held-out decision performance than an otherwise identical receiver given ordinary observations alone. Does not train or evaluate a receiver policy for harvesting; tests causal information use.",
    scope_restrictions=[
        "No substrate equation, coefficient, threshold, backend, mod, Stage 5 receiver reward or policy change.",
        "All new files only in results/stage7_independent_receiver_information_utility_20261227/.",
        "No historical output overwritten, deleted, renamed or regenerated; no git commit/branch/clean.",
        "Missing/failed episode records are reported explicitly and never treated as zero.",
        "Stage 6 directory preserved read-only; all Stage 6 verdicts remain as-vested.",
    ],
    conditions={
        "P": dict(
            description="interaction present: agent0 HARVEST at target for dwell steps; substrate impulse+extent delivered; resource depleted.",
            sender_actions="HARVEST",
            suppress_agents=[],
            resource_depletion=True,
            substrate_impulse=True,
        ),
        "S": dict(
            description="matched control interaction: agent0 HARVEST at target for dwell steps; substrate impulse withheld via suppress_agents=(0,); resource depletion occurs.",
            sender_actions="HARVEST",
            suppress_agents=[0],
            resource_depletion=True,
            substrate_impulse=False,
        ),
        "N": dict(
            description="interaction absent: agent0 REST at target for dwell steps; no resource depletion and no substrate input.",
            sender_actions="REST",
            suppress_agents=[],
            resource_depletion=False,
            substrate_impulse=False,
        ),
    },
    environment=dict(
        production_backend="accelerated AccelGrid via preflight.common.init_production_backend; source hash checked.",
        grid=dict(width=32, height=32),
        n_agents=2,
        agent_roles={
            "0": "interacting sender at target cell; HARVEST (P/S) or REST (N)",
            "1": "independent receiver/probe fixed at PROBE; observes and decides",
        },
        probe=list((16, 16)),
        initial_state="blank State defaults (A=M=D=B=extent=0, S=0.5, timers/exposures=0), resource=100 everywhere (matched across P/S/N and all seeds)",
        initial_resource=100.0,
        harvest_yield=0.1,
        impulse_magnitude=0.12,
        resource_regen_rate=0.02,
        coupling="make_ma_env('A', coupling=False) => memory_coupling='off', W2 kappas 0; core Stage3/ma_env resource regeneration inhibition 1/(1+A+D) and reward bookkeeping are unchanged production behavior",
        interaction="agent0 HARVEST for dwell steps at fixed target location; then all agents REST for 400 follow-up steps; one synchronous grid.integrate per env.step",
        parameters=dict(fixed_production="JParams defaults unchanged; dt=0.25s; memory qualification 10s (40 steps); ramp 5s (20 steps); transport/diffusion stencil radius 1"),
    ),
    design=dict(
        unit_of_analysis="seed (independent interaction configuration); each seed has matched P/S/N episodes",
        directions=[{"name": n, "vector": list(v)} for n, v in DIRECTIONS] if 'DIRECTIONS' in dir() else [],
        radii=[2, 3, 4],
        dwell_durations_steps=[200, 400],
        n_seed_configs=len(SEED_CONFIGS),  # 48 from stage6
        train_seeds=sorted(TRAIN_SEEDS_7),  # 34 seeds (32 train + 2 extra)
        test_seeds=sorted(TEST_SEEDS_7),  # 16 seeds
        split_rule="Per direction, held-out test configurations are (radius=2,dwell=200) and (radius=4,dwell=400); all other (radius,dwell) combinations are training. Test seeds/configs are never used for fitting or feature scaling.",
        seed_configs=[c for c in SEED_CONFIGS],  # the 48 stage6 configs
        follow_offsets_after_interaction=FOLLOW_OFFSETS,
        decoder_temporal_offsets=DECODER_TIME_OFFSETS,
        attempted_episodes=len(TRAIN_SEEDS_7) * 3 + len(TEST_SEEDS_7) * 2,  # rough: train gets 3 per seed, test gets 2 (P+S)
    ),
    recording=dict(
        raw_per_episode="compressed npz with initial state/resource, all 6 post-interaction full states (13,32,32), resources, 32-D local probe observations at 5 decoder time offsets (0,50,100,200,400), t/offset arrays, condition, target, dwell",
        metadata="seed/config/condition/timing/actions/probabilities and ground-truth labels; failed runs logged; sha256 of each npz vs metadata",
    ),
    targets=dict(
        primary="T1_behavioral_prediction",
        definition="Binary prediction: P=1 (substrate impulse+extent present during matched HARVEST dwell) vs S=0 (matched HARVEST dwell, substrate impulse withheld); receiver predicts condition from observation sequence. The task is exactly the T1 substrate information test from Stage 6, now applied to an independent receiver's decision performance. Labels are not derived from classifier outputs; they are the ground-truth condition from the episode.",
        why="This is the exact information target established in Stage 6: the substrate channel (A,M,D,B,S) distinguishes P from S while ordinary local observations (resource_norm + position) are matched and constant (probe resource_norm = 1.0 in all conditions). If the independent receiver can surpass chance (BA > 0.5) with substrate and fail without it, this connects Stage 6's information result to a behavioral consequence.",
        dataset="64 train episodes (34 train seeds × 1-3 configs) + 32 test episodes (16 test seeds × P/S), leakage prevented by seed/config disjointness.",
    ),
    observation_models=dict(
        ordinary="Local production observation resource_norm channel: 5 cells (self,N,S,W,E) normalized resource plus normalized probe position, at DECODER_TIME_OFFSETS (5 times); 5×7=35 values per time, or 175 total if independent per time; all constant when probe untouched but retained. Per Stage 6, ordinary-only BA = 0.5 on T1.",
        substrate="Local production observation substrate channels A,M,D,B,S at the same 5 cells and 5 times: 5 fields × 5 cells × 5 times = 125 values per time, or 625 total across 5 times. Per Stage 6, substrate-only BA = 1.0 on T1.",
        combined="ordinary || substrate (35 + 125 = 160 values per time × 5 times = 800 features, or a reduced dimensionality if feature selection/applied). Per Stage 6, combined BA = 1.0 on T1; ΔBA vs ordinary = +0.5.",
        no_privileged_inputs="Decoders/receivers receive only the predefined ordinary/substrate feature vectors and labels; target/probe location metadata is not an input feature. The condition label is never exposed during training.",
    ),
    decoders=dict(
        primary="L2_logistic_regression (already validated in Stage 6; serves as oracle/reference)",
        secondary="MLP (multi-layer perceptron) as specified in stage7_receiver_specification.py; the independent receiver architecture; identical across arms A-D with only substrate access differing; E (oracle) is excluded from training",
        feature_sets=["A_ordinary_only", "B_substrate_only", "C_ordinary_plus_substrate", "D_ordinary_plus_shuffled_substrate"],
        primary_metric="Balanced accuracy on held-out test episodes (positive class P).",
        reported_metrics=["balanced_accuracy", "accuracy", "auc", "log_loss", "brier", "ece_5bin", "confusion_matrix", "calibration_bins"],
        uncertainty="2000 paired bootstrap resamples over the 16 held-out test seeds (resampling seeds keeps matched P/S episodes together); 10000 paired sign-flip permutation p; exact randomization checks.",
    ),
    controls=dict(
        C1_substrate_ablation="Zero substrate features in training and test, refit and evaluate; also post-hoc test-time zeroing of combined model reported separately.",
        C2_spatial_scrambling="For each episode, independently randomly permute the 5 spatial cells of the local probe window per field and time; retrain and evaluate same pipeline; preserves per-field per-time value multiset, destroys spatial arrangement. (Stage 6 found spatial scrambling preserves BA=1.0; this is a validity check, not necessarily a negative control for this task.)",
        C3_temporal_scrambling="For each episode, randomly permute the 5 observation time slices of the substrate features jointly across cells/fields; retrain/evaluate; valid because 5 ordered follow-up snapshots are present; preserves time-slice multisets, destroys order.",
        C4_matched_background="Use substrate features from matched no-interaction N episodes for the same seed/config as counterfactual input to the combined-trained decoder; also compare N substrate distributions and retrain matched-control analysis where class label exists.",
        C5_label_permutation="200 random permutations of training labels (episode-level, preserving class counts), retrain primary model, evaluate on unpermuted held-out test; empirical p = (1 + #{null >= observed}) / (200 + 1). Also report test-label permutation.",
        notes="Controls are not interchangeable; each is reported separately with validity notes. Invalid temporal slicing would be marked not applicable rather than approximated.",
    ),
    primary_endpoints_and_decision_rules=dict(
        primary_endpoint="paired_difference_B_minus_A_heldout_BA",
        # The primary endpoint is the difference in held-out balanced accuracy between arm B
        # (substrate-informed receiver) and arm A (ordinary-only receiver), aggregated across
        # the 16 held-out test seeds, with bootstrap 95% CI and paired sign-flip permutation test.
        # Positive ΔBA → B improves over A.
        statistics="paired mean/median differences, 95% bootstrap CI over 16 test seeds (2000 resamples), two-sided/one-sided paired sign-flip permutation p (10000 random sign flips), effect size (Cohen's dz), proportion of positive seeds; Holm correction for secondary family (3 contrasts: B-A, B-C, B-D).",
        rule_ESTABLISHED="bootstrapped_95ci_lower > 0 and paired_signflip_p_one_sided < 0.01 and proportion_positive_seeds >= 0.90",
        rule_NOT_ESTABLISHED="bootstrapped_95ci_upper <= 0 or paired_signflip_p_one_sided >= 0.05 or proportion_positive_seeds < 0.5",
        rule_INCONCLUSIVE="Positive point estimate failing one or more establishment thresholds without meeting NOT_ESTABLISHED failure conditions, or missing/failed episodes make the primary test unavailable.",

        secondary_endpoints=dict(
            b_vs_c_delta="ΔBA between B and C (ablation); expected positive and large (C BA ≈ 0.5 if substrate is causal).",
            b_vs_d_delta="ΔBA between B and D (shuffled substrate); expected small/non‑significant if the key information is in per-field magnitude rather than spatial/temporal arrangement.",
            b_vs_e_ceil="BA of oracle E (privileged); expected ≈ 1.0; establishes performance ceiling.",
            ablation_ba="BA of arm C (ablated substrate); expected ≈ 0.5.",
            ordinary_ba="BA of arm A (ordinary only); expected ≈ 0.5.",
        ),
        multiple_comparison_corrections="Holm correction within the three-secondary-contrast family (B-A, B-C, B-D); primary endpoint is a single prespecified test without Holm correction.",

        behavioural_utility_scope="NOT TESTED. No receiver policy is trained, evaluated or rewarded in order to establish behavioural utility beyond the information connection. Successful decoding is not interpreted as behavioural utility, awareness, biological memory or cognition. Stage 5's LEARNING_FAILURE_PERSISTS / EXPLOITATION_NOT_DEMONSTRATED and Gate C NOT PASSED remain unchanged.",
    ),
    behavioural_utility_scope="NOT TESTED. No receiver policy is trained, evaluated or rewarded in order to establish behavioural utility beyond the information connection. Successful decoding is not interpreted as behavioural utility, awareness, biological memory or cognition.",

    pre_execution_backend_identity_note="Exact active AccelGrid SHA-256 recorded in run_log.json at execution time; source_inventory records frozen file hashes.",

    # Pre-registered validation gates (must pass before training):
    validation_gates=dict(
        ordinary_ba_reproduced=dict(
            checks="Load Stage 6 decoder_results.json; verify T1_logistic_A_ordinary_only BA ≈ 0.5",
            expected=float(ORDINARY_BA_EXPECTED),
        ),
        substrate_ba_reproduced=dict(
            checks="Load Stage 6 decoder_results.json; verify T1_logistic_B_substrate_only BA ≈ 1.0",
            expected=float(SUBSTRATE_BA_EXPECTED),
        ),
        dataset_available=dict(
            checks="RAW_DIR/dataset_T1.npz exists and is loadable; RAW_DIR/decoder_predictions.json exists",
            expected=True,
        ),
    ),
)

write_json(EXPERIMENT_DIR / "experiment_manifest.json", manifest)
print("wrote experiment_manifest.json")
