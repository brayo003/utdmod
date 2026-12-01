# UTD Experiment Report — utd-1-mining

## Identity

| field | value |
|---|---|
| protocol | MINING |
| protocol_id | mining:minecraft:dirt:5 |
| final_state | FAILED |
| completion_reason | intervention timed out |
| world_seed | -738824491 |
| dimension | minecraft:overworld |
| minecraft_version | 1.20.4 |
| fabric_loader_version | 0.18.1 |
| fabric_api_version | 0.97.3+1.20.4 |
| utd_version | 1.4.0-road-ecology |
| provenance_id | artifact=file;jar=a9bb44742335a509f13e980ec7ff0ab666c867adae3de7b92ae8a3a7f626a57e;complete=false;verified=false |
| start_coordinates | 169, 81, -45 |
| start_tick | 5641 |
| end_tick | 10442 |

## Chunks

- target: [10,-3]
- observation: [11,-3, 9,-3, 10,-2, 10,-4]
- control: [14,-3]

## Intervention

```
{
  "type": "MINING",
  "target_chunk_x": 10,
  "target_chunk_z": -3,
  "description": "Mine 5 minecraft:dirt in chunk (10,-3)",
  "route": [],
  "parameters": {
    "block_id": "minecraft:dirt",
    "target_block_count": 5
  }
}
```

Completion: {requested=true, executed=true, status=FAILED, counts_available=true, blocks_mined=37, blocks_placed=0, chunks_traversed=0, intervention_id=utd-1-mining#1, failure_reason=intervention exceeded 3600 ticks without completion, verification={intervention_id=utd-1-mining#1, transport_state=RUNNING, baritone_available=true, observed=true, block_id=minecraft:dirt, blocks_removed=37, requested_block_count=5, verified=true, resulting_state=minecraft:air, target_chunk_x=10, target_chunk_z=-3, affected_chunks=[10,-3]}}

## Initial Substrate State

- `10,-3`: {activation=4.2487620757392404E-10, memory=0.0, depth=7.639426980530864E-6, baseline=4.124004346723589E-6, structural_resistance=0.5}

## Lifecycle Transitions

| from | to | tick | reason |
|---|---|---|---|
| NONE | INITIALIZING | 5641 | experiment created |
| INITIALIZING | BASELINE | 5642 | initialized |
| BASELINE | INTERVENTION | 6842 | baseline complete |
| INTERVENTION | FAILED | 10442 | intervention timed out |

## Recovery

```
{
  "mean_peak_activation": 0.06421549157606338,
  "mean_final_activation": 0.021651114393070017,
  "peak_tick": 10232,
  "recovery_start_tick": null,
  "time_to_peak_ticks": 3390,
  "residual_fraction_of_peak": 0.337163414336309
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
| (10,-3) | target | 0.0 | 0.000000 | 0.047444 | 0.047444 |
| (11,-3) | observation | 1.0 |  | 0.029994 |  |
| (10,-2) | observation | 1.0 |  | 0.115209 |  |

## Missing / Invalid Observations

```
{
  "valid_by_phase": {
    "BASELINE": 241,
    "INTERVENTION": 1705
  },
  "invalid_by_phase": {
    "BASELINE": 1205,
    "INTERVENTION": 2621
  },
  "invalid_reasons": {
    "no substrate state at chunk": 3826
  },
  "warnings": [],
  "has_missing_data": true
}
```

## Reproducibility

```
{
  "mining:minecraft:dirt:5": {
    "run_count": 1,
    "identifiers": [
      "utd-1-mining"
    ],
    "mean_peak_activation": 0.04744351717732162,
    "stddev_peak_activation": null,
    "mean_integrated_activation": 79.68253772456936,
    "stddev_integrated_activation": null
  }
}
```

## Interpretation Notes

- Observed differences are descriptive only; they are not causal proof.
- Missing telemetry is recorded as invalid, never coerced to zero.
- Requested actions are not treated as completed actions.
