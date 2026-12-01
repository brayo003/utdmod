package com.utdmod.core;

import net.minecraft.registry.RegistryKey;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;

class RegionMembershipIndexTest {
    @Test
    void indexedLookupReturnsOwnerWithoutScanningOtherRegions() {
        ChunkPos target = new ChunkPos(-12, 7);
        Region owner = region(1, World.OVERWORLD, Set.of(target));
        Region unrelated = region(2, World.NETHER, Set.of(new ChunkPos(0, 0)));
        Map<RegionManager.ChunkKey, Region> index = new HashMap<>();
        index.put(new RegionManager.ChunkKey(World.OVERWORLD, target), owner);
        index.put(new RegionManager.ChunkKey(World.NETHER, new ChunkPos(0, 0)), unrelated);

        assertSame(owner, RegionManager.lookupRegion(World.OVERWORLD, target, index));
        assertNull(RegionManager.lookupRegion(World.OVERWORLD, new ChunkPos(0, 0), index));
        assertNull(RegionManager.lookupRegion(World.NETHER, target, index));
    }

    @Test
    void nullInputsHaveNoOwner() {
        assertNull(RegionManager.lookupRegion(null, new ChunkPos(1, 2), Map.of()));
        assertNull(RegionManager.lookupRegion(World.OVERWORLD, null, Map.of()));
        assertNull(RegionManager.lookupRegion(World.OVERWORLD, new ChunkPos(1, 2), null));
    }

    @Test
    void mergeTargetRequiresEveryPreviousMemberToHaveTheSameNewOwner() {
        ChunkPos a = new ChunkPos(0, 0);
        ChunkPos b = new ChunkPos(1, 0);
        Region previous = region(1, World.OVERWORLD, Set.of(a, b));
        Region merged = region(3, World.OVERWORLD, Set.of(a, b, new ChunkPos(2, 0)));
        Map<RegionManager.ChunkKey, Region> mergedIndex = new HashMap<>();
        mergedIndex.put(new RegionManager.ChunkKey(World.OVERWORLD, a), merged);
        mergedIndex.put(new RegionManager.ChunkKey(World.OVERWORLD, b), merged);
        assertSame(merged, RegionManager.findMergeTarget(previous, mergedIndex));

        Region splitA = region(4, World.OVERWORLD, Set.of(a));
        Region splitB = region(5, World.OVERWORLD, Set.of(b));
        Map<RegionManager.ChunkKey, Region> splitIndex = new HashMap<>();
        splitIndex.put(new RegionManager.ChunkKey(World.OVERWORLD, a), splitA);
        splitIndex.put(new RegionManager.ChunkKey(World.OVERWORLD, b), splitB);
        assertNull(RegionManager.findMergeTarget(previous, splitIndex));
    }

    private static Region region(int id, RegistryKey<World> world, Set<ChunkPos> chunks) {
        return new Region(id, world, chunks, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0, 0, 0, 0.0, 0.0, 1, 0L, 0.0);
    }
}
