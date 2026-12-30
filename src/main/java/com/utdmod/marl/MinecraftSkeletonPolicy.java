package com.utdmod.marl;

/**
 * Policy interface for the separate Minecraft skeleton controller. Implementations are
 * stateless; per-entity state lives only in {@link MarlSkeletonController}.
 */
public interface MinecraftSkeletonPolicy {
    String policyId();
    String observationSchemaId();
    String actionSchemaId();
    MinecraftPolicyOutput decide(MinecraftObservation observation, long tick);
}
