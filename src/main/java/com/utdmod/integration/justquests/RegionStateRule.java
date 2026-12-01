package com.utdmod.integration.justquests;

import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;

import java.util.Optional;

/**
 * Companion-free predicate backing the {@code utdmod:region_state} and {@code utdmod:discover_region}
 * JustQuests objectives.
 *
 * <p>It is deliberately free of any JustQuests type so it can be unit-tested headlessly: the mod's
 * objective records only decode JSON and delegate here. The rule evaluates the <em>local</em>
 * environment snapshot for the player's own dimension and chunk; it never reads a global aggregate.
 *
 * <p>Missing state is never treated as a genuine zero: a snapshot that is not backed by a loaded
 * chunk with real substrate ({@code AVAILABLE} or {@code NO_REGION}) is rejected outright. A rule
 * with {@code requireRegionPresent} set additionally rejects any chunk without a region.
 *
 * @param requiredState       exact region-state name required (for example {@code ANCIENT}); empty
 *                            means any state
 * @param minAge              minimum region age in ticks
 * @param minMaturity         minimum region maturity
 * @param minChunks           minimum region chunk count ({@code 0} disables the check)
 * @param requireRegionPresent whether a region must exist at the queried chunk
 */
public record RegionStateRule(
    Optional<String> requiredState,
    int minAge,
    double minMaturity,
    int minChunks,
    boolean requireRegionPresent) {

    public boolean matches(EnvironmentSnapshot env) {
        if (env == null) {
            return false;
        }
        UTDEnvironmentApi.Availability availability = env.availability();
        if (availability != UTDEnvironmentApi.Availability.AVAILABLE
            && availability != UTDEnvironmentApi.Availability.NO_REGION) {
            return false;
        }
        if (requireRegionPresent && !env.hasRegion()) {
            return false;
        }
        if (requiredState.isPresent()) {
            if (!env.hasRegion()) {
                return false;
            }
            if (!requiredState.get().equalsIgnoreCase(env.regionState())) {
                return false;
            }
        }
        if (env.regionAge() < minAge) {
            return false;
        }
        if (env.regionMaturity() < minMaturity) {
            return false;
        }
        if (minChunks > 0 && env.regionChunks() < minChunks) {
            return false;
        }
        return true;
    }

    /** Objective progress contribution: {@code 1} when the condition holds, otherwise {@code 0}. */
    public int amount(EnvironmentSnapshot env) {
        return matches(env) ? 1 : 0;
    }
}
