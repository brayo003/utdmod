# UTD Multi-Aspect Follow-on Gate v4

**Status:** candidate-model tests passed; not production implementation or balance validation.

## Tests run

### 1. Dynamic equal-aggregate test

Two isolated regions begin with the same simple aggregate modal sum, 0.65, and the same general substrate state. No further events are applied for one simulated hour.

- Region A starts industrial `0.40` + thermal `0.25`.
- Region B starts arcane `0.50` + entropic `0.15`.

Results after one hour under the v3 channel decay rules:

| Metric | Region A | Region B |
|---|---:|---:|
| Initial modal sum | 0.650 | 0.650 |
| Final modal sum | 0.311658 | 0.592397 |
| Dominant channel | Industrial | Arcane |
| Significant channels | Industrial | Arcane |

The sums diverge because the candidate assigns different decay timescales to different channels. This demonstrates that equal initial aggregate magnitude does not force equal subsequent evolution. It is not proof that these specific decay constants are correct for gameplay.

### 2. Spatial transport graph tests

Conservative pairwise transport was tested on 1×1, 1×5, 3×3, 5×5, and 7×3 grids, plus a four-arm multi-corridor graph. Each regular grid ran 2,000 explicit update steps.

- Maximum observed graph-sum error was approximately `3.2e-14` on the 5×5 grid.
- All values stayed within `[0,1]` in the tested cases.
- The multi-corridor snapshot's summed net flux was within floating-point roundoff of zero.

These tests validate the pairwise graph operator and this timestep for the tested initial conditions. They do not validate every production transport term or arbitrary parameter values.

### 3. Depth-flow term sensitivity

Thirty-six combinations varied normalized flow, the Depth flow coefficient, and structural resistance. Contract checks confirmed:

- no flow produces zero contribution from the flow term;
- increasing normalized flow increases that term for fixed other parameters;
- increasing its coefficient increases the contribution;
- increasing resistance attenuates it.

This is a term-level mathematical check, not a full calibration run.

## Decision

The next research milestone is now better specified: the candidate supports (a) a Depth ledger fed by multiple field sources, (b) spatially conservative transport on tested graphs, and (c) modal histories that remain distinguishable even when their initial aggregate is equal.

Before porting to Java, the next tests should be broader parameter sweeps of the complete coupled model, multi-channel propagation under simultaneous sources, save/reload and provenance retention, and comparison with the intended production integration cadence. The production source remains unchanged.
