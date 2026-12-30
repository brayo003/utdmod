package com.utdmod.marl.phase4corrective;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Corrective Phase 4 contracts. Observation feature and action semantics are unchanged from
 * Phase 4 (so frozen Phase 4 Task D policies can be reused without reinterpretation), but
 * implementation/telemetry/conditions are versioned separately. No production schema changes.
 */
public final class CorrectiveContracts {
    public static final String IMPLEMENTATION_VERSION = "utd-marl-phase4-corrective-v1";
    public static final String OBS_SCHEMA_ID = "utd-phase4-agent-obs-v1";
    public static final String ACTION_SCHEMA_ID = "utd-phase4-action-v1";
    public static final String TELEMETRY_SCHEMA_ID = "utd-phase4-corrective-telemetry-v1";
    public static final String MODEL_SCHEMA = "utd-marl-phase4-corrective-model-v1";
    public static final int ORDINARY_DIM = 4;
    public static final int SUBSTRATE_DIM = 6;
    public static final int FULL_DIM = ORDINARY_DIM + SUBSTRATE_DIM;
    public static final int ACTION_DIM = 3;

    public static final String[] ORDINARY_FEATURES = {
        "role_is_receiver", "phase_norm", "public_cue_a", "public_noise"
    };
    public static final String[] SUBSTRATE_FEATURES = {
        "self_activation", "self_memory",
        "west_activation", "west_memory",
        "east_activation", "east_memory"
    };

    public static final List<String> TASKS = List.of("D", "E");

    public static final List<String> TASK_D_CONDITIONS = List.of(
        "B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
        "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT");

    public static final List<String> TASK_E_CONDITIONS = List.of(
        "B_SHARED", "E_WRONG_MATCHED", "E_ABLATION", "E_CLEARED",
        "E_DELAYED", "E_IRRELEVANT", "E_ABSENT");

    public static final Map<String, String> CONDITION_SEMANTICS = new LinkedHashMap<>();
    static {
        CONDITION_SEMANTICS.put("B_SHARED",
            "Correct source and correct relay (D) / correct source (E); receiver observes compact published Java substrate.");
        CONDITION_SEMANTICS.put("D_SOURCE_WRONG",
            "A0 source contribution at opposite site; A1 relay propagation at the action-selected relay site unchanged.");
        CONDITION_SEMANTICS.put("D_RELAY_WRONG",
            "A0 source contribution at correct site; A1 relay contribution at opposite of the action-selected relay site.");
        CONDITION_SEMANTICS.put("D_BOTH_WRONG",
            "A0 source at opposite site and A1 relay contribution at opposite relay site; timing/count/magnitude matched.");
        CONDITION_SEMANTICS.put("C_ABLATION",
            "Contribution service called with enabled=false; full observation width; baseline zero substrate.");
        CONDITION_SEMANTICS.put("C_RELAY_CLEARED",
            "Correct source and A1 observation timing; relay contribution executes normally; A2 receiver substrate slice zeroed.");
        CONDITION_SEMANTICS.put("C_RELAY_DELAYED",
            "Correct source; relay contribution with matching count/magnitude/timing executed only after the A2 decision.");
        CONDITION_SEMANTICS.put("C_RELAY_IRRELEVANT",
            "Correct source; A1 relay contribution is symmetric across both relay sites with matched total impulse, independent of action/hidden bit.");
        CONDITION_SEMANTICS.put("E_WRONG_MATCHED",
            "Event-present contribution placed at the mirrored sham site (2d,0), equal distance d from receiver (d,0), symmetric candidate window; d0 is co-located degenerate.");
        CONDITION_SEMANTICS.put("E_ABLATION",
            "Contribution service called with enabled=false for event-present episodes; full observation width.");
        CONDITION_SEMANTICS.put("E_CLEARED",
            "Correct source contribution executes normally; receiver substrate observation slice zeroed.");
        CONDITION_SEMANTICS.put("E_DELAYED",
            "Correct event-present source contribution delayed until after the receiver decision.");
        CONDITION_SEMANTICS.put("E_IRRELEVANT",
            "Correct source contribution executes normally; receiver observes fixed constant substrate vector independent of contribution/state.");
        CONDITION_SEMANTICS.put("E_ABSENT",
            "No event contribution call is made for any episode; event label/action space/reward unchanged.");
    }

    public static final String[] ACTIONS_D = {"NOOP", "RELAY_0", "RELAY_1"};
    public static final String[] ACTIONS_D_DECIDER = {"NOOP", "CHOOSE_0", "CHOOSE_1"};
    public static final String[] ACTIONS_E = {"NOOP", "INVESTIGATE", "RETURN"};

    public static String[] actionNames(String task, int phase) {
        if ("D".equals(task)) return phase == 0 ? ACTIONS_D : ACTIONS_D_DECIDER;
        if ("E".equals(task)) return ACTIONS_E;
        throw new IllegalArgumentException("unknown task " + task);
    }

    public static String activeAgent(String task, int phase) {
        if ("D".equals(task)) return phase == 0 ? "A1" : "A2";
        return "B";
    }

    public static List<String> conditionsFor(String task) {
        if ("D".equals(task)) return TASK_D_CONDITIONS;
        if ("E".equals(task)) return TASK_E_CONDITIONS;
        throw new IllegalArgumentException("unknown task " + task);
    }

    public static boolean usesContribution(String condition) {
        return !("C_ABLATION".equals(condition) || "E_ABLATION".equals(condition));
    }

    public static boolean observesSubstrate(String condition) {
        return !"A_BASELINE".equals(condition);
    }

    public static Map<String, Object> descriptor() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("implementation_version", IMPLEMENTATION_VERSION);
        m.put("observation_schema_id", OBS_SCHEMA_ID);
        m.put("action_schema_id", ACTION_SCHEMA_ID);
        m.put("telemetry_schema_id", TELEMETRY_SCHEMA_ID);
        m.put("model_schema", MODEL_SCHEMA);
        m.put("ordinary_dimension", ORDINARY_DIM);
        m.put("substrate_dimension", SUBSTRATE_DIM);
        m.put("full_dimension", FULL_DIM);
        m.put("action_dimension", ACTION_DIM);
        m.put("ordinary_feature_names", Arrays.asList(ORDINARY_FEATURES));
        m.put("substrate_feature_names", Arrays.asList(SUBSTRATE_FEATURES));
        m.put("tasks", TASKS);
        m.put("task_d_conditions", TASK_D_CONDITIONS);
        m.put("task_e_conditions", TASK_E_CONDITIONS);
        m.put("condition_semantics", CONDITION_SEMANTICS);
        m.put("task_d_geometry", Map.of(
            "hub", List.of(0, 0),
            "site_0", List.of(-1, 0),
            "site_1", List.of(1, 0),
            "relay_site_0", List.of(10, 0),
            "relay_decider", List.of(11, 0),
            "relay_site_1", List.of(12, 0),
            "relay_irrelevant_split_counts", Map.of("r0", 2, "r1", 2),
            "producer_substeps", 5,
            "a1_relay_steps", 4,
            "inter_phase_advance", 2));
        m.put("task_e_geometry", Map.of(
            "source_chunk", List.of(0, 0),
            "receiver_chunk_formula", "(distance,0)",
            "sham_chunk_formula", "(2*distance,0)",
            "candidate_window_formula", "x=-1..2*distance+1 at z=0",
            "distances", List.of(0, 1, 2, 3),
            "producer_substeps", 5,
            "d0_note", "co-located degenerate: correct source and receiver both (0,0); distinct zero-distance sham impossible"));
        m.put("actions", Map.of(
            "D_relay", Arrays.asList(ACTIONS_D),
            "D_decider", Arrays.asList(ACTIONS_D_DECIDER),
            "E", Arrays.asList(ACTIONS_E)));
        return m;
    }

    private CorrectiveContracts() {}
}
