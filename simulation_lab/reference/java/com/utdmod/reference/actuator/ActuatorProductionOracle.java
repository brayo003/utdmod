package com.utdmod.reference.actuator;

import com.utdmod.field.ResourceRegenerationActuator;
import com.utdmod.interpretation.IntentType;

import java.lang.reflect.Method;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Reflection adapter over the package-private static decision helpers in
 * {@link ResourceRegenerationActuator}. The methods are the real production arithmetic; only
 * access is widened so the reference harness can call them without booting a world or the block
 * registry.
 */
public final class ActuatorProductionOracle {
    private final Map<String, Method> methods = new LinkedHashMap<>();

    private ActuatorProductionOracle() {}

    public static ActuatorProductionOracle create() {
        ActuatorProductionOracle oracle = new ActuatorProductionOracle();
        oracle.bind("computeMiningPotential", double.class, double.class, double.class);
        oracle.bind("isOreEligible", double.class, IntentType.class);
        oracle.bind("computeOreTargetY", double.class);
        oracle.bind("oreVeinSize", double.class);
        oracle.bind("canDepositOre", String.class, long.class);
        oracle.bind("recordOreDeposit", String.class, long.class);
        oracle.bind("cooldownRemainingTicks", String.class, long.class);
        oracle.bind("cleanupExpiredOreCooldowns", long.class);
        oracle.bind("clearOreCooldowns");
        return oracle;
    }

    private void bind(String name, Class<?>... parameterTypes) {
        try {
            Method method = ResourceRegenerationActuator.class.getDeclaredMethod(name, parameterTypes);
            method.setAccessible(true);
            methods.put(name, method);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("cannot bind production method " + name, e);
        }
    }

    public double miningPotential(double depth, double memory, double activation) {
        return (double) invoke("computeMiningPotential", depth, memory, activation);
    }

    public boolean isOreEligible(double miningPotential, IntentType intent) {
        return (boolean) invoke("isOreEligible", miningPotential, intent);
    }

    public int oreTargetY(double potential) {
        return (int) invoke("computeOreTargetY", potential);
    }

    public int oreVeinSize(double potential) {
        return (int) invoke("oreVeinSize", potential);
    }

    public boolean canDepositOre(String key, long tick) {
        return (boolean) invoke("canDepositOre", key, tick);
    }

    public void recordOreDeposit(String key, long tick) {
        invoke("recordOreDeposit", key, tick);
    }

    public long cooldownRemainingTicks(String key, long tick) {
        return (long) invoke("cooldownRemainingTicks", key, tick);
    }

    public int cleanupExpiredOreCooldowns(long tick) {
        return (int) invoke("cleanupExpiredOreCooldowns", tick);
    }

    public void clearOreCooldowns() {
        invoke("clearOreCooldowns");
    }

    private Object invoke(String name, Object... args) {
        Method method = methods.get(name);
        if (method == null) {
            throw new IllegalStateException("unbound method " + name);
        }
        try {
            return method.invoke(null, args);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("production method " + name + " failed", e);
        }
    }
}
