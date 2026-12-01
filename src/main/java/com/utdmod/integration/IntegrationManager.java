package com.utdmod.integration;

import net.fabricmc.loader.api.FabricLoader;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Optional companion-integration bootstrap.
 *
 * <p>The companion integrations (JustQuests, Scriptor, Jade) are compile-time-only dependencies and
 * must never become hard requirements. UTD's main entrypoint therefore does not reference any
 * companion-typed class directly: it calls {@link #registerOptionalIntegrations()}, and this
 * companion-free class decides per integration whether the mod is present and, only then, loads the
 * isolated integration class reflectively and invokes its {@code register()} (blaac §18/§19).
 *
 * <p>Reflection is what keeps the isolation real: an absent companion means its integration class is
 * never resolved, so its references to companion types can never trigger a
 * {@link NoClassDefFoundError} in UTD's entrypoint.
 */
public final class IntegrationManager {

    private static final Logger LOGGER = LoggerFactory.getLogger("UTDMod/Integration");

    private static final String JUSTQUESTS_MOD_ID = "justquests";
    private static final String JUSTQUESTS_INTEGRATION_CLASS =
        "com.utdmod.integration.justquests.UTDJustQuestsIntegration";

    private static final String SCRIPTOR_MOD_ID = "scriptor";
    private static final String SCRIPTOR_INTEGRATION_CLASS =
        "com.utdmod.integration.scriptor.UTDScriptorIntegration";

    private IntegrationManager() {}

    /** Register every companion integration whose mod is present. Safe to call once at mod init. */
    public static void registerOptionalIntegrations() {
        loadIfPresent(JUSTQUESTS_MOD_ID, JUSTQUESTS_INTEGRATION_CLASS);
        loadIfPresent(SCRIPTOR_MOD_ID, SCRIPTOR_INTEGRATION_CLASS);
    }

    /**
     * Load and register one optional integration when its mod is loaded.
     *
     * @return {@code true} when the integration was loaded and registered
     */
    static boolean loadIfPresent(String modId, String integrationClassName) {
        if (!isModLoaded(modId)) {
            return false;
        }
        try {
            Class<?> type = Class.forName(integrationClassName);
            type.getMethod("register").invoke(null);
            return true;
        } catch (Throwable t) {
            // An incompatible or partially-present companion must degrade to "integration off",
            // never break UTD startup.
            LOGGER.warn("[UTD] optional integration '{}' failed to register: {}",
                integrationClassName, t.toString());
            return false;
        }
    }

    /** @return whether the mod is loaded; {@code false} when Fabric Loader is unavailable. */
    static boolean isModLoaded(String modId) {
        try {
            return FabricLoader.getInstance().isModLoaded(modId);
        } catch (Throwable t) {
            // Headless unit-test runtime: Fabric Loader is absent, so nothing is loaded.
            return false;
        }
    }
}
