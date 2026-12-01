package com.utdmod.integration.justquests;

import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;

/**
 * Companion-free predicate backing the {@code utdmod:substrate_condition} JustQuests objective.
 *
 * <p>Every threshold is a minimum: the condition holds when the local substrate meets or exceeds
 * <em>all</em> configured minima. Only variables that exist and are meaningful in
 * {@link EnvironmentSnapshot} are exposed, and equality is never required.
 *
 * <p>The rule rejects any snapshot that is not backed by real stored substrate: an unloaded chunk,
 * an unavailable world, or a loaded-but-uninitialized chunk can never satisfy a substrate quest.
 * A loaded chunk below the region-formation threshold ({@code NO_REGION}) still carries valid
 * substrate fields and is eligible.
 *
 * @param minLocalTension        minimum derived local tension {@code T(x)}
 * @param minActivation          minimum substrate activation
 * @param minMemory              minimum substrate memory
 * @param minFieldDepth          minimum substrate field depth
 * @param minStructuralResistance minimum substrate structural resistance
 */
public record SubstrateRule(
    double minLocalTension,
    double minActivation,
    double minMemory,
    double minFieldDepth,
    double minStructuralResistance) {

    public boolean matches(EnvironmentSnapshot env) {
        if (env == null) {
            return false;
        }
        UTDEnvironmentApi.Availability availability = env.availability();
        if (availability != UTDEnvironmentApi.Availability.AVAILABLE
            && availability != UTDEnvironmentApi.Availability.NO_REGION) {
            return false;
        }
        return env.localTension() >= minLocalTension
            && env.activation() >= minActivation
            && env.memory() >= minMemory
            && env.fieldDepth() >= minFieldDepth
            && env.structuralResistance() >= minStructuralResistance;
    }

    /** Objective progress contribution: {@code 1} when the condition holds, otherwise {@code 0}. */
    public int amount(EnvironmentSnapshot env) {
        return matches(env) ? 1 : 0;
    }
}
