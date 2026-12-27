"""Write the pre-registered experiment_manifest.json (before episode execution)."""
from __future__ import annotations

from stage6_common import (
    EXPERIMENT_DIR, DATE, EXPERIMENT_ID, GRID_W, GRID_H, PROBE, N_AGENTS,
    INITIAL_RESOURCE, HARVEST_YIELD, IMPULSE_MAGNITUDE, RESOURCE_REGEN_RATE,
    DIRECTIONS, RADII, DWELLS, SEED_CONFIGS, TRAIN_SEEDS, TEST_SEEDS,
    FOLLOW_OFFSETS, DECODER_TIME_OFFSETS, CONDITIONS, CONDITION_DESCRIPTIONS,
    TRAIN_TEST_SPLIT_RULE, write_json,
)

manifest = {
    "artifact": "stage6_experiment_manifest",
    "experiment_id": EXPERIMENT_ID,
    "date": DATE,
    "status": "pre_registered_before_episode_execution",
    "objective": "Independent test of production, persistence, information content, incremental "
                 "information over ordinary environmental observations, and structural dependence "
                 "of interaction-generated UTD substrate traces. Not a receiver-policy training or "
                 "harvesting experiment.",
    "scope_restrictions": [
        "No substrate equation, coefficient, threshold, backend, mod, Stage 5 receiver reward or policy change.",
        "All new files only in results/stage6_substrate_information_content_20261227/.",
        "No historical output overwritten, deleted, renamed or regenerated; no git commit/branch/clean.",
        "Missing/failed episode records are reported explicitly and never treated as zero.",
    ],
    "conditions": {
        "P": {"description": CONDITION_DESCRIPTIONS["P"], "sender_actions": "HARVEST",
              "suppress_agents": [], "resource_depletion": True, "substrate_impulse": True},
        "S": {"description": CONDITION_DESCRIPTIONS["S"], "sender_actions": "HARVEST",
              "suppress_agents": [0], "resource_depletion": True, "substrate_impulse": False},
        "N": {"description": CONDITION_DESCRIPTIONS["N"], "sender_actions": "REST",
              "suppress_agents": [], "resource_depletion": False, "substrate_impulse": False},
    },
    "environment": {
        "production_backend": "accelerated AccelGrid bound via preflight.common.init_production_backend; "
                              "source hash checked by stagec_backend.activate",
        "grid": {"width": GRID_W, "height": GRID_H},
        "n_agents": N_AGENTS,
        "agent_roles": {"0": "interacting sender at target cell; HARVEST (P/S) or REST (N)",
                        "1": "independent receiver/probe fixed at PROBE; REST all steps"},
        "probe": list(PROBE),
        "initial_state": "blank State defaults (A=M=D=B=extent=0, S=0.5, timers/exposures=0), "
                         "resource=100 everywhere (matched across P/S/N and all seeds)",
        "initial_resource": INITIAL_RESOURCE,
        "harvest_yield": HARVEST_YIELD,
        "impulse_magnitude": IMPULSE_MAGNITUDE,
        "resource_regen_rate": RESOURCE_REGEN_RATE,
        "coupling": "make_ma_env('A', coupling=False) => memory_coupling='off', W2 kappas 0; "
                    "core Stage3/ma_env resource regeneration inhibition 1/(1+A+D) and reward "
                    "bookkeeping are unchanged production behavior",
        "interaction": "agent0 HARVEST for dwell steps at fixed target location; then all agents REST "
                       "for 400 follow-up steps; one synchronous grid.integrate per env.step",
        "parameters": {"fixed_production": "JParams defaults unchanged; dt=0.25s; memory qualification "
                                          "10s (40 steps); ramp 5s (20 steps); transport/diffusion stencil radius 1"},
    },
    "design": {
        "unit_of_analysis": "seed (independent interaction configuration); each seed has matched P/S/N episodes",
        "directions": [{"name": n, "vector": list(v)} for n, v in DIRECTIONS],
        "radii": RADII,
        "dwell_durations_steps": DWELLS,
        "n_seed_configs": len(SEED_CONFIGS),
        "train_seeds": TRAIN_SEEDS,
        "test_seeds": TEST_SEEDS,
        "split_rule": TRAIN_TEST_SPLIT_RULE,
        "seed_configs": SEED_CONFIGS,
        "follow_offsets_after_interaction": FOLLOW_OFFSETS,
        "snapshot_times": "initial t=0; post-interaction offset 0 at t=dwell; follow offsets 25,50,100,200,400",
        "decoder_temporal_offsets": DECODER_TIME_OFFSETS,
        "attempted_episodes": len(SEED_CONFIGS) * len(CONDITIONS),
    },
    "recording": {
        "raw_per_episode": "compressed npz with initial state/resource, all 6 post-interaction full "
                           "states (13,32,32), resources, 32-D local probe observations, t/offset arrays",
        "metadata": "seed/config/condition/timing/actions/backend hash and file sha256; failed runs logged",
    },
    "targets": {
        "primary": {
            "name": "T1_substrate_input_presence",
            "definition": "Binary P vs S among matched control interactions: P=1 (substrate impulse/extent "
                          "delivered during HARVEST dwell), S=0 (matched HARVEST dwell with substrate impulse "
                          "withheld via suppress_agents=(0,)); resource depletion and timing matched.",
            "why": "Substrate is the causally isolated difference; local ordinary resource at probe is "
                   "matched and unaffected. Labels are not derived from classifier outputs.",
            "dataset": "48 seeds x 2 episodes (P,S) = 96 episodes; 32 train seeds = 64 train episodes; "
                       "16 test seeds = 32 test episodes; episode is the leakage unit.",
        },
        "secondary_exploratory": [
            {"name": "T2_dwell_duration_among_P", "definition": "Binary dwell=400 vs dwell=200 among P episodes only.",
             "note": "Exploratory; reported with uncertainty, not part of primary endpoint."},
            {"name": "T3_direction_axis_among_P", "definition": "Binary horizontal (E/W) vs vertical (N/S) "
             "direction among P episodes only; diagonal directions excluded.",
             "note": "Exploratory; local spatial substrate pattern target."},
        ],
    },
    "observation_models": {
        "ordinary": "Local production observation resource channel: 5 cells (self,N,S,W,E) normalized resource "
                    "plus normalized probe position, at DECODER_TIME_OFFSETS (5 times); 5*5+2*5=35 values "
                    "(all constant when probe untouched, but retained).",
        "substrate": "Local production observation substrate channels A,M,D,B,S at the same 5 cells and 5 times: "
                     "5 fields x 5 cells x 5 times = 125 values.",
        "combined": "ordinary || substrate (160 features).",
        "matched_substrate_control_D": "Counterfactual matched control substrate from the same seed/config S "
                                       "episode (or N no-interaction episode for background control), paired with "
                                       "the actual episode ordinary features; evaluated by the combined-trained decoder.",
        "no_privileged_inputs": "Decoders receive only the predefined ordinary/substrate feature vectors and labels; "
                                "target/probe location metadata is not an input feature.",
    },
    "decoders": {
        "primary": {"name": "L2_logistic_regression", "implementation": "sklearn LogisticRegression",
                    "hyperparameters": {"C": 1.0, "solver": "lbfgs", "max_iter": 5000, "class_weight": "balanced"},
                    "preprocessing": "StandardScaler fit on training episodes only (no test leakage)."},
        "secondary": [
            {"name": "decision_tree", "hyperparameters": {"max_depth": 4, "min_samples_leaf": 2,
             "random_state": 61001, "class_weight": "balanced"}},
            {"name": "random_forest", "hyperparameters": {"n_estimators": 300, "max_depth": 4,
             "min_samples_leaf": 2, "random_state": 61002, "class_weight": "balanced", "n_jobs": 1}},
        ],
        "feature_sets": ["A_ordinary_only", "B_substrate_only", "C_ordinary_plus_substrate", "D_matched_control"],
        "primary_metric": "Balanced accuracy on held-out test episodes (positive class P).",
        "reported_metrics": ["balanced_accuracy", "accuracy", "AUC", "log_loss", "Brier", "ECE_5bin",
                             "confusion_matrix", "calibration_bins"],
        "uncertainty": "2000 paired bootstrap resamples over the 16 held-out test seeds (resampling seeds "
                       "keeps matched P/S episodes together); 95% percentile CIs; exact/randomization checks.",
    },
    "controls": {
        "C1_substrate_ablation": "Zero substrate features in training and test, refit and evaluate; also "
                                 "post-hoc test-time zeroing of combined model reported separately.",
        "C2_spatial_scrambling": "For each episode, time slice and substrate field, independently randomly "
                                 "permute the 5 spatial cells of the local probe window; retrain and evaluate "
                                 "same pipeline; preserves per-field per-time value multiset, destroys spatial arrangement.",
        "C3_temporal_scrambling": "For each episode, randomly permute the 5 observation time slices of the "
                                  "substrate features jointly across fields/cells; retrain/evaluate; valid because "
                                  "5 ordered follow-up snapshots are present; preserves time-slice multisets, destroys order.",
        "C4_matched_background": "Use substrate features from matched no-interaction N episodes for the same "
                                 "seed/config as counterfactual input to the combined-trained decoder; also compare "
                                 "N substrate distributions and retrain matched-control analysis where class label exists.",
        "C5_label_permutation": "200 random permutations of training labels (episode-level, preserving class counts), "
                                "retrain primary combined logistic decoder, evaluate on unpermuted held-out test; "
                                "empirical p = (1 + #{null >= observed}) / (200 + 1). Also report test-label permutation.",
        "notes": "Controls are not interchangeable; each is reported separately with validity notes. Invalid "
                 "temporal slicing would be marked not applicable rather than approximated.",
    },
    "primary_endpoints_and_decision_rules": {
        "production": {
            "primary_endpoint": "M at interaction cell at post-interaction offset 0 (P vs N paired over 48 seeds).",
            "supporting_endpoints": ["A,D,B,S at interaction cell", "grid sums/maxima of A,M,D,B,S",
                                     "spatial extent counts above thresholds", "P vs S matched control"],
            "statistics": "paired mean/median differences, 95% bootstrap CI over seeds (5000 resamples), "
                          "two-sided/one-sided paired sign-flip permutation p (10000 random sign flips), "
                          "effect size Cohen's dz and proportion positive seeds; Holm correction for secondary fields.",
            "rule_ESTABLISHED": "P-N mean paired difference > 0 with 95% bootstrap CI lower bound > 0, "
                                "one-sided sign-flip p < 0.01, P > N in >=90% seeds, P-S matched contrast "
                                "also CI lower > 0 and p < 0.01, and N/S show no positive trace beyond numeric "
                                "tolerance (max expanded observable fields <= 1e-9).",
            "rule_NOT_ESTABLISHED": "P-N difference <= 0, or upper 95% CI <= 0, or one-sided p >= 0.05, or "
                                    "reproducibility proportion <0.5; or matched P-S contrast fails in the "
                                    "direction of production.",
            "rule_INCONCLUSIVE": "Positive point estimate failing one or more thresholds without meeting "
                                 "NOT_ESTABLISHED failure conditions, or missing/failed episodes make the "
                                 "primary test unavailable.",
        },
        "persistence": {
            "primary_endpoint": "M at interaction cell at final follow-up offset +400 steps (P vs N and vs S).",
            "supporting": "retention ratio relative to offset 0; values at offsets 25,50,100,200,400; spatial extent; "
                          "decay slopes; structural resistance recovery; resource recovery.",
            "rule_supported": "Final M P vs N paired CI lower > 0 and p < 0.01, positive in >=90% seeds, and "
                              "mean retention ratio at +400 >= 0.10.",
            "rule_not_supported": "Final M not above N (upper CI <= 0 or p >= 0.05 or <50% seeds positive) or "
                                  "retention < 0.10.",
            "rule_inconclusive": "Positive but not meeting all thresholds or missing data.",
        },
        "information_content": {
            "primary_endpoint": "Held-out test balanced accuracy of substrate-only (B) primary L2 logistic decoder "
                                "on T1 (P vs S), with AUC/log_loss.",
            "rule_ESTABLISHED": "BA_B > 0.5, 95% bootstrap CI lower > 0.5, permutation p < 0.05, and "
                                "combined/background controls do not explain the result (matched N/S substrate "
                                "control performance <= 0.5 + 1/16 and label-permutation p < 0.05).",
            "rule_NOT_ESTABLISHED": "BA_B <= 0.5, or upper 95% CI <= 0.5, or permutation p >= 0.05.",
            "rule_INCONCLUSIVE": "BA_B > 0.5 but CI includes 0.5 or other criteria missing/differ across decoders "
                                 "without meeting NOT_ESTABLISHED, or missing data.",
        },
        "incremental_information": {
            "primary_endpoint": "Delta_BalancedAccuracy = BA(combined C) - BA(ordinary A) on held-out test seeds "
                                "for primary L2 logistic decoder, plus Delta_log_loss/AUC.",
            "rule_ESTABLISHED": "Delta_BA > 0 with paired bootstrap 95% CI lower > 0; permutation p < 0.05; "
                                "ablation (substrate zeroed) eliminates the gain (ablated BA <= BA_A + 0.05); "
                                "matched background D and N-substrate counterfactual do not show the gain "
                                "(BA_D <= 0.5 + 1/16 or CI includes chance and no significant positive gain); "
                                "primary combined result remains above label-permutation null.",
            "rule_NOT_ESTABLISHED": "Delta_BA <= 0, or upper 95% CI <= 0, or permutation p >= 0.05.",
            "rule_INCONCLUSIVE": "Delta_BA > 0 but fails one or more establishment criteria (e.g. CI includes 0) "
                                 "without meeting NOT_ESTABLISHED, or missing data.",
        },
        "structural_attribution": {
            "primary_endpoint": "Performance drop from real combined substrate to scrambled substrate under "
                                "C2 spatial and/or C3 temporal scrambling, retrained/evaluated identically on test seeds.",
            "rule_ESTABLISHED": "At least one pre-registered scrambling control yields positive drop "
                                "(BA_real - BA_scrambled > 0) with paired bootstrap 95% CI lower > 0 and "
                                "Holm-adjusted permutation p < 0.05 across the two scramble controls, while "
                                "ablation confirms trace dependence.",
            "rule_NOT_ESTABLISHED": "Neither scrambling control yields a positive significant drop (drops <= 0 "
                                    "or CIs include 0 with p >= 0.05), so information is not shown to depend on "
                                    "spatial/temporal arrangement beyond preserved marginals.",
            "rule_INCONCLUSIVE": "At least one scramble is positive but fails significance/CI/Holm or cannot be "
                                 "validly evaluated due to missing data.",
        },
    },
    "behavioural_utility_scope": "NOT TESTED. No receiver policy is trained, evaluated or rewarded in Stage 6. "
                                 "Successful decoding is not interpreted as behavioural utility, awareness, "
                                 "biological memory or cognition.",
    "statistical_notes": {
        "multiple_comparisons": "Holm correction within the two-scramble structural family and within secondary "
                                "production field families; primary endpoint families are single prespecified tests.",
        "exploratory_vs_confirmatory": "T1 and the four primary verdict endpoints are confirmatory; T2/T3 decoder "
                                       "targets and secondary fields/models are exploratory and labelled.",
        "failed_runs": "All attempted episodes are logged; missing/failed records are excluded with explicit counts "
                       "and cannot silently become zeros.",
        "thresholds_and_tuning": "Decoder hyperparameters and decision rules fixed in this manifest before execution; "
                                 "no threshold tuning on held-out data.",
    },
    "pre_execution_backend_identity_note": "Exact active AccelGrid SHA-256 recorded in run_log.json at execution time; "
                                           "source_inventory records frozen file hashes.",
}

write_json(EXPERIMENT_DIR / "experiment_manifest.json", manifest)
print("wrote experiment_manifest.json with", len(SEED_CONFIGS), "seeds and", len(SEED_CONFIGS) * 3, "planned episodes")
