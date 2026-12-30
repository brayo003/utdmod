# MARL Action Contract

## Historical action contract (`utd-marl-historical-action-v1`)
Defined in `HistoricalActionContract.java` and `action_schema_historical_v1.json`.

Two independent linear softmax heads over the same 32-D observation:
- direction head size 4: index `0,1,2,3` → `N,S,E,W` → historical env actions `2,3,4,5`;
- exploit head size 2: index `0,1` → `HARVEST,REST` → historical env actions `0,1`.

Historical environment actions are `0=HARVEST, 1=REST, 2=MOVE_N, 3=MOVE_S, 4=MOVE_E, 5=MOVE_W`. Greedy selection uses lowest-index tie breaking. Stage 5E rolls out one committed direction move then repeats an exploit action. There is no target, LOS, aim, bow draw, fire, or evade action.

## Minecraft skeleton action contract v1 (`utd-minecraft-skeleton-action-v1`)
Defined in `SkeletonAction.java`, `SkeletonActionContract.java`, `SkeletonActionContext.java`, and `action_schema_minecraft_v1.json`.

| ID | Action | Movement | Requires target | Requires LOS | Requires bow |
|---:|---|---|---|---|---|
| 0 | `HOLD` | no | no | no | no |
| 1 | `APPROACH` | yes | yes | no | no |
| 2 | `RETREAT` | yes | no | no | no |
| 3 | `REPOSITION` | yes | no | no | no |
| 4 | `AIM` | no | yes | yes | yes |
| 5 | `FIRE` | no | yes | yes | yes |
| 6 | `EVADE` | yes | no | no | no |

`RETREAT`, `REPOSITION`, and `EVADE` are permitted without a target per the contract and exercise defensive movement; they still require navigation availability and no vanilla navigation ownership.

## Validation, cooldown and fallback rules
Validation order (`SkeletonActionContract.validate`):
1. null context/action → `HOLD` (`NULL_ACTION`);
2. `HOLD` is always accepted (`HOLD_REQUESTED`);
3. current tick before decision-ready tick → `HOLD` (`DECISION_COOLDOWN`, default 5 ticks);
4. target-requiring action without target → `HOLD` (`TARGET_MISSING`);
5. LOS-requiring action without LOS → `HOLD` (`LINE_OF_SIGHT_MISSING`);
6. bow-requiring action without bow → `HOLD` (`BOW_MISSING`);
7. `FIRE` before fire-ready tick → `HOLD` (`FIRE_COOLDOWN`, 20 ticks);
8. movement action with unavailable navigation → `HOLD` (`NAVIGATION_UNAVAILABLE`);
9. movement action while vanilla goal owns navigation (`!navigation.isIdle()`) → `HOLD` (`VANILLA_GOAL_OWNERSHIP`);
10. `AIM`/`FIRE` while vanilla is using an item → `HOLD` (`VANILLA_ITEM_USE`);
11. otherwise action allowed.

Controller-level preconditions also fall back to `HOLD` for null/invalid/non-finite observation, schema mismatch, null context, policy exceptions/nulls, and any incompatible policy schema. Only `APPLIED` decisions start cooldowns; `FIRE` starts both decision cooldown and 20-tick fire cooldown.

## Vanilla arbitration
The controller is a separate opt-in layer (default disabled). It never injects/clears targets or removes vanilla goals. Movement is suppressed while vanilla owns navigation; aim/fire are suppressed while vanilla uses an item. `HOLD` is purely advisory and leaves vanilla state untouched.

## Compatibility gate
The historical action space is explicitly incompatible with the Minecraft skeleton action contract: it has only grid moves and harvest/rest; no action maps to target selection, LOS, aim, fire, or evade. Relabeling historical moves as combat actions would fabricate semantics and is forbidden. The recovered policy therefore fails the gate and returns `HOLD` only.
