package com.utdmod.integration.scriptor;

import com.ssblur.scriptor.api.ScriptorRegistry;
import com.utdmod.integration.IntegrationSourceRegistry;

import net.minecraft.util.Identifier;

/**
 * Scriptor optional-integration bootstrap (Phase G, G-D).
 *
 * <p>This class references Scriptor types, so it must only be loaded once Scriptor is confirmed
 * present. {@link com.utdmod.integration.IntegrationManager} performs that gate and loads this class
 * reflectively, so UTD's main entrypoint never statically references it.
 *
 * <p>Registration is done at mod initialization, before spell definitions can resolve words. It
 * registers four words through the public API {@link ScriptorRegistry} and registers the
 * spell-originated actuation source {@link IntegrationSourceRegistry#SCRIPTOR_SPELL}. Registration
 * is idempotent: the {@code registered} latch makes a second call a no-op, and the source registry
 * is itself additive.
 */
public final class UTDScriptorIntegration {

    private static boolean registered;

    private UTDScriptorIntegration() {}

    /** Called once at mod initialization, only after Scriptor is confirmed loaded. */
    public static synchronized void register() {
        if (registered) {
            return;
        }
        registered = true;

        ScriptorRegistry.register(new Identifier("utdmod", "infuse_region"), new UTDInfuseRegionAction());
        ScriptorRegistry.register(new Identifier("utdmod", "tension_response"), new UTDTensionResponseAction());
        ScriptorRegistry.register(new Identifier("utdmod", "regional"), new UTDRegionalDescriptor());
        ScriptorRegistry.register(new Identifier("utdmod", "region_target"), new UTDRegionTargetSubject());

        IntegrationSourceRegistry.register(IntegrationSourceRegistry.SCRIPTOR_SPELL);

        com.utdmod.UTDMod.LOGGER.info(
            "[UTD] Scriptor integration registered: words infuse_region, tension_response, regional, "
                + "region_target; source={}", IntegrationSourceRegistry.SCRIPTOR_SPELL);
    }
}
