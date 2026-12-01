package com.utdmod.reference;

import com.utdmod.tension.ModalState;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Deterministic synthetic chunk world.
 *
 * <p>Semantics mirrored from production:
 * <ul>
 *   <li>Only <em>loaded</em> chunks with a persisted substrate state are integration candidates.</li>
 *   <li>Neighbour lookups see every persisted state, including states on now-unloaded chunks.</li>
 *   <li>A neighbour with no persisted state is absent ({@code null}) and is omitted, never
 *       treated as a loaded zero-state neighbour.</li>
 * </ul>
 */
public final class SyntheticGrid {
    private static final Comparator<ChunkPos> ORDER =
        Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z);

    private final int width;
    private final int height;
    private final Map<ChunkPos, SyntheticChunk> cells = new LinkedHashMap<>();

    public SyntheticGrid(int width, int height) {
        if (width < 1 || height < 1) {
            throw new IllegalArgumentException("grid must be at least 1x1");
        }
        this.width = width;
        this.height = height;
        for (int x = 0; x < width; x++) {
            for (int z = 0; z < height; z++) {
                ChunkPos pos = new ChunkPos(x, z);
                cells.put(pos, new SyntheticChunk(pos));
            }
        }
    }

    public int width() {
        return width;
    }

    public int height() {
        return height;
    }

    public boolean inBounds(int x, int z) {
        return x >= 0 && z >= 0 && x < width && z < height;
    }

    public SyntheticChunk find(ChunkPos pos) {
        return cells.get(pos);
    }

    public SyntheticChunk require(ChunkPos pos) {
        SyntheticChunk chunk = cells.get(pos);
        if (chunk == null) {
            throw new IllegalArgumentException("chunk outside synthetic grid: " + pos.x + "," + pos.z);
        }
        return chunk;
    }

    /**
     * Production can materialize a persisted substrate state outside any loaded synthetic cell
     * (for example the four cardinal neighbours of a forestry event). Such a halo chunk is
     * persisted but not loaded: it is visible to neighbour lookups and never integrated.
     */
    private SyntheticChunk getOrCreateCell(ChunkPos pos) {
        return cells.computeIfAbsent(pos, ignored -> new SyntheticChunk(pos));
    }

    public void setLoaded(int x, int z, boolean loaded) {
        require(new ChunkPos(x, z)).loaded = loaded;
    }

    public boolean isLoaded(ChunkPos pos) {
        SyntheticChunk chunk = cells.get(pos);
        return chunk != null && chunk.loaded;
    }

    public boolean isMaterialized(ChunkPos pos) {
        SyntheticChunk chunk = cells.get(pos);
        return chunk != null && chunk.materialized;
    }

    public List<ChunkPos> allPositionsSorted() {
        List<ChunkPos> out = new ArrayList<>(cells.keySet());
        out.sort(ORDER);
        return out;
    }

    public List<ChunkPos> loadedPositionsSorted() {
        List<ChunkPos> out = new ArrayList<>();
        for (SyntheticChunk chunk : cells.values()) {
            if (chunk.loaded) {
                out.add(chunk.pos);
            }
        }
        out.sort(ORDER);
        return out;
    }

    public List<ChunkPos> materializedPositionsSorted() {
        List<ChunkPos> out = new ArrayList<>();
        for (SyntheticChunk chunk : cells.values()) {
            if (chunk.materialized) {
                out.add(chunk.pos);
            }
        }
        out.sort(ORDER);
        return out;
    }

    /** Production scheduling: persisted state present AND currently loaded. */
    public List<ChunkPos> integrationCandidates() {
        List<ChunkPos> out = new ArrayList<>();
        for (SyntheticChunk chunk : cells.values()) {
            if (chunk.loaded && chunk.materialized) {
                out.add(chunk.pos);
            }
        }
        out.sort(ORDER);
        return out;
    }

    public void materialize(ChunkPos pos, double activation, double memory, double depth,
                            double baseline, double resistance,
                            double memoryTimer, double stabilityTimer, double burstEwma,
                            double activationExposure, double flowExposure) {
        SyntheticChunk chunk = require(pos);
        SubstrateState initial = new SubstrateState(activation, memory, 0.0, depth, baseline);
        initial.restoreFromPersistence(
            activation, memory, 0.0, depth, baseline, 0.0,
            initial.getReadiness(), initial.getRadius(), initial.getCapacity(),
            activation, 0.0, resistance,
            memoryTimer, stabilityTimer, burstEwma, activationExposure, flowExposure);
        chunk.state = initial;
        chunk.modal = new ModalState();
        chunk.materialized = true;
    }

    public void setTimers(ChunkPos pos, double memoryTimer, double stabilityTimer,
                          double burstEwma, double activationExposure, double flowExposure) {
        SyntheticChunk chunk = require(pos);
        if (chunk.state == null) {
            materialize(pos, 0, 0, 0, 0, 0.5, 0, 0, 0, 0, 0);
        }
        SubstrateState s = chunk.state;
        s.restoreFromPersistence(
            s.getActivation(), s.getMemory(), s.getTransport(), s.getFieldDepth(),
            s.getBaseline(), s.getExternalInput(), s.getReadiness(), s.getRadius(),
            s.getCapacity(), s.getPeakActivation(), s.getConvergence(),
            s.getStructuralResistance(),
            memoryTimer, stabilityTimer, burstEwma, activationExposure, flowExposure);
    }

    /** Lazy creation parity with {@code ChunkTensionData.addInstantaneousImpulse}. */
    public SubstrateState getOrCreateState(ChunkPos pos) {
        SyntheticChunk chunk = getOrCreateCell(pos);
        if (!chunk.materialized) {
            chunk.state = new SubstrateState();
            chunk.modal = new ModalState();
            chunk.materialized = true;
        }
        return chunk.state;
    }

    public ModalState getOrCreateModal(ChunkPos pos) {
        SyntheticChunk chunk = getOrCreateCell(pos);
        if (chunk.modal == null) {
            chunk.modal = new ModalState();
        }
        return chunk.modal;
    }

    /** Neighbour lookup source: every persisted state, loaded or not. */
    public Map<ChunkPos, SubstrateState> snapshotStates() {
        Map<ChunkPos, SubstrateState> out = new LinkedHashMap<>();
        for (ChunkPos pos : materializedPositionsSorted()) {
            out.put(pos, cells.get(pos).state.snapshotCopy());
        }
        return out;
    }

    public Map<ChunkPos, SubstrateState> liveStateMap() {
        Map<ChunkPos, SubstrateState> out = new LinkedHashMap<>();
        for (ChunkPos pos : materializedPositionsSorted()) {
            out.put(pos, cells.get(pos).state);
        }
        return Collections.unmodifiableMap(out);
    }

    public Map<ChunkPos, ModalState> modalMap() {
        Map<ChunkPos, ModalState> out = new LinkedHashMap<>();
        for (ChunkPos pos : materializedPositionsSorted()) {
            SyntheticChunk chunk = cells.get(pos);
            if (chunk.modal != null) {
                out.put(pos, chunk.modal);
            }
        }
        return out;
    }

    public void apply(Map<ChunkPos, SubstrateState> nextStates) {
        for (Map.Entry<ChunkPos, SubstrateState> e : nextStates.entrySet()) {
            SyntheticChunk chunk = require(e.getKey());
            chunk.state = e.getValue();
            chunk.materialized = true;
        }
    }

    public int loadedNeighborCount4(ChunkPos pos) {
        int n = 0;
        if (isLoaded(new ChunkPos(pos.x, pos.z - 1))) n++;
        if (isLoaded(new ChunkPos(pos.x, pos.z + 1))) n++;
        if (isLoaded(new ChunkPos(pos.x - 1, pos.z))) n++;
        if (isLoaded(new ChunkPos(pos.x + 1, pos.z))) n++;
        return n;
    }

    /** Exact reproduction of {@code TensionManager.recompute} population semantics. */
    public double globalTension() {
        double sum = 0.0;
        int n = 0;
        for (SyntheticChunk chunk : cells.values()) {
            if (!chunk.loaded || !chunk.materialized) {
                continue;
            }
            sum += SubstrateObservationModel.computeLocalTension(chunk.state);
            n++;
        }
        return n == 0 ? 0.0 : sum / n;
    }

    public int loadedMaterializedCount() {
        int n = 0;
        for (SyntheticChunk chunk : cells.values()) {
            if (chunk.loaded && chunk.materialized) {
                n++;
            }
        }
        return n;
    }

    public ParameterSet parameters() {
        return ParameterSet.runtime();
    }
}
