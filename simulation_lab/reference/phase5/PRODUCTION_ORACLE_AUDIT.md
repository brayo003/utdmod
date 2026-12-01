# Production Oracle Audit — Phase 5

> **Final deliverable.** Authoritative top-level copy; working copy at
> `architecture_audit/PRODUCTION_ORACLE_AUDIT.md`. The final `Phase5Verification` re-execution
> again reported `CONTRACT OK entries=30` and oracle/reference parity on all 11 fixtures.

## 1. Objective

Establish the precise boundary between real production execution and substituted or bypassed
behavior in `ProductionOracle`, and determine whether the workarounds change the semantics of
the mechanisms used by F01–F14.

## 2. Scope

- `simulation_lab/reference/java/com/utdmod/reference/ProductionOracle.java`
- `OracleWorld`, `OracleServer`, `ensureRegistryBootstrap`, `unsafe`
- Production calls reachable from the oracle: `ChunkTensionData`, `ChunkTensionManager`,
  `ResearchPerturbationBridge`, `TensionManager`, `SubstrateState`, `FieldDerivative`,
  `SubstrateTransport`, `RegionalBaseline`, `ModalState`
- Input adapters for mining, forestry, combat and generic impulses

Not in scope: live Minecraft server startup, world loading, Fabric event dispatch, world
mutation, client presentation.

## 3. Source and Configuration Provenance

| Item | Value |
|---|---|
| Oracle source | `simulation_lab/reference/java/com/utdmod/reference/ProductionOracle.java` |
| Production contract | `2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725` (30 entries) |
| Parameter hash | `19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97` |
| Java runtime | OpenJDK 17.0.17 (Ubuntu) |
| Temporary state root | `${java.io.tmpdir}/utd-reference-oracle-<pid>` |

The oracle performs a contract verification before every `run()` and aborts on mismatch.

## 4. Method

1. Line-by-line inspection of `ProductionOracle` and the production methods it calls.
2. Enumerated every overridden method on the constructor-bypassed adapters.
3. Traced every oracle input type to its production entry point.
4. Distinguished (a) production classes executed directly, (b) production methods invoked
   reflectively, (c) reference-side replacements, (d) production initialization paths not
   exercised.
5. Confirmed behavior through Phase 5 fixtures V01–V10, which run the oracle and reference in
   the same process and compare their outputs.

## 5. Actual Execution Evidence

`Phase5Verification` invokes `ProductionOracle.run(config)` for every fixture. The oracle:

- reported `CONTRACT OK` with the frozen manifest hash on every run;
- produced the same integration-step count as the reference for all 11 fixtures;
- matched the reference to `≤2.776e-17` absolute difference at every compared tick and final state;
- matched candidate counts at every integration tick.

Fixture log: `phase5/logs/phase5_verification.log`.
Parity table: `phase5/fixtures/results/parity.csv`.

## 6. Quantitative Results

| Fixture | Oracle steps | Reference steps | Candidate counts match | Max abs |
|---|---:|---:|---|---:|
| V01 | 4 | 4 | yes | 0 |
| V02 | 24 | 24 | yes | 0 |
| V03 | 40 | 40 | yes | 1.388e-17 |
| V04 | 24 | 24 | yes | 2.776e-17 |
| V05 | 24 | 24 | yes | 0 |
| V06a/V06b | 24 / 24 | 24 / 24 | yes | 2.776e-17 |
| V07 | 20 | 20 | yes | 0 |
| V08 | 40 | 40 | yes | 0 |
| V09 | 40 | 40 | yes | 8.674e-19 |
| V10 | 20 | 20 | yes | 0 |

Component inventory:

| Component | Kind | Executed? | Notes |
|---|---|---|---|
| `ChunkTensionData.integrateAllSubstrateStates` | Production method, direct | Yes | Full gather/apply, decay, modal pass |
| `ChunkTensionData.writeNbt` / `fromNbt` | Production codec | Not called by oracle | Codec verified separately in Phase 3C |
| `ChunkTensionManager.addMiningTension` | Production method, direct | Yes for mining inputs | Rate multiplier and typed base |
| `ChunkTensionManager.addForestryTension` | Production method, direct | Yes for forestry inputs | Centre + 4 cardinal halo |
| `ChunkTensionManager.addSlaughterTension` | Production method, direct | Yes for combat inputs | Combat branch |
| `ChunkTensionData.addInstantaneousImpulse` | Production method, direct | Yes for generic inputs | Movement, sleep, portal, etc. |
| `ResearchPerturbationBridge.applyAspectContributions` | Production method, direct | Yes when modal enabled | Uses `AspectContributionTable` |
| `TensionManager.recompute` | Production method, direct | Yes every tick | Global metrics |
| `TensionManager` static state | Production globals | Yes | Shared across oracle runs |
| `ModalState.integrateStep` | Production method, direct | Yes inside integration when modal enabled | Modal pass |
| `ServerWorld` construction | Bypassed | `Unsafe.allocateInstance` | No constructor, no world load |
| `MinecraftServer` construction | Bypassed | `Unsafe.allocateInstance` | No server, no tick loop |
| `Bootstrap.initialize` | Bypassed / partially marked | `initialized = true` via reflection | No content bootstrap |
| `SharedConstants.createGameVersion()` | Production initializer | Yes | Registry/game-version metadata |
| `PersistentStateManager` | Production class | Constructed with temp dir | Used only for `getServerState` |
| `ExperimentLogger` | Production telemetry | Bypassed | Clock held at tick 5 so it does not open a run |
| Region refresh | Production method | **No** | Not called by oracle |
| Path decisions / actuators | Production classes | **No** | Not called by oracle |
| Fabric event callbacks | Production registration | **No** | Not registered in headless JVM |

Reflection / `Unsafe` use:

- `sun.misc.Unsafe.theUnsafe` — allocates `OracleWorld` and `OracleServer` without constructors.
- `net.minecraft.Bootstrap.initialized` — set to `true` after `SharedConstants.createGameVersion()`.
- No production equation, parameter or state field is modified reflectively.

Adapter overrides:

| Class | Overridden members |
|---|---|
| `OracleWorld` | `isChunkLoaded`, `getPersistentStateManager`, `getServer`, `getTime` |
| `OracleServer` | `getWorlds`, `setupServer`, permission/RCON/system-details/isDedicated/rate-limit/native-transport/command-block/remote/console/host methods |

`OracleWorld.getTime()` returns a field that is never advanced; production integration does not
read it (telemetry uses `TensionTraceClock`), so this does not affect the compared dynamics.

## 7. Acceptance Criteria

- Contract must verify before execution.
- Oracle and reference must agree on integration-step count and candidate count.
- All compared dynamic values must satisfy `max(abs diff) ≤ 1e-12` or relative `1e-12`.
- The oracle must not mutate production source, parameters or defaults.
- The oracle must not start a Minecraft server or load a world.
- Any behavior not directly executed must be listed as a boundary, not claimed as verified.

## 8. Findings

1. **The numerical core is genuinely production-executed.** `integrateAllSubstrateStates` is
   the same method used by `TensionServerTick`; it calls production `SubstrateState`,
   `FieldDerivative`, `SubstrateTransport`, `RegionalBaseline` and `ModalState`.
2. **Input magnitudes and spread are genuinely production-executed.** Mining, forestry and
   combat inputs go through `ChunkTensionManager`; aspect contributions go through
   `ResearchPerturbationBridge`.
3. **The `Unsafe`/registry workaround bypasses unavailable game initialization, not the tested
   equations.** It avoids constructing a real server/world. It does not replace any substrate
   equation, parameter or state transition. The only production static changed is
   `Bootstrap.initialized`, which controls registry bootstrap gating.
4. **The workaround does not create a real server tick loop.** The oracle advances its own
   loop and calls production integration every fifth tick. Production cadence constants are
   reproduced in the oracle loop, not read from `TensionServerTick`.
5. **Region, path, actuator and event-registration paths are absent.** They are not exercised
   inside the oracle. Phase 3 verified some of them with separate harnesses, but the oracle does
   not compose them with field dynamics.
6. **Telemetry is intentionally bypassed.** `TensionTraceClock` is held at tick 5 to prevent
   `ExperimentLogger` from opening a file-backed run. This is correct for numerical parity but
   means oracle runs produce no production telemetry.
7. **Shared production static state is a real hazard, and the fixtures exercise it.** The oracle
   uses `TensionManager` globals and `ParameterSet.runtime()`; isolation is verified by
   `state_isolation.csv` and by running arms in separate `Phase5Run` processes in Phase 4/5.

## 9. Limitations

- Methods not overridden on `OracleWorld`/`OracleServer` could reach Minecraft internals if
  invoked. The audit enumerates the overrides but cannot prove no unexercised call path exists.
- `PersistentStateManager` points at a temporary directory; real save-file serialization is not
  exercised.
- The oracle's `getTime()` is static at zero; any future production code that reads world time
  during integration would not be covered.
- Fabric event registration and live world mutation remain unverified.
- Reflective access to `Bootstrap.initialized` is version-sensitive; it is pinned to the
  audited Minecraft/Fabric version.

## 10. Verdict

**PARTIAL — EXACT for the production field-dynamics and input core; bounded for initialization,
telemetry, region/path/actuator and world semantics.**

The oracle is a valid production execution oracle for the mechanisms it actually calls. It is
not a production server emulator.

## 11. Outstanding Dependencies

- Composition of field dynamics with region/path/actuator hooks is not verified.
- Real save-file I/O remains MISSING.
- Live Fabric event registration remains MISSING.
- `OracleWorld.getTime()` semantics should be revisited if production integration starts
  reading world time.
