package com.utdmod.marl;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;

/** Frozen, immutable Stage 5E two-head linear policy model. */
public final class MarlModel {

    public static final String SCHEMA = "utd-marl-model-v1";
    public static final int SCHEMA_VERSION = 1;
    public static final String MODEL_TYPE = "two_head_linear_softmax";
    public static final String BUNDLED_RESOURCE = "/com/utdmod/marl/receiver_seed2000_B.model.json";
    public static final String HISTORICAL_OBSERVATION_SCHEMA_ID = "utd-marl-historical-obs-v1";
    public static final String HISTORICAL_ACTION_SCHEMA_ID = "utd-marl-historical-action-v1";

    private final String modelId;
    private final String sourceCheckpoint;
    private final String sourceSha256;
    private final String observationSchemaId;
    private final String actionSchemaId;
    private final int trainingSeed;
    private final String condition;
    private final double baseline;
    private final long seen;
    private final double[][] weightsDirection;
    private final double[] biasDirection;
    private final double[][] weightsExploit;
    private final double[] biasExploit;

    private MarlModel(String modelId, String sourceCheckpoint, String sourceSha256,
                      String observationSchemaId, String actionSchemaId,
                      int trainingSeed, String condition, double baseline, long seen,
                      double[][] weightsDirection, double[] biasDirection,
                      double[][] weightsExploit, double[] biasExploit) {
        this.modelId = modelId;
        this.sourceCheckpoint = sourceCheckpoint;
        this.sourceSha256 = sourceSha256;
        this.observationSchemaId = observationSchemaId;
        this.actionSchemaId = actionSchemaId;
        this.trainingSeed = trainingSeed;
        this.condition = condition;
        this.baseline = baseline;
        this.seen = seen;
        this.weightsDirection = weightsDirection;
        this.biasDirection = biasDirection;
        this.weightsExploit = weightsExploit;
        this.biasExploit = biasExploit;
    }

    /** Load the frozen model packaged as a mod resource. */
    public static MarlModel loadBundled() {
        InputStream in = MarlModel.class.getResourceAsStream(BUNDLED_RESOURCE);
        if (in == null) {
            throw new MarlModelException("bundled model resource missing: " + BUNDLED_RESOURCE);
        }
        try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
            return load(reader);
        } catch (IOException e) {
            throw new MarlModelException("failed reading bundled model: " + e.getMessage(), e);
        }
    }

    public static MarlModel load(Reader reader) {
        try {
            JsonElement parsed = JsonParser.parseReader(reader);
            if (parsed == null || !parsed.isJsonObject()) {
                throw new MarlModelException("model artifact root must be a JSON object");
            }
            return fromJson(parsed.getAsJsonObject());
        } catch (MarlModelException e) {
            throw e;
        } catch (RuntimeException e) {
            throw new MarlModelException("malformed model JSON: " + e.getMessage(), e);
        }
    }

    public static MarlModel fromJson(JsonObject root) {
        requireString(root, "schema", SCHEMA);
        int version = requireInt(root, "schema_version");
        if (version != SCHEMA_VERSION) {
            throw new MarlModelException("unsupported model schema_version: " + version);
        }
        requireString(root, "model_type", MODEL_TYPE);
        String modelId = requireNonBlankString(root, "model_id");
        String obsSchema = requireNonBlankString(root, "observation_schema_id");
        String actionSchema = requireNonBlankString(root, "action_schema_id");
        int obsDim = requireInt(root, "observation_dimension");
        int dirSize = requireInt(root, "direction_head_size");
        int exploitSize = requireInt(root, "exploit_head_size");
        if (obsDim != 32 || dirSize != 4 || exploitSize != 2) {
            throw new MarlModelException("unsupported dimensions: obs=" + obsDim
                + " dir=" + dirSize + " exploit=" + exploitSize);
        }
        if (!HISTORICAL_OBSERVATION_SCHEMA_ID.equals(obsSchema)
            || !HISTORICAL_ACTION_SCHEMA_ID.equals(actionSchema)) {
            throw new MarlModelException("model schema mismatch: obs=" + obsSchema
                + " action=" + actionSchema);
        }
        double[][] wd = matrix(root, "weights_direction", dirSize, obsDim);
        double[] bd = vector(root, "bias_direction", dirSize);
        double[][] we = matrix(root, "weights_exploit", exploitSize, obsDim);
        double[] be = vector(root, "bias_exploit", exploitSize);
        JsonObject meta = requireObject(root, "metadata");
        String sourceCheckpoint = requireNonBlankString(meta, "source_checkpoint");
        String sourceSha = requireNonBlankString(meta, "source_sha256");
        int seed = requireInt(meta, "training_seed");
        String condition = requireNonBlankString(meta, "condition");
        double baseline = requireFiniteDouble(meta, "baseline_value");
        long seen = requireLong(meta, "seen_updates");
        return new MarlModel(modelId, sourceCheckpoint, sourceSha, obsSchema, actionSchema,
            seed, condition, baseline, seen, wd, bd, we, be);
    }

    public String modelId() { return modelId; }
    public String sourceCheckpoint() { return sourceCheckpoint; }
    public String sourceSha256() { return sourceSha256; }
    public String observationSchemaId() { return observationSchemaId; }
    public String actionSchemaId() { return actionSchemaId; }
    public int trainingSeed() { return trainingSeed; }
    public String condition() { return condition; }
    public double baseline() { return baseline; }
    public long seen() { return seen; }
    public int observationDimension() { return 32; }
    public int directionHeadSize() { return 4; }
    public int exploitHeadSize() { return 2; }

    public double[][] copyWeightsDirection() { return deepCopy(weightsDirection); }
    public double[] copyBiasDirection() { return biasDirection.clone(); }
    public double[][] copyWeightsExploit() { return deepCopy(weightsExploit); }
    public double[] copyBiasExploit() { return biasExploit.clone(); }

    double[] scoreDirection(double[] obs) { return scores(weightsDirection, biasDirection, obs); }
    double[] scoreExploit(double[] obs) { return scores(weightsExploit, biasExploit, obs); }
    int directionRows() { return weightsDirection.length; }
    int exploitRows() { return weightsExploit.length; }
    int columns() { return weightsDirection[0].length; }

    private static double[] scores(double[][] w, double[] b, double[] obs) {
        double[] z = new double[w.length];
        for (int r = 0; r < w.length; r++) {
            double acc = 0.0;
            double[] row = w[r];
            for (int c = 0; c < row.length; c++) {
                acc += row[c] * obs[c];
            }
            z[r] = acc + b[r];
        }
        return z;
    }

    private static double[][] deepCopy(double[][] src) {
        double[][] out = new double[src.length][];
        for (int i = 0; i < src.length; i++) out[i] = src[i].clone();
        return out;
    }

    private static JsonObject requireObject(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonObject()) throw new MarlModelException("missing object: " + key);
        return e.getAsJsonObject();
    }

    private static void requireString(JsonObject o, String key, String expected) {
        String actual = requireNonBlankString(o, key);
        if (!expected.equals(actual)) {
            throw new MarlModelException(key + " must be '" + expected + "', got '" + actual + "'");
        }
    }

    private static String requireNonBlankString(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString()) {
            throw new MarlModelException("missing string: " + key);
        }
        String s = e.getAsString();
        if (s.isBlank()) throw new MarlModelException("blank string: " + key);
        return s;
    }

    private static int requireInt(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new MarlModelException("missing number: " + key);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d) || d != Math.rint(d)) {
            throw new MarlModelException("not an integer: " + key);
        }
        return (int) d;
    }

    private static long requireLong(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new MarlModelException("missing number: " + key);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d) || d != Math.rint(d)) {
            throw new MarlModelException("not an integer: " + key);
        }
        return (long) d;
    }

    private static double requireFiniteDouble(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new MarlModelException("missing number: " + key);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d)) throw new MarlModelException("non-finite number: " + key);
        return d;
    }

    private static double[] vector(JsonObject o, String key, int expected) {
        JsonArray a = requireArray(o, key);
        if (a.size() != expected) {
            throw new MarlModelException(key + " expected length " + expected + ", got " + a.size());
        }
        double[] out = new double[expected];
        for (int i = 0; i < expected; i++) out[i] = finiteElement(a.get(i), key + "[" + i + "]");
        return out;
    }

    private static double[][] matrix(JsonObject o, String key, int rows, int cols) {
        JsonArray a = requireArray(o, key);
        if (a.size() != rows) {
            throw new MarlModelException(key + " expected " + rows + " rows, got " + a.size());
        }
        double[][] out = new double[rows][cols];
        for (int r = 0; r < rows; r++) {
            JsonElement rowEl = a.get(r);
            if (rowEl == null || !rowEl.isJsonArray()) {
                throw new MarlModelException(key + "[" + r + "] must be an array");
            }
            JsonArray row = rowEl.getAsJsonArray();
            if (row.size() != cols) {
                throw new MarlModelException(key + "[" + r + "] expected " + cols + " cols, got " + row.size());
            }
            for (int c = 0; c < cols; c++) {
                out[r][c] = finiteElement(row.get(c), key + "[" + r + "][" + c + "]");
            }
        }
        return out;
    }

    private static JsonArray requireArray(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonArray()) throw new MarlModelException("missing array: " + key);
        return e.getAsJsonArray();
    }

    private static double finiteElement(JsonElement e, String label) {
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new MarlModelException("non-numeric value at " + label);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d)) throw new MarlModelException("non-finite value at " + label);
        return d;
    }

    @Override
    public String toString() {
        return "MarlModel{" + modelId + ", seed=" + trainingSeed + ", cond=" + condition + "}";
    }
}
