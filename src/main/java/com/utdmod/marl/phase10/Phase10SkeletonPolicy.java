package com.utdmod.marl.phase10;

/** Separate Phase 9 stateless learned policy interface using the 85-D observation. */
public interface Phase10SkeletonPolicy {
    String policyId();
    String modelVersion();
    String observationSchemaId();
    String actionSchemaId();
    Phase10PolicyOutput decide(Phase10Observation observation, long tick);
}
