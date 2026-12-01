package com.utdmod.integration.scriptor;

import com.ssblur.scriptor.helpers.targetable.Targetable;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

/**
 * Small resolver shared by the Scriptor words. Kept in one place so every word applies the same
 * "server world only, never force-load" rule.
 */
final class ScriptorSpellSupport {

    private ScriptorSpellSupport() {}

    /**
     * @return the target's world when (and only when) it is a {@link ServerWorld}; {@code null} for
     *         a null/unresolved target or a client-side world. Callers treat {@code null} as
     *         "authoritative state unavailable" and never force-load.
     */
    static ServerWorld serverWorldOf(Targetable target) {
        if (target == null || target.getLevel() == null) {
            return null;
        }
        return target.getLevel() instanceof ServerWorld serverWorld ? serverWorld : null;
    }

    /** @return the target's chunk, or {@code null} when the target or its block position is null. */
    static ChunkPos chunkOf(Targetable target) {
        if (target == null) {
            return null;
        }
        BlockPos pos = target.getTargetBlockPos();
        return pos == null ? null : new ChunkPos(pos);
    }
}
