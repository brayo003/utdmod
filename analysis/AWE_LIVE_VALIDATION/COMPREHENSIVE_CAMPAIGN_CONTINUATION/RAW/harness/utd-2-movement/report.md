# UTD Experiment Report — utd-2-movement

## Identity

| field | value |
|---|---|
| protocol | MOVEMENT |
| protocol_id | movement:waypoints=3:start=(-21,19) |
| final_state | COMPLETED |
| completion_reason | recovery complete |
| world_seed | 20261205 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605;complete=false;verified=false |
| start_coordinates | -340, 66, 312 |
| start_tick | 18514 |
| end_tick | 25362 |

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

Completion: {requested=true, executed=true, status=COMPLETED, counts_available=false, blocks_mined=0, blocks_placed=0, chunks_traversed=0, intervention_id=utd-2-movement#1, verification={intervention_id=utd-2-movement#1, transport_state=COMPLETED, baritone_available=true}}

## Initial Substrate State

- `-19,19`: {activation=7.627599120971089E-4, memory=0.0, depth=3.8855167785350033E-4, baseline=5.506383016350407E-4, structural_resistance=0.5}
- `-18,19`: {activation=9.058149536147462E-4, memory=0.0, depth=5.859238895157769E-4, baseline=8.437244783582503E-4, structural_resistance=0.5}
- `-20,19`: {activation=7.04365387326127E-4, memory=0.0, depth=3.5240447292386355E-4, baseline=4.7511688229218797E-4, structural_resistance=0.5}

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 18514 | experiment created |
| INITIALIZING | BASELINE | 18515 | initialized |
| BASELINE | INTERVENTION | 19715 | baseline complete |
| INTERVENTION | OBSERVATION | 20562 | intervention completed |
| OBSERVATION | RECOVERY | 21762 | observation complete |
| RECOVERY | COMPLETED | 25362 | recovery complete |

## Recovery

```
{
  "mean_peak_activation": 0.180274793676147,
  "mean_final_activation": 6.518430204618398E-5,
  "peak_tick": 20520,
  "recovery_start_tick": 21762,
  "time_to_peak_ticks": 805,
  "residual_fraction_of_peak": 3.615830073464609E-4
}
```

## Intervention vs Control

```
{
  "comparison_valid": false,
  "comparison_suppressed_reason": "experiment_classification=INCOMPLETE_MISSING_CONTROL: no control chunks configured — experiment has no comparison design",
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
| (-19,19) | target | 0.0 | 0.000224 | 0.128805 | 0.128581 |
| (-18,19) | observation | 1.0 | 0.000244 | 0.052071 | 0.051827 |
| (-20,19) | observation | 1.0 | 0.000216 | 0.359949 | 0.359733 |

## Missing / Invalid Observations

```
{
  "valid_by_phase": {
    "BASELINE": 723,
    "INTERVENTION": 510,
    "OBSERVATION": 723,
    "RECOVERY": 2163
  },
  "invalid_by_phase": {
    "BASELINE": 482,
    "INTERVENTION": 340,
    "OBSERVATION": 482,
    "RECOVERY": 1442
  },
  "invalid_reasons": {
    "no substrate state at chunk": 2746
  },
  "warnings": [],
  "has_missing_data": true
}
```

## Reproducibility

```
{
  "movement:waypoints=3:start=(-21,19)": {
    "run_count": 2,
    "identifiers": [
      "utd-1-movement",
      "utd-2-movement"
    ],
    "mean_peak_activation": 0.12880496818046797,
    "stddev_peak_activation": null,
    "mean_integrated_activation": 68.31952793385835,
    "stddev_integrated_activation": null
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
