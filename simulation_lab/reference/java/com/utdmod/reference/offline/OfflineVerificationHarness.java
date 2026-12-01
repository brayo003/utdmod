package com.utdmod.reference.offline;

import com.utdmod.core.Region;
import com.utdmod.core.RegionState;
import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import com.utdmod.ecology.EcologicalEndogenousCoupling;
import com.utdmod.interpretation.ModalInterpretationEngine;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.mob.MobConditioningEngine;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalParams;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.TensionThresholds;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/**
 * Offline scientific-verification harness for WP3-A/B, WP4, WP5 and WP6.
 *
 * <p>Runs entirely headlessly against the production classes. It does not launch Minecraft, does
 * not mutate world or persisted state, and does not change any equation, coefficient, threshold or
 * acceptance criterion. Results are written as CSV under
 * {@code analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/evidence/}.
 *
 * <p>Every experiment calls production code for the quantity under test (the decay integrator, the
 * unified field derivative, the modal interpretation engine, the mob conditioning scale and
 * {@link Region#getState()}). Only the surrounding driver loop is reimplemented here so the run is
 * deterministic and reproducible without a world.
 */
public final class OfflineVerificationHarness {

    private static final Path OUT = Path.of(
        "analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/evidence");
    private static final double DT = ParameterSet.INTEGRATION_DT_SECONDS;

    private OfflineVerificationHarness() {}

    public static void main(String[] args) throws Exception {
        Files.createDirectories(OUT);
        System.out.println("[offline] writing evidence to " + OUT.toAbsolutePath());
        wp3aAspectCounterfactuals();
        wp3bDecay();
        wp4Awe3Magnitude();
        wp5StructuralIndependence();
        wp6Ancientness();
        System.out.println("[offline] done");
    }

    // =============================================================================================
    // WP3-A - aspect classification and equal-total-exposure counterfactuals.
    // =============================================================================================
    private static void wp3aAspectCounterfactuals() throws IOException {
        List<String[]> rows = new ArrayList<>();
        rows.add(new String[] {
            "aspect", "intensity", "extractiveIntensity", "combativeIntensity",
            "dominant", "secondary", "totalIntensity",
            "mobModalScale", "regenBiasActive", "classification", "rationale"
        });
        for (AspectType aspect : AspectType.values()) {
            ModalState modal = new ModalState();
            modal.setIntensity(aspect, 0.6);
            ModalSemantics sem = ModalInterpretationEngine.compute(modal);
            double modalScale = MobConditioningEngine.modalScale(sem.combativeIntensity);
            boolean regenBias = sem.extractiveIntensity > 0.3;
            String classification;
            String rationale;
            if (aspect == AspectType.EXTRACTIVE) {
                classification = "OPERATIVE";
                rationale = "extractiveIntensity > 0.3 changes the regeneration bias in "
                    + "ResourceRegenerationActuator (line 553)";
            } else if (aspect == AspectType.COMBATIVE) {
                classification = "OPERATIVE";
                rationale = "combativeIntensity drives BAND_MODAL and modal speed/follow attributes "
                    + "through MobConditioningEngine.modalScale";
            } else if (aspect == AspectType.ARCANE || aspect == AspectType.BIOLOGICAL) {
                classification = "INTERPRETIVE_ONLY";
                rationale = "has production event sources and appears in aspectSignature / dominant "
                    + "label surfaces, but no actuator consumes the value";
            } else {
                classification = "UNUSED";
                rationale = "no production event source is wired; contribution is always zero";
            }
            rows.add(new String[] {
                aspect.name(), "0.6", fmt(sem.extractiveIntensity), fmt(sem.combativeIntensity),
                sem.dominantAspect == null ? "NONE" : sem.dominantAspect.name(),
                sem.secondaryAspect == null ? "NONE" : sem.secondaryAspect.name(),
                fmt(sem.totalIntensity), fmt(modalScale), Boolean.toString(regenBias),
                classification, rationale
            });
        }
        writeCsv("wp3a_aspect_classification.csv", rows);

        // Equal total exposure (0.6) with different distributions. Total is deliberately constant;
        // only the shape of the vector changes, so any difference is attributable to the aspect,
        // not to a difference in energy.
        List<String[]> cf = new ArrayList<>();
        cf.add(new String[] {
            "distribution", "EXTRACTIVE", "COMBATIVE", "THERMAL", "ARCANE", "BIOLOGICAL",
            "HYDROLOGICAL", "totalIntensity", "dominant", "extractiveIntensity",
            "combativeIntensity", "mobModalScale", "regenBiasActive"
        });
        Map<String, double[]> distributions = new LinkedHashMap<>();
        distributions.put("extractive_only", new double[] {1, 0, 0, 0, 0, 0});
        distributions.put("combative_only", new double[] {0, 1, 0, 0, 0, 0});
        distributions.put("thermal_only", new double[] {0, 0, 1, 0, 0, 0});
        distributions.put("arcane_only", new double[] {0, 0, 0, 1, 0, 0});
        distributions.put("biological_only", new double[] {0, 0, 0, 0, 1, 0});
        distributions.put("hydrological_only", new double[] {0, 0, 0, 0, 0, 1});
        distributions.put("extractive_combative_split", new double[] {0.5, 0.5, 0, 0, 0, 0});
        distributions.put("all_six_equal", new double[] {1, 1, 1, 1, 1, 1});
        for (Map.Entry<String, double[]> e : distributions.entrySet()) {
            double[] w = e.getValue();
            double weightSum = 0.0;
            for (double v : w) weightSum += v;
            ModalState modal = new ModalState();
            for (AspectType aspect : AspectType.values()) {
                modal.setIntensity(aspect, 0.6 * w[aspect.index] / weightSum);
            }
            ModalSemantics sem = ModalInterpretationEngine.compute(modal);
            double modalScale = MobConditioningEngine.modalScale(sem.combativeIntensity);
            boolean regenBias = sem.extractiveIntensity > 0.3;
            cf.add(new String[] {
                e.getKey(),
                fmt(modal.getIntensity(AspectType.EXTRACTIVE)),
                fmt(modal.getIntensity(AspectType.COMBATIVE)),
                fmt(modal.getIntensity(AspectType.THERMAL)),
                fmt(modal.getIntensity(AspectType.ARCANE)),
                fmt(modal.getIntensity(AspectType.BIOLOGICAL)),
                fmt(modal.getIntensity(AspectType.HYDROLOGICAL)),
                fmt(sem.totalIntensity),
                sem.dominantAspect == null ? "NONE" : sem.dominantAspect.name(),
                fmt(sem.extractiveIntensity), fmt(sem.combativeIntensity),
                fmt(modalScale), Boolean.toString(regenBias)
            });
        }
        writeCsv("wp3a_equal_exposure_counterfactuals.csv", cf);
    }

    // =============================================================================================
    // WP3-B - actual decay implementation vs analytical exp(-lambda t).
    // =============================================================================================
    private static void wp3bDecay() throws IOException {
        List<String[]> rows = new ArrayList<>();
        rows.add(new String[] {
            "aspect", "decayRate", "dt", "targetFraction", "steps", "elapsedSeconds",
            "analyticalSeconds", "perStepInterpretationSeconds", "eulerPredictedSeconds",
            "effectiveLambdaPerSecond", "relativeErrorVsAnalytical", "relativeErrorVsEuler"
        });
        double[] targets = {0.50, 0.25, 0.10, 0.01};
        for (AspectType aspect : AspectType.values()) {
            ModalParams params = new ModalParams();
            double lambda = params.decayRate(aspect);
            for (double target : targets) {
                ModalState state = new ModalState();
                state.setIntensity(aspect, 1.0);
                int steps = 0;
                int cap = 50_000_000;
                while (state.getIntensity(aspect) > target && steps < cap) {
                    state.integrateStep(params);
                    steps++;
                }
                double measured = steps * DT;
                double analytical = Math.log(1.0 / target) / lambda;
                // The implementation removes lambda*I per integration step with no dt factor.
                // The matching discrete prediction is I_n = I_0 (1-lambda)^n, n = elapsed/dt.
                double eulerPredicted = Math.log(target) / Math.log(1.0 - lambda) * DT;
                double perStep = analytical * DT;
                double effectiveLambdaPerSecond = -Math.log(1.0 - lambda) / DT;
                rows.add(new String[] {
                    aspect.name(), fmt(lambda), fmt(DT), fmt(target),
                    Integer.toString(steps), fmt(measured),
                    fmt(analytical), fmt(perStep), fmt(eulerPredicted),
                    fmt(effectiveLambdaPerSecond),
                    fmt(relErr(measured, analytical)), fmt(relErr(measured, eulerPredicted))
                });
            }
        }
        writeCsv("wp3b_decay.csv", rows);

        // Realistic event sequence: four pulses then recovery; record post-peak half-life.
        List<String[]> seq = new ArrayList<>();
        seq.add(new String[] {
            "aspect", "pulses", "pulseMagnitude", "peakIntensity", "peakStep",
            "halfRecoverySteps", "halfRecoverySeconds", "analyticalHalfSeconds",
            "relativeErrorVsAnalyticalHalf"
        });
        for (AspectType aspect : AspectType.values()) {
            ModalParams params = new ModalParams();
            double lambda = params.decayRate(aspect);
            ModalState state = new ModalState();
            int pulseSteps = 400;
            for (int i = 0; i < pulseSteps; i++) {
                if (i % 100 == 0) {
                    state.addInput(aspect, 0.5);
                }
                state.integrateStep(params);
            }
            double peak = state.getIntensity(aspect);
            int peakStep = pulseSteps;
            double half = peak / 2.0;
            int extra = 0;
            while (state.getIntensity(aspect) > half && extra < 50_000_000) {
                state.integrateStep(params);
                extra++;
            }
            double measuredHalf = extra * DT;
            double analyticalHalf = Math.log(2.0) / lambda;
            seq.add(new String[] {
                aspect.name(), "4", "0.5", fmt(peak), Integer.toString(peakStep),
                Integer.toString(extra), fmt(measuredHalf), fmt(analyticalHalf),
                fmt(relErr(measuredHalf, analyticalHalf))
            });
        }
        writeCsv("wp3b_decay_event_sequence.csv", seq);
    }

    // =============================================================================================
    // WP4 - AWE-3 coupled vs uncoupled at three ecological maturities.
    // =============================================================================================
    private static void wp4Awe3Magnitude() throws IOException {
        List<String[]> rows = new ArrayList<>();
        rows.add(new String[] {
            "maturity", "litter", "soilMaturity", "tree", "shrub", "habitat",
            "GM", "GD", "GS",
            "deltaM_final", "deltaD_final", "deltaS_final", "deltaTension",
            "maxAbsDeltaM_vs_uncoupled", "maxAbsDeltaD_vs_uncoupled",
            "integratedAbsDeltaM_dt_vs_uncoupled", "integratedAbsDeltaD_dt_vs_uncoupled",
            "directM_open_loop", "directD_open_loop",
            "directM_closed_loop", "directD_closed_loop",
            "secondaryM", "secondaryD",
            "tensionCoupled", "tensionUncoupled",
            "thresholdCoupled", "thresholdUncoupled", "decisionImpact",
            "postDisturbanceDeltaM", "postDisturbanceDeltaD",
            "relativeDeltaM", "relativeDeltaD"
        });

        Object[][] scenarios = {
            {"low", 0.02, 0.05, 0.02, 0.01, 0.05},
            {"developing", 0.35, 0.45, 0.30, 0.20, 0.40},
            {"high", 0.85, 0.90, 0.80, 0.60, 0.85}
        };

        for (Object[] s : scenarios) {
            String name = (String) s[0];
            double litter = (Double) s[1];
            double soil = (Double) s[2];
            double tree = (Double) s[3];
            double shrub = (Double) s[4];
            double habitat = (Double) s[5];
            EndogenousSource source = EcologicalEndogenousCoupling.signalFromInputs(
                litter, soil, tree, shrub, habitat);
            ParameterSet params = ParameterSet.runtime().copy();

            Sim coupled = runSubstrate(source);
            Sim uncoupled = runSubstrate(EndogenousSource.NONE);

            SubstrateState c1 = coupled.phase1;
            SubstrateState u1 = uncoupled.phase1;
            double dM = c1.getMemory() - u1.getMemory();
            double dD = c1.getFieldDepth() - u1.getFieldDepth();
            double dS = c1.getStructuralResistance() - u1.getStructuralResistance();
            double tC = SubstrateObservationModel.computeLocalTension(c1);
            double tU = SubstrateObservationModel.computeLocalTension(u1);
            double dT = tC - tU;

            double maxDeltaM = 0.0;
            double maxDeltaD = 0.0;
            double integratedDeltaM = 0.0;
            double integratedDeltaD = 0.0;
            for (int i = 0; i < coupled.preM.length; i++) {
                double dm = coupled.postM[i] - uncoupled.postM[i];
                double dd = coupled.postD[i] - uncoupled.postD[i];
                maxDeltaM = Math.max(maxDeltaM, Math.abs(dm));
                maxDeltaD = Math.max(maxDeltaD, Math.abs(dd));
                integratedDeltaM += Math.abs(dm);
                integratedDeltaD += Math.abs(dd);
            }

            // Open-loop direct effect: replay the same source against the uncoupled trajectory.
            double openLoopM = 0.0;
            double openLoopD = 0.0;
            for (int i = 0; i < uncoupled.preM.length; i++) {
                double dynamicDmax = params.depthMaximum
                    + params.depthCapacityFromMemory
                    * (uncoupled.preM[i] / (1.0 + uncoupled.preM[i]));
                openLoopM += EndogenousCoupling.memorySource(
                    uncoupled.preM[i], params.memoryMaximum, source);
                openLoopD += EndogenousCoupling.depthSource(
                    uncoupled.preD[i], dynamicDmax, source);
            }
            double secondaryM = dM - openLoopM;
            double secondaryD = dD - openLoopD;

            String thresholdC = thresholdClass(tC);
            String thresholdU = thresholdClass(tU);
            String decisionImpact = thresholdC.equals(thresholdU)
                ? "SAME_THRESHOLD_CLASS" : "THRESHOLD_CLASS_CHANGED";

            double postM = coupled.post.getMemory() - uncoupled.post.getMemory();
            double postD = coupled.post.getFieldDepth() - uncoupled.post.getFieldDepth();

            rows.add(new String[] {
                name, fmt(litter), fmt(soil), fmt(tree), fmt(shrub), fmt(habitat),
                fmt(source.organicMemoryForcing()), fmt(source.structuralDepthForcing()),
                fmt(source.structuralResistanceForcing()),
                fmt(dM), fmt(dD), fmt(dS), fmt(dT),
                fmt(maxDeltaM), fmt(maxDeltaD),
                fmt(integratedDeltaM * DT), fmt(integratedDeltaD * DT),
                fmt(openLoopM), fmt(openLoopD),
                fmt(coupled.directM), fmt(coupled.directD),
                fmt(secondaryM), fmt(secondaryD),
                fmt(tC), fmt(tU), thresholdC, thresholdU, decisionImpact,
                fmt(postM), fmt(postD),
                fmt(relErr(c1.getMemory(), u1.getMemory())),
                fmt(relErr(c1.getFieldDepth(), u1.getFieldDepth()))
            });
        }
        writeCsv("wp4_awe3_magnitude.csv", rows);
    }

    /**
     * One paired substrate run. The only difference between the coupled and uncoupled calls is the
     * endogenous source; the parameters, initial state, external pulse and disturbance are identical.
     *
     * <p>Phase 1 is a 4,000-step (1,000 s) run with a 200-step external pulse. Phase 2 is a
     * 400-step strong disturbance applied identically to both runs. Phase 3 is a 2,000-step
     * recovery; the post-disturbance difference is measured at the end of it.
     */
    private static Sim runSubstrate(EndogenousSource source) {
        ParameterSet params = ParameterSet.runtime().copy();
        // Isolate M/D coupling for WP4; the optional S gain is measured separately in WP5.
        params.substrateEcologicalStructuralResistanceEnabled = false;
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState(0.10, 0.25, 0.05, 0.20, 0.30);
        Sim sim = new Sim();

        int steps = 4_000;
        sim.preM = new double[steps];
        sim.preD = new double[steps];
        sim.postM = new double[steps];
        sim.postD = new double[steps];
        for (int i = 0; i < steps; i++) {
            sim.preM[i] = state.getMemory();
            sim.preD[i] = state.getFieldDepth();
            double external = i < 200 ? 0.03 : 0.0;
            double dynamicDmax = params.depthMaximum
                + params.depthCapacityFromMemory * (state.getMemory() / (1.0 + state.getMemory()));
            sim.directM += EndogenousCoupling.memorySource(
                state.getMemory(), params.memoryMaximum, source);
            sim.directD += EndogenousCoupling.depthSource(
                state.getFieldDepth(), dynamicDmax, source);
            state = state.integrateCopy(external, 0.0, 0.0, 0.30, 0.0, stencil, params,
                source, null);
            sim.postM[i] = state.getMemory();
            sim.postD[i] = state.getFieldDepth();
        }
        sim.phase1 = state;

        for (int i = 0; i < 400; i++) {
            state = state.integrateCopy(0.50, 0.0, 0.0, 0.30, 0.0, stencil, params,
                source, null);
        }
        for (int i = 0; i < 2_000; i++) {
            state = state.integrateCopy(0.0, 0.0, 0.0, 0.30, 0.0, stencil, params,
                source, null);
        }
        sim.post = state;
        return sim;
    }

    private static final class Sim {
        SubstrateState phase1;
        SubstrateState post;
        double[] preM;
        double[] preD;
        double[] postM;
        double[] postD;
        double directM;
        double directD;
    }

    // =============================================================================================
    // WP5 - S-channel independence across four variants.
    // =============================================================================================
    private static void wp5StructuralIndependence() throws IOException {
        List<String[]> rows = new ArrayList<>();
        rows.add(new String[] {
            "scenario", "variant", "GM", "GD", "GS", "sGainEnabled",
            "finalS", "finalM", "finalD", "finalTension",
            "deltaS_vs_A", "deltaM_vs_A", "deltaD_vs_A", "deltaTension_vs_A",
            "forcingTotalRequested", "forcingTotalApplied", "dControlSaturated",
            "classification"
        });

        Object[][] scenarios = {
            {"low", 0.02, 0.05, 0.05},
            {"developing", 0.35, 0.45, 0.40},
            {"high", 0.85, 0.90, 0.85}
        };
        for (Object[] s : scenarios) {
            String scenario = (String) s[0];
            double litter = (Double) s[1];
            double soil = (Double) s[2];
            double habitat = (Double) s[3];
            double tree = soil * 0.7;
            double shrub = soil * 0.5;
            EndogenousSource full = EcologicalEndogenousCoupling.signalFromInputs(
                litter, soil, tree, shrub, habitat);

            // Variant D: move the S forcing into M/D so the requested total forcing is unchanged.
            // Channels saturate at 1.0 (EndogenousSource clamp); the achieved total is recorded.
            double gm = full.organicMemoryForcing();
            double gd = full.structuralDepthForcing();
            double gs = full.structuralResistanceForcing();
            double target = gm + gd + gs;
            double mdSum = gm + gd;
            EndogenousSource mdMatched;
            if (mdSum <= 1e-12) {
                mdMatched = new EndogenousSource(Math.min(1.0, target), 0.0, 0.0);
            } else {
                double scale = target / mdSum; // deliberately > 1: D must carry the S share too
                mdMatched = new EndogenousSource(
                    Math.min(1.0, gm * scale), Math.min(1.0, gd * scale), 0.0);
            }

            VariantResult a = runVariant(EndogenousSource.NONE, false);
            VariantResult b = runVariant(full, true);
            VariantResult c = runVariant(new EndogenousSource(0.0, 0.0, gs), true);
            VariantResult d = runVariant(mdMatched, false);

            double appliedD = mdMatched.organicMemoryForcing()
                + mdMatched.structuralDepthForcing();
            boolean dSaturated = appliedD < target - 1e-9;

            Map<String, VariantResult> results = new LinkedHashMap<>();
            results.put("A_original", a);
            results.put("B_ecological_enabled", b);
            results.put("C_s_only_no_md", c);
            results.put("D_matched_total_md_only", d);

            for (Map.Entry<String, VariantResult> e : results.entrySet()) {
                VariantResult r = e.getValue();
                String classification = classifyVariant(e.getKey(), a, b, c, d, dSaturated);
                rows.add(new String[] {
                    scenario, e.getKey(),
                    fmt(r.gm), fmt(r.gd), fmt(r.gs), Boolean.toString(r.sGainEnabled),
                    fmt(r.s), fmt(r.m), fmt(r.d), fmt(r.tension),
                    fmt(r.s - a.s), fmt(r.m - a.m), fmt(r.d - a.d), fmt(r.tension - a.tension),
                    fmt(target), fmt(appliedD), Boolean.toString(dSaturated),
                    classification
                });
            }
        }
        writeCsv("wp5_structural_independence.csv", rows);
    }

    private static VariantResult runVariant(EndogenousSource source, boolean sGain) {
        ParameterSet params = ParameterSet.runtime().copy();
        params.substrateEcologicalStructuralResistanceEnabled = sGain;
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState(0.10, 0.25, 0.05, 0.20, 0.30);
        for (int i = 0; i < 4_000; i++) {
            double external = i < 200 ? 0.03 : 0.0;
            state = state.integrateCopy(external, 0.0, 0.0, 0.30, 0.0, stencil, params,
                source, null);
        }
        VariantResult r = new VariantResult();
        r.gm = source.organicMemoryForcing();
        r.gd = source.structuralDepthForcing();
        r.gs = source.structuralResistanceForcing();
        r.sGainEnabled = sGain;
        r.s = state.getStructuralResistance();
        r.m = state.getMemory();
        r.d = state.getFieldDepth();
        r.tension = SubstrateObservationModel.computeLocalTension(state);
        return r;
    }

    private static String classifyVariant(String variant, VariantResult a, VariantResult b,
                                           VariantResult c, VariantResult d, boolean dSaturated) {
        double eps = 1e-12;
        if (variant.equals("B_ecological_enabled")) {
            boolean differsFromA = differs(b, a, eps);
            boolean differsFromD = differs(b, d, eps);
            if (!differsFromA) return "REDUNDANT";
            // A saturated D control no longer matches the total forcing, so it cannot isolate the
            // S path. Report insufficient evidence instead of over-claiming independence.
            if (dSaturated) return "INSUFFICIENT_EVIDENCE";
            if (differsFromD) return "INDEPENDENT_CONTRIBUTION_SUPPORTED";
            return "PARTIALLY_REDUNDANT";
        }
        if (variant.equals("C_s_only_no_md")) {
            return differs(c, a, eps) ? "S_CHANNEL_ALONE_EFFECT_PRESENT"
                : "S_CHANNEL_ALONE_NO_EFFECT";
        }
        if (variant.equals("D_matched_total_md_only")) {
            return differs(d, b, eps) ? "TOTAL_FORCING_PATH_DIFFERS"
                : "TOTAL_FORCING_PATH_EQUIVALENT";
        }
        return "BASELINE";
    }

    private static boolean differs(VariantResult x, VariantResult y, double eps) {
        return Math.abs(x.s - y.s) > eps
            || Math.abs(x.m - y.m) > eps
            || Math.abs(x.d - y.d) > eps
            || Math.abs(x.tension - y.tension) > eps;
    }

    private static final class VariantResult {
        double gm;
        double gd;
        double gs;
        boolean sGainEnabled;
        double s;
        double m;
        double d;
        double tension;
    }

    // =============================================================================================
    // WP6 - ancientness rule and conflation checks.
    // =============================================================================================
    private static void wp6Ancientness() throws IOException {
        List<String[]> rows = new ArrayList<>();
        rows.add(new String[] {
            "case", "regionAge", "regionMaturity", "meanMemory", "meanDepth",
            "meanTension", "chunkCount", "state", "ancient", "note"
        });
        RegistryKey<World> overworld = RegistryKey.of(RegistryKeys.WORLD,
            new Identifier("minecraft", "overworld"));

        // age x maturity/M/D matrix plus the two strict-boundary cases and a just-above pair.
        Object[][] cases = {
            {"old_highMD_highMaturity", 4000, 3.0, 1.8, 1.5, 0.10, 2},
            {"old_lowMD_lowMaturity", 4000, 0.8, 0.2, 0.2, 0.10, 2},
            {"young_highMD_highMaturity", 1000, 3.0, 1.8, 1.5, 0.10, 2},
            {"young_lowMD_lowMaturity", 1000, 0.8, 0.2, 0.2, 0.10, 2},
            {"old_highMD_lowMaturity", 4000, 0.8, 1.8, 1.5, 0.10, 2},
            {"old_lowMD_highMaturity", 4000, 3.0, 0.2, 0.2, 0.10, 2},
            {"boundary_age_3200_mat_3", 3200, 3.0, 1.8, 1.5, 0.10, 2},
            {"boundary_age_4000_mat_2_25", 4000, 2.25, 1.8, 1.5, 0.10, 2},
            {"boundary_age_3201_mat_2_26", 3201, 2.26, 1.8, 1.5, 0.10, 2}
        };
        for (Object[] c : cases) {
            String name = (String) c[0];
            int age = (Integer) c[1];
            double maturity = (Double) c[2];
            double meanMemory = (Double) c[3];
            double meanDepth = (Double) c[4];
            double meanTension = (Double) c[5];
            int chunkCount = (Integer) c[6];
            Set<ChunkPos> chunks = new HashSet<>();
            for (int i = 0; i < chunkCount; i++) {
                chunks.add(new ChunkPos(i, 0));
            }
            Region region = new Region(1, 1, overworld, chunks, meanTension, meanTension,
                0.0, 0.5, meanDepth, meanMemory, 0.2, 0.2, 0, 0, 0,
                0.0, 0.0, age, 0L, maturity);
            RegionState state = region.getState();
            boolean ancient = state == RegionState.ANCIENT;
            String note = ancient
                ? "age>3200 AND maturity>2.25 both true"
                : (age > 3200
                    ? "age old but maturity<=2.25; M/D do not enter getState()"
                    : "age<=3200 so never ancient regardless of maturity or M/D");
            rows.add(new String[] {
                name, Integer.toString(age), fmt(maturity), fmt(meanMemory), fmt(meanDepth),
                fmt(meanTension), Integer.toString(chunkCount), state.name(),
                Boolean.toString(ancient), note
            });
        }
        writeCsv("wp6_ancientness.csv", rows);
    }

    // =============================================================================================
    // Helpers.
    // =============================================================================================
    private static String thresholdClass(double tension) {
        if (tension >= TensionThresholds.CHUNK_FRACTURED_THRESHOLD) return "FRACTURED";
        if (tension >= TensionThresholds.CHUNK_STRAINED_THRESHOLD) return "STRAINED";
        if (tension >= 0.15) return "ACTIVE";
        return "BELOW_ACTIVE";
    }

    private static double relErr(double measured, double reference) {
        if (reference == 0.0) return 0.0;
        return Math.abs(measured - reference) / Math.abs(reference);
    }

    private static String fmt(double value) {
        return String.format(Locale.ROOT, "%.12g", value);
    }

    private static void writeCsv(String name, List<String[]> rows) throws IOException {
        Path file = OUT.resolve(name);
        StringBuilder sb = new StringBuilder();
        for (String[] row : rows) {
            for (int i = 0; i < row.length; i++) {
                if (i > 0) sb.append(',');
                String v = row[i] == null ? "" : row[i];
                if (v.contains(",") || v.contains("\"") || v.contains("\n")) {
                    v = '"' + v.replace("\"", "\"\"") + '"';
                }
                sb.append(v);
            }
            sb.append('\n');
        }
        Files.writeString(file, sb.toString(), StandardCharsets.UTF_8);
        System.out.println("[offline] wrote " + file);
    }
}
