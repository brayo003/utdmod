package com.utdmod.api;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for {@link SubstrateSourceRegistry}: registration, rate limiting, enforcement toggle,
 * and lifecycle (clearAll).
 */
class SubstrateSourceRegistryTest {

    @BeforeEach
    void setUp() {
        SubstrateSourceRegistry.clearAll();
        SubstrateSourceRegistry.enableEnforcement();
    }

    @AfterEach
    void tearDown() {
        SubstrateSourceRegistry.clearAll();
        SubstrateSourceRegistry.enableEnforcement();
    }

    @Test
    void registerAndIsRegistered() {
        assertFalse(SubstrateSourceRegistry.isRegistered("mymod:source_a"));
        SubstrateSourceRegistry.register("mymod:source_a");
        assertTrue(SubstrateSourceRegistry.isRegistered("mymod:source_a"));
    }

    @Test
    void registerDuplicateThrows() {
        SubstrateSourceRegistry.register("mymod:dup");
        assertThrows(IllegalArgumentException.class,
                () -> SubstrateSourceRegistry.register("mymod:dup"));
    }

    @Test
    void registerNullOrBlankThrows() {
        assertThrows(IllegalArgumentException.class,
                () -> SubstrateSourceRegistry.register(null));
        assertThrows(IllegalArgumentException.class,
                () -> SubstrateSourceRegistry.register("   "));
    }

    @Test
    void registerCustomRateLimitZeroThrows() {
        assertThrows(IllegalArgumentException.class,
                () -> SubstrateSourceRegistry.register("mymod:bad", 0));
    }

    @Test
    void unregisteredSourceRejected() {
        assertFalse(SubstrateSourceRegistry.tryAccept("unknown:src", 0, 0, 100L));
    }

    @Test
    void firstEventInWindowAccepted() {
        SubstrateSourceRegistry.register("mymod:src");
        assertTrue(SubstrateSourceRegistry.tryAccept("mymod:src", 0, 0, 100L));
    }

    @Test
    void secondEventInSameWindowRateLimited() {
        SubstrateSourceRegistry.register("mymod:src");
        SubstrateSourceRegistry.tryAccept("mymod:src", 0, 0, 100L); // consume the slot
        assertFalse(SubstrateSourceRegistry.tryAccept("mymod:src", 0, 0, 102L)); // still inside 5-tick window
    }

    @Test
    void eventAfterWindowIsAccepted() {
        SubstrateSourceRegistry.register("mymod:src");
        SubstrateSourceRegistry.tryAccept("mymod:src", 0, 0, 100L);
        assertTrue(SubstrateSourceRegistry.tryAccept("mymod:src", 0, 0, 106L)); // window expired
    }

    @Test
    void differentChunksAreIndependent() {
        SubstrateSourceRegistry.register("mymod:src");
        assertTrue(SubstrateSourceRegistry.tryAccept("mymod:src", 0, 0, 100L));
        assertTrue(SubstrateSourceRegistry.tryAccept("mymod:src", 1, 0, 100L)); // different chunk
    }

    @Test
    void enforcementDisabledAllowsUnregistered() {
        SubstrateSourceRegistry.disableEnforcementForTesting();
        assertTrue(SubstrateSourceRegistry.tryAccept("anyone:anything", 0, 0, 1L));
    }

    @Test
    void clearAllResetsRegistrations() {
        SubstrateSourceRegistry.register("mymod:src");
        SubstrateSourceRegistry.clearAll();
        assertEquals(0, SubstrateSourceRegistry.registeredCount());
        assertFalse(SubstrateSourceRegistry.isRegistered("mymod:src"));
    }

    @Test
    void registeredCountReflectsRegistrations() {
        assertEquals(0, SubstrateSourceRegistry.registeredCount());
        SubstrateSourceRegistry.register("mymod:a");
        SubstrateSourceRegistry.register("mymod:b");
        assertEquals(2, SubstrateSourceRegistry.registeredCount());
    }

    @Test
    void utdOwnSourceIdsRegisterCleanly() {
        // Confirm UTD's own integration source IDs are valid identifiers.
        SubstrateSourceRegistry.register("utdmod:scriptor_spell");
        SubstrateSourceRegistry.register("utdmod:justquests_reward");
        assertTrue(SubstrateSourceRegistry.isRegistered("utdmod:scriptor_spell"));
        assertTrue(SubstrateSourceRegistry.isRegistered("utdmod:justquests_reward"));
    }
}
