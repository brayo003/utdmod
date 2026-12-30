package com.utdmod.marl.taskd;

import java.util.Properties;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class TaskDConfigTest {

    @BeforeEach
    void resetConfig() {
        TaskDConfig.reset();
    }

    @Test
    void testDefaultValues() {
        assertFalse(TaskDConfig.enabled);
        assertEquals("utd-taskd-experiment-v1", TaskDConfig.experimentId);
        assertEquals(TaskDRole.PRODUCER, TaskDConfig.producerRole);
        assertEquals(TaskDRole.DECIDER, TaskDConfig.receiverRole);
        assertEquals("correct", TaskDConfig.relayPlacement);
        assertEquals(4101, TaskDConfig.policySeed);
        assertFalse(TaskDConfig.telemetryEnabled);
        assertFalse(TaskDConfig.taskActivationEnabled);
    }

    @Test
    void testLoadDefaults() {
        Properties props = new Properties();
        TaskDConfig.load(props);
        assertFalse(TaskDConfig.enabled);
        assertEquals("utd-taskd-experiment-v1", TaskDConfig.experimentId);
    }

    @Test
    void testLoadEnabled() {
        Properties props = new Properties();
        props.setProperty("marl_taskd_enabled", "true");
        TaskDConfig.load(props);
        assertTrue(TaskDConfig.enabled);
    }

    @Test
    void testLoadExperimentId() {
        Properties props = new Properties();
        props.setProperty("marl_taskd_experiment_id", "custom-exp-v2");
        TaskDConfig.load(props);
        assertEquals("custom-exp-v2", TaskDConfig.experimentId);
    }

    @Test
    void testLoadPlacementCorrect() {
        Properties props = new Properties();
        props.setProperty("marl_taskd_relay_placement", "correct");
        TaskDConfig.load(props);
        assertEquals("correct", TaskDConfig.relayPlacement);
    }

    @Test
    void testLoadPlacementWrong() {
        Properties props = new Properties();
        props.setProperty("marl_taskd_relay_placement", "wrong");
        TaskDConfig.load(props);
        assertEquals("wrong", TaskDConfig.relayPlacement);
    }

    @Test
    void testLoadPolicySeed() {
        Properties props = new Properties();
        props.setProperty("marl_taskd_policy_seed", "4105");
        TaskDConfig.load(props);
        assertEquals(4105, TaskDConfig.policySeed);
    }

    @Test
    void testLoadPolicySeedOutOfRange() {
        Properties props = new Properties();
        props.setProperty("marl_taskd_policy_seed", "4200");
        TaskDConfig.load(props);
        assertEquals(4101, TaskDConfig.policySeed); // fallback
    }

    @Test
    void testSetters() {
        TaskDConfig.setEnabled(true);
        assertTrue(TaskDConfig.enabled);
        TaskDConfig.setExperimentId("my-experiment");
        assertEquals("my-experiment", TaskDConfig.experimentId);
        TaskDConfig.setTaskActivationEnabled(true);
        assertTrue(TaskDConfig.taskActivationEnabled);
        TaskDConfig.setRelayPlacement("wrong");
        assertEquals("wrong", TaskDConfig.relayPlacement);
    }

    @Test
    void testReset() {
        TaskDConfig.setEnabled(true);
        TaskDConfig.setRelayPlacement("wrong");
        TaskDConfig.setPolicySeed(4109);
        TaskDConfig.reset();
        assertFalse(TaskDConfig.enabled);
        assertEquals("utd-taskd-experiment-v1", TaskDConfig.experimentId);
        assertEquals("correct", TaskDConfig.relayPlacement);
        assertEquals(4101, TaskDConfig.policySeed);
        assertFalse(TaskDConfig.taskActivationEnabled);
    }
}
