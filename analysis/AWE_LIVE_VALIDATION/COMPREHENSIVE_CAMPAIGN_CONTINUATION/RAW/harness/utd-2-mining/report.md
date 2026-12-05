# UTD Experiment Report — utd-2-mining

## Identity

| field | value |
|---|---|
| protocol | MINING |
| protocol_id | mining:minecraft:dark_oak_log:100 |
| final_state | FAILED |
| completion_reason | intervention timed out |
| world_seed | 20261205 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605;complete=false;verified=false |
| start_coordinates | -472, 72, 391 |
| start_tick | 35893 |
| end_tick | 40694 |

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

Completion: {requested=true, executed=true, status=FAILED, counts_available=true, blocks_mined=0, blocks_placed=0, chunks_traversed=0, intervention_id=utd-2-mining#2, failure_reason=intervention exceeded 3600 ticks without completion, verification={intervention_id=utd-2-mining#2, transport_state=RUNNING, baritone_available=true, observed=true, block_id=minecraft:dark_oak_log, blocks_removed=0, requested_block_count=100, verified=false, resulting_state=minecraft:air, target_chunk_x=-30, target_chunk_z=24, affected_chunks=[]}}

## Initial Substrate State

- `-30,24`: {activation=7.460083455417896E-4, memory=0.25358147950417614, depth=0.007276357524877507, baseline=0.15529808142258786, structural_resistance=0.5}
- `-29,24`: {activation=2.695609933181707E-4, memory=0.1918970172558877, depth=0.0037459448239949033, baseline=0.11966043295952285, structural_resistance=0.5}
- `-31,24`: {activation=2.695974253994389E-4, memory=0.1896071075999499, depth=0.0035429508539383675, baseline=0.11828015458605189, structural_resistance=0.5}
- `-30,25`: {activation=2.695819583451767E-4, memory=0.19058015944854978, depth=0.0036264081678317726, baseline=0.1188694536250949, structural_resistance=0.5}
- `-30,23`: {activation=2.6956010711565333E-4, memory=0.1919540940546778, depth=0.0037494094662570013, baseline=0.11968562297244965, structural_resistance=0.5}

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 35893 | experiment created |
| INITIALIZING | BASELINE | 35894 | initialized |
| BASELINE | INTERVENTION | 37094 | baseline complete |
| INTERVENTION | FAILED | 40694 | intervention timed out |

## Recovery

```
{
  "mean_peak_activation": 4.3255405114897403E-4,
  "mean_final_activation": 1.1047587764238399E-12,
  "peak_tick": 35944,
  "recovery_start_tick": null,
  "time_to_peak_ticks": -1150,
  "residual_fraction_of_peak": 2.554036364910509E-9
}
```

## Intervention vs Control

```
{
  "comparison_valid": false,
  "comparison_suppressed_reason": "experiment_classification=FAILED_INTERVENTION: intervention status=FAILED",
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
| (-30,24) | target | 0.0 | 0.000113 | 0.000746 | 0.000633 |
| (-29,24) | observation | 1.0 | 0.000098 | 0.000354 | 0.000256 |
| (-31,24) | observation | 1.0 | 0.000098 | 0.000354 | 0.000256 |
| (-30,25) | observation | 1.0 | 0.000098 | 0.000354 | 0.000256 |
| (-30,23) | observation | 1.0 | 0.000098 | 0.000354 | 0.000256 |

## Missing / Invalid Observations

```
{
  "valid_by_phase": {
    "BASELINE": 1205,
    "INTERVENTION": 3605
  },
  "invalid_by_phase": {
    "BASELINE": 241,
    "INTERVENTION": 721
  },
  "invalid_reasons": {
    "no substrate state at chunk": 962
  },
  "warnings": [],
  "has_missing_data": true
}
```

## Reproducibility

```
{
  "mining:minecraft:dark_oak_log:100": {
    "run_count": 2,
    "identifiers": [
      "utd-1-mining",
      "utd-2-mining"
    ],
    "mean_peak_activation": 0.019170422917249,
    "stddev_peak_activation": 0.027105328832132413,
    "mean_integrated_activation": 23.115234036338308,
    "stddev_integrated_activation": 32.4984057562971
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
