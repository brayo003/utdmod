package com.utdmod.marl.taskd;

import com.utdmod.world.taskd.TaskDMinecraftObjective;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class TaskDMinecraftObjectiveContractTest {
    @Test
    void deciderActionsSelectTheContractTargetIndex() {
        assertEquals(-1, TaskDMinecraftObjective.targetIndexForAction(0));
        assertEquals(0, TaskDMinecraftObjective.targetIndexForAction(1));
        assertEquals(1, TaskDMinecraftObjective.targetIndexForAction(2));
        assertEquals(-1, TaskDMinecraftObjective.targetIndexForAction(3));
    }
}
