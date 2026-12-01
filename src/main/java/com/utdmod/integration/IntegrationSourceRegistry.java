package com.utdmod.integration;

import com.utdmod.api.SubstrateSourceRegistry;

import net.minecraft.util.Identifier;

import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;

/**
 * The integration layer's registered-source table for companion-originated actuation.
 *
 * <p>A source must be registered before use. Registration is additive and idempotent; a source id
 * that is {@code null} or not a valid {@code namespace:path} is rejected.
 *
 * <p><b>Dual-registry consistency.</b> The core sink enforces the public
 * {@link SubstrateSourceRegistry} when it applies an event, so a companion source must be known to
 * <em>both</em> tables or its submission is rejected with {@code SINK_REJECTED}. Registering here
 * therefore mirrors the id into the public registry as well (guarded and idempotent). Because
 * {@code SERVER_STOPPING} clears the public registry, {@link #resyncPublicRegistry()} re-asserts
 * every integration source at server start so the two tables never diverge across a same-JVM
 * world reload.
 */
public final class IntegrationSourceRegistry {

    /** Scriptor spell-originated actuation (decision D-G4). */
    public static final String SCRIPTOR_SPELL = "utdmod:scriptor_spell";

    /** JustQuests reward-originated actuation (decision D-G4). */
    public static final String JUSTQUESTS_REWARD = "utdmod:justquests_reward";

    private static final Set<String> REGISTERED = Collections.synchronizedSet(new LinkedHashSet<>());

    private IntegrationSourceRegistry() {}

    /**
     * Register a source id and mirror it into the public {@link SubstrateSourceRegistry}.
     *
     * @return {@code true} if the id is valid and was newly registered; {@code false} if it was
     *         invalid or already present
     */
    public static boolean register(String sourceId) {
        if (sourceId == null || Identifier.tryParse(sourceId) == null) {
            return false;
        }
        boolean newlyRegistered = REGISTERED.add(sourceId);
        if (newlyRegistered) {
            mirrorIntoPublicRegistry(sourceId);
        }
        return newlyRegistered;
    }

    public static boolean isRegistered(String sourceId) {
        return sourceId != null && REGISTERED.contains(sourceId);
    }

    /** @return an immutable snapshot copy of the registered source ids. */
    public static Set<String> registered() {
        synchronized (REGISTERED) {
            return Set.copyOf(REGISTERED);
        }
    }

    /**
     * Re-assert every integration source in the public {@link SubstrateSourceRegistry}. Idempotent
     * and guarded, so it is safe to call at server start after the public registry was cleared on a
     * previous stop.
     */
    public static void resyncPublicRegistry() {
        for (String sourceId : registered()) {
            mirrorIntoPublicRegistry(sourceId);
        }
    }

    private static void mirrorIntoPublicRegistry(String sourceId) {
        if (!SubstrateSourceRegistry.isRegistered(sourceId)) {
            SubstrateSourceRegistry.register(sourceId);
        }
    }

    /** Test seam: drop every registration. */
    public static void clear() {
        REGISTERED.clear();
    }
}
