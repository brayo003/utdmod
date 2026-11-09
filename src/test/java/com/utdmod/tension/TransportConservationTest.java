package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Gate-1/B3: pairwise transport conservation before local modifiers.
 */
public class TransportConservationTest {

    @Test
    void pairwiseProductionFlux_graphSumConservedOn3x3() {
        SubstrateState[][] grid = new SubstrateState[3][3];
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                grid[x][z] = new SubstrateState(
                    0.1 + 0.2 * x + 0.05 * z,
                    0.05 * x,
                    0.0,
                    0.1 * z,
                    0.02 * x);
            }
        }
        ParameterSet params = new ParameterSet();

        double sum = 0.0;
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                ChunkPos pos = new ChunkPos(x, z);
                SubstrateTransport.NeighborLookup lookup = neighbor -> {
                    int nx = neighbor.x;
                    int nz = neighbor.z;
                    if (nx >= 0 && nx < 3 && nz >= 0 && nz < 3) {
                        return grid[nx][nz];
                    }
                    return null;
                };
                sum += SubstrateTransport.computePairwiseNetFlux(pos, grid[x][z], params, lookup);
            }
        }

        assertEquals(0.0, sum, 1e-9,
            "Production pairwise net flux must conserve over a closed loaded graph");
    }

    @Test
    void pairwiseEdgeIsAntisymmetric() {
        SubstrateState a = new SubstrateState(0.9, 0.2, 0.0, 0.3, 0.1);
        SubstrateState b = new SubstrateState(0.2, 0.1, 0.0, 0.1, 0.05);
        ParameterSet params = new ParameterSet();
        ChunkPos pa = new ChunkPos(0, 0);
        ChunkPos pb = new ChunkPos(1, 0);

        double fluxA = SubstrateTransport.computePairwiseNetFlux(pa, a, params, p -> p.equals(pb) ? b : null);
        double fluxB = SubstrateTransport.computePairwiseNetFlux(pb, b, params, p -> p.equals(pa) ? a : null);

        assertEquals(fluxA, -fluxB, 1e-9, "F_ab must equal -F_ba for pairwise production flux");
    }

    @Test
    void localIncomingModifiersBreakGraphSum() {
        SubstrateState[][] grid = new SubstrateState[3][3];
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                grid[x][z] = new SubstrateState(0.2 + 0.3 * x, 0.0, 0.0, 0.0);
            }
        }
        ParameterSet params = new ParameterSet();

        double pairwiseSum = 0.0;
        double incomingSum = 0.0;
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                ChunkPos pos = new ChunkPos(x, z);
                SubstrateTransport.NeighborLookup lookup = neighbor -> {
                    int nx = neighbor.x;
                    int nz = neighbor.z;
                    if (nx >= 0 && nx < 3 && nz >= 0 && nz < 3) {
                        return grid[nx][nz];
                    }
                    return null;
                };
                pairwiseSum += SubstrateTransport.computePairwiseNetFlux(pos, grid[x][z], params, lookup);
                incomingSum += SubstrateTransport.computeIncoming(pos, grid[x][z], params, lookup);
            }
        }

        assertEquals(0.0, pairwiseSum, 1e-9);
        assertTrue(Math.abs(incomingSum) > 1e-6,
            "Local A-sink/depth modifiers intentionally break incoming graph-sum conservation");
    }
}
