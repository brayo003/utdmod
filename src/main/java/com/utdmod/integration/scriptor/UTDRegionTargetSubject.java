package com.utdmod.integration.scriptor;

import com.ssblur.scriptor.api.word.Subject;
import com.ssblur.scriptor.api.word.Word;
import com.ssblur.scriptor.helpers.targetable.Targetable;
import com.ssblur.scriptor.word.Spell;
import com.utdmod.api.UTDEnvironmentApi;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;

import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Scriptor subject {@code utdmod:region_target} (Phase G, G-D).
 *
 * <p>Scriptor resolves a spell's target set through {@link Subject#getTargets}, and this word uses
 * that hook to <em>validate</em> the target: it returns the caster's resolved target only when the
 * target's chunk carries a genuine active UTD region, and an empty set otherwise. It therefore
 * gates any downstream action on UTD regional state without inventing spatial scanning — it never
 * scans entities or force-loads a chunk, it simply checks the target already chosen by the spell.
 *
 * <p>Server-authoritative: a non-server world (client prediction) yields an empty set, so the
 * subject behaves identically to "no valid target" until the server resolves it.
 */
public final class UTDRegionTargetSubject extends Subject {

    @Override
    public CompletableFuture<List<Targetable>> getTargets(Targetable caster, Spell spell) {
        if (!ScriptorActuationConfig.enabled || caster == null) {
            return CompletableFuture.completedFuture(List.of());
        }
        Targetable target = caster.getFinalTargetable();
        ServerWorld world = ScriptorSpellSupport.serverWorldOf(target);
        if (world == null) {
            return CompletableFuture.completedFuture(List.of());
        }
        ChunkPos chunk = ScriptorSpellSupport.chunkOf(target);
        if (chunk == null || !world.isChunkLoaded(chunk.x, chunk.z)) {
            return CompletableFuture.completedFuture(List.of()); // never force-load
        }
        if (!SpellSubstrateMath.hasActiveRegion(UTDEnvironmentApi.snapshot(world, chunk))) {
            return CompletableFuture.completedFuture(List.of());
        }
        List<Targetable> targets = new ArrayList<>(1);
        targets.add(target);
        return CompletableFuture.completedFuture(targets);
    }

    @Override
    public Word.Cost cost() {
        return Word.Cost.add(1.0);
    }
}
