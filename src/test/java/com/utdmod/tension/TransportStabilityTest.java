package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

import java.util.Map;

/**
 * Tests for transport stability (D-001 fix).
 * Verifies that transport is redistributive and conserves total activation.
 */
public class TransportStabilityTest {

    @Test
    public void T1_isolatedCell_noTransport() {
        SubstrateState state = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        ParameterSet params = ParameterSet.runtime();
        
        // Lookup that returns null for all neighbors
        SubstrateTransport.NeighborLookup lookup = pos -> null;
        
        double transport = SubstrateTransport.computeIncoming(new ChunkPos(0, 0), state, params, lookup);
        assertEquals(0.0, transport, 1e-12, "Isolated cell should have zero transport");
    }

    @Test
    public void T2_twoEqualCells_zeroFlux() {
        SubstrateState state1 = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        SubstrateState state2 = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        ParameterSet params = ParameterSet.runtime();
        
        ChunkPos pos1 = new ChunkPos(0, 0);
        ChunkPos pos2 = new ChunkPos(1, 0);
        
        // Lookup for state1: state2 as neighbor
        SubstrateTransport.NeighborLookup lookup1 = pos -> {
            if (pos.equals(pos2)) return state2;
            return null;
        };
        
        // Lookup for state2: state1 as neighbor
        SubstrateTransport.NeighborLookup lookup2 = pos -> {
            if (pos.equals(pos1)) return state1;
            return null;
        };
        
        double transport1 = SubstrateTransport.computeIncoming(pos1, state1, params, lookup1);
        double transport2 = SubstrateTransport.computeIncoming(pos2, state2, params, lookup2);
        
        assertEquals(0.0, transport1, 1e-12, "Equal states should have zero flux");
        assertEquals(0.0, transport2, 1e-12, "Equal states should have zero flux");
    }

    @Test
    public void T3_twoUnequalCells_fluxDirection() {
        SubstrateState source = new SubstrateState(0.8, 0.0, 0.0, 0.0);
        SubstrateState dest = new SubstrateState(0.1, 0.0, 0.0, 0.0);
        ParameterSet params = ParameterSet.runtime();
        
        ChunkPos sourcePos = new ChunkPos(0, 0);
        ChunkPos destPos = new ChunkPos(1, 0);
        
        // Lookup for destination: source as neighbor
        SubstrateTransport.NeighborLookup lookupDest = pos -> {
            if (pos.equals(sourcePos)) return source;
            return null;
        };
        
        // Lookup for source: destination as neighbor
        SubstrateTransport.NeighborLookup lookupSource = pos -> {
            if (pos.equals(destPos)) return dest;
            return null;
        };
        
        double destFlux = SubstrateTransport.computeRawFlux(destPos, dest, params, lookupDest);
        double sourceFlux = SubstrateTransport.computeRawFlux(sourcePos, source, params, lookupSource);
        
        assertTrue(destFlux > 0.0, "Destination should receive positive flux");
        assertTrue(sourceFlux < 0.0, "Source should have negative flux (loss)");
        // Flux should be symmetric and conserved: source loss = -destination gain
        assertEquals(destFlux, -sourceFlux, 1e-9, "Flux should be symmetric and conserved");
    }

    @Test
    public void T4_graphSumInvariant_3x3() {
        // Create 3x3 grid with distinct nonzero A values
        SubstrateState[][] grid = new SubstrateState[3][3];
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                double a = 0.1 + (x + z * 3) * 0.1; // 0.1 to 0.9
                grid[x][z] = new SubstrateState(a, 0.0, 0.0, 0.0);
            }
        }
        
        ParameterSet params = ParameterSet.runtime();
        
        // Compute raw flux map for all nine cells (without damping)
        double[][] fluxMap = new double[3][3];
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                ChunkPos pos = new ChunkPos(x, z);
                SubstrateState center = grid[x][z];
                
                SubstrateTransport.NeighborLookup lookup = neighborPos -> {
                    int nx = neighborPos.x - pos.x;
                    int nz = neighborPos.z - pos.z;
                    if (nx >= 0 && nx < 3 && nz >= 0 && nz < 3) {
                        return grid[nx][nz];
                    }
                    return null;
                };
                
                fluxMap[x][z] = SubstrateTransport.computeRawFlux(pos, center, params, lookup);
            }
        }
        
        // Sum over edges: each edge should contribute F_ij + F_ji = 0
        // We iterate over each unique edge and sum both directions
        double edgeSum = 0.0;
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                ChunkPos pos = new ChunkPos(x, z);
                SubstrateState center = grid[x][z];
                
                // Check only forward neighbors to avoid double-counting
                int[] dx = {0, 1, 1};
                int[] dz = {1, 0, 1};
                
                for (int i = 0; i < 3; i++) {
                    int nx = x + dx[i];
                    int nz = z + dz[i];
                    if (nx >= 0 && nx < 3 && nz >= 0 && nz < 3) {
                        ChunkPos neighborPos = new ChunkPos(nx, nz);
                        SubstrateState neighbor = grid[nx][nz];
                        
                        // Flux from center to neighbor
                        SubstrateTransport.NeighborLookup lookup1 = p -> {
                            if (p.equals(neighborPos)) return neighbor;
                            return null;
                        };
                        double flux1 = SubstrateTransport.computeRawFlux(pos, center, params, lookup1);
                        
                        // Flux from neighbor to center
                        SubstrateTransport.NeighborLookup lookup2 = p -> {
                            if (p.equals(pos)) return center;
                            return null;
                        };
                        double flux2 = SubstrateTransport.computeRawFlux(neighborPos, neighbor, params, lookup2);
                        
                        edgeSum += flux1 + flux2;
                    }
                }
            }
        }
        
        assertEquals(0.0, edgeSum, 1e-9, "Graph-sum invariant: each edge conserves flux");
    }

    @Test
    public void T5_zeroSeed_noInput_1000steps() {
        SubstrateState state = new SubstrateState(0.0, 0.0, 0.0, 0.0);
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet params = ParameterSet.runtime();
        
        // Run 1000 integration steps with external=0, transport=0
        for (int i = 0; i < 1000; i++) {
            state = state.integrateCopy(0.0, 0.0, stencil, params);
        }
        
        assertEquals(0.0, state.getActivation(), 1e-12, "Activation should remain zero");
        assertEquals(0.0, state.getMemory(), 1e-12, "Memory should remain zero");
        assertEquals(0.0, state.getFieldDepth(), 1e-12, "Field depth should remain zero");
        assertEquals(0.0, state.getBaseline(), 1e-12, "Baseline should remain zero");
        assertEquals(0.5, state.getStructuralResistance(), 1e-3,
            "Idle resistance should remain near neutral (0.5)");
    }

    @Test
    public void T6_seededGrid_noInput_bounded() {
        // Create 3x3 grid, all zero except center
        SubstrateState[][] grid = new SubstrateState[3][3];
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                grid[x][z] = new SubstrateState(0.0, 0.0, 0.0, 0.0);
            }
        }
        grid[1][1] = new SubstrateState(0.042, 0.0, 0.0, 0.0); // Center seeded
        
        ParameterSet params = ParameterSet.runtime();
        
        // Run 1000 integration steps with zero external input
        for (int step = 0; step < 1000; step++) {
            // Compute transport for all cells
            double[][] transport = new double[3][3];
            for (int x = 0; x < 3; x++) {
                for (int z = 0; z < 3; z++) {
                    ChunkPos pos = new ChunkPos(x, z);
                    SubstrateState center = grid[x][z];
                    
                    SubstrateTransport.NeighborLookup lookup = neighborPos -> {
                        int nx = neighborPos.x - pos.x;
                        int nz = neighborPos.z - pos.z;
                        if (nx >= 0 && nx < 3 && nz >= 0 && nz < 3) {
                            return grid[nx][nz];
                        }
                        return null;
                    };
                    
                    transport[x][z] = SubstrateTransport.computeIncoming(pos, center, params, lookup);
                }
            }
            
            // Integrate all cells with zero external input
            for (int x = 0; x < 3; x++) {
                for (int z = 0; z < 3; z++) {
                    grid[x][z] = grid[x][z].integrateCopy(0.0, transport[x][z], new SpatialStencil(), params);
                }
            }
        }
        
        // Assert after 1000 steps
        double centerA = grid[1][1].getActivation();
        double sumA = 0.0, sumM = 0.0;
        for (int x = 0; x < 3; x++) {
            for (int z = 0; z < 3; z++) {
                sumA += grid[x][z].getActivation();
                sumM += grid[x][z].getMemory();
                assertTrue(Double.isFinite(grid[x][z].getActivation()), "Activation should be finite");
                assertTrue(grid[x][z].getActivation() >= 0.0, "Activation should be non-negative");
            }
        }
        
        double meanA = sumA / 9.0;
        double meanM = sumM / 9.0;
        
        assertTrue(centerA < 0.05, "Center activation should decay, not amplify");
        assertTrue(meanA < 0.005, "Mean activation should be very small");
        assertTrue(meanM < 0.001, "Mean memory should be very small");
    }

    @Test
    public void T7_largeGrid_noInput_bounded() {
        // Create 5x5 grid, center seeded with 0.042
        SubstrateState[][] grid = new SubstrateState[5][5];
        for (int x = 0; x < 5; x++) {
            for (int z = 0; z < 5; z++) {
                grid[x][z] = new SubstrateState(0.0, 0.0, 0.0, 0.0);
            }
        }
        grid[2][2] = new SubstrateState(0.042, 0.0, 0.0, 0.0); // Center seeded
        
        ParameterSet params = ParameterSet.runtime();
        
        // Run 1000 integration steps with zero external input
        for (int step = 0; step < 1000; step++) {
            // Compute transport for all cells
            double[][] transport = new double[5][5];
            for (int x = 0; x < 5; x++) {
                for (int z = 0; z < 5; z++) {
                    ChunkPos pos = new ChunkPos(x, z);
                    SubstrateState center = grid[x][z];
                    
                    SubstrateTransport.NeighborLookup lookup = neighborPos -> {
                        int nx = neighborPos.x - pos.x;
                        int nz = neighborPos.z - pos.z;
                        if (nx >= 0 && nx < 5 && nz >= 0 && nz < 5) {
                            return grid[nx][nz];
                        }
                        return null;
                    };
                    
                    transport[x][z] = SubstrateTransport.computeIncoming(pos, center, params, lookup);
                }
            }
            
            // Integrate all cells with zero external input
            for (int x = 0; x < 5; x++) {
                for (int z = 0; z < 5; z++) {
                    grid[x][z] = grid[x][z].integrateCopy(0.0, transport[x][z], new SpatialStencil(), params);
                }
            }
        }
        
        // Assert max A across 25 cells < 0.05
        double maxA = 0.0;
        for (int x = 0; x < 5; x++) {
            for (int z = 0; z < 5; z++) {
                maxA = Math.max(maxA, grid[x][z].getActivation());
                assertTrue(Double.isFinite(grid[x][z].getActivation()), "Activation should be finite");
            }
        }
        
        assertTrue(maxA < 0.05, "Max activation should be < 0.05");
    }

    @Test
    public void T8_irregularDegree_conservation() {
        // Create 5 cells in an L-shape (degrees 1, 2, 2, 2, 3)
        // Map positions to states
        Map<ChunkPos, SubstrateState> grid = new java.util.HashMap<>();
        ChunkPos[] positions = {
            new ChunkPos(0, 0),  // degree 1
            new ChunkPos(1, 0),  // degree 2
            new ChunkPos(2, 0),  // degree 2
            new ChunkPos(2, 1),  // degree 2
            new ChunkPos(2, 2)   // degree 1
        };
        
        for (int i = 0; i < 5; i++) {
            grid.put(positions[i], new SubstrateState(0.1 + i * 0.15, 0.0, 0.0, 0.0)); // Distinct nonzero A
        }
        
        ParameterSet params = ParameterSet.runtime();
        
        // Sum over edges: each edge should contribute F_ij + F_ji = 0
        double edgeSum = 0.0;
        for (int i = 0; i < 5; i++) {
            ChunkPos pos = positions[i];
            SubstrateState center = grid.get(pos);
            
            // Check only forward neighbors to avoid double-counting
            int[] dx = {0, 1, 1};
            int[] dz = {1, 0, 1};
            
            for (int d = 0; d < 3; d++) {
                ChunkPos neighborPos = new ChunkPos(pos.x + dx[d], pos.z + dz[d]);
                SubstrateState neighbor = grid.get(neighborPos);
                
                if (neighbor != null) {
                    // Flux from center to neighbor
                    SubstrateTransport.NeighborLookup lookup1 = p -> {
                        if (p.equals(neighborPos)) return neighbor;
                        return null;
                    };
                    double flux1 = SubstrateTransport.computeRawFlux(pos, center, params, lookup1);
                    
                    // Flux from neighbor to center
                    SubstrateTransport.NeighborLookup lookup2 = p -> {
                        if (p.equals(pos)) return center;
                        return null;
                    };
                    double flux2 = SubstrateTransport.computeRawFlux(neighborPos, neighbor, params, lookup2);
                    
                    edgeSum += flux1 + flux2;
                }
            }
        }
        
        assertEquals(0.0, edgeSum, 1e-9, "Graph-sum invariant should hold for irregular degree graph");
    }
}
