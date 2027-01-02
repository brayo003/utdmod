package com.utdmod.marl.phase10;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.comm.ContributionKind;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import com.utdmod.marl.comm.SkeletonContributionPayload;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.tension.ChunkTensionData;
import net.minecraft.SharedConstants;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.PersistentStateManager;
import net.minecraft.world.World;
import sun.misc.Unsafe;
import java.io.File;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Six-stage discrete-motion simulator using production Java UTD/substrate pathways. */
public final class Phase10Environment {
    public static final List<String> CONDITIONS = List.of("FULL", "ORDINARY_ONLY", "SUBSTRATE_ONLY",
        "LEDGER_ONLY", "SUBSTRATE_DISABLED", "SPATIALLY_SCRAMBLED", "SPATIAL_REVERSAL",
        "FROZEN_SUBSTRATE", "EXPIRY_DECAY", "PROPAGATION_ON");
    public static final List<String> LAYOUTS = List.of("standard", "rotated90", "mirrored",
        "translated", "offset_chokepoints", "wide_corridors", "long_targets");
    private static boolean bootstrapped;
    private static final java.util.concurrent.atomic.AtomicLong TIME = new java.util.concurrent.atomic.AtomicLong();

    private final String condition, layout, episodeId;
    private final long seed;
    private final int bitA, bitB;
    private final UUID idA, idB;
    private final int baseX, baseZ;
    private final List<ChunkPos> candidates = new ArrayList<>();
    private final ChunkTensionData data;
    private final HeadlessWorld world;
    private final int[][] dirs;
    private int stage;
    private int ax, az, bx, bz;
    private int branchAX, branchAZ, branchBX, branchBZ;
    private long tick = 1;
    private long contributionA = -1, contributionB = -1;
    private long publishA = 0, publishB = 0;
    private long lastContributionCreatedTick=-1,lastContributionExpiryTick=-1;
    private int lastActualPublicationDelayTicks=-1;
    private boolean aOwnCorrect, aArrival, aAccepted, aPublished;
    private boolean bReceiveCorrect, bReturn, bOwnCorrect, bAccepted, bPublished;
    private boolean aReceiveCorrect, bArrival;
    private boolean complete;
    private double returnRewardA, returnRewardB;
    private Phase10Observation currentObservation;

    public Phase10Environment(String condition, String layout, long seed, int delayTicks) throws Exception {
        bootstrap();
        if (!CONDITIONS.contains(condition)) throw new IllegalArgumentException("unknown condition " + condition);
        if (!LAYOUTS.contains(layout)) throw new IllegalArgumentException("unknown layout " + layout);
        this.condition = condition; this.layout = layout; this.seed = seed;
        this.episodeId = "p10-" + Long.toUnsignedString(seed, 36) + "-" + UUID.randomUUID().toString().substring(0, 8);
        bitA = privateBit(seed, 0); bitB = privateBit(seed, 1);
        // UUIDs vary by seed and role, while both roles use the same policy parameters.
        idA = UUID.nameUUIDFromBytes(("p10-A-" + seed).getBytes(StandardCharsets.UTF_8));
        idB = UUID.nameUUIDFromBytes(("p10-B-" + seed).getBytes(StandardCharsets.UTF_8));
        baseX = "translated".equals(layout) ? 9 : ("offset_chokepoints".equals(layout) ? -6 : 0);
        baseZ = "translated".equals(layout) ? -7 : ("offset_chokepoints".equals(layout) ? 11 : 0);
        dirs = directions(layout);
        File dir = new File(System.getProperty("java.io.tmpdir"), "utd-phase10-" + ProcessHandle.current().pid()
            + "-" + UUID.randomUUID());
        if (!dir.mkdirs() && !dir.isDirectory()) throw new IllegalStateException("cannot create " + dir);
        data = new ChunkTensionData();
        PersistentStateManager manager = new PersistentStateManager(dir, null);
        manager.set("chunk_tension_data", data);
        world = HeadlessWorld.create(manager);
        world.worldTime = TIME.incrementAndGet() * 100000L;
        SkeletonContributionConfig.reset();
        SkeletonContributionConfig.setEnabled(true);
        SkeletonContributionConfig.setCoordinationEnabled(false);
        SkeletonContributionConfig.setPropagationEnabled("PROPAGATION_ON".equals(condition));
        SkeletonContributionConfig.setPropagationMaxHops(1);
        SkeletonContributionConfig.setPropagationDecay(0.5);
        SkeletonContributionConfig.setDecayFactor(0.85);
        SkeletonContributionConfig.setImpulseScale(0.5);
        SkeletonContributionConfig.setCooldownTicks(0);
        SkeletonContributionConfig.setTtlTicks("EXPIRY_DECAY".equals(condition) ? 12 : 1200);
        SkeletonContributionService.resetForTests();
        UTDConfig.modalEnabled = false;
        tick = 5;
        world.worldTime += 1;
        TensionTraceClock.setServerTick(tick);
        Phase10ExperimentSubstrate.Initialization init =
            Phase10ExperimentSubstrate.initialize(data, world, baseX, baseZ);
        candidates.addAll(init.candidates());
        ax = baseX; az = baseZ; bx = baseX; bz = baseZ;
        currentObservation = observation(0, idA, ax, az, targetForStage(0), bitA == 1 ? 0.90 : 0.20);
    }

    private static synchronized void bootstrap() throws Exception {
        if (bootstrapped) return;
        SharedConstants.createGameVersion();
        Field f = net.minecraft.Bootstrap.class.getDeclaredField("initialized");
        f.setAccessible(true); f.setBoolean(null, true); bootstrapped = true;
    }

    static int privateBit(long seed, int role) {
        long z = seed + 0x9E3779B97F4A7C15L * (role + 1L);
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        z ^= z >>> 31;
        return (int)(z & 1L);
    }

    private static Unsafe unsafe() throws Exception {
        Field f = Unsafe.class.getDeclaredField("theUnsafe"); f.setAccessible(true); return (Unsafe) f.get(null);
    }

    static final class HeadlessWorld extends ServerWorld {
        @SuppressWarnings("unused") HeadlessWorld() {
            super(null, null, null, null, null, null, null, false, 0L, List.of(), false, null);
            throw new AssertionError("constructor-bypassed");
        }
        private PersistentStateManager manager;
        private long worldTime;
        static HeadlessWorld create(PersistentStateManager manager) throws Exception {
            HeadlessWorld w = (HeadlessWorld) unsafe().allocateInstance(HeadlessWorld.class);
            w.manager = manager; return w;
        }
        @Override public boolean isChunkLoaded(int x, int z) { return true; }
        @Override public PersistentStateManager getPersistentStateManager() { return manager; }
        @Override public net.minecraft.registry.RegistryKey<World> getRegistryKey() { return World.OVERWORLD; }
        @Override public long getTime() { return worldTime; }
    }

    private static int[][] directions(String layout) {
        int[][] d = {{0,-1},{0,1},{-1,0},{1,0}}; // north south west east
        int rotations = "rotated90".equals(layout) ? 1 : 0;
        for (int r = 0; r < rotations; r++) for (int i=0;i<4;i++) d[i] = new int[]{-d[i][1], d[i][0]};
        if ("mirrored".equals(layout)) for (int i=0;i<4;i++) d[i][0] *= -1;
        return d;
    }
    private int[] targetForStage(int s) {
        int distance=branchDistance();
        return switch (s) {
            case 0, 2 -> new int[]{baseX + distance*dirs[0][0], baseZ + distance*dirs[0][1]};
            case 4, 5 -> new int[]{baseX + distance*dirs[3][0], baseZ + distance*dirs[3][1]};
            default -> new int[]{baseX, baseZ};
        };
    }
    private int branchDistance() {
        return switch (layout) {
            case "offset_chokepoints" -> 2;
            case "wide_corridors" -> 2;
            case "long_targets" -> 3;
            default -> 1;
        };
    }
    private int[] chosenBranch(int stageId, int action) {
        int axisIndex = (stageId == 0 || stageId == 2) ? 0 : 3;
        int sign = action == SkeletonAction.APPROACH.id() ? 1
            : action == SkeletonAction.RETREAT.id() ? -1 : 0;
        int distance=branchDistance();
        return new int[]{baseX + sign*distance*dirs[axisIndex][0], baseZ + sign*distance*dirs[axisIndex][1]};
    }
    private Phase9Channels channels() {
        return switch (condition) {
            case "ORDINARY_ONLY", "SUBSTRATE_DISABLED" -> Phase9Channels.ORDINARY_ONLY;
            case "SUBSTRATE_ONLY" -> Phase9Channels.SUBSTRATE_ONLY;
            case "LEDGER_ONLY" -> Phase9Channels.LEDGER_ONLY;
            default -> Phase9Channels.FULL;
        };
    }
    private int advanceEpoch(int requestedDelayTicks) {
        // Production publication uses five-tick epoch boundaries. A zero-delay event is
        // processed on the next tick; a positive delay waits for the first boundary at or
        // after the requested interval. Return the measured interval for evidence.
        int actualDelayTicks = requestedDelayTicks <= 0 ? 1
            : Math.max(5, ((requestedDelayTicks + 4) / 5) * 5);
        tick += actualDelayTicks;
        world.worldTime += actualDelayTicks;
        TensionTraceClock.setServerTick(tick);
        data.integrateAllSubstrateStates(world, candidates);
        return actualDelayTicks;
    }
    private static double[] ordinary(int hereX, int hereZ, int targetX, int targetZ, double hp) {
        double[] f = new double[18];
        double dx = (targetX - hereX) * 16.0, dz = (targetZ - hereZ) * 16.0;
        f[0]=1; f[1]=1; f[2]=Math.min(1.0, Math.hypot(dx,dz)/32.0);
        f[3]=Math.max(-1,Math.min(1,dx/32.0)); f[4]=Math.max(-1,Math.min(1,dz/32.0));
        f[5]=1; f[6]=1; f[8]=1; f[10]=1; f[11]=1; f[13]=1; f[14]=hp;
        f[15]=dx==0 && dz==0 ? 1 : (Math.abs(dx)>Math.abs(dz) ? Math.signum(dx) : Math.signum(dz));
        f[16]=1; f[17]=0;
        // Delegate to the shared semantics for verification; the formulas above are the
        // frozen headless reference and must remain byte-identical.
        int targetXChunk = targetX, targetZChunk = targetZ;
        // Note: direct target chunk coordinates are available only through the stage API,
        // so Phase10OrdinaryObservation is exercised by its own contract tests.
        return f;
    }
    private Phase10Observation observation(int stageId, UUID id, int x, int z,
                                           int[] target, double health) {
        double[] ordinary = ordinary(x,z,target[0],target[1],health);
        Phase10Observation o = Phase10ObservationAdapter.sample(data, x, z, x*16.0+8,
            z*16.0+8, tick, ordinary, id, channels(), stageId);
        if ("SPATIALLY_SCRAMBLED".equals(condition)) return spatial(o, scrambledMap());
        if ("SPATIAL_REVERSAL".equals(condition))
            return Phase10ExperimentCondition.remapSpatial(o,
                Phase10ExperimentCondition.SPATIAL_REVERSAL_MAP);
        return o;
    }
    private int[] scrambledMap() {
        int[] map={0,1,2,3,4};
        java.util.List<Integer> sides=new java.util.ArrayList<>(List.of(1,2,3,4));
        java.util.Collections.shuffle(sides,new java.util.Random(seed ^ 0x504841534531304cL));
        for(int i=1;i<5;i++)map[i]=sides.get(i-1);
        if(map[1]==1&&map[2]==2&&map[3]==3&&map[4]==4) {
            map[1]=2;map[2]=1;
        }
        return map;
    }
    private static Phase10Observation spatial(Phase10Observation o, int[] map) {
        double[] src=o.features(), dst=src.clone();
        // Apply the same spatial remapping to every preserved Phase 9 spatial slice:
        // base substrate blocks (18..47), presence bits (50..54), and UTD channels (55..84).
        // The two local-position values (48..49), ordinary features, and stage context stay fixed.
        for (int b=0;b<5;b++) for (int f=0;f<6;f++) {
            dst[18+map[b]*6+f]=src[18+b*6+f];
            dst[55+map[b]*6+f]=src[55+b*6+f];
        }
        for (int b=0;b<5;b++) dst[50+map[b]]=src[50+b];
        return new Phase10Observation(dst,o.publishedEpochId(),o.publishedTick(),o.sampledServerTick(),
            o.receiverId(),o.stageId(),o.channels(),o.observedContributionIds());
    }
    private long submit(UUID id, int x, int z) {
        SkeletonContributionPayload payload = new SkeletonContributionPayload(id,"minecraft:skeleton",
            ContributionKind.TARGET_INFORMATION,new ChunkPos(x,z),tick,tick+SkeletonContributionConfig.ttlTicks,
            0.9,null);
        lastContributionCreatedTick=payload.createdTick();lastContributionExpiryTick=payload.expiresAtTick();
        var result=SkeletonContributionService.submit(world,payload);
        return result.applied ? result.ledgerId : -1L;
    }
    public Map<String,Object> resetResult() {
        Map<String,Object> r=new LinkedHashMap<>();
        r.put("episode_id",episodeId); r.put("seed",seed); r.put("layout",layout); r.put("condition",condition);
        r.put("evaluator_bit_a",bitA); r.put("evaluator_bit_b",bitB);
        r.put("agent_a_uuid",idA.toString()); r.put("agent_b_uuid",idB.toString());
        r.put("stage_id",0); r.put("observation_schema",Phase10ObservationContract.SCHEMA_ID);
        r.put("observation_dimension",91); r.put("observation",currentObservation.features());
        r.put("published_epoch",currentObservation.publishedEpochId()); return r;
    }
    public Map<String,Object> stepStage(int action, int delay) {
        if (complete || stage<0 || stage>5) throw new IllegalStateException("episode is complete");
        if (action<0 || action>6) throw new IllegalArgumentException("action id out of range");
        int beforeX=(stage==0||stage==1||stage==5)?ax:bx;
        int beforeZ=(stage==0||stage==1||stage==5)?az:bz;
        UUID active=(stage==0||stage==1||stage==5)?idA:idB;
        double reward=0; boolean arrived=false, accepted=false; long contribution=-1;
        int destX=beforeX,destZ=beforeZ;
        if(stage==0||stage==4) {
            int[] branch=chosenBranch(stage,action); destX=branch[0]; destZ=branch[1];
            int bit=stage==0?bitA:bitB;
            int expectedAxis=stage==0?0:3;
            int expectedSign=bit==1?1:-1;
            arrived=action==(bit==1?SkeletonAction.APPROACH.id():SkeletonAction.RETREAT.id());
            if(stage==0) { ax=destX; az=destZ; branchAX=destX; branchAZ=destZ;
                aArrival=arrived; aOwnCorrect=arrived; }
            else { bx=destX; bz=destZ; branchBX=destX; branchBZ=destZ;
                bArrival=arrived; bOwnCorrect=arrived; }
            boolean move=action==SkeletonAction.APPROACH.id()||action==SkeletonAction.RETREAT.id();
            if(move && !"SUBSTRATE_DISABLED".equals(condition)) {
                contribution=submit(active,destX,destZ); accepted=contribution>=0L;
                if(stage==0) { aAccepted=accepted; contributionA=contribution; }
                else { bAccepted=accepted; contributionB=contribution; }
            }
            lastActualPublicationDelayTicks=-1;
            if(!"FROZEN_SUBSTRATE".equals(condition) && !"SUBSTRATE_DISABLED".equals(condition)) {
                lastActualPublicationDelayTicks=advanceEpoch("EXPIRY_DECAY".equals(condition)?24:delay);
            }
            final long publishedContributionId=contribution;
            if(stage==0) { publishA=data.getPublishedEpochId(); aPublished=accepted
                && data.getPublishedSkeletonContributions(new ChunkPos(destX,destZ)).stream()
                    .anyMatch(e -> e.ledgerId()==publishedContributionId); }
            else { publishB=data.getPublishedEpochId(); bPublished=accepted && publishB>publishA
                && data.getPublishedSkeletonContributions(new ChunkPos(destX,destZ)).stream()
                    .anyMatch(e -> e.ledgerId()==publishedContributionId); }
            reward=(arrived?1.0:0.0)+(move?0.2:0.0)+(accepted?0.2:0.0)
                +((stage==0?aPublished:bPublished)?0.2:0.0);
        } else if(stage==1||stage==3) {
            int x=stage==1?ax:bx, z=stage==1?az:bz;
            arrived=action==SkeletonAction.APPROACH.id();
            if(arrived) { if(stage==1){ax=baseX;az=baseZ;}else{bx=baseX;bz=baseZ;} }
            reward=arrived?0.75:0.0;
            if(stage==1)returnRewardA=reward; else {returnRewardB=reward;bReturn=arrived;}
        } else {
            int[] anchor=targetForStage(stage);
            int[] branch=chosenBranch(stage,action); destX=branch[0];destZ=branch[1];
            // Evaluator scores the branch destination against the sender's actual physical
            // branch. That private value is never placed in the receiver observation.
            if(stage==2) { arrived=destX==branchAX&&destZ==branchAZ; bx=destX;bz=destZ;bReceiveCorrect=arrived; }
            else { arrived=destX==branchBX&&destZ==branchBZ; ax=destX;az=destZ;aReceiveCorrect=arrived; }
            reward=arrived?1.25:0.0;
        }
        int finishedStage=stage;
        stage++;
        if(stage==6) complete=true;
        if(complete&&episodeSuccess()) reward+=1.0;
        if(!complete) {
            int agentX=(stage==0||stage==1||stage==5)?ax:bx;
            int agentZ=(stage==0||stage==1||stage==5)?az:bz;
            UUID receiver=(stage==0||stage==1||stage==5)?idA:idB;
            int[] tgt=targetForStage(stage);
            double hp=stage==0?(bitA==1?0.90:0.20):stage==4?(bitB==1?0.90:0.20):0.60;
            currentObservation=observation(stage,receiver,agentX,agentZ,tgt,hp);
        }
        Map<String,Object> out=new LinkedHashMap<>();
        out.put("episode_id",episodeId);out.put("stage_id",finishedStage);out.put("action",action);
        out.put("agent_uuid",active.toString());out.put("reward",reward);out.put("arrival",arrived);
        out.put("contribution_accepted",accepted);out.put("contribution_id",contribution);
        out.put("contributor_uuid",accepted?active.toString():null);
        out.put("origin_chunk",accepted?List.of(destX,destZ):null);
        out.put("contribution_category",accepted?ContributionKind.TARGET_INFORMATION.name():null);
        out.put("contribution_magnitude",accepted?0.9:null);
        out.put("contribution_created_tick",accepted?lastContributionCreatedTick:null);
        out.put("contribution_expiry_tick",accepted?lastContributionExpiryTick:null);
        // Stage was incremented above; use the completed stage ID when reporting its event.
        out.put("published_contribution_present",finishedStage==0?aPublished:finishedStage==4?bPublished:false);
        out.put("actual_publication_delay_ticks",accepted?lastActualPublicationDelayTicks:null);
        out.put("published_epoch",data.getPublishedEpochId());out.put("published_tick",data.getPublishedTick());
        out.put("a_to_b_receiver_arrived",bReceiveCorrect);out.put("b_to_a_receiver_arrived",aReceiveCorrect);
        out.put("a_to_b_correct",aToBCorrect());out.put("b_to_a_correct",bToACorrect());
        out.put("observation_epoch",currentObservation == null ? 0L : currentObservation.publishedEpochId());
        out.put("observed_contribution_ids",currentObservation == null ? List.of()
            : currentObservation.observedContributionIds());
        out.put("complete",complete);out.put("episode_success",episodeSuccess());
        if(!complete) { out.put("next_observation",currentObservation.features());
            out.put("next_stage_id",stage); }
        if(complete) { out.put("stage_outcomes",List.of(aOwnCorrect,aArrival,aAccepted,aPublished,
            bReceiveCorrect,bReturn,bOwnCorrect,bArrival,bAccepted,bPublished,aReceiveCorrect)); }
        return out;
    }
    private boolean episodeSuccess() {
        return complete&&aToBCorrect()&&bReturn&&bToACorrect();
    }
    private boolean aToBCorrect() {
        return aOwnCorrect&&aArrival&&aAccepted&&aPublished&&bReceiveCorrect;
    }
    private boolean bToACorrect() {
        return bOwnCorrect&&bArrival&&bAccepted&&bPublished&&aReceiveCorrect;
    }
    public boolean complete(){return complete;} public ChunkTensionData data(){return data;}
}
