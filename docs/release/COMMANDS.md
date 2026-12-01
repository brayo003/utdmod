# Commands

All commands are server-side. Commands marked **op** require permission level 2 (operator).
Argument ranges are the ranges enforced by the Brigadier registration in source.

## `utdserver` (op) — validation and operations

| Command | Arguments | Behaviour |
|---|---|---|
| `/utdserver mine` | — | Runs the server-side mining runner on chunk `(0,0)` with `minecraft:stone` × 64. |
| `/utdserver mine <block>` | `block`: string | Same, 64 blocks of the given id. |
| `/utdserver mine <block> <count>` | `count`: 1–1000 | Same, given count. |
| `/utdserver walk` | — | Deposits a synthetic walked corridor into the production traversal ledger (2 passes, length 40). |
| `/utdserver walk <passes>` | `passes`: 1–100 | Synthetic corridor with the given passes. |
| `/utdserver walk <passes> <length>` | `length`: 4–256 | Synthetic corridor with the given length. |
| `/utdserver mineat <cx> <cz> <block> <count>` | `count`: 1–5000 | Runs the server-side mining runner in the given chunk with any registered block id. The block id must be quoted when it contains a colon (for example `"minecraft:stone"`), otherwise Brigadier treats the colon as syntax. |
| `/utdserver regions` | — | Broadcasts every live region: ephemeral id, stable identity, world, chunks, age, maturity, state, history counters, stress. |
| `/utdserver regioninfo` | — | Prints each live region's stable identity, world key, exact member chunk set, age, maturity, state and centroid. Read-only; used for split/merge and persistence verification. |
| `/utdserver chunkinfo <x> <z>` | integers | Prints traversal exposure, axis, corridor/road strength, path eligibility threshold, path eligibility and region identity for a chunk. |
| `/utdserver perf` | — | Prints whole-tick MSPT distribution (count, mean, median, p90/p95/p99, max, TPS, overruns) and resource-regeneration actuator distributions. |
| `/utdserver perf reset` | — | Clears the tick and actuator profiling windows. |

`mine` and `walk` are **synthetic interventions**: they drive the production downstream
pathways but do not represent real player events.

## `utdexp` (op) — experiment anchoring

| Command | Arguments | Behaviour |
|---|---|---|
| `/utdexp anchor` | — | Prints the current world tick as an experiment anchor. |
| `/utdexp origin` | `x`, `z` integers | Sets the experiment origin chunk. |
| `/utdexp origin_here` | — | Sets the origin to the executing player's chunk. |
| `/utdexp reset` | — | Clears diagnostic chunks. |
| `/utdexp diag add <x> <z>` | integers | Adds a diagnostic chunk. |
| `/utdexp diag remove <x> <z>` | integers | Removes a diagnostic chunk. |
| `/utdexp diag clear` | — | Clears all diagnostic chunks. |
| `/utdexp diag status` | — | Prints diagnostic chunk status. |

## `utdharness` — controlled experiments

| Command | Arguments | Behaviour |
|---|---|---|
| `/utdharness start mining` | — | Starts a mining harness (stone × 64, control offset 4, 0). |
| `/utdharness start mining <block> <count> [controlDx controlDz]` | `count` ≥ 1; offsets integers | Starts a mining harness with the given block/count and optional control chunk offset. |
| `/utdharness start movement <steps>` | `steps` ≥ 1 | Starts a movement harness. |
| `/utdharness start construction <block> <count>` | `count` ≥ 1 | Starts a construction harness. |
| `/utdharness list` | — | Lists experiments. |
| `/utdharness status [id]` | id: word | Prints state and last observations. |
| `/utdharness cancel <id>` | id: word | Cancels an experiment. |
| `/utdharness report <id>` | id: word | Prints the final report and warnings. |

`start` commands must be run by a player.

## `utdheadless` — headless-path checks

| Command | Arguments | Behaviour |
|---|---|---|
| `/utdheadless report` | — | Prints headless runner status. |
| `/utdheadless test_ore [y]` | `y`: −64–320 | Tests ore crystallisation at the given height (default 60). |
| `/utdheadless simulate_mining [block] [count]` | `count`: 1–500 | Drives the same-path integration simulation (default stone × 128). |

## `utdres` (op) — research modes

| Command | Arguments | Behaviour |
|---|---|---|
| `/utdres enable <type>` | type: word | Enables a perturbation type (unknown types are rejected). |
| `/utdres disable <type>` | type: word | Disables a perturbation type. |
| `/utdres bot on` / `off` | — | Enables/disables the research bot. |
| `/utdres bot type <type>` | type: word | Sets bot type. |
| `/utdres bot seed <seed>` | integer | Sets bot seed. |
| `/utdres visual <mode>` | mode: word | Sets visual mode. |
| `/utdres recording <state>` | state: word | Enables/disables perturbation recording. |
| `/utdres status` | — | Prints bot/recording/filter status. |
| `/utdres snapshot` | — | Writes a research snapshot to the log. |
| `/utdres dump` | — | Dumps recent perturbations to the log. |

## `utdbot` (op) — research agents

`spawn`, `remove`, `start`, `stop`, `pause`, `resume`, `reset`, `status`, `seed <n>`,
`goto <x> <z>`, `home`, `log on|off`, agent subcommands
(`agent spawn`, `agent spawn_at <x> <y> <z>`, `agent stop <id>`, `agent status`), and experiment
assignments (`exp assign <protocol> <agent> <duration>`, `exp mine_coal`, `exp mine_iron`,
`exp explore`, `exp wander`, `exp build_shelter`, `exp combat`, `exp farmer`, `exp trade`,
`exp resource_transport`). These spawn server-side research players for automation; they are not
needed for normal gameplay.

## Region split and merge

There is **no command** that forces a region split or merge. Regions are recomputed every 20
ticks from the active-chunk set (chunks whose local tension exceeds
`CHUNK_REGION_FORMATION_THRESHOLD = 0.02`). A split occurs when one connected component becomes
two non-adjacent components; a merge occurs when two components become connected through an
active chunk. Identity inheritance is automatic: a child inherits the identity of its
best-overlap predecessor. Use `/utdserver regions` and `/utdserver chunkinfo` to observe the
transitions.
