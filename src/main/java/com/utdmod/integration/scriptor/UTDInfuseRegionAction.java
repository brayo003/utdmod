package com.utdmod.integration.scriptor;

import com.ssblur.scriptor.api.word.Action;
import com.ssblur.scriptor.api.word.Descriptor;
import com.ssblur.scriptor.api.word.Word;
import com.ssblur.scriptor.helpers.targetable.Targetable;
import com.utdmod.api.UTDEnvironmentApi;
import com.utdmod.api.UTDEnvironmentApi.EnvironmentSnapshot;
import com.utdmod.integration.IntegrationSourceRegistry;
import com.utdmod.integration.UTDIntegrationActuation;

import java.util.Collections;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

/**
 * Scriptor action {@code utdmod:infuse_region} (Phase G, G-D).
 *
 * <p>A spell bearing this action submits one <em>bounded</em> substrate disturbance to the chunk it
 * targets. The magnitude is derived only from documented UTD variables — the local derived tension
 * {@code T(x)} of the target chunk — through {@link SpellSubstrateMath#infuseMagnitude}, and is
 * always clamped to the configured cap and the core cap.
 *
 * <p>The action is purely a <em>submitter</em>: it never mutates substrate state directly. It
 * resolves the target's server world and chunk, refuses to force-load, reads the read-only
 * {@link UTDEnvironmentApi} snapshot, and hands the magnitude to the integration gate
 * {@link UTDIntegrationActuation} under the registered source
 * {@link IntegrationSourceRegistry#SCRIPTOR_SPELL}. The gate owns the registered-source check and
 * per-source/per-chunk rate limit; the core sink owns magnitude/aspect validation.
 *
 * <p>Client-side (or otherwise non-authoritative) passes resolve to a null server world and do
 * nothing, so the effect is server-authoritative.
 */
public final class UTDInfuseRegionAction extends Action {

    /** Actuation event type stamped on the substrate event. */
    public static final Identifier EVENT_TYPE = new Identifier("utdmod", "spell_infuse_region");

    @Override
    public void apply(Targetable caster, Targetable target, Descriptor[] descriptors) {
        if (!ScriptorActuationConfig.enabled) {
            return;
        }
        ServerWorld world = ScriptorSpellSupport.serverWorldOf(target);
        if (world == null) {
            return;
        }
        ChunkPos chunk = ScriptorSpellSupport.chunkOf(target);
        if (chunk == null || !world.isChunkLoaded(chunk.x, chunk.z)) {
            return; // never force-load a chunk to cast
        }
        EnvironmentSnapshot env = UTDEnvironmentApi.snapshot(world, chunk);
        double magnitude = SpellSubstrateMath.infuseMagnitude(
            env,
            ScriptorActuationConfig.baseMagnitude,
            ScriptorActuationConfig.tensionGain,
            ScriptorActuationConfig.maxMagnitude);
        if (magnitude <= 0.0) {
            return; // no stored substrate → nothing to infuse
        }
        UTDIntegrationActuation.submit(
            world,
            IntegrationSourceRegistry.SCRIPTOR_SPELL,
            EVENT_TYPE,
            chunk,
            Collections.emptyMap(),
            magnitude,
            world.getTime());
    }

    @Override
    public Word.Cost cost() {
        return Word.Cost.add(2.0);
    }
}
