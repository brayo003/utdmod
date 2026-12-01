# Installation

## 1. Requirements

| Component | Requirement |
|---|---|
| Minecraft | 1.20.4 (exact; `fabric.mod.json` depends on `minecraft: 1.20.4`) |
| Fabric Loader | 0.15.10 or newer (declared); runtime used for Phase 9.1 validation: 0.18.1 |
| Fabric API | `0.92.1+1.20.4` (declared as `fabric-api: *`) |
| Java | 17 (`build.gradle` toolchain 17; dedicated server tested on Java 17) |
| Side | `environment: "*"` — the mod loads on client and server. The simulation is server-authoritative. |

The mod does **not** depend on Baritone at runtime. Baritone is an optional, compile-time-only
dependency used by the research client harness; the released jar runs without it.

## 2. Build from source

```bash
./gradlew build
```

Outputs:

- `build/libs/utdmod-1.3.1-phase9.1.jar` — release candidate
- `build/libs/utdmod-1.3.1-phase9.1-sources.jar` — sources

The Phase 9 baseline `build/libs/utdmod-1.3.jar` is not rebuilt or overwritten by this version.

## 3. Install on a server

1. Install Fabric Loader for Minecraft 1.20.4.
2. Put `fabric-api-0.92.1+1.20.4.jar` and `utdmod-1.3.1-phase9.1.jar` in the server `mods/` directory.
3. Start the server once. The log must contain `[UTDMod] Mod initialized!` and
   `[UTD] modalEnabled = ...`.
4. Optional: install the same jar on clients to receive the tension HUD and custom sounds.

## 4. Install on a client

1. Install Fabric Loader for 1.20.4 and Fabric API 0.92.1+1.20.4.
2. Put `utdmod-1.3.1-phase9.1.jar` in `.minecraft/mods/`.
3. Launch the 1.20.4 Fabric profile with Java 17 or newer.

## 5. Server/client compatibility

- The server owns all substrate state and region persistence. A vanilla client can connect, but
  it will not display the UTD HUD or play UTD sound events.
- A client with the mod receives sync packets from a server with the mod. A modded client
  connected to a server without UTD simply sees no UTD state.
- No client-side world mutation is authoritative; region and field data are never sent from
  client to server.

## 6. First run checklist

1. Confirm the data file location after world creation:
   `<world>/data/utd_region_state.dat`.
2. Run `/utdserver regions` as an operator (permission level 2). It must answer
   `[UTD-REGION] total=0` on a fresh world.
3. Walk or mine for several minutes, then run `/utdserver regions` again to see formed regions.
4. Run `/utdserver perf` to confirm tick and actuator instrumentation is live.
