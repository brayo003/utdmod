package com.utdmod.reference.environment;

import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.SuccessionProcess;
import com.utdmod.ecology.SuccessionState;
import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitializer;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtIo;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.lang.management.ManagementFactory;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * Headless AWE-2.5 ecological succession validation and performance evidence generator.
 *
 * <p>Drives the production {@link SuccessionProcess} layered on the completed
 * {@link EnvironmentalProcess}. No Minecraft runtime is started. Writes experiment, trajectory,
 * audit, parameter and performance artifacts under {@code analysis/AWE25_VALIDATION/} and exits
 * non-zero if a required check fails.
 *
 * <p>Experiments S1-S10 and audits A-F correspond one-to-one with the AWE-2.5 execution directive.
 * All checks call production code; no second model is implemented here.
 */
public final class Awe25Evidence {
    private Awe25Evidence() {}

    private static final List<String> CHECKS = new ArrayList<>();
    private static boolean ok = true;

    private static final EnvironmentContext DESERT =
        EnvironmentContext.of(0.95, 0.05, 0.35, 0.25, 0.02);
    private static final EnvironmentContext MOUNTAIN =
        EnvironmentContext.of(0.30, 0.45, 0.98, 0.18, 0.10);
    private static final EnvironmentContext POLAR =
        EnvironmentContext.of(0.05, 0.60, 0.40, 0.45, 0.30);
    /** Temperature and moisture are zero and the substrate is bare stone, so envSuit is zero. */
    private static final EnvironmentContext HOSTILE_ZERO =
        EnvironmentContext.of(0.0, 0.0, 1.0, 0.0, 0.0);

    public static void main(String[] args) {
        try {
            run(Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize());
        } catch (Exception e) {
            System.err.println("AWE25 EVIDENCE FAILED: " + e);
            e.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(Path repoRoot) throws Exception {
        Path out = repoRoot.resolve("analysis/AWE25_VALIDATION");
        Files.createDirectories(out);

        List<String> experimentRows = new ArrayList<>();
        experimentRows.add("experiment,metric,value,note");
        List<String> trajectoryRows = new ArrayList<>();
        trajectoryRows.add("experiment,step,seconds,context,pioneer,grass,shrub,tree,nutrients,litter,complexity,cover,soil");
        List<String> auditRows = new ArrayList<>();
        auditRows.add("audit,metric,value,note");
        List<String> scenarioRows = new ArrayList<>();
        scenarioRows.add("scenario,temperature,moisture,elevation,substrate,water");

        scenarioRows.add(row("fertile", EnvironmentContext.fertile()));
        scenarioRows.add(row("temperate", EnvironmentContext.temperate()));
        scenarioRows.add(row("barren", EnvironmentContext.barren()));
        scenarioRows.add(row("desert", DESERT));
        scenarioRows.add(row("mountain", MOUNTAIN));
        scenarioRows.add(row("polar", POLAR));
        scenarioRows.add(row("hostile_zero", HOSTILE_ZERO));

        s1(experimentRows, trajectoryRows);
        s2(experimentRows, trajectoryRows);
        s3(experimentRows, trajectoryRows);
        s4(experimentRows, trajectoryRows);
        s5(experimentRows, trajectoryRows);
        s6(experimentRows);
        s7(experimentRows, trajectoryRows);
        s8(experimentRows, trajectoryRows);
        s9(experimentRows);
        s10(experimentRows);

        auditA(auditRows);
        auditB(auditRows, trajectoryRows);
        auditC(auditRows);
        auditD(auditRows);
        auditE(auditRows);
        auditF(auditRows);

        Path experiments = out.resolve("experiments.csv");
        Files.write(experiments, experimentRows, StandardCharsets.UTF_8);
        Path trajectories = out.resolve("trajectories.csv");
        Files.write(trajectories, trajectoryRows, StandardCharsets.UTF_8);
        Path audits = out.resolve("audits.csv");
        Files.write(audits, auditRows, StandardCharsets.UTF_8);
        Path scenarios = out.resolve("scenarios.csv");
        Files.write(scenarios, scenarioRows, StandardCharsets.UTF_8);
        Path parameters = out.resolve("parameters.csv");
        Files.write(parameters, parameterRows(), StandardCharsets.UTF_8);

        performance(out);

        String experimentDigest = digestFile(experiments);
        String trajectoryDigest = digestFile(trajectories);
        String auditDigest = digestFile(audits);
        String scenarioDigest = digestFile(scenarios);
        String parameterDigest = digestFile(parameters);
        Files.write(out.resolve("experiments.sha256"),
            List.of(experimentDigest + "  experiments.csv"), StandardCharsets.UTF_8);
        Files.write(out.resolve("trajectories.sha256"),
            List.of(trajectoryDigest + "  trajectories.csv"), StandardCharsets.UTF_8);
        Files.write(out.resolve("audits.sha256"),
            List.of(auditDigest + "  audits.csv"), StandardCharsets.UTF_8);
        Files.write(out.resolve("scenarios.sha256"),
            List.of(scenarioDigest + "  scenarios.csv"), StandardCharsets.UTF_8);
        Files.write(out.resolve("parameters.sha256"),
            List.of(parameterDigest + "  parameters.csv"), StandardCharsets.UTF_8);

        StringBuilder summary = new StringBuilder();
        summary.append("AWE-2.5 PRIMARY AND SECONDARY ECOLOGICAL SUCCESSION VALIDATION\n");
        summary.append("experiments.csv rows=").append(experimentRows.size() - 1).append('\n');
        summary.append("trajectories.csv rows=").append(trajectoryRows.size() - 1).append('\n');
        summary.append("audits.csv rows=").append(auditRows.size() - 1).append('\n');
        summary.append("parameters.csv rows=").append(parameterRows().size() - 1).append('\n');
        summary.append("experiments.digest=").append(experimentDigest).append('\n');
        summary.append("trajectories.digest=").append(trajectoryDigest).append('\n');
        summary.append("audits.digest=").append(auditDigest).append('\n');
        summary.append("scenarios.digest=").append(scenarioDigest).append('\n');
        summary.append("parameters.digest=").append(parameterDigest).append('\n');
        summary.append("result=").append(ok ? "PASS" : "FAIL").append("\n\n");
        for (String line : CHECKS) {
            summary.append(line).append('\n');
        }
        Files.write(out.resolve("SUMMARY.txt"),
            summary.toString().getBytes(StandardCharsets.UTF_8));
        System.out.print(summary);
        if (!ok) {
            System.exit(1);
        }
    }

    // ---------------------------------------------------------------------------------------------
    // S1 - primary establishment.
    // ---------------------------------------------------------------------------------------------

    private static void s1(List<String> rows, List<String> traj) {
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState suc = new SuccessionState();
        double pioneerAt60 = 0.0;
        double coverAt60 = 0.0;
        for (int i = 1; i <= 600; i++) {
            EnvironmentalProcess.step(env, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(env, EnvironmentContext.fertile(), suc, 0.0, 1.0);
            if (i == 60) {
                pioneerAt60 = env.pioneer();
                coverAt60 = env.totalCover();
            }
            if (i % 60 == 0) {
                trajectory(traj, "S1", i, i, "fertile", env, suc);
            }
        }
        boolean pass = env.totalCover() > 0.30 && pioneerAt60 > 0.01 && env.isValid();
        record(rows, "S1", "cover_start", 0.0, "initially undeveloped");
        record(rows, "S1", "pioneer_at_60s", pioneerAt60, "colonisation without player input");
        record(rows, "S1", "cover_at_60s", coverAt60, "");
        record(rows, "S1", "cover_at_600s", env.totalCover(), "");
        record(rows, "S1", "soil_at_600s", suc.soilMaturity(), "");
        check("S1 primary establishment from zero cover", pass,
            "pioneer60=" + pioneerAt60 + " cover600=" + env.totalCover());
    }

    // ---------------------------------------------------------------------------------------------
    // S2 - primary succession development.
    // ---------------------------------------------------------------------------------------------

    private static void s2(List<String> rows, List<String> traj) {
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState suc = new SuccessionState();
        Tally tally = new Tally();
        double litterMax = 0.0;
        double complexityMax = 0.0;
        for (int i = 1; i <= 2000; i++) {
            tally.add(EnvironmentalProcess.step(env, EnvironmentContext.fertile(), 1.0));
            tally.add(SuccessionProcess.step(env, EnvironmentContext.fertile(), suc, 0.0, 1.0));
            litterMax = Math.max(litterMax, env.litter());
            complexityMax = Math.max(complexityMax, env.habitatComplexity());
            if (i % 200 == 0) {
                trajectory(traj, "S2", i, i, "fertile", env, suc);
            }
        }
        boolean pass = env.litter() > 0.05 && suc.soilMaturity() > 0.5
            && env.habitatComplexity() > 0.10 && tally.decomposed > 0.0
            && tally.recycled > 0.0 && tally.establishment > 0.0;
        record(rows, "S2", "litter_final", env.litter(), "");
        record(rows, "S2", "litter_max", litterMax, "");
        record(rows, "S2", "soil_final", suc.soilMaturity(), "organic-driven soil development");
        record(rows, "S2", "complexity_final", env.habitatComplexity(), "");
        record(rows, "S2", "complexity_max", complexityMax, "");
        record(rows, "S2", "decomposed_total", tally.decomposed, "");
        record(rows, "S2", "recycled_total", tally.recycled, "");
        record(rows, "S2", "establishment_total", tally.establishment, "");
        check("S2 organic matter, nutrients and structure develop", pass,
            "L=" + env.litter() + " S=" + suc.soilMaturity()
                + " C=" + env.habitatComplexity());
    }

    // ---------------------------------------------------------------------------------------------
    // S3 - secondary succession.
    // ---------------------------------------------------------------------------------------------

    private static void s3(List<String> rows, List<String> traj) {
        EnvironmentalState developed = state(0.05, 0.35, 0.12, 0.08, 0.35, 0.40);
        SuccessionState legacy = new SuccessionState();
        legacy.setSoilMaturity(0.80);
        double removed = SuccessionProcess.applyDisturbance(developed, legacy, 1.0);
        double soilAfter = legacy.soilMaturity();

        EnvironmentalState fresh = state(developed.pioneer(), developed.grass(),
            developed.shrub(), developed.tree(), developed.nutrients(), 0.0);
        SuccessionState freshState = new SuccessionState();

        int legacyTime = timeToCover(developed, EnvironmentContext.fertile(), legacy, 0.80, 900, "S3-legacy", traj);
        int freshTime = timeToCover(fresh, EnvironmentContext.fertile(), freshState, 0.80, 900, "S3-fresh", traj);
        double ratio = legacyTime > 0 && freshTime > 0 ? (double) legacyTime / freshTime : 0.0;

        boolean pass = removed > 0.0 && soilAfter > 0.0 && soilAfter < 0.80
            && legacyTime > 0 && freshTime > 0 && ratio <= 0.85;
        record(rows, "S3", "disturbance_removed", removed, "cover moved 1:1 into litter");
        record(rows, "S3", "soil_before", 0.80, "");
        record(rows, "S3", "soil_after", soilAfter, "retains most legacy");
        record(rows, "S3", "litter_after", developed.litter(), "");
        record(rows, "S3", "legacy_recovery_seconds", legacyTime, "to cover 0.80");
        record(rows, "S3", "fresh_recovery_seconds", freshTime, "matched cover no legacy");
        record(rows, "S3", "legacy_speed_ratio", ratio, "");
        check("S3 disturbed legacy recovers distinctly from primary", pass,
            "legacy=" + legacyTime + "s fresh=" + freshTime + "s ratio=" + ratio);
    }

    // ---------------------------------------------------------------------------------------------
    // S4 - environmental differentiation.
    // ---------------------------------------------------------------------------------------------

    private static void s4(List<String> rows, List<String> traj) {
        String[] names = {"fertile", "temperate", "barren", "desert", "mountain", "polar"};
        EnvironmentContext[] contexts = {
            EnvironmentContext.fertile(), EnvironmentContext.temperate(),
            EnvironmentContext.barren(), DESERT, MOUNTAIN, POLAR
        };
        double[][] finals = new double[names.length][];
        double[] soil = new double[names.length];
        for (int k = 0; k < names.length; k++) {
            EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
            SuccessionState suc = new SuccessionState();
            for (int i = 1; i <= 2000; i++) {
                EnvironmentalProcess.step(env, contexts[k], 1.0);
                SuccessionProcess.step(env, contexts[k], suc, 0.0, 1.0);
                if (i % 400 == 0) {
                    trajectory(traj, "S4-" + names[k], i, i, names[k], env, suc);
                }
            }
            finals[k] = env.toArray();
            soil[k] = suc.soilMaturity();
            record(rows, "S4-" + names[k], "cover_final", env.totalCover(), "");
            record(rows, "S4-" + names[k], "tree_final", env.tree(), "");
            record(rows, "S4-" + names[k], "grass_final", env.grass(), "");
            record(rows, "S4-" + names[k], "soil_final", suc.soilMaturity(), "");
            record(rows, "S4-" + names[k], "complexity_final", env.habitatComplexity(), "");
        }
        double maxPair = 0.0;
        for (int a = 0; a < finals.length; a++) {
            for (int b = a + 1; b < finals.length; b++) {
                double d = l1(finals[a], finals[b]);
                maxPair = Math.max(maxPair, d);
            }
        }
        boolean pass = finals[0][3] > 0.50       // fertile tree
            && finals[1][1] > 0.50               // temperate grass
            && finals[3][0] + finals[3][1] + finals[3][2] + finals[3][3] < 0.05
            && maxPair > 0.50;
        record(rows, "S4", "max_pairwise_composition_l1", maxPair, "");
        check("S4 contexts produce differentiated trajectories", pass,
            "fertileV=" + finals[0][3] + " temperateG=" + finals[1][1]
                + " desertCover=" + (finals[3][0] + finals[3][1] + finals[3][2] + finals[3][3])
                + " maxL1=" + maxPair);
    }

    // ---------------------------------------------------------------------------------------------
    // S5 - competition and replacement.
    // ---------------------------------------------------------------------------------------------

    private static void s5(List<String> rows, List<String> traj) {
        EnvironmentalState fertile = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState sf = new SuccessionState();
        EnvironmentalState temperate = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState st = new SuccessionState();
        for (int i = 1; i <= 2000; i++) {
            EnvironmentalProcess.step(fertile, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(fertile, EnvironmentContext.fertile(), sf, 0.0, 1.0);
            EnvironmentalProcess.step(temperate, EnvironmentContext.temperate(), 1.0);
            SuccessionProcess.step(temperate, EnvironmentContext.temperate(), st, 0.0, 1.0);
            if (i % 400 == 0) {
                trajectory(traj, "S5-fertile", i, i, "fertile", fertile, sf);
                trajectory(traj, "S5-temperate", i, i, "temperate", temperate, st);
            }
        }

        // Pure replacement at full occupancy on a hostile site: cover already exceeds local
        // capacity, so headroom is exactly zero and only transfers can occur.
        EnvironmentalState full = state(0.30, 0.35, 0.25, 0.10, 0.80, 0.00);
        SuccessionState fullSoil = new SuccessionState();
        fullSoil.setSoilMaturity(0.80);
        double coverBefore = full.totalCover();
        SuccessionProcess.Report report =
            SuccessionProcess.step(full, EnvironmentContext.barren(), fullSoil, 0.0, 0.5);
        double coverAfter = full.totalCover();

        boolean pass = fertile.tree() > 0.50 && fertile.tree() > fertile.grass()
            && temperate.grass() > 0.50 && temperate.grass() > temperate.tree()
            && Math.abs(coverBefore - coverAfter) < 1e-9
            && report.establishment() == 0.0 && report.replacement() > 0.0;
        record(rows, "S5", "fertile_tree_final", fertile.tree(), "");
        record(rows, "S5", "fertile_grass_final", fertile.grass(), "");
        record(rows, "S5", "temperate_grass_final", temperate.grass(), "");
        record(rows, "S5", "temperate_tree_final", temperate.tree(), "");
        record(rows, "S5", "replacement_cover_before", coverBefore, "");
        record(rows, "S5", "replacement_cover_after", coverAfter, "");
        record(rows, "S5", "replacement_transfer", report.replacement(), "cover units");
        record(rows, "S5", "replacement_establishment", report.establishment(), "");
        check("S5 competition is condition dependent and replacement conserves cover", pass,
            "fertileV=" + fertile.tree() + " temperateG=" + temperate.grass()
                + " transfer=" + report.replacement());
    }

    // ---------------------------------------------------------------------------------------------
    // S6 - resource limitation.
    // ---------------------------------------------------------------------------------------------

    private static void s6(List<String> rows) {
        EnvironmentalState rich = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState richSoil = new SuccessionState();
        Tally richTally = new Tally();
        for (int i = 0; i < 300; i++) {
            richTally.add(EnvironmentalProcess.step(rich, EnvironmentContext.fertile(), 1.0));
            richTally.add(SuccessionProcess.step(rich, EnvironmentContext.fertile(), richSoil, 0.0, 1.0));
        }

        EnvironmentalState poor = state(0, 0, 0, 0, 0.02, 0.0);
        SuccessionState poorSoil = new SuccessionState();
        for (int i = 0; i < 300; i++) {
            EnvironmentalProcess.step(poor, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(poor, EnvironmentContext.fertile(), poorSoil, 0.0, 1.0);
        }

        EnvironmentalState none = state(0, 0, 0, 0, 0.0, 0.0);
        SuccessionState noneSoil = new SuccessionState();
        for (int i = 0; i < 300; i++) {
            EnvironmentalProcess.step(none, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(none, EnvironmentContext.fertile(), noneSoil, 0.0, 1.0);
        }

        // Recycling: run the rich site for longer and verify decomposition returns nutrients.
        Tally recycleTally = new Tally();
        for (int i = 0; i < 1000; i++) {
            recycleTally.add(EnvironmentalProcess.step(rich, EnvironmentContext.fertile(), 1.0));
            recycleTally.add(SuccessionProcess.step(rich, EnvironmentContext.fertile(), richSoil, 0.0, 1.0));
        }

        boolean pass = rich.totalCover() > poor.totalCover() * 3.0
            && none.totalCover() == 0.0 && richTally.establishmentCost > 0.0
            && recycleTally.recycled > 0.0 && rich.nutrients() >= 0.0;
        record(rows, "S6", "cover_rich_300s", rich.totalCover(), "N=0.50");
        record(rows, "S6", "cover_poor_300s", poor.totalCover(), "N=0.02");
        record(rows, "S6", "cover_zero_nutrients_300s", none.totalCover(), "N=0.00");
        record(rows, "S6", "establishment_cost_rich", richTally.establishmentCost, "");
        record(rows, "S6", "recycled_total_1000s", recycleTally.recycled, "");
        record(rows, "S6", "nutrients_late", rich.nutrients(), "");
        check("S6 establishment responds to nutrient scarcity and recycling", pass,
            "rich=" + rich.totalCover() + " poor=" + poor.totalCover()
                + " zero=" + none.totalCover());
    }

    // ---------------------------------------------------------------------------------------------
    // S7 - disturbance response.
    // ---------------------------------------------------------------------------------------------

    private static void s7(List<String> rows, List<String> traj) {
        double[] energies = {0.10, 0.35, 0.70, 1.00, 2.00};
        double[] removed = new double[energies.length];
        double[] soil = new double[energies.length];
        double[] litter = new double[energies.length];
        int[] recovery = new int[energies.length];
        for (int k = 0; k < energies.length; k++) {
            EnvironmentalState env = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.30);
            SuccessionState suc = new SuccessionState();
            suc.setSoilMaturity(0.70);
            removed[k] = SuccessionProcess.applyDisturbance(env, suc, energies[k]);
            soil[k] = suc.soilMaturity();
            litter[k] = env.litter();
            recovery[k] = timeToCover(env, EnvironmentContext.fertile(), suc, 0.80, 1200,
                "S7-e" + (k + 1), traj);
            record(rows, "S7-e" + (k + 1), "energy", energies[k], "");
            record(rows, "S7-e" + (k + 1), "removed", removed[k], "");
            record(rows, "S7-e" + (k + 1), "soil_after", soil[k], "");
            record(rows, "S7-e" + (k + 1), "litter_after", litter[k], "");
            record(rows, "S7-e" + (k + 1), "recovery_seconds", recovery[k], "");
        }

        boolean monotonicRemoved = strictlyIncreasing(removed);
        boolean monotonicSoil = strictlyDecreasing(soil);
        boolean recoveryNonDecreasing = true;
        for (int k = 1; k < recovery.length; k++) {
            if (recovery[k] > 0 && recovery[k - 1] > 0 && recovery[k] < recovery[k - 1]) {
                recoveryNonDecreasing = false;
            }
        }

        // Retained versus reduced litter at the same cover, nutrients and soil.
        // A site that keeps more dead organic matter has a higher effective legacy and recovers
        // sooner; a site with little litter must rebuild more from scratch.
        EnvironmentalState highLitter = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.60);
        SuccessionState highLitterSoil = new SuccessionState();
        highLitterSoil.setSoilMaturity(0.20);
        SuccessionProcess.applyDisturbance(highLitter, highLitterSoil, 0.5);
        double highLitterAfter = highLitter.litter();
        int highLitterRecovery = timeToCover(highLitter, EnvironmentContext.fertile(),
            highLitterSoil, 0.80, 1200, "S7-highlitter", traj);

        EnvironmentalState lowLitter = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.05);
        SuccessionState lowLitterSoil = new SuccessionState();
        lowLitterSoil.setSoilMaturity(0.20);
        SuccessionProcess.applyDisturbance(lowLitter, lowLitterSoil, 0.5);
        double lowLitterAfter = lowLitter.litter();
        int lowLitterRecovery = timeToCover(lowLitter, EnvironmentContext.fertile(),
            lowLitterSoil, 0.80, 1200, "S7-lowlitter", traj);

        boolean litterDistinction = highLitterAfter > lowLitterAfter
            && highLitterRecovery > 0 && lowLitterRecovery > 0
            && highLitterRecovery < lowLitterRecovery;

        // Nutrient limitation lengthens or prevents recovery at the same severity.
        EnvironmentalState limited = state(0.05, 0.40, 0.15, 0.20, 0.02, 0.30);
        SuccessionState limitedSoil = new SuccessionState();
        limitedSoil.setSoilMaturity(0.70);
        SuccessionProcess.applyDisturbance(limited, limitedSoil, 1.0);
        int limitedRecovery = timeToCover(limited, EnvironmentContext.fertile(), limitedSoil,
            0.80, 1200, "S7-limited", traj);

        // Hostile context suppresses recovery after the same severe disturbance.
        EnvironmentalState hostile = state(0.05, 0.40, 0.15, 0.20, 0.35, 0.30);
        SuccessionState hostileSoil = new SuccessionState();
        hostileSoil.setSoilMaturity(0.70);
        SuccessionProcess.applyDisturbance(hostile, hostileSoil, 1.0);
        for (int i = 0; i < 600; i++) {
            EnvironmentalProcess.step(hostile, DESERT, 1.0);
            SuccessionProcess.step(hostile, DESERT, hostileSoil, 0.0, 1.0);
        }
        boolean limitedSlower = limitedRecovery < 0 || limitedRecovery > recovery[3];
        boolean hostileSuppressed = hostile.totalCover() < 0.10;

        boolean pass = monotonicRemoved && monotonicSoil && recoveryNonDecreasing
            && litterDistinction && limitedSlower && hostileSuppressed;
        record(rows, "S7", "litter_high_after", highLitterAfter, "retained litter case D=0.5");
        record(rows, "S7", "litter_low_after", lowLitterAfter, "reduced litter case D=0.5");
        record(rows, "S7", "recovery_high_litter_seconds", highLitterRecovery, "");
        record(rows, "S7", "recovery_low_litter_seconds", lowLitterRecovery, "");
        record(rows, "S7", "limited_recovery_seconds", limitedRecovery, "N=0.02 severity 1.0");
        record(rows, "S7", "hostile_cover_600s", hostile.totalCover(), "desert after severity 1.0");
        record(rows, "S7", "severity_removed_monotonic", monotonicRemoved ? 1 : 0, "");
        record(rows, "S7", "severity_soil_monotonic", monotonicSoil ? 1 : 0, "");
        check("S7 recovery depends on severity, resources and context", pass,
            "removedMonotonic=" + monotonicRemoved + " soilMonotonic=" + monotonicSoil
                + " litterHigh=" + highLitterAfter + " litterLow=" + lowLitterAfter
                + " recoverHigh=" + highLitterRecovery + " recoverLow=" + lowLitterRecovery
                + " limited=" + limitedRecovery + " hostileCover=" + hostile.totalCover());
    }

    // ---------------------------------------------------------------------------------------------
    // S8 - long term stability.
    // ---------------------------------------------------------------------------------------------

    private static void s8(List<String> rows, List<String> traj) {
        EnvironmentalState env = state(0, 0, 0, 0, 0.50, 0.0);
        SuccessionState suc = new SuccessionState();
        double minCover = 1.0;
        double maxCover = 0.0;
        double minSoil = 1.0;
        double maxSoil = 0.0;
        double[] previous = null;
        double[] previousSoil = null;
        double tailCoverDelta = 0.0;
        double tailSoilDelta = 0.0;
        for (int i = 1; i <= 20000; i++) {
            EnvironmentalProcess.step(env, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(env, EnvironmentContext.fertile(), suc, 0.0, 1.0);
            minCover = Math.min(minCover, env.totalCover());
            maxCover = Math.max(maxCover, env.totalCover());
            minSoil = Math.min(minSoil, suc.soilMaturity());
            maxSoil = Math.max(maxSoil, suc.soilMaturity());
            if (i > 19000) {
                double[] now = env.toArray();
                if (previous != null) {
                    for (int k = 0; k < now.length; k++) {
                        tailCoverDelta = Math.max(tailCoverDelta, Math.abs(now[k] - previous[k]));
                    }
                    tailSoilDelta = Math.max(tailSoilDelta,
                        Math.abs(suc.soilMaturity() - previousSoil[0]));
                }
                previous = now;
                previousSoil = new double[] {suc.soilMaturity()};
            }
            if (i % 2000 == 0) {
                trajectory(traj, "S8", i, i, "fertile", env, suc);
            }
        }

        EnvironmentalState barren = state(0, 0, 0, 0, 0.20, 0.0);
        SuccessionState barrenSoil = new SuccessionState();
        for (int i = 1; i <= 20000; i++) {
            EnvironmentalProcess.step(barren, EnvironmentContext.barren(), 1.0);
            SuccessionProcess.step(barren, EnvironmentContext.barren(), barrenSoil, 0.0, 1.0);
        }

        boolean pass = env.isValid() && barren.isValid()
            && maxCover <= 1.0 + 1e-9 && maxSoil <= 1.0 + 1e-9
            && minCover >= 0.0 && minSoil >= 0.0
            && tailCoverDelta < 0.02 && tailSoilDelta < 0.01
            && barren.totalCover() < 0.20;
        record(rows, "S8", "min_cover", minCover, "20000 s");
        record(rows, "S8", "max_cover", maxCover, "");
        record(rows, "S8", "min_soil", minSoil, "");
        record(rows, "S8", "max_soil", maxSoil, "");
        record(rows, "S8", "tail_max_state_delta", tailCoverDelta, "last 1000 s");
        record(rows, "S8", "tail_soil_delta", tailSoilDelta, "last 1000 s");
        record(rows, "S8", "barren_cover_final", barren.totalCover(), "");
        record(rows, "S8", "barren_soil_final", barrenSoil.soilMaturity(), "");
        check("S8 long-term succession remains bounded without artificial oscillation", pass,
            "tailDelta=" + tailCoverDelta + " soilDelta=" + tailSoilDelta
                + " barrenCover=" + barren.totalCover());
    }

    // ---------------------------------------------------------------------------------------------
    // S9 - determinism and order independence.
    // ---------------------------------------------------------------------------------------------

    private static void s9(List<String> rows) {
        EnvironmentalState a = state(0.05, 0.10, 0.02, 0.01, 0.40, 0.10);
        EnvironmentalState b = state(0.05, 0.10, 0.02, 0.01, 0.40, 0.10);
        SuccessionState sa = new SuccessionState();
        SuccessionState sb = new SuccessionState();
        sa.setSoilMaturity(0.30);
        sb.setSoilMaturity(0.30);
        for (int i = 0; i < 2000; i++) {
            EnvironmentalProcess.step(a, EnvironmentContext.temperate(), 0.5);
            SuccessionProcess.step(a, EnvironmentContext.temperate(), sa, 0.0, 0.5);
            EnvironmentalProcess.step(b, EnvironmentContext.temperate(), 0.5);
            SuccessionProcess.step(b, EnvironmentContext.temperate(), sb, 0.0, 0.5);
        }
        double identicalDelta = maxAbsDiff(a.toArray(), b.toArray());
        identicalDelta = Math.max(identicalDelta, Math.abs(sa.soilMaturity() - sb.soilMaturity()));

        int count = 32;
        EnvironmentalState[] forward = new EnvironmentalState[count];
        EnvironmentalState[] reverse = new EnvironmentalState[count];
        SuccessionState[] forwardSoil = new SuccessionState[count];
        SuccessionState[] reverseSoil = new SuccessionState[count];
        for (int i = 0; i < count; i++) {
            forward[i] = variedState(i);
            reverse[i] = variedState(i);
            forwardSoil[i] = new SuccessionState();
            reverseSoil[i] = new SuccessionState();
            forwardSoil[i].setSoilMaturity((i % 7) * 0.10);
            reverseSoil[i].setSoilMaturity((i % 7) * 0.10);
        }
        for (int step = 0; step < 500; step++) {
            for (int i = 0; i < count; i++) {
                EnvironmentalProcess.step(forward[i], contextFor(i), 0.5);
                SuccessionProcess.step(forward[i], contextFor(i), forwardSoil[i], 0.0, 0.5);
            }
            for (int i = count - 1; i >= 0; i--) {
                EnvironmentalProcess.step(reverse[i], contextFor(i), 0.5);
                SuccessionProcess.step(reverse[i], contextFor(i), reverseSoil[i], 0.0, 0.5);
            }
        }
        double orderDelta = 0.0;
        for (int i = 0; i < count; i++) {
            orderDelta = Math.max(orderDelta, maxAbsDiff(forward[i].toArray(), reverse[i].toArray()));
            orderDelta = Math.max(orderDelta,
                Math.abs(forwardSoil[i].soilMaturity() - reverseSoil[i].soilMaturity()));
        }

        boolean pass = identicalDelta == 0.0 && orderDelta == 0.0;
        record(rows, "S9", "identical_inputs_max_delta", identicalDelta, "bit-exact expected");
        record(rows, "S9", "order_independence_max_delta", orderDelta, "forward versus reverse");
        check("S9 determinism and processing-order independence", pass,
            "identical=" + identicalDelta + " order=" + orderDelta);
    }

    // ---------------------------------------------------------------------------------------------
    // S10 - persistence and integration.
    // ---------------------------------------------------------------------------------------------

    private static void s10(List<String> rows) throws Exception {
        LocalEcologyState local = new LocalEcologyState();
        local.environment().setValues(0.05, 0.10, 0.02, 0.01, 0.40, 0.10, 0.0);
        for (int i = 0; i < 600; i++) {
            EnvironmentalProcess.step(local.environment(), EnvironmentContext.fertile(), 0.5);
            SuccessionProcess.step(local.environment(), EnvironmentContext.fertile(),
                local.succession(), 0.0, 0.5);
        }
        local.setLastUpdateTick(321L);
        local.setEnvironmentLastStepTick(318L);

        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        NbtIo.write(local.toNbt(), new DataOutputStream(buffer));
        NbtCompound decoded = NbtIo.readCompound(
            new DataInputStream(new ByteArrayInputStream(buffer.toByteArray())));
        LocalEcologyState restored = LocalEcologyState.fromNbt(decoded);

        double roundTripDelta = maxAbsDiff(local.environment().toArray(),
            restored.environment().toArray());
        roundTripDelta = Math.max(roundTripDelta, Math.abs(local.succession().soilMaturity()
            - restored.succession().soilMaturity()));

        for (int i = 0; i < 100; i++) {
            EnvironmentalProcess.step(local.environment(), EnvironmentContext.fertile(), 0.5);
            SuccessionProcess.step(local.environment(), EnvironmentContext.fertile(),
                local.succession(), 0.0, 0.5);
            EnvironmentalProcess.step(restored.environment(), EnvironmentContext.fertile(), 0.5);
            SuccessionProcess.step(restored.environment(), EnvironmentContext.fertile(),
                restored.succession(), 0.0, 0.5);
        }
        double resumeDelta = maxAbsDiff(local.environment().toArray(),
            restored.environment().toArray());
        resumeDelta = Math.max(resumeDelta,
            Math.abs(local.succession().soilMaturity() - restored.succession().soilMaturity()));

        // Legacy migration: an AWE-2-era succession compound has no "soil" key.
        SuccessionState legacy = new SuccessionState();
        legacy.setSoilMaturity(0.91);
        legacy.setDegradationProgress(1.5);
        NbtCompound legacyNbt = legacy.toNbt();
        legacyNbt.remove("soil");
        SuccessionState migrated = SuccessionState.fromNbt(legacyNbt);
        boolean migratedOk = migrated.soilMaturity() == 0.0
            && Math.abs(migrated.degradationProgress() - 1.5) < 1e-12;

        LocalEcologyState empty = LocalEcologyState.fromNbt(new NbtCompound());
        boolean emptyOk = empty.succession().soilMaturity() == 0.0
            && !empty.environment().isInitialized();

        boolean pass = roundTripDelta == 0.0 && resumeDelta == 0.0 && migratedOk && emptyOk
            && restored.succession().stage() == local.succession().stage()
            && restored.lastUpdateTick() == 321L
            && restored.environmentLastStepTick() == 318L;
        record(rows, "S10", "nbt_roundtrip_max_delta", roundTripDelta, "exact expected");
        record(rows, "S10", "resume_max_delta", resumeDelta, "100 steps after reload");
        record(rows, "S10", "legacy_soil_default", migrated.soilMaturity(), "");
        record(rows, "S10", "legacy_progress_preserved", migrated.degradationProgress(), "");
        record(rows, "S10", "empty_compound_initialized", empty.environment().isInitialized() ? 1 : 0, "");
        record(rows, "S10", "serialized_bytes", buffer.size(), "LocalEcologyState uncompressed");
        check("S10 persistence, migration and lifecycle integration", pass,
            "roundTrip=" + roundTripDelta + " resume=" + resumeDelta
                + " migrated=" + migratedOk + " empty=" + emptyOk);
    }

    // ---------------------------------------------------------------------------------------------
    // Audit A - zero-input and hostile controls.
    // ---------------------------------------------------------------------------------------------

    private static void auditA(List<String> rows) {
        EnvironmentalState zero = state(0, 0, 0, 0, 0, 0);
        SuccessionState zeroSoil = new SuccessionState();
        double maxAbs = 0.0;
        for (int i = 0; i < 5000; i++) {
            EnvironmentalProcess.FluxReport er = EnvironmentalProcess.step(zero, HOSTILE_ZERO, 1.0);
            SuccessionProcess.Report sr = SuccessionProcess.step(zero, HOSTILE_ZERO,
                zeroSoil, 0.0, 1.0);
            maxAbs = Math.max(maxAbs, Math.abs(er.growth()) + Math.abs(er.mortality())
                + Math.abs(sr.establishment()) + Math.abs(sr.replacement())
                + Math.abs(sr.disturbanceLoss()));
        }
        for (double v : zero.toArray()) {
            maxAbs = Math.max(maxAbs, Math.abs(v));
        }
        maxAbs = Math.max(maxAbs, zeroSoil.soilMaturity());

        EnvironmentalState nutrientStarved = state(0, 0, 0, 0, 0.0, 0.0);
        SuccessionState starvedSoil = new SuccessionState();
        for (int i = 0; i < 2000; i++) {
            EnvironmentalProcess.step(nutrientStarved, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(nutrientStarved, EnvironmentContext.fertile(),
                starvedSoil, 0.0, 1.0);
        }

        boolean pass = maxAbs == 0.0 && nutrientStarved.totalCover() == 0.0
            && starvedSoil.soilMaturity() == 0.0;
        record(rows, "A", "hostile_max_absolute_state_or_flux", maxAbs, "exact zero fixed point");
        record(rows, "A", "nutrient_starved_cover", nutrientStarved.totalCover(), "");
        record(rows, "A", "nutrient_starved_soil", starvedSoil.soilMaturity(), "");
        check("A zero-input and hostile controls stay inactive", pass,
            "maxAbs=" + maxAbs + " starvedCover=" + nutrientStarved.totalCover());
    }

    // ---------------------------------------------------------------------------------------------
    // Audit B - primary versus secondary distinction.
    // ---------------------------------------------------------------------------------------------

    private static void auditB(List<String> rows, List<String> traj) {
        // Identical instantaneous E and litter; the only difference is durable soil maturity.
        EnvironmentalState noLegacy = state(0.05, 0.20, 0.10, 0.05, 0.35, 0.25);
        EnvironmentalState legacy = state(0.05, 0.20, 0.10, 0.05, 0.35, 0.25);
        SuccessionState freshSoil = new SuccessionState();
        SuccessionState legacySoil = new SuccessionState();
        legacySoil.setSoilMaturity(0.80);

        double treeAt300 = 0.0;
        double legacyTreeAt300 = 0.0;
        for (int i = 1; i <= 600; i++) {
            EnvironmentalProcess.step(noLegacy, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(noLegacy, EnvironmentContext.fertile(), freshSoil, 0.0, 1.0);
            EnvironmentalProcess.step(legacy, EnvironmentContext.fertile(), 1.0);
            SuccessionProcess.step(legacy, EnvironmentContext.fertile(), legacySoil, 0.0, 1.0);
            if (i == 300) {
                treeAt300 = noLegacy.tree();
                legacyTreeAt300 = legacy.tree();
            }
            if (i % 100 == 0) {
                trajectory(traj, "B-fresh", i, i, "fertile", noLegacy, freshSoil);
                trajectory(traj, "B-legacy", i, i, "fertile", legacy, legacySoil);
            }
        }
        EnvironmentalState returned = state(0.05, 0.20, 0.10, 0.05, 0.35, 0.25);
        SuccessionState returnedSoil = new SuccessionState();
        returnedSoil.setSoilMaturity(0.80);
        SuccessionProcess.applyDisturbance(returned, returnedSoil, 1.0);
        EnvironmentalState primary = state(returned.pioneer(), returned.grass(),
            returned.shrub(), returned.tree(), returned.nutrients(), 0.0);
        SuccessionState primarySoil = new SuccessionState();
        int returnedTime = timeToCover(returned, EnvironmentContext.fertile(), returnedSoil,
            0.70, 900, "B-returned", traj);
        int primaryTime = timeToCover(primary, EnvironmentContext.fertile(), primarySoil,
            0.70, 900, "B-primary", traj);

        boolean pass = legacyTreeAt300 > treeAt300 + 0.02
            && returnedTime > 0 && primaryTime > 0 && returnedTime < primaryTime;
        record(rows, "B", "tree_at_300s_no_legacy", treeAt300, "soil=0");
        record(rows, "B", "tree_at_300s_legacy", legacyTreeAt300, "soil=0.80 same E and L");
        record(rows, "B", "returned_recovery_seconds", returnedTime, "disturbed legacy");
        record(rows, "B", "primary_recovery_seconds", primaryTime, "matched cover no legacy");
        record(rows, "B", "distinction_ratio", returnedTime > 0 ? (double) returnedTime / primaryTime : 0.0, "");
        check("B retained ecological history changes the trajectory", pass,
            "treeDelta=" + (legacyTreeAt300 - treeAt300)
                + " returned=" + returnedTime + "s primary=" + primaryTime + "s");
    }

    // ---------------------------------------------------------------------------------------------
    // Audit C - time-step consistency.
    // ---------------------------------------------------------------------------------------------

    private static void auditC(List<String> rows) {
        double[] coarse = {30.0, 10.0, 5.0};
        double[] fine = {0.5, 0.5, 0.5};
        double maxCoverDiff = 0.0;
        double maxSoilDiff = 0.0;
        for (int k = 0; k < coarse.length; k++) {
            EnvironmentalState a = state(0.05, 0.15, 0.05, 0.02, 0.40, 0.10);
            EnvironmentalState b = state(0.05, 0.15, 0.05, 0.02, 0.40, 0.10);
            SuccessionState sa = new SuccessionState();
            SuccessionState sb = new SuccessionState();
            sa.setSoilMaturity(0.30);
            sb.setSoilMaturity(0.30);

            EnvironmentalProcess.step(a, EnvironmentContext.fertile(), coarse[k]);
            SuccessionProcess.step(a, EnvironmentContext.fertile(), sa, 0.0, coarse[k]);
            int parts = (int) Math.round(coarse[k] / fine[k]);
            for (int i = 0; i < parts; i++) {
                EnvironmentalProcess.step(b, EnvironmentContext.fertile(), fine[k]);
                SuccessionProcess.step(b, EnvironmentContext.fertile(), sb, 0.0, fine[k]);
            }
            double coverDiff = Math.abs(a.totalCover() - b.totalCover());
            double soilDiff = Math.abs(sa.soilMaturity() - sb.soilMaturity());
            maxCoverDiff = Math.max(maxCoverDiff, coverDiff);
            maxSoilDiff = Math.max(maxSoilDiff, soilDiff);
            record(rows, "C", "cover_delta_coarse_" + coarse[k] + "s", coverDiff, "");
            record(rows, "C", "soil_delta_coarse_" + coarse[k] + "s", soilDiff, "");
        }

        EnvironmentalState clamped = state(0.05, 0.15, 0.05, 0.02, 0.40, 0.10);
        SuccessionState clampedSoil = new SuccessionState();
        SuccessionProcess.Report report = SuccessionProcess.step(clamped,
            EnvironmentContext.fertile(), clampedSoil, 0.0, 1_000_000.0);
        boolean clampOk = report.elapsedSeconds() == SuccessionProcess.MAX_ELAPSED_SECONDS
            && report.substeps() <= SuccessionProcess.MAX_SUBSTEPS;

        boolean pass = maxCoverDiff < 0.02 && maxSoilDiff < 0.01 && clampOk;
        record(rows, "C", "max_cover_delta", maxCoverDiff, "coarse versus fine partition");
        record(rows, "C", "max_soil_delta", maxSoilDiff, "");
        record(rows, "C", "large_interval_clamped", clampOk ? 1 : 0, "");
        check("C time-step partitions agree within tolerance", pass,
            "maxCover=" + maxCoverDiff + " maxSoil=" + maxSoilDiff);
    }

    // ---------------------------------------------------------------------------------------------
    // Audit D - conservation and accounting.
    // ---------------------------------------------------------------------------------------------

    private static void auditD(List<String> rows) {
        EnvironmentalState env = state(0.05, 0.10, 0.03, 0.02, 0.40, 0.05);
        SuccessionState suc = new SuccessionState();
        suc.setSoilMaturity(0.20);
        double coverStart = env.totalCover();
        double nutrientsStart = env.nutrients();
        double litterStart = env.litter();
        Tally tally = new Tally();
        for (int i = 0; i < 200; i++) {
            tally.add(EnvironmentalProcess.step(env, EnvironmentContext.fertile(), 0.5));
            tally.add(SuccessionProcess.step(env, EnvironmentContext.fertile(), suc, 0.0, 0.5));
        }
        double expectedCover = coverStart + tally.growth + tally.establishment
            - tally.mortality - tally.disturbanceLoss;
        double coverResidual = Math.abs(env.totalCover() - expectedCover);
        double nutrientResidual = nutrientsStart + tally.recycled - tally.consumed
            - tally.establishmentCost - tally.leached - env.nutrients();

        EnvironmentalState full = state(0.30, 0.35, 0.25, 0.10, 0.80, 0.00);
        SuccessionState fullSoil = new SuccessionState();
        fullSoil.setSoilMaturity(0.80);
        double fullBefore = full.totalCover();
        SuccessionProcess.Report transfer =
            SuccessionProcess.step(full, EnvironmentContext.fertile(), fullSoil, 0.0, 0.5);
        double transferResidual = Math.abs(full.totalCover() - fullBefore);

        EnvironmentalState disturbed = state(0.05, 0.30, 0.10, 0.05, 0.40, 0.20);
        SuccessionState disturbedSoil = new SuccessionState();
        disturbedSoil.setSoilMaturity(0.60);
        double beforeCover = disturbed.totalCover();
        double beforeLitter = disturbed.litter();
        double removed = SuccessionProcess.applyDisturbance(disturbed, disturbedSoil, 0.8);
        double disturbanceResidual = Math.abs((beforeCover - disturbed.totalCover()) - removed);
        double litterResidual = Math.abs((disturbed.litter() - beforeLitter) - removed);

        boolean pass = coverResidual < 1e-6 && transferResidual < 1e-9
            && transfer.replacement() >= 0.0 && disturbanceResidual < 1e-9
            && litterResidual < 1e-9 && nutrientResidual < 1e-6
            && env.nutrients() >= 0.0 && env.isValid();
        record(rows, "D", "cover_residual", coverResidual, "start+establish+growth-mortality-disturbance");
        record(rows, "D", "nutrient_residual", nutrientResidual, "start+recycled-consumed-cost-leached");
        record(rows, "D", "replacement_cover_residual", transferResidual, "pure transfer");
        record(rows, "D", "replacement_transfer", transfer.replacement(), "");
        record(rows, "D", "disturbance_cover_residual", disturbanceResidual, "");
        record(rows, "D", "disturbance_litter_residual", litterResidual, "removed cover becomes litter");
        record(rows, "D", "establishment_total", tally.establishment, "");
        record(rows, "D", "establishment_cost_total", tally.establishmentCost, "");
        record(rows, "D", "growth_total", tally.growth, "");
        record(rows, "D", "mortality_total", tally.mortality, "");
        record(rows, "D", "decomposed_total", tally.decomposed, "");
        record(rows, "D", "recycled_total", tally.recycled, "");
        record(rows, "D", "leached_total", tally.leached, "");
        check("D cover, nutrient and disturbance accounting balances", pass,
            "coverResidual=" + coverResidual + " nutrientResidual=" + nutrientResidual);
    }

    // ---------------------------------------------------------------------------------------------
    // Audit E - spatial determinism.
    // ---------------------------------------------------------------------------------------------

    private static void auditE(List<String> rows) {
        long seed = 4242424242L;
        int count = 16;
        EnvironmentalState[] first = new EnvironmentalState[count];
        EnvironmentalState[] second = new EnvironmentalState[count];
        for (int i = 0; i < count; i++) {
            int x = (i % 4) * 7;
            int z = (i / 4) * 7;
            first[i] = EnvironmentalInitializer.initialize(seed, x, z,
                contextFor(i));
            second[i] = EnvironmentalInitializer.initialize(seed, x, z,
                contextFor(i));
        }
        double initializerDelta = 0.0;
        double spatialSpread = 0.0;
        for (int i = 0; i < count; i++) {
            initializerDelta = Math.max(initializerDelta,
                maxAbsDiff(first[i].toArray(), second[i].toArray()));
            for (int j = i + 1; j < count; j++) {
                spatialSpread = Math.max(spatialSpread,
                    maxAbsDiff(first[i].toArray(), first[j].toArray()));
            }
        }

        SuccessionState[] firstSoil = new SuccessionState[count];
        SuccessionState[] secondSoil = new SuccessionState[count];
        for (int i = 0; i < count; i++) {
            firstSoil[i] = new SuccessionState();
            secondSoil[i] = new SuccessionState();
        }
        for (int step = 0; step < 200; step++) {
            for (int i = 0; i < count; i++) {
                EnvironmentalProcess.step(first[i], contextFor(i), 0.5);
                SuccessionProcess.step(first[i], contextFor(i), firstSoil[i], 0.0, 0.5);
            }
            for (int i = count - 1; i >= 0; i--) {
                EnvironmentalProcess.step(second[i], contextFor(i), 0.5);
                SuccessionProcess.step(second[i], contextFor(i), secondSoil[i], 0.0, 0.5);
            }
        }
        double orderDelta = 0.0;
        for (int i = 0; i < count; i++) {
            orderDelta = Math.max(orderDelta, maxAbsDiff(first[i].toArray(), second[i].toArray()));
            orderDelta = Math.max(orderDelta,
                Math.abs(firstSoil[i].soilMaturity() - secondSoil[i].soilMaturity()));
        }

        boolean pass = initializerDelta == 0.0 && spatialSpread > 0.0 && orderDelta == 0.0;
        record(rows, "E", "initializer_repeat_delta", initializerDelta, "same seed and coordinates");
        record(rows, "E", "spatial_spread_max", spatialSpread, "different coordinates");
        record(rows, "E", "order_delta", orderDelta, "forward versus reverse chunk order");
        check("E spatial initialization and processing are deterministic", pass,
            "repeat=" + initializerDelta + " spread=" + spatialSpread + " order=" + orderDelta);
    }

    // ---------------------------------------------------------------------------------------------
    // Audit F - existing AWE-2 regression.
    // ---------------------------------------------------------------------------------------------

    private static void auditF(List<String> rows) {
        EnvironmentalState zero = state(0, 0, 0, 0, 0, 0);
        double zeroMax = 0.0;
        for (int i = 0; i < 10000; i++) {
            EnvironmentalProcess.FluxReport r =
                EnvironmentalProcess.step(zero, EnvironmentContext.barren(), 1.0);
            zeroMax = Math.max(zeroMax, Math.abs(r.growth()) + Math.abs(r.mortality())
                + Math.abs(r.decomposed()) + Math.abs(r.recycled()));
        }
        for (double v : zero.toArray()) {
            zeroMax = Math.max(zeroMax, Math.abs(v));
        }

        EnvironmentalState growth = state(0.10, 0.15, 0.05, 0.05, 0.70, 0.10);
        double growthTotal = 0.0;
        double maxCover = growth.totalCover();
        for (int i = 0; i < 2000; i++) {
            growthTotal += EnvironmentalProcess.step(growth, EnvironmentContext.fertile(), 0.5).growth();
            maxCover = Math.max(maxCover, growth.totalCover());
        }

        EnvironmentalState stressed = state(0.30, 0.40, 0.20, 0.10, 0.30, 0.10);
        double stressMortality = 0.0;
        for (int i = 0; i < 1000; i++) {
            stressMortality += EnvironmentalProcess.step(stressed, EnvironmentContext.barren(), 1.0).mortality();
        }

        EnvironmentalState fluxes = state(0.10, 0.10, 0.05, 0.05, 0.40, 0.10);
        boolean finite = true;
        for (int i = 0; i < 1000; i++) {
            EnvironmentalProcess.FluxReport r =
                EnvironmentalProcess.step(fluxes, contextFor(i), 0.5);
            finite &= finiteNonNegative(r);
        }

        boolean pass = zeroMax == 0.0 && growthTotal > 0.0 && maxCover <= 1.0 + 1e-12
            && growth.isValid() && stressMortality > 0.0 && finite;
        record(rows, "F", "zero_fixed_point_max", zeroMax, "");
        record(rows, "F", "growth_total", growthTotal, "");
        record(rows, "F", "max_cover", maxCover, "");
        record(rows, "F", "stress_mortality_total", stressMortality, "");
        record(rows, "F", "fluxes_finite_nonnegative", finite ? 1 : 0, "");
        check("F AWE-2 process invariants still hold", pass,
            "zero=" + zeroMax + " growth=" + growthTotal
                + " mortality=" + stressMortality + " finite=" + finite);
    }

    // ---------------------------------------------------------------------------------------------
    // Performance.
    // ---------------------------------------------------------------------------------------------

    private static void performance(Path out) throws Exception {
        List<String> rows = new ArrayList<>();
        rows.add("workload,chunks,steps,updates,total_ns,ns_per_update,updates_per_second,allocated_bytes_per_update");

        int[] counts = {1_000, 10_000, 100_000};
        int steps = 100;
        double nsPerUpdate100k = 0.0;
        for (int n : counts) {
            EnvironmentalState[] envs = new EnvironmentalState[n];
            SuccessionState[] soils = new SuccessionState[n];
            EnvironmentContext[] contexts = new EnvironmentContext[n];
            for (int i = 0; i < n; i++) {
                envs[i] = variedState(i);
                soils[i] = new SuccessionState();
                soils[i].setSoilMaturity((i % 10) * 0.10);
                contexts[i] = contextFor(i);
            }
            for (int i = 0; i < Math.min(n, 1000); i++) {
                EnvironmentalProcess.step(envs[i], contexts[i], 0.5);
                SuccessionProcess.step(envs[i], contexts[i], soils[i], 0.0, 0.5);
            }
            com.sun.management.ThreadMXBean bean = threadBean();
            long allocBefore = allocated(bean);
            long start = System.nanoTime();
            for (int s = 0; s < steps; s++) {
                for (int i = 0; i < n; i++) {
                    EnvironmentalProcess.step(envs[i], contexts[i], 0.5);
                    SuccessionProcess.step(envs[i], contexts[i], soils[i], 0.0, 0.5);
                }
            }
            long elapsed = System.nanoTime() - start;
            long allocAfter = allocated(bean);
            long updates = (long) n * steps;
            double nsPerUpdate = (double) elapsed / updates;
            double perSecond = 1e9 / nsPerUpdate;
            double allocPerUpdate = allocBefore >= 0 && allocAfter >= allocBefore
                ? (double) (allocAfter - allocBefore) / updates : -1.0;
            rows.add(String.format(Locale.ROOT,
                "combined_process,%d,%d,%d,%d,%.2f,%.0f,%.2f",
                n, steps, updates, elapsed, nsPerUpdate, perSecond, allocPerUpdate));
            if (n == 100_000) {
                nsPerUpdate100k = nsPerUpdate;
            }
        }

        // Succession-only marginal cost on the largest workload.
        int n = 100_000;
        EnvironmentalState[] envs = new EnvironmentalState[n];
        SuccessionState[] soils = new SuccessionState[n];
        EnvironmentContext[] contexts = new EnvironmentContext[n];
        for (int i = 0; i < n; i++) {
            envs[i] = variedState(i);
            soils[i] = new SuccessionState();
            contexts[i] = contextFor(i);
        }
        for (int i = 0; i < 1000; i++) {
            SuccessionProcess.step(envs[i], contexts[i], soils[i], 0.0, 0.5);
        }
        com.sun.management.ThreadMXBean bean = threadBean();
        long allocBefore = allocated(bean);
        long start = System.nanoTime();
        for (int s = 0; s < steps; s++) {
            for (int i = 0; i < n; i++) {
                SuccessionProcess.step(envs[i], contexts[i], soils[i], 0.0, 0.5);
            }
        }
        long elapsed = System.nanoTime() - start;
        long allocAfter = allocated(bean);
        long updates = (long) n * steps;
        double nsPerUpdate = (double) elapsed / updates;
        double allocPerUpdate = allocBefore >= 0 && allocAfter >= allocBefore
            ? (double) (allocAfter - allocBefore) / updates : -1.0;
        rows.add(String.format(Locale.ROOT,
            "succession_only,%d,%d,%d,%d,%.2f,%.0f,%.2f",
            n, steps, updates, elapsed, nsPerUpdate, 1e9 / nsPerUpdate, allocPerUpdate));

        // One region step processes two selected chunks.
        rows.add(String.format(Locale.ROOT,
            "region_combined,2,100,200,%.0f,%.2f,%.0f,%.2f",
            nsPerUpdate100k * 200, nsPerUpdate100k * 2, 1e9 / (nsPerUpdate100k * 2), -1.0));

        // Serialization: environment-only versus the combined local ecological unit.
        int serCount = 5000;
        List<LocalEcologyState> evolved = new ArrayList<>(serCount);
        for (int i = 0; i < serCount; i++) {
            LocalEcologyState local = new LocalEcologyState();
            local.environment().setValues(variedState(i).pioneer(), variedState(i).grass(),
                variedState(i).shrub(), variedState(i).tree(), variedState(i).nutrients(),
                variedState(i).litter(), variedState(i).habitatComplexity());
            local.succession().setSoilMaturity((i % 10) * 0.10);
            for (int k = 0; k < 50; k++) {
                EnvironmentalProcess.step(local.environment(), contextFor(i), 0.5);
                SuccessionProcess.step(local.environment(), contextFor(i),
                    local.succession(), 0.0, 0.5);
            }
            evolved.add(local);
        }
        serializeRow(rows, "serialize_environment", evolved, false);
        serializeRow(rows, "serialize_local_succession", evolved, true);

        long memBefore = usedHeapAfterGc();
        int memCount = 200_000;
        LocalEcologyState[] retained = new LocalEcologyState[memCount];
        for (int i = 0; i < memCount; i++) {
            retained[i] = new LocalEcologyState();
            retained[i].environment().setValues(variedState(i).pioneer(), variedState(i).grass(),
                variedState(i).shrub(), variedState(i).tree(), variedState(i).nutrients(),
                variedState(i).litter(), variedState(i).habitatComplexity());
            retained[i].succession().setSoilMaturity((i % 10) * 0.10);
        }
        long memAfter = usedHeapAfterGc();
        double bytesPerRetained = (double) (memAfter - memBefore) / memCount;
        rows.add(String.format(Locale.ROOT,
            "retained_heap_local,%d,1,%d,0,0,0,%.2f",
            memCount, memCount, bytesPerRetained));
        if (retained.length == 0) {
            System.out.print("");
        }

        double awe2Baseline = readAwe2Baseline(out.getParent().resolve("AWE2_VALIDATION/performance.csv"));
        if (awe2Baseline > 0.0 && nsPerUpdate100k > 0.0) {
            rows.add(String.format(Locale.ROOT,
                "comparison_awe2,100000,1,1,0,%.2f,%.0f,%.2f",
                awe2Baseline, nsPerUpdate100k / awe2Baseline, -1.0));
        }

        Files.write(out.resolve("performance.csv"), rows, StandardCharsets.UTF_8);
        String digest = digestFile(out.resolve("performance.csv"));
        Files.write(out.resolve("performance.sha256"),
            List.of(digest + "  performance.csv"), StandardCharsets.UTF_8);
        check("PERF combined AWE-2.5 workload completed", true,
            "3 chunk counts + succession-only + region + serialization + retained heap; digest="
                + digest);
        if (awe2Baseline > 0.0) {
            CHECKS.add("INFO AWE-2 baseline ns/update=" + awe2Baseline
                + " combined ratio=" + (nsPerUpdate100k / awe2Baseline));
        }
    }

    private static void serializeRow(List<String> rows, String label,
                                     List<LocalEcologyState> states, boolean local) throws Exception {
        long start = System.nanoTime();
        long bytes = 0;
        List<byte[]> blobs = new ArrayList<>(states.size());
        for (LocalEcologyState state : states) {
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            NbtCompound nbt = local ? state.toNbt() : state.environment().toNbt();
            NbtIo.write(nbt, new DataOutputStream(buffer));
            byte[] data = buffer.toByteArray();
            blobs.add(data);
            bytes += data.length;
        }
        long elapsed = System.nanoTime() - start;
        double perState = (double) elapsed / states.size();
        rows.add(String.format(Locale.ROOT,
            "%s,%d,1,%d,%d,%.2f,%.0f,%.2f",
            label, states.size(), states.size(), elapsed, perState,
            1e9 / perState, (double) bytes / states.size()));
        if (blobs.size() == 0) {
            System.out.print("");
        }
    }

    private static double readAwe2Baseline(Path csv) {
        try {
            if (!Files.exists(csv)) {
                return -1.0;
            }
            for (String line : Files.readAllLines(csv, StandardCharsets.UTF_8)) {
                if (line.startsWith("chunk_process,100000,")) {
                    String[] parts = line.split(",");
                    return Double.parseDouble(parts[5]);
                }
            }
        } catch (Exception ignored) {
        }
        return -1.0;
    }

    private static com.sun.management.ThreadMXBean threadBean() {
        try {
            java.lang.management.ThreadMXBean bean = ManagementFactory.getThreadMXBean();
            if (bean instanceof com.sun.management.ThreadMXBean sun) {
                return sun;
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    private static long allocated(com.sun.management.ThreadMXBean bean) {
        if (bean == null) {
            return -1L;
        }
        try {
            return bean.getCurrentThreadAllocatedBytes();
        } catch (Throwable ignored) {
            return -1L;
        }
    }

    private static long usedHeapAfterGc() throws Exception {
        for (int i = 0; i < 3; i++) {
            System.gc();
            Thread.sleep(100L);
        }
        Runtime runtime = Runtime.getRuntime();
        return runtime.totalMemory() - runtime.freeMemory();
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers.
    // ---------------------------------------------------------------------------------------------

    private static final class Tally {
        double growth;
        double mortality;
        double litterInput;
        double decomposed;
        double recycled;
        double leached;
        double consumed;
        double establishment;
        double establishmentCost;
        double replacement;
        double disturbanceLoss;
        double disturbanceLitter;

        void add(EnvironmentalProcess.FluxReport r) {
            growth += r.growth();
            mortality += r.mortality();
            litterInput += r.litterInput();
            decomposed += r.decomposed();
            recycled += r.recycled();
            leached += r.leached();
            consumed += r.consumed();
        }

        void add(SuccessionProcess.Report r) {
            establishment += r.establishment();
            establishmentCost += r.establishmentCost();
            replacement += r.replacement();
            disturbanceLoss += r.disturbanceLoss();
            disturbanceLitter += r.litterInput();
        }
    }

    private static EnvironmentalState state(double p, double g, double hs, double v,
                                            double n, double l) {
        EnvironmentalState s = new EnvironmentalState();
        s.setValues(p, g, hs, v, n, l, 0.0);
        return s;
    }

    private static EnvironmentalState variedState(int i) {
        return state(
            0.03 + (i % 5) * 0.03,
            0.05 + (i % 7) * 0.03,
            (i % 3) * 0.03,
            (i % 4) * 0.02,
            0.10 + (i % 9) * 0.09,
            (i % 6) * 0.06);
    }

    private static EnvironmentContext contextFor(int i) {
        switch (i % 6) {
            case 0: return EnvironmentContext.temperate();
            case 1: return EnvironmentContext.fertile();
            case 2: return EnvironmentContext.barren();
            case 3: return DESERT;
            case 4: return MOUNTAIN;
            default: return POLAR;
        }
    }

    private static int timeToCover(EnvironmentalState env, EnvironmentContext ctx,
                                   SuccessionState suc, double target, int maxSeconds,
                                   String label, List<String> traj) {
        for (int i = 1; i <= maxSeconds; i++) {
            EnvironmentalProcess.step(env, ctx, 1.0);
            SuccessionProcess.step(env, ctx, suc, 0.0, 1.0);
            if (i % Math.max(1, maxSeconds / 6) == 0) {
                trajectory(traj, label, i, i, "fertile", env, suc);
            }
            if (env.totalCover() >= target) {
                return i;
            }
        }
        return -1;
    }

    private static void trajectory(List<String> rows, String experiment, int step,
                                   double seconds, String context, EnvironmentalState s,
                                   SuccessionState suc) {
        rows.add(String.format(Locale.ROOT,
            "%s,%d,%.1f,%s,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f,%.10f",
            experiment, step, seconds, context,
            s.pioneer(), s.grass(), s.shrub(), s.tree(),
            s.nutrients(), s.litter(), s.habitatComplexity(), s.totalCover(),
            suc.soilMaturity()));
    }

    private static void record(List<String> rows, String experiment, String metric,
                               double value, String note) {
        rows.add(String.format(Locale.ROOT, "%s,%s,%.12g,%s", experiment, metric, value, note));
    }

    private static String row(String name, EnvironmentContext c) {
        return String.format(Locale.ROOT, "%s,%.4f,%.4f,%.4f,%.4f,%.4f", name,
            c.temperature(), c.moisture(), c.elevation(), c.substrateQuality(),
            c.waterProximity());
    }

    private static List<String> parameterRows() {
        List<String> rows = new ArrayList<>();
        rows.add("parameter,value,note");
        rows.add("max_elapsed_seconds," + SuccessionProcess.MAX_ELAPSED_SECONDS + ",per call");
        rows.add("max_substep_seconds," + SuccessionProcess.MAX_SUBSTEP_SECONDS + ",bounded integration");
        rows.add("max_substeps," + SuccessionProcess.MAX_SUBSTEPS + ",fixed work bound");
        rows.add("establishment_rate_pioneer," + SuccessionProcess.ESTABLISHMENT_RATE_PIONEER + ",per second");
        rows.add("establishment_rate_grass," + SuccessionProcess.ESTABLISHMENT_RATE_GRASS + ",per second");
        rows.add("establishment_rate_shrub," + SuccessionProcess.ESTABLISHMENT_RATE_SHRUB + ",per second");
        rows.add("establishment_rate_tree," + SuccessionProcess.ESTABLISHMENT_RATE_TREE + ",per second");
        rows.add("nutrient_cost_pioneer," + SuccessionProcess.NUTRIENT_COST_PIONEER + ",same as AWE-2");
        rows.add("nutrient_cost_grass," + SuccessionProcess.NUTRIENT_COST_GRASS + ",same as AWE-2");
        rows.add("nutrient_cost_shrub," + SuccessionProcess.NUTRIENT_COST_SHRUB + ",same as AWE-2");
        rows.add("nutrient_cost_tree," + SuccessionProcess.NUTRIENT_COST_TREE + ",same as AWE-2");
        rows.add("nutrient_half_saturation," + SuccessionProcess.NUTRIENT_HALF_SATURATION + ",Monod");
        rows.add("soil_formation_rate," + SuccessionProcess.SOIL_FORMATION_RATE + ",per second");
        rows.add("soil_erosion_rate," + SuccessionProcess.SOIL_EROSION_RATE + ",per second");
        rows.add("soil_disturbance_rate," + SuccessionProcess.SOIL_DISTURBANCE_RATE + ",per unit energy");
        rows.add("grass_soil_threshold," + SuccessionProcess.GRASS_SOIL_THRESHOLD + ",effective soil");
        rows.add("grass_soil_span," + SuccessionProcess.GRASS_SOIL_SPAN + ",effective soil");
        rows.add("shrub_soil_threshold," + SuccessionProcess.SHRUB_SOIL_THRESHOLD + ",effective soil");
        rows.add("shrub_soil_span," + SuccessionProcess.SHRUB_SOIL_SPAN + ",effective soil");
        rows.add("tree_soil_threshold," + SuccessionProcess.TREE_SOIL_THRESHOLD + ",effective soil");
        rows.add("tree_soil_span," + SuccessionProcess.TREE_SOIL_SPAN + ",effective soil");
        rows.add("competition_margin," + SuccessionProcess.COMPETITION_MARGIN + ",advantage");
        rows.add("competition_rate," + SuccessionProcess.COMPETITION_RATE + ",per second");
        rows.add("canopy_grass_suppression," + SuccessionProcess.CANOPY_GRASS_SUPPRESSION + ",structural");
        rows.add("disturbance_cover_rate," + SuccessionProcess.DISTURBANCE_COVER_RATE + ",per unit energy");
        rows.add("vulnerability_pioneer," + SuccessionProcess.VULNERABILITY_PIONEER + ",disturbance");
        rows.add("vulnerability_grass," + SuccessionProcess.VULNERABILITY_GRASS + ",disturbance");
        rows.add("vulnerability_shrub," + SuccessionProcess.VULNERABILITY_SHRUB + ",disturbance");
        rows.add("vulnerability_tree," + SuccessionProcess.VULNERABILITY_TREE + ",disturbance");
        return rows;
    }

    private static boolean strictlyIncreasing(double[] values) {
        for (int i = 1; i < values.length; i++) {
            if (values[i] <= values[i - 1]) {
                return false;
            }
        }
        return true;
    }

    private static boolean strictlyDecreasing(double[] values) {
        for (int i = 1; i < values.length; i++) {
            if (values[i] >= values[i - 1]) {
                return false;
            }
        }
        return true;
    }

    private static double l1(double[] a, double[] b) {
        double sum = 0.0;
        for (int i = 0; i < Math.min(a.length, b.length); i++) {
            sum += Math.abs(a[i] - b[i]);
        }
        return sum;
    }

    private static double maxAbsDiff(double[] a, double[] b) {
        double max = 0.0;
        for (int i = 0; i < Math.min(a.length, b.length); i++) {
            max = Math.max(max, Math.abs(a[i] - b[i]));
        }
        return max;
    }

    private static boolean finiteNonNegative(EnvironmentalProcess.FluxReport r) {
        double[] values = {r.growth(), r.mortality(), r.litterInput(), r.litterOverflow(),
            r.decomposed(), r.recycled(), r.leached(), r.consumed(), r.capacity()};
        for (double v : values) {
            if (!Double.isFinite(v) || v < 0.0) {
                return false;
            }
        }
        return true;
    }

    private static void check(String name, boolean pass, String detail) {
        ok &= pass;
        CHECKS.add((pass ? "PASS " : "FAIL ") + name + " - " + detail);
    }

    private static String digestFile(Path path) throws Exception {
        byte[] bytes = Files.readAllBytes(path);
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] digest = md.digest(bytes);
        StringBuilder sb = new StringBuilder(digest.length * 2);
        for (byte b : digest) {
            sb.append(String.format(Locale.ROOT, "%02x", b));
        }
        return sb.toString();
    }
}
