# UTD Experiment Report — utd-3-mining

## Identity

| field | value |
|---|---|
| protocol | MINING |
| protocol_id | mining:minecraft:oak_log:16 |
| final_state | COMPLETED |
| completion_reason | recovery complete |
| world_seed | 20261205 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605;complete=false;verified=false |
| start_coordinates | 3000, 79, 3000 |
| start_tick | 65711 |
| end_tick | 71993 |

## Chunks

- target: [187,187]
- observation: [188,187, 186,187, 187,188, 187,186]
- control: [191,187]

## Intervention

```
{
  "type": "MINING",
  "target_chunk_x": 187,
  "target_chunk_z": 187,
  "description": "Mine 16 minecraft:oak_log in chunk (187,187)",
  "route": [],
  "parameters": {
    "block_id": "minecraft:oak_log",
    "target_block_count": 16
  }
}
```

Completion: {requested=true, executed=true, status=COMPLETED, counts_available=true, blocks_mined=16, blocks_placed=0, chunks_traversed=0, intervention_id=utd-3-mining#2, verification={intervention_id=utd-3-mining#2, transport_state=COMPLETED, baritone_available=true, observed=true, block_id=minecraft:oak_log, blocks_removed=16, requested_block_count=16, verified=true, resulting_state=minecraft:air, target_chunk_x=187, target_chunk_z=187, affected_chunks=[187,187]}}

## Initial Substrate State

- `187,187`: {activation=3.326974997261817E-5, memory=0.0, depth=2.3378686672901106E-4, baseline=1.80018624898726E-4, structural_resistance=0.5}

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 65711 | experiment created |
| INITIALIZING | BASELINE | 65712 | initialized |
| BASELINE | INTERVENTION | 66912 | baseline complete |
| INTERVENTION | OBSERVATION | 67193 | intervention completed |
| OBSERVATION | RECOVERY | 68393 | observation complete |
| RECOVERY | COMPLETED | 71993 | recovery complete |

## Recovery

```
{
  "mean_peak_activation": 0.015718179338406295,
  "mean_final_activation": 4.125213823303536E-5,
  "peak_tick": 67213,
  "recovery_start_tick": 68393,
  "time_to_peak_ticks": 301,
  "residual_fraction_of_peak": 0.0026244857845742087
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
| (187,187) | target | 0.0 | 0.000009 | 0.020144 | 0.020135 |
| (188,187) | observation | 1.0 |  | 0.014612 |  |
| (186,187) | observation | 1.0 |  | 0.014612 |  |
| (187,188) | observation | 1.0 |  | 0.014612 |  |
| (187,186) | observation | 1.0 |  | 0.014612 |  |

## Missing / Invalid Observations

```
{
  "valid_by_phase": {
    "BASELINE": 241,
    "INTERVENTION": 241,
    "OBSERVATION": 1205,
    "RECOVERY": 3605
  },
  "invalid_by_phase": {
    "BASELINE": 1205,
    "INTERVENTION": 101,
    "OBSERVATION": 241,
    "RECOVERY": 721
  },
  "invalid_reasons": {
    "no substrate state at chunk": 2268
  },
  "warnings": [],
  "has_missing_data": true
}
```

## Reproducibility

```
{
  "mining:minecraft:oak_log:16": {
    "run_count": 1,
    "identifiers": [
      "utd-3-mining"
    ],
    "mean_peak_activation": 0.02014403236107567,
    "stddev_peak_activation": null,
    "mean_integrated_activation": 8.889346689715447,
    "stddev_integrated_activation": null
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
