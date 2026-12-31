# Phase 6E fresh-world preflight register

All entries below are setup/preflight failures, not cohort trials, and are excluded from causal analysis. Each process was a headless disposable dedicated Fabric server under `/tmp/utd-marl-phase6e-server`; no client was started.

| UTC run ID | Result | Finding |
|---|---|---|
| `20261230T235209Z` | failed before assignment | Exactly one unassigned receiver required; found zero. This preceded the source fix for short-circuit spawn insertion. |
| `20261230T235558Z` | failed before assignment | Three spawn records followed the independent spawn fix, but assignment still found zero receiver entities. |
| `20261230T235837Z` | setup failure | Temporary six-number `forceload add` syntax was invalid; server correctly refused spawn because candidate chunk 10,0 was not loaded. Not an implementation result. |
| `20261231T000046Z` | failed before assignment | Restored valid `forceload add x z [x z]`; assignment still found zero receiver entities. |
| `20261231T000442Z` | failed before assignment | Added diagnostic reported receiver `visible=0; states=` while successful spawn telemetry had producer, relay, and receiver UUID records. |

Latest full build passed after the spawn fix and diagnostic. Frozen model manifests were unchanged. No 80-trial cohort execution followed because acceptance requires a successful production-path preflight.
