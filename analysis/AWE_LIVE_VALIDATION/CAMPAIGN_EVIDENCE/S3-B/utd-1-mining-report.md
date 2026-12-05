# UTD Experiment Report — utd-1-mining

## Identity

| field | value |
|---|---|
| protocol | MINING |
| protocol_id | mining:minecraft:dark_oak_log:100 |
| final_state | COMPLETED |
| completion_reason | recovery complete |
| world_seed | 20261205 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605;complete=false;verified=false |
| start_coordinates | -472, 72, 391 |
| start_tick | 22337 |
| end_tick | 29616 |

## Chunks

- target: [-30,24]
- observation: [-29,24, -31,24, -30,25, -30,23]
- control: [-28,25]

## Intervention

```
{
  "type": "MINING",
  "target_chunk_x": -30,
  "target_chunk_z": 24,
  "description": "Mine 100 minecraft:dark_oak_log in chunk (-30,24)",
  "route": [],
  "parameters": {
    "block_id": "minecraft:dark_oak_log",
    "target_block_count": 100
  }
}
```

Completion: {requested=true, executed=true, status=COMPLETED, counts_available=true, blocks_mined=104, blocks_placed=0, chunks_traversed=0, intervention_id=utd-1-mining#1, verification={intervention_id=utd-1-mining#1, transport_state=COMPLETED, baritone_available=true, observed=true, block_id=minecraft:dark_oak_log, blocks_removed=104, requested_block_count=100, verified=true, resulting_state=minecraft:air, target_chunk_x=-30, target_chunk_z=24, affected_chunks=[-30,24]}}

## Initial Substrate State

- `-30,24`: {activation=8.508183778910538E-14, memory=0.0, depth=6.447032317722552E-4, baseline=3.4764255535890616E-4, structural_resistance=0.5}

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 22337 | experiment created |
| INITIALIZING | BASELINE | 22338 | initialized |
| BASELINE | INTERVENTION | 23538 | baseline complete |
| INTERVENTION | OBSERVATION | 24816 | intervention completed |
| OBSERVATION | RECOVERY | 26016 | observation complete |
| RECOVERY | COMPLETED | 29616 | recovery complete |

## Recovery

```
{
  "mean_peak_activation": 0.031997100151137256,
  "mean_final_activation": 2.5663687857986122E-9,
  "peak_tick": 24313,
  "recovery_start_tick": 26016,
  "time_to_peak_ticks": 775,
  "residual_fraction_of_peak": 8.020629287268075E-8
}
```

## Intervention vs Control

```
{
  "comparison_valid": false,
  "comparison_suppressed_reason": "experiment_classification=INCOMPLETE_MISSING_CONTROL: no valid BASELINE observations for control chunk",
  "target_mean_peak_activation": null,
  "control_mean_peak_activation": null,
  "target_mean_delta_activation": null,
  "control_mean_delta_activation": null,
  "observed_delta_difference": null
}
```

## Spatial Response (by chunk distance from target)

| chunk | role | distance | baseline A | peak A | delta A |
|---|---|---|---|---|---|
| (-30,24) | target | 0.0 | 0.000000 | 0.038337 | 0.038337 |
| (-29,24) | observation | 1.0 |  | 0.030412 |  |
| (-31,24) | observation | 1.0 |  | 0.030412 |  |
| (-30,25) | observation | 1.0 |  | 0.030412 |  |
| (-30,23) | observation | 1.0 |  | 0.030412 |  |

## Missing / Invalid Observations

```
{
  "valid_by_phase": {
    "BASELINE": 241,
    "INTERVENTION": 1248,
    "OBSERVATION": 1205,
    "RECOVERY": 3605
  },
  "invalid_by_phase": {
    "BASELINE": 1205,
    "INTERVENTION": 288,
    "OBSERVATION": 241,
    "RECOVERY": 721
  },
  "invalid_reasons": {
    "no substrate state at chunk": 2455
  },
  "warnings": [],
  "has_missing_data": true
}
```

## Reproducibility

```
{
  "mining:minecraft:dark_oak_log:100": {
    "run_count": 1,
    "identifiers": [
      "utd-1-mining"
    ],
    "mean_peak_activation": 0.03833678474074107,
    "stddev_peak_activation": null,
    "mean_integrated_activation": 46.09507712436792,
    "stddev_integrated_activation": null
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
