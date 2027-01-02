package com.utdmod.marl.phase10;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/** Frozen, immutable Phase 10 tanh-MLP policy artifact (separate from Phase 2). */
public final class Phase10PolicyModel {
    public static final String BUNDLED_RESOURCE =
        "/com/utdmod/marl/phase10/phase10_primary.model.json";

    private final String modelId;
    private final String modelVersion;
    private final String observationSchemaId;
    private final String actionSchemaId;
    private final int observationDimension;
    private final int hiddenSize;
    private final String numericDtype;
    private final String parametersSha256;
    private final String selectionRationale;
    private final int trainingSeed;
    private final String condition;
    private final double[] inputOffset;
    private final double[] inputScale;
    private final double[][] weights1;
    private final double[] bias1;
    private final double[][] weights2;
    private final double[] bias2;
    private final double[] weightsValue;
    private final double biasValue;

    private Phase10PolicyModel(String modelId, String modelVersion, String observationSchemaId,
                              String actionSchemaId, int observationDimension, int hiddenSize,
                              String numericDtype, String parametersSha256,
                              String selectionRationale, int trainingSeed, String condition,
                              double[] inputOffset, double[] inputScale,
                              double[][] weights1, double[] bias1,
                              double[][] weights2, double[] bias2,
                              double[] weightsValue, double biasValue) {
        this.modelId = modelId;
        this.modelVersion = modelVersion;
        this.observationSchemaId = observationSchemaId;
        this.actionSchemaId = actionSchemaId;
        this.observationDimension = observationDimension;
        this.hiddenSize = hiddenSize;
        this.numericDtype = numericDtype;
        this.parametersSha256 = parametersSha256;
        this.selectionRationale = selectionRationale;
        this.trainingSeed = trainingSeed;
        this.condition = condition;
        this.inputOffset = inputOffset;
        this.inputScale = inputScale;
        this.weights1 = weights1;
        this.bias1 = bias1;
        this.weights2 = weights2;
        this.bias2 = bias2;
        this.weightsValue = weightsValue;
        this.biasValue = biasValue;
    }

    public static Phase10PolicyModel loadBundled() {
        InputStream in = Phase10PolicyModel.class.getResourceAsStream(BUNDLED_RESOURCE);
        if (in == null) {
            throw new Phase10ModelException("bundled Phase 10 model resource missing: "
                + BUNDLED_RESOURCE);
        }
        try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
            return load(reader);
        } catch (IOException e) {
            throw new Phase10ModelException("failed reading bundled Phase 10 model: "
                + e.getMessage(), e);
        }
    }

    public static Phase10PolicyModel load(Path path) {
        if (path == null) throw new Phase10ModelException("model path is null");
        try (Reader reader = Files.newBufferedReader(path, StandardCharsets.UTF_8)) {
            return load(reader);
        } catch (IOException e) {
            throw new Phase10ModelException("failed reading Phase 10 model " + path + ": "
                + e.getMessage(), e);
        }
    }

    /** Loads a frozen candidate only when the exact artifact bytes match the requested digest. */
    public static Phase10PolicyModel loadVerified(Path path, String expectedSha256) {
        if (path == null || expectedSha256 == null || !expectedSha256.matches("[0-9a-fA-F]{64}")) {
            throw new Phase10ModelException("candidate path and 64-character SHA-256 are required");
        }
        try {
            byte[] bytes = Files.readAllBytes(path);
            String actual = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
            if (!actual.equalsIgnoreCase(expectedSha256)) {
                throw new Phase10ModelException("candidate SHA-256 mismatch: expected "
                    + expectedSha256.toLowerCase(java.util.Locale.ROOT) + ", actual " + actual);
            }
            try (Reader reader = new InputStreamReader(new java.io.ByteArrayInputStream(bytes),
                    StandardCharsets.UTF_8)) {
                return load(reader);
            }
        } catch (IOException | NoSuchAlgorithmException e) {
            throw new Phase10ModelException("failed verifying Phase 10 candidate " + path
                + ": " + e.getMessage(), e);
        }
    }

    public static Phase10PolicyModel load(Reader reader) {
        try {
            JsonElement parsed = JsonParser.parseReader(reader);
            if (parsed == null || !parsed.isJsonObject()) {
                throw new Phase10ModelException("model artifact root must be a JSON object");
            }
            return fromJson(parsed.getAsJsonObject());
        } catch (Phase10ModelException e) {
            throw e;
        } catch (RuntimeException e) {
            throw new Phase10ModelException("malformed Phase 10 model JSON: " + e.getMessage(), e);
        }
    }

    public static Phase10PolicyModel fromJson(JsonObject root) {
        requireString(root, "schema", Phase10ObservationContract.MODEL_SCHEMA);
        int version = requireInt(root, "schema_version");
        if (version != Phase10ObservationContract.MODEL_SCHEMA_VERSION) {
            throw new Phase10ModelException("unsupported model schema_version: " + version);
        }
        requireString(root, "model_type", Phase10ObservationContract.MODEL_TYPE);
        String modelId = requireNonBlankString(root, "model_id");
        String modelVersion = requireNonBlankString(root, "model_version");
        String obsSchema = requireNonBlankString(root, "observation_schema_id");
        String actionSchema = requireNonBlankString(root, "action_schema_id");
        int obsDim = requireInt(root, "observation_dimension");
        if (!Phase10ObservationContract.isSupportedSchema(obsSchema)
            || obsDim != Phase10ObservationContract.expectedDimension(obsSchema)) {
            throw new Phase10ModelException("unsupported observation schema/dimension: "
                + obsSchema + "/" + obsDim);
        }
        if (!Phase10ObservationContract.ACTION_SCHEMA_ID.equals(actionSchema)) {
            throw new Phase10ModelException("action schema mismatch: " + actionSchema);
        }
        int hidden = requireInt(root, "hidden_size");
        if (hidden <= 0 || hidden > 4096) {
            throw new Phase10ModelException("unsupported hidden_size: " + hidden);
        }
        String dtype = requireNonBlankString(root, "numeric_dtype");
        if (!"float64".equals(dtype)) {
            throw new Phase10ModelException("unsupported numeric_dtype: " + dtype);
        }
        if (!root.has("output_selection") || !root.get("output_selection").isJsonObject()) {
            throw new Phase10ModelException("missing output_selection object");
        }
        JsonObject outputSelection = root.getAsJsonObject("output_selection");
        requireString(outputSelection, "method", "greedy_argmax_lowest_index_tie_break");
        JsonArray actionIds = requireArray(outputSelection, "action_ids");
        if (actionIds.size() != com.utdmod.marl.SkeletonAction.values().length) {
            throw new Phase10ModelException("output action ordering must contain seven action IDs");
        }
        for (int i = 0; i < actionIds.size(); i++) {
            if (!actionIds.get(i).isJsonPrimitive() || !actionIds.get(i).getAsJsonPrimitive().isString()
                || !com.utdmod.marl.SkeletonAction.values()[i].name().equals(actionIds.get(i).getAsString())) {
                throw new Phase10ModelException("output action ordering mismatch at index " + i);
            }
        }
        String parametersSha = requireNonBlankString(root, "parameters_sha256");
        String rationale = requireNonBlankString(root, "selection_rationale");
        JsonObject meta = requireObject(root, "metadata");
        int seed = requireInt(meta, "training_seed");
        String condition = requireNonBlankString(meta, "condition");
        double[] offset = vector(root, "input_offset", obsDim);
        double[] scale = vector(root, "input_scale", obsDim);
        double[][] w1 = matrix(root, "W1", hidden, obsDim);
        double[] b1 = vector(root, "b1", hidden);
        double[][] w2 = matrix(root, "W2", 7, hidden);
        double[] b2 = vector(root, "b2", 7);
        double[] wv = vector(root, "Wv", hidden);
        double[] bv = vector(root, "bv", 1);
        return new Phase10PolicyModel(modelId, modelVersion, obsSchema, actionSchema, obsDim,
            hidden, dtype, parametersSha, rationale, seed, condition, offset, scale,
            w1, b1, w2, b2, wv, bv[0]);
    }

    public String modelId() { return modelId; }
    public String modelVersion() { return modelVersion; }
    public String policyId() { return modelId + ":" + modelVersion; }
    public String observationSchemaId() { return observationSchemaId; }
    public String actionSchemaId() { return actionSchemaId; }
    public int observationDimension() { return observationDimension; }
    public int hiddenSize() { return hiddenSize; }
    public String numericDtype() { return numericDtype; }
    public String parametersSha256() { return parametersSha256; }
    public String selectionRationale() { return selectionRationale; }
    public int trainingSeed() { return trainingSeed; }
    public String condition() { return condition; }
    public double[] copyInputOffset() { return inputOffset.clone(); }
    public double[] copyInputScale() { return inputScale.clone(); }
    public double[][] copyWeights1() { return deepCopy(weights1); }
    public double[] copyBias1() { return bias1.clone(); }
    public double[][] copyWeights2() { return deepCopy(weights2); }
    public double[] copyBias2() { return bias2.clone(); }
    public double[] copyWeightsValue() { return weightsValue.clone(); }
    public double biasValue() { return biasValue; }

    double[] hidden(double[] normalizedObservation) {
        double[] h = new double[hiddenSize];
        for (int r = 0; r < hiddenSize; r++) {
            double acc = 0.0;
            double[] row = weights1[r];
            for (int c = 0; c < observationDimension; c++) {
                acc += row[c] * normalizedObservation[c];
            }
            h[r] = Math.tanh(acc + bias1[r]);
        }
        return h;
    }

    double[] logits(double[] hidden) {
        double[] z = new double[7];
        for (int r = 0; r < 7; r++) {
            double acc = 0.0;
            double[] row = weights2[r];
            for (int c = 0; c < hiddenSize; c++) {
                acc += row[c] * hidden[c];
            }
            z[r] = acc + bias2[r];
        }
        return z;
    }

    double value(double[] hidden) {
        double acc = 0.0;
        for (int c = 0; c < hiddenSize; c++) {
            acc += weightsValue[c] * hidden[c];
        }
        return acc + biasValue;
    }

    private static double[][] deepCopy(double[][] src) {
        double[][] out = new double[src.length][];
        for (int i = 0; i < src.length; i++) out[i] = src[i].clone();
        return out;
    }

    private static JsonObject requireObject(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonObject()) throw new Phase10ModelException("missing object: " + key);
        return e.getAsJsonObject();
    }

    private static void requireString(JsonObject o, String key, String expected) {
        String actual = requireNonBlankString(o, key);
        if (!expected.equals(actual)) {
            throw new Phase10ModelException(key + " must be '" + expected + "', got '" + actual + "'");
        }
    }

    private static String requireNonBlankString(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString()) {
            throw new Phase10ModelException("missing string: " + key);
        }
        String s = e.getAsString();
        if (s.isBlank()) throw new Phase10ModelException("blank string: " + key);
        return s;
    }

    private static int requireInt(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new Phase10ModelException("missing number: " + key);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d) || d != Math.rint(d)) {
            throw new Phase10ModelException("not an integer: " + key);
        }
        return (int) d;
    }

    private static double[] vector(JsonObject o, String key, int expected) {
        JsonArray a = requireArray(o, key);
        if (a.size() != expected) {
            throw new Phase10ModelException(key + " expected length " + expected + ", got " + a.size());
        }
        double[] out = new double[expected];
        for (int i = 0; i < expected; i++) {
            out[i] = finiteElement(a.get(i), key + "[" + i + "]");
        }
        return out;
    }

    private static double[][] matrix(JsonObject o, String key, int rows, int cols) {
        JsonArray a = requireArray(o, key);
        if (a.size() != rows) {
            throw new Phase10ModelException(key + " expected " + rows + " rows, got " + a.size());
        }
        double[][] out = new double[rows][cols];
        for (int r = 0; r < rows; r++) {
            JsonElement rowEl = a.get(r);
            if (rowEl == null || !rowEl.isJsonArray()) {
                throw new Phase10ModelException(key + "[" + r + "] must be an array");
            }
            JsonArray row = rowEl.getAsJsonArray();
            if (row.size() != cols) {
                throw new Phase10ModelException(key + "[" + r + "] expected " + cols
                    + " cols, got " + row.size());
            }
            for (int c = 0; c < cols; c++) {
                out[r][c] = finiteElement(row.get(c), key + "[" + r + "][" + c + "]");
            }
        }
        return out;
    }

    private static JsonArray requireArray(JsonObject o, String key) {
        JsonElement e = o.get(key);
        if (e == null || !e.isJsonArray()) throw new Phase10ModelException("missing array: " + key);
        return e.getAsJsonArray();
    }

    private static double finiteElement(JsonElement e, String label) {
        if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
            throw new Phase10ModelException("non-numeric value at " + label);
        }
        double d = e.getAsDouble();
        if (!Double.isFinite(d)) throw new Phase10ModelException("non-finite value at " + label);
        return d;
    }

    @Override
    public String toString() {
        return "Phase10PolicyModel{" + modelId + ":" + modelVersion + ", seed=" + trainingSeed
            + ", cond=" + condition + "}";
    }
}
