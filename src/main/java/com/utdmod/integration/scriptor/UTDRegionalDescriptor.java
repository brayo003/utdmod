package com.utdmod.integration.scriptor;

import com.ssblur.scriptor.api.word.Descriptor;
import com.ssblur.scriptor.api.word.Word;
import com.ssblur.scriptor.helpers.targetable.Targetable;
import com.ssblur.scriptor.word.descriptor.CastDescriptor;
import com.utdmod.api.UTDEnvironmentApi;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Scriptor descriptor {@code utdmod:regional} (Phase G, G-D).
 *
 * <p>A bare {@link Descriptor} has no behaviour — it can only be an inert cost. This word therefore
 * implements Scriptor's {@link CastDescriptor} contract, the only descriptor hook that receives a
 * target and can genuinely condition a cast: Scriptor calls {@code cannotCast(target)} before the
 * spell resolves, and a {@code true} result fizzles the cast (Scriptor shows its
 * {@code extra.scriptor.condition_not_met} message). See {@code Spell.cast} in the Scriptor jar.
 *
 * <p>Concretely, the word conditions the spell on the caster's <em>local UTD region</em>: the cast is
 * blocked unless the queried chunk carries a genuine active region. It reads only the read-only
 * {@link UTDEnvironmentApi} snapshot and never force-loads.
 *
 * <p>Fail-open by design when no authoritative state is available: a client-side or unresolved
 * world never blocks the cast, because the effect is server-authoritative and a client prediction
 * pass must not be able to fizzle a spell the server would allow. The defining server pass decides.
 */
public final class UTDRegionalDescriptor extends Descriptor implements CastDescriptor {

    @Override
    public boolean cannotCast(Targetable target) {
        if (!ScriptorActuationConfig.enabled) {
            return false; // integration disabled → descriptor is inert, never blocks
        }
        ServerWorld world = ScriptorSpellSupport.serverWorldOf(target);
        if (world == null) {
            return false; // not authoritative here; let the server pass decide
        }
        ChunkPos chunk = ScriptorSpellSupport.chunkOf(target);
        if (chunk == null || !world.isChunkLoaded(chunk.x, chunk.z)) {
            return true; // no active region can exist in an unloaded/undetermined chunk
        }
        return !SpellSubstrateMath.hasActiveRegion(UTDEnvironmentApi.snapshot(world, chunk));
    }

    @Override
    public Word.Cost cost() {
        return Word.Cost.add(0.5);
    }
}
