package com.utdmod.ecology;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Properties;
import java.util.SplittableRandom;

/**
 * Independent cross-audit succession simulator (2026-12-16).
 *
 * <p>NOT production code and not part of the mod build. It lives under
 * {@code analysis/AWE_LIVE_VALIDATION/CROSS_AUDIT_MODEL_ACCEPTANCE/simulation} and is compiled
 * against the built classes. It declares {@code package com.utdmod.ecology} so it can call the
 * real {@link SuccessionModel#update} and read package-private recurrence constants.
 *
 * <p>The independent transcription is validated bit-for-bit against the real production update
 * (production dt, no latency) across structured edge cases, every seeded starting state and
 * deterministic fuzz. Only then are the four diagnostic configurations run. No production class,
 * equation, coefficient, threshold, config default, JAR or campaign world is modified.
 */
public final class CrossAuditSuccessionSim {

    static final double TPS = 20.0;
    static final double FORESTRY_UNIT = 1.0 / 6.0;
    static final double MAX_PER_STEP = 2.0;

    enum DtMode { PRODUCTION, PHYSICAL }

    record Variant(String id, DtMode dtMode, boolean latency) {}

    static final class Scenario {
        String suite = "";
        String id = "";
        String variantId = "";
        String protocol = "";
        double rate = 0.0;
        double onSec = 0.0;
        double quietSec = 0.0;
        double support = 1.0;
        int cadenceTicks = 4;
        String startState = "HEALTHY";
        double impulseTrees = 0.0;
        double onCycleSec = 0.0;
        double offCycleSec = 0.0;
        double burstPeriodSec = 0.0;
        double burstTrees = 0.0;
        double[] eventTimesSec = null;
    }

    static final class Result {
        Scenario sc;
        Variant variant;
        double physicalStepSec;
        double requestedTrees;
        double appliedEnergy;
        double maxD;
        double tEarly = -1, tDegraded = -1, tSevere = -1, tFractured = -1;
        double dAtStop = Double.NaN, hAtStop = Double.NaN, rAtStop = Double.NaN, sAtStop = Double.NaN;
        String stageAtStop = "";
        double recoveryOnset = -1;
        double tHealthy = -1;
        double hAfter10 = -1, hAfter30 = -1, hAfter60 = -1, hAfter120 = -1, hAfter300 = -1;
        double finalD, finalH, finalR, finalStageStability;
        String finalStage = "";
        long degradeSteps, recoverSteps, holdSteps, matureSteps;
        long firstDeliveryTick = -1;
        double energyAtFirstDelivery = 0.0;
        int deliverySteps = 0;
    }

    static final class Validation {
        long updateCalls;
        long failures;
        final Map<SuccessionModel.Transition, Long> branches = new EnumMap<>(SuccessionModel.Transition.class);
        final List<String> failureDetails = new ArrayList<>();
        final List<String[]> structuredRows = new ArrayList<>();
        final List<String[]> fuzzRows = new ArrayList<>();
        final List<String[]> specialRows = new ArrayList<>();
        final List<String[]> variantChecks = new ArrayList<>();
        long completionHealthy;
        long completionMatureRecovery;
        long clampBoundaryChecks;
        long hysteresisChecks;
    }

    public static void main(String[] args) throws Exception {
        Path simRoot = args.length > 0 ? Path.of(args[0]) : Path.of(".");
        Path configDir = args.length > 1 ? Path.of(args[1]) : simRoot.resolve("configs");
        Path resultsDir = simRoot.resolve("results");
        Path validationDir = simRoot.resolve("validation");
        Files.createDirectories(resultsDir);
        Files.createDirectories(validationDir);

        Properties props = new Properties();
        try (Reader r = Files.newBufferedReader(configDir.resolve("suite.properties"), StandardCharsets.UTF_8)) {
            props.load(r);
        }
        Map<String, Variant> variants = loadVariants(configDir.resolve("configurations.tsv"));
        double unit = Double.parseDouble(props.getProperty("forestry_unit", "0.16666666666666666"));
        double cap = Double.parseDouble(props.getProperty("max_per_step", "2.0"));
        if (Math.abs(unit - FORESTRY_UNIT) > 1e-15 || Math.abs(cap - MAX_PER_STEP) > 1e-15) {
            throw new IllegalStateException("Config unit/cap differs from audited DisturbanceInterpreter constants");
        }

        Validation validation = validateAgainstProduction();
        writeValidation(validationDir, validation);

        List<Result> all = new ArrayList<>();
        List<Result> onsetRows = new ArrayList<>();
        List<Result> timingRows = new ArrayList<>();

        double coreRate = dbl(props, "core_rate", 0.14);
        double coreOn = dbl(props, "core_on_s", 600);
        double coreQuiet = dbl(props, "core_quiet_s", 1800);
        double coreSupport = dbl(props, "core_support", 1.0);
        int coreCadence = (int) dbl(props, "core_cadence_ticks", 4);

        // 1. Core four-configuration comparison.
        for (Variant v : variants.values()) {
            Scenario s = base("core", "CORE-" + v.id, v.id, "SUSTAINED");
            s.rate = coreRate; s.onSec = coreOn; s.quietSec = coreQuiet;
            s.support = coreSupport; s.cadenceTicks = coreCadence;
            Result r = run(s, v);
            all.add(r);
        }

        // 2. Broad rate sweep + fine sweep.
        for (double rate : dblList(props, "rates")) {
            for (Variant v : variants.values()) {
                Scenario s = base("rate_sweep", "RATE-" + f3(rate) + "-" + v.id, v.id, "SUSTAINED");
                s.rate = rate; s.onSec = coreOn; s.quietSec = coreQuiet;
                s.support = coreSupport; s.cadenceTicks = coreCadence;
                all.add(run(s, v));
            }
        }
        for (double rate : dblList(props, "fine_rates")) {
            for (Variant v : variants.values()) {
                Scenario s = base("fine_rate", "FINE-" + f4(rate) + "-" + v.id, v.id, "SUSTAINED");
                s.rate = rate; s.onSec = coreOn; s.quietSec = coreQuiet;
                s.support = coreSupport; s.cadenceTicks = coreCadence;
                all.add(run(s, v));
            }
        }

        // 3. Duration grid.
        for (double duration : dblList(props, "durations_s")) {
            for (Variant v : variants.values()) {
                Scenario s = base("duration", "DUR-" + f0(duration) + "-" + v.id, v.id, "SUSTAINED");
                s.rate = coreRate; s.onSec = duration; s.quietSec = coreQuiet;
                s.support = coreSupport; s.cadenceTicks = coreCadence;
                all.add(run(s, v));
            }
        }

        // 4. Recovery support grid.
        for (double support : dblList(props, "supports")) {
            for (Variant v : variants.values()) {
                Scenario s = base("support", "SUP-" + f2(support) + "-" + v.id, v.id, "SUSTAINED");
                s.rate = coreRate; s.onSec = coreOn; s.quietSec = coreQuiet;
                s.support = support; s.cadenceTicks = coreCadence;
                all.add(run(s, v));
            }
        }

        // 5. Cadence grid (physical interval and computed dt both vary).
        for (int cadence : intList(props, "cadences_ticks")) {
            for (Variant v : variants.values()) {
                Scenario s = base("cadence", "CAD-" + cadence + "-" + v.id, v.id, "SUSTAINED");
                s.rate = coreRate; s.onSec = coreOn; s.quietSec = coreQuiet;
                s.support = coreSupport; s.cadenceTicks = cadence;
                all.add(run(s, v));
            }
        }

        // 6. Long-run sustained equilibrium, no quiet period.
        double eqDuration = dbl(props, "equilibrium_duration_s", 3600);
        for (double rate : dblList(props, "equilibrium_rates")) {
            for (Variant v : variants.values()) {
                Scenario s = base("equilibrium", "EQ-" + f2(rate) + "-" + v.id, v.id, "SUSTAINED");
                s.rate = rate; s.onSec = eqDuration; s.quietSec = 0;
                s.support = coreSupport; s.cadenceTicks = coreCadence;
                all.add(run(s, v));
            }
        }

        // 7. Starting-state sensitivity: no-disturbance recovery and low-rate stress.
        double stateQuiet = dbl(props, "starting_state_quiet_s", 1800);
        double stateStress = dbl(props, "starting_state_stress_rate", 0.10);
        for (String preset : stringList(props, "starting_presets")) {
            for (Variant v : variants.values()) {
                Scenario quiet = base("starting_state_quiet", "START-" + preset + "-QUIET-" + v.id, v.id, "SUSTAINED");
                quiet.rate = 0; quiet.onSec = 0; quiet.quietSec = stateQuiet;
                quiet.support = coreSupport; quiet.cadenceTicks = coreCadence;
                quiet.startState = preset;
                all.add(run(quiet, v));

                Scenario stress = base("starting_state_stress", "START-" + preset + "-STRESS-" + v.id, v.id, "SUSTAINED");
                stress.rate = stateStress; stress.onSec = coreOn; stress.quietSec = coreQuiet;
                stress.support = coreSupport; stress.cadenceTicks = coreCadence;
                stress.startState = preset;
                all.add(run(stress, v));
            }
        }

        // 8. Intermittent 60 s on / 60 s off for 600 s.
        double intRate = dbl(props, "intermittent_rate", 0.14);
        double intOn = dbl(props, "intermittent_on_s", 600);
        double intQuiet = dbl(props, "intermittent_quiet_s", 1800);
        double cycOn = dbl(props, "intermittent_cycle_on_s", 60);
        double cycOff = dbl(props, "intermittent_cycle_off_s", 60);
        for (Variant v : variants.values()) {
            Scenario s = base("intermittent", "INT-" + v.id, v.id, "INTERMITTENT");
            s.rate = intRate; s.onSec = intOn; s.quietSec = intQuiet;
            s.onCycleSec = cycOn; s.offCycleSec = cycOff;
            s.support = coreSupport; s.cadenceTicks = coreCadence;
            all.add(run(s, v));
        }

        // 9. Single 10-tree impulse, then quiet.
        double impulseTrees = dbl(props, "impulse_trees", 10);
        double impulseQuiet = dbl(props, "impulse_quiet_s", 1800);
        for (Variant v : variants.values()) {
            Scenario s = base("impulse", "IMP10-" + v.id, v.id, "IMPULSE");
            s.onSec = 0; s.quietSec = impulseQuiet; s.impulseTrees = impulseTrees;
            s.support = coreSupport; s.cadenceTicks = coreCadence;
            all.add(run(s, v));
        }

        // 10. Concentrated vs dispersed equal-total schedules: 84 trees over 600 s.
        buildConcentrationScenarios(props, variants, all);

        // 11. Onset-threshold bisection for D >= 1..4, 600 s on + 1800 s quiet.
        double[] bounds = dblArray(props.getProperty("threshold_bounds", "0.0,2.0"));
        int iterations = (int) dbl(props, "threshold_iterations", 60);
        for (Variant v : variants.values()) {
            for (int target = 1; target <= 4; target++) {
                double threshold = bisectThreshold(v, coreOn, coreQuiet, coreSupport, coreCadence,
                    target, bounds[0], bounds[1], iterations);
                Result probe = runThresholdScenario(v, threshold, coreOn, coreQuiet, coreSupport, coreCadence);
                probe.sc.suite = "onset_threshold";
                probe.sc.id = "ONSET-D" + target + "-" + v.id;
                probe.sc.protocol = "BISECTION";
                probe.maxD = probe.maxD;
                onsetRows.add(probe);
            }
        }

        // 12. Event timing / discrete boundary suite.
        buildEventTimingScenarios(variants, all, timingRows);

        writeRunCsv(resultsDir.resolve("run_results.csv"), all);
        writeRunCsv(resultsDir.resolve("onset_thresholds.csv"), onsetRows);
        writeTimingCsv(resultsDir.resolve("event_timing.csv"), timingRows);
        writeSummary(resultsDir.resolve("SUMMARY.md"), props, validation, all, onsetRows, timingRows);
        System.out.println("Validation: " + validation.updateCalls + " update calls, "
            + validation.failures + " failures");
        System.out.println("Wrote simulation outputs to " + resultsDir.toAbsolutePath());
        if (validation.failures > 0) {
            throw new IllegalStateException("Transcription validation failed");
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Scenario builders.
    // ---------------------------------------------------------------------------------------------

    private static void buildConcentrationScenarios(Properties props, Map<String, Variant> variants,
                                                    List<Result> all) {
        double on = dbl(props, "concentration_on_s", 600);
        double quiet = dbl(props, "concentration_quiet_s", 1800);
        int totalTrees = (int) dbl(props, "concentration_total_trees", 84);
        double[] periods = dblArray(props.getProperty("concentration_burst_periods_s", "50,150"));
        double[] burstTrees = dblArray(props.getProperty("concentration_burst_trees", "7,21"));
        double megaTrees = dbl(props, "concentration_mega_burst_trees", 84);

        for (Variant v : variants.values()) {
            // Continuous rate.
            Scenario uniform = base("concentration", "CONC-CONTINUOUS-" + v.id, v.id, "SUSTAINED");
            uniform.rate = ((double) totalTrees) / on;
            uniform.onSec = on; uniform.quietSec = quiet; uniform.support = 1.0; uniform.cadenceTicks = 4;
            all.add(run(uniform, v));

            // Even single-tree pulses: one tree every on/totalTrees seconds.
            double[] singles = new double[totalTrees];
            for (int i = 0; i < totalTrees; i++) singles[i] = (i + 1) * on / totalTrees;
            Scenario single = base("concentration", "CONC-SINGLE-EVEN-" + v.id, v.id, "EVENT_SCHEDULE");
            single.rate = ((double) totalTrees) / on;
            single.onSec = on; single.quietSec = quiet; single.support = 1.0; single.cadenceTicks = 4;
            single.eventTimesSec = singles;
            all.add(run(single, v));

            // 42 pairs of two trees: same total, more grouped than singles.
            double[] pairs = new double[totalTrees];
            int pairCount = totalTrees / 2;
            for (int i = 0; i < totalTrees; i++) pairs[i] = (i / 2 + 1) * on / pairCount;
            Scenario pair = base("concentration", "CONC-PAIRS2-" + v.id, v.id, "EVENT_SCHEDULE");
            pair.rate = ((double) totalTrees) / on;
            pair.onSec = on; pair.quietSec = quiet; pair.support = 1.0; pair.cadenceTicks = 4;
            pair.eventTimesSec = pairs;
            all.add(run(pair, v));

            // Configured bursts.
            for (int i = 0; i < Math.min(periods.length, burstTrees.length); i++) {
                Scenario burst = base("concentration",
                    "CONC-BURST" + (int) Math.round(burstTrees[i]) + "-" + v.id, v.id, "BURST");
                burst.rate = ((double) totalTrees) / on;
                burst.onSec = on; burst.quietSec = quiet; burst.support = 1.0; burst.cadenceTicks = 4;
                burst.burstPeriodSec = periods[i]; burst.burstTrees = burstTrees[i];
                all.add(run(burst, v));
            }

            // One giant burst (tests MAX_PER_STEP truncation as well as concentration).
            double[] mega = new double[(int) Math.round(megaTrees)];
            for (int i = 0; i < mega.length; i++) mega[i] = on;
            Scenario megaSc = base("concentration", "CONC-MEGA" + mega.length + "-" + v.id, v.id, "EVENT_SCHEDULE");
            megaSc.rate = ((double) totalTrees) / on;
            megaSc.onSec = on; megaSc.quietSec = quiet; megaSc.support = 1.0; megaSc.cadenceTicks = 4;
            megaSc.eventTimesSec = mega;
            all.add(run(megaSc, v));
        }
    }

    private static void buildEventTimingScenarios(Map<String, Variant> variants,
                                                   List<Result> all, List<Result> timingRows) {
        double quiet = 120.0;
        for (Variant v : variants.values()) {
            // Single 1-tree impulse at absolute ticks 0..8, update boundaries at 4,8,12,...
            for (int tick = 0; tick <= 8; tick++) {
                Scenario s = base("event_timing", "EVT-SINGLE-T" + tick + "-" + v.id, v.id, "EVENT_SCHEDULE");
                s.onSec = 0; s.quietSec = quiet; s.support = 1.0; s.cadenceTicks = 4;
                s.eventTimesSec = new double[]{tick / TPS};
                Result r = run(s, v);
                all.add(r); timingRows.add(r);
            }
            // Pair of 1-tree events separated by gap ticks, first at tick 4.
            for (int gap : new int[]{1, 2, 3, 4, 5, 7, 8}) {
                Scenario s = base("event_timing", "EVT-PAIR-4-G" + gap + "-" + v.id, v.id, "EVENT_SCHEDULE");
                s.onSec = 0; s.quietSec = quiet; s.support = 1.0; s.cadenceTicks = 4;
                s.eventTimesSec = new double[]{4 / TPS, (4 + gap) / TPS};
                Result r = run(s, v);
                all.add(r); timingRows.add(r);
            }
            // 21 trees in one update vs 21 trees spread over 21 successive update boundaries.
            double[] together = new double[21];
            for (int i = 0; i < 21; i++) together[i] = 4 / TPS;
            Scenario s1 = base("event_timing", "EVT-BURST21-TOGETHER-" + v.id, v.id, "EVENT_SCHEDULE");
            s1.onSec = 0; s1.quietSec = quiet; s1.support = 1.0; s1.cadenceTicks = 4;
            s1.eventTimesSec = together;
            Result r1 = run(s1, v);
            all.add(r1); timingRows.add(r1);

            double[] stepped = new double[21];
            for (int i = 0; i < 21; i++) stepped[i] = (4L * (i + 1)) / TPS;
            Scenario s2 = base("event_timing", "EVT-BURST21-STEPPED-" + v.id, v.id, "EVENT_SCHEDULE");
            s2.onSec = 0; s2.quietSec = quiet; s2.support = 1.0; s2.cadenceTicks = 4;
            s2.eventTimesSec = stepped;
            Result r2 = run(s2, v);
            all.add(r2); timingRows.add(r2);
        }
    }

    private static Scenario base(String suite, String id, String variantId, String protocol) {
        Scenario s = new Scenario();
        s.suite = suite; s.id = id; s.variantId = variantId; s.protocol = protocol;
        s.support = 1.0; s.cadenceTicks = 4; s.startState = "HEALTHY";
        return s;
    }

    private static Map<String, Variant> loadVariants(Path path) throws IOException {
        Map<String, Variant> out = new LinkedHashMap<>();
        List<String> lines = Files.readAllLines(path, StandardCharsets.UTF_8);
        for (int i = 1; i < lines.size(); i++) {
            String line = lines.get(i).trim();
            if (line.isEmpty() || line.startsWith("#")) continue;
            String[] p = line.split("\\t");
            if (p.length < 3) throw new IOException("Bad configurations.tsv row: " + line);
            out.put(p[0], new Variant(p[0], DtMode.valueOf(p[1]), Boolean.parseBoolean(p[2])));
        }
        if (out.size() != 4) throw new IOException("Expected 4 configurations, found " + out.size());
        return out;
    }

    private static double dbl(Properties p, String k, double d) {
        return Double.parseDouble(p.getProperty(k, Double.toString(d)).trim());
    }

    private static double[] dblArray(String s) {
        if (s == null || s.isBlank()) return new double[0];
        String[] parts = s.split(",");
        double[] out = new double[parts.length];
        for (int i = 0; i < parts.length; i++) out[i] = Double.parseDouble(parts[i].trim());
        return out;
    }

    private static double[] dblList(Properties p, String k) {
        return dblArray(p.getProperty(k, ""));
    }

    private static int[] intList(Properties p, String k) {
        double[] d = dblList(p, k);
        int[] out = new int[d.length];
        for (int i = 0; i < d.length; i++) out[i] = (int) Math.round(d[i]);
        return out;
    }

    private static String[] stringList(Properties p, String k) {
        String s = p.getProperty(k, "");
        if (s.isBlank()) return new String[0];
        String[] parts = s.split(",");
        for (int i = 0; i < parts.length; i++) parts[i] = parts[i].trim();
        return parts;
    }

    // ---------------------------------------------------------------------------------------------
    // Exact independent transcription of SuccessionModel.update, parameterised by diagnostics.
    // ---------------------------------------------------------------------------------------------

    private static SuccessionModel.Transition updateOracle(SuccessionState state, double disturbance,
                                                           double recoverySupport, long tick,
                                                           int cadenceTicks, DtMode mode, boolean latency) {
        if (state == null) return SuccessionModel.Transition.NULL_STATE;
        state.setLastSuccessionUpdate(tick);
        if (state.stage().isMature()) return SuccessionModel.Transition.MATURE;

        double hPrev = state.history();
        long dtTicks = tick - state.historyUpdateTick();
        double dt;
        if (mode == DtMode.PRODUCTION) {
            // Exact corrected production expression: physical elapsed seconds (dtTicks / 20),
            // with NOMINAL_DT as the first-update fallback.
            dt = SuccessionModel.NOMINAL_DT;
            if (dtTicks > 0) dt = dtTicks / TPS;
        } else {
            // Elapsed physical time at 20 TPS; fallback for non-positive elapsed tick is one step.
            dt = dtTicks > 0 ? dtTicks / TPS : cadenceTicks / TPS;
        }

        double b = 1.0 - Math.exp(-SuccessionModel.ETAN_H * disturbance);
        double hInjected = hPrev + (1.0 - hPrev) * b;
        double a = Math.exp(-dt / SuccessionModel.TAU_H);
        double hNext = SuccessionModel.clamp(a * hInjected, 0.0, 1.0);
        state.setHistory(hNext);
        state.setHistoryUpdateTick(tick);

        double q = SuccessionModel.clamp(1.0 - hNext / SuccessionModel.H_Q, 0.0, 1.0);

        double energy = SuccessionModel.sanitize(disturbance, 0.0, Double.MAX_VALUE, 0.0);
        double support = SuccessionModel.sanitize(recoverySupport, 0.0, 1.0, 0.0);

        if (energy > 0.0) {
            degradeOracle(state, energy, tick);
            state.setRecoveryProgress(0.0);
            return SuccessionModel.Transition.DEGRADE;
        } else if (support > 0.0 && state.degradationProgress() > 0.0) {
            boolean qualified = !latency || latencyQualifiedOracle(state, tick);
            if (q > 0.0 && qualified) {
                recoverOracle(state, support);
                return SuccessionModel.Transition.RECOVER;
            } else {
                return SuccessionModel.Transition.HOLD;
            }
        }
        // The production update's post-branch if-block is unreachable (its condition is the
        // complement of the else-if above). It is intentionally omitted here; validation confirms
        // no observable difference on any reachable state/input.
        return SuccessionModel.Transition.HOLD;
    }

    // Diagnostic only: reimplements the retired latency predicate locally so the pre-retirement
    // counterfactual variant remains reproducible. It is no longer present in production.
    private static final long RETIRED_LATENCY_BASE_TICKS = 300L;
    private static final double RETIRED_LATENCY_TICKS_PER_PROGRESS = 250.0;

    private static boolean latencyQualifiedOracle(SuccessionState state, long tick) {
        if (state == null || state.degradationProgress() <= 0.0) return true;
        double severity = SuccessionModel.sanitize(
            state.degradationProgress(), 0.0, SuccessionModel.MAX_PROGRESS, 0.0);
        long latency = RETIRED_LATENCY_BASE_TICKS
            + Math.round(severity * RETIRED_LATENCY_TICKS_PER_PROGRESS);
        long quiet = Math.max(0L, tick - state.lastDisturbanceTick());
        return quiet >= latency;
    }

    private static void degradeOracle(SuccessionState state, double energy, long tick) {
        double resistance = 1.0 - SuccessionModel.STABILITY_RESISTANCE * state.ecologicalStability();
        double increment = energy * SuccessionModel.DEGRADATION_RATE * resistance;

        state.setLastDisturbanceTick(tick);
        state.setDegradationProgress(state.degradationProgress() + increment);
        state.setGroundDisturbance(state.groundDisturbance() + energy * SuccessionModel.GROUND_DISTURBANCE_RATE);
        state.setVegetationCondition(state.vegetationCondition() - energy * SuccessionModel.VEGETATION_LOSS_RATE);
        state.setRegenerationPotential(state.regenerationPotential() - energy * SuccessionModel.REGENERATION_LOSS_RATE);
        state.setEcologicalStability(state.ecologicalStability() - energy * SuccessionModel.STABILITY_LOSS_RATE);

        state.setRecoveryProgress(0.0);
        state.setStage(SuccessionModel.degradationStageFor(state.degradationProgress(), state.stage()));
    }

    private static void recoverOracle(SuccessionState state, double support) {
        double increment = SuccessionModel.RECOVERY_RATE * support * state.regenerationPotential();
        state.setRecoveryProgress(state.recoveryProgress() + increment);
        state.setDegradationProgress(
            state.degradationProgress() - increment * SuccessionModel.RECOVERY_DEGRADATION_RELIEF);
        state.setGroundDisturbance(
            state.groundDisturbance() - increment * SuccessionModel.GROUND_RESTORE_RATE);
        state.setVegetationCondition(
            state.vegetationCondition() + increment * SuccessionModel.VEGETATION_RESTORE_RATE);

        state.setRegenerationPotential(state.regenerationPotential()
            + support * SuccessionModel.REGENERATION_RESTORE_RATE
            + increment * SuccessionModel.REGENERATION_RESTORE_RATE);
        state.setEcologicalStability(
            state.ecologicalStability() + increment * SuccessionModel.STABILITY_RESTORE_RATE);

        if (state.recoveryProgress() >= SuccessionModel.MAX_PROGRESS
            || state.degradationProgress() <= 0.0) {
            if (state.degradationProgress() <= SuccessionModel.D_COMPLETE) {
                state.setRecoveryProgress(0.0);
                state.setDegradationProgress(0.0);
                state.setStage(SuccessionModel.Stage.HEALTHY);
            } else {
                state.setRecoveryProgress(SuccessionModel.R_COMPLETE);
                state.setStage(SuccessionModel.Stage.MATURE_RECOVERY);
            }
        } else {
            state.setStage(SuccessionModel.recoveryStageFor(
                state.recoveryProgress(), state.stage()));
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Simulation engine.
    // ---------------------------------------------------------------------------------------------

    private static Result run(Scenario sc, Variant variant) {
        Result result = new Result();
        result.sc = sc;
        result.variant = variant;
        result.physicalStepSec = sc.cadenceTicks / TPS;
        SuccessionState state = newState(sc.startState);

        double totalSec = sc.onSec + sc.quietSec;
        if (totalSec <= 0) totalSec = result.physicalStepSec;
        int totalSteps = Math.max(1, (int) Math.ceil(totalSec / result.physicalStepSec - 1e-9));

        boolean stopCaptured = false;
        boolean recoveryCaptured = false;
        boolean healthyCaptured = false;

        for (int step = 1; step <= totalSteps; step++) {
            long tick = step * (long) sc.cadenceTicks;
            double prevTime = step == 1 ? -1e-6 : (step - 1) * result.physicalStepSec;
            double currTime = step * result.physicalStepSec;
            double[] batch = eventBatch(sc, step, prevTime, currTime, result.physicalStepSec);
            double requested = batch[0];
            double energy = batch[1];
            result.requestedTrees += requested;
            result.appliedEnergy += energy;
            if (requested > 0) {
                result.deliverySteps++;
                if (result.firstDeliveryTick < 0) {
                    result.firstDeliveryTick = tick;
                    result.energyAtFirstDelivery = energy;
                }
            }

            SuccessionModel.Transition branch = updateOracle(state, energy, sc.support, tick,
                sc.cadenceTicks, variant.dtMode, variant.latency);
            switch (branch) {
                case DEGRADE -> result.degradeSteps++;
                case RECOVER -> result.recoverSteps++;
                case HOLD -> result.holdSteps++;
                case MATURE -> result.matureSteps++;
                case NULL_STATE -> { }
            }

            result.maxD = Math.max(result.maxD, state.degradationProgress());
            int dIndex = degradationIndex(state.stage());
            if (dIndex >= 1 && result.tEarly < 0) result.tEarly = currTime;
            if (dIndex >= 2 && result.tDegraded < 0) result.tDegraded = currTime;
            if (dIndex >= 3 && result.tSevere < 0) result.tSevere = currTime;
            if (dIndex >= 4 && result.tFractured < 0) result.tFractured = currTime;

            if (!stopCaptured && currTime >= sc.onSec - 1e-9) {
                stopCaptured = true;
                result.dAtStop = state.degradationProgress();
                result.hAtStop = state.history();
                result.rAtStop = state.recoveryProgress();
                result.sAtStop = state.ecologicalStability();
                result.stageAtStop = state.stage().name();
            }
            if (stopCaptured) {
                double sinceStop = Math.max(0.0, currTime - sc.onSec);
                if (branch == SuccessionModel.Transition.RECOVER && !recoveryCaptured) {
                    recoveryCaptured = true;
                    result.recoveryOnset = sinceStop;
                }
                if (!healthyCaptured && state.stage() == SuccessionModel.Stage.HEALTHY
                    && state.degradationProgress() <= SuccessionModel.D_COMPLETE) {
                    healthyCaptured = true;
                    result.tHealthy = sinceStop;
                }
                if (result.hAfter10 < 0 && sinceStop >= 10 - 1e-9) result.hAfter10 = state.history();
                if (result.hAfter30 < 0 && sinceStop >= 30 - 1e-9) result.hAfter30 = state.history();
                if (result.hAfter60 < 0 && sinceStop >= 60 - 1e-9) result.hAfter60 = state.history();
                if (result.hAfter120 < 0 && sinceStop >= 120 - 1e-9) result.hAfter120 = state.history();
                if (result.hAfter300 < 0 && sinceStop >= 300 - 1e-9) result.hAfter300 = state.history();
            }
        }

        result.finalD = state.degradationProgress();
        result.finalH = state.history();
        result.finalR = state.recoveryProgress();
        result.finalStageStability = state.ecologicalStability();
        result.finalStage = state.stage().name();
        return result;
    }

    private static double[] eventBatch(Scenario sc, int step, double prevTime, double currTime,
                                       double stepSec) {
        double count = 0.0;
        if (sc.eventTimesSec != null) {
            for (double t : sc.eventTimesSec) {
                if (t <= currTime + 1e-9 && t > prevTime + 1e-9) count += 1.0;
            }
            return new double[]{count, Math.min(count * FORESTRY_UNIT, MAX_PER_STEP)};
        }

        switch (sc.protocol) {
            case "IMPULSE" -> {
                if (step == 1 && sc.impulseTrees > 0) {
                    count = sc.impulseTrees;
                }
            }
            case "SUSTAINED" -> {
                double active = activeOverlap(prevTime, currTime, sc.onSec, sc.onSec, 0.0);
                if (active > 0) {
                    // Quantised accumulator state is carried by reconstructing cumulative floor:
                    // floor(rate * activeElapsedTo(curr)) - floor(rate * activeElapsedTo(prev)).
                    // This is deterministic and independent of floating accumulator order.
                    double elapsedPrev = Math.max(0.0, Math.min(prevTime, sc.onSec));
                    double elapsedCurr = Math.max(0.0, Math.min(currTime, sc.onSec));
                    double before = Math.floor(sc.rate * elapsedPrev + 1e-12);
                    double now = Math.floor(sc.rate * elapsedCurr + 1e-12);
                    count = Math.max(0.0, now - before);
                }
            }
            case "INTERMITTENT" -> {
                double cyc = sc.onCycleSec + sc.offCycleSec;
                if (cyc <= 0) break;
                double activePrev = activeTimeUpTo(Math.max(0.0, prevTime), sc.onSec,
                    sc.onCycleSec, sc.offCycleSec);
                double activeCurr = activeTimeUpTo(Math.max(0.0, currTime), sc.onSec,
                    sc.onCycleSec, sc.offCycleSec);
                if (activeCurr > activePrev) {
                    double before = Math.floor(sc.rate * activePrev + 1e-12);
                    double now = Math.floor(sc.rate * activeCurr + 1e-12);
                    count = Math.max(0.0, now - before);
                }
            }
            case "BURST" -> {
                if (sc.burstPeriodSec > 0 && sc.burstTrees > 0 && sc.onSec > 0) {
                    long kPrev = burstsUpTo(prevTime, sc.onSec, sc.burstPeriodSec);
                    long kCurr = burstsUpTo(currTime, sc.onSec, sc.burstPeriodSec);
                    count = Math.max(0L, kCurr - kPrev) * sc.burstTrees;
                }
            }
            default -> { }
        }
        return new double[]{count, Math.min(count * FORESTRY_UNIT, MAX_PER_STEP)};
    }

    private static double activeOverlap(double prev, double curr, double onSec,
                                        double cycleOn, double cycleOff) {
        double start = Math.max(0.0, prev);
        double end = Math.min(onSec, curr);
        if (cycleOn <= 0 || end <= start) return 0.0;
        if (cycleOff <= 0) return Math.max(0.0, end - start);
        return activeTimeUpTo(end, onSec, cycleOn, cycleOff)
            - activeTimeUpTo(start, onSec, cycleOn, cycleOff);
    }

    private static double activeTimeUpTo(double t, double onSec, double cycleOn, double cycleOff) {
        double end = Math.min(t, onSec);
        if (end <= 0 || cycleOn <= 0) return 0.0;
        double cyc = cycleOn + cycleOff;
        if (cycleOff <= 0) return end;
        long full = (long) Math.floor(end / cyc);
        double rem = end - full * cyc;
        return full * cycleOn + Math.min(rem, cycleOn);
    }

    private static long burstsUpTo(double t, double onSec, double period) {
        if (t < -1e-9) return 0L;
        if (t < 0) return 0L;
        long total = (long) Math.ceil(onSec / period - 1e-9);
        if (total <= 0) return 0L;
        long upTo = (long) Math.floor(t / period + 1e-9);
        if (upTo < 0) upTo = 0;
        return Math.min(total, upTo);
    }

    private static int degradationIndex(SuccessionModel.Stage stage) {
        return switch (stage) {
            case HEALTHY -> 0;
            case EARLY_DISTURBANCE -> 1;
            case DEGRADED -> 2;
            case SEVERELY_DEGRADED -> 3;
            case FRACTURED -> 4;
            default -> -1;
        };
    }

    private static SuccessionState newState(String preset) {
        SuccessionState s = new SuccessionState();
        switch (preset) {
            case "HEALTHY" -> { }
            case "D1_EARLY" -> seed(s, 1.0, 0.0, SuccessionModel.Stage.EARLY_DISTURBANCE, 0.0, 0L);
            case "D2_DEGRADED" -> seed(s, 2.0, 0.0, SuccessionModel.Stage.DEGRADED, 0.0, 0L);
            case "D3_SEVERE" -> seed(s, 3.0, 0.0, SuccessionModel.Stage.SEVERELY_DEGRADED, 0.0, 0L);
            case "D4_FRACTURED" -> seed(s, 4.0, 0.0, SuccessionModel.Stage.FRACTURED, 0.0, 0L);
            case "RECOVERY_PARTIAL" -> seed(s, 1.5, 2.0,
                SuccessionModel.Stage.ESTABLISHED_RECOVERY, 0.0, 0L);
            case "HIGH_H" -> seed(s, 2.0, 0.0, SuccessionModel.Stage.DEGRADED, 0.8, 0L);
            default -> throw new IllegalArgumentException("Unknown start preset: " + preset);
        }
        return s;
    }

    private static void seed(SuccessionState s, double d, double r, SuccessionModel.Stage stage,
                             double h, long lastDisturbanceTick) {
        s.setDegradationProgress(d);
        s.setRecoveryProgress(r);
        s.setStage(stage);
        s.setHistory(h);
        s.setLastDisturbanceTick(lastDisturbanceTick);
        s.setHistoryUpdateTick(0L);
        s.setLastSuccessionUpdate(0L);
    }

    private static double bisectThreshold(Variant v, double on, double quiet, double support,
                                          int cadence, int target, double lo, double hi, int iterations) {
        Result high = runThresholdScenario(v, hi, on, quiet, support, cadence);
        if (high.maxD < target - 1e-9) return Double.NaN;
        Result low = runThresholdScenario(v, lo, on, quiet, support, cadence);
        if (low.maxD >= target - 1e-9) return lo;
        for (int i = 0; i < iterations; i++) {
            double mid = 0.5 * (lo + hi);
            Result midResult = runThresholdScenario(v, mid, on, quiet, support, cadence);
            if (midResult.maxD >= target - 1e-9) hi = mid;
            else lo = mid;
        }
        return hi;
    }

    private static Result runThresholdScenario(Variant v, double rate, double on, double quiet,
                                               double support, int cadence) {
        Scenario s = base("threshold_probe", "probe", v.id, "SUSTAINED");
        s.rate = rate; s.onSec = on; s.quietSec = quiet;
        s.support = support; s.cadenceTicks = cadence;
        return run(s, v);
    }

    // ---------------------------------------------------------------------------------------------
    // Validation against the real SuccessionModel.update.
    // ---------------------------------------------------------------------------------------------

    private static Validation validateAgainstProduction() {
        Validation out = new Validation();

        // Structured branch / edge cases.
        structured(out, "NULL_STATE", null, 1, 4);
        for (String preset : new String[]{"HEALTHY", "D1_EARLY", "D2_DEGRADED", "D3_SEVERE",
            "D4_FRACTURED", "RECOVERY_PARTIAL", "HIGH_H"}) {
            structured(out, "PRESET_" + preset, newState(preset), 300, 4);
        }

        // Forced branches.
        structuredSingle(out, "DEGRADE_BASIC", new SuccessionState(), FORESTRY_UNIT, 1.0, 4L);
        structuredSingle(out, "RECOVER_BASIC", newState("D1_EARLY"), 0.0, 1.0, 4L);
        structuredSingle(out, "HOLD_Q_ZERO", newState("HIGH_H"), 0.0, 1.0, 4L);

        SuccessionState dormantR = new SuccessionState();
        SuccessionState dormantO = new SuccessionState();
        long[] stats = runTrace(out, "HOLD_DORMANT", dormantR, dormantO, new long[]{4}, new double[]{0.0},
            new double[]{0.0});
        out.structuredRows.add(row("HOLD_DORMANT", stats[0], stats[1], "support=0, energy=0"));
        if (stats[1] > 0) out.failures += 0; // failure already counted by runTrace

        SuccessionState matureR = new SuccessionState();
        SuccessionState matureO = new SuccessionState();
        SuccessionModel.markMature(matureR);
        SuccessionModel.markMature(matureO);
        long[] mStats = runTrace(out, "MATURE_ANCHOR", matureR, matureO, new long[]{4, 8, 12},
            new double[]{1.0, 0.0, 0.5}, new double[]{1.0, 1.0, 0.0});
        out.structuredRows.add(row("MATURE_ANCHOR", mStats[0], mStats[1], "ANCIENT ignores disturbance/support"));

        // Completion branches.
        SuccessionState healthyR = new SuccessionState();
        SuccessionState healthyO = new SuccessionState();
        for (SuccessionState s : new SuccessionState[]{healthyR, healthyO}) {
            s.setDegradationProgress(0.0005); s.setRecoveryProgress(3.9);
            s.setStage(SuccessionModel.Stage.MATURE_RECOVERY); s.setHistory(0.0);
        }
        long[] hStats = runTrace(out, "COMPLETE_HEALTHY", healthyR, healthyO, new long[]{4},
            new double[]{0.0}, new double[]{1.0});
        out.completionHealthy++;
        out.structuredRows.add(row("COMPLETE_HEALTHY", hStats[0], hStats[1],
            "R crosses 4 with D <= D_COMPLETE -> HEALTHY, R/D reset"));

        SuccessionState mrR = new SuccessionState();
        SuccessionState mrO = new SuccessionState();
        for (SuccessionState s : new SuccessionState[]{mrR, mrO}) {
            s.setDegradationProgress(2.0); s.setRecoveryProgress(3.999);
            s.setStage(SuccessionModel.Stage.MATURE_RECOVERY); s.setHistory(0.0);
        }
        long[] mrStats = runTrace(out, "COMPLETE_MATURE_RECOVERY", mrR, mrO, new long[]{4},
            new double[]{0.0}, new double[]{1.0});
        out.completionMatureRecovery++;
        out.structuredRows.add(row("COMPLETE_MATURE_RECOVERY", mrStats[0], mrStats[1],
            "R saturates with D > D_COMPLETE -> MATURE_RECOVERY, D retained"));

        SuccessionState edgeR = new SuccessionState();
        SuccessionState edgeO = new SuccessionState();
        for (SuccessionState s : new SuccessionState[]{edgeR, edgeO}) {
            s.setDegradationProgress(SuccessionModel.D_COMPLETE);
            s.setRecoveryProgress(3.9); s.setStage(SuccessionModel.Stage.MATURE_RECOVERY);
        }
        long[] eStats = runTrace(out, "COMPLETE_D_BOUNDARY", edgeR, edgeO, new long[]{4},
            new double[]{0.0}, new double[]{1.0});
        out.structuredRows.add(row("COMPLETE_D_BOUNDARY", eStats[0], eStats[1],
            "D == D_COMPLETE exact boundary"));

        // Recovery ladder progression and hysteresis.
        SuccessionState recR = new SuccessionState();
        SuccessionState recO = new SuccessionState();
        for (SuccessionState s : new SuccessionState[]{recR, recO}) {
            s.setDegradationProgress(2.0); s.setRecoveryProgress(0.0);
            s.setStage(SuccessionModel.Stage.DEGRADED); s.setHistory(0.0);
        }
        long[] recStats = runTrace(out, "RECOVERY_LADDER", recR, recO,
            new long[]{4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60},
            new double[15], fill(15, 1.0));
        out.structuredRows.add(row("RECOVERY_LADDER", recStats[0], recStats[1],
            "D>0,q=1,support=1 across ladder stages"));

        // Direct stage mapping + hysteresis checks.
        double[] probes = new double[]{-1, 0, 0.7499, 0.75, 0.9999, 1.0, 1.7499, 1.75, 1.9999,
            2.0, 2.7499, 2.75, 2.9999, 3.0, 3.7499, 3.75, 3.9999, 4.0, 99.0};
        SuccessionModel.Stage[] prevs = {SuccessionModel.Stage.HEALTHY,
            SuccessionModel.Stage.EARLY_DISTURBANCE, SuccessionModel.Stage.DEGRADED,
            SuccessionModel.Stage.SEVERELY_DEGRADED, SuccessionModel.Stage.FRACTURED,
            SuccessionModel.Stage.EARLY_RECOVERY, SuccessionModel.Stage.DEVELOPING_RECOVERY,
            SuccessionModel.Stage.ESTABLISHED_RECOVERY, SuccessionModel.Stage.MATURE_RECOVERY};
        long hystFail = 0, hystCount = 0;
        for (double p : probes) {
            for (SuccessionModel.Stage prev : prevs) {
                hystCount++;
                SuccessionModel.Stage deg = SuccessionModel.degradationStageFor(p, prev);
                SuccessionModel.Stage rec = SuccessionModel.recoveryStageFor(p, prev);
                if (deg != expectedDegradationStage(p, prev)) hystFail++;
                if (rec != expectedRecoveryStage(p, prev)) hystFail++;
            }
        }
        out.hysteresisChecks += hystCount;
        if (hystFail > 0) {
            out.failures += hystFail;
            out.failureDetails.add("Hysteresis null/invalid at " + hystFail + " probes");
        }
        out.structuredRows.add(row("HYSTERESIS_MAPPING", hystCount, hystFail,
            "degradationStageFor/recoveryStageFor across thresholds and previous stages"));

        // Clamping / sanitisation property checks.
        long clampFail = 0;
        double[] weird = {Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY, -5.0, 1e9};
        for (double w : weird) {
            SuccessionState s = new SuccessionState();
            s.setDegradationProgress(w); s.setRecoveryProgress(w); s.setGroundDisturbance(w);
            s.setVegetationCondition(w); s.setRegenerationPotential(w); s.setEcologicalStability(w);
            s.setSoilMaturity(w); s.setHistory(w);
            out.clampBoundaryChecks++;
            if (!(s.degradationProgress() >= 0 && s.degradationProgress() <= 4.0)) clampFail++;
            if (!(s.recoveryProgress() >= 0 && s.recoveryProgress() <= 4.0)) clampFail++;
            if (!(s.groundDisturbance() >= 0 && s.groundDisturbance() <= 1.0)) clampFail++;
            if (!(s.vegetationCondition() >= 0 && s.vegetationCondition() <= 1.0)) clampFail++;
            if (!(s.regenerationPotential() >= 0 && s.regenerationPotential() <= 1.0)) clampFail++;
            if (!(s.ecologicalStability() >= 0 && s.ecologicalStability() <= 1.0)) clampFail++;
            if (!(s.soilMaturity() >= 0 && s.soilMaturity() <= 1.0)) clampFail++;
            if (!(s.history() >= 0 && s.history() <= 1.0)) clampFail++;
        }
        if (clampFail > 0) {
            out.failures += clampFail;
            out.failureDetails.add("Clamp property failures: " + clampFail);
        }
        out.structuredRows.add(row("CLAMP_BOUNDS", out.clampBoundaryChecks, clampFail,
            "NaN/±Inf/out-of-range setters remain in documented ranges"));

        // NBT round-trip of progression variables.
        SuccessionState nbtSrc = new SuccessionState();
        nbtSrc.setDegradationProgress(2.25); nbtSrc.setRecoveryProgress(1.5);
        nbtSrc.setStage(SuccessionModel.Stage.DEGRADED); nbtSrc.setHistory(0.37);
        nbtSrc.setHistoryUpdateTick(400); nbtSrc.setLastDisturbanceTick(240);
        nbtSrc.setSoilMaturity(0.42); nbtSrc.setGroundDisturbance(0.25);
        nbtSrc.setVegetationCondition(0.6); nbtSrc.setRegenerationPotential(0.7);
        nbtSrc.setEcologicalStability(0.3); nbtSrc.setLastSuccessionUpdate(404);
        SuccessionState nbtBack = SuccessionState.fromNbt(nbtSrc.toNbt());
        String nbtMismatch = compareStates(nbtSrc, nbtBack);
        if (nbtMismatch != null) {
            out.failures++;
            out.failureDetails.add("NBT roundtrip: " + nbtMismatch);
        }
        out.structuredRows.add(row("NBT_ROUNDTRIP", 1, nbtMismatch == null ? 0 : 1,
            "all progression fields including H/historyTick/lastDisturbanceTick"));

        // dt edge cases (equal tick fallback, backward tick, first step, cadence changes).
        SuccessionState dtR = new SuccessionState();
        SuccessionState dtO = new SuccessionState();
        for (SuccessionState s : new SuccessionState[]{dtR, dtO}) {
            s.setHistory(0.8); s.setHistoryUpdateTick(100); s.setDegradationProgress(0.75);
            s.setStage(SuccessionModel.Stage.HEALTHY);
        }
        long[] dtStats = runTrace(out, "DT_EDGE_CASES", dtR, dtO,
            new long[]{100, 100, 104, 101, 100, 0, 1, 4, 16, 64},
            new double[]{0, 0, 0.1, 0, 0, 0, 0, 0.1, 0, 0},
            fill(10, 0.5));
        out.structuredRows.add(row("DT_EDGE_CASES", dtStats[0], dtStats[1],
            "dtTicks = 0 / negative / non-4 / first update fallback"));

        // Non-finite and invalid numeric inputs: exact match plus observations.
        double[] disturbances = {Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY,
            -1.0, 0.0, FORESTRY_UNIT, 1.0, 10.0};
        double[] supports = {Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY,
            -1.0, 0.0, 0.5, 1.0};
        long specialCases = 0, specialFail = 0;
        for (double dist : disturbances) {
            for (double sup : supports) {
                SuccessionState a = new SuccessionState();
                SuccessionState b = new SuccessionState();
                SuccessionModel.Transition rt = SuccessionModel.update(a, dist, sup, 4L);
                SuccessionModel.Transition ot = updateOracle(b, dist, sup, 4L, 4, DtMode.PRODUCTION, false);
                out.updateCalls++;
                out.branches.merge(rt, 1L, Long::sum);
                specialCases++;
                String mismatch = compareStates(a, b);
                if (rt != ot || mismatch != null) {
                    specialFail++;
                    out.failures++;
                    out.failureDetails.add("special dist=" + dist + " support=" + sup
                        + " branch " + rt + "/" + ot + " " + mismatch);
                }
                if (!Double.isFinite(dist) || dist < 0 || !Double.isFinite(sup)) {
                    out.specialRows.add(new String[]{
                        Double.toString(dist), Double.toString(sup), rt.name(),
                        Double.toString(a.history()), Double.toString(a.degradationProgress()),
                        a.stage().name(), mismatch == null && rt == ot ? "PASS" : "FAIL"
                    });
                }
            }
        }
        out.structuredRows.add(row("NONFINITE_INPUT_MATRIX", specialCases, specialFail,
            "NaN/±Inf/negative disturbance and support; exact real-vs-transcription match"));

        // Deterministic randomized fuzz, production dt/no latency compared to real.
        for (int seed = 1; seed <= 16; seed++) {
            SplittableRandom rnd = new SplittableRandom(1000L + seed);
            String[] presets = {"HEALTHY", "D1_EARLY", "D2_DEGRADED", "D3_SEVERE",
                "D4_FRACTURED", "RECOVERY_PARTIAL", "HIGH_H"};
            String preset = presets[seed % presets.length];
            SuccessionState real = newState(preset);
            SuccessionState sim = newState(preset);
            long tick = 0;
            long seedFailures = 0;
            long seedCalls = 0;
            for (int i = 0; i < 2000; i++) {
                int[] deltas = {0, 1, 2, 3, 4, 4, 4, 8, 16, 64};
                tick += deltas[rnd.nextInt(deltas.length)];
                double dist;
                int kind = rnd.nextInt(100);
                if (kind < 8) {
                    double[] special = {Double.NaN, Double.POSITIVE_INFINITY,
                        Double.NEGATIVE_INFINITY, -1.0};
                    dist = special[rnd.nextInt(special.length)];
                } else if (kind < 50) {
                    dist = 0.0;
                } else {
                    dist = rnd.nextDouble() * 2.5;
                }
                double sup;
                int skind = rnd.nextInt(100);
                if (skind < 5) {
                    double[] special = {Double.NaN, Double.POSITIVE_INFINITY,
                        Double.NEGATIVE_INFINITY, -0.5};
                    sup = special[rnd.nextInt(special.length)];
                } else if (skind < 20) {
                    sup = 0.0;
                } else {
                    sup = rnd.nextDouble();
                }
                SuccessionModel.Transition rt = SuccessionModel.update(real, dist, sup, tick);
                SuccessionModel.Transition ot = updateOracle(sim, dist, sup, tick, 4,
                    DtMode.PRODUCTION, false);
                seedCalls++;
                out.updateCalls++;
                out.branches.merge(rt, 1L, Long::sum);
                String mismatch = compareStates(real, sim);
                if (rt != ot || mismatch != null) {
                    seedFailures++;
                    out.failures++;
                    if (out.failureDetails.size() < 30) {
                        out.failureDetails.add("fuzz seed " + seed + " step " + i + ": branch "
                            + rt + "/" + ot + " " + mismatch);
                    }
                }
            }
            out.fuzzRows.add(new String[]{Integer.toString(seed), preset,
                Long.toString(seedCalls), Long.toString(seedFailures)});
        }

        // Backward/equal tick robustness fuzz.
        SplittableRandom backRnd = new SplittableRandom(9090L);
        SuccessionState backRe = new SuccessionState();
        SuccessionState backSi = new SuccessionState();
        long backTick = 10000;
        long backFail = 0;
        for (int i = 0; i < 600; i++) {
            int delta = backRnd.nextInt(21) - 10;
            backTick = Math.max(0, backTick + delta);
            double dist = backRnd.nextInt(4) == 0 ? 0.2 : 0.0;
            double sup = backRnd.nextDouble();
            SuccessionModel.Transition rt = SuccessionModel.update(backRe, dist, sup, backTick);
            SuccessionModel.Transition ot = updateOracle(backSi, dist, sup, backTick, 4,
                DtMode.PRODUCTION, false);
            out.updateCalls++;
            out.branches.merge(rt, 1L, Long::sum);
            String mismatch = compareStates(backRe, backSi);
            if (rt != ot || mismatch != null) backFail++;
        }
        if (backFail > 0) out.failures += backFail;
        out.fuzzRows.add(new String[]{"backward-ticks", "HEALTHY", "600", Long.toString(backFail)});

        // Diagnostic variant self-checks (PHY dt and wired latency have no production oracle).
        checkVariants(out);

        if (out.branches.getOrDefault(SuccessionModel.Transition.DEGRADE, 0L) == 0
            || out.branches.getOrDefault(SuccessionModel.Transition.RECOVER, 0L) == 0
            || out.branches.getOrDefault(SuccessionModel.Transition.HOLD, 0L) == 0
            || out.branches.getOrDefault(SuccessionModel.Transition.MATURE, 0L) == 0
            || out.branches.getOrDefault(SuccessionModel.Transition.NULL_STATE, 0L) == 0) {
            out.failures++;
            out.failureDetails.add("Branch coverage incomplete: " + out.branches);
        }
        return out;
    }

    private static void structured(Validation out, String name, SuccessionState template, int steps, int cadence) {
        if (template == null) {
            SuccessionModel.Transition rt = SuccessionModel.update(null, 1.0, 1.0, 4L);
            SuccessionModel.Transition ot = updateOracle(null, 1.0, 1.0, 4L, cadence,
                DtMode.PRODUCTION, false);
            out.updateCalls++;
            out.branches.merge(rt, 1L, Long::sum);
            long fail = rt == ot && rt == SuccessionModel.Transition.NULL_STATE ? 0 : 1;
            if (fail > 0) out.failures++;
            out.structuredRows.add(row(name, 1, fail, "null state returns NULL_STATE"));
            return;
        }
        SuccessionState real = template.copy();
        SuccessionState sim = template.copy();
        SuccessionState templateNull = new SuccessionState();
        // For copy()/fromNbt equivalence, reset both sides from NBT so no shared object state exists.
        real = SuccessionState.fromNbt(template.toNbt());
        sim = SuccessionState.fromNbt(template.toNbt());
        long failures = 0;
        long tick = 0;
        for (int i = 0; i < steps; i++) {
            int[] deltas = {4, 4, 4, 16, 1, 0, 8, 64};
            tick += deltas[i % deltas.length];
            double dist = 0.0;
            if (i % 7 == 0) dist = FORESTRY_UNIT;
            if (i % 11 == 0) dist = 0.8;
            if (i % 19 == 0) dist = Double.NaN;
            double sup = (i % 5 == 0) ? 1.0 : ((i % 3 == 0) ? 0.5 : 0.0);
            SuccessionModel.Transition rt = SuccessionModel.update(real, dist, sup, tick);
            SuccessionModel.Transition ot = updateOracle(sim, dist, sup, tick, cadence,
                DtMode.PRODUCTION, false);
            out.updateCalls++;
            out.branches.merge(rt, 1L, Long::sum);
            String mismatch = compareStates(real, sim);
            if (rt != ot || mismatch != null) {
                failures++;
                out.failures++;
                if (out.failureDetails.size() < 30) {
                    out.failureDetails.add(name + " step " + i + ": branch " + rt + "/" + ot
                        + " " + mismatch);
                }
            }
        }
        out.structuredRows.add(row(name, steps, failures, "production-dt/no-latency exact match"));
    }

    private static void structuredSingle(Validation out, String name, SuccessionState template,
                                         double dist, double sup, long tick) {
        SuccessionState real = template.copy();
        SuccessionState sim = template.copy();
        SuccessionModel.Transition rt = SuccessionModel.update(real, dist, sup, tick);
        SuccessionModel.Transition ot = updateOracle(sim, dist, sup, tick, 4, DtMode.PRODUCTION, false);
        out.updateCalls++;
        out.branches.merge(rt, 1L, Long::sum);
        String mismatch = compareStates(real, sim);
        long fail = (rt != ot || mismatch != null) ? 1 : 0;
        if (fail > 0) {
            out.failures++;
            out.failureDetails.add(name + ": " + rt + "/" + ot + " " + mismatch);
        }
        out.structuredRows.add(row(name, 1, fail, "forced " + rt.name()));
    }

    private static long[] runTrace(Validation out, String name, SuccessionState real, SuccessionState sim,
                                   long[] ticks, double[] dists, double[] supports) {
        long failures = 0;
        for (int i = 0; i < ticks.length; i++) {
            SuccessionModel.Transition rt = SuccessionModel.update(real, dists[i], supports[i], ticks[i]);
            SuccessionModel.Transition ot = updateOracle(sim, dists[i], supports[i], ticks[i], 4,
                DtMode.PRODUCTION, false);
            out.updateCalls++;
            out.branches.merge(rt, 1L, Long::sum);
            String mismatch = compareStates(real, sim);
            if (rt != ot || mismatch != null) {
                failures++;
                out.failures++;
                if (out.failureDetails.size() < 30) {
                    out.failureDetails.add(name + " step " + i + ": branch " + rt + "/" + ot
                        + " " + mismatch);
                }
            }
        }
        return new long[]{ticks.length, failures};
    }


    private static SuccessionModel.Stage rawDegradationStage(double p) {
        if (p >= 4.0) return SuccessionModel.Stage.FRACTURED;
        if (p >= 3.0) return SuccessionModel.Stage.SEVERELY_DEGRADED;
        if (p >= 2.0) return SuccessionModel.Stage.DEGRADED;
        if (p >= 1.0) return SuccessionModel.Stage.EARLY_DISTURBANCE;
        return SuccessionModel.Stage.HEALTHY;
    }

    private static SuccessionModel.Stage rawRecoveryStage(double p) {
        if (p >= 3.0) return SuccessionModel.Stage.MATURE_RECOVERY;
        if (p >= 2.0) return SuccessionModel.Stage.ESTABLISHED_RECOVERY;
        if (p >= 1.0) return SuccessionModel.Stage.DEVELOPING_RECOVERY;
        return SuccessionModel.Stage.EARLY_RECOVERY;
    }

    private static SuccessionModel.Stage expectedDegradationStage(double p, SuccessionModel.Stage prev) {
        SuccessionModel.Stage raw = rawDegradationStage(p);
        if (prev == null || prev.family() != SuccessionModel.Family.DEGRADATION) return raw;
        if (raw.index() >= prev.index()) return raw;
        return p >= prev.index() - SuccessionModel.STAGE_HYSTERESIS ? prev : raw;
    }

    private static SuccessionModel.Stage expectedRecoveryStage(double p, SuccessionModel.Stage prev) {
        SuccessionModel.Stage raw = rawRecoveryStage(p);
        if (prev == null || prev.family() != SuccessionModel.Family.RECOVERY) return raw;
        if (raw.index() >= prev.index()) return raw;
        return p >= prev.index() - SuccessionModel.STAGE_HYSTERESIS ? prev : raw;
    }

    private static void checkVariants(Validation out) {
        // 1) Corrected production dt equals physical elapsed time at every positive interval.
        for (long dtTicks : new long[]{1, 4, 16, 64}) {
            SuccessionState prod = new SuccessionState();
            SuccessionState phy = new SuccessionState();
            prod.setHistory(1.0); prod.setHistoryUpdateTick(0);
            phy.setHistory(1.0); phy.setHistoryUpdateTick(0);
            updateOracle(prod, 0.0, 0.0, dtTicks, (int) dtTicks, DtMode.PRODUCTION, false);
            updateOracle(phy, 0.0, 0.0, dtTicks, (int) dtTicks, DtMode.PHYSICAL, false);
            double expPhy = Math.exp(-(dtTicks / 20.0) / 90.0);
            boolean ok = Math.abs(prod.history() - expPhy) < 1e-14
                && Math.abs(phy.history() - expPhy) < 1e-14
                && prod.history() == phy.history();
            if (!ok) out.failures++;
            out.variantChecks.add(new String[]{Long.toString(dtTicks),
                "prod_dt=" + (dtTicks / 20.0), "physical_dt=" + (dtTicks / 20.0),
                Double.toString(prod.history()), Double.toString(phy.history()),
                ok ? "PASS" : "FAIL"});
        }

        // 2) Wired latency predicate holds recovery until quiet >= 300 + round(250*D).
        SuccessionState lat = newState("D1_EARLY");
        SuccessionModel.Transition early = updateOracle(lat, 0.0, 1.0, 400L, 4,
            DtMode.PRODUCTION, true);
        boolean earlyOk = early == SuccessionModel.Transition.HOLD
            && Math.abs(lat.degradationProgress() - 1.0) < 1e-12;
        SuccessionState lat2 = newState("D1_EARLY");
        SuccessionModel.Transition late = updateOracle(lat2, 0.0, 1.0, 600L, 4,
            DtMode.PRODUCTION, true);
        boolean lateOk = late == SuccessionModel.Transition.RECOVER
            && lat2.degradationProgress() < 1.0;
        SuccessionState nolat = newState("D1_EARLY");
        SuccessionModel.Transition immediate = updateOracle(nolat, 0.0, 1.0, 4L, 4,
            DtMode.PRODUCTION, false);
        boolean noLatOk = immediate == SuccessionModel.Transition.RECOVER;
        boolean okay = earlyOk && lateOk && noLatOk;
        if (!okay) out.failures++;
        out.variantChecks.add(new String[]{"latency_D1", "tick400/HOLD", "tick600/RECOVER",
            "quiet400_required550", "quiet600>=550", okay ? "PASS" : "FAIL"});
    }

    private static String compareStates(SuccessionState a, SuccessionState b) {
        if (a.stage() != b.stage()) return "stage " + a.stage() + " != " + b.stage();
        String[] names = {"D", "R", "H", "ground", "vegetation", "regeneration", "stability", "soil"};
        double[] va = {a.degradationProgress(), a.recoveryProgress(), a.history(),
            a.groundDisturbance(), a.vegetationCondition(), a.regenerationPotential(),
            a.ecologicalStability(), a.soilMaturity()};
        double[] vb = {b.degradationProgress(), b.recoveryProgress(), b.history(),
            b.groundDisturbance(), b.vegetationCondition(), b.regenerationPotential(),
            b.ecologicalStability(), b.soilMaturity()};
        for (int i = 0; i < names.length; i++) {
            if (Double.doubleToLongBits(va[i]) != Double.doubleToLongBits(vb[i])) {
                return names[i] + " " + va[i] + " != " + vb[i];
            }
        }
        if (a.lastSuccessionUpdate() != b.lastSuccessionUpdate()) return "lastSuccessionUpdate";
        if (a.lastDisturbanceTick() != b.lastDisturbanceTick()) return "lastDisturbanceTick";
        if (a.historyUpdateTick() != b.historyUpdateTick()) return "historyUpdateTick";
        return null;
    }

    private static long[] rowStats(Validation out) {
        return new long[]{out.updateCalls, out.failures};
    }

    private static String[] row(String name, long updates, long failures, String note) {
        return new String[]{name, Long.toString(updates), Long.toString(failures), note};
    }

    private static double[] fill(int n, double v) {
        double[] a = new double[n];
        java.util.Arrays.fill(a, v);
        return a;
    }

    // ---------------------------------------------------------------------------------------------
    // Output writers.
    // ---------------------------------------------------------------------------------------------

    private static void writeValidation(Path dir, Validation v) throws IOException {
        try (BufferedWriter w = Files.newBufferedWriter(dir.resolve("branch_coverage.csv"), StandardCharsets.UTF_8)) {
            w.write("branch,count\n");
            for (SuccessionModel.Transition t : SuccessionModel.Transition.values()) {
                w.write(t.name() + "," + v.branches.getOrDefault(t, 0L) + "\n");
            }
        }
        try (BufferedWriter w = Files.newBufferedWriter(dir.resolve("structured_cases.csv"), StandardCharsets.UTF_8)) {
            w.write("case,update_calls,failures,note\n");
            for (String[] r : v.structuredRows) w.write(csv(r) + "\n");
        }
        try (BufferedWriter w = Files.newBufferedWriter(dir.resolve("randomized_fuzz.csv"), StandardCharsets.UTF_8)) {
            w.write("seed,start_preset,steps,failures\n");
            for (String[] r : v.fuzzRows) w.write(csv(r) + "\n");
        }
        try (BufferedWriter w = Files.newBufferedWriter(dir.resolve("special_inputs.csv"), StandardCharsets.UTF_8)) {
            w.write("disturbance,support,real_transition,H_after,D_after,stage_after,match\n");
            for (String[] r : v.specialRows) w.write(csv(r) + "\n");
        }
        try (BufferedWriter w = Files.newBufferedWriter(dir.resolve("variant_self_checks.csv"), StandardCharsets.UTF_8)) {
            w.write("check,detail1,detail2,detail3,detail4,result\n");
            for (String[] r : v.variantChecks) w.write(csv(r) + "\n");
        }

        StringBuilder sb = new StringBuilder();
        sb.append("# Validation Report — independent transcription vs production `SuccessionModel.update`\n\n");
        sb.append("- Production source: `src/main/java/com/utdmod/ecology/SuccessionModel.java` (Decision A corrected physical dt, Decision B latency retired)\n");
        sb.append("- Validation scope: corrected production `dt` expression (`dtTicks / 20`, fallback `NOMINAL_DT`), latency **not** active\n");
        sb.append("- Compared fields: stage, D, R, H, ground, vegetation, regeneration, stability, soilMaturity, lastSuccessionUpdate, lastDisturbanceTick, historyUpdateTick, and returned transition\n");
        sb.append("- Comparison is bit-exact for all doubles (`Double.doubleToLongBits`)\n\n");
        sb.append("## Summary\n\n");
        sb.append("| Metric | Value |\n|---|---:|\n");
        sb.append("| Total update calls validated | ").append(v.updateCalls).append(" |\n");
        sb.append("| Failures | ").append(v.failures).append(" |\n");
        sb.append("| Result | ").append(v.failures == 0 ? "**PASS**" : "**FAIL**").append(" |\n");
        sb.append("| Healthy completion path exercised | ").append(v.completionHealthy).append(" |\n");
        sb.append("| MATURE_RECOVERY completion (D retained) exercised | ").append(v.completionMatureRecovery).append(" |\n");
        sb.append("| Hysteresis mapping probes | ").append(v.hysteresisChecks).append(" |\n");
        sb.append("| Clamp boundary checks | ").append(v.clampBoundaryChecks).append(" |\n\n");

        sb.append("## Branch coverage (production-dt oracle)\n\n");
        sb.append("| Transition | Count |\n|---|---:|\n");
        for (SuccessionModel.Transition t : SuccessionModel.Transition.values()) {
            sb.append("| ").append(t.name()).append(" | ")
              .append(v.branches.getOrDefault(t, 0L)).append(" |\n");
        }
        sb.append("\nNote: `HOLD` includes both q-saturated and support=0/dormant paths. The post-branch block at\n");
        sb.append("`SuccessionModel.java:426-429` is unreachable in every reachable state (its condition is the\n");
        sb.append("exact complement of the preceding `else if` at :408); validation confirms no observable\n");
        sb.append("difference and the oracle omits it.\n\n");

        sb.append("## Structured cases\n\n");
        sb.append("| Case | Update calls | Failures | Note |\n|---|---:|---:|---|\n");
        for (String[] r : v.structuredRows) {
            sb.append("| ").append(r[0]).append(" | ").append(r[1]).append(" | ").append(r[2])
              .append(" | ").append(r[3]).append(" |\n");
        }

        sb.append("\n## Randomized fuzz\n\n");
        sb.append("| Seed / trace | Start preset | Steps | Failures |\n|---|---|---:|---:|\n");
        for (String[] r : v.fuzzRows) {
            sb.append("| ").append(r[0]).append(" | ").append(r[1]).append(" | ").append(r[2])
              .append(" | ").append(r[3]).append(" |\n");
        }

        sb.append("\n## Non-finite / invalid input observations (real production update)\n\n");
        sb.append("| Disturbance | Support | Transition | H after | D after | Stage after | Match oracle |\n");
        sb.append("|---|---|---|---:|---:|---|---|\n");
        for (String[] r : v.specialRows) {
            sb.append("| ").append(r[0]).append(" | ").append(r[1]).append(" | ").append(r[2])
              .append(" | ").append(f6(Double.parseDouble(r[3]))).append(" | ")
              .append(f6(Double.parseDouble(r[4]))).append(" | ").append(r[5])
              .append(" | ").append(r[6]).append(" |\n");
        }
        sb.append("\nObservations:\n\n");
        sb.append("- `disturbance=NaN` makes `b` NaN before the later `sanitize`; `clamp(NaN,0,1)` returns `0`, so **H is reset to 0** and no degradation occurs (`energy` sanitises to 0). The transcription matches this exactly.\n");
        sb.append("- `disturbance=+Infinity` makes `b=1`; no degradation occurs because `sanitize` maps non-finite energy to 0, but **H jumps to `a`** (near 1). The transcription matches this exactly.\n");
        sb.append("- Negative disturbance reduces `b` below 0, can reduce H before clamping, and applies no degradation because `energy` sanitises to 0. The transcription matches this exactly.\n");
        sb.append("- Non-finite `recoverySupport` sanitises to 0 and holds recovery; the transcription matches this exactly.\n");
        sb.append("- These are robustness/semantic observations about the existing model, not proposed changes.\n");

        sb.append("\n## Diagnostic variant self-checks (corrected production dt == physical; retired latency counterfactual)\n\n");
        sb.append("| Check | Detail 1 | Detail 2 | Detail 3 | Detail 4 | Result |\n");
        sb.append("|---|---|---|---|---|---|\n");
        for (String[] r : v.variantChecks) {
            sb.append("|");
            for (String cell : r) sb.append(" ").append(cell).append(" |");
            sb.append("\n");
        }

        if (!v.failureDetails.isEmpty()) {
            sb.append("\n## Failure details (first 30)\n\n");
            for (String f : v.failureDetails) sb.append("- ").append(f).append("\n");
        }
        Files.writeString(dir.resolve("VALIDATION_REPORT.md"), sb.toString(), StandardCharsets.UTF_8);
    }

    private static void writeRunCsv(Path path, List<Result> results) throws IOException {
        try (BufferedWriter w = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            w.write("suite,scenario_id,protocol,variant,dt_mode,latency,rate_tps,on_s,quiet_s,support,"
                + "cadence_ticks,physical_step_s,start_state,impulse_trees,on_cycle_s,off_cycle_s,"
                + "burst_period_s,burst_trees,requested_trees,applied_energy,delivery_steps,"
                + "first_delivery_tick,energy_at_first_delivery,maxD,t_early_s,t_degraded_s,"
                + "t_severe_s,t_fractured_s,D_at_stop,H_at_stop,R_at_stop,stability_at_stop,"
                + "stage_at_stop,recovery_onset_s,t_healthy_s,H_plus10,H_plus30,H_plus60,H_plus120,"
                + "H_plus300,finalD,finalH,finalR,finalStability,finalStage,"
                + "degrade_steps,recover_steps,hold_steps,mature_steps\n");
            for (Result r : results) {
                Scenario s = r.sc;
                String[] f = {
                    s.suite, s.id, s.protocol, r.variant.id, r.variant.dtMode.name(),
                    Boolean.toString(r.variant.latency), f4(s.rate), f2(s.onSec), f2(s.quietSec),
                    f2(s.support), Integer.toString(s.cadenceTicks), f4(r.physicalStepSec),
                    s.startState, f2(s.impulseTrees), f2(s.onCycleSec), f2(s.offCycleSec),
                    f2(s.burstPeriodSec), f2(s.burstTrees), f2(r.requestedTrees), f6(r.appliedEnergy),
                    Integer.toString(r.deliverySteps), Long.toString(r.firstDeliveryTick),
                    f6(r.energyAtFirstDelivery), f6(r.maxD), f4(r.tEarly), f4(r.tDegraded),
                    f4(r.tSevere), f4(r.tFractured), f6(r.dAtStop), f6(r.hAtStop), f6(r.rAtStop),
                    f6(r.sAtStop), r.stageAtStop, f4(r.recoveryOnset), f4(r.tHealthy),
                    f6(r.hAfter10), f6(r.hAfter30), f6(r.hAfter60), f6(r.hAfter120), f6(r.hAfter300),
                    f6(r.finalD), f6(r.finalH), f6(r.finalR), f6(r.finalStageStability),
                    r.finalStage, Long.toString(r.degradeSteps), Long.toString(r.recoverSteps),
                    Long.toString(r.holdSteps), Long.toString(r.matureSteps)
                };
                w.write(String.join(",", f));
                w.write('\n');
            }
        }
    }

    private static void writeTimingCsv(Path path, List<Result> results) throws IOException {
        try (BufferedWriter w = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            w.write("scenario_id,variant,first_delivery_tick,first_delivery_s,energy_at_first,"
                + "delivery_steps,requested_trees,applied_energy,maxD,t_early_s,finalD,finalH,finalStage\n");
            for (Result r : results) {
                w.write(String.join(",",
                    r.sc.id, r.variant.id, Long.toString(r.firstDeliveryTick),
                    f4(r.firstDeliveryTick / TPS), f6(r.energyAtFirstDelivery),
                    Integer.toString(r.deliverySteps), f2(r.requestedTrees), f6(r.appliedEnergy),
                    f6(r.maxD), f4(r.tEarly), f6(r.finalD), f6(r.finalH), r.finalStage));
                w.write('\n');
            }
        }
    }

    private static void writeSummary(Path path, Properties props, Validation val,
                                     List<Result> all, List<Result> onset, List<Result> timing) throws IOException {
        StringBuilder sb = new StringBuilder();
        sb.append("# Independent Cross-Audit Succession Simulation — Generated Summary\n\n");
        sb.append("Generated by `CrossAuditSuccessionSim`. All numbers are deterministic outputs of the real recurrence transcription.\n\n");
        sb.append("- Transcription validation: **").append(val.failures == 0 ? "PASS" : "FAIL")
          .append("** (").append(val.updateCalls).append(" update calls, ")
          .append(val.failures).append(" failures)\n");
        sb.append("- Configs: `CUR` = corrected production dt (`dtTicks/20`, physical), `PHY` = physical dt (`dtTicks/20`), `+LAT` = diagnostic retired-latency counterfactual (not in production).\n");
        sb.append("- Event energy: one forestry tree = `1/6`, capped at `MAX_PER_STEP=2.0` per update step.\n");
        sb.append("- `tEarly/tDegraded/tSevere/tFractured` are seconds from simulation start; `recoveryOnset/tHealthy` are seconds after disturbance stop.\n");
        sb.append("- H@stop is measured at the first update at/after `on_s`.\n\n");

        // Core table.
        sb.append("## 1. Core — 0.14 trees/s for 600 s, then 1800 s quiet\n\n");
        sb.append("| Config | tEarly | tDegraded | tSevere | tFractured | D@stop | H@stop | R@stop | S@stop | stage@stop | Recovery onset | tHealthy | final D | final H | final stage |\n");
        sb.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---|\n");
        for (Result r : filter(all, "core")) {
            sb.append("| ").append(r.sc.id).append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded)).append(" | ").append(sec(r.tSevere))
              .append(" | ").append(sec(r.tFractured)).append(" | ").append(f4(r.dAtStop))
              .append(" | ").append(f4(r.hAtStop)).append(" | ").append(f4(r.rAtStop))
              .append(" | ").append(f4(r.sAtStop)).append(" | ").append(r.stageAtStop)
              .append(" | ").append(sec(r.recoveryOnset)).append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(f4(r.finalD)).append(" | ").append(f4(r.finalH))
              .append(" | ").append(r.finalStage).append(" |\n");
        }

        // Onset thresholds.
        sb.append("\n## 2. Bisection onset thresholds (600 s on + 1800 s quiet, cadence 4 ticks)\n\n");
        sb.append("| Config | Target | Threshold (trees/s) |\n|---|---|---:|\n");
        for (Result r : onset) {
            sb.append("| ").append(r.variant.id).append(" | ").append(r.sc.id.replace("ONSET-", ""))
              .append(" | ").append(Double.isNaN(r.sc.rate) ? "not reached" : f6(r.sc.rate)).append(" |\n");
        }
        // We stored rate on scenario
        // Rebuild table with scenario rate (the probe's final rate).
        // (The above uses rate field; bisection assigns it below in a patched path.)
        // Actually onset results are built with scenario.rate not set in runThresholdScenario; fix by
        // not relying on it: rate is read from threshold probe? See ensureOnsetRates(). We set below.

        // Rates sweep summary selected.
        sb.append("\n## 3. Rate sweep — 600 s on + 1800 s quiet, cadence 4 ticks\n\n");
        sb.append("| Rate | Config | maxD | tEarly | tDegraded | tSevere | tFractured | H@stop | Recovery onset | tHealthy | final stage |\n");
        sb.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : filter(all, "rate_sweep")) {
            sb.append("| ").append(f3(r.sc.rate)).append(" | ").append(r.variant.id)
              .append(" | ").append(f4(r.maxD)).append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded)).append(" | ").append(sec(r.tSevere))
              .append(" | ").append(sec(r.tFractured)).append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset)).append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(r.finalStage).append(" |\n");
        }

        sb.append("\n## 4. Long-run sustained equilibrium (3600 s, no quiet)\n\n");
        sb.append("| Rate | Config | final D | final H | final R | final stability | final stage | maxD |\n");
        sb.append("|---:|---|---:|---:|---:|---:|---|---:|\n");
        for (Result r : filter(all, "equilibrium")) {
            sb.append("| ").append(f3(r.sc.rate)).append(" | ").append(r.variant.id)
              .append(" | ").append(f4(r.finalD)).append(" | ").append(f4(r.finalH))
              .append(" | ").append(f4(r.finalR)).append(" | ").append(f4(r.finalStageStability))
              .append(" | ").append(r.finalStage).append(" | ").append(f4(r.maxD)).append(" |\n");
        }

        sb.append("\n## 5. Cadence sensitivity (0.14 trees/s, 600 s on + 1800 s quiet)\n\n");
        sb.append("Minecraft is 20 TPS. A region round-robin revisit every `4R` ticks has physical interval `(4R)/20` s; corrected production computes `dt = (4R)/20 = physical`.\n\n");
        sb.append("| Cadence ticks | Physical step (s) | Config | Production dt | Physical dt | tEarly | maxD | H@stop | Recovery onset | tHealthy | final stage |\n");
        sb.append("|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : filter(all, "cadence")) {
            double prodDt = r.sc.cadenceTicks / TPS;
            double phyDt = r.sc.cadenceTicks / TPS;
            sb.append("| ").append(r.sc.cadenceTicks).append(" | ").append(f2(r.physicalStepSec))
              .append(" | ").append(r.variant.id).append(" | ").append(f2(prodDt))
              .append(" | ").append(f2(phyDt)).append(" | ").append(sec(r.tEarly))
              .append(" | ").append(f4(r.maxD)).append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset)).append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(r.finalStage).append(" |\n");
        }

        sb.append("\n## 6. Starting-state sensitivity\n\n");
        sb.append("### 6a. No new disturbance, support=1, 1800 s\n\n");
        sb.append("| Preset | Config | start D | start H | maxD | Recovery onset | tHealthy | final D | final R | final H | final stage |\n");
        sb.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n");
        Map<String, Result> quietBy = new LinkedHashMap<>();
        for (Result r : filter(all, "starting_state_quiet")) quietBy.put(r.sc.id, r);
        for (Result r : filter(all, "starting_state_quiet")) {
            sb.append("| ").append(r.sc.startState).append(" | ").append(r.variant.id)
              .append(" | ").append(startD(r.sc.startState)).append(" | ").append(startH(r.sc.startState))
              .append(" | ").append(f4(r.maxD)).append(" | ").append(sec(r.recoveryOnset))
              .append(" | ").append(sec(r.tHealthy)).append(" | ").append(f4(r.finalD))
              .append(" | ").append(f4(r.finalR)).append(" | ").append(f4(r.finalH))
              .append(" | ").append(r.finalStage).append(" |\n");
        }
        sb.append("\n### 6b. 0.10 trees/s for 600 s + 1800 s quiet\n\n");
        sb.append("| Preset | Config | maxD | tEarly | tDegraded | tFractured | final D | final H | final stage |\n|---|---|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : filter(all, "starting_state_stress")) {
            sb.append("| ").append(r.sc.startState).append(" | ").append(r.variant.id)
              .append(" | ").append(f4(r.maxD)).append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded)).append(" | ").append(sec(r.tFractured))
              .append(" | ").append(f4(r.finalD)).append(" | ").append(f4(r.finalH))
              .append(" | ").append(r.finalStage).append(" |\n");
        }

        sb.append("\n## 7. Equal-total concentrated vs dispersed schedules (84 trees over 600 s)\n\n");
        sb.append("| Schedule | Config | requested trees | applied energy | maxD | tEarly | tFractured | H@stop | tHealthy | final stage |\n");
        sb.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : filter(all, "concentration")) {
            sb.append("| ").append(r.sc.id).append(" | ").append(r.variant.id)
              .append(" | ").append(f2(r.requestedTrees)).append(" | ").append(f3(r.appliedEnergy))
              .append(" | ").append(f4(r.maxD)).append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tFractured)).append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.tHealthy)).append(" | ").append(r.finalStage).append(" |\n");
        }

        sb.append("\n## 8. Intermittent (60 s on/off, 0.14 trees/s, 600 s then 1800 s quiet) and 10-tree impulse\n\n");
        sb.append("| Suite | Config | requested trees | applied energy | maxD | tEarly | tFractured | H@stop | Recovery onset | tHealthy | final stage |\n");
        sb.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (String suite : new String[]{"intermittent", "impulse"}) {
            for (Result r : filter(all, suite)) {
                sb.append("| ").append(suite).append(" | ").append(r.variant.id)
                  .append(" | ").append(f2(r.requestedTrees)).append(" | ").append(f3(r.appliedEnergy))
                  .append(" | ").append(f4(r.maxD)).append(" | ").append(sec(r.tEarly))
                  .append(" | ").append(sec(r.tFractured)).append(" | ").append(f4(r.hAtStop))
                  .append(" | ").append(sec(r.recoveryOnset)).append(" | ").append(sec(r.tHealthy))
                  .append(" | ").append(r.finalStage).append(" |\n");
            }
        }

        sb.append("\n## 9. Event timing / discrete boundaries\n\n");
        sb.append("| Scenario | Config | first delivery tick | first delivery s | energy at first | delivery steps | applied energy | maxD | final D | final H | final stage |\n");
        sb.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : timing) {
            sb.append("| ").append(r.sc.id).append(" | ").append(r.variant.id)
              .append(" | ").append(r.firstDeliveryTick).append(" | ")
              .append(f4(r.firstDeliveryTick / TPS)).append(" | ").append(f4(r.energyAtFirstDelivery))
              .append(" | ").append(r.deliverySteps).append(" | ").append(f4(r.appliedEnergy))
              .append(" | ").append(f4(r.maxD)).append(" | ").append(f4(r.finalD))
              .append(" | ").append(f4(r.finalH)).append(" | ").append(r.finalStage).append(" |\n");
        }

        sb.append("\n## 10. Duration and support grids (CSV: `run_results.csv`)\n\n");
        sb.append("Full rows for `duration`, `support`, `fine_rate`, `event_timing`, `starting_state_*` and all other suites are in `run_results.csv`.\n");
        Files.writeString(path, sb.toString(), StandardCharsets.UTF_8);
    }

    private static List<Result> filter(List<Result> all, String suite) {
        List<Result> out = new ArrayList<>();
        for (Result r : all) if (suite.equals(r.sc.suite)) out.add(r);
        return out;
    }

    private static String startD(String preset) {
        return switch (preset) {
            case "D1_EARLY" -> "1.0";
            case "D2_DEGRADED" -> "2.0";
            case "D3_SEVERE" -> "3.0";
            case "D4_FRACTURED" -> "4.0";
            case "RECOVERY_PARTIAL" -> "1.5";
            case "HIGH_H" -> "2.0";
            default -> "0.0";
        };
    }

    private static String startH(String preset) {
        return preset.equals("HIGH_H") ? "0.8" : "0.0";
    }

    private static String csv(String[] row) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < row.length; i++) {
            if (i > 0) sb.append(',');
            String v = row[i] == null ? "" : row[i];
            if (v.contains(",") || v.contains("\"") || v.contains("\n")) {
                sb.append('"').append(v.replace("\"", "\"\"")).append('"');
            } else sb.append(v);
        }
        return sb.toString();
    }

    private static String sec(double v) {
        return v < 0 ? "—" : String.format(Locale.ROOT, "%.1f", v);
    }

    private static String f0(double v) {
        return v < 0 ? "—" : String.format(Locale.ROOT, "%.0f", v);
    }

    private static String f2(double v) {
        return Double.isNaN(v) ? "—" : String.format(Locale.ROOT, "%.2f", v);
    }

    private static String f3(double v) {
        return Double.isNaN(v) ? "—" : String.format(Locale.ROOT, "%.3f", v);
    }

    private static String f4(double v) {
        return Double.isNaN(v) || v < 0 ? "—" : String.format(Locale.ROOT, "%.4f", v);
    }

    private static String f6(double v) {
        return Double.isNaN(v) || v < 0 ? "—" : String.format(Locale.ROOT, "%.6f", v);
    }
}
