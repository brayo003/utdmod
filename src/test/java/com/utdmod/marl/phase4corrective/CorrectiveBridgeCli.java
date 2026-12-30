package com.utdmod.marl.phase4corrective;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * Deterministic JSON-lines CLI server for Python training/evaluation clients.
 * Transport: stdin/stdout one JSON object per line; UTF-8; fail-closed schema checks.
 * Lifecycle: hello -> reset_batch/step_batch/infer -> shutdown; no Minecraft is launched.
 */
public final class CorrectiveBridgeCli {
    private static final Gson GSON = new GsonBuilder().disableHtmlEscaping().create();
    private static final List<CorrectiveTaskEnvironment> ENVS = new ArrayList<>();

    private CorrectiveBridgeCli() {}

    public static void main(String[] args) throws Exception {
        CorrectiveSubstrateHarness.ensureBootstrap();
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
                    response = new java.util.LinkedHashMap<>();
                    response.put("ok", false);
                    response.put("error", e.getClass().getSimpleName() + ": " + e.getMessage());
                }
                out.println(GSON.toJson(response));
                out.flush();
                if (response.containsKey("shutdown") && Boolean.TRUE.equals(response.get("shutdown"))) break;
            }
        } finally {
            ENVS.clear();
            CorrectiveSubstrateHarness.restoreGlobals();
        }
    }

    private static Map<String, Object> handle(JsonObject req) throws Exception {
        String cmd = str(req, "cmd", "");
        Map<String, Object> res = new java.util.LinkedHashMap<>();
        if ("hello".equals(cmd)) {
            res.put("ok", true);
            res.put("contracts", CorrectiveContracts.descriptor());
            res.put("transport", "jsonl-stdio-utf8");
            res.put("authoritative_substrate",
                "ChunkTensionData.integrateAllSubstrateStates + publishEpochSnapshot + MinecraftObservationAdapter + ZombieSubstrateContributionService.applyCounts");
            return res;
        }
        if ("reset_batch".equals(cmd)) {
            String task = str(req, "task", "");
            String condition = str(req, "condition", "");
            if (!CorrectiveContracts.TASKS.contains(task)) throw new IllegalArgumentException("unknown task " + task);
            if (!CorrectiveContracts.conditionsFor(task).contains(condition)) {
                throw new IllegalArgumentException("unknown condition " + condition + " for task " + task);
            }
            if (!req.has("seeds") || !req.get("seeds").isJsonArray()) {
                throw new IllegalArgumentException("seeds array required");
            }
            Map<String, Object> overrides = req.has("overrides") && req.get("overrides").isJsonObject()
                ? GSON.fromJson(req.get("overrides"), Map.class) : Map.of();
            List<Long> seeds = new ArrayList<>();
            for (JsonElement e : req.getAsJsonArray("seeds")) seeds.add(e.getAsLong());
            ENVS.clear();
            List<Map<String, Object>> results = new ArrayList<>();
            for (long seed : seeds) {
                CorrectiveTaskEnvironment env = new CorrectiveTaskEnvironment(task, condition, seed, overrides);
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
            List<JsonElement> actions = new ArrayList<>();
            for (JsonElement e : req.getAsJsonArray("actions")) actions.add(e);
            if (actions.size() != ENVS.size()) {
                throw new IllegalArgumentException("actions length " + actions.size()
                    + " != active env count " + ENVS.size());
            }
            List<Map<String, Object>> results = new ArrayList<>();
            for (int i = 0; i < ENVS.size(); i++) {
                int action = actions.get(i).isJsonNull() ? -1 : actions.get(i).getAsInt();
                results.add(ENVS.get(i).step(action));
            }
            res.put("ok", true);
            res.put("results", results);
            return res;
        }
        if ("infer".equals(cmd)) {
            if (!req.has("model") || !req.has("obs")) {
                throw new IllegalArgumentException("model and obs required");
            }
            @SuppressWarnings("unchecked")
            Map<String, Object> model = GSON.fromJson(req.get("model"), Map.class);
            @SuppressWarnings("unchecked")
            List<Double> obsList = GSON.fromJson(req.get("obs"), List.class);
            double[] obs = new double[obsList.size()];
            for (int i = 0; i < obs.length; i++) obs[i] = obsList.get(i);
            Map<String, Object> inf = CorrectivePolicyInference.infer(model, obs);
            res.put("ok", true);
            res.putAll(inf);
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
