package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.BiConsumer;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Deterministic coefficient sensitivity sweeps around production {@link ParameterSet}
 * defaults. Production coefficients are not modified.
 */
public class CoefficientSensitivityTest {

    @Test
    void sweepInfluentialCoefficientsAndWriteReport() throws Exception {
        Path outDir = Path.of("analysis/behavioral_perturbation");
        Files.createDirectories(outDir);

        List<Map<String, Object>> rows = new ArrayList<>();
        ParameterSet baseline = new ParameterSet();

        sweep(rows, "sBuildGain", baseline.sBuildGain,
            (p, v) -> p.sBuildGain = v, this::stableDriveObservables);
        sweep(rows, "sImpulseGain", baseline.sImpulseGain,
            (p, v) -> p.sImpulseGain = v, this::burstDamageObservables);
        sweep(rows, "memoryQualificationSeconds", baseline.memoryQualificationSeconds,
            (p, v) -> p.memoryQualificationSeconds = v, this::memoryQualObservables);
        sweep(rows, "depthLedgerActivationGain", baseline.depthLedgerActivationGain,
            (p, v) -> p.depthLedgerActivationGain = v, this::depthObservables);
        sweep(rows, "sBurstGain", baseline.sBurstGain,
            (p, v) -> p.sBurstGain = v, this::burstDamageObservables);

        // Qualitative survival checks under production defaults.
        Map<String, Double> prod = stableDriveObservables(baseline);
        assertTrue(prod.get("finite") > 0.5);
        Map<String, Double> burst = burstDamageObservables(baseline);
        assertTrue(burst.get("s_final") <= 0.5 + 1e-6);

        StringBuilder csv = new StringBuilder("param,scale,value,metric,metric_value\n");
        for (Map<String, Object> row : rows) {
            String param = String.valueOf(row.get("param"));
            String scale = String.valueOf(row.get("scale"));
            String value = String.valueOf(row.get("value"));
            @SuppressWarnings("unchecked")
            Map<String, Double> metrics = (Map<String, Double>) row.get("metrics");
            for (var e : metrics.entrySet()) {
                csv.append(param).append(',').append(scale).append(',').append(value)
                    .append(',').append(e.getKey()).append(',').append(e.getValue()).append('\n');
            }
        }
        Files.writeString(outDir.resolve("sensitivity_sweep.csv"), csv.toString(), StandardCharsets.UTF_8);

        StringBuilder md = new StringBuilder();
        md.append("# Coefficient sensitivity (production baseline retained)\n\n");
        md.append("Integration: `INTEGRATION_DT_SECONDS=").append(ParameterSet.INTEGRATION_DT_SECONDS)
            .append("` (live cadence every 5 Minecraft ticks ≈ 0.25s/step).\n\n");
        md.append("No production coefficients were changed.\n\n");
        md.append("| Param | Scale | Notable |\n|---|---|---|\n");
        for (Map<String, Object> row : rows) {
            @SuppressWarnings("unchecked")
            Map<String, Double> metrics = (Map<String, Double>) row.get("metrics");
            md.append("| ").append(row.get("param")).append(" | ").append(row.get("scale"))
                .append(" | s_final=").append(metrics.getOrDefault("s_final", Double.NaN))
                .append(", d_final=").append(metrics.getOrDefault("d_final", Double.NaN))
                .append(", m_final=").append(metrics.getOrDefault("m_final", Double.NaN))
                .append(" |\n");
        }
        Files.writeString(outDir.resolve("sensitivity_report.md"), md.toString(), StandardCharsets.UTF_8);

        assertTrue(Files.size(outDir.resolve("sensitivity_sweep.csv")) > 0);
    }

    private void sweep(List<Map<String, Object>> rows, String name, double base,
                       BiConsumer<ParameterSet, Double> setter,
                       java.util.function.Function<ParameterSet, Map<String, Double>> scenario) {
        for (double scale : new double[]{0.5, 1.0, 1.5}) {
            ParameterSet p = new ParameterSet();
            setter.accept(p, base * scale);
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("param", name);
            row.put("scale", scale);
            row.put("value", base * scale);
            row.put("metrics", scenario.apply(p));
            rows.add(row);
        }
    }

    private Map<String, Double> stableDriveObservables(ParameterSet params) {
        // Shorten qualification for sweep speed only; gain under test remains as set.
        params.sStabilityQualificationSeconds = Math.min(params.sStabilityQualificationSeconds, 5.0);
        params.sStabilityRampSeconds = Math.min(params.sStabilityRampSeconds, 5.0);
        params.sRecenterRate = 0.0;
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(0.20, 0.15, 0.0, 0.12, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);
        SpatialStencil stencil = new SpatialStencil();
        for (int i = 0; i < 200; i++) {
            state.restoreFromPersistence(0.20, Math.max(0.15, state.getMemory()), 0.0,
                Math.max(0.12, state.getFieldDepth()), 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.02, 0.0, stencil, params);
        }
        return metrics(state);
    }

    private Map<String, Double> burstDamageObservables(ParameterSet params) {
        params.sRecenterRate = 0.0;
        params.sBuildGain = 0.0;
        SubstrateState state = new SubstrateState();
        SpatialStencil stencil = new SpatialStencil();
        for (int i = 0; i < 20; i++) {
            state.applyUnifiedFieldStep(0.2, 0.0, stencil, params);
        }
        return metrics(state);
    }

    private Map<String, Double> memoryQualObservables(ParameterSet params) {
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        for (int i = 0; i < 80; i++) {
            state.restoreFromPersistence(0.5, state.getMemory(), 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }
        return metrics(state);
    }

    private Map<String, Double> depthObservables(ParameterSet params) {
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        for (int i = 0; i < 400; i++) {
            state.applyUnifiedFieldStep(i % 8 == 0 ? 0.042 : 0.0, 0.0, stencil, params);
        }
        return metrics(state);
    }

    private Map<String, Double> metrics(SubstrateState state) {
        Map<String, Double> m = new LinkedHashMap<>();
        m.put("a_final", state.getActivation());
        m.put("m_final", state.getMemory());
        m.put("d_final", state.getFieldDepth());
        m.put("s_final", state.getStructuralResistance());
        m.put("finite", (Double.isFinite(state.getActivation()) && Double.isFinite(state.getMemory())
            && Double.isFinite(state.getFieldDepth()) && Double.isFinite(state.getStructuralResistance()))
            ? 1.0 : 0.0);
        return m;
    }
}
