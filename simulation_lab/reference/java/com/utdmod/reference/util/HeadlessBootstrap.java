package com.utdmod.reference.util;

import net.minecraft.Bootstrap;
import net.minecraft.SharedConstants;
import sun.misc.Unsafe;

import java.lang.reflect.Field;

/**
 * Shared headless Minecraft bootstrap for reference oracles.
 *
 * <p>Full {@code Bootstrap.initialize()} fails under the reference classloader with an
 * {@code IllegalAccessError} in {@code SimpleRegistry}. The exploratory oracles only need the
 * version/game constants and built-in registry holder objects (blocks, items, registry keys), so
 * they install the same minimal state that {@code SharedConstants.createGameVersion()} provides
 * and mark the bootstrap flag as complete. No server or client is constructed.
 */
public final class HeadlessBootstrap {
    private static boolean initialized;

    private HeadlessBootstrap() {}

    public static synchronized void ensure() {
        if (initialized) {
            return;
        }
        try {
            SharedConstants.createGameVersion();
            Field initializedField = Bootstrap.class.getDeclaredField("initialized");
            initializedField.setAccessible(true);
            initializedField.setBoolean(null, true);
            initialized = true;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("headless Minecraft bootstrap failed", e);
        }
    }

    public static Unsafe unsafe() {
        try {
            Field field = Unsafe.class.getDeclaredField("theUnsafe");
            field.setAccessible(true);
            return (Unsafe) field.get(null);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("cannot access Unsafe", e);
        }
    }
}
