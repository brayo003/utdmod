# Task E Geometry Redesign

## 1. Defect and source-verified Java constraints

Original Phase 4 Task E placed the event-present source at `(0,0)` and the wrong/sham source
at `(2,0)`, with receiver at `(d,0)` and candidate list `x=-1..d+1`. That sham is closer to
d2/d3 receivers than the source, invalidating the wrong-location control.

Source inspection of production Java transport (`SubstrateTransport`, `ChunkTensionData`,
`SpatialStencil`, `MinecraftObservationAdapter`) shows:

- Default `v3FieldDepthRadius = 0`, so `maxSearchRadius = 1`; only cardinal 4-neighbour
  chunks exchange flux per integration step, with distance weight and local modifiers.
- Only candidate chunks are staged/committed; boundary inclusion changes dynamics.
- Publication is atomic after commit; observation reads only the published snapshot.
- Compact observation samples SELF, W and E blocks (activation and memory), so directional
  W/E ordering is observable and cannot be ignored.

## 2. Registered mirrored geometry

Corrective Task E (`CorrectiveTaskEnvironment`) uses:

- correct source chunk: `HUB = (0,0)`;
- receiver chunk: `(d, 0)` for `d in {0,1,2,3}`;
- matched sham source chunk: `(2d, 0)`, the mirror of `(0,0)` across the receiver vertical
  axis;
- candidate window: all `x = -1 .. 2d+1` at `z=0`, which is symmetric around the receiver
  `x=d` for every distance;
- contribution count 4 per call for 5 substeps, then integration/observation timing identical
  in both conditions;
- receiver coordinates, initial substrate state, labels, action space, reward rules, seeds,
  and integration/tick timing identical.

For d1–d3 the correct and sham sources are both exactly distance `d` from the receiver on
opposite sides, with mirror-symmetric candidate windows. Under the actual Java transport this
produces identical receiver SELF activation/memory and W/E-swapped neighbour signals. The
observed W/E directional pattern differs (candidate "semantically wrong location" signal),
while accessibility is matched.

**d0 limitation (registered):** at d0 the correct source and receiver are co-located in
`(0,0)`. No distinct chunk has distance 0 from the receiver, so a distinct spatially matched
sham location does not exist. `E_WRONG_MATCHED` at d0 is therefore the co-located degenerate
case (identical target/observation to B_SHARED). It is reported separately and never used to
claim a correct-vs-sham advantage; d0 supports only local accessibility/retrieval vs null
controls.

## 3. Implemented Task E conditions

- `B_SHARED`: event-present contribution at correct source `(0,0)`.
- `E_WRONG_MATCHED`: event-present contribution at mirrored sham `(2d,0)`.
- `E_ABLATION`: contribution service called with `enabled=false` for event-present episodes.
- `E_CLEARED`: correct contribution executes; receiver substrate slice zeroed.
- `E_DELAYED`: correct event-present contribution delayed until after receiver decision.
- `E_IRRELEVANT`: correct contribution executes; receiver observes fixed constant substrate
  vector independent of contribution/state.
- `E_ABSENT`: no event contribution call at all; event label/action/reward unchanged.

All use the same production contribution/integration/publication/observation path; no
synthetic exposure or direct observation injection is used.

## 4. Empirical verification against Java substrate behaviour

`simulation_lab/marl_phase4_corrective/scripts/verify_geometry.py` used disjoint development
(64 scenarios, base 1,800,000) and validation (64 scenarios, base 1,900,000) cohorts. In each
cohort 34 scenarios were event-present. For d1–d3 (102 matched comparisons per cohort):

- mirrored target checks: correct `(0,0)`, sham `(2d,0)`, receiver `(d,0)` — 102/102;
- identical source impulse/calls, tick and published epoch — 102/102;
- receiver SELF activation/memory difference = `0.0` (tolerance 1e-9);
- W/E mirror swap difference = `0.0` (tolerance 1e-7);
- d0 co-located identical = 34/34.

Measured event-present receiver SELF activation means (same in both cohorts, B_SHARED):
d0 `0.0260224`, d1 `0.00135726`, d2 `3.67031e-5`, d3 `5.04363e-7`; absent-event receiver
substrate maximum = 0.0 at all distances; memory at decision time was 0.0 for this 5-substep
horizon under production memory dynamics. Raw outputs are stored in
`simulation_lab/marl_phase4_corrective/geometry/`.

## 5. Policy handling

Because the corrective spatial window and receiver environment change the observation
distribution (and new mirrored geometry must be learned under the frozen design), Task E
cannot silently reinterpret the original Phase 4 Task E policies. Original Phase 4 Task E
models remain preserved and are not modified. New corrective Task E B_SHARED policies are
trained with separate artifacts/schema, 10 independent seeds (`6101..6110`), matched
architecture/budget to Phase 4, frozen before held-out evaluation. Existing Phase 4 Task E
policies are evaluated only as a labelled reuse diagnostic on the corrective environment, not
used for confirmatory evaluation. All control conditions are evaluation-only under the
frozen corrective B_SHARED policies.
