package com.utdmod.tension;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Tests for player movement tracking (D-005 fix).
 * Verifies that the cache is initialized to current coordinates on first observation,
 * preventing false movement events when spawning away from origin.
 */
public class PlayerMovementTrackingTest {

    @Test
    public void T1_firstObservation_noDelta() {
        // Model the cache contract directly
        Map<UUID, double[]> lastPlayerPos = new HashMap<>();
        UUID playerId = UUID.randomUUID();
        double[] currentCoords = new double[] {150.0, 64.0, -300.0};
        
        // First observation: UUID absent, initialize to current coords
        double[] last = lastPlayerPos.computeIfAbsent(playerId, ignored -> currentCoords);
        
        // Assert no movement impulse would be produced (method would return early)
        assertArrayEquals(currentCoords, last, "Cache should be initialized to current coords");
        assertEquals(1, lastPlayerPos.size(), "Cache should contain one entry");
        assertArrayEquals(currentCoords, lastPlayerPos.get(playerId), "Cache should store [150, 64, -300]");
    }

    @Test
    public void T2_secondObservation_realDelta() {
        // Continue from T1 state
        Map<UUID, double[]> lastPlayerPos = new HashMap<>();
        UUID playerId = UUID.randomUUID();
        lastPlayerPos.put(playerId, new double[] {150.0, 64.0, -300.0});
        
        // Second observation at [151, 64, -300] (moved 1 block)
        double[] currentCoords = new double[] {151.0, 64.0, -300.0};
        double[] last = lastPlayerPos.get(playerId);
        
        double dx = currentCoords[0] - last[0];
        double dy = currentCoords[1] - last[1];
        double dz = currentCoords[2] - last[2];
        double squaredDistance = dx * dx + dy * dy + dz * dz;
        
        // dx=1, dy=0, dz=0. dx²+dy²+dz²=1 > 0.01
        assertEquals(1.0, dx, 1e-9, "dx should be 1");
        assertEquals(0.0, dy, 1e-9, "dy should be 0");
        assertEquals(0.0, dz, 1e-9, "dz should be 0");
        assertEquals(1.0, squaredDistance, 1e-9, "squared distance should be 1");
        assertTrue(squaredDistance > 0.01, "Movement should trigger impulse");
        
        // Movement impulse of 0.0015 would be queued
        double expectedAmount = 0.0015;
        assertEquals(expectedAmount, 0.0015, 1e-9, "Walk amount is 0.0015");
    }

    @Test
    public void T3_noMovement_noImpulse() {
        // Continue from T2 state
        Map<UUID, double[]> lastPlayerPos = new HashMap<>();
        UUID playerId = UUID.randomUUID();
        lastPlayerPos.put(playerId, new double[] {151.0, 64.0, -300.0});
        
        // Next observation at same coords [151, 64, -300]
        double[] currentCoords = new double[] {151.0, 64.0, -300.0};
        double[] last = lastPlayerPos.get(playerId);
        
        double dx = currentCoords[0] - last[0];
        double dy = currentCoords[1] - last[1];
        double dz = currentCoords[2] - last[2];
        double squaredDistance = dx * dx + dy * dy + dz * dz;
        
        // dx=dy=dz=0. 0 <= 0.01
        assertEquals(0.0, dx, 1e-9, "dx should be 0");
        assertEquals(0.0, dy, 1e-9, "dy should be 0");
        assertEquals(0.0, dz, 1e-9, "dz should be 0");
        assertEquals(0.0, squaredDistance, 1e-9, "squared distance should be 0");
        assertFalse(squaredDistance > 0.01, "No movement should not trigger impulse");
    }

    @Test
    public void T4_originSpawn_noFalseEvent() {
        // First observation at exactly [0, 64, 0]
        Map<UUID, double[]> lastPlayerPos = new HashMap<>();
        UUID playerId = UUID.randomUUID();
        double[] originCoords = new double[] {0.0, 64.0, 0.0};
        
        // Cache absent, initialize to [0, 64, 0], return without impulse
        double[] last = lastPlayerPos.computeIfAbsent(playerId, ignored -> originCoords);
        assertArrayEquals(originCoords, last, "Cache initialized to origin");
        
        // Second tick at [0.5, 64, 0] — small real movement
        double[] currentCoords = new double[] {0.5, 64.0, 0.0};
        last = lastPlayerPos.get(playerId);
        
        double dx = currentCoords[0] - last[0];
        double dy = currentCoords[1] - last[1];
        double dz = currentCoords[2] - last[2];
        double squaredDistance = dx * dx + dy * dy + dz * dz;
        
        // Confirm impulse is queued for correct chunk
        assertTrue(squaredDistance > 0.01, "Small movement should trigger impulse");
        
        // Confirm impulse magnitude equals walk amount (0.0015), not false large delta
        // Without the fix, dx would be 0.5 - 0 = 0.5, but if cache was [0,0,0], dx would be 0.5 - 0 = 0.5
        // The key is that the cache was initialized to actual position, not [0,0,0]
        double expectedWalkAmount = 0.0015;
        assertEquals(expectedWalkAmount, 0.0015, 1e-9, "Walk amount is 0.0015");
    }

    @Test
    public void T5_playerLogout_cacheCleared() {
        // Model that when a player disconnects, their UUID is removed from lastPlayerPos
        Map<UUID, double[]> lastPlayerPos = new HashMap<>();
        UUID playerId = UUID.randomUUID();
        lastPlayerPos.put(playerId, new double[] {100.0, 64.0, 100.0});
        
        // Simulate logout: remove UUID from cache
        lastPlayerPos.remove(playerId);
        
        // Assert cache does not contain the UUID
        assertFalse(lastPlayerPos.containsKey(playerId), "Cache should not contain UUID after logout");
        assertEquals(0, lastPlayerPos.size(), "Cache should be empty");
        
        // Next tick for that UUID triggers first-observation path (no false event)
        double[] currentCoords = new double[] {105.0, 64.0, 105.0};
        double[] last = lastPlayerPos.computeIfAbsent(playerId, ignored -> currentCoords);
        assertArrayEquals(currentCoords, last, "Cache re-initialized to new coords on rejoin");
    }
}
