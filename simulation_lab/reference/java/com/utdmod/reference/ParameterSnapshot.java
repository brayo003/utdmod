package com.utdmod.reference;

import com.utdmod.tension.ParameterSet;

import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * Stable textual capture + hash of the effective production parameter set.
 *
 * <p>Only public instance fields are captured. Nested objects (the coupling matrix) use
 * their production {@code toString()} so a matrix change also changes the hash.
 */
public final class ParameterSnapshot {
    private ParameterSnapshot() {}

    public static TreeMap<String, String> capture(ParameterSet parameters) {
        TreeMap<String, String> out = new TreeMap<>();
        out.put("CONSTANT.INTEGRATION_DT_SECONDS", Double.toString(ParameterSet.INTEGRATION_DT_SECONDS));
        for (Field field : ParameterSet.class.getFields()) {
            if (Modifier.isStatic(field.getModifiers())) {
                continue;
            }
            int mods = field.getModifiers();
            if (!Modifier.isPublic(mods)) {
                continue;
            }
            Class<?> type = field.getType();
            if (!(type == double.class || type == long.class || type == int.class
                || type == boolean.class || type == String.class)) {
                if ("couplingMatrix".equals(field.getName())) {
                    try {
                        out.put("field." + field.getName(), String.valueOf(field.get(parameters)));
                    } catch (IllegalAccessException e) {
                        out.put("field." + field.getName(), "<unavailable>");
                    }
                }
                continue;
            }
            try {
                out.put("field." + field.getName(), String.valueOf(field.get(parameters)));
            } catch (IllegalAccessException e) {
                out.put("field." + field.getName(), "<unavailable>");
            }
        }
        return out;
    }

    public static String canonical(ParameterSet parameters) {
        StringBuilder out = new StringBuilder();
        for (Map.Entry<String, String> e : capture(parameters).entrySet()) {
            out.append(e.getKey()).append('=').append(e.getValue()).append('\n');
        }
        return out.toString();
    }

    public static String hash(ParameterSet parameters) {
        return Hashing.sha256(canonical(parameters).getBytes(StandardCharsets.UTF_8));
    }

    public static void write(ParameterSet parameters, Path target) throws java.io.IOException {
        Files.writeString(target, canonical(parameters), StandardCharsets.UTF_8);
    }

    public static List<String> effectiveOverrideWarnings(ParameterSet parameters) {
        List<String> warnings = new ArrayList<>();
        if (com.utdmod.config.UTDConfig.substrateGameplayTuningEnabled) {
            warnings.add("UTDConfig.substrateGameplayTuningEnabled=true — production tuning overrides are active; "
                + "this run is not a production-default reference run.");
        }
        return warnings;
    }
}
