package harness;

import com.utdmod.coupling.EndogenousSource;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SubstrateTransport;
import net.minecraft.util.math.ChunkPos;

import java.io.PrintWriter;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * Offline differential harness for the UTD substrate core.
 *
 * This replays the production integration path (ProductionEpochScheduler.computeNext + install)
 * with divisor = 1 (single full slice per epoch == the documented synchronous-equivalent path).
 * It is used ONLY to produce a reference trajectory so the Python port can be compared bit-for-bit.
 *
 * Usage: Harness &lt;scenario&gt; &lt;outCsv&gt;
 *   scenario: "mining" | "sparse"
 */
public final class Harness {

    private static int N = 3;       // grid NxN
    private static int EPOCHS = 200;

    public static void main(String[] args) throws Exception {
        String scenario = args.length > 0 ? args[0] : "mining";
        String outPath  = args.length > 1 ? args[1] : "java_traj.csv";
        if (args.length > 2) EPOCHS = Integer.parseInt(args[2]);
        if (args.length > 3) N = Integer.parseInt(args[3]);

        ParameterSet p = ParameterSet.runtime();

        Map<ChunkPos, SubstrateState> live = new HashMap<>();
        for (int x = 0; x < N; x++) {
            for (int z = 0; z < N; z++) {
                live.put(new ChunkPos(x, z), new SubstrateState());
            }
        }

        try (PrintWriter out = new PrintWriter(outPath)) {
            out.println("epoch,x,z,A,M,D,B,S,memTimer,stabTimer,burstEwma,aExp,fExp,extent");
            dump(out, live, 0);
            for (int e = 1; e <= EPOCHS; e++) {
                // ---- Frozen input capture (mirrors ProductionEpochScheduler) ----
                Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
                for (Map.Entry<ChunkPos, SubstrateState> en : live.entrySet()) {
                    snapshot.put(en.getKey(), en.getValue().snapshotCopy());
                }

                Map<ChunkPos, SubstrateState> staged = new HashMap<>();
                for (int x = 0; x < N; x++) {
                    for (int z = 0; z < N; z++) {
                        ChunkPos pos = new ChunkPos(x, z);
                        SubstrateState cur = snapshot.get(pos);

                        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, cur, snapshot);
                        double incoming = SubstrateTransport.computeIncoming(pos, cur, p, snapshot);
                        double absThroughput = SubstrateTransport.computeAbsoluteThroughput(pos, cur, p, snapshot);
                        double regionalB = RegionalBaseline.mooreNeighborhoodTarget(
                                pos, cur, snapshot::get, null, 0.0, p.baselineRegionRadius);

                        double external = impulseAt(scenario, e, x, z);
                        double extentBlocks = extentAt(scenario, e, x, z);

                        SubstrateState next = cur.integrateCopy(
                                external, incoming, absThroughput, regionalB,
                                0.0, stencil, p, EndogenousSource.NONE, null, extentBlocks);
                        staged.put(pos, next);
                    }
                }

                live = staged;
                dump(out, live, e);
            }
        }
        System.out.println("Wrote " + outPath + " (" + (EPOCHS + 1) + " epochs x " + (N * N) + " chunks)");
    }

    private static void dump(PrintWriter out, Map<ChunkPos, SubstrateState> live, int epoch) {
        for (int x = 0; x < N; x++) {
            for (int z = 0; z < N; z++) {
                SubstrateState s = live.get(new ChunkPos(x, z));
                out.printf(Locale.ROOT,
                        "%d,%d,%d,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g,%.17g%n",
                        epoch, x, z,
                        s.getActivation(), s.getMemory(), s.getFieldDepth(), s.getBaseline(),
                        s.getStructuralResistance(),
                        s.getMemoryTimerSeconds(), s.getStabilityTimerSeconds(), s.getBurstEwma(),
                        s.getActivationExposure(), s.getFlowExposure(), s.getExtent());
            }
        }
    }

    /** Deterministic perturbation schedule, mirrored exactly by the Python replica. */
    private static double impulseAt(String scenario, int epoch, int x, int z) {
        if (scenario.equals("mining")) {
            if (x == 1 && z == 1 && epoch >= 10 && epoch < 40) return 0.042;
            if (x == 2 && z == 1 && epoch >= 60 && epoch < 90) return 0.020;
            if (x == 1 && z == 1 && epoch == 120) return 0.500;
            return 0.0;
        }
        if (scenario.equals("sparse")) {
            if (x == 1 && z == 1 && epoch >= 10 && epoch < 70 && epoch % 5 == 0) return 0.042;
            if (x == 2 && z == 1 && epoch >= 60 && epoch < 120 && epoch % 5 == 2) return 0.020;
            return 0.0;
        }
        if (scenario.equals("stress")) {
            double frac = hashFrac(epoch * 131 + 7, x, z);
            if (frac < 0.35) return 0.0;
            double mag = Math.round(frac * 1000.0) / 1000.0;
            return mag * 0.042;
        }
        if (scenario.equals("stable")) {
            if (x == 1 && z == 1 && epoch >= 10 && epoch < EPOCHS - 5) return 0.030;
            return 0.0;
        }
        return 0.0;
    }

    /** Deterministic pseudo-random hash in [0,1), identical across Java and Python. */
    private static double hashFrac(int a, int x, int z) {
        double r = Math.sin((double) (a * 12.9898 + x * 78.233 + z * 37.719)) * 43758.5453;
        return r - Math.floor(r);
    }

    private static double extentAt(String scenario, int epoch, int x, int z) {
        if (scenario.equals("mining")) {
            if (x == 1 && z == 1 && epoch >= 10 && epoch < 40) return 1.0;
            return 0.0;
        }
        if (scenario.equals("sparse")) {
            if (x == 1 && z == 1 && epoch >= 10 && epoch < 70 && epoch % 5 == 0) return 1.0;
            return 0.0;
        }
        if (scenario.equals("stress")) {
            double frac = hashFrac(epoch * 197 + 3, x, z);
            return frac < 0.5 ? 1.0 : 0.0;
        }
        if (scenario.equals("stable")) {
            if (x == 1 && z == 1 && epoch >= 10 && epoch < EPOCHS - 5) return 1.0;
            return 0.0;
        }
        return 0.0;
    }
}
