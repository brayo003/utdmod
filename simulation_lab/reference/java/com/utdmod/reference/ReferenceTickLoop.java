package com.utdmod.reference;

/**
 * Production cadence rules, kept explicit so server-tick time and integration-step time never
 * get conflated.
 *
 * <p>Mirrors {@code com.utdmod.core.TensionServerTick.onEndServerTick}, which increments its
 * counter before running hooks:
 * <ul>
 *   <li>substrate integration every 5 ticks ({@code tickCounter % 5 == 0});</li>
 *   <li>region refresh every 20 ticks ({@code tickCounter % 20 == 0});</li>
 *   <li>region diagnostics every 200 ticks ({@code tickCounter % 200 == 0});</li>
 *   <li>global metric recompute every tick.</li>
 * </ul>
 *
 * <p>Phase 1 only <em>counts</em> the 20- and 200-tick hooks: their actual bodies depend on
 * Minecraft regions and diagnostics and are classified MISSING in the fidelity matrix.
 */
public final class ReferenceTickLoop {
    private ReferenceTickLoop() {}

    public static boolean isIntegrationTick(long serverTick, int integrationEvery) {
        return serverTick > 0 && integrationEvery > 0 && serverTick % integrationEvery == 0;
    }

    public static boolean isRegionRefreshTick(long serverTick) {
        return serverTick > 0 && serverTick % 20 == 0;
    }

    public static boolean isDiagnosticsTick(long serverTick) {
        return serverTick > 0 && serverTick % 200 == 0;
    }

    public static double integrationTimeSeconds(long integrationStep) {
        return integrationStep * com.utdmod.tension.ParameterSet.INTEGRATION_DT_SECONDS;
    }
}
