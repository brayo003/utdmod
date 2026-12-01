package com.utdmod.reference.experiment;

import com.utdmod.tension.ParameterSet;

import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Guarded CLASS_B parameter override session (Phase 3F/G).
 *
 * <p>Production exposes a mutable singleton through {@link ParameterSet#runtime()}. A CLASS_B
 * experiment may vary that singleton, but only for the duration of one explicitly scoped session.
 * The session:
 * <ol>
 *   <li>refuses anything except {@link ExperimentClass#CLASS_B};</li>
 *   <li>refuses an empty override set;</li>
 *   <li>copies the current runtime instance so the caller's object is never mutated in place;</li>
 *   <li>resolves each key against a public instance scalar field only (never statics, never the
 *       coupling matrix);</li>
 *   <li>installs the copy into the private static {@code runtimeInstance} field and verifies that
 *       {@link ParameterSet#runtime()} now returns it;</li>
 *   <li>restores the previous instance on {@link #close()} even if validation failed.</li>
 * </ol>
 *
 * <p>A caller must treat the session as a lexical scope. CLASS_A runs must never open one.
 */
public final class ParameterOverrideSession implements AutoCloseable {
    public static final String RUNTIME_FIELD = "runtimeInstance";

    private final ParameterSet previous;
    private final ParameterSet active;
    private final List<String> applied;
    private boolean closed;

    private ParameterOverrideSession(ParameterSet previous, ParameterSet active, List<String> applied) {
        this.previous = previous;
        this.active = active;
        this.applied = List.copyOf(applied);
    }

    /**
     * Opens a session. The caller owns the returned session and must close it.
     *
     * @throws IllegalArgumentException for a non-CLASS_B session, empty overrides, unknown fields,
     *                                  non-public/static fields or unparsable values
     */
    public static ParameterOverrideSession open(ExperimentClass experimentClass,
                                                Map<String, String> overrides) throws Exception {
        if (experimentClass != ExperimentClass.CLASS_B) {
            throw new IllegalArgumentException(
                "parameter overrides are only legal for CLASS_B, got " + experimentClass);
        }
        if (overrides == null || overrides.isEmpty()) {
            throw new IllegalArgumentException("CLASS_B requires at least one parameter override");
        }

        ParameterSet runtime = ParameterSet.runtime();
        ParameterSet copy = runtime.copy();
        List<String> applied = new ArrayList<>();
        for (Map.Entry<String, String> entry : overrides.entrySet()) {
            apply(copy, entry.getKey(), entry.getValue());
            applied.add(entry.getKey() + "=" + entry.getValue());
        }

        Field field = ParameterSet.class.getDeclaredField(RUNTIME_FIELD);
        if (!Modifier.isStatic(field.getModifiers()) || !Modifier.isPrivate(field.getModifiers())) {
            throw new IllegalStateException(
                ParameterSet.class.getName() + "." + RUNTIME_FIELD
                    + " is no longer a private static field; the guarded override session is invalid");
        }
        field.setAccessible(true);
        Object previousValue = field.get(null);
        if (!(previousValue instanceof ParameterSet previous)) {
            throw new IllegalStateException("runtime parameter singleton is not initialized");
        }
        field.set(null, copy);
        if (ParameterSet.runtime() != copy) {
            field.set(null, previous);
            throw new IllegalStateException(
                "runtime parameter singleton did not accept the override copy");
        }
        return new ParameterOverrideSession(previous, copy, applied);
    }

    private static void apply(ParameterSet target, String key, String rawValue) {
        String name = key == null ? "" : key.trim();
        if (name.isEmpty()) {
            throw new IllegalArgumentException("empty parameter override key");
        }
        Field field;
        try {
            field = ParameterSet.class.getField(name);
        } catch (NoSuchFieldException e) {
            throw new IllegalArgumentException("unknown public parameter field: " + name);
        }
        int modifiers = field.getModifiers();
        if (Modifier.isStatic(modifiers)) {
            throw new IllegalArgumentException("refusing to override static parameter: " + name);
        }
        if (!Modifier.isPublic(modifiers)) {
            throw new IllegalArgumentException("parameter field is not public: " + name);
        }
        Class<?> type = field.getType();
        String text = rawValue == null ? "" : rawValue.trim();
        try {
            if (type == double.class) {
                double value = Double.parseDouble(text);
                if (!Double.isFinite(value)) {
                    throw new IllegalArgumentException(
                        "non-finite value for " + name + ": " + text);
                }
                field.setDouble(target, value);
            } else if (type == long.class) {
                field.setLong(target, Long.parseLong(text));
            } else if (type == int.class) {
                field.setInt(target, Integer.parseInt(text));
            } else if (type == boolean.class) {
                String normalized = text.toLowerCase(Locale.ROOT);
                if (!normalized.equals("true") && !normalized.equals("false")) {
                    throw new IllegalArgumentException(
                        "boolean parameter " + name + " must be true|false: " + text);
                }
                field.setBoolean(target, Boolean.parseBoolean(normalized));
            } else if (type == String.class) {
                field.set(target, text);
            } else {
                throw new IllegalArgumentException(
                    "parameter field " + name + " has unsupported type " + type.getName());
            }
        } catch (NumberFormatException e) {
            throw new IllegalArgumentException(
                "cannot parse " + text + " as " + type.getSimpleName() + " for " + name, e);
        } catch (IllegalAccessException e) {
            throw new IllegalArgumentException("cannot set parameter " + name, e);
        }
    }

    /** Parse a comma-separated {@code key=value} declaration into an ordered map. */
    public static Map<String, String> parse(List<String> declarations) {
        Map<String, String> out = new LinkedHashMap<>();
        for (String declaration : declarations) {
            String text = declaration == null ? "" : declaration.trim();
            if (text.isEmpty()) {
                continue;
            }
            int eq = text.indexOf('=');
            if (eq <= 0) {
                throw new IllegalArgumentException(
                    "parameter override must be key=value: " + declaration);
            }
            String key = text.substring(0, eq).trim();
            String value = text.substring(eq + 1).trim();
            if (key.isEmpty()) {
                throw new IllegalArgumentException(
                    "parameter override has an empty key: " + declaration);
            }
            if (out.containsKey(key)) {
                throw new IllegalArgumentException(
                    "duplicate parameter override for " + key);
            }
            out.put(key, value);
        }
        return out;
    }

    public ParameterSet active() {
        return active;
    }

    public List<String> applied() {
        return applied;
    }

    @Override
    public void close() throws Exception {
        if (closed) {
            return;
        }
        closed = true;
        Field field = ParameterSet.class.getDeclaredField(RUNTIME_FIELD);
        field.setAccessible(true);
        field.set(null, previous);
    }
}
