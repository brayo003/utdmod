package com.utdmod.integration;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertFalse;

/**
 * Headless proof that the optional-integration bootstrap degrades safely.
 *
 * <p>When the companion mod (and, in the unit-test runtime, Fabric Loader itself) is absent, no
 * integration class may be resolved and nothing may be registered. This is the property that keeps
 * the companion types out of UTD's entrypoint class-loading graph.
 */
class IntegrationManagerTest {

    private static final String JUSTQUESTS_INTEGRATION_CLASS =
        "com.utdmod.integration.justquests.UTDJustQuestsIntegration";
    private static final String SCRIPTOR_INTEGRATION_CLASS =
        "com.utdmod.integration.scriptor.UTDScriptorIntegration";

    @Test
    void absentCompanionIsNotReportedAsLoaded() {
        assertFalse(IntegrationManager.isModLoaded("justquests"),
            "justquests is only a modCompileOnly dependency and must not be present in tests");
        assertFalse(IntegrationManager.isModLoaded("scriptor"),
            "scriptor is only a modCompileOnly dependency and must not be present in tests");
    }

    @Test
    void absentCompanionIsNeverLoaded() {
        assertFalse(IntegrationManager.loadIfPresent("justquests", JUSTQUESTS_INTEGRATION_CLASS),
            "loadIfPresent must return false rather than resolving the integration class");
        assertFalse(IntegrationManager.loadIfPresent("scriptor", SCRIPTOR_INTEGRATION_CLASS),
            "loadIfPresent must return false rather than resolving the integration class");
    }

    @Test
    void fullBootstrapIsASafeNoOpWhenNoCompanionIsPresent() {
        // registerOptionalIntegrations() is what UTD's main entrypoint calls. With no companion and
        // no Fabric Loader it must complete normally (no throw, no class resolution).
        assertDoesNotThrow(IntegrationManager::registerOptionalIntegrations,
            "the companion-free bootstrap must never break UTD startup");
        assertFalse(IntegrationManager.isModLoaded("jade"),
            "jade is a suggested companion and must not be present in the test runtime");
    }
}
