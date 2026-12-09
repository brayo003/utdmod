# S Reference Harness — Results Summary

Java memoryFormationThreshold = 0.012; Python MARL = 0.02

## A
```json
{
  "name": "A_neutral_stability",
  "model": "JavaRef",
  "n_steps": 2000,
  "S_initial": 0.5,
  "S_final": 0.5,
  "S_min": 0.5,
  "S_max": 0.5,
  "max_abs_dev_from_neutral": 0.0,
  "verdict": "PASS"
}
```

## B
```json
{
  "name": "B_sustained_qualifying_activation",
  "model": "JavaRef",
  "input_per_step": 0.012000000000000002,
  "n_steps": 9000,
  "seconds": 2250.0,
  "first_stable_tick": 2787,
  "first_gate_positive_tick": 3267,
  "first_gate_full_tick": null,
  "first_S_above_neutral_tick": 3269,
  "A_steady": 0.08008492658322132,
  "M_steady": 1.0281050315218971,
  "D_steady": 0.6464960945205257,
  "B_steady": 0.5821238463252625,
  "burst_steady": 0.011999999999999986,
  "S_max": 0.6227661593070767,
  "S_final": 0.6222698457607416,
  "verdict": "S FORMED"
}
```

## B_search_qualifying_input
```json
{
  "ext": 0.012000000000000002,
  "A": 0.07986701484563416,
  "M": 0.7186324549447911,
  "D": 0.3744122115955059,
  "burst": 0.011999999999999986
}
```

## C
```json
{
  "name": "C_intermittent_activation",
  "model": "JavaRef",
  "pattern": "[0.05 x100, 0.0 x100] x40",
  "n_steps": 8000,
  "stability_timer_resets": 77,
  "max_stab_timer_s": 8.5,
  "max_stability_gate": 0.0,
  "max_S": 0.5,
  "S_final": 0.25978000801012885,
  "verdict": "S INERT"
}
```

## D
```json
{
  "name": "D_excessive_burst",
  "model": "JavaRef",
  "input_per_step": 0.25,
  "n_steps": 4000,
  "A_steady": 1.4076787994539548,
  "M_steady": 1.9835699120508887,
  "D_steady": 1.7376183628723592,
  "burst_steady": 0.24999999999999972,
  "burst_above_threshold": true,
  "stable_fraction": 0.0,
  "max_stability_gate": 0.0,
  "max_organization_build": 0.0,
  "max_rate_loss": 0.06614999999999982,
  "max_impulse_loss": 0.43320000000000003,
  "S_max": 0.06679999999999997,
  "S_final": 0.0,
  "verdict": "S SUPPRESSED BY BURST"
}
```

## E
```json
{
  "name": "E_mem_depth_then_inactivity",
  "model": "JavaRef",
  "warm_input": 0.05,
  "warm_steps": 4000,
  "A_after_warm": 0.43919743991630517,
  "M_after_warm": 1.84499735325865,
  "D_after_warm": 1.1088296771171824,
  "S_after_warm": 0.0,
  "stab_timer_after_warm": 0.0,
  "first_timer_reset_tick_in_cool": 0,
  "M_final": 0.6651640623792283,
  "D_final": 0.622087315805086,
  "S_final": 0.033527274298629735,
  "S_max_in_cool": 0.033527274298629735,
  "verdict": "S CONTINUED"
}
```

## F
```json
{
  "name": "F_recovery",
  "model": "JavaRef",
  "S_initial": 1.0,
  "S_final": 0.9773793864566085,
  "gap_remaining": 0.4773793864566085,
  "fraction_gap_closed": 0.04524122708678302,
  "expected_gap_after_n_per_step": 0.47737938645667605,
  "verdict": "PASS (matches documented exponential recenter)"
}
```

## H
```json
{
  "name": "H_boundary_conditions",
  "model": "JavaRef",
  "predicate_cases": [
    {
      "field": "A",
      "A": 0.079,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.0,
      "stable": false
    },
    {
      "field": "A",
      "A": 0.079,
      "M": 0.0,
      "D": 0.0,
      "burst": 0.0,
      "stable": false
    },
    {
      "field": "A",
      "A": 0.08,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.0,
      "stable": true
    },
    {
      "field": "A",
      "A": 0.08,
      "M": 0.0,
      "D": 0.0,
      "burst": 0.0,
      "stable": false
    },
    {
      "field": "A",
      "A": 0.081,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.0,
      "stable": true
    },
    {
      "field": "A",
      "A": 0.081,
      "M": 0.0,
      "D": 0.0,
      "burst": 0.0,
      "stable": false
    },
    {
      "field": "M",
      "A": 0.1,
      "M": 0.029,
      "D": 0.05,
      "burst": 0.0,
      "stable": false
    },
    {
      "field": "M",
      "A": 0.1,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.0,
      "stable": true
    },
    {
      "field": "M",
      "A": 0.1,
      "M": 0.031,
      "D": 0.05,
      "burst": 0.0,
      "stable": true
    },
    {
      "field": "D",
      "A": 0.1,
      "M": 0.03,
      "D": 0.049,
      "burst": 0.0,
      "stable": false
    },
    {
      "field": "D",
      "A": 0.1,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.0,
      "stable": true
    },
    {
      "field": "D",
      "A": 0.1,
      "M": 0.03,
      "D": 0.051,
      "burst": 0.0,
      "stable": true
    },
    {
      "field": "burst",
      "A": 0.1,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.039,
      "stable": true
    },
    {
      "field": "burst",
      "A": 0.1,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.04,
      "stable": false
    },
    {
      "field": "burst",
      "A": 0.1,
      "M": 0.03,
      "D": 0.05,
      "burst": 0.041,
      "stable": false
    }
  ],
  "ramp_gate_cases": [
    {
      "timer_s": 119.75,
      "gate": 0.0
    },
    {
      "timer_s": 120.0,
      "gate": 0.0
    },
    {
      "timer_s": 120.25,
      "gate": 0.001388888888888889
    },
    {
      "timer_s": 299.75,
      "gate": 0.9986111111111111
    },
    {
      "timer_s": 300.0,
      "gate": 1.0
    },
    {
      "timer_s": 300.25,
      "gate": 1.0
    }
  ],
  "notes": [
    "A window is inclusive [0.08, 1.0]; below 0.08 -> unstable.",
    "M>=0.03, D>=0.05 inclusive; burst<0.04 strict (0.04 itself fails).",
    "rampGate: 0 until timer>=qualify; then linear ramp to 1.0 at qualify+ramp."
  ]
}
```

## G (telemetry)
```json
{
  "name": "G_telemetry_reconstruction",
  "source_root": "/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server/logs/utd_experiments",
  "runs": [
    {
      "run_id": "2026-12-05T06-06-15",
      "snapshots": 497,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      },
      "A_max": 0.038213000173174354,
      "A_mean": 0.026543471356474144,
      "M_max": 0.25309732455732625,
      "D_max": 0.011524266560477937,
      "S_min": 0.5,
      "S_max": 0.5,
      "burst_max": 0.015343766465407492,
      "ext_max": 0.034,
      "stab_timer_max": 0.0,
      "mem_timer_max": 57.5,
      "stab_timer_ever_positive": false,
      "frac_A_ge_0p08": 0.0,
      "frac_M_ge_0p03": 0.2414486921529175,
      "frac_D_ge_0p05": 0.0,
      "frac_burst_lt_0p04": 1.0,
      "frac_all_four_stable": 0.0,
      "S_ever_above_neutral": false,
      "S_exactly_neutral_all": true
    },
    {
      "run_id": "2026-12-05T08-03-13",
      "snapshots": 0,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      }
    },
    {
      "run_id": "2026-12-05T08-19-36",
      "snapshots": 0,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      }
    },
    {
      "run_id": "2026-12-05T15-36-33",
      "snapshots": 7361,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      },
      "A_max": 0.706031413940303,
      "A_mean": 0.0628457385477254,
      "M_max": 0.5703804598589242,
      "D_max": 0.24680888871794526,
      "S_min": 0.0,
      "S_max": 0.5,
      "burst_max": 0.1829183935030298,
      "ext_max": 0.8120400000000001,
      "stab_timer_max": 0.0,
      "mem_timer_max": 61.25,
      "stab_timer_ever_positive": false,
      "frac_A_ge_0p08": 0.21872028257030296,
      "frac_M_ge_0p03": 0.7445999184893357,
      "frac_D_ge_0p05": 0.17959516370058415,
      "frac_burst_lt_0p04": 0.836027713625866,
      "frac_all_four_stable": 0.0,
      "S_ever_above_neutral": false,
      "S_exactly_neutral_all": false
    },
    {
      "run_id": "2026-12-05T22-09-36",
      "snapshots": 0,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      }
    },
    {
      "run_id": "2026-12-05T22-12-41",
      "snapshots": 0,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      }
    },
    {
      "run_id": "2026-12-05T22-17-50",
      "snapshots": 0,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      }
    },
    {
      "run_id": "2026-12-05T22-22-23",
      "snapshots": 0,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      }
    },
    {
      "run_id": "2026-12-05T22-23-57",
      "snapshots": 4,
      "run_start": {
        "git_commit": "a63713efcdd286e643ed9a331043da7b9556f75f",
        "world_seed": 20261205,
        "jar_sha256": "c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605",
        "build_id": "20261204_142751",
        "git_dirty": "true",
        "class_fingerprint_comparison": "COMPARISON_NOT_POSSIBLE",
        "provenance_complete": false
      },
      "A_max": 0.0017326318894621757,
      "A_mean": 0.0004337649785494174,
      "M_max": 0.5092133874510855,
      "D_max": 0.3238464212824266,
      "S_min": 0.03897594515142951,
      "S_max": 0.06711861807216839,
      "burst_max": 0.00030000000000000003,
      "ext_max": 0.006,
      "stab_timer_max": 0.0,
      "mem_timer_max": 0.0,
      "stab_timer_ever_positive": false,
      "frac_A_ge_0p08": 0.0,
      "frac_M_ge_0p03": 1.0,
      "frac_D_ge_0p05": 1.0,
      "frac_burst_lt_0p04": 1.0,
      "frac_all_four_stable": 0.0,
      "S_ever_above_neutral": false,
      "S_exactly_neutral_all": false
    }
  ],
  "missing_variables": [
    "discrete impulse per chunk between snapshots (external_input is sampled only every 20 ticks and is 0 at most sample points; the true per-integration-step impulse is not recorded)",
    "coherence gate / disorder (derived transiently; not serialised in substrate_snapshot)",
    "stability_gate value (derived transiently; only the raw timer is serialised)"
  ],
  "note": "substrate_snapshot records A/M/D/B/S/burst_ewma/both timers/external_input for registered chunks every 20 ticks.  The Java stable predicate is re-evaluated offline from recorded values (no regeneration of telemetry).",
  "aggregate_snapshots": 7862
}
```

## parity
```json
{
  "name": "parity_java_vs_python_constant_input",
  "input_per_step": 0.05,
  "n_steps": 3000,
  "per_variable": {
    "A": {
      "java_final": 0.41808817737917786,
      "python_final": 0.44541881047191767,
      "abs_diff_final": 0.02733063309273981,
      "max_abs_diff": 0.07738396122363012
    },
    "M": {
      "java_final": 1.7113138185562036,
      "python_final": 1.8933549616321084,
      "abs_diff_final": 0.1820411430759048,
      "max_abs_diff": 0.399918619354966
    },
    "D": {
      "java_final": 0.8918148600049174,
      "python_final": 2.625243216431338,
      "abs_diff_final": 1.7334283564264206,
      "max_abs_diff": 2.2082453980883363
    },
    "B": {
      "java_final": 0.7935972899225626,
      "python_final": 1.1177442483423212,
      "abs_diff_final": 0.3241469584197586,
      "max_abs_diff": 0.6278465123115226
    },
    "S": {
      "java_final": 0.066434173918708,
      "python_final": 0.066434173918708,
      "abs_diff_final": 0.0,
      "max_abs_diff": 0.0
    },
    "burst": {
      "java_final": 0.04999999999999993,
      "python_final": 0.04999999999999993,
      "abs_diff_final": 0.0,
      "max_abs_diff": 0.0
    },
    "stab_timer": {
      "java_final": 0.0,
      "python_final": 0.0,
      "abs_diff_final": 0.0,
      "max_abs_diff": 0.0
    }
  },
  "java_memory_threshold": 0.012,
  "python_memory_threshold": 0.02,
  "keys_constants_differing": {
    "memoryFormationThreshold": [
      0.012,
      0.02
    ],
    "D_equation": [
      "Java depth ledger",
      "Python legacy coupling_d"
    ]
  }
}
```