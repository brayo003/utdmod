package com.utdmod.core;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Teleport/respawn discontinuities must not be treated as locomotion.
 *
 * <p>The Phase 9 live walk initially over-deposited traversal exposure because a teleport from
 * spawn to the test corridor arrived as one enormous displacement. The ledger is distance-based,
 * so an unguarded teleport would create a false trail. This predicate is the production guard.
 */
class MovementDiscontinuityTest {

    @Test
    void ordinaryWalkingIsNotADiscontinuity() {
        assertFalse(TensionServerTick.isPositionDiscontinuity(0.25, 0.0, 0.0));
        assertFalse(TensionServerTick.isPositionDiscontinuity(0.0, -0.1, 0.3));
        assertFalse(TensionServerTick.isPositionDiscontinuity(0.4, 0.6, 0.4));
    }

    @Test
    void sprintJumpAndElytraCruiseAreNotDiscontinuities() {
        assertFalse(TensionServerTick.isPositionDiscontinuity(0.9, 0.42, 0.0));
        assertFalse(TensionServerTick.isPositionDiscontinuity(2.5, 1.5, 0.0));
    }

    @Test
    void teleportIsADiscontinuity() {
        assertTrue(TensionServerTick.isPositionDiscontinuity(30.5, 86.0, 9.5));
        assertTrue(TensionServerTick.isPositionDiscontinuity(5.0, 0.0, 0.0));
        assertTrue(TensionServerTick.isPositionDiscontinuity(0.0, -12.0, 0.0));
    }

    @Test
    void teleportDestinationIsMarkedObservedWithoutExploration() {
        UUID player = UUID.randomUUID();
        ChunkPos destination = new ChunkPos(40, 40);
        assertFalse(TensionServerTick.isChunkObserved(player, destination));
        TensionServerTick.markChunkObserved(player, destination);
        assertTrue(TensionServerTick.isChunkObserved(player, destination),
            "the stationary tick after a teleport must not emit a first-entry EXPLORATION impulse");
    }

    @Test
    void fallingWithoutTeleportDoesNotTripHorizontalGuard() {
        // A long fall is vertical-only; horizontal displacement stays below the guard.
        assertFalse(TensionServerTick.isPositionDiscontinuity(0.1, -3.9, 0.1));
    }
}
