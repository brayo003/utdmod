package com.utdmod.marl.taskd;

import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class TaskDContractTest {

    @Test
    void testIsValidCondition() {
        assertTrue(TaskDContract.isValidCondition("B_SHARED"));
        assertTrue(TaskDContract.isValidCondition("D_RELAY_WRONG"));
        assertTrue(TaskDContract.isValidCondition("C_ABLATION"));
        assertTrue(TaskDContract.isValidCondition("D_BOTH_WRONG"));
        assertTrue(TaskDContract.isValidCondition("C_RELAY_IRRELEVANT"));
        assertFalse(TaskDContract.isValidCondition("UNKNOWN"));
        assertFalse(TaskDContract.isValidCondition(""));
    }

    @Test
    void testConditionsList() {
        List<String> conditions = TaskDContract.CONDITIONS;
        assertEquals(8, conditions.size());
        assertTrue(conditions.contains("B_SHARED"));
        assertTrue(conditions.contains("D_RELAY_WRONG"));
    }

    @Test
    void testGeometryConstants() {
        assertNotNull(TaskDContract.HUB);
        assertNotNull(TaskDContract.SITE_0);
        assertNotNull(TaskDContract.SITE_1);
        assertNotNull(TaskDContract.RELAY_SITE_0);
        assertNotNull(TaskDContract.RELAY_DECIDER);
        assertNotNull(TaskDContract.RELAY_SITE_1);
        assertEquals(0, TaskDContract.HUB.x);
        assertEquals(0, TaskDContract.HUB.z);
        assertEquals(-1, TaskDContract.SITE_0.x);
        assertEquals(0, TaskDContract.SITE_0.z);
        assertEquals(1, TaskDContract.SITE_1.x);
        assertEquals(0, TaskDContract.SITE_1.z);
        assertEquals(10, TaskDContract.RELAY_SITE_0.x);
        assertEquals(0, TaskDContract.RELAY_SITE_0.z);
        assertEquals(11, TaskDContract.RELAY_DECIDER.x);
        assertEquals(0, TaskDContract.RELAY_DECIDER.z);
        assertEquals(12, TaskDContract.RELAY_SITE_1.x);
        assertEquals(0, TaskDContract.RELAY_SITE_1.z);
    }

    @Test
    void testDescriptorHasExpectedKeys() {
        Map<String, Object> m = TaskDContract.descriptor();
        assertNotNull(m);
        assertTrue(m.containsKey("implementation_version"));
        assertTrue(m.containsKey("observation_schema_id"));
        assertTrue(m.containsKey("action_schema_id"));
        assertTrue(m.containsKey("telemetry_schema_id"));
        assertTrue(m.containsKey("model_schema"));
        assertTrue(m.containsKey("model_type"));
        assertTrue(m.containsKey("ordinary_dimension"));
        assertTrue(m.containsKey("substrate_dimension"));
        assertTrue(m.containsKey("full_dimension"));
        assertTrue(m.containsKey("action_dimension"));
        assertTrue(m.containsKey("ordinary_feature_names"));
        assertTrue(m.containsKey("substrate_feature_names"));
        assertTrue(m.containsKey("conditions"));
        assertTrue(m.containsKey("condition_semantics"));
        assertTrue(m.containsKey("geometry"));
        assertTrue(m.containsKey("actions"));
        assertEquals(8, ((List<?>) m.get("conditions")).size());
    }
}
