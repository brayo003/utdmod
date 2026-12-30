package com.utdmod.marl.phase4;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Versioned Phase 4 contracts and task/condition metadata. No production schema is changed. */
public final class Phase4Contracts {
    public static final String IMPLEMENTATION_VERSION = "utd-marl-phase4-v1";
    public static final String OBS_SCHEMA_ID = "utd-phase4-agent-obs-v1";
    public static final String ACTION_SCHEMA_ID = "utd-phase4-action-v1";
    public static final String TELEMETRY_SCHEMA_ID = "utd-phase4-telemetry-v1";
    public static final String MODEL_SCHEMA = "utd-marl-phase4-model-v1";
    public static final int ORDINARY_DIM = 4;
    public static final int SUBSTRATE_DIM = 6;
    public static final int FULL_DIM = ORDINARY_DIM + SUBSTRATE_DIM;
    public static final int ACTION_DIM = 3;

    /** Ordinary feature contract. */
    public static final String[] ORDINARY_FEATURES = {
        "role_is_receiver", "phase_norm", "public_cue_a", "public_noise"
    };

    /** Compact substrate feature contract: 5 chunks x (activation, memory), from production adapter order. */
    public static final String[] SUBSTRATE_FEATURES = {
        "self_activation", "self_memory",
        "west_activation", "west_memory",
        "east_activation", "east_memory"
    };

    /** Production MinecraftObservation block order is SELF,N,S,W,E. */
    public static final int[] PRODUCTION_BLOCK_INDEX = {0, 1, 2, 3, 4};

    public static final List<String> TASKS = List.of("A", "B", "C", "D", "E");

    /** Training conditions A-D plus evaluation-only negative controls. */
    public static final List<String> TRAINING_CONDITIONS = List.of(
        "A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION");
    public static final List<String> EVALUATION_CONDITIONS = List.of(
        "A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION",
        "C_CLEARED", "C_SHUFFLED", "C_IRRELEVANT", "C_DELAYED", "C_WRONG");

    public static final Map<String, String> CONDITION_SEMANTICS = new LinkedHashMap<>();
    static {
        CONDITION_SEMANTICS.put("A_BASELINE",
            "Producer activity executes through production seam, but receiver observation has ordinary features only (no substrate slice).");
        CONDITION_SEMANTICS.put("B_SHARED",
            "Producer activity executes through production seam; receiver observes compact published Java substrate features plus ordinary features.");
        CONDITION_SEMANTICS.put("C_ABLATION",
            "Same full observation width as B, but production contribution service is called with enabled=false (pathway removed); published substrate remains baseline.");
        CONDITION_SEMANTICS.put("D_INTERVENTION",
            "Producer action is replaced by a controlled production-seam contribution at the task-designated site (oracle sufficiency intervention); receiver observes full substrate.");
        CONDITION_SEMANTICS.put("C_CLEARED",
            "Contribution executes normally, but receiver substrate observation slice is zeroed (retrieval/observation removed).");
        CONDITION_SEMANTICS.put("C_SHUFFLED",
            "Contribution executes normally, but receiver observes substrate sampled from an independent mismatched scenario/history.");
        CONDITION_SEMANTICS.put("C_IRRELEVANT",
            "Contribution executes normally, but receiver observes fixed constant substrate features independent of contribution and hidden task state.");
        CONDITION_SEMANTICS.put("C_DELAYED",
            "Producer contribution is delayed until after the receiver decision; receiver observes no timely contribution.");
        CONDITION_SEMANTICS.put("C_WRONG",
            "Producer contribution executes through production seam at the wrong/sham site (opposite of the task-designated site).");
    }

    public static final String[] ACTIONS_A_C = {"NOOP", "CHOOSE_0", "CHOOSE_1"};
    public static final String[] ACTIONS_B = {"NOOP", "STAY", "EVACUATE"};
    public static final String[] ACTIONS_D = {"NOOP", "RELAY_0", "RELAY_1"};
    public static final String[] ACTIONS_D_DECIDER = {"NOOP", "CHOOSE_0", "CHOOSE_1"};
    public static final String[] ACTIONS_E = {"NOOP", "INVESTIGATE", "RETURN"};

    public static String[] actionNames(String task, int phase) {
        switch (task) {
            case "A": case "C": return ACTIONS_A_C;
            case "B": return ACTIONS_B;
            case "D": return phase == 0 ? ACTIONS_D : ACTIONS_D_DECIDER;
            case "E": return ACTIONS_E;
            default: throw new IllegalArgumentException("unknown task " + task);
        }
    }

    public static String activeAgent(String task, int phase) {
        if ("D".equals(task)) return phase == 0 ? "A1" : "A2";
        return "B";
    }

    public static boolean usesContribution(String condition) {
        return !"C_ABLATION".equals(condition);
    }

    public static boolean observesSubstrate(String condition) {
        return !"A_BASELINE".equals(condition);
    }

    public static double[] clampFinite(double[] values, int expected) {
        if (values == null || values.length != expected) {
            throw new IllegalArgumentException("expected " + expected + " features");
        }
        for (double v : values) if (!Double.isFinite(v)) throw new IllegalArgumentException("non-finite feature");
        return values;
    }

    public static Map<String, Object> descriptor() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("implementation_version", IMPLEMENTATION_VERSION);
        m.put("observation_schema_id", OBS_SCHEMA_ID);
        m.put("action_schema_id", ACTION_SCHEMA_ID);
        m.put("telemetry_schema_id", TELEMETRY_SCHEMA_ID);
        m.put("ordinary_dimension", ORDINARY_DIM);
        m.put("substrate_dimension", SUBSTRATE_DIM);
        m.put("full_dimension", FULL_DIM);
        m.put("action_dimension", ACTION_DIM);
        m.put("ordinary_feature_names", Arrays.asList(ORDINARY_FEATURES));
        m.put("substrate_feature_names", Arrays.asList(SUBSTRATE_FEATURES));
        m.put("tasks", TASKS);
        m.put("training_conditions", TRAINING_CONDITIONS);
        m.put("evaluation_conditions", EVALUATION_CONDITIONS);
        m.put("condition_semantics", CONDITION_SEMANTICS);
        m.put("actions", Map.of(
            "A_C", Arrays.asList(ACTIONS_A_C),
            "B", Arrays.asList(ACTIONS_B),
            "D_relay", Arrays.asList(ACTIONS_D),
            "D_decider", Arrays.asList(ACTIONS_D_DECIDER),
            "E", Arrays.asList(ACTIONS_E)));
        return m;
    }

    private Phase4Contracts() {}
}
