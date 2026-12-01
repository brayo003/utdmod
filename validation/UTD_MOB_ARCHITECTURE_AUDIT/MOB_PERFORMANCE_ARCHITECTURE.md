# Mob Performance Architecture

**Audit:** Section H — computational design of mob conditioning.
**Type:** read-only, source-grounded analysis + a `PROPOSED` bounded execution model. **No performance figure below is a measurement**; measurements required are listed in §6. The audit does **not** claim performance is acceptable.
**Evidence tags:** `VERIFIED IN SOURCE`, `REGISTERED`, `RUNTIME VALIDATED`, `UNTESTED`, `INACTIVE`, `PROPOSED`, `UNCONFIRMED`.

---

## 1. What exists today (VERIFIED IN SOURCE)

The mob-conditioning cost today is entirely inside the substrate pass, **not** a per-mob per-tick loop:

| Driver | Cadence | Unit | Source |
|---|---|---|---|
| Substrate integration + interpretation | every **5 ticks** | per loaded candidate chunk | `core/TensionServerTick.tickSubstrate` (`tickCounter % 5`) |
| `FieldActuatorRegistry.actuateAll` | every 5 ticks | per loaded candidate chunk | `field/FieldActuatorRegistry` |
| `MobBehaviorActuator` | every 5 ticks | **one `MobEntity` AABB query per chunk**, then O(mobs in chunk) | `field/MobBehaviorActuator.actuate` |
| `VillageActuator` | every 5 ticks | one `VillagerEntity` AABB query per chunk | `field/VillageActuator.actuate` |
| `TensionSpawnEcology` | per `ENTITY_LOAD` + every **220 ticks** | per world (pack roll) | `ecology/TensionSpawnEcology` |
| Wraith/serpent spawns | every tick | per world (probabilistic; counts entities) | `core/TensionServerTick.tickWraithSpawns/tickSerpentSpawns` |
| Weather | every 5 ticks | per world (aggregated) | `interpretation/RegionalWeatherCoordinator` |

### 1.1 Item-by-item audit

| Section-H item | Finding | Tag |
|---|---|---|
| **Per-tick entity iteration** | The mob actuator does **not** run per tick — it runs every 5 ticks. But it does iterate *all* mobs inside each candidate chunk's **full-height** AABB (`getBottomY()..getTopY()`) every pass. | VERIFIED IN SOURCE |
| **Interpretation lookup cost** | A cached `Map` lookup (`InterpretationService.get` / `LATEST`) — the bundle is passed by parameter into `actuateAll`; no re-derivation per mob. | VERIFIED IN SOURCE |
| **Chunk snapshot access** | `ChunkInterpretation` is an immutable snapshot object; field access is free. | VERIFIED IN SOURCE |
| **Neighbourhood traversal** | `SpatialStencil`/`SubstrateTransport` run in the **integration** step (not the mob path); the mob path only calls `SpatialBehaviorHelper` corridor helpers, which do neighbour `InterpretationService.get` lookups (bounded, ≤4 cardinal). | VERIFIED IN SOURCE |
| **Entity count scaling** | Linear in (loaded candidate chunks × mobs-per-chunk). No global entity scan; the query is chunk-bounded in X/Z. | VERIFIED IN SOURCE |
| **Goal evaluation frequency** | Mobs keep their **own** vanilla goal cadence (untouched); UTD adds no goal tick. | VERIFIED IN SOURCE |
| **Navigation recalculation** | ⚠ `MobBehaviorActuator`/`VillageActuator` call `getNavigation().startMovingTo(...)` (or `stop()`) on every eligible mob **every 5 ticks**. In vanilla, `startMovingTo` can trigger path recomputation — this is the **principal** mob-path cost and the **principal** behavioural risk. | VERIFIED IN SOURCE (call sites) / UNCONFIRMED (path cost) |
| **Group coordination overhead** | None in the mob path today; spawn ecology is population-level (220-tick). | VERIFIED IN SOURCE |
| **Allocation / GC** | Per pass: one `Box`, one `Vec3d` per target (corridor/flee return values), and the query result list. No per-mob persistent objects created. `addTemporaryModifier` may allocate a modifier instance. Attribute-modifier UUIDs are `static final` (no per-call UUID allocation). | VERIFIED IN SOURCE |
| **Persistent entity data overhead** | None — mob conditioning stores **no** NBT on entities; modifiers are `addTemporaryModifier` (non-persistent), breeding age is entity-local vanilla state. | VERIFIED IN SOURCE |

### 1.2 Existing measurement hooks (VERIFIED IN SOURCE, but UNTESTED for mobs)

- Per-actuator timing already wraps every `actuate` call (`FieldActuatorRegistry` → `ExperimentLogger.logActuatorInvocation`, with a `try/catch(Throwable)` and outcome).
- `diag/InvocationProfiler`, `diag/TickTimeProfiler`, `UTDProfiler` exist for tick-time profiling.
- **No mob-behaviour cost has been measured in this audit** (headless; no live session — deliverable 10). Prior MSPT evidence lives in road/ecology campaigns and does not isolate mob conditioning.

---

## 2. Principal risks (VERIFIED IN SOURCE call sites)

1. **Navigation churn.** Writing nav targets every 5 ticks to every eligible mob can force repeated path recomputation, which is the dominant vanilla AI cost for pathfinding mobs. This is intrinsic to the current `MobBehaviorActuator` design, independent of UTD's own bookkeeping cost.
2. **Full-column AABB query.** `getEntitiesByClass(MobEntity.class, Box(…, getBottomY(), …, getTopY()))` spans the whole world height per chunk; cheap in X/Z but not a flat "few entities" cost.
3. **Double mob scans.** `MobBehaviorActuator` and `VillageActuator` each issue their own AABB query over the same chunk (villagers are excluded from the first, so they are effectively queried twice when present).
4. **Attribute-modifier accumulation is avoided** by fixed UUIDs (good) — but only for the *add* path; there is no removal path, so modifiers persist while the mob stays loaded.

---

## 3. A bounded execution model (`PROPOSED`)

Goal: cap per-pass work and per-mob work, and reduce navigation churn, without a per-tick loop.

| Technique | Application | Effect |
|---|---|---|
| **Cached chunk interpretations** | Already present — reuse `InterpretationService.LATEST`; never recompute per mob. | O(1) lookup per chunk. |
| **Edge-triggered application** | Apply a conditioning profile only when the chunk's profile **changes** (with hysteresis), not every pass. | Eliminates redundant nav/attribute writes each 5 ticks. |
| **Staggered entity evaluation** | Process a deterministic subset of a chunk's mobs per pass (e.g. bucket by `entity.getId() % N`). | Spreads cost; bounds worst-case per pass. |
| **Per-species update intervals** | Slow-moving grazers conditioned less often than hostiles. | Reduces work on large passive populations. |
| **Distance-based frequency reduction** | Full conditioning near players; coarse/no conditioning far from any player. | Ties cost to observation, not population. |
| **Group-level shared context** | One profile per chunk, applied to the group. | Avoids per-mob profile computation. |
| **Avoid repeated scans** | One AABB query per chunk per pass, shared by all mob-conditioning (fold villager handling into the same pass). | Halves the current double scan. |
| **Reuse UTD snapshots** | The bundle is already shared; do not snapshot again inside mob code. | No extra allocation. |

---

## 4. Projected cost model (structure only — no measured numbers)

Let:
- `C` = number of loaded candidate chunks per world per pass,
- `m_c` = mobs inside chunk `c`'s column (minus villagers, minus null-navigation),
- `P` = passes per second = 20 / 5 = **4**,
- `N` = nav writes per pass.

**Current projected per-world per-second cost:**
```
O( P · Σ_c ( query_cost + m_c · (attribute_lookup + nav_write) ) )
with N = P · Σ_c m_c     (a nav write for every eligible mob, every pass)
```
The **nav-write term** (`N`) dominates: `N ≈ 4 · (eligible mobs in loaded chunks)`. Under the edge-triggered model, `N` collapses to the number of **profile transitions** (≈ 0 in steady state), so the dominant term tends to the query + attribute-lookup term.

**Bounded model target (`PROPOSED`):**
```
O( P · Σ_c ( query_cost + m_c / staggerFactor · conditional_cost ) )
N → transitions only
```

> These are **structural projections**, not benchmark results. No claim is made that any specific MSPT value is achieved.

---

## 5. What must be measured before any performance claim (Section H)

1. **Per-pass wall time** of `actuateAll` split by actuator (`MobBehaviorActuator` vs `VillageActuator`), at known entity counts.
2. **Navigation recompute rate** attributable to UTD nav writes (compare path-recalc frequency with conditioning on vs off).
3. **MSPT distribution** (idle vs active) with conditioning on vs off, using the existing profilers (`TickTimeProfiler`, `InvocationProfiler`).
4. **Entity-count scaling curve** (e.g. 10/50/200 mobs in a loaded chunk).
5. **Allocation rate / GC pauses** during the substrate pass.
6. **Attribute-modifier count** per mob over time (confirm no stacking; confirm removal behaviour with the proposed recovery path).

No item above has been measured in this audit. Performance is therefore **`UNTESTED`**, not "acceptable".

---

## 6. Findings (Section H)

1. **The mob path is pass-based (5 ticks), not per-tick** — a good baseline, but it does a full-column AABB query and iterates all eligible mobs per chunk every pass, and issues a **nav write per eligible mob per pass**.
2. **Navigation churn is the principal risk**, not UTD's own bookkeeping. The design should eliminate steady-state nav writes (edge-triggered, §3).
3. **There is a double mob scan** (mob + villager actuators) that can be folded into one pass.
4. **No persistent entity overhead** exists today; conditioning is transient (temporary modifiers) and allocation-light.
5. **All performance claims are `UNTESTED`**; the measurement list in §5 must precede any "acceptable" statement.
