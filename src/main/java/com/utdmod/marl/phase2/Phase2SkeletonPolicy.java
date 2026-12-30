package com.utdmod.marl.phase2;

/** Separate Phase 2 stateless policy interface using the richer 55-D observation. */
public interface Phase2SkeletonPolicy {
    String policyId();
    String modelVersion();
    String observationSchemaId();
    String actionSchemaId();
    Phase2PolicyOutput decide(Phase2Observation observation, long tick);
}
