# 08 — UTD / mod responsibility architecture

## Responsibility layers

### UTD-native

- Store and evolve the per-chunk substrate and regional state.
- Convert selected native Minecraft observations into UTD inputs.
- Run environmental/ecological succession currently implemented in `environment/` and `ecology/`.
- Interpret substrate into UTD semantics and intent.
- Own UTD-specific field visualization and world actuators.
- Persist UTD state and expose administrative/research telemetry.

### External specialist

- Fabric API and Architectury provide infrastructure.
- Scriptor may own spell creation/casting/progression if chosen.
- One AI mod, if compatible and useful, owns its specific perception/AI mechanics. UTD should not duplicate pathfinding or full mob goal engines.
- JustQuests may own player quest-book progression if included.

### Integration boundary

Preferred order: native Fabric lifecycle/player/block/entity/world events where they expose sufficient facts; then documented mod API or events; only as a last resort, narrowly scoped mixin, with explicit compatibility risk. No local evidence yet establishes Scriptor, MobAwareness or JustQuests event APIs suitable for UTD.

| Source → destination | Data/event | Direction | Feasibility | Required work |
|---|---|---|---|---|
| Minecraft/Fabric → UTD input | movement, block changes, entity events, environmental samples | into UTD | Native events exist in current implementation for a subset | Define canonical event/input contract; map units and idempotency. |
| UTD substrate → UTD interpretation | A/M/D/B/S, stencil, modal exposure | internal | Connected | Document semantic version and thresholds. |
| UTD context → mob behavior | regional stress/recovery and interpreted intent | UTD to UTD mob service; external mod integration unverified | Partial today | Keep native AI behavior safe; add adapter only if chosen AI exposes API. |
| MobAwareness → UTD | awareness/perception signals | external to UTD | Unverified | Inspect public API/events and license/runtime compatibility. |
| Scriptor → UTD | cast/ritual/effect events | external to UTD | Unverified | Verify callbacks/API; translate event into bounded UTD input without altering spell logic. |
| UTD → Scriptor | field context affecting magic outcomes | UTD to external | Speculative | Do not implement until Scriptor extension points are documented. |
| UTD actuator → Minecraft | block/weather/particle/entity effect | UTD to world | Source-connected | Live validation and safety checks. |
| JustQuests → UTD | quest completion/activity | external to UTD | Unverified | Determine event exposure; avoid making quest progress part of substrate math. |

The architecture should not let a mod-specific concept become a new substrate variable by default. Inputs should enter through existing UTD event/input contracts only when their meaning and normalization are explicit.
