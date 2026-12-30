package com.utdmod.marl.taskd;

import net.minecraft.util.math.ChunkPos;

import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Frozen corrected Phase 4 Task D production contract. Observation and action semantics are
 * unchanged from the frozen Phase 4 model contract so historical checkpoints remain read-only
 * and deployable without reinterpretation.
 */
public final class TaskDContract {
    public static final String IMPLEMENTATION_VERSION = "utd-marl-phase6-taskd-v1";
    public static final String OBS_SCHEMA_ID = "utd-phase4-agent-obs-v1";
    public static final String ACTION_SCHEMA_ID = "utd-phase4-action-v1";
    public static final String TELEMETRY_SCHEMA_ID = "utd-phase6-taskd-telemetry-v1";
    public static final String MODEL_SCHEMA = "utd-marl-phase4-model-v1";
    public static final String MODEL_TYPE = "mlp_tanh_linear_softmax";

    public static final int ORDINARY_DIM = 4;
    public static final int SUBSTRATE_DIM = 6;
    public static final int FULL_DIM = ORDINARY_DIM + SUBSTRATE_DIM;
    public static final int ACTION_DIM = 3;

    public static final String[] ORDINARY_FEATURES = {
        "role_is_receiver", "phase_norm", "public_cue_a", "public_noise"
    };
    public static final String[] SUBSTRATE_FEATURES = {
        "self_activation", "self_memory", "west_activation", "west_memory",
        "east_activation", "east_memory"
    };

    public static final ChunkPos HUB = new ChunkPos(0, 0);
    public static final ChunkPos SITE_0 = new ChunkPos(-1, 0);
    public static final ChunkPos SITE_1 = new ChunkPos(1, 0);
    public static final ChunkPos RELAY_SITE_0 = new ChunkPos(10, 0);
    public static final ChunkPos RELAY_DECIDER = new ChunkPos(11, 0);
    public static final ChunkPos RELAY_SITE_1 = new ChunkPos(12, 0);

    public static final int PRODUCER_SUBSTEPS = 5;
    public static final int CONTRIB_COUNT = 4;
    public static final int RELAY_STEPS = 4;
    public static final int RELAY_IRRELEVANT_COUNT_PER_SITE = 2;
    public static final int INTER_PHASE_ADVANCE = 2;
    public static final int TICK_STEP = 5;

    public static final double PER_UNIT_IMPULSE = 0.02;
    public static final int MAX_UNITS = 16;
    public static final double MAX_IMPULSE_PER_CALL = 0.32;

    public static final String[] ACTIONS_RELAY = {"NOOP", "RELAY_0", "RELAY_1"};
    public static final String[] ACTIONS_DECIDER = {"NOOP", "CHOOSE_0", "CHOOSE_1"};

    public static final List<String> CONDITIONS = Collections.unmodifiableList(Arrays.asList(
        "B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
        "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT"
    ));

    public static final List<ChunkPos> CANDIDATE_CHUNKS = Collections.unmodifiableList(Arrays.asList(
        SITE_0, HUB, SITE_1, RELAY_SITE_0, RELAY_DECIDER, RELAY_SITE_1
    ));

    public static final Map<String, String> CONDITION_SEMANTICS;
    static {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("B_SHARED", "Correct source and correct relay; receiver observes compact published Java substrate.");
        m.put("D_SOURCE_WRONG", "Producer source contribution at opposite site; relay follows A1 action.");
        m.put("D_RELAY_WRONG", "Correct producer source; relay contribution at opposite of action-selected relay site.");
        m.put("D_BOTH_WRONG", "Producer source at opposite site and relay at opposite relay site; timing/count/magnitude matched.");
        m.put("C_ABLATION", "Contribution calls disabled; full observation width; zero baseline substrate.");
        m.put("C_RELAY_CLEARED", "Relay executes normally; A2 substrate observation slice explicitly cleared to zero by control.");
        m.put("C_RELAY_DELAYED", "Relay contribution with matching count/magnitude/timing executes only after A2 decision.");
        m.put("C_RELAY_IRRELEVANT", "Relay contribution symmetric 2+2 counts across both relay sites with matched total impulse.");
        CONDITION_SEMANTICS = Collections.unmodifiableMap(m);
    }

    private TaskDContract() {}

    public static boolean isValidCondition(String condition) {
        return condition != null && CONDITIONS.contains(condition);
    }

    public static Map<String, Object> descriptor() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("implementation_version", IMPLEMENTATION_VERSION);
        m.put("observation_schema_id", OBS_SCHEMA_ID);
        m.put("action_schema_id", ACTION_SCHEMA_ID);
        m.put("telemetry_schema_id", TELEMETRY_SCHEMA_ID);
        m.put("model_schema", MODEL_SCHEMA);
        m.put("model_type", MODEL_TYPE);
        m.put("ordinary_dimension", ORDINARY_DIM);
        m.put("substrate_dimension", SUBSTRATE_DIM);
        m.put("full_dimension", FULL_DIM);
        m.put("action_dimension", ACTION_DIM);
        m.put("ordinary_feature_names", Arrays.asList(ORDINARY_FEATURES));
        m.put("substrate_feature_names", Arrays.asList(SUBSTRATE_FEATURES));
        m.put("conditions", CONDITIONS);
        m.put("condition_semantics", CONDITION_SEMANTICS);
        Map<String, Object> geometry = new LinkedHashMap<>();
        geometry.put("hub", List.of(HUB.x, HUB.z));
        geometry.put("site_0", List.of(SITE_0.x, SITE_0.z));
        geometry.put("site_1", List.of(SITE_1.x, SITE_1.z));
        geometry.put("relay_site_0", List.of(RELAY_SITE_0.x, RELAY_SITE_0.z));
        geometry.put("relay_decider", List.of(RELAY_DECIDER.x, RELAY_DECIDER.z));
        geometry.put("relay_site_1", List.of(RELAY_SITE_1.x, RELAY_SITE_1.z));
        geometry.put("producer_substeps", PRODUCER_SUBSTEPS);
        geometry.put("relay_steps", RELAY_STEPS);
        geometry.put("contrib_count", CONTRIB_COUNT);
        geometry.put("inter_phase_advance", INTER_PHASE_ADVANCE);
        geometry.put("tick_step", TICK_STEP);
        geometry.put("per_unit_impulse", PER_UNIT_IMPULSE);
        geometry.put("max_units", MAX_UNITS);
        geometry.put("max_impulse_per_call", MAX_IMPULSE_PER_CALL);
        m.put("geometry", geometry);
        m.put("actions", Map.of(
            "relay", Arrays.asList(ACTIONS_RELAY),
            "decider", Arrays.asList(ACTIONS_DECIDER)
        ));
        return m;
    }
}
