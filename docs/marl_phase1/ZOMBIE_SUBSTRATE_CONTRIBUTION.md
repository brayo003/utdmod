# Zombie Substrate Contribution

## Purpose and boundary
A separate, bounded, opt-in zombie-activity impulse into the authoritative Java substrate. It is not a parallel substrate: it computes a scalar per-chunk impulse and injects it only through the existing `ChunkTensionData.addInstantaneousImpulse(ChunkPos, double)` queue, which the existing integration path consumes exactly once. UTD equations, coefficients, integration order, state, reward and observation semantics are untouched.

## Policy and bounds
Defaults (`ZombieSubstrateContributionConfig`) and config keys:
| Key | Default | Hard load bounds / fallback |
|---|---:|---|
| `zombie_substrate_contribution_enabled` | `false` | boolean, default false |
| `zombie_substrate_impulse_per_zombie` | `0.001` | `[0, 0.05]`; invalid → default |
| `zombie_substrate_max_zombies_per_chunk` | `8` | `[1, 64]`; invalid → default |
| `zombie_substrate_max_impulse_per_chunk` | `0.008` | `[0, 0.5]`; invalid → default |
| `zombie_substrate_cooldown_ticks` | `5` | `[0, 1200]`; invalid → default |

Impulse formula: `min(maxImpulsePerChunk, min(count, maxZombiesPerChunk) * perZombie)`, with non-positive/non-finite inputs mapping to `0.0`. At defaults: 1 zombie = `0.001`, 8+ zombies = capped `0.008`.

## Exact species and spatial attribution
The live adapter (`ZombieSubstrateContributionService.actuateChunk`) matches only exact `EntityType.ZOMBIE` (`e.getType() == EntityType.ZOMBIE`) and alive mobs in the chunk; variants such as husk/drowned are excluded by exact type. Each zombie is attributed to its own `new ChunkPos(mob.getBlockPos())`; there is **no** neighbor spread. Output ordering is deterministic (sorted chunk x then z). Invalid/null maps or zero counts are no-ops. Disabled switch is a strict negative control: no injection, no substrate access, only disabled-skip metric.

## Cooldown and lifecycle
Per-chunk `LAST_APPLIED_TICK` latch enforces cooldown (`tick - last < cooldown` skips). Chunk unload removes that chunk's latch; server stop clears all latches. `ZombieSubstrateContributionService.registerLifecycle()` registers `ServerChunkEvents.CHUNK_UNLOAD` and `SERVER_STOPPING`; `UTDMod.onInitialize()` calls it. The actuator `zombie_substrate_contribution` is registered in `FieldActuatorRegistry.initialize()`.

## Metrics and telemetry
`ZombieSubstrateContributionMetrics` records observational-only counters: evaluations, disabled skips, zero-count skips, cooldown skips, contributed chunks, total/max impulse and injections. It never changes behavior.

## Causality evidence
Headless test `HeadlessCausalIntegrationTest` uses real `ChunkTensionData.integrateAllSubstrateStates` and epoch publication with a constructor-bypassed fake `ServerWorld` (no server launch):
- disabled arm: no impulse, integration publishes baseline observation;
- enabled arm: 8 zombies in chunk `(0,0)` contribute `0.008` through `addInstantaneousImpulse`, integration publishes a strictly higher activation in the same chunk;
- delta is strictly positive and bounded (`< 0.05`);
- a headless threshold fixture policy (not trained/recovered) changes `HOLD→FIRE` when fed the baseline vs boosted published observations;
- recovered policy on the same boosted observation remains `FALLBACK`/`HOLD` due to schema incompatibility.

Unit tests additionally verify cap/overflow/invalid formulas, deterministic own-chunk attribution, default disabled negative control, property clamping, authoritative injection amounts, cooldown boundaries, unload latch clearing, and metric accounting.
