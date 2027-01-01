package com.utdmod.marl.phase10;

/** Learned Phase 10 policy interface. Implementations receive the complete 91-D observation. */
public interface Phase10SkeletonPolicy {
    String policyId();
    String modelVersion();
    String observationSchemaId();
    String actionSchemaId();
    Phase10PolicyOutput decide(Phase10Observation observation, long tick);
}
