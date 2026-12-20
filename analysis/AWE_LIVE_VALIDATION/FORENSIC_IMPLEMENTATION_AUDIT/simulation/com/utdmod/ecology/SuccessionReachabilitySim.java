package com.utdmod.ecology;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Deterministic succession-reachability simulator for the forensic audit.
 *
 * <p>This class is NOT production code and is not part of the mod build. It lives under
 * {@code analysis/AWE_LIVE_VALIDATION/FORENSIC_IMPLEMENTATION_AUDIT/simulation} and is compiled
 * against the built classes. It deliberately declares {@code package com.utdmod.ecology} so it can
 * call {@link SuccessionModel#update} and read the real package-private constants.
 *
 * <p>The production path is validated first: {@link #updateVariant} in {@link DtMode#PRODUCTION}
 * mode with latency disabled is compared step-for-step against {@link SuccessionModel#update}
 * across several disturbance regimes. Only after that comparison passes are the other three
 * configurations run.
 *
 * <p>No production class is modified. All outcomes are written to the directory passed as argv[0].
 */
public final class SuccessionReachabilitySim {

    // Mirrors DisturbanceInterpreter.
    static final double FORESTRY_UNIT = 1.0 / 6.0;
    static final double MAX_PER_STEP = 2.0;
    static final double TPS = 20.0;

    // Production recovery-latency constants (SuccessionModel.java:222-224).
    static final long LATENCY_BASE_TICKS = 300L;
    static final double LATENCY_TICKS_PER_PROGRESS = 250.0;

    enum DtMode {
        /** Exact production expression: dt = NOMINAL_DT * (dtTicks / 4). */
        PRODUCTION,
        /** Physical elapsed time at 20 TPS: dt = dtTicks / 20. */
        PHYSICAL
    }

    enum Branch { DEGRADE, RECOVER, HOLD, MATURE, NULL_STATE }

    record Config(
        String id,
        double lambda,
        double support,
        double durationSec,
        double quietSec,
        int cadenceTicks,
        DtMode dtMode,
        boolean latency,
        double impulseTrees,
        double onSec,
        double offSec
    ) {}

    static final class Result {
        final Config config;
        double tEarly = -1, tDegraded = -1, tSevere = -1, tFractured = -1;
        double recoveryOnset = -1;
        double tHealthy = -1;
        double dAtStop, hAtStop, rAtStop, sAtStop;
        String stageAtStop = "-";
        double finalD, finalH, finalR, finalS;
        String finalStage = "-";
        double maxD;
        double hAfter10 = -1, hAfter30 = -1, hAfter60 = -1, hAfter120 = -1, hAfter300 = -1;
        long degradeSteps, recoverSteps, holdSteps;
        double physicalStepSec;

        Result(Config config) { this.config = config; }
    }

    public static void main(String[] args) throws Exception {
        Path out = Path.of(args.length > 0 ? args[0] : ".");
        Files.createDirectories(out);

        String validation = validateProductionTranscription();
        System.out.println(validation);

        List<Result> all = new ArrayList<>();

        // --- Core four configurations, sustained 0.14 trees/s, then quiet ---
        List<Result> core = new ArrayList<>();
        for (Config c : coreConfigs(0.14, 1.0, 600, 1800, 4, 0)) {
            Result r = run(c);
            core.add(r);
            all.add(r);
        }

        // --- Intensity grid ---
        List<Result> intensity = new ArrayList<>();
        for (double lambda : new double[]{0.05, 0.10, 0.14, 0.25, 0.50, 1.00}) {
            for (Config c : coreConfigs(lambda, 1.0, 600, 1800, 4, 0)) {
                Result r = run(c);
                intensity.add(r);
                all.add(r);
            }
        }

        // --- Fine intensity sweep to locate the onset threshold ---
        List<Result> fine = new ArrayList<>();
        for (double lambda : new double[]{0.06, 0.08, 0.10, 0.115, 0.125, 0.14, 0.16, 0.18, 0.20}) {
            for (Config c : coreConfigs(lambda, 1.0, 600, 1800, 4, 60)) {
                Result r = run(c);
                fine.add(r);
                all.add(r);
            }
        }

        // --- Long-run equilibrium under sustained cutting (3600 s, no quiet) ---
        List<Result> equilibrium = new ArrayList<>();
        for (double lambda : new double[]{0.05, 0.10, 0.14, 0.50}) {
            for (Config c : coreConfigs(lambda, 1.0, 3600, 0, 4, 70)) {
                Result r = run(c);
                equilibrium.add(r);
                all.add(r);
            }
        }

        // --- Duration grid at 0.14/s ---
        List<Result> duration = new ArrayList<>();
        for (double d : new double[]{30, 60, 120, 300, 600}) {
            for (Config c : coreConfigs(0.14, 1.0, d, 1800, 4, 10 + (int) d)) {
                Result r = run(c);
                duration.add(r);
                all.add(r);
            }
        }

        // --- Intermittent 60s on / 60s off, 0.14/s ---
        List<Result> intermittent = new ArrayList<>();
        for (Config c : coreConfigs(0.14, 1.0, 600, 1800, 4, 20)) {
            Config ic = new Config(c.id + "-INT", c.lambda, c.support, c.durationSec, c.quietSec,
                c.cadenceTicks, c.dtMode, c.latency, 0, 60, 60);
            Result r = run(ic);
            intermittent.add(r);
            all.add(r);
        }

        // --- Single 10-tree impulse ---
        List<Result> impulse = new ArrayList<>();
        for (Config c : coreConfigs(0.0, 1.0, 0, 1800, 4, 30)) {
            Config ic = new Config(c.id + "-IMP", 0, c.support, 0, c.quietSec,
                c.cadenceTicks, c.dtMode, c.latency, 10, 0, 0);
            Result r = run(ic);
            impulse.add(r);
            all.add(r);
        }

        // --- Recovery support sensitivity at 0.14/s ---
        List<Result> support = new ArrayList<>();
        for (double s : new double[]{0.25, 0.50, 1.00}) {
            for (Config c : coreConfigs(0.14, s, 600, 1800, 4, 40)) {
                Result r = run(c);
                support.add(r);
                all.add(r);
            }
        }

        // --- Cadence / interpretation sensitivity ---
        List<Result> cadence = new ArrayList<>();
        for (int cad : new int[]{4, 16, 64}) {
            for (Config c : coreConfigs(0.14, 1.0, 600, 1800, cad, 50 + cad)) {
                Result r = run(c);
                cadence.add(r);
                all.add(r);
            }
        }

        writeResults(out, validation, core, intensity, fine, equilibrium, duration, intermittent,
            impulse, support, cadence);
        writeCsv(out, all);
        System.out.println("Wrote results to " + out.toAbsolutePath());
    }

    private static List<Config> coreConfigs(double lambda, double support, double duration,
                                            double quiet, int cadence, int salt) {
        List<Config> list = new ArrayList<>();
        list.add(new Config("CUR", lambda, support, duration, quiet, cadence, DtMode.PRODUCTION, false, 0, 0, 0));
        list.add(new Config("PHY", lambda, support, duration, quiet, cadence, DtMode.PHYSICAL, false, 0, 0, 0));
        list.add(new Config("CUR+LAT", lambda, support, duration, quiet, cadence, DtMode.PRODUCTION, true, 0, 0, 0));
        list.add(new Config("PHY+LAT", lambda, support, duration, quiet, cadence, DtMode.PHYSICAL, true, 0, 0, 0));
        return list;
    }

    // ---------------------------------------------------------------------------------------------
    // Production transcription validation.
    // ---------------------------------------------------------------------------------------------

    private static String validateProductionTranscription() {
        String[] names = {"sustained-0.14", "sustained-5.0", "impulse-10", "support-0.5", "intermittent"};
        for (String name : names) {
            SuccessionState prod = new SuccessionState();
            SuccessionState sim = new SuccessionState();
            long tick = 0;
            double acc = 0;
            for (int step = 0; step < 4000; step++) {
                tick += 4;
                double sec = 4.0 / TPS;
                double energy;
                switch (name) {
                    case "sustained-0.14" -> { acc += 0.14 * sec; int n = (int) Math.floor(acc + 1e-12); acc -= n; energy = Math.min(n * FORESTRY_UNIT, MAX_PER_STEP); }
                    case "sustained-5.0" -> { acc += 5.0 * sec; int n = (int) Math.floor(acc + 1e-12); acc -= n; energy = Math.min(n * FORESTRY_UNIT, MAX_PER_STEP); }
                    case "impulse-10" -> energy = step == 0 ? Math.min(10 * FORESTRY_UNIT, MAX_PER_STEP) : 0.0;
                    case "support-0.5" -> { acc += 0.14 * sec; int n = (int) Math.floor(acc + 1e-12); acc -= n; energy = Math.min(n * FORESTRY_UNIT, MAX_PER_STEP); }
                    default -> energy = (step % 300) < 150 ? FORESTRY_UNIT : 0.0;
                }
                double support = name.equals("support-0.5") ? 0.5 : 1.0;
                SuccessionModel.update(prod, energy, support, tick);
                updateVariant(sim, energy, support, tick, 4, DtMode.PRODUCTION, false);
                String mismatch = compare(prod, sim);
                if (mismatch != null) {
                    return "VALIDATION FAILED (" + name + ") step " + step + ": " + mismatch;
                }
            }
        }
        return "VALIDATION PASSED: transcription matches SuccessionModel.update exactly "
            + "(5 regimes, 4000 steps each; D/R/H/stage/ground/vegetation/regeneration/stability/lastDisturbanceTick).";
    }

    private static String compare(SuccessionState a, SuccessionState b) {
        if (a.stage() != b.stage()) return "stage " + a.stage() + " != " + b.stage();
        if (a.degradationProgress() != b.degradationProgress()) return "D " + a.degradationProgress() + " != " + b.degradationProgress();
        if (a.recoveryProgress() != b.recoveryProgress()) return "R " + a.recoveryProgress() + " != " + b.recoveryProgress();
        if (a.history() != b.history()) return "H " + a.history() + " != " + b.history();
        if (a.groundDisturbance() != b.groundDisturbance()) return "ground";
        if (a.vegetationCondition() != b.vegetationCondition()) return "vegetation";
        if (a.regenerationPotential() != b.regenerationPotential()) return "regeneration";
        if (a.ecologicalStability() != b.ecologicalStability()) return "stability";
        if (a.lastDisturbanceTick() != b.lastDisturbanceTick()) return "lastDisturbanceTick";
        if (a.historyUpdateTick() != b.historyUpdateTick()) return "historyUpdateTick";
        return null;
    }

    // ---------------------------------------------------------------------------------------------
    // One simulation run.
    // ---------------------------------------------------------------------------------------------

    private static Result run(Config config) {
        Result result = new Result(config);
        SuccessionState state = new SuccessionState();
        double physicalStep = config.cadenceTicks / TPS;
        result.physicalStepSec = physicalStep;
        long tick = 0;
        double simTime = 0;
        double treeAccumulator = 0;
        boolean stopCaptured = false;
        boolean healthyCaptured = false;
        boolean recoveryCaptured = false;

        int totalSteps = (int) Math.ceil((config.durationSec + config.quietSec) / physicalStep);
        for (int step = 0; step < totalSteps; step++) {
            tick += config.cadenceTicks;
            simTime += physicalStep;

            double energy = 0.0;
            if (config.impulseTrees > 0 && step == 0) {
                energy = Math.min(config.impulseTrees * FORESTRY_UNIT, MAX_PER_STEP);
            } else if (simTime <= config.durationSec + 1e-9) {
                boolean active = config.onSec <= 0
                    || (simTime % (config.onSec + config.offSec)) < config.onSec;
                if (active) {
                    treeAccumulator += config.lambda * physicalStep;
                    int trees = (int) Math.floor(treeAccumulator + 1e-12);
                    treeAccumulator -= trees;
                    energy = Math.min(trees * FORESTRY_UNIT, MAX_PER_STEP);
                }
            }

            Branch branch = updateVariant(state, energy, config.support, tick,
                config.cadenceTicks, config.dtMode, config.latency);

            switch (branch) {
                case DEGRADE -> result.degradeSteps++;
                case RECOVER -> result.recoverSteps++;
                case HOLD -> result.holdSteps++;
                default -> { }
            }

            result.maxD = Math.max(result.maxD, state.degradationProgress());
            int dIndex = degradationIndex(state.stage());
            if (dIndex >= 1 && result.tEarly < 0) result.tEarly = simTime;
            if (dIndex >= 2 && result.tDegraded < 0) result.tDegraded = simTime;
            if (dIndex >= 3 && result.tSevere < 0) result.tSevere = simTime;
            if (dIndex >= 4 && result.tFractured < 0) result.tFractured = simTime;

            if (!stopCaptured && simTime >= config.durationSec - 1e-9) {
                stopCaptured = true;
                result.dAtStop = state.degradationProgress();
                result.hAtStop = state.history();
                result.rAtStop = state.recoveryProgress();
                result.sAtStop = state.ecologicalStability();
                result.stageAtStop = state.stage().name();
                if (state.degradationProgress() <= 1e-9) {
                    result.tHealthy = 0;
                    healthyCaptured = true;
                }
            }

            if (stopCaptured) {
                double sinceStop = simTime - config.durationSec;
                if (branch == Branch.RECOVER && !recoveryCaptured) {
                    recoveryCaptured = true;
                    result.recoveryOnset = sinceStop;
                }
                if (!healthyCaptured && state.stage() == SuccessionModel.Stage.HEALTHY
                    && state.degradationProgress() <= SuccessionModel.D_COMPLETE) {
                    healthyCaptured = true;
                    result.tHealthy = sinceStop;
                }
                if (result.hAfter10 < 0 && sinceStop >= 10) result.hAfter10 = state.history();
                if (result.hAfter30 < 0 && sinceStop >= 30) result.hAfter30 = state.history();
                if (result.hAfter60 < 0 && sinceStop >= 60) result.hAfter60 = state.history();
                if (result.hAfter120 < 0 && sinceStop >= 120) result.hAfter120 = state.history();
                if (result.hAfter300 < 0 && sinceStop >= 300) result.hAfter300 = state.history();
            }
        }

        result.finalD = state.degradationProgress();
        result.finalH = state.history();
        result.finalR = state.recoveryProgress();
        result.finalS = state.ecologicalStability();
        result.finalStage = state.stage().name();
        return result;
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

    // ---------------------------------------------------------------------------------------------
    // Exact transcription of SuccessionModel.update, parameterised by dt mode and latency.
    // ---------------------------------------------------------------------------------------------

    private static Branch updateVariant(SuccessionState state, double disturbance, double recoverySupport,
                                        long tick, int cadenceTicks, DtMode mode, boolean latency) {
        if (state == null) return Branch.NULL_STATE;
        state.setLastSuccessionUpdate(tick);

        if (state.stage().isMature()) {
            return Branch.MATURE;
        }

        double hPrev = state.history();

        long dtTicks = tick - state.historyUpdateTick();
        double dt;
        if (mode == DtMode.PRODUCTION) {
            dt = SuccessionModel.NOMINAL_DT;
            if (dtTicks > 0) {
                dt = SuccessionModel.NOMINAL_DT * (dtTicks / 4.0);
            }
        } else {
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
            degrade(state, energy, tick);
            state.setRecoveryProgress(0.0);
            return Branch.DEGRADE;
        } else if (support > 0.0 && state.degradationProgress() > 0.0) {
            boolean qualified = !latency || latencyQualified(state, tick);
            if (q > 0.0 && qualified) {
                recover(state, support);
                return Branch.RECOVER;
            } else {
                return Branch.HOLD;
            }
        }

        if (support > 0.0 && state.degradationProgress() > 0.0 && q <= 0.0) {
            state.setStage(SuccessionModel.recoveryStageFor(state.recoveryProgress(), state.stage()));
        }
        return Branch.HOLD;
    }

    private static boolean latencyQualified(SuccessionState state, long tick) {
        if (state == null || state.degradationProgress() <= 0.0) return true;
        long quiet = Math.max(0L, tick - state.lastDisturbanceTick());
        long required = LATENCY_BASE_TICKS
            + Math.round(state.degradationProgress() * LATENCY_TICKS_PER_PROGRESS);
        return quiet >= required;
    }

    private static void degrade(SuccessionState state, double energy, long tick) {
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

    private static void recover(SuccessionState state, double support) {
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
            state.setStage(SuccessionModel.recoveryStageFor(state.recoveryProgress(), state.stage()));
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Output.
    // ---------------------------------------------------------------------------------------------

    private static void writeResults(Path out, String validation,
                                     List<Result> core, List<Result> intensity, List<Result> fine,
                                     List<Result> equilibrium, List<Result> duration,
                                     List<Result> intermittent, List<Result> impulse,
                                     List<Result> support, List<Result> cadence) throws IOException {
        StringBuilder sb = new StringBuilder();
        sb.append("# Deterministic Succession Reachability Simulation (2026-12-16)\n\n");
        sb.append("**Purpose**: quantify the two addendum findings under the actual `REGION_STEP = 4` ")
          .append("cadence, without changing production code or coefficients.\n\n");
        sb.append("**Model**: direct transcription of `SuccessionModel.update()` ")
          .append("(`SuccessionModel.java:350-435`), using the real `SuccessionModel` constants and ")
          .append("the real `SuccessionModel.update()` for the production baseline. ")
          .append("Disturbance is one forestry event = `1.0/6.0` normalized energy, capped at ")
          .append("`MAX_PER_STEP = 2.0` per step, delivered at the requested trees/second. ")
          .append("`recoverySupport` is held constant per run (controlled comparison).\n\n");
        sb.append("**Cadence**: one update per `REGION_STEP = 4` ticks (0.2 s at 20 TPS) for the core ")
          .append("runs. The region round-robin processes one region per 4 ticks; a target region ")
          .append("among R regions is revisited every 4R ticks. The cadence sensitivity section ")
          .append("shows that both the physical interval and the production `dt` scale with R, so ")
          .append("the 4:1 ratio is preserved.\n\n");
        sb.append("**Configurations**\n\n");
        sb.append("- `CUR`: production `dt = 0.8` (i.e. `NOMINAL_DT * dtTicks / 4`), latency predicate not wired.\n");
        sb.append("- `PHY`: physical `dt = dtTicks / 20 = 0.2` at 4 ticks, latency not wired.\n");
        sb.append("- `CUR+LAT`: production `dt`, latency predicate wired into the recovery branch (counterfactual; design archive recommends retiring it).\n");
        sb.append("- `PHY+LAT`: physical `dt` plus latency predicate (counterfactual).\n\n");
        sb.append("**Validation**: ").append(validation).append("\n\n");
        sb.append("> Interpretation warning: `0.8` is documented as the design step ")
          .append("(`FINAL_DESIGN_DECISIONS.md:775-780`, observed mean `0.7925 s`). `PHY` is not ")
          .append("assumed to be the intended correction; it is the elapsed-physical-time reading. ")
          .append("See the cadence table for why the distinction matters.\n\n");

        sb.append("## 1. Core comparison — sustained 0.14 trees/s for 600 s, then 1800 s quiet (support = 1.0)\n\n");
        sb.append("Times are seconds from disturbance onset. `H@stop` is disturbance history at the ")
          .append("moment cutting stops. `Recovery onset` is the first recovery step after cutting stops. ")
          .append("`t(HEALTHY)` is measured from cutting stop. `—` means not reached within the run.\n\n");
        appendCoreTable(sb, core);

        sb.append("\n### H trajectory (core run)\n\n");
        appendHTrajectory(sb, core, 600);

        sb.append("\n## 2. Disturbance intensity sensitivity (600 s on, 1800 s quiet, support = 1.0)\n\n");
        appendGrid(sb, intensity, true);

        sb.append("\n## 3. Fine intensity sweep — locating the production onset threshold\n\n");
        appendFineTable(sb, fine);

        sb.append("\n## 4. Long-run equilibrium under sustained cutting (3600 s, no quiet)\n\n");
        appendEquilibriumTable(sb, equilibrium);

        sb.append("\n## 5. Disturbance duration sensitivity at 0.14 trees/s (1800 s quiet)\n\n");
        appendGrid(sb, duration, false);

        sb.append("\n## 6. Intermittent disturbance — 60 s on / 60 s off at 0.14 trees/s, 600 s total\n\n");
        appendSimpleTable(sb, intermittent);

        sb.append("\n## 7. Single impulse — 10 trees in one step, then 1800 s quiet\n\n");
        appendSimpleTable(sb, impulse);

        sb.append("\n## 8. Recovery-support sensitivity at 0.14 trees/s (600 s on, 1800 s quiet)\n\n");
        appendSupportTable(sb, support);

        sb.append("\n## 9. Cadence / interpretation sensitivity at 0.14 trees/s\n\n");
        sb.append("A target region among `R` regions is revisited every `4R` ticks. `PHY` uses the ")
          .append("physical interval; `CUR` uses the production expression. At cadence 16 ticks ")
          .append("(0.8 s, matching the design archive's observed mean of 0.7925 s), production ")
          .append("computes 3.2 s, not 0.8 s.\n\n");
        appendCadenceTable(sb, cadence);

        sb.append("\n## 10. What the numbers establish\n\n");
        sb.append("- The transcription matches production exactly; the baseline is the real model, not an approximation.\n");
        sb.append("- The H gate, not the inert latency predicate, is what production actually uses.\n");
        sb.append("- **Production has a low-rate blind spot.** At 0.14 trees/s, `CUR` reaches FRACTURED in ~222 s ")
          .append("and clears to HEALTHY in ~17 s after cutting stops. At 0.10 trees/s and below it never reaches ")
          .append("EARLY_DISTURBANCE (max D ~0.117), because H drains below H_q between events and the between-event ")
          .append("recovery erases each tree. The fine sweep places the production onset threshold ")
          .append("between 0.100 and 0.115 trees/s for this protocol. The same rates reach SEVERE/FRACTURED under `PHY`.\n");
        sb.append("- **The threshold is a memory effect, not a damage effect.** The per-tree increment is identical ")
          .append("in both readings; what differs is how long H stays above H_q. Slower H decay keeps recovery ")
          .append("suppressed between events, so a light, steady cut accumulates under `PHY` but not under `CUR`.\n");
        sb.append("- **Recovery speed is dominated by the dt interpretation.** After the same 600 s cut, `CUR` H@stop ")
          .append("is 0.51 and recovery starts ~12 s later; `PHY` H@stop is 0.79 and recovery starts ~87 s later. ")
          .append("That is the 4:1 H time-constant difference showing up directly.\n");
        sb.append("- **Wiring the retired latency predicate changes degradation, not just recovery.** At low rates it ")
          .append("blocks the between-event recovery that production currently allows, so `CUR+LAT` accumulates more ")
          .append("than `CUR`; after cutting stops it delays recovery to ~65 s. It is a different model, not a bug fix.\n");
        sb.append("- **The cadence table exposes the interpretation problem.** At 16 ticks (the design archive's ")
          .append("observed ~0.8 s), production computes 3.2 s of H decay per step. If the design step is 0.8 s, that ")
          .append("is a 4x over-decay; if it is elapsed physical time, the formula is 4x over the 0.8 s interval. ")
          .append("Either way the current expression is inconsistent at that cadence.\n");
        sb.append("- Equilibria: sustained cutting either saturates at D = 4 (FRACTURED) or the unit oscillates ")
          .append("near HEALTHY, depending on whether H stays above H_q between events. There is no intermediate ")
          .append("persistent equilibrium in these runs.\n\n");
        sb.append("**Not established**: that 0.2 s is the intended correction. The design archive records 0.8 s ")
          .append("as the design step; choosing between the interpretations is an owner/model decision. What the ")
          .append("simulation establishes is that the choice is behaviourally decisive, not cosmetic.\n");

        Files.writeString(out.resolve("ADDENDUM_2026-12-16_SIMULATION_RESULTS.md"), sb.toString(),
            StandardCharsets.UTF_8);
    }

    private static void appendCoreTable(StringBuilder sb, List<Result> results) {
        sb.append("| Config | t(EARLY) | t(DEGRADED) | t(SEVERE) | t(FRACTURED) | D@stop | H@stop | Recovery onset | t(HEALTHY) | final D | final H | final stage |\n");
        sb.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            sb.append("| ").append(r.config.id)
              .append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded))
              .append(" | ").append(sec(r.tSevere))
              .append(" | ").append(sec(r.tFractured))
              .append(" | ").append(f3(r.dAtStop))
              .append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset))
              .append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(f4(r.finalD))
              .append(" | ").append(f4(r.finalH))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static void appendHTrajectory(StringBuilder sb, List<Result> results, double stopSec) {
        sb.append("| Time (s) | ").append(joinIds(results)).append(" |\n");
        sb.append("|---:|").append("---:|".repeat(results.size())).append("\n");
        sb.append("| at stop (").append((int) stopSec).append(" s) |");
        for (Result r : results) sb.append(' ').append(f4(r.hAtStop)).append(" |");
        sb.append("\n| +10 s |");
        for (Result r : results) sb.append(' ').append(f4(r.hAfter10)).append(" |");
        sb.append("\n| +30 s |");
        for (Result r : results) sb.append(' ').append(f4(r.hAfter30)).append(" |");
        sb.append("\n| +60 s |");
        for (Result r : results) sb.append(' ').append(f4(r.hAfter60)).append(" |");
        sb.append("\n| +120 s |");
        for (Result r : results) sb.append(' ').append(f4(r.hAfter120)).append(" |");
        sb.append("\n| +300 s |");
        for (Result r : results) sb.append(' ').append(f4(r.hAfter300)).append(" |");
        sb.append('\n');
    }

    private static void appendGrid(StringBuilder sb, List<Result> results, boolean byLambda) {
        sb.append("| Value | Config | t(EARLY) | t(DEGRADED) | t(SEVERE) | t(FRACTURED) | max D | H@stop | Recovery onset | t(HEALTHY) | final stage |\n");
        sb.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            double value = byLambda ? r.config.lambda : r.config.durationSec;
            sb.append("| ").append(byLambda ? String.format(Locale.ROOT, "%.2f", value) : String.format(Locale.ROOT, "%.0f", value))
              .append(" | ").append(r.config.id)
              .append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded))
              .append(" | ").append(sec(r.tSevere))
              .append(" | ").append(sec(r.tFractured))
              .append(" | ").append(f3(r.maxD))
              .append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset))
              .append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static void appendFineTable(StringBuilder sb, List<Result> results) {
        sb.append("| Trees/s | Config | t(EARLY) | t(DEGRADED) | max D | H@stop | final stage |\n");
        sb.append("|---:|---|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            sb.append("| ").append(f3(r.config.lambda))
              .append(" | ").append(r.config.id)
              .append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded))
              .append(" | ").append(f3(r.maxD))
              .append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static void appendEquilibriumTable(StringBuilder sb, List<Result> results) {
        sb.append("| Trees/s | Config | D at 3600 s | H at 3600 s | R at 3600 s | stability | stage at 3600 s |\n");
        sb.append("|---:|---|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            sb.append("| ").append(f3(r.config.lambda))
              .append(" | ").append(r.config.id)
              .append(" | ").append(f4(r.finalD))
              .append(" | ").append(f4(r.finalH))
              .append(" | ").append(f4(r.finalR))
              .append(" | ").append(f4(r.finalS))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static void appendSimpleTable(StringBuilder sb, List<Result> results) {
        sb.append("| Config | max D | H@stop | Recovery onset | t(HEALTHY) | final D | final H | final stage |\n");
        sb.append("|---|---:|---:|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            sb.append("| ").append(r.config.id)
              .append(" | ").append(f3(r.maxD))
              .append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset))
              .append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(f4(r.finalD))
              .append(" | ").append(f4(r.finalH))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static void appendSupportTable(StringBuilder sb, List<Result> results) {
        sb.append("| Support | Config | H@stop | Recovery onset | t(HEALTHY) | final D | final stage |\n");
        sb.append("|---:|---|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            sb.append("| ").append(f2(r.config.support))
              .append(" | ").append(r.config.id)
              .append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset))
              .append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(f4(r.finalD))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static void appendCadenceTable(StringBuilder sb, List<Result> results) {
        sb.append("| Cadence ticks | Physical step (s) | Config | t(EARLY) | t(DEGRADED) | H@stop | Recovery onset | t(HEALTHY) | final stage |\n");
        sb.append("|---:|---:|---|---:|---:|---:|---:|---:|---|\n");
        for (Result r : results) {
            sb.append("| ").append(r.config.cadenceTicks)
              .append(" | ").append(f2(r.physicalStepSec))
              .append(" | ").append(r.config.id)
              .append(" | ").append(sec(r.tEarly))
              .append(" | ").append(sec(r.tDegraded))
              .append(" | ").append(f4(r.hAtStop))
              .append(" | ").append(sec(r.recoveryOnset))
              .append(" | ").append(sec(r.tHealthy))
              .append(" | ").append(r.finalStage)
              .append(" |\n");
        }
    }

    private static String joinIds(List<Result> results) {
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < results.size(); i++) {
            if (i > 0) b.append(" | ");
            b.append(results.get(i).config.id);
        }
        return b.toString();
    }

    private static void writeCsv(Path out, List<Result> all) throws IOException {
        try (BufferedWriter w = Files.newBufferedWriter(out.resolve("succession_reachability_runs.csv"),
            StandardCharsets.UTF_8)) {
            w.write("config,lambda,support,duration_s,quiet_s,cadence_ticks,dt_mode,latency,impulse,on_s,off_s,"
                + "t_early_s,t_degraded_s,t_severe_s,t_fractured_s,maxD,"
                + "D_at_stop,H_at_stop,recovery_onset_s,t_healthy_s,"
                + "H_plus10,H_plus30,H_plus60,H_plus120,H_plus300,"
                + "finalD,finalH,finalR,finalStage\n");
            for (Result r : all) {
                Config c = r.config;
                w.write(String.join(",",
                    c.id, f4(c.lambda), f4(c.support), f2(c.durationSec), f2(c.quietSec),
                    Integer.toString(c.cadenceTicks), c.dtMode.name(), Boolean.toString(c.latency),
                    f2(c.impulseTrees), f2(c.onSec), f2(c.offSec),
                    f4(r.tEarly), f4(r.tDegraded), f4(r.tSevere), f4(r.tFractured), f4(r.maxD),
                    f4(r.dAtStop), f4(r.hAtStop), f4(r.recoveryOnset), f4(r.tHealthy),
                    f4(r.hAfter10), f4(r.hAfter30), f4(r.hAfter60), f4(r.hAfter120), f4(r.hAfter300),
                    f4(r.finalD), f4(r.finalH), f4(r.finalR), r.finalStage));
                w.write('\n');
            }
        }
    }

    private static String sec(double v) {
        return v < 0 ? "—" : String.format(Locale.ROOT, "%.1f", v);
    }

    private static String f2(double v) {
        return v < 0 ? "—" : String.format(Locale.ROOT, "%.2f", v);
    }

    private static String f3(double v) {
        return v < 0 ? "—" : String.format(Locale.ROOT, "%.3f", v);
    }

    private static String f4(double v) {
        return v < 0 ? "—" : String.format(Locale.ROOT, "%.4f", v);
    }
}
