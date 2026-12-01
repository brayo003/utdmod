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
 * Scriptor action {@code utdmod:tension_response} (Phase G, G-D).
 *
 * <p>Unlike {@code infuse_region}, whose output rises linearly from a fixed floor, this action's
 * output is <em>proportional to the local field</em>: the configured base magnitude is scaled by a
 * bounded, monotonic factor of the target chunk's local tension. Below the configured reference
 * tension the factor attenuates the output (floor {@code tensionMinFactor}); at or above it the
 * factor amplifies, up to {@code tensionMaxFactor}. The factor and the resulting magnitude are
 * clamped, so the word can neither go negative nor exceed the configured/core caps.
 *
 * <p>Explicitly documented mapping (all values from {@link ScriptorActuationConfig}):
 * <pre>
 *   normalised = clamp(T(x) / referenceTension, 0, 1)
 *   factor     = minFactor + (maxFactor - minFactor) * normalised
 *   magnitude  = clamp(baseMagnitude * factor, 0, min(maxMagnitude, MAX_DISTURBANCE))
 * </pre>
 *
 * <p>Like {@code infuse_region} it only ever submits through {@link UTDIntegrationActuation} under
 * the registered source {@link IntegrationSourceRegistry#SCRIPTOR_SPELL}; it never mutates state
 * directly and never force-loads a chunk.
 */
public final class UTDTensionResponseAction extends Action {

    /** Actuation event type stamped on the substrate event. */
    public static final Identifier EVENT_TYPE = new Identifier("utdmod", "spell_tension_response");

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
        double magnitude = SpellSubstrateMath.tensionResponseMagnitude(
            env,
            ScriptorActuationConfig.baseMagnitude,
            ScriptorActuationConfig.tensionReference,
            ScriptorActuationConfig.tensionMinFactor,
            ScriptorActuationConfig.tensionMaxFactor,
            ScriptorActuationConfig.maxMagnitude);
        if (magnitude <= 0.0) {
            return; // no stored substrate → no response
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
