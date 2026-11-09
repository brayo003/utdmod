package com.utdmod.registry;

import com.utdmod.UTDMod;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.minecraft.entity.attribute.EntityAttributes;

public class ModEntityAttributes {

    public static void registerTensionSerpentAttributes() {
        // Attributes will be registered when entity is properly defined
        // Serpent attributes registered
    }

    public static void registerTensionWraithAttributes() {
        // Use the entity's own builder which extends HostileEntity.createHostileAttributes().
        // HostileEntity includes GENERIC_FOLLOW_RANGE, required by MobEntity's pathfinding
        // navigation constructor. Using LivingEntity.createLivingAttributes() omits it and
        // causes IllegalArgumentException: Can't find attribute generic.follow_range at spawn.
        FabricDefaultAttributeRegistry.register(
            ModEntities.TENSION_WRAITH,
            com.utdmod.entity.TensionWraithEntity.createTensionWraithAttributes()
        );
        // Wraith attributes registered
    }

    public static void registerAllAttributes() {
        registerTensionSerpentAttributes();
        registerTensionWraithAttributes();
    }
}
