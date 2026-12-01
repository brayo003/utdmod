# Configuration

UTD has no external config-directory file. Configuration is read from two places:

1. The bundled classpath resource `utd-mod-config.properties` (inside the jar).
2. Java system properties passed to the server/client JVM.

Changing the bundled file therefore requires rebuilding the jar. The file contains legacy
balance keys from earlier versions; **only the keys listed below are read by the current loader**
(`UTDMod.loadConfig`).

## 1. Bundled properties that are read

| Key | Default in file | Field | Effect |
|---|---|---|---|
| `modal_enabled` | `false` | `UTDConfig.modalEnabled` | Enables the multi-vector modal channels (extractive/combative). When false, aspect inputs are ignored by the sink, but disturbance impulses still apply. |
| `semantic_telemetry_enabled` | `true` | `UTDConfig.semanticTelemetryEnabled` | Enables the in-memory semantic telemetry buffer. |
| `semantic_telemetry_persist` | `true` | `UTDConfig.semanticTelemetryPersist` | When telemetry is enabled, appends JSONL under `utd_logs/semantic_telemetry/<session>/semantic.jsonl`. |

`modal_enabled` is `false` both in the compiled default and in the shipped file (`false`
throughout). It was previously shipped as `true`, a leftover from a modal validation session
(`CURSOR_POST_AUDIT_IMPLEMENTATION_REPORT.md`: "Enable ... modal_enabled=true only for the test
session"); that contradicted the compiled default and the "modal path inactive by default"
contract the mob architecture audit relies on. The shipped value is now `false` to match. See
`validation/UTD_MOB_IMPLEMENTATION_PHASE_1/MODAL_CONFIGURATION_RECONCILIATION.md`.

If the resource is missing, the compiled defaults are `false` for all three. If the file is
present but a key is absent, the default passed to `getProperty` is `"false"`.

All other keys in `utd-mod-config.properties` (cave pressure, serpent spawn, villager trade,
wraith, ritual, audio, performance, logging) are **not read at runtime** by the current code and
must not be presented as active tuning knobs.

## 2. System properties that are read

| Property | Default | Effect |
|---|---|---|
| `utd.diag.perChunk` | `false` | Per-chunk diagnostic logging. |
| `utd.diag.globalFlow` | `false` | Global flow diagnostic logging. |
| `utd.diag.causal` | `false` | Per-evaluation causal trace lines. High volume. |
| `utd.diag.substrate` | `false` | Substrate detail logging in `ChunkTensionData`. |
| `minecraft.version`, `mappings` | `unknown` | Recorded in experiment metadata; normally provided by the launcher. |
| `utdmod.agentId`, `utdmod.experimentId`, `utdmod.botSeed` | unset | Client research-harness identity; not needed for normal play. |

Example:

```bash
java -Dutd.diag.causal=true -jar fabric-server-launch.jar nogui
```

## 3. HUD controls

| Control | Action |
|---|---|
| `H` | Toggle the detailed HUD (research counters, substrate depth/transport, modal values, full region metadata). Off by default. |
| `Y` | Debug tension spike (research/debug only). |
| `F7`–`F10` | Research microscope modes (activation, memory, transport, depth). |

The compact HUD always shows tension and, when a region has formed at the player's position,
`Region <id> <STATE> <n> chunks age <n>`. When no region is formed it shows `No region here`.

## 4. Constants that are not configurable

Simulation coefficients, thresholds and gains are compiled constants, centralised in
`com.utdmod.tension.TensionThresholds` and `com.utdmod.tension.ParameterSet`. They are
deliberately not exposed as runtime options: changing them changes the theory and invalidates
the validated equations. `UTDConfig.substrateGameplayTuningEnabled` is `false` by default, and
the gameplay-tuning override fields in `UTDConfig` are inactive unless that flag is enabled in
code.

## 5. Dedicated-server settings used in validation

The evidence experiments used a disposable server with:

```
doMobSpawning=false
randomTickSpeed=0
doDaylightCycle=false
doWeatherCycle=false
doFireTick=false
keepInventory=true
```

These are test-environment settings, not mod requirements.
