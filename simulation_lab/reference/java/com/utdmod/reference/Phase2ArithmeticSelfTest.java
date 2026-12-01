package com.utdmod.reference;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Phase 2 category-A verification: independently derived arithmetic and invariants.
 *
 * <p>These checks never use the production oracle or a golden value emitted by the reference
 * runner as their expected value. They compute the expectation from the documented equations
 * and production constants, or assert an invariant that must hold for any snapshot-correct
 * implementation.
 */
public final class Phase2ArithmeticSelfTest {
    private static final double EPS = 1e-12;
    private static int passed;
    private static int failed;
    private static final List<String> failures = new ArrayList<>();
    private static Path root;

    private Phase2ArithmeticSelfTest() {}

    public static void main(String[] args) throws Exception {
        root = Path.of(System.getProperty("user.dir")).toAbsolutePath().normalize();

        check("mining_base_mapping", () -> {
            eq(InputType.miningBase("ancient_debris"), 0.14, "ancient debris");
            eq(InputType.miningBase("diamond_ore"), 0.11, "diamond");
            eq(InputType.miningBase("deepslate_diamond_ore"), 0.11, "deepslate diamond");
            eq(InputType.miningBase("emerald_ore"), 0.09, "emerald");
            eq(InputType.miningBase("deepslate_gold_ore"), 0.078, "deepslate ore");
            eq(InputType.miningBase("coal_ore"), 0.056, "coal");
            eq(InputType.miningBase("copper_ore"), 0.052, "generic ore");
            eq(InputType.miningBase("deepslate"), 0.048, "deepslate");
            eq(InputType.miningBase("stone"), 0.042, "stone");
            eq(InputType.miningBase("dirt"), 0.008, "other");
        });

        check("zero_input_stability", () -> {
            List<StepRecord> records = run("p2_01_zero_input");
            for (StepRecord r : records) {
                eq(r.activation, 0.0, "A");
                eq(r.memory, 0.0, "M");
                eq(r.depth, 0.0, "D");
                eq(r.baseline, 0.0, "B");
                eq(r.structuralResistance, 0.5, "S");
                eq(r.localTension, 0.0, "T");
            }
        });

        check("single_impulse_hand_calculation", () -> {
            List<StepRecord> records = run("p2_02_single_impulse");
            StepRecord r = at(records, 1, 5);
            // effectiveExternal = 0.042*(1-0.60*0.5) = 0.0294
            // susceptibility = 0.15, responseGain = 0.70
            // dA = 0.70*0.0294*0.15 = 0.003087
            eq(r.activation, 0.003087, "A");
            eq(r.burstEwma, 0.0021, "burst EWMA");
        });

        check("mining_rate_accumulation", () -> {
            List<StepRecord> records = run("p2_04_mining_accumulation");
            StepRecord r = at(records, 1, 5);
            double expected = 0.042 + 0.042 * 1.12 + 0.042 * 1.24;
            eq(r.externalInput, expected, "three stone impulses with multiplier");
        });

        check("five_tick_cadence", () -> {
            List<StepRecord> records = run("p2_06_five_tick_cadence");
            eq(at(records, 1, 5).externalInput, 0.001 + 0.002 + 0.003 + 0.004 + 0.005,
                "tick-5 aggregate");
            eq(at(records, 2, 10).externalInput, 0.006, "tick-6 impulse waits for tick 10");
            eq(at(records, 3, 15).externalInput, 0.007, "tick-15 impulse");
            java.util.Set<Long> seenTicks = new java.util.HashSet<>();
            for (StepRecord r : records) {
                if (r.integrationStep > 0
                    && ReferenceTickLoop.isIntegrationTick(r.serverTick, 5)) {
                    seenTicks.add(r.serverTick);
                }
            }
            eq((double) seenTicks.size(), 4.0,
                "four post-integration observations (ticks 5, 10, 15, 20)");
        });

        check("snapshot_isolation", () -> {
            List<StepRecord> records = run("p2_07_snapshot_ordering");
            StepRecord left = at(records, 1, 5, 0, 0);
            StepRecord centre = at(records, 1, 5, 1, 0);
            StepRecord right = at(records, 1, 5, 2, 0);
            assertTrue("left cell feeds centre", left.incomingTransport < 0.0);
            assertTrue("centre receives from left", centre.incomingTransport > 0.0);
            eq(right.incomingTransport, 0.0,
                "right cell must not see the centre's post-step activation");
        });

        check("transport_symmetry", () -> {
            List<StepRecord> records = run("p2_08_transport_symmetric");
            StepRecord left = at(records, 1, 5, 0, 0);
            StepRecord centre = at(records, 1, 5, 1, 0);
            StepRecord right = at(records, 1, 5, 2, 0);
            // The fixture is mirror-symmetric about the centre. The two edge cells must
            // therefore experience identical net incoming flux. The centre sits above both
            // neighbours (A=0.5 vs 0.2), so its net incoming flux must be an outflow
            // (negative), not zero: equal neighbours on both sides still sum.
            eq(left.incomingTransport.doubleValue(), right.incomingTransport.doubleValue(),
                "mirror-image edge symmetry");
            assertTrue("centre above equal neighbours => net outflow",
                centre.incomingTransport < 0.0);
        });

        check("burst_ewma_decay", () -> {
            List<StepRecord> records = run("p2_19_burst_ewma");
            eq(at(records, 1, 5).burstEwma, 0.042 * 0.05, "first EWMA");
            eq(at(records, 2, 10).burstEwma, 0.042 * 0.05 * 0.95, "second EWMA");
            eq(at(records, 3, 15).burstEwma, 0.042 * 0.05 * 0.95 * 0.95, "third EWMA");
        });

        check("memory_timer_qualification_and_reset", () -> {
            List<StepRecord> records = run("p2_18_gate_reset");
            eq(at(records, 1, 5).memoryTimerSeconds, 9.75, "timer increment");
            eq(at(records, 2, 10).memoryTimerSeconds, 10.0, "qualification");
            eq(at(records, 3, 15).memoryTimerSeconds, 10.25, "ramp");
            eq(at(records, 5, 25).memoryTimerSeconds, 0.0, "reset after A below threshold");
        });

        check("modal_intensity_arithmetic", () -> {
            List<StepRecord> records = run("p2_13_aspect_exposure");
            StepRecord r = at(records, 1, 5);
            double expected = 0.08 / 1.08;
            eq(r.aspectIntensityChannels[AspectType.EXTRACTIVE.index], expected,
                "sigma(0.08)");
            eq(r.aspectExposureChannels[AspectType.EXTRACTIVE.index], expected * 0.01,
                "25 s exposure filter with dt=0.25");
        });

        check("forestry_centre_impulse", () -> {
            List<StepRecord> records = run("p2_16_forestry_spread");
            StepRecord centre = at(records, 1, 5, 1, 1);
            // 0.025*(1-0.60*0.5)=0.0175; 0.70*0.0175*0.15=0.0018375
            eq(centre.activation, 0.0018375, "centre first-step A");
        });

        check("global_mean_arithmetic", () -> {
            List<StepRecord> records = run("p2_17_global_aggregation");
            double sum = 0.0;
            int n = 0;
            for (StepRecord r : records) {
                if (r.serverTick != 0) continue;
                double t = (0.40 * (r.activation / (1.0 + r.activation))
                    + 0.25 * (r.memory / (1.0 + r.memory))
                    + 0.20 * (r.depth / (1.0 + r.depth))) / 0.85;
                eq(r.localTension, t, "T(x) hand formula");
                sum += t;
                n++;
            }
            StepRecord first = records.get(0);
            eq(first.globalTension, sum / n, "global mean over loaded substrate chunks");
        });

        check("structural_resistance_evolution", () -> {
            List<StepRecord> records = run("p2_20_structural_resistance");
            StepRecord build = at(records, 1, 5);
            StepRecord damage = at(records, 10, 50);
            StepRecord finalRow = at(records, 16, 80);
            assertTrue("stable coherent S builds above neutral", build.structuralResistance > 0.4);
            assertTrue("large impulse damages S", damage.structuralResistance < 0.36);
            assertTrue("S recenters upward after damage",
                finalRow.structuralResistance > damage.structuralResistance);
        });

        check("sleep_relief_decreases_activation", () -> {
            List<StepRecord> records = run("p2_15_sleep_relief");
            StepRecord before = records.get(0);
            StepRecord after = at(records, 1, 5);
            assertTrue("sleep relief lowers A", after.activation < before.activation);
        });

        System.out.println();
        System.out.println("PHASE 2 ARITHMETIC SUMMARY: passed=" + passed + " failed=" + failed);
        for (String failure : failures) {
            System.out.println("  FAIL " + failure);
        }
        if (failed > 0) {
            System.exit(1);
        }
    }

    private static List<StepRecord> run(String fixture) throws IOException {
        Path configPath = root.resolve("simulation_lab/reference/fixtures/phase2/"
            + fixture + ".properties");
        ReferenceConfig config = ReferenceConfig.load(configPath, root);
        List<StepRecord> records = new ArrayList<>();
        ReferenceRunner.run(config, "phase2-arithmetic", "phase2-parameters", records::add);
        return records;
    }

    private static StepRecord at(List<StepRecord> records, long step, long tick) {
        for (StepRecord r : records) {
            if (r.integrationStep == step && r.serverTick == tick) {
                return r;
            }
        }
        throw new AssertionError("record not found: step=" + step + " tick=" + tick);
    }

    private static StepRecord at(List<StepRecord> records, long step, long tick, int x, int z) {
        for (StepRecord r : records) {
            if (r.integrationStep == step && r.serverTick == tick
                && r.chunkX == x && r.chunkZ == z) {
                return r;
            }
        }
        throw new AssertionError("record not found: step=" + step + " tick=" + tick
            + " @" + x + "," + z);
    }

    private static void check(String name, Check body) {
        try {
            body.run();
            passed++;
            System.out.println("PASS " + name);
        } catch (Throwable t) {
            failed++;
            String message = name + ": " + t.getMessage();
            failures.add(message);
            System.out.println("FAIL " + message);
        }
    }

    @FunctionalInterface
    private interface Check {
        void run() throws Exception;
    }

    private static void assertTrue(String message, boolean condition) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }

    private static void eq(double actual, double expected, String label) {
        double tolerance = EPS * Math.max(1.0, Math.abs(expected));
        if (!Double.isFinite(actual) || Math.abs(actual - expected) > tolerance) {
            throw new AssertionError(String.format(Locale.ROOT,
                "%s expected=%.17g actual=%.17g", label, expected, actual));
        }
    }

    private static void eq(Double actual, double expected, String label) {
        if (actual == null) {
            throw new AssertionError(label + " expected=" + expected + " actual=null");
        }
        eq(actual.doubleValue(), expected, label);
    }
}
