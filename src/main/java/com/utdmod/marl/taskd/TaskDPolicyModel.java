package com.utdmod.marl.taskd;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;

/**
 * Read-only loader and deterministic inference for frozen corrected Phase 4 Task D policies.
 * Compatible legacy schema: utd-marl-phase4-model-v1, observation 10-D, action 3-D, tanh MLP
 * with linear softmax. Wv/bv supervision heads present in historical JSON are ignored for
 * action selection exactly as in CorrectivePolicyInference. No retraining or mutation.
 */
public final class TaskDPolicyModel {
    public static final String MODEL_RESOURCE_DIR = "/com/utdmod/marl/taskd/models/";

    private final String modelId;
    private final String modelVersion;
    private final String role;
    private final String condition;
    private final int trainingSeed;
    private final int hiddenSize;
    private final double[] inputOffset;
    private final double[] inputScale;
    private final double[][] weights1;
    private final double[] bias1;
    private final double[][] weights2;
    private final double[] bias2;
    private final String resourcePath;

    private TaskDPolicyModel(String modelId, String modelVersion, String role, String condition,
                             int trainingSeed, int hiddenSize, double[] inputOffset,
                             double[] inputScale, double[][] weights1, double[] bias1,
                             double[][] weights2, double[] bias2, String resourcePath) {
        this.modelId = modelId;
        this.modelVersion = modelVersion;
        this.role = role;
        this.condition = condition;
        this.trainingSeed = trainingSeed;
        this.hiddenSize = hiddenSize;
        this.inputOffset = inputOffset;
        this.inputScale = inputScale;
        this.weights1 = weights1;
        this.bias1 = bias1;
        this.weights2 = weights2;
        this.bias2 = bias2;
        this.resourcePath = resourcePath;
    }

    public static String bundledResourcePath(int seed, TaskDRole receiverRole) {
        return MODEL_RESOURCE_DIR + "D_B_SHARED_seed" + seed + "_"
            + receiverRole.modelRoleSuffix() + ".model.json";
    }

    public static TaskDPolicyModel loadBundled(int seed, TaskDRole receiverRole) {
        String path = bundledResourcePath(seed, receiverRole);
        InputStream in = TaskDPolicyModel.class.getResourceAsStream(path);
        if (in == null) {
            throw new TaskDPolicyException("bundled Task D frozen model resource missing: " + path);
        }
        try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
            return load(reader, path);
        } catch (IOException e) {
            throw new TaskDPolicyException("failed reading bundled Task D model: " + e.getMessage(), e);
        }
    }

    public static TaskDPolicyModel load(Reader reader, String sourceLabel) {
        try {
            JsonElement parsed = JsonParser.parseReader(reader);
            if (parsed == null || !parsed.isJsonObject()) {
                throw new TaskDPolicyException("model artifact root must be a JSON object");
            }
            return fromJson(parsed.getAsJsonObject(), sourceLabel);
        } catch (TaskDPolicyException e) {
            throw e;
        } catch (RuntimeException e) {
            throw new TaskDPolicyException("malformed Task D model JSON: " + e.getMessage(), e);
        }
    }

    public static TaskDPolicyModel fromJson(JsonObject root, String sourceLabel) {
        requireString(root, "schema", TaskDContract.MODEL_SCHEMA);
        int version = requireInt(root, "schema_version");
        if (version != 1) throw new TaskDPolicyException("unsupported schema_version: " + version);
        requireString(root, "model_type", TaskDContract.MODEL_TYPE);
        requireString(root, "observation_schema_id", TaskDContract.OBS_SCHEMA_ID);
        requireString(root, "action_schema_id", TaskDContract.ACTION_SCHEMA_ID);
        int obsDim = requireInt(root, "observation_dimension");
        if (obsDim != TaskDContract.FULL_DIM) {
            throw new TaskDPolicyException("observation_dimension must be 10, got " + obsDim);
        }
        int actionDim = requireInt(root, "action_dimension");
        if (actionDim != TaskDContract.ACTION_DIM) {
            throw new TaskDPolicyException("action_dimension must be 3, got " + actionDim);
        }
        int hidden = requireInt(root, "hidden_size");
        if (hidden <= 0 || hidden > 4096) {
            throw new TaskDPolicyException("unsupported hidden_size: " + hidden);
        }
        requireString(root, "numeric_dtype", "float64");
        String modelId = requireNonBlankString(root, "model_id");
        String modelVersion = requireNonBlankString(root, "model_version");
        String role = "";
        String condition = "";
        int trainingSeed = -1;
        if (root.has("metadata") && root.get("metadata").isJsonObject()) {
            JsonObject meta = root.getAsJsonObject("metadata");
            if (meta.has("role")) role = meta.get("role").getAsString();
            if (meta.has("condition")) condition = meta.get("condition").getAsString();
            if (meta.has("training_seed")) trainingSeed = meta.get("training_seed").getAsInt();
        }
        if (condition.isEmpty() && root.has("condition")) {
            condition = root.get("condition").getAsString();
        }
        if (root.has("task")) {
            String task = root.get("task").getAsString();
            if (!"D".equals(task)) throw new TaskDPolicyException("model task must be D, got " + task);
        }
        double[] offset = vector(root, "input_offset", TaskDContract.FULL_DIM);
        double[] scale = vector(root, "input_scale", TaskDContract.FULL_DIM);
        double[][] w1 = matrix(root, "W1", hidden, TaskDContract.FULL_DIM);
        double[] b1 = vector(root, "b1", hidden);
        double[][] w2 = matrix(root, "W2", TaskDContract.ACTION_DIM, hidden);
        double[] b2 = vector(root, "b2", TaskDContract.ACTION_DIM);
        return new TaskDPolicyModel(modelId, modelVersion, role, condition, trainingSeed,
            hidden, offset, scale, w1, b1, w2, b2, sourceLabel == null ? "" : sourceLabel);
    }

    public String modelId() { return modelId; }
    public String modelVersion() { return modelVersion; }
    public String policyId() { return modelId + ":" + modelVersion; }
    public String role() { return role; }
    public String condition() { return condition; }
    public int trainingSeed() { return trainingSeed; }
    public int hiddenSize() { return hiddenSize; }
    public String resourcePath() { return resourcePath; }
    public double[] copyInputOffset() { return inputOffset.clone(); }
    public double[] copyInputScale() { return inputScale.clone(); }

    /** Deterministic inference parity with CorrectivePolicyInference. */
    public TaskDPolicyOutput infer(double[] obs) {
        if (obs == null || obs.length != TaskDContract.FULL_DIM) {
            throw new TaskDPolicyException("observation must be 10-D");
        }
        for (double v : obs) {
            if (!Double.isFinite(v)) throw new TaskDPolicyException("non-finite observation value");
        }
        double[] x = new double[obs.length];
        for (int i = 0; i < obs.length; i++) {
            x[i] = (obs[i] - inputOffset[i]) * inputScale[i];
        }
        double[] h = new double[hiddenSize];
        for (int j = 0; j < hiddenSize; j++) {
            double z = bias1[j];
            for (int i = 0; i < x.length; i++) z += weights1[j][i] * x[i];
            h[j] = Math.tanh(z);
        }
        double[] logits = new double[TaskDContract.ACTION_DIM];
        for (int k = 0; k < logits.length; k++) {
            double z = bias2[k];
            for (int j = 0; j < hiddenSize; j++) z += weights2[k][j] * h[j];
            logits[k] = z;
        }
        double max = Double.NEGATIVE_INFINITY;
        for (double v : logits) max = Math.max(max, v);
        double sum = 0.0;
        double[] exps = new double[logits.length];
        for (int k = 0; k < logits.length; k++) {
            exps[k] = Math.exp(Math.max(-60.0, Math.min(60.0, logits[k] - max)));
            sum += exps[k];
        }
        double[] probs = new double[logits.length];
        for (int k = 0; k < logits.length; k++) probs[k] = exps[k] / sum;
        int argmax = 0;
        for (int k = 1; k < logits.length; k++) {
            if (logits[k] > logits[argmax]) argmax = k;
        }
        return new TaskDPolicyOutput(modelId, modelVersion, logits, probs, argmax);
    }

    private static double[] vector(JsonObject o, String key, int expected) {
        JsonArray a = requireArray(o, key);
        if (a.size() != expected) {
            throw new TaskDPolicyException(key + " expected length " + expected + ", got " + a.size());
        }
        double[] out = new double[expected];
        for (int i = 0; i < expected; i++) out[i] = finite(a.get(i), key + "[" + i + "]");
        return out;
    }

    private static double[][] matrix(JsonObject o, String key, int rows, int cols) {
        JsonArray a = requireArray(o, key);
        if (a.size() != rows) {
            throw new TaskDPolicyException(key + " expected " + rows + " rows, got " + a.size());
        }
        double[][] out = new double[rows][cols];
        for (int r = 0; r < rows; r++) {
            JsonElement rowEl = a.get(r);
            if (rowEl == null || !rowEl.isJsonArray()) {
                throw new TaskDPolicyException(key + "[" + r + "] must be an array");
            }
            JsonArray row = rowEl.getAsJsonArray();
            if (row.size() != cols) {
                throw new TaskDPolicyException(key + "[" + r + "] expected " + cols
                    + " cols, got " + row.size());
            }
            for (int c = 0; c < cols; c++) {
                out[r][c] = finite(row.get(c), key + "[" + r + "][" + c + "]");
            }
        }
        return out;
    }

    private static JsonArray requireArray(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonArray()) throw new TaskDPolicyException("missing array: " + key);
        return e.getAsJsonArray();
    }

    private static void requireString(JsonObject o, String key, String expected) {
        String actual = requireNonBlankString(o, key);
        if (!expected.equals(actual)) {
            throw new TaskDPolicyException(key + " must be '" + expected + "', got '" + actual + "'");
        }
    }

    private static String requireNonBlankString(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString()) {
            throw new TaskDPolicyException("missing string: " + key);
        }
        String s = e.getAsString();
        if (s.isBlank()) throw new TaskDPolicyException("blank string: " + key);
        return s;
    }

    private static int requireInt(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new TaskDPolicyException("missing number: " + key);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d) || d != Math.rint(d)) {
            throw new TaskDPolicyException("not an integer: " + key);
        }
        return (int) d;
    }

    private static double finite(JsonElement e, String label) {
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new TaskDPolicyException("non-numeric value at " + label);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d)) throw new TaskDPolicyException("non-finite value at " + label);
        return d;
    }
}
