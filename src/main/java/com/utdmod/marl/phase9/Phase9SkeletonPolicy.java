package com.utdmod.marl.phase9;

/** Separate Phase 9 stateless learned policy interface using the 85-D observation. */
public interface Phase9SkeletonPolicy {
    String policyId();
    String modelVersion();
    String observationSchemaId();
    String actionSchemaId();
    Phase9PolicyOutput decide(Phase9Observation observation, long tick);
}
