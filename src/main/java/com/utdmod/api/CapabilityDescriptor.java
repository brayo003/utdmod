package com.utdmod.api;

/**
 * One state-provider capability and its version.
 *
 * <p>A companion uses {@link UTDStateProvider#getCapabilities()} to discover which snapshot
 * families this UTD build supports without probing every method. The {@code id} is a stable,
 * machine-readable identifier; {@code version} is bumped on a breaking change to that family's
 * contract and left unchanged for additive fields.
 *
 * @param id      stable capability identifier (for example {@code "semantics"})
 * @param version contract version for the named family
 */
public record CapabilityDescriptor(String id, int version) {
    public CapabilityDescriptor {
        if (id == null || id.isEmpty()) {
            throw new IllegalArgumentException("capability id must not be null or empty");
        }
        if (version < 1) {
            throw new IllegalArgumentException("capability version must be >= 1");
        }
    }
}
