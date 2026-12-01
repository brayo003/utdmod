package com.utdmod.reference.path;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Independent model of the world-mutation layer of path formation.
 *
 * <p>This deliberately does not call Minecraft block APIs. It encodes the documented production
 * policy from {@code SpatialBehaviorHelper}:
 *
 * <ul>
 *   <li>only {@code GRASS_BLOCK} → {@code DIRT_PATH} and {@code DIRT} → {@code COARSE_DIRT};</li>
 *   <li>already-worn {@code DIRT_PATH}/{@code COARSE_DIRT} are idempotent (no second mutation);</li>
 *   <li>every other block is ineligible;</li>
 *   <li>unloaded chunks and columns without a surface are rejected;</li>
 *   <li>wear walks in steps of two blocks along the resolved corridor direction and stops at the
 *       first unloaded column.</li>
 * </ul>
 *
 * <p>The oracle runs the real {@code SpatialBehaviorHelper.wearPathAtY/wearCorridorSegment}
 * against an in-memory block surface. Agreement therefore tests the decision policy, not
 * Minecraft's acceptance of the block write.
 */
public final class PathMutationEmulator {
    public enum Surface {
        GRASS_BLOCK,
        DIRT,
        STONE,
        DIRT_PATH,
        COARSE_DIRT,
        AIR
    }

    public enum Outcome {
        ACCEPTED_DIRT_PATH,
        ACCEPTED_COARSE_DIRT,
        ALREADY_WORN,
        REJECTED_INELIGIBLE,
        REJECTED_NO_SURFACE,
        REJECTED_UNLOADED
    }

    public static final class Column {
        public final int x;
        public final int z;
        public final Outcome outcome;
        public final Surface before;
        public final Surface after;

        Column(int x, int z, Outcome outcome, Surface before, Surface after) {
            this.x = x;
            this.z = z;
            this.outcome = outcome;
            this.before = before;
            this.after = after;
        }
    }

    private final Map<Long, Surface> surfaces = new LinkedHashMap<>();
    private final Surface defaultSurface;

    public PathMutationEmulator(Surface defaultSurface) {
        this.defaultSurface = defaultSurface;
    }

    public static long key(int x, int z) {
        return (((long) x) << 32) ^ (z & 0xffffffffL);
    }

    public void set(int x, int z, Surface surface) {
        surfaces.put(key(x, z), surface);
    }

    public Surface get(int x, int z) {
        return surfaces.getOrDefault(key(x, z), defaultSurface);
    }

    public static Outcome decide(Surface top, boolean loaded) {
        if (!loaded) {
            return Outcome.REJECTED_UNLOADED;
        }
        if (top == Surface.AIR) {
            return Outcome.REJECTED_NO_SURFACE;
        }
        if (top == Surface.DIRT_PATH || top == Surface.COARSE_DIRT) {
            return Outcome.ALREADY_WORN;
        }
        if (top == Surface.GRASS_BLOCK) {
            return Outcome.ACCEPTED_DIRT_PATH;
        }
        if (top == Surface.DIRT) {
            return Outcome.ACCEPTED_COARSE_DIRT;
        }
        return Outcome.REJECTED_INELIGIBLE;
    }

    public static Surface after(Surface before, Outcome outcome) {
        return switch (outcome) {
            case ACCEPTED_DIRT_PATH -> Surface.DIRT_PATH;
            case ACCEPTED_COARSE_DIRT -> Surface.COARSE_DIRT;
            default -> before;
        };
    }

    public Column applyWear(int x, int z, boolean loaded) {
        Surface before = get(x, z);
        Outcome outcome = decide(before, loaded);
        Surface after = after(before, outcome);
        if (after != before) {
            surfaces.put(key(x, z), after);
        }
        return new Column(x, z, outcome, before, after);
    }

    /**
     * Emulates {@code SpatialBehaviorHelper.wearCorridorSegment}: start at chunk centre,
     * advance two blocks per step along the direction, stop when a column is unloaded.
     */
    public List<Column> wearSegment(int chunkX, int chunkZ,
                                    ReferencePathModel.Direction direction,
                                    int maxSteps,
                                    java.util.function.IntBinaryOperator loadedColumn) {
        List<Column> worn = new ArrayList<>();
        int startX = chunkX * 16 + 8;
        int startZ = chunkZ * 16 + 8;
        for (int step = 0; step < maxSteps; step++) {
            int x = startX + direction.stepX() * step * 2;
            int z = startZ + direction.stepZ() * step * 2;
            boolean loaded = loadedColumn.applyAsInt(x, z) == 1;
            if (!loaded) {
                break;
            }
            Column column = applyWear(x, z, true);
            if (column.outcome == Outcome.ACCEPTED_DIRT_PATH
                || column.outcome == Outcome.ACCEPTED_COARSE_DIRT) {
                worn.add(column);
            }
        }
        return worn;
    }
}
