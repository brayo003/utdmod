# UTD Experiment Report — utd-1-mining

## Identity

| field | value |
|---|---|
| protocol | MINING |
| protocol_id | mining:minecraft:oak_log:100 |
| final_state | FAILED |
| completion_reason | intervention timed out |
| world_seed | 1393577848007321342 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=60873519aa1c04c5c63f4baf2dc82c82f1728cb45d4df59ea6235bdeeb80946e;complete=false;verified=false |
| start_coordinates | -528, 70, -240 |
| start_tick | 40105 |
| end_tick | 44906 |

## Chunks

- target: [-33,-15]
- observation: [-32,-15, -34,-15, -33,-14, -33,-16]
- control: [-33,-18]

## Intervention

```
{
  "type": "MINING",
  "target_chunk_x": -33,
  "target_chunk_z": -15,
  "description": "Mine 100 minecraft:oak_log in chunk (-33,-15)",
  "route": [],
  "parameters": {
    "block_id": "minecraft:oak_log",
    "target_block_count": 100
  }
}
```

Completion: {requested=true, executed=true, status=FAILED, counts_available=true, blocks_mined=0, blocks_placed=0, chunks_traversed=0, intervention_id=utd-1-mining#1, failure_reason=intervention exceeded 3600 ticks without completion, verification={intervention_id=utd-1-mining#1, transport_state=RUNNING, baritone_available=true, observed=true, block_id=minecraft:oak_log, blocks_removed=0, requested_block_count=100, verified=false, resulting_state=minecraft:air, target_chunk_x=-33, target_chunk_z=-15, affected_chunks=[]}}

## Initial Substrate State

- `-33,-15`: {activation=5.092924192837835E-22, memory=0.2756289364272918, depth=0.0029734786936005545, baseline=0.16500984669999366, structural_resistance=0.01598324491183436}
- `-32,-15`: {activation=4.552356513887871E-22, memory=0.2667261513673948, depth=0.0030739864726855737, baseline=0.16450279797853481, structural_resistance=0.5}
- `-34,-15`: {activation=6.799085724464462E-22, memory=0.03142046848624727, depth=1.18204669476288E-4, baseline=0.02834090668110332, structural_resistance=0.5}
- `-33,-14`: {activation=5.02787343585723E-22, memory=0.2399572705567075, depth=0.0021733475810861427, baseline=0.14836654603594548, structural_resistance=0.5}
- `-33,-16`: {activation=5.5197767210450865E-22, memory=0.23353463196947802, depth=0.002776956179258812, baseline=0.14470865545213138, structural_resistance=0.5}

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 40105 | experiment created |
| INITIALIZING | BASELINE | 40106 | initialized |
| BASELINE | INTERVENTION | 41306 | baseline complete |
| INTERVENTION | FAILED | 44906 | intervention timed out |

## Recovery

```
{
  "mean_peak_activation": 5.398403317618497E-22,
  "mean_final_activation": 5.329119877012265E-29,
  "peak_tick": 40106,
  "recovery_start_tick": null,
  "time_to_peak_ticks": -1200,
  "residual_fraction_of_peak": 9.871659384210671E-8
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
| (-33,-15) | target | 0.0 | 0.000000 | 0.000000 | 0.000000 |
| (-32,-15) | observation | 1.0 | 0.000000 | 0.000000 | 0.000000 |
| (-34,-15) | observation | 1.0 | 0.000000 | 0.000000 | 0.000000 |
| (-33,-14) | observation | 1.0 | 0.000000 | 0.000000 | 0.000000 |
| (-33,-16) | observation | 1.0 | 0.000000 | 0.000000 | 0.000000 |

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
  "mining:minecraft:oak_log:100": {
    "run_count": 1,
    "identifiers": [
      "utd-1-mining"
    ],
    "mean_peak_activation": 9.238972375670198E-24,
    "stddev_peak_activation": null,
    "mean_integrated_activation": 1.526219005484476E-19,
    "stddev_integrated_activation": null
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
