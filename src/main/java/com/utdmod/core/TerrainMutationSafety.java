package com.utdmod.core;

import com.utdmod.experiment.WorldMutationAudit;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SpatialTrafficLedger;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

/**
 * Shared terrain-mutation safety contract for the two surface-mutating subsystems: organic road
 * wear (workstream A) and progressive ecological succession (workstream B).
 *
 * <p>Both subsystems write blocks directly through {@code world.setBlockState} from the server
 * thread, so they are governed by a single set of ownership rules. This class is the single source
 * of truth for:
 * <ul>
 *   <li>{@link #isNaturalSoil(Block)} — natural ground surfaces ecology treats as mutable
 *       substrate (used to select columns and to gate ecological treatment).</li>
 *   <li>{@link #canWearAsRoad(Block)} — natural ground surfaces road wear may convert.</li>
 *   <li>{@link #isRoadSurface(Block)} / {@link #canEcologicallyMutate(Block)} —
 *       the established road surface ({@code DIRT_PATH}) that ecological succession must never
 *       restore or replace.</li>
 * </ul>
 *
 * <h2>Interaction between the two systems</h2>
 * Road wear and ecological ground disturbance remain semantically distinct: road wear expresses
 * repeated traversal (progressive wear), ecological succession expresses disturbance-and-recovery
 * history. Where both legitimately influence the same column, the rules are:
 * <ul>
 *   <li>The road's durable surface is {@code DIRT_PATH}. Ecology never rewrites it, so an
 *       established road is not silently eroded by recovery.</li>
 *   <li>{@code DIRT} and {@code COARSE_DIRT} are transitional materials produced by <em>both</em>
 *       systems (road wear and ecological bare ground). While the column's cell has an active
 *       durable-wear claim in the road's persisted {@link SpatialTrafficLedger}
 *       ({@code durableWear > 0.0}), road wear takes priority and ecological restoration skips
 *       its ground write. Once the claim decays to zero, ecological restoration is eligible
 *       again. The road's durable-wear ledger and the ecological unit state remain independent,
 *       so neither system's persistence is destroyed.</li>
 *   <li>Neither subsystem writes through an event hook, so a system-generated block change is
 *       never misread as a player construction/traversal event and cannot feed an event loop.</li>
 *   <li>Both call sites re-read the current block immediately before writing.</li>
 * </ul>
 *
 * <h2>Testability seam</h2>
 * The eligibility rules are expressed as pure predicates over {@link GroundMaterial}, the
 * block-free classification the two subsystems share. Only {@link #classify(Block)} converts a
 * live {@link Block} to that classification; the Minecraft block registry cannot be initialised
 * from the unit-test source set, so the ownership rules are unit-tested through the
 * {@link GroundMaterial} predicates while the {@link Block} adapters (and {@link #classify}) are
 * exercised at runtime. This keeps one definition of each rule rather than a duplicated
 * test-only copy.
 *
 * <p><b>Shared limitation.</b> With no block-placement provenance, eligibility is conservative and
 * type-based: a player-placed natural soil block cannot be distinguished from natural soil. Both
 * call sites document this.
 */
public final class TerrainMutationSafety {
    private TerrainMutationSafety() {}

    /**
     * Block-free ground classification shared by both subsystems. It is the single source of truth
     * the eligibility predicates are defined against; {@link #classify(Block)} is the only member
     * that references the Minecraft block registry.
     */
    public enum GroundMaterial {
        GRASS_BLOCK,
        DIRT,
        COARSE_DIRT,
        STONE,
        SAND,
        GRAVEL,
        /** The established organic road surface ({@code DIRT_PATH}) — road-owned. */
        ROAD_SURFACE,
        /** Anything else: functional, valuable, protected, support, fluid or player-placed. */
        OTHER
    }

    /**
     * Classify a live block into a {@link GroundMaterial}. This is the only member that reads the
     * Minecraft block registry, so it is the boundary the unit tests cannot cross; every rule below
     * is defined on {@link GroundMaterial} and can therefore be tested without a running game.
     */
    public static GroundMaterial classify(Block block) {
        if (block == Blocks.GRASS_BLOCK) return GroundMaterial.GRASS_BLOCK;
        if (block == Blocks.DIRT) return GroundMaterial.DIRT;
        if (block == Blocks.COARSE_DIRT) return GroundMaterial.COARSE_DIRT;
        if (block == Blocks.STONE) return GroundMaterial.STONE;
        if (block == Blocks.SAND) return GroundMaterial.SAND;
        if (block == Blocks.GRAVEL) return GroundMaterial.GRAVEL;
        if (block == Blocks.DIRT_PATH) return GroundMaterial.ROAD_SURFACE;
        return GroundMaterial.OTHER;
    }

    // ---------------------------------------------------------------------------------------------
    // Pure ownership rules (testable without the block registry)
    // ---------------------------------------------------------------------------------------------

    /** Established road surface: road-owned and never restored or replaced by ecological succession. */
    public static boolean isRoadSurface(GroundMaterial material) {
        return material == GroundMaterial.ROAD_SURFACE;
    }

    /** Natural ground surfaces the ecological model treats as mutable substrate. */
    public static boolean isNaturalSoil(GroundMaterial material) {
        return switch (material) {
            case GRASS_BLOCK, DIRT, COARSE_DIRT, STONE, SAND, GRAVEL -> true;
            case ROAD_SURFACE, OTHER -> false;
        };
    }

    /** Natural ground ecology may mutate; established road surfaces are excluded. */
    public static boolean canEcologicallyMutate(GroundMaterial material) {
        return isNaturalSoil(material) && !isRoadSurface(material);
    }

    /**
     * Natural ground on which a single-block plant may be established. This is narrower than
     * {@link #isNaturalSoil}: stone, sand and gravel are valid ecological <em>substrate</em> for
     * exposure/weathering but do not support the herbaceous or woody cover the AWE-5 vegetation
     * actuator places. The predicate is the shared contract that keeps the vegetation actuator
     * from writing onto a surface vanilla itself would reject.
     */
    public static boolean isPlantableSoil(GroundMaterial material) {
        return material == GroundMaterial.GRASS_BLOCK
            || material == GroundMaterial.DIRT
            || material == GroundMaterial.COARSE_DIRT;
    }

    /**
     * Natural ground road wear may convert to a worn material. Established road surfaces are
     * excluded (wear is idempotent); the transitional materials already produced by wear are
     * excluded too, matching the idempotency check in the road mutation path.
     */
    public static boolean canWearAsRoad(GroundMaterial material) {
        return material == GroundMaterial.GRASS_BLOCK || material == GroundMaterial.DIRT;
    }

    /**
     * Transitional degraded ground an ecological recovery step may restore to grass. Excludes the
     * established road surface, so recovery can never remove road persistence.
     */
    public static boolean isRecoverableGround(GroundMaterial material) {
        return material == GroundMaterial.DIRT || material == GroundMaterial.COARSE_DIRT;
    }

    /**
     * True when the column {@code (worldX, worldZ)} has an active durable-wear claim: its chunk
     * has a {@link SpatialTrafficLedger} and the cell containing the column has
     * {@code durableWear > 0.0}. A missing ledger or zero wear means no claim. The ledger's own
     * decay prunes expired wear to zero, so claims expire without separate state.
     */
    public static boolean isRoadClaimedAt(SpatialTrafficLedger ledger, double worldX, double worldZ) {
        if (ledger == null) {
            return false;
        }
        int cell = SpatialTrafficLedger.cellIndexAt(worldX, worldZ);
        if (cell < 0 || cell >= SpatialTrafficLedger.CELLS) {
            return false;
        }
        return ledger.getDurableWear(cell) > 0.0;
    }

    /** Chunk-lookup form of {@link #isRoadClaimedAt(SpatialTrafficLedger, double, double)}. */
    public static boolean isRoadClaimedAt(ChunkTensionData data, double worldX, double worldZ) {
        if (data == null || !Double.isFinite(worldX) || !Double.isFinite(worldZ)) {
            return false;
        }
        int chunkX = (int) Math.floorDiv((long) Math.floor(worldX), 16L);
        int chunkZ = (int) Math.floorDiv((long) Math.floor(worldZ), 16L);
        return isRoadClaimedAt(data.getSpatialTraffic(new ChunkPos(chunkX, chunkZ)), worldX, worldZ);
    }

    /** World-lookup form of {@link #isRoadClaimedAt(ChunkTensionData, double, double)}. */
    public static boolean isRoadClaimedAt(ServerWorld world, BlockPos pos) {
        if (world == null || pos == null) {
            return false;
        }
        return isRoadClaimedAt(ChunkTensionData.getServerState(world), pos.getX(), pos.getZ());
    }

    /**
     * Combined D1 restoration gate: the current material must be recoverable ground and the
     * column must not be under an active durable-wear claim.
     */
    public static boolean isRestorationAllowed(GroundMaterial material, ChunkTensionData data,
                                               double worldX, double worldZ) {
        return isRecoverableGround(material) && !isRoadClaimedAt(data, worldX, worldZ);
    }

    // ---------------------------------------------------------------------------------------------
    // Block adapters (behaviour identical to the rules above; used by the two subsystems)
    // ---------------------------------------------------------------------------------------------

    public static boolean isRoadSurface(Block block) {
        return isRoadSurface(classify(block));
    }

    public static boolean isNaturalSoil(Block block) {
        return isNaturalSoil(classify(block));
    }

    public static boolean canEcologicallyMutate(Block block) {
        return canEcologicallyMutate(classify(block));
    }

    public static boolean isPlantableSoil(Block block) {
        return isPlantableSoil(classify(block));
    }

    public static boolean canWearAsRoad(Block block) {
        return canWearAsRoad(classify(block));
    }

    public static boolean isRecoverableGround(Block block) {
        return isRecoverableGround(classify(block));
    }

    /**
     * World-free restoration seam. The live {@link #restoreGroundToGrass(ServerWorld, BlockPos)}
     * adapter supplies the block reads/write and audit call through this contract; tests supply
     * an in-memory adapter so the shared eligibility, durable-wear claim, TOCTOU re-read and
     * audit-ordering behaviour can be exercised without initialising the Minecraft block registry.
     */
    public interface RestorationTarget {
        /** Classify the block currently at the target column. */
        GroundMaterial currentMaterial();

        /** Whether restoration is allowed at the target column under the shared D1 gate. */
        boolean isRestorationCurrentlyAllowed(GroundMaterial material);

        /** Re-read the target immediately before writing; true when it is unchanged. */
        boolean unchangedSinceRead();

        /** Write {@code GRASS_BLOCK} at the target column. */
        void writeGrass();

        /** Emit the successful {@code GROUND_RESTORATION} audit event. */
        void auditRestoration();
    }

    /**
     * Block-free core of {@link #restoreGroundToGrass(ServerWorld, BlockPos)}. Preserves the
     * exact ordering: recoverable-material check, active durable-wear claim rejection, immediate
     * re-read, write, then audit — audit is emitted only after a successful write.
     *
     * @return {@code true} when the block was mutated
     */
    public static boolean restoreGroundToGrass(RestorationTarget target) {
        GroundMaterial material = target.currentMaterial();
        if (!isRecoverableGround(material)) {
            return false;
        }
        // Active durable road wear takes priority: skip ecological ground restoration while the
        // column's spatial-wear cell is claimed, and resume once the ledger decays to zero.
        if (!target.isRestorationCurrentlyAllowed(material)) {
            return false;
        }
        // Re-read immediately before mutation so a block changed since the eligibility check
        // (e.g. an established road surface) is never overwritten.
        if (!target.unchangedSinceRead()) {
            return false;
        }
        target.writeGrass();
        target.auditRestoration();
        return true;
    }

    /**
     * TOCTOU-safe restoration of degraded ground to {@code GRASS_BLOCK}. Mutates only when the
     * current block is still a recoverable transitional ground material (never an established road
     * surface) and the column has no active durable-wear claim, re-reading the block immediately
     * before writing — mirroring the road path's guarded write so both subsystems obey one
     * mutation-safety contract.
     *
     * @return {@code true} when the block was mutated
     */
    public static boolean restoreGroundToGrass(ServerWorld world, BlockPos pos) {
        BlockState initial = world.getBlockState(pos);
        return restoreGroundToGrass(new RestorationTarget() {
            @Override
            public GroundMaterial currentMaterial() {
                return classify(initial.getBlock());
            }

            @Override
            public boolean isRestorationCurrentlyAllowed(GroundMaterial material) {
                return isRestorationAllowed(material, ChunkTensionData.getServerState(world),
                    pos.getX(), pos.getZ());
            }

            @Override
            public boolean unchangedSinceRead() {
                return world.getBlockState(pos).getBlock() == initial.getBlock();
            }

            @Override
            public void writeGrass() {
                world.setBlockState(pos, Blocks.GRASS_BLOCK.getDefaultState());
            }

            @Override
            public void auditRestoration() {
                BlockState grass = Blocks.GRASS_BLOCK.getDefaultState();
                WorldMutationAudit.mutation(world, "recovery", TerrainMutationSafety.class.getName(),
                    "TerrainMutationSafety.restoreGroundToGrass", pos, "GROUND_RESTORATION",
                    initial, grass);
            }
        });
    }
}
