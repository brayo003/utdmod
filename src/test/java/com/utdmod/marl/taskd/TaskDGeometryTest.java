package com.utdmod.marl.taskd;

import java.util.List;

import net.minecraft.util.math.ChunkPos;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class TaskDGeometryTest {

    @Test
    void testSourceChunk() {
        assertEquals(TaskDContract.SITE_0, TaskDGeometry.sourceChunk(0));
        assertEquals(TaskDContract.SITE_1, TaskDGeometry.sourceChunk(1));
    }

    @Test
    void testOppositeSource() {
        assertEquals(TaskDContract.SITE_1, TaskDGeometry.oppositeSource(TaskDContract.SITE_0));
        assertEquals(TaskDContract.SITE_0, TaskDGeometry.oppositeSource(TaskDContract.SITE_1));
    }

    @Test
    void testRelayChunkForAction() {
        assertEquals(TaskDContract.RELAY_SITE_0, TaskDGeometry.relayChunkForAction(1));
        assertEquals(TaskDContract.RELAY_SITE_1, TaskDGeometry.relayChunkForAction(2));
    }

    @Test
    void testOppositeRelay() {
        assertEquals(TaskDContract.RELAY_SITE_1, TaskDGeometry.oppositeRelay(TaskDContract.RELAY_SITE_0));
        assertEquals(TaskDContract.RELAY_SITE_0, TaskDGeometry.oppositeRelay(TaskDContract.RELAY_SITE_1));
    }

    @Test
    void testSourceTarget() {
        assertTrue(TaskDGeometry.isSourceTarget(TaskDContract.SITE_0));
        assertTrue(TaskDGeometry.isSourceTarget(TaskDContract.SITE_1));
        assertFalse(TaskDGeometry.isSourceTarget(TaskDContract.RELAY_SITE_0));
    }

    @Test
    void testRelayTarget() {
        assertTrue(TaskDGeometry.isRelayTarget(TaskDContract.RELAY_SITE_0));
        assertTrue(TaskDGeometry.isRelayTarget(TaskDContract.RELAY_SITE_1));
        assertFalse(TaskDGeometry.isRelayTarget(TaskDContract.HUB));
    }

    @Test
    void validateTargetForRole_producer() {
        try {
            TaskDGeometry.validateTargetForRole(TaskDRole.PRODUCER, TaskDContract.SITE_0);
            // should pass
        } catch (IllegalArgumentException e) {
            fail("validateTargetForRole producer should not throw for SITE_0: " + e.getMessage());
        }
    }

    @Test
    void validateTargetFor_role_relay() {
        try {
            TaskDGeometry.validateTargetForRole(TaskDRole.RELAY, TaskDContract.RELAY_SITE_0);
            // should pass
        } catch (IllegalArgumentException e) {
            fail("validateTargetForRole relay should not throw for RELAY_SITE_0: " + e.getMessage());
        }
    }

    @Test
    void validateTargetFor_role_wrong() {
        assertThrows(IllegalArgumentException.class,
            () -> TaskDGeometry.validateTargetForRole(TaskDRole.PRODUCER, TaskDContract.RELAY_SITE_0),
            "producer target must be SITE_0 or SITE_1");
        assertThrows(IllegalArgumentException.class,
            () -> TaskDGeometry.validateTargetForRole(TaskDRole.RELAY, TaskDContract.SITE_0),
            "relay target must be RELAY_SITE_0 or RELAY_SITE_1");
    }

    @Test
    void testCandidateChunks() {
        List<ChunkPos> candidates = TaskDContract.CANDIDATE_CHUNKS;
        assertEquals(6, candidates.size());
        List<ChunkPos> expected = List.of(
            TaskDContract.SITE_0, TaskDContract.HUB, TaskDContract.SITE_1,
            TaskDContract.RELAY_SITE_0, TaskDContract.RELAY_DECIDER, TaskDContract.RELAY_SITE_1
        );
        for (int i = 0; i < expected.size(); i++) {
            assertEquals(expected.get(i), candidates.get(i),
                "candidate[" + i + "] should be " + expected.get(i));
        }
    }
}
