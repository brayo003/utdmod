package com.utdmod.marl.phase9;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.utdmod.api.SubstrateSourceRegistry;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Deterministic JSON-lines CLI bridge for Phase 9 multi-agent training/evaluation.
 * Uses the real production substrate/contribution/ledger/observation classes via
 * {@link Phase9Environment}; Python only trains policies.
 */
public final class Phase9BridgeCli {
    private static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();
    private static final List<Phase9Environment> ENVS = new ArrayList<>();

    private Phase9BridgeCli() {}

    public static void main(String[] args) throws Exception {
        Phase9Environment.ensureBootstrap();
        SubstrateSourceRegistry.disableEnforcementForTesting();
        PrintStream out = new PrintStream(System.out, true, StandardCharsets.UTF_8);
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String line;
        try {
            while ((line = in.readLine()) != null) {
                if (line.trim().isEmpty()) continue;
                Map<String, Object> response;
                try {
                    JsonObject req = JsonParser.parseString(line).getAsJsonObject();
                    response = handle(req);
                } catch (Exception e) {
                    response = new LinkedHashMap<>();
                    response.put("ok", false);
                    response.put("error", e.getClass().getSimpleName() + ": " + e.getMessage());
                }
                out.println(GSON.toJson(response));
                out.flush();
                if (Boolean.TRUE.equals(response.get("shutdown"))) break;
            }
        } finally {
            ENVS.clear();
            SubstrateSourceRegistry.enableEnforcement();
        }
    }

    private static Map<String, Object> handle(JsonObject req) throws Exception {
        String cmd = str(req, "cmd", "");
        Map<String, Object> res = new LinkedHashMap<>();
        if ("hello".equals(cmd)) {
            res.put("ok", true);
            res.put("transport", "jsonl-stdio-utf8");
            res.put("observation_schema", Phase9ObservationContract.SCHEMA_ID);
            res.put("observation_dimension", Phase9ObservationContract.FULL_DIMENSION);
            res.put("model_schema", Phase9ObservationContract.MODEL_SCHEMA);
            res.put("model_schema_version", Phase9ObservationContract.MODEL_SCHEMA_VERSION);
            res.put("model_type", Phase9ObservationContract.MODEL_TYPE);
            res.put("action_schema", Phase9ObservationContract.ACTION_SCHEMA_ID);
            res.put("action_names", List.of("HOLD", "APPROACH", "RETREAT", "REPOSITION",
                "AIM", "FIRE", "EVADE"));
            res.put("conditions", List.of(Phase9Environment.CONDITIONS));
            res.put("layouts", List.of(Phase9Environment.LAYOUTS));
            res.put("authoritative_substrate",
                "ChunkTensionData.integrateAllSubstrateStates + publishEpochSnapshot + "
                    + "SkeletonContributionService.submit(SubstrateEventSink.apply) + "
                    + "Phase9ObservationAdapter.sample");
            return res;
        }
        if ("reset_batch".equals(cmd)) {
            String condition = str(req, "condition", "FULL");
            if (!List.of(Phase9Environment.CONDITIONS).contains(condition)) {
                throw new IllegalArgumentException("unknown condition " + condition);
            }
            String layout = str(req, "layout", "default");
            if (!List.of(Phase9Environment.LAYOUTS).contains(layout)) {
                throw new IllegalArgumentException("unknown layout " + layout);
            }
            int delaySteps = req.has("delay_steps") && !req.get("delay_steps").isJsonNull()
                ? req.get("delay_steps").getAsInt() : 0;
            if (!req.has("seeds") || !req.get("seeds").isJsonArray()) {
                throw new IllegalArgumentException("seeds array required");
            }
            ENVS.clear();
            List<Map<String, Object>> results = new ArrayList<>();
            for (JsonElement e : req.getAsJsonArray("seeds")) {
                long seed = e.getAsLong();
                Phase9Environment env = new Phase9Environment(condition, layout, seed, delaySteps);
                ENVS.add(env);
                results.add(env.resetResult());
            }
            res.put("ok", true);
            res.put("results", results);
            res.put("batch_size", results.size());
            return res;
        }
        if ("step_batch".equals(cmd)) {
            if (!req.has("actions") || !req.get("actions").isJsonArray()) {
                throw new IllegalArgumentException("actions array required");
            }
            JsonArray actions = req.getAsJsonArray("actions");
            if (actions.size() != ENVS.size()) {
                throw new IllegalArgumentException("actions length " + actions.size()
                    + " != active env count " + ENVS.size());
            }
            List<Map<String, Object>> results = new ArrayList<>();
            for (int i = 0; i < ENVS.size(); i++) {
                JsonObject act = actions.get(i).getAsJsonObject();
                int aAction = act.get("a_action").getAsInt();
                int bAction = act.get("b_action").getAsInt();
                results.add(ENVS.get(i).step(aAction, bAction));
            }
            res.put("ok", true);
            res.put("results", results);
            return res;
        }
        if ("infer".equals(cmd)) {
            if (!req.has("model") || !req.has("obs")) {
                throw new IllegalArgumentException("model and obs required");
            }
            JsonObject modelJson = req.get("model").isJsonObject()
                ? req.getAsJsonObject("model")
                : JsonParser.parseString(req.get("model").getAsString()).getAsJsonObject();
            Phase9PolicyModel model = Phase9PolicyModel.fromJson(modelJson);
            List<Double> obsList = new ArrayList<>();
            for (JsonElement e : req.getAsJsonArray("obs")) obsList.add(e.getAsDouble());
            double[] features = new double[obsList.size()];
            for (int i = 0; i < features.length; i++) features[i] = obsList.get(i);
            Phase9Observation obs = new Phase9Observation(
                Phase9ObservationContract.SCHEMA_ID, features, 1L, 1L, 1L, 0, 0,
                8.0, 8.0, 31, null, Phase9Channels.FULL, List.of());
            Phase9InferenceResult inf = Phase9Inference.infer(model, obs);
            res.put("ok", true);
            res.put("logits", inf.logits());
            res.put("probabilities", inf.probabilities());
            res.put("action", inf.action());
            res.put("value", inf.value());
            res.put("model_id", model.modelId());
            res.put("model_version", model.modelVersion());
            return res;
        }
        if ("step_a_batch".equals(cmd)) {
            if (!req.has("actions") || !req.get("actions").isJsonArray()) {
                throw new IllegalArgumentException("actions array required");
            }
            JsonArray actions = req.getAsJsonArray("actions");
            if (actions.size() != ENVS.size()) {
                throw new IllegalArgumentException("actions length " + actions.size()
                    + " != active env count " + ENVS.size());
            }
            List<Map<String, Object>> results = new ArrayList<>();
            for (int i = 0; i < ENVS.size(); i++) {
                int aAction = actions.get(i).getAsJsonObject().get("a_action").getAsInt();
                results.add(ENVS.get(i).stepSender(aAction));
            }
            res.put("ok", true);
            res.put("results", results);
            return res;
        }
        if ("step_b_batch".equals(cmd)) {
            if (!req.has("actions") || !req.get("actions").isJsonArray()) {
                throw new IllegalArgumentException("actions array required");
            }
            JsonArray actions = req.getAsJsonArray("actions");
            if (actions.size() != ENVS.size()) {
                throw new IllegalArgumentException("actions length " + actions.size()
                    + " != active env count " + ENVS.size());
            }
            List<Map<String, Object>> results = new ArrayList<>();
            for (int i = 0; i < ENVS.size(); i++) {
                int bAction = actions.get(i).getAsJsonObject().get("b_action").getAsInt();
                results.add(ENVS.get(i).stepReceiver(bAction));
            }
            res.put("ok", true);
            res.put("results", results);
            return res;
        }
        if ("shutdown".equals(cmd)) {
            res.put("ok", true);
            res.put("shutdown", true);
            return res;
        }
        throw new IllegalArgumentException("unknown command " + cmd);
    }

    private static String str(JsonObject o, String key, String fallback) {
        return o.has(key) && !o.get(key).isJsonNull() ? o.get(key).getAsString() : fallback;
    }
}
