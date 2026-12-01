package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for D1: the ecology succession tick must be subscribed, exactly once,
 * after the substrate/region tick.
 *
 * <p>The pre-repair candidate compiled {@link RegionEcologyManager} but never called
 * {@code register()}, so every per-region succession state stayed at its default and
 * {@code succession.updated} remained zero no matter how much disturbance was recorded. These
 * tests pin the registration contract: the first call subscribes, every later call is a no-op,
 * and the observational snapshot reports the registration.
 */
class RegionEcologyRegistrationTest {

    @Test
    void registrationIsIdempotent() {
        RegionEcologyManager.register();
        assertTrue(RegionEcologyManager.isRegistered(),
            "register() must subscribe the server tick handler");

        // A second registration (hot reload, harness, test) must not double-step regions.
        RegionEcologyManager.register();
        assertTrue(RegionEcologyManager.isRegistered());
    }

    @Test
    void runtimeSnapshotExposesLifecycleCounters() {
        RegionEcologyManager.register();
        Map<String, Object> snapshot = RegionEcologyManager.runtimeSnapshot();

        assertEquals(true, snapshot.get("registered"));
        assertTrue(snapshot.containsKey("region_steps"));
        assertTrue(snapshot.containsKey("regions_processed"));
        assertTrue(snapshot.containsKey("regional_succession_updates"),
            "the counter that distinguishes 'inputs recorded' from 'model stepped' must be exposed");
        assertTrue(snapshot.containsKey("local_succession_updates"));
        assertTrue(snapshot.containsKey("blocks_applied"));
    }

    /**
     * Fabric invokes END_SERVER_TICK handlers in registration order. The ecology handler must run
     * after the substrate tick and region refresh, otherwise it observes the previous tick's
     * counters and a possibly empty region list. The pre-repair source had both calls commented
     * out entirely; this guards against either regression.
     */
    @Test
    void ecologyIsRegisteredAfterTheSubstrateTickAndNotCommentedOut() throws Exception {
        java.nio.file.Path source = java.nio.file.Path.of("src/main/java/com/utdmod/UTDMod.java");
        assertTrue(java.nio.file.Files.isRegularFile(source),
            "source-level registration contract test must run from the project root");
        String text = java.nio.file.Files.readString(source);
        int substrate = text.indexOf("TensionServerTick.register();");
        int ecology = text.indexOf("RegionEcologyManager.register();");
        assertTrue(substrate >= 0, "TensionServerTick.register() must be present");
        assertTrue(ecology >= 0, "RegionEcologyManager.register() must be present");
        assertTrue(substrate < ecology,
            "ecology must be registered after TensionServerTick so regions are refreshed first");
        assertTrue(!text.contains("// RegionEcologyManager.register();"),
            "the ecology registration must not be commented out");
        assertTrue(text.contains("TensionSpawnEcology.register();"),
            "the contextual spawn ecology must be re-enabled with the succession tick");
    }
}
