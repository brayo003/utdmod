# Separate live Minecraft validation plan

No game or Fabric server was launched during AWE-9. This plan is for a subsequent authorized live run after the headless scheduler/retention criteria are resolved.

## Instrumentation

1. Run the existing dedicated test instance/world only after confirming the user-selected instance and world; do not infer or switch profiles.
2. Record Minecraft 1.20.4, Fabric Loader/API, Java runtime, JVM arguments, hardware, mod list, server view distance and simulation distance.
3. Sample server MSPT and tick-overrun counts at a fixed interval; separately tag UTD subsystem durations and work counters at the actual server-thread call sites.
4. Record substrate/region counts, integration queue depth and oldest age, region-job node/edge progress, dormant units/slices, invalidated work and state-retention classes without scanning maps to produce diagnostics.
5. Record loaded/unloaded chunk callbacks and assert that no UTD path requests tickets or forces chunk loads.
6. Sample heap after controlled GC checkpoints only as supplementary data; record process RSS and retained counts over a sustained session.

## Scenarios

- Start and warm a fresh test world; measure idle baseline.
- Exercise loaded active regions at 16, 64, 256 and 1,024, using the existing controlled workload if safely available.
- Mix loaded active and unloaded dormant regions; unload/reload chunks and verify queue progress without force-loading.
- Generate a backlog beyond each declared subsystem budget; record progress, age, stability and starvation.
- Save, stop cleanly, restart, and compare field values/timestamps/region identities and elapsed-time accounting.
- Run a prolonged session long enough to observe state growth and queue stability; report duration and actual counts.
- Confirm actuator effects individually by observing world changes and their feedback capture; generated plans or fake-world calls do not count.

## Required evidence and stop conditions

Retain raw tick samples, per-subsystem timings, queue counters, loaded/unloaded traces, save/reload comparisons, exact commands and the selected instance/world identity. Stop if an unexpected world is selected, a queue grows without bounded progress, unloaded chunks are force-loaded, persistence changes timestamps twice, or actuator behavior mutates outside the test area. Do not report server TPS acceptability without a project-defined threshold and sustained runtime measurements.
