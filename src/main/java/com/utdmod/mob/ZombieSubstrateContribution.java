package com.utdmod.mob;

import net.minecraft.util.math.ChunkPos;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/** Pure, bounded zombie-activity impulse computation. No world or substrate mutation. */
public final class ZombieSubstrateContribution {
    private ZombieSubstrateContribution() {}

    /**
     * Bounded per-chunk impulse: min(maxImpulse, min(count,maxZombies) * perZombie),
     * with all invalid/negative/non-finite inputs mapping to 0.
     */
    public static double computeImpulse(int zombieCount, double perZombie, int maxZombies,
                                        double maxImpulse) {
        if (zombieCount <= 0) return 0.0;
        if (!Double.isFinite(perZombie) || perZombie <= 0.0) return 0.0;
        if (maxZombies <= 0) return 0.0;
        if (!Double.isFinite(maxImpulse) || maxImpulse <= 0.0) return 0.0;
        int boundedCount = Math.min(zombieCount, maxZombies);
        double raw = boundedCount * perZombie;
        if (!Double.isFinite(raw)) raw = maxImpulse;
        return Math.max(0.0, Math.min(maxImpulse, raw));
    }

    /** Deterministic spatial attribution: each chunk receives only its own zombies' bounded impulse. */
    public static Map<ChunkPos, Double> impulsesByChunk(Map<ChunkPos, Integer> countsByChunk,
                                                        double perZombie, int maxZombies,
                                                        double maxImpulse) {
        if (countsByChunk == null || countsByChunk.isEmpty()) return Map.of();
        java.util.List<Map.Entry<ChunkPos, Integer>> ordered = new java.util.ArrayList<>();
        for (Map.Entry<ChunkPos, Integer> e : countsByChunk.entrySet()) {
            if (e.getKey() != null && e.getValue() != null) ordered.add(e);
        }
        ordered.sort((left, right) -> {
            int x = Integer.compare(left.getKey().x, right.getKey().x);
            return x != 0 ? x : Integer.compare(left.getKey().z, right.getKey().z);
        });
        Map<ChunkPos, Double> out = new LinkedHashMap<>();
        for (Map.Entry<ChunkPos, Integer> e : ordered) {
            double impulse = computeImpulse(e.getValue(), perZombie, maxZombies, maxImpulse);
            if (impulse > 0.0) out.put(e.getKey(), impulse);
        }
        return Collections.unmodifiableMap(out);
    }
}
