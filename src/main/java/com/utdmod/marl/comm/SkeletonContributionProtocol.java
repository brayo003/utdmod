package com.utdmod.marl.comm;

import com.utdmod.api.SubstrateSourceRegistry;
import net.minecraft.util.Identifier;

import java.util.Locale;
import java.util.UUID;

/** Versioned identifiers and per-skeleton source registration for the contribution pathway. */
public final class SkeletonContributionProtocol {
    public static final Identifier EVENT_TYPE =
        new Identifier("utdmod", "skeleton_contribution");
    public static final int MAPPING_VERSION = 1;
    public static final String SOURCE_PREFIX = "utdmod:skeleton_";

    private SkeletonContributionProtocol() {}

    public static String sourceId(UUID contributorId) {
        if (contributorId == null) {
            throw new IllegalArgumentException("contributorId required");
        }
        return SOURCE_PREFIX + contributorId.toString().replace("-", "").toLowerCase(Locale.ROOT);
    }

    /**
     * Register the per-skeleton source id if absent. Per-UUID ids prevent one skeleton's
     * rate-limit window from dropping another skeleton's contribution.
     */
    public static synchronized void ensureRegistered(UUID contributorId) {
        String id = sourceId(contributorId);
        if (!SubstrateSourceRegistry.isRegistered(id)) {
            SubstrateSourceRegistry.register(id, 1);
        }
    }
}
