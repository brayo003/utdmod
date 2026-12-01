package com.utdmod.tension;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtList;

/**
 * Spatially distributed player-traffic ledger for a single chunk.
 *
 * <p>The chunk-level traversal ledger records <em>how much</em> traffic a chunk received but
 * not <em>where</em> inside it. Two players crossing different parts of the same chunk are
 * therefore indistinguishable, and curved routes, branches, parallel trails and variable
 * width cannot be represented. This ledger subdivides the 16×16 block surface into a
 * {@value #GRID}×{@value #GRID} grid of {@value #CELL_SIZE}×{@value #CELL_SIZE} block cells
 * and attributes interpolated movement segments to the cells they actually cross.
 *
 * <p>Each cell keeps:
 * <ul>
 *   <li>{@code exposure} — accumulated movement (block-distance units), decaying with the
 *       same 30-minute half-life as the chunk traversal ledger;</li>
 *   <li>{@code axisX}/{@code axisZ} — absolute movement along each horizontal axis, so the
 *       dominant local direction survives two-way usage;</li>
 *   <li>{@code durableWear} — a slow-decaying high-water mark of physical wear. It ratchets
 *       up when local traffic is heavy and relaxes with a multi-hour half-life, so an
 *       established road does not vanish when recent movement exposure falls below the
 *       initial formation threshold.</li>
 * </ul>
 *
 * <p>This class is deliberately free of world access so its behaviour is deterministic and
 * directly unit-testable. World mutation lives in {@code SpatialBehaviorHelper}.
 */
public final class SpatialTrafficLedger {
    /** Grid resolution per horizontal chunk axis. */
    public static final int GRID = 4;
    /** Total number of spatial cells in a chunk. */
    public static final int CELLS = GRID * GRID;
    /** Width in blocks of one spatial cell. */
    public static final int CELL_SIZE = 16 / GRID;
    /** Movement samples are interpolated at this spacing (blocks) so fast movement cannot skip cells. */
    private static final double SAMPLE_SPACING = 0.25;
    /** Upper bound on interpolation samples per segment (bounded scheduling). */
    private static final int MAX_SAMPLES = 128;
    /** Exposure below this is treated as fully relaxed. */
    static final double EXPOSURE_PRUNE_EPSILON = 1e-3;
    /** Durable wear below this is treated as fully recovered. */
    static final double WEAR_PRUNE_EPSILON = 0.5;

    private final double[] exposure = new double[CELLS];
    private final double[] axisX = new double[CELLS];
    private final double[] axisZ = new double[CELLS];
    private final double[] durableWear = new double[CELLS];
    /**
     * Rotating column-sample cursors, one per cell, so successive wear applications cover the
     * whole cell instead of repeatedly mutating the same column.
     *
     * <p>A single shared cursor was structurally unfair: with {@code k} eligible cells one pass
     * advanced it by {@code COLUMNS_PER_CELL * k}, and because its modulus is the slot count of a
     * single cell the cursor could only reach a small cycle. Each cell now owns an independent
     * cursor, so coverage within a cell is exhaustive after {@code slots / COLUMNS_PER_CELL}
     * passes regardless of how many other cells are eligible. Persisted so sampling stays
     * bounded but eventually exhaustive across a save/restart boundary.
     */
    private final int[] sampleCursorByCell = new int[CELLS];

    /** Cell index for a block coordinate local to the owning chunk (may be outside [0,16)). */
    public static int cellIndexAt(double worldX, double worldZ) {
        if (!Double.isFinite(worldX) || !Double.isFinite(worldZ)) {
            return -1;
        }
        int lx = Math.floorMod((int) Math.floor(worldX), 16);
        int lz = Math.floorMod((int) Math.floor(worldZ), 16);
        return (lz / CELL_SIZE) * GRID + (lx / CELL_SIZE);
    }

    /** Cell grid coordinate (0..GRID-1) for a cell index. */
    public static int cellGridX(int index) {
        return index % GRID;
    }

    public static int cellGridZ(int index) {
        return index / GRID;
    }

    /**
     * Attribute one movement segment to the cells it crosses. The caller must pass a segment
     * already clipped to this chunk (see {@code ChunkTensionData.addSpatialTrafficSegment}).
     */
    public void addSegment(double fromX, double fromZ, double toX, double toZ) {
        if (!Double.isFinite(fromX) || !Double.isFinite(fromZ)
            || !Double.isFinite(toX) || !Double.isFinite(toZ)) {
            return;
        }
        double dx = toX - fromX;
        double dz = toZ - fromZ;
        double total = Math.hypot(dx, dz);
        if (!(total >= 1e-4)) {
            return;
        }
        int samples = (int) Math.ceil(total / SAMPLE_SPACING);
        if (samples < 1) samples = 1;
        if (samples > MAX_SAMPLES) samples = MAX_SAMPLES;
        double stepLength = total / samples;
        double stepAxisX = Math.abs(dx) / samples;
        double stepAxisZ = Math.abs(dz) / samples;
        for (int s = 0; s < samples; s++) {
            double t = (s + 0.5) / samples;
            int ci = cellIndexAt(fromX + dx * t, fromZ + dz * t);
            if (ci < 0) continue;
            exposure[ci] += stepLength;
            axisX[ci] += stepAxisX;
            axisZ[ci] += stepAxisZ;
        }
    }

    /**
     * Apply one integration-step of exponential decay. Movement exposure uses the shared
     * traversal half-life; durable wear uses a much longer half-life, so physical wear
     * outlives the traffic that created it.
     */
    public void decay(double exposureFactor, double wearFactor) {
        if (!(exposureFactor >= 0.0 && exposureFactor <= 1.0)
            || !(wearFactor >= 0.0 && wearFactor <= 1.0)) {
            return;
        }
        for (int i = 0; i < CELLS; i++) {
            double e = exposure[i] * exposureFactor;
            double ax = axisX[i] * exposureFactor;
            double az = axisZ[i] * exposureFactor;
            exposure[i] = e < EXPOSURE_PRUNE_EPSILON ? 0.0 : e;
            axisX[i] = ax < EXPOSURE_PRUNE_EPSILON ? 0.0 : ax;
            axisZ[i] = az < EXPOSURE_PRUNE_EPSILON ? 0.0 : az;
            double w = durableWear[i] * wearFactor;
            durableWear[i] = w < WEAR_PRUNE_EPSILON ? 0.0 : w;
        }
    }

    public double getExposure(int index) {
        return exposure[index];
    }

    public double getAxisX(int index) {
        return axisX[index];
    }

    public double getAxisZ(int index) {
        return axisZ[index];
    }

    public double getDurableWear(int index) {
        return durableWear[index];
    }

    /** Ratchet a cell's durable wear to at least {@code value}. */
    public void raiseDurableWear(int index, double value) {
        if (Double.isFinite(value) && value > durableWear[index]) {
            durableWear[index] = value;
        }
    }

    /** Maximum raw movement exposure across all cells. */
    public double maxExposure() {
        double max = 0.0;
        for (double e : exposure) {
            if (e > max) max = e;
        }
        return max;
    }

    /** True when any cell's exposure or durable wear meets/exceeds {@code threshold}. */
    public boolean hasWearableCells(double threshold) {
        for (int i = 0; i < CELLS; i++) {
            if (exposure[i] >= threshold || durableWear[i] >= threshold) {
                return true;
            }
        }
        return false;
    }

    /** True when every cell has fully relaxed (eligible for chunk pruning). */
    public boolean isEmpty() {
        for (int i = 0; i < CELLS; i++) {
            if (exposure[i] > 0.0 || axisX[i] > 0.0 || axisZ[i] > 0.0 || durableWear[i] > 0.0) {
                return false;
            }
        }
        return true;
    }

    /**
     * Advance and return the rotating column-sample cursor for one cell (bounded, deterministic).
     * Each cell has its own cursor, so coverage is independent of which other cells are eligible.
     */
    public int nextSampleCursor(int cellIndex, int advance) {
        int index = Math.floorMod(cellIndex, CELLS);
        int current = sampleCursorByCell[index];
        sampleCursorByCell[index] = Math.floorMod(current + advance, GRID * GRID);
        return current;
    }

    /**
     * Legacy single-argument form: advances cell 0's cursor.
     *
     * @deprecated use {@link #nextSampleCursor(int, int)} with an explicit cell index.
     */
    @Deprecated
    public int nextSampleCursor(int advance) {
        return nextSampleCursor(0, advance);
    }

    /** Current cursor for one cell (observational; does not advance it). */
    public int getSampleCursor(int cellIndex) {
        return sampleCursorByCell[Math.floorMod(cellIndex, CELLS)];
    }

    /**
     * Sparse serialization: only non-zero cells are written, so a route crossing a few cells
     * produces a small record.
     */
    public NbtCompound toNbt() {
        NbtList cells = new NbtList();
        for (int i = 0; i < CELLS; i++) {
            if (exposure[i] <= 0.0 && axisX[i] <= 0.0 && axisZ[i] <= 0.0 && durableWear[i] <= 0.0) {
                continue;
            }
            NbtCompound c = new NbtCompound();
            c.putInt("i", i);
            c.putDouble("e", exposure[i]);
            c.putDouble("x", axisX[i]);
            c.putDouble("z", axisZ[i]);
            c.putDouble("w", durableWear[i]);
            cells.add(c);
        }
        NbtCompound out = new NbtCompound();
        out.put("cells", cells);
        boolean anyCursor = false;
        for (int cursor : sampleCursorByCell) {
            if (cursor != 0) {
                anyCursor = true;
                break;
            }
        }
        if (anyCursor) {
            out.putIntArray("cursors", sampleCursorByCell.clone());
        }
        return out;
    }

    public static SpatialTrafficLedger fromNbt(NbtCompound nbt) {
        SpatialTrafficLedger ledger = new SpatialTrafficLedger();
        if (nbt == null) {
            return ledger;
        }
        if (nbt.contains("cursors", NbtElement.INT_ARRAY_TYPE)) {
            int[] cursors = nbt.getIntArray("cursors");
            for (int i = 0; i < Math.min(cursors.length, CELLS); i++) {
                ledger.sampleCursorByCell[i] = Math.floorMod(cursors[i], GRID * GRID);
            }
        } else if (nbt.contains("cursor", NbtElement.INT_TYPE)) {
            // Legacy single-cursor record: it belonged to the whole chunk, so seed every cell
            // with it. That preserves the old starting phase without reintroducing sharing.
            int legacy = Math.floorMod(nbt.getInt("cursor"), GRID * GRID);
            for (int i = 0; i < CELLS; i++) {
                ledger.sampleCursorByCell[i] = legacy;
            }
        }
        NbtList cells = nbt.getList("cells", 10);
        for (int i = 0; i < cells.size(); i++) {
            NbtCompound c = cells.getCompound(i);
            int index = c.getInt("i");
            if (index < 0 || index >= CELLS) {
                continue; // malformed record: ignore rather than corrupt an unrelated cell
            }
            double e = c.getDouble("e");
            double x = c.getDouble("x");
            double z = c.getDouble("z");
            double w = c.getDouble("w");
            if (Double.isFinite(e) && e > 0.0) ledger.exposure[index] = e;
            if (Double.isFinite(x) && x > 0.0) ledger.axisX[index] = x;
            if (Double.isFinite(z) && z > 0.0) ledger.axisZ[index] = z;
            if (Double.isFinite(w) && w > 0.0) ledger.durableWear[index] = w;
        }
        return ledger;
    }
}
