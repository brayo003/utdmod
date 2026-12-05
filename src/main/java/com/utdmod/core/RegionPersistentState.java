package com.utdmod.core;

import com.utdmod.ecology.DisturbanceBus;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.RegionHistory;
import com.utdmod.ecology.SuccessionState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtHelper;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtList;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Durable regional identity, lifecycle and ecology history.
 *
 * <p>Before this class existed, {@link RegionManager} rebuilt regions from loaded substrate on
 * every refresh and kept identity/age/maturity only in memory. A world reload therefore reset
 * every region's age to 1 and discarded {@link RegionHistory}; the Phase 8 restart test observed
 * exactly that (age 955 → 5, one region missing). This state closes that gap.
 *
 * <p>Design constraints:
 * <ul>
 *   <li>It stores only <em>derived regional metadata</em>. Per-chunk substrate state stays in
 *       {@code ChunkTensionData}; regions remain views over substrate rather than owners of it.</li>
 *   <li>Records are matched to live regions by stable {@link Region#getIdentityId()}.</li>
 *   <li>A record whose identity is no longer live is retained for a grace window, then pruned.
 *       This keeps a region that is merely unloaded (players elsewhere) from losing its history,
 *       while bounding the file for genuinely retired identities.</li>
 *   <li>Records that cannot be interpreted (future schema, corrupt identity/world/chunk data)
 *       are quarantined and re-emitted verbatim on the next save, so a downgrade or a hand-edited
 *       file cannot silently destroy data.</li>
 * </ul>
 *
 * <p>Attached to the overworld's persistent-state manager so a single file covers regions in
 * every dimension.
 */
public final class RegionPersistentState extends PersistentState {

    /**
     * Current on-disk schema. Schema 3 adds the durable disturbance bus as an additive top-level
     * sibling; schema 1 and 2 files load unchanged with an empty bus.
     */
    public static final int SCHEMA_VERSION = 3;
    private static final int MIN_SUPPORTED_SCHEMA_VERSION = 1;
    private static final String FILE_ID = "utd_region_state";

    /** How long a non-live identity is retained before it is eligible for pruning. */
    public static final long RETENTION_GRACE_MS = 7L * 24L * 60L * 60L * 1000L;
    /** Hard cap on retained records, independent of the grace window. */
    public static final int MAX_RECORDS = 4096;
    /** Hard cap on retained chunk-local ecological units, so the spatial layer stays bounded. */
    public static final int MAX_LOCAL_UNITS = 32768;

    public static final PersistentState.Type<RegionPersistentState> TYPE = new PersistentState.Type<>(
        RegionPersistentState::new,
        RegionPersistentState::fromNbt,
        null // DataFixer; schema migration is handled explicitly in fromNbt/writeNbt
    );

    /** One durable region identity. */
    public static final class RegionRecord {
        final int identityId;
        final RegistryKey<World> worldKey;
        final Set<ChunkPos> chunks;
        final int age;
        final double maturity;
        final String state;
        final RegionHistory history;
        final SuccessionState succession;
        final int stress;
        final long lowTensionTicks;
        final String previousState;
        final long lastSeenTick;
        final long lastSeenEpochMs;
        /** True when this record matched a live region on the last capture. */
        final boolean live;

        RegionRecord(int identityId, RegistryKey<World> worldKey, Set<ChunkPos> chunks,
                     int age, double maturity, String state, RegionHistory history,
                     SuccessionState succession,
                     int stress, long lowTensionTicks, String previousState,
                     long lastSeenTick, long lastSeenEpochMs, boolean live) {
            this.identityId = identityId;
            this.worldKey = worldKey;
            this.chunks = chunks;
            this.age = age;
            this.maturity = maturity;
            this.state = state;
            this.history = history;
            this.succession = succession;
            this.stress = stress;
            this.lowTensionTicks = lowTensionTicks;
            this.previousState = previousState;
            this.lastSeenTick = lastSeenTick;
            this.lastSeenEpochMs = lastSeenEpochMs;
            this.live = live;
        }

        public int getIdentityId() { return identityId; }
        public RegistryKey<World> getWorldKey() { return worldKey; }
        public Set<ChunkPos> getChunks() { return chunks; }
        public int getAge() { return age; }
        public double getMaturity() { return maturity; }
        public String getState() { return state; }
        public RegionHistory getHistory() { return history; }
        public SuccessionState getSuccession() { return succession; }
        public int getStress() { return stress; }
        public long getLowTensionTicks() { return lowTensionTicks; }
        public String getPreviousState() { return previousState; }
        public long getLastSeenEpochMs() { return lastSeenEpochMs; }
        public boolean isLive() { return live; }

        NbtCompound toNbt() {
            NbtCompound nbt = new NbtCompound();
            nbt.putInt("identityId", identityId);
            nbt.putString("world", worldKey.getValue().toString());
            nbt.putInt("age", age);
            nbt.putDouble("maturity", maturity);
            nbt.putString("state", state == null ? "" : state);
            nbt.putString("previousState", previousState == null ? "" : previousState);
            nbt.putInt("stress", stress);
            nbt.putLong("lowTensionTicks", lowTensionTicks);
            nbt.putLong("lastSeenTick", lastSeenTick);
            nbt.putLong("lastSeenEpochMs", lastSeenEpochMs);
            nbt.putBoolean("live", live);

            NbtList chunkList = new NbtList();
            List<ChunkPos> ordered = new ArrayList<>(chunks);
            ordered.sort(Comparator.comparingInt((ChunkPos p) -> p.x).thenComparingInt(p -> p.z));
            for (ChunkPos pos : ordered) {
                NbtCompound chunk = new NbtCompound();
                chunk.putInt("x", pos.x);
                chunk.putInt("z", pos.z);
                chunkList.add(chunk);
            }
            nbt.put("chunks", chunkList);
            nbt.put("history", writeHistory(history));
            // Schema 2: progressive succession progression variables. Always emitted, even for a
            // still-healthy region, so "present but healthy" is distinguishable from "absent".
            nbt.put("succession",
                (succession == null ? new SuccessionState() : succession).toNbt());
            return nbt;
        }
    }

    /**
     * One durable chunk-local ecological unit, addressed by world + chunk position rather than by
     * the region identity that owned the chunk at capture time. This place-based keying is what
     * lets a local unit survive a region split/merge unchanged, and what stops one region from
     * overwriting another's local condition.
     */
    public static final class LocalUnitRecord {
        final RegistryKey<World> worldKey;
        final int x;
        final int z;
        final LocalEcologyState state;

        LocalUnitRecord(RegistryKey<World> worldKey, int x, int z, LocalEcologyState state) {
            this.worldKey = worldKey;
            this.x = x;
            this.z = z;
            this.state = state;
        }

        public RegistryKey<World> getWorldKey() { return worldKey; }
        public int getX() { return x; }
        public int getZ() { return z; }
        public LocalEcologyState getState() { return state; }

        NbtCompound toNbt() {
            NbtCompound nbt = new NbtCompound();
            nbt.putString("world", worldKey.getValue().toString());
            nbt.putInt("x", x);
            nbt.putInt("z", z);
            nbt.put("eco", (state == null ? new LocalEcologyState() : state).toNbt());
            return nbt;
        }
    }

    private final Map<Integer, RegionRecord> records = new HashMap<>();
    private final List<NbtCompound> quarantinedRecords = new ArrayList<>();
    /**
     * Durable disturbance packet bus. Embedded here, in the same compound as the regional and
     * local ecological state, so packet creation, both consumer acknowledgements and both consumer
     * ecosystems share one atomic persistence boundary. Schema 1 and 2 files have no bus and load
     * with an empty one.
     */
    private final DisturbanceBus bus = new DisturbanceBus();
    /** True when the last successful save used an atomic replacement. */
    private boolean lastSaveAtomic;
    /** Non-null diagnostic of the last failed save, kept observable for tests and reporting. */
    private String lastSaveFailure;
    /**
     * Test seam: force the atomic-move-unsupported branch. {@code null} uses the real filesystem.
     * The production policy is to fail the save explicitly rather than claim atomic durability.
     */
    static Boolean forceAtomicMoveUnsupportedForTest;
    /**
     * Chunk-local ecological units (spec PART IV C1 / B11). Stored as an additive, bounded, sibling
     * list so the schema-2 region-record contract is unchanged: a reader that predates local
     * ecology ignores the unknown top-level key, and a file that predates local ecology simply has
     * no units (migration by absence). Keyed by world + chunk position, it is independent of the
     * region identity that owned the chunk at capture time, so a unit survives split/merge.
     */
    private final List<LocalUnitRecord> localUnits = new ArrayList<>();
    /**
     * Highest schema seen on load. If a newer build wrote this file, we re-emit the newer marker
     * so a downgrade cannot cause the quarantined records to be interpreted on the next load.
     */
    private int highestSeenSchema = SCHEMA_VERSION;
    /** Monotonic identity allocator; persisted so a restart never reissues an identity. */
    private int nextIdentityId = 1;
    /** Lifetime count of identities ever created; persisted for diagnostics/continuity. */
    private int totalRegionsCreated = 0;

    /**
     * Locate the overworld's persistent-state manager without dereferencing the
     * {@code MinecraftServer.worlds} field directly. Reference/headless harnesses can supply a
     * server adapter that overrides {@link MinecraftServer#getWorlds()} but not the internal
     * navigation fields; using {@code getOverworld()} there raises an NPE unrelated to UTD.
     *
     * @return the state store, or {@code null} when the server has no durable store attached
     */
    public static RegionPersistentState getServerState(MinecraftServer server) {
        if (server == null) return null;
        ServerWorld overworld = null;
        for (ServerWorld world : server.getWorlds()) {
            if (world != null && World.OVERWORLD.equals(world.getRegistryKey())) {
                overworld = world;
                break;
            }
        }
        if (overworld == null) return null;
        PersistentStateManager manager = overworld.getPersistentStateManager();
        if (manager == null) return null;
        return manager.getOrCreate(TYPE, FILE_ID);
    }

    /**
     * Capture the current live regions and ecology state. Called periodically by
     * {@link RegionManager#refresh} and once more from {@code SERVER_STOPPING}.
     *
     * <p>Existing records whose identity is not currently live are retained until the grace
     * window/cap is exceeded. This is a merge, not a replacement.
     */
    public static void persist(MinecraftServer server) {
        // Hydrate first so allocator/count and retained records are not overwritten with
        // defaults on a shutdown that happened before the first region refresh.
        RegionManager.ensureHydrated(server);
        RegionPersistentState state = getServerState(server);
        if (state == null) {
            // Headless/reference server without a durable store: nothing to persist.
            return;
        }
        state.capture(server, System.currentTimeMillis());
    }

    void capture(MinecraftServer server, long nowMs) {
        List<Region> live = RegionManager.getRegions();
        Map<Integer, RegionEcologyManager.EcologySnapshot> ecology =
            RegionEcologyManager.snapshotForPersistence();

        Set<Integer> liveIdentities = new HashSet<>();
        // Build the new live set first so stale records can be marked not-live below.
        for (Region region : live) {
            liveIdentities.add(region.getIdentityId());
            RegionEcologyManager.EcologySnapshot eco = ecology.get(region.getIdentityId());
            RegionRecord record = new RegionRecord(
                region.getIdentityId(),
                region.getWorldKey(),
                new LinkedHashSet<>(region.getChunks()),
                region.getAge(),
                region.getMaturity(),
                region.getState().name(),
                eco == null ? new RegionHistory() : eco.history().copy(),
                eco == null || eco.succession() == null
                    ? new SuccessionState() : eco.succession().copy(),
                eco == null ? 0 : eco.stress(),
                eco == null ? 0L : eco.lowTensionTicks(),
                eco == null || eco.previousState() == null ? "" : eco.previousState().name(),
                TensionServerTickHelper.currentTick(),
                nowMs,
                true
            );
            records.put(record.identityId, record);
        }

        // Retain stale records for the grace window; mark them non-live.
        for (RegionRecord old : new ArrayList<>(records.values())) {
            if (liveIdentities.contains(old.identityId) || !old.live) {
                continue;
            }
            records.put(old.identityId, new RegionRecord(
                old.identityId, old.worldKey, old.chunks, old.age, old.maturity, old.state,
                old.history.copy(), old.succession == null ? new SuccessionState() : old.succession.copy(),
                old.stress, old.lowTensionTicks, old.previousState,
                old.lastSeenTick, old.lastSeenEpochMs, false));
        }

        pruneStale(nowMs, liveIdentities);

        // Chunk-local ecological units. snapshots are already deterministic and bounded by the
        // manager, so this capture cannot grow the file without bound.
        localUnits.clear();
        for (RegionEcologyManager.LocalSnapshot snapshot : RegionEcologyManager.snapshotLocalForPersistence()) {
            localUnits.add(new LocalUnitRecord(
                snapshot.world(), snapshot.x(), snapshot.z(), snapshot.state()));
        }

        nextIdentityId = RegionManager.peekNextIdentityId();
        totalRegionsCreated = RegionManager.getTotalRegionsCreated();
        markDirty();
    }

    private void pruneStale(long nowMs, Set<Integer> liveIdentities) {
        List<RegionRecord> stale = new ArrayList<>();
        for (RegionRecord record : records.values()) {
            if (!liveIdentities.contains(record.identityId)) {
                stale.add(record);
            }
        }
        // Oldest first: retention is measured from the last time the identity was observed live.
        stale.sort(Comparator.comparingLong(r -> r.lastSeenEpochMs));
        for (RegionRecord record : stale) {
            if (nowMs - record.lastSeenEpochMs > RETENTION_GRACE_MS) {
                records.remove(record.identityId);
            }
        }
        if (records.size() > MAX_RECORDS) {
            // Remove the oldest non-live records first; never drop a live identity to satisfy the cap.
            List<RegionRecord> removable = new ArrayList<>(stale);
            removable.sort(Comparator.comparingLong(r -> r.lastSeenEpochMs));
            for (RegionRecord record : removable) {
                if (records.size() <= MAX_RECORDS) break;
                if (!records.containsKey(record.identityId)) continue;
                if (records.get(record.identityId).live) continue;
                records.remove(record.identityId);
            }
        }
    }

    public List<RegionRecord> getRecords() {
        List<RegionRecord> result = new ArrayList<>(records.values());
        result.sort(Comparator.comparingInt(r -> r.identityId));
        return result;
    }

    public int getNextIdentityId() {
        return Math.max(1, nextIdentityId);
    }

    public int getTotalRegionsCreated() {
        return Math.max(0, totalRegionsCreated);
    }

    public int getQuarantinedRecordCount() {
        return quarantinedRecords.size();
    }

    /** The durable disturbance bus embedded in this state. */
    public DisturbanceBus bus() {
        return bus;
    }

    /** Mark the compound dirty after a caller mutated the embedded bus. */
    public void markMutated() {
        markDirty();
    }

    /** True when the last successful save used an atomic replacement. */
    public boolean wasLastSaveAtomic() {
        return lastSaveAtomic;
    }

    /** Diagnostic of the last failed save, or {@code null} if the last save succeeded. */
    public String lastSaveFailure() {
        return lastSaveFailure;
    }

    /** Durable chunk-local ecological units, in deterministic (world, x, z) order. */
    public List<LocalUnitRecord> getLocalUnits() {
        List<LocalUnitRecord> result = new ArrayList<>(localUnits);
        result.sort(Comparator
            .comparing((LocalUnitRecord r) -> r.worldKey.getValue().toString())
            .thenComparingInt(r -> r.x)
            .thenComparingInt(r -> r.z));
        return result;
    }

    public int getLocalUnitCount() {
        return localUnits.size();
    }

    /**
     * Atomic persistence (Phase 9.1, G-16).
     *
     * <p>Vanilla {@link PersistentState#save(File)} truncates and rewrites the final
     * {@code .dat} in place. A hard kill during that write can therefore leave a truncated gzip
     * stream, and the next load silently starts from an empty state. This override writes the
     * complete compound to a sibling {@code .dat.tmp}, forces it to disk, then moves it over the
     * target. A crash at any point leaves either the previous complete file or the new complete
     * file, never a half-written record set.
     *
     * <p><strong>Atomic-move policy.</strong> Atomic replacement is required. If the filesystem
     * reports {@link java.nio.file.AtomicMoveNotSupportedException}, the save fails explicitly:
     * the dirty flag stays set, the previous complete file is left untouched, and the failure is
     * logged and exposed through {@link #lastSaveFailure()}. The implementation never claims an
     * atomic commit when the filesystem did not provide one.
     *
     * <p>The dirty flag is cleared <em>only</em> after the complete replacement succeeds. A failed
     * save remains dirty and is retried by the next persistence cycle.
     */
    @Override
    public void save(java.io.File file) {
        if (!isDirty()) return;
        java.nio.file.Path target = file.toPath();
        java.nio.file.Path tmp = target.resolveSibling(file.getName() + ".tmp");
        try {
            NbtCompound root = new NbtCompound();
            root.put(NbtHelper.DATA_KEY, writeNbt(new NbtCompound()));
            NbtHelper.putDataVersion(root);
            NbtIo.writeCompressed(root, tmp);
            // Best-effort durability: force the temp file before the rename.
            try (java.nio.channels.FileChannel channel = java.nio.channels.FileChannel.open(
                    tmp, java.nio.file.StandardOpenOption.WRITE)) {
                channel.force(true);
            }
            try {
                if (Boolean.TRUE.equals(forceAtomicMoveUnsupportedForTest)) {
                    throw new java.nio.file.AtomicMoveNotSupportedException(
                        tmp.toString(), target.toString(), "forced by test");
                }
                java.nio.file.Files.move(tmp, target,
                    java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                    java.nio.file.StandardCopyOption.ATOMIC_MOVE);
            } catch (java.nio.file.AtomicMoveNotSupportedException unsupported) {
                // Documented production policy: fail explicitly, keep the previous complete file
                // and the dirty flag, and never report an atomic commit that did not happen.
                lastSaveAtomic = false;
                lastSaveFailure = "atomic_move_unsupported:" + target;
                System.out.println("[UTD-PERSIST] atomic_move_unsupported file=" + file.getName()
                    + " - save failed explicitly, dirty retained");
                com.utdmod.UTDMod.LOGGER.error(
                    "Atomic replacement is unavailable for {}; refusing a non-atomic save", file);
                try {
                    java.nio.file.Files.deleteIfExists(tmp);
                } catch (java.io.IOException ignored) {
                    // A stale .tmp is harmless: the next save overwrites it.
                }
                return;
            }
            lastSaveAtomic = true;
            lastSaveFailure = null;
            setDirty(false);
            System.out.println("[UTD-PERSIST] atomic_save_ok file=" + file.getName()
                + " bytes=" + java.nio.file.Files.size(target));
        } catch (java.io.IOException e) {
            // The dirty flag is deliberately not cleared: the next save cycle retries.
            lastSaveAtomic = false;
            lastSaveFailure = e.getClass().getSimpleName() + ":" + e.getMessage();
            System.out.println("[UTD-PERSIST] atomic_save_failed file=" + file.getName()
                + " reason=" + lastSaveFailure + " - dirty retained");
            com.utdmod.UTDMod.LOGGER.error("Could not save UTD region data {}", file, e);
        }
    }

    @Override
    public NbtCompound writeNbt(NbtCompound nbt) {
        nbt.putInt("schemaVersion", Math.max(SCHEMA_VERSION, highestSeenSchema));
        nbt.putInt("nextIdentityId", Math.max(1, nextIdentityId));
        nbt.putInt("totalRegionsCreated", Math.max(0, totalRegionsCreated));

        List<RegionRecord> ordered = getRecords();
        NbtList list = new NbtList();
        for (RegionRecord record : ordered) {
            list.add(record.toNbt());
        }
        for (NbtCompound quarantined : quarantinedRecords) {
            list.add(quarantined.copy());
        }
        nbt.put("regions", list);

        // Additive top-level sibling list: a reader that predates local ecology ignores this key,
        // and the schema-2 region-record contract is unchanged. Bounded defensively at write time.
        NbtList localList = new NbtList();
        int written = 0;
        for (LocalUnitRecord unit : localUnits) {
            if (written >= MAX_LOCAL_UNITS) break;
            localList.add(unit.toNbt());
            written++;
        }
        nbt.put("localUnits", localList);
        // Additive schema 3 sibling. A reader that predates the bus ignores it; a file that
        // predates schema 3 simply has no bus and loads with a valid empty one.
        nbt.put("disturbanceBus", bus.toNbt());
        return nbt;
    }

    public static RegionPersistentState fromNbt(NbtCompound nbt) {
        RegionPersistentState state = new RegionPersistentState();
        int schema = nbt.contains("schemaVersion", NbtElement.INT_TYPE)
            ? nbt.getInt("schemaVersion") : 1;
        if (schema < MIN_SUPPORTED_SCHEMA_VERSION) {
            // No lower schema has ever shipped; treat as v1 with defaults.
            schema = 1;
        }
        state.highestSeenSchema = Math.max(SCHEMA_VERSION, schema);

        NbtList list = nbt.getList("regions", NbtElement.COMPOUND_TYPE);
        for (int i = 0; i < list.size(); i++) {
            NbtCompound raw = list.getCompound(i);
            if (schema > SCHEMA_VERSION) {
                state.quarantinedRecords.add(raw.copy());
                continue;
            }
            RegionRecord record = readRecord(raw);
            if (record == null) {
                state.quarantinedRecords.add(raw.copy());
            } else {
                state.records.put(record.identityId, record);
            }
        }

        // Optional local units: absent in any save written before the spatial layer, which is the
        // correct migration (no units → a freshly-created healthy default per chunk on first use).
        NbtList localList = nbt.getList("localUnits", NbtElement.COMPOUND_TYPE);
        for (int i = 0; i < localList.size() && state.localUnits.size() < MAX_LOCAL_UNITS; i++) {
            LocalUnitRecord unit = readLocalUnit(localList.getCompound(i));
            if (unit != null) {
                state.localUnits.add(unit);
            }
        }

        state.nextIdentityId = Math.max(1, nbt.getInt("nextIdentityId"));
        state.totalRegionsCreated = Math.max(0, nbt.getInt("totalRegionsCreated"));

        // Schema 3 bus. Absence is the correct migration for every earlier schema: an empty bus
        // acknowledges nothing (acks default to zero), fabricates no packets, and leaves all
        // existing region, local-unit, history and succession state untouched.
        state.bus.copyFrom(DisturbanceBus.fromNbt(
            nbt.contains("disturbanceBus", NbtElement.COMPOUND_TYPE)
                ? nbt.getCompound("disturbanceBus") : new NbtCompound()));

        // Guarantee the allocator cannot collide with a restored identity.
        for (RegionRecord record : state.records.values()) {
            if (record.identityId >= state.nextIdentityId) {
                state.nextIdentityId = record.identityId + 1;
            }
        }
        return state;
    }

    private static RegionRecord readRecord(NbtCompound nbt) {
        if (!nbt.contains("identityId", NbtElement.INT_TYPE)
            || !nbt.contains("world", NbtElement.STRING_TYPE)) {
            return null;
        }
        int identityId = nbt.getInt("identityId");
        if (identityId <= 0) return null;

        Identifier worldId = Identifier.tryParse(nbt.getString("world"));
        if (worldId == null) return null;
        RegistryKey<World> worldKey = RegistryKey.of(RegistryKeys.WORLD, worldId);

        NbtList chunkList = nbt.getList("chunks", NbtElement.COMPOUND_TYPE);
        Set<ChunkPos> chunks = new LinkedHashSet<>();
        for (int i = 0; i < chunkList.size(); i++) {
            NbtCompound chunk = chunkList.getCompound(i);
            if (!chunk.contains("x", NbtElement.INT_TYPE)
                || !chunk.contains("z", NbtElement.INT_TYPE)) {
                return null;
            }
            chunks.add(new ChunkPos(chunk.getInt("x"), chunk.getInt("z")));
        }

        double maturity = nbt.contains("maturity", NbtElement.DOUBLE_TYPE)
            ? nbt.getDouble("maturity") : 0.0;
        if (!Double.isFinite(maturity) || maturity < 0.0) maturity = 0.0;

        return new RegionRecord(
            identityId,
            worldKey,
            chunks,
            Math.max(1, nbt.getInt("age")),
            maturity,
            nbt.getString("state"),
            readHistory(nbt.contains("history", NbtElement.COMPOUND_TYPE)
                ? nbt.getCompound("history") : new NbtCompound()),
            // Schema 2 (migration): a v1 record has no "succession" compound, which loads as a
            // healthy default. fromNbt is tolerant of missing/partial/invalid fields.
            SuccessionState.fromNbt(nbt.contains("succession", NbtElement.COMPOUND_TYPE)
                ? nbt.getCompound("succession") : new NbtCompound()),
            nbt.getInt("stress"),
            nbt.getLong("lowTensionTicks"),
            nbt.getString("previousState"),
            nbt.getLong("lastSeenTick"),
            nbt.getLong("lastSeenEpochMs"),
            nbt.getBoolean("live")
        );
    }

    private static LocalUnitRecord readLocalUnit(NbtCompound nbt) {
        if (!nbt.contains("world", NbtElement.STRING_TYPE)) {
            return null;
        }
        Identifier worldId = Identifier.tryParse(nbt.getString("world"));
        if (worldId == null) {
            return null;
        }
        RegistryKey<World> worldKey = RegistryKey.of(RegistryKeys.WORLD, worldId);
        int x = nbt.getInt("x");
        int z = nbt.getInt("z");
        LocalEcologyState state = LocalEcologyState.fromNbt(
            nbt.contains("eco", NbtElement.COMPOUND_TYPE)
                ? nbt.getCompound("eco") : new NbtCompound());
        return new LocalUnitRecord(worldKey, x, z, state);
    }

    private static NbtCompound writeHistory(RegionHistory history) {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt("treesCut", history.getTreesCut());
        nbt.putInt("blocksMined", history.getBlocksMined());
        nbt.putInt("firesStarted", history.getFiresStarted());
        nbt.putInt("structuresBuilt", history.getStructuresBuilt());
        nbt.putInt("animalsKilled", history.getAnimalsKilled());
        nbt.putInt("cropsHarvested", history.getCropsHarvested());
        nbt.putLong("age", history.getAge());
        return nbt;
    }

    private static RegionHistory readHistory(NbtCompound nbt) {
        return new RegionHistory(
            Math.max(0, nbt.getInt("treesCut")),
            Math.max(0, nbt.getInt("blocksMined")),
            Math.max(0, nbt.getInt("firesStarted")),
            Math.max(0, nbt.getInt("structuresBuilt")),
            Math.max(0, nbt.getInt("animalsKilled")),
            Math.max(0, nbt.getInt("cropsHarvested")),
            Math.max(0L, nbt.getLong("age"))
        );
    }

    /**
     * Small indirection so this class does not read a mutable tick counter directly in tests.
     * Package-private so tests can avoid initialising the whole server tick loop.
     */
    static final class TensionServerTickHelper {
        static long currentTick() {
            return com.utdmod.core.TensionServerTick.getTickCounter();
        }
    }

    /** Restore the identity allocator and prior-region map into {@link RegionManager}. */
    List<RegionRecord> persistedRecords() {
        return getRecords();
    }

    String describeForDiagnostics() {
        int live = 0;
        int retained = 0;
        for (RegionRecord record : records.values()) {
            if (record.live) live++;
            else retained++;
        }
        return "regions=" + records.size() + " live=" + live + " retained=" + retained
            + " quarantined=" + quarantinedRecords.size()
            + " nextIdentityId=" + nextIdentityId
            + " totalCreated=" + totalRegionsCreated;
    }
}
