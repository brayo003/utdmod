# UTD Experiment Report — utd-1-movement

## Identity

| field | value |
|---|---|
| protocol | MOVEMENT |
| protocol_id | movement:waypoints=3:start=(-21,19) |
| final_state | FAILED |
| completion_reason | no valid baseline telemetry |
| world_seed | 20261205 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605;complete=false;verified=false |
| start_coordinates | -337, 68, 305 |
| start_tick | 14593 |
| end_tick | 15794 |

## Chunks

- target: [-19,19]
- observation: [-18,19, -20,19, -19,20, -19,18]
- control: []

## Intervention

```
{
  "type": "MOVEMENT",
  "target_chunk_x": -19,
  "target_chunk_z": 19,
  "description": "Traverse 3 waypoints without mining or building",
  "route": [
    {
      "x": -21,
      "z": 19
    },
    {
      "x": -20,
      "z": 19
    },
    {
      "x": -19,
      "z": 19
    }
  ],
  "parameters": {
    "waypoint_count": 3
  }
}
```

Completion: {requested=true, executed=false, status=UNKNOWN, blocks_mined=0, blocks_placed=0, chunks_traversed=0}

## Initial Substrate State

_No baseline substrate state captured._

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 14593 | experiment created |
| INITIALIZING | BASELINE | 14594 | initialized |
| BASELINE | FAILED | 15794 | no valid baseline telemetry |

## Recovery

```
{
  "mean_peak_activation": null,
  "mean_final_activation": null,
  "peak_tick": null,
  "recovery_start_tick": null,
  "time_to_peak_ticks": null,
  "residual_fraction_of_peak": null
}
```

## Intervention vs Control

```
{
  "comparison_valid": false,
  "comparison_suppressed_reason": "experiment_classification=INCOMPLETE_MISSING_TARGET: no valid BASELINE observations for target chunk",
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

## Missing / Invalid Observations

```
{
  "valid_by_phase": {},
  "invalid_by_phase": {
    "BASELINE": 1205
  },
  "invalid_reasons": {
    "no substrate state at chunk": 1205
  },
  "warnings": [
    "BASELINE: no valid telemetry captured (1205 attempts)"
  ],
  "has_missing_data": true
}
```

## Reproducibility

```
{
  "movement:waypoints=3:start=(-21,19)": {
    "run_count": 1,
    "identifiers": [
      "utd-1-movement"
    ],
    "mean_peak_activation": null,
    "stddev_peak_activation": null,
    "mean_integrated_activation": null,
    "stddev_integrated_activation": null
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
