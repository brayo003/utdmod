package com.utdmod.ecology;

import com.utdmod.coupling.EndogenousSource;
import com.utdmod.environment.EnvironmentalState;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The ecological-to-signal mapping and its zero-at-rest property. */
class EcologicalEndogenousCouplingTest {

    @Test
    void pristineStateProducesNoForcing() {
        LocalEcologyState local = new LocalEcologyState();
        EndogenousSource source = EcologicalEndogenousCoupling.signal(
            local.environment(), local.succession());
        assertTrue(source.isZero());
        assertEquals(0.0, source.organicMemoryForcing(), 0.0);
        assertEquals(0.0, source.structuralDepthForcing(), 0.0);
    }

    @Test
    void matureForestProducesBoundedNonZeroSignal() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalState environment = local.environment();
        environment.setValues(0.0, 0.1, 0.2, 0.6, 0.7, 0.5, 0.6);
        local.succession().setSoilMaturity(0.5);

        EndogenousSource source = EcologicalEndogenousCoupling.signal(
            environment, local.succession());
        assertEquals(0.60 * 0.5 + 0.40 * 0.5, source.organicMemoryForcing(), 1e-12);
        assertEquals(0.65 * 0.5 + 0.35 * Math.min(1.0, 0.6 + 0.5 * 0.2),
            source.structuralDepthForcing(), 1e-12);
        assertTrue(source.organicMemoryForcing() >= 0.0 && source.organicMemoryForcing() <= 1.0);
        assertTrue(source.structuralDepthForcing() >= 0.0
            && source.structuralDepthForcing() <= 1.0);
    }

    @Test
    void structureUsesOnlyPersistentWoodyAndSoilComponents() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalState grassOnly = local.environment();
        grassOnly.setValues(0.0, 1.0, 0.0, 0.0, 0.5, 0.0, 0.2);
        EndogenousSource source = EcologicalEndogenousCoupling.signal(
            grassOnly, local.succession());
        assertEquals(0.0, source.structuralDepthForcing(), 0.0);
        assertEquals(0.0, source.organicMemoryForcing(), 0.0);
    }

    @Test
    void nullEnvironmentIsSafe() {
        assertTrue(EcologicalEndogenousCoupling.signal(null, null).isZero());
    }

    @Test
    void structuralResistanceForcingUsesItsOwnWeightedMapping() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalState environment = local.environment();
        environment.setValues(0.0, 0.1, 0.2, 0.5, 0.6, 0.4, 0.6);
        local.succession().setSoilMaturity(0.5);

        EndogenousSource source = EcologicalEndogenousCoupling.signal(
            environment, local.succession());
        double expected = 0.35 * 0.5
            + 0.30 * Math.min(1.0, 0.5 + 0.5 * 0.2)
            + 0.20 * 0.6
            + 0.15 * 0.4;
        assertEquals(expected, source.structuralResistanceForcing(), 1e-12);
        assertTrue(source.structuralResistanceForcing() >= 0.0
            && source.structuralResistanceForcing() <= 1.0);
    }

    @Test
    void structuralResistanceForcingRespondsToDeterioration() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalState environment = local.environment();
        environment.setValues(0.0, 0.1, 0.3, 0.6, 0.6, 0.5, 0.7);
        local.succession().setSoilMaturity(0.7);
        double mature = EcologicalEndogenousCoupling.signal(
            environment, local.succession()).structuralResistanceForcing();

        environment.setValues(0.0, 0.1, 0.05, 0.05, 0.2, 0.05, 0.05);
        local.succession().setSoilMaturity(0.05);
        double depleted = EcologicalEndogenousCoupling.signal(
            environment, local.succession()).structuralResistanceForcing();

        assertTrue(depleted < mature);
        assertEquals(0.0, EcologicalEndogenousCoupling.signal(
            new EnvironmentalState(), new SuccessionState()).structuralResistanceForcing(), 0.0);
    }

    @Test
    void structuralResistanceCarriesInformationNotDeterminedByMemoryAndDepthForcing() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalState a = local.environment();
        // Same litter, soil, tree and shrub (hence identical M/D forcing); extra understory grass
        // raises habitat complexity, which only the structural-resistance mapping reads.
        a.setValues(0.0, 0.4, 0.0, 0.5, 0.5, 0.5, 0.33);
        local.succession().setSoilMaturity(0.5);
        EndogenousSource first = EcologicalEndogenousCoupling.signal(a, local.succession());

        EnvironmentalState b = local.environment();
        b.setValues(0.0, 0.0, 0.0, 0.5, 0.5, 0.5, 0.25);
        local.succession().setSoilMaturity(0.5);
        EndogenousSource second = EcologicalEndogenousCoupling.signal(b, local.succession());

        assertEquals(first.organicMemoryForcing(), second.organicMemoryForcing(), 0.0);
        assertEquals(first.structuralDepthForcing(), second.structuralDepthForcing(), 0.0);
        assertTrue(first.structuralResistanceForcing()
            > second.structuralResistanceForcing());
    }
}
