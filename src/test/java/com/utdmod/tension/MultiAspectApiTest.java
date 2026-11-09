package com.utdmod.tension;

import com.utdmod.api.SubstrateEvent;
import com.utdmod.api.SubstrateEventValidator;
import com.utdmod.interpretation.ModalInterpretationEngine;
import com.utdmod.interpretation.ModalSemantics;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.EnumMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Stage C: six-channel aspects, equal-aggregate distinction, persistence migration, event validation.
 */
public class MultiAspectApiTest {

    @Test
    void sixChannelsAreIndependent() {
        ModalState modal = new ModalState();
        modal.addInput(AspectType.EXTRACTIVE, 0.5);
        modal.addInput(AspectType.ARCANE, 0.5);
        ModalParams params = new ModalParams();
        modal.integrateStep(params);

        assertTrue(modal.getIntensity(AspectType.EXTRACTIVE) > 0.0);
        assertTrue(modal.getIntensity(AspectType.ARCANE) > 0.0);
        assertEquals(0.0, modal.getIntensity(AspectType.THERMAL), 1e-12);
        assertEquals(0.0, modal.getIntensity(AspectType.COMBATIVE), 1e-12);
        assertEquals(0.0, modal.getIntensity(AspectType.BIOLOGICAL), 1e-12);
        assertEquals(0.0, modal.getIntensity(AspectType.HYDROLOGICAL), 1e-12);
    }

    @Test
    void equalAggregateDifferentSignaturesRemainDistinct() {
        ModalState industrial = new ModalState();
        industrial.setIntensity(AspectType.EXTRACTIVE, 0.65);
        ModalState arcane = new ModalState();
        arcane.setIntensity(AspectType.ARCANE, 0.65);

        ModalSemantics sInd = ModalInterpretationEngine.compute(industrial);
        ModalSemantics sArc = ModalInterpretationEngine.compute(arcane);

        assertEquals(sInd.totalIntensity, sArc.totalIntensity, 1e-12);
        assertTrue(ModalInterpretationEngine.signaturesDistinguishable(
            sInd.aspectSignature, sArc.aspectSignature, 1e-9));
        assertEquals(AspectType.EXTRACTIVE, sInd.dominantAspect);
        assertEquals(AspectType.ARCANE, sArc.dominantAspect);
    }

    @Test
    void v1NbtMigratesExtractiveCombative() {
        NbtCompound v1 = new NbtCompound();
        v1.putByte("version", (byte) 1);
        v1.putDouble("extractive", 0.4);
        v1.putDouble("combative", 0.7);

        ModalState restored = ModalState.fromNbt(v1);
        assertEquals(0.4, restored.getIntensity(AspectType.EXTRACTIVE), 1e-12);
        assertEquals(0.7, restored.getIntensity(AspectType.COMBATIVE), 1e-12);
        assertEquals(0.0, restored.getIntensity(AspectType.ARCANE), 1e-12);
        // Cold-start exposures mirror intensity when modalExposure absent.
        assertEquals(0.4, restored.getExposure(AspectType.EXTRACTIVE), 1e-12);
    }

    @Test
    void v2RoundTripPreservesAllChannelsAndExposures() {
        ModalState original = new ModalState();
        original.setIntensity(AspectType.EXTRACTIVE, 0.1);
        original.setIntensity(AspectType.THERMAL, 0.2);
        original.setIntensity(AspectType.ARCANE, 0.3);
        original.setIntensity(AspectType.COMBATIVE, 0.4);
        original.setIntensity(AspectType.BIOLOGICAL, 0.5);
        original.setIntensity(AspectType.HYDROLOGICAL, 0.6);
        original.setExposure(AspectType.ARCANE, 0.25);
        original.setInputAccum(AspectType.THERMAL, 0.08);

        ModalState restored = ModalState.fromNbt(original.toNbt());
        for (AspectType a : AspectType.values()) {
            assertEquals(original.getIntensity(a), restored.getIntensity(a), 1e-12, a.name());
            assertEquals(original.getExposure(a), restored.getExposure(a), 1e-12, a.name() + " exposure");
            assertEquals(original.getInputAccum(a), restored.getInputAccum(a), 1e-12, a.name() + " accum");
        }
        assertEquals(AspectType.NBT_VERSION, restored.toNbt().getByte("version"));
    }

    @Test
    void unknownAspectIdRejected() {
        assertNull(AspectType.fromId("quantum_flux"));
        assertNull(SubstrateEventValidator.resolveAspectId("not_a_channel"));
        assertEquals(AspectType.EXTRACTIVE, AspectType.fromId("industrial"));
        assertEquals(AspectType.COMBATIVE, AspectType.fromId("entropic"));
    }

    @Test
    void eventValidatorRejectsMalformedInputs() {
        Map<AspectType, Double> okAspects = new EnumMap<>(AspectType.class);
        okAspects.put(AspectType.EXTRACTIVE, 0.1);

        SubstrateEvent good = new SubstrateEvent(
            new Identifier("utdmod", "demo"),
            1,
            new Identifier("utdmod", "mine"),
            new Identifier("minecraft", "overworld"),
            new ChunkPos(0, 0),
            100L,
            okAspects,
            0.05,
            0.0);
        assertTrue(SubstrateEventValidator.validate(good).accepted);

        SubstrateEvent neg = new SubstrateEvent(
            new Identifier("utdmod", "demo"), 1, new Identifier("utdmod", "mine"),
            null, new ChunkPos(0, 0), 0L, okAspects, -0.1, 0.0);
        assertFalse(SubstrateEventValidator.validate(neg).accepted);
        assertEquals(SubstrateEventValidator.RejectReason.NEGATIVE_MAGNITUDE,
            SubstrateEventValidator.validate(neg).reason);

        Map<AspectType, Double> nanMap = new EnumMap<>(AspectType.class);
        nanMap.put(AspectType.ARCANE, Double.NaN);
        SubstrateEvent nan = new SubstrateEvent(
            new Identifier("utdmod", "demo"), 1, new Identifier("utdmod", "ritual"),
            null, new ChunkPos(1, 1), 0L, nanMap, 0.0, 0.0);
        assertFalse(SubstrateEventValidator.validate(nan).accepted);
    }

    @Test
    void aspectExposureRaisesDepthLedgerWithoutChangingZeroCase() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        FieldStepContext cold = FieldStepContext.fullyQualified();
        FieldStepContext warm = FieldStepContext.fullyQualified().withAspectExposure(0.8);

        FieldDerivative dCold = FieldDerivative.computeUnified(
            0.3, 0.2, 0.1, 0.0, 0.5, stencil, 0.0, 0.0, params, cold);
        FieldDerivative dWarm = FieldDerivative.computeUnified(
            0.3, 0.2, 0.1, 0.0, 0.5, stencil, 0.0, 0.0, params, warm);

        assertTrue(dWarm.dDepth > dCold.dDepth,
            "Aspect exposure must contribute to Depth ledger when present");
        // Zero-aspect path matches prior B2/B3 fixtures (no accidental default coupling).
        assertEquals(dCold.dDepth,
            FieldDerivative.computeUnified(0.3, 0.2, 0.1, 0.0, 0.5, stencil, 0.0, 0.0, params).dDepth,
            1e-15);
    }

    @Test
    void regionalBaselineAspectHistoryDoesNotUseActivation() {
        SubstrateState quiet = new SubstrateState(0.0, 0.4, 0.0, 0.5);
        SubstrateState spiked = new SubstrateState(2.0, 0.4, 0.0, 0.5);
        assertEquals(
            RegionalBaseline.persistentContribution(quiet, 0.3, 0.15),
            RegionalBaseline.persistentContribution(spiked, 0.3, 0.15),
            1e-12);
    }
}
