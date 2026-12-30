package com.utdmod.marl.taskd;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import org.junit.jupiter.api.Test;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

import static org.junit.jupiter.api.Assertions.*;

class TaskDPolicyModelTest {

    @Test
    void testAllTwentyFrozenModelsLoadAndInfer() {
        for (int seed = 4101; seed <= 4110; seed++) {
            for (TaskDRole role : new TaskDRole[]{TaskDRole.RELAY, TaskDRole.DECIDER}) {
                TaskDPolicyModel model = TaskDPolicyModel.loadBundled(seed, role);
                assertEquals(seed, model.trainingSeed());
                assertEquals(role.modelRoleSuffix(), model.role());
                TaskDPolicyOutput output = model.infer(new double[TaskDContract.FULL_DIM]);
                assertTrue(output.greedyAction() >= 0 && output.greedyAction() < TaskDContract.ACTION_DIM);
                assertEquals(1.0, java.util.Arrays.stream(output.probabilities()).sum(), 1e-12);
            }
        }
    }

    @Test
    void testLoadSeed4101A1() throws Exception {
        InputStream in = TaskDPolicyModel.class
            .getResourceAsStream("/com/utdmod/marl/taskd/models/D_B_SHARED_seed4101_A1.model.json");
        assertNotNull(in, "model resource not found on classpath: /com/utdmod/marl/taskd/models/D_B_SHARED_seed4101_A1.model.json");
        TaskDPolicyModel model = TaskDPolicyModel.load(new InputStreamReader(in, StandardCharsets.UTF_8), "load-seed4101-A1");
        assertNotNull(model);
        assertEquals(4101, model.trainingSeed());
        assertEquals("A1", model.role());
        assertEquals("B_SHARED", model.condition());
        assertEquals(32, model.hiddenSize());
        assertEquals(10, model.copyInputOffset().length);
        assertEquals(10, model.copyInputScale().length);
    }

    @Test
    void testLoadSeed4101A2() throws Exception {
        InputStream in = TaskDPolicyModel.class
            .getResourceAsStream("/com/utdmod/marl/taskd/models/D_B_SHARED_seed4101_A2.model.json");
        assertNotNull(in);
        TaskDPolicyModel model = TaskDPolicyModel.load(new InputStreamReader(in, StandardCharsets.UTF_8), "load-seed4101-A2");
        assertNotNull(model);
        assertEquals(4101, model.trainingSeed());
        assertEquals("A2", model.role());
        assertEquals("B_SHARED", model.condition());
        assertEquals(32, model.hiddenSize());
        assertEquals(10, model.copyInputOffset().length);
        assertEquals(10, model.copyInputScale().length);
    }

    @Test
    void testLoadNotFound() throws Exception {
        InputStream in = TaskDPolicyModel.class
            .getResourceAsStream("/com/utdmod/marl/taskd/models/NOTFOUND.model.json");
        assertNull(in);
        assertThrows(TaskDPolicyException.class, () -> TaskDPolicyModel.load(null, "test"));
    }

    @Test
    void testModelCheckpointMetadata() throws Exception {
        JsonObject root = JsonParser.parseReader(new java.io.BufferedReader(
            new java.io.InputStreamReader(
                TaskDPolicyModel.class.getResourceAsStream(
                    "/com/utdmod/marl/taskd/models/D_B_SHARED_seed4101_A1.model.json"),
                java.nio.charset.StandardCharsets.UTF_8))).getAsJsonObject();

        assertTrue(root.has("schema"));
        assertTrue(root.has("model_type"));
        assertTrue(root.has("observation_dimension"));
        assertTrue(root.has("action_dimension"));
        assertTrue(root.has("hidden_size"));
        assertTrue(root.has("input_offset"));
        assertTrue(root.has("input_scale"));
        assertEquals(10, root.get("observation_dimension").getAsInt());
        assertEquals(3, root.get("action_dimension").getAsInt());
        assertEquals(32, root.get("hidden_size").getAsInt());
        assertEquals("float64", root.get("numeric_dtype").getAsString());
    }
}
