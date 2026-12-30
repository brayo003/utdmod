package com.utdmod.registry;

import com.utdmod.UTDMod;
import com.utdmod.entity.TensionWraithEntity;
import com.utdmod.entity.TensionSerpentEntity;
import com.utdmod.entity.TaskDProducerEntity;
import com.utdmod.entity.TaskDRelayEntity;
import com.utdmod.entity.TaskDReceiverEntity;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.util.Identifier;

public class ModEntities {

    public static final EntityType<TensionWraithEntity> TENSION_WRAITH = Registry.register(
            Registries.ENTITY_TYPE,
            new Identifier(UTDMod.MOD_ID, "tension_wraith"),
            EntityType.Builder.create(TensionWraithEntity::new, SpawnGroup.MONSTER)
                    .setDimensions(0.75f, 1.5f)
                    .maxTrackingRange(8)
                    .build("tension_wraith")
    );

    public static final EntityType<TensionSerpentEntity> TENSION_SERPENT = Registry.register(
            Registries.ENTITY_TYPE,
            new Identifier(UTDMod.MOD_ID, "tension_serpent"),
            EntityType.Builder.create(TensionSerpentEntity::new, SpawnGroup.MONSTER)
                    .setDimensions(1.0f, 2.0f)
                    .maxTrackingRange(8)
                    .build("tension_serpent")
    );

    public static final EntityType<TaskDProducerEntity> TASKD_PRODUCER = Registry.register(
            Registries.ENTITY_TYPE,
            new Identifier(UTDMod.MOD_ID, "taskd_producer"),
            EntityType.Builder.create(TaskDProducerEntity::new, SpawnGroup.MISC)
                    .setDimensions(0.6f, 1.8f)
                    .maxTrackingRange(10)
                    .trackingTickInterval(1)
                    .build("taskd_producer")
    );

    public static final EntityType<TaskDRelayEntity> TASKD_RELAY = Registry.register(
            Registries.ENTITY_TYPE,
            new Identifier(UTDMod.MOD_ID, "taskd_relay"),
            EntityType.Builder.create(TaskDRelayEntity::new, SpawnGroup.MISC)
                    .setDimensions(0.6f, 1.8f)
                    .maxTrackingRange(10)
                    .trackingTickInterval(1)
                    .build("taskd_relay")
    );

    public static final EntityType<TaskDReceiverEntity> TASKD_RECEIVER = Registry.register(
            Registries.ENTITY_TYPE,
            new Identifier(UTDMod.MOD_ID, "taskd_receiver"),
            EntityType.Builder.create(TaskDReceiverEntity::new, SpawnGroup.MISC)
                    .setDimensions(0.6f, 1.8f)
                    .maxTrackingRange(10)
                    .trackingTickInterval(1)
                    .build("taskd_receiver")
    );

    public static void registerModEntities() {
        // Mod entities registered
    }
}
