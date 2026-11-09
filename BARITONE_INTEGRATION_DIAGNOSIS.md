# BARITONE_INTEGRATION_DIAGNOSIS

Read-only diagnostic report for the UTD ↔ Baritone runtime integration failure.

- Repository: `/home/lenovo/Git/new_world` (git HEAD `71cdc8875e712b838ddfa55b88f0e2c9638e3411`, dirty working tree)
- UTD version: `1.3`
- Target environment: Minecraft 1.20.4, Fabric Loader 0.18.1 (runtime) / 0.15.10 (build), Fabric API 0.97.3+1.20.4 (runtime) / 0.92.1+1.20.4 (build), Java 25.0.1 (runtime) / 17 (toolchain)
- Installed Baritone: `baritone-standalone-fabric-1.10.7.jar`
- Baritone SHA-256: `3e31207d4be9c1c02910b56aeb56cb6982bc7040f6fe6a93687d71eeeb5c43ae`

Symptom reported by the user:

```
/utdharness start mining minecraft:stone 64
  -> operator=noop
  -> reason: "no intervention operator available (Baritone not installed / agent not connected)"
```

**Conclusion up front: there are two independent, simultaneous root causes.** Either one alone
guarantees `operator=noop`; both must be fixed. Baritone installation in the Minecraft instance is
*not* the problem, but the *specific Baritone artifact* that was installed cannot be used by a mod
that integrates Baritone's feature API.

---

## 1. Actual execution path (as it exists in the repository now)

The path for the **observed failing run** is short and terminates before any Baritone code is
reached:

```
/utdharness start mining
  -> HarnessCommands.startMining(...)                       [src/main/java/com/utdmod/command/HarnessCommands.java]
  -> HarnessCommands.launch(...)
  -> HarnessCommands.buildRunner(world)                     <-- root cause A lives here
       -> HarnessOperatorFactory.controllerFor(world)
            -> ResearchPlayerRegistry.get(world) == null    -> returns null
       -> controller == null  ->  NoOpHarnessInterventionRunner.INSTANCE
  -> ExperimentHarnessManager.start(...) with the NoOp runner
  -> ExperimentHarness.processIntervention(...)
       -> NoOpHarnessInterventionRunner.start(...)  (no-op)
       -> NoOpHarnessInterventionRunner.poll(...)   -> NOT_EXECUTED
```

The *intended* long path (research-bot agent flavour, never reached from `/utdharness`) is:

```
ResearchAgentInterventionRunner -> RemoteResearchController -> ResearchClientAgentManager.dispatchObjective
  -> ResearchAgentObjectivePacket -> ResearchClientController.onObjective
  -> BaritoneClientIntegration.createExecutor -> ClientBaritoneExecutor -> Baritone API
```

The `BaritoneClientIntegration -> ClientBaritoneExecutor -> Baritone API` tail exists and is correct
in shape, but it is only reachable when a *research agent* has been spawned and registered — which
`/utdharness` never does. See root cause A.

### Files inspected

| File | Role |
| --- | --- |
| [HarnessCommands.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/command/HarnessCommands.java) | `/utdharness` entry point; selects the operator |
| [HarnessOperatorFactory.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/HarnessOperatorFactory.java) | Resolves the server-side operator controller |
| [NoOpHarnessInterventionRunner.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/experiment/harness/NoOpHarnessInterventionRunner.java) | Source of the misleading reason string |
| [ResearchPlayerRegistry.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/research/player/ResearchPlayerRegistry.java) | Empty in the `/utdharness` flow |
| [ResearchClientAgentManager.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/research/agent/ResearchClientAgentManager.java) | Reservation/registration gate for the agent path |
| [RemoteResearchController.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/research/agent/RemoteResearchController.java) | Early-returns when `isClientConnected` is false |
| [BaritoneClientIntegration.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/BaritoneClientIntegration.java) | Reflective Baritone selection |
| [ClientBaritoneExecutor.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/research/ClientBaritoneExecutor.java) | The only class that calls the Baritone API |
| [UTDMod.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/UTDMod.java) / [UTDModClient.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/client/UTDModClient.java) | Mod lifecycle wiring |

---

## 2. Root cause A — orchestration gap (server side)

`HarnessCommands.buildRunner(...)` asked `HarnessOperatorFactory.controllerFor(world)` for an
operator. That factory only returns a controller when **a spawned research player exists**:

```java
// HarnessOperatorFactory.controllerFor
ServerPlayerEntity bot = ResearchPlayerRegistry.get(world);   // empty in /utdharness flow
if (bot == null) return null;                                 // -> null
```

`ResearchPlayerRegistry` is populated **only** by `ResearchClientAgentManager.onClientRegister`,
which **only** accepts a registration if a matching `PENDING` reservation exists
(`ResearchClientAgentManager.reserveAgent(...)`, and the log line
`"Rejected agent registration for {}: no pending reservation"`). Reservations are created by
`/utdbot` / `ResearchExperimentManager.spawnAgent` — **never by `/utdharness`**.

Therefore, in the `/utdharness start mining ...` flow:

- no reservation is made,
- no agent registers,
- `ResearchPlayerRegistry.get(world)` is `null`,
- `controllerFor(world)` returns `null`,
- `buildRunner` returns `NoOpHarnessInterventionRunner.INSTANCE`.

The subsequent message is not a detection result at all — it is the hard-coded default string of the
no-op runner:

```java
// NoOpHarnessInterventionRunner
public NoOpHarnessInterventionRunner() {
  this("no intervention operator available (Baritone not installed / agent not connected)");
}
```

So `"Baritone not installed / agent not connected"` is a **fixed diagnostic string emitted
unconditionally**, and it conflates two unrelated causes. It is emitted even when Baritone is
installed. This directly answers diagnostic question 8: the operator is unavailable because *no
research agent was ever requested*, not because Baritone is missing.

## 3. Root cause B — Baritone artifact API incompatibility (client side)

Even if root cause A were fixed and the client-side tail were exercised, the currently installed
artifact cannot satisfy the integration.

Baritone ships three artifact flavours ([Baritone setup docs](https://github.com/cabaletta/baritone)):

| Artifact | Obfuscation | Intended use |
| --- | --- | --- |
| `baritone-api-*` | only non-API packages obfuscated | **mods that integrate Baritone's features** |
| `baritone-standalone-*` | **everything obfuscated** | standalone, when no other mod uses the API |
| `baritone-unoptimized-*` | nothing obfuscated | debugging |

The installed artifact is the standalone build. Direct inspection of
`/home/lenovo/.minecraft/instances/utd/mods/baritone-standalone-fabric-1.10.7.jar`:

- entries under `baritone/api/`: **4** total —
  `baritone/api/IBaritoneProvider.class`,
  `baritone/api/utils/BlockOptionalMeta.class`,
  `baritone/api/utils/BlockOptionalMeta$a.class`,
  `baritone/api/utils/MyChunkPos.class`.
- `baritone/api/BaritoneAPI.class` — **absent**
- `baritone/api/IBaritone.class` — **absent**
- `baritone/api/process/IMineProcess.class` — **absent**
- `baritone/api/pathing/goals/GoalBlock.class` — **absent**
- everything else present is obfuscated (`baritone/a.class`, `baritone/d.class`, `baritone/n.class`, …)

`ClientBaritoneExecutor` links against exactly the classes that are missing:

```java
import baritone.api.BaritoneAPI;
import baritone.api.IBaritone;
import baritone.api.pathing.goals.GoalBlock;
import baritone.api.process.IMineProcess;
```

`BaritoneClientIntegration.reflectiveBaritoneExecutor()` loads `ClientBaritoneExecutor` reflectively
(`Class.forName`) and construct-it; because its Baritone API references cannot resolve, instantiation
throws `NoClassDefFoundError`/`NoSuchMethodError`, which is swallowed and converted into
`NoOpClientResearchExecutor`. That is exactly the historical failure mode the existing test
`presentButBrokenBaritoneFallsBackToNoOpInsteadOfThrowing` reproduces.

Additional secondary mismatch: the build-time compile dependency is
`baritone-api-fabric-1.10.4.jar` (`gradle.properties: baritone_api_jar=...`) while the runtime mod is
`1.10.7`. Compile-only API is not shipped, so this is not fatal by itself, but it should be aligned.

**Answer to question 10: no** — the installed standalone artifact does not expose the API classes
UTD expects.

---

## 4. Answers to the ten diagnostic questions

| # | Question | Finding |
| --- | --- | --- |
| 1 | Is Baritone detected by `FabricLoader` at runtime? | Yes — the mod loads and `#help` works. Detection is *not* the failure. |
| 2 | Does `BaritoneClientIntegration.createExecutor()` return a real executor? | Not reliably. With the standalone artifact it cannot link `ClientBaritoneExecutor`, so it falls back to `NoOpClientResearchExecutor` (root cause B). |
| 3 | Is the integration factory invoked on the physical client? | It *is* wired to the client (`UTDModClient` → `ResearchClientController`), but it is invoked from `ResearchClientController`, which in the `/utdharness` flow is never sent an objective. |
| 4 | Is `ResearchClientController` instantiated and ticked? | Yes, on the client (`UTDModClient` installs handlers and ticks it). But it only acts on objectives pushed by the *agent* protocol. |
| 5 | Is the mining task request reaching the client? | **No.** The server never dispatches anything: the server-side operator is the no-op runner (root cause A). |
| 6 | Is there a valid server→client communication path? | An agent path exists (`ResearchAgentObjectivePacket`), but it requires a reservation/registration that `/utdharness` never performs. There is **no path from `/utdharness` to the client**. |
| 7 | Is the server-side harness incorrectly checking for a client-only executor? | Not literally — but it asks for a *bot-backed* controller in a flow that has no bot. |
| 8 | Is the operator unavailable because the research agent is not connected? | **Yes.** No reservation ⇒ registry empty ⇒ `null` ⇒ no-op. This is the primary failure. |
| 9 | Is there an initialisation/lifecycle race? | No. The failure is deterministic, not a race. |
| 10 | Does the standalone Baritone artifact expose the expected API classes? | **No** (root cause B). |

## 5. Failed execution-path stage

The intervention pipeline fails at **operator selection** — the very first stage of the path,
`HarnessCommands.buildRunner` → `HarnessOperatorFactory.controllerFor`. Nothing downstream is ever
invoked: no request is sent, no client is contacted, no Baritone call is attempted. A second,
latent failure would occur at the **client executor construction** stage
(`BaritoneClientIntegration.reflectiveBaritoneExecutor`) if the first stage were fixed with the
standalone artifact installed.

## 6. Evidence summary

- Source: `HarnessOperatorFactory.controllerFor` returns `null` when `ResearchPlayerRegistry.get(world)` is `null`; `/utdharness` never reserves an agent.
- Source: `NoOpHarnessInterventionRunner()` default reason conflates "Baritone not installed" with "agent not connected".
- Source: `ClientBaritoneExecutor` imports `baritone.api.BaritoneAPI`, `IBaritone`, `IMineProcess`, `GoalBlock`.
- Artifact: `baritone-standalone-fabric-1.10.7.jar` contains 4 `baritone/api/**` entries and none of the classes above.
- Absence-probe: `BaritoneClientIntegration.probe()` is now the runtime check that distinguishes `MOD_ABSENT` from `API_INCOMPATIBLE` (see the repair report) instead of inferring availability from a JAR's presence.

No runtime verification has been performed for this diagnosis beyond the artifact inspection and the
user's reported session; this document therefore makes **no claim** that a mining intervention has
ever executed successfully.
