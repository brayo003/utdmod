package com.utdmod.reference.region;

import com.utdmod.core.RegionManager;

import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/**
 * C1 headless evidence: the production {@link RegionManager#refresh} is genuinely resumable.
 *
 * <p>Runs the real production refresh against the constructor-bypassed oracle world (no Minecraft
 * server or client is started) over a single large connected region, using a deliberately tiny
 * per-refresh discovery budget. Proves:
 * <ol>
 *   <li>a first refresh with a small budget leaves the build <em>pending</em> and publishes
 *       <em>nothing</em> (OD-04: previous snapshot retained);</li>
 *   <li>the build completes over <em>multiple</em> refresh calls;</li>
 *   <li>the final published region is bit-for-bit equivalent to an unbounded single-shot refresh
 *       of the same frozen inputs (determinism preserved).</li>
 * </ol>
 *
 * <p>Exit code 0 = all checks passed, 1 = at least one check failed. Never launches Minecraft.
 */
public final class RegionBoundedDiscoveryEvidence {

    /** 48x48 = 2304 connected chunks in one component. */
    private static final int GRID = 48;
    /** Small budget so the walk spans many refresh calls. */
    private static final int BOUNDED_NODE_BUDGET = 50;
    private static final int BOUNDED_EDGE_BUDGET = 200;
    private static final int MAX_REFRESHES = 100_000;
    /** Effectively unbounded, used only for the single-shot reference run. */
    private static final int UNBOUNDED = Integer.MAX_VALUE / 4;

    private RegionBoundedDiscoveryEvidence() {}

    private record Outcome(boolean completed, boolean pendingObserved, int refreshes,
                           List<ReferenceRegionModel.RegionView> regions, String csv) {}

    public static void main(String[] args) throws Exception {
        Path root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();
        Path out = root.resolve("analysis/POST_G_COMPLETION_PROGRAMME/data");
        Files.createDirectories(out);

        Outcome bounded = runBounded();
        Outcome single = runSingleShot();

        boolean equivalent = equivalent(bounded.regions, single.regions);
        boolean resumable = bounded.completed && bounded.pendingObserved && bounded.refreshes > 1;
        boolean atomic = bounded.pendingObserved; // nothing published before the commit

        System.out.printf(java.util.Locale.ROOT,
            "BOUNDED-DISCOVERY: refreshes=%d pending_observed=%s bounded_regions=%d "
                + "single_shot_regions=%d equivalent=%s%n",
            bounded.refreshes, bounded.pendingObserved, bounded.regions.size(),
            single.regions.size(), equivalent);

        StringBuilder csv = new StringBuilder(
            "phase,refresh_index,pending,published_regions,published_chunks\n");
        csv.append(bounded.csv());
        csv.append("single_shot,0,false,").append(single.regions.size()).append(',')
            .append(totalChunks(single.regions)).append('\n');
        Files.writeString(out.resolve("region_bounded_discovery.csv"), csv.toString(),
            StandardCharsets.UTF_8);

        if (!resumable || !equivalent || !atomic) {
            System.err.println("BOUNDED-DISCOVERY FAILED: resumable=" + resumable
                + " equivalent=" + equivalent + " atomic=" + atomic);
            System.exit(1);
        }
        System.out.println("BOUNDED-DISCOVERY: PASS");
    }

    private static Outcome runBounded() throws Exception {
        RegionProductionOracle oracle = RegionProductionOracle.create();
        seedGrid(oracle);
        setBudget(BOUNDED_NODE_BUDGET, BOUNDED_EDGE_BUDGET);

        boolean pendingObserved = false;
        StringBuilder csv = new StringBuilder();
        long tick = 100;
        int refreshes = 0;
        try {
            while (refreshes < MAX_REFRESHES) {
                List<ReferenceRegionModel.RegionView> published = oracle.refresh(tick);
                refreshes++;
                boolean pending = RegionManager.isRegionBuildPending();
                if (pending && refreshes == 1 && published.isEmpty()) {
                    pendingObserved = true;
                }
                csv.append("bounded,").append(refreshes).append(',').append(pending).append(',')
                    .append(published.size()).append(',').append(totalChunks(published)).append('\n');
                if (!pending) {
                    // Committed this call; publication is now the final, atomic result.
                    return new Outcome(true, pendingObserved, refreshes, published, csv.toString());
                }
                // The job is still in flight. Inputs stay frozen in its snapshot, so the next
                // refresh simply resumes the same walk; only the publication tick moves.
                tick += 20;
            }
            return new Outcome(false, pendingObserved, refreshes,
                oracle.capture(), csv.toString());
        } finally {
            resetBudget();
        }
    }

    private static Outcome runSingleShot() throws Exception {
        RegionProductionOracle oracle = RegionProductionOracle.create();
        seedGrid(oracle);
        setBudget(UNBOUNDED, UNBOUNDED);
        try {
            List<ReferenceRegionModel.RegionView> published = oracle.refresh(1_000_000L);
            return new Outcome(true, false, 1, published, "");
        } finally {
            resetBudget();
        }
    }

    private static void seedGrid(RegionProductionOracle oracle) {
        Set<Long> loaded = new HashSet<>();
        for (int x = 0; x < GRID; x++) {
            for (int z = 0; z < GRID; z++) {
                oracle.seedCell(x, z, 1.0, 1.0, 1.0, 0.1, 0.5);
                loaded.add((((long) x) << 32) ^ (z & 0xffffffffL));
            }
        }
        oracle.setLoaded(loaded);
    }

    /** Field-level equivalence of two published region lists (order, membership and statistics). */
    private static boolean equivalent(List<ReferenceRegionModel.RegionView> a,
                                      List<ReferenceRegionModel.RegionView> b) {
        if (a.size() != b.size()) {
            return false;
        }
        for (int i = 0; i < a.size(); i++) {
            ReferenceRegionModel.RegionView x = a.get(i);
            ReferenceRegionModel.RegionView y = b.get(i);
            if (x.chunkCount != y.chunkCount
                || !x.chunks.equals(y.chunks)
                || Double.compare(x.meanTension, y.meanTension) != 0
                || Double.compare(x.maxTension, y.maxTension) != 0
                || !x.state.equals(y.state)) {
                return false;
            }
        }
        return true;
    }

    private static int totalChunks(List<ReferenceRegionModel.RegionView> regions) {
        int total = 0;
        for (ReferenceRegionModel.RegionView r : regions) {
            total += r.chunkCount;
        }
        return total;
    }

    private static void setBudget(int nodes, int edges) throws Exception {
        Method m = RegionManager.class.getDeclaredMethod(
            "setDiscoveryBudgetForTesting", int.class, int.class);
        m.setAccessible(true);
        m.invoke(null, nodes, edges);
    }

    private static void resetBudget() throws Exception {
        Method m = RegionManager.class.getDeclaredMethod("resetDiscoveryBudget");
        m.setAccessible(true);
        m.invoke(null);
    }
}
