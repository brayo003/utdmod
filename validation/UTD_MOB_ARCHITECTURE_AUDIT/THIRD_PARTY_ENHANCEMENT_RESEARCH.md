# Third-Party Enhancement Research (Section I)

**Audit:** Section I — find, download and inspect existing open-source mob-behaviour enhancement projects.
**Research workspace (outside the production source tree):** `/home/lenovo/Git/utd_mob_research/`
**Production tree (unmodified):** `/home/lenovo/Git/new_world/`
**Date:** 2026-11-17
**Target project (UTD):** Minecraft 1.20.4, Fabric Loader 0.15.10, Fabric API 0.92.1+1.20.4, Java 17, Yarn mappings, server-side simulation mod.

**Evidence-strength legend:** `VERIFIED (source)` = read directly from cloned source/build files; `VERIFIED (web)` = official project page / GitHub API; `UNCONFIRMED` = not confirmable; treat as uncertain.

Network was available. Sources were fetched with `git clone --depth 1 --branch <branch>`. **No compiled binaries were downloaded or treated as references.**

---

## 1. Scope and method

Candidates considered: **SmartBrainLib**, **Zombie Awareness**, **Improved Mobs**, **AI Improvements**, plus briefly **Adaptive Mob AI**, **Enhanced AI**, **Simplified AI Logic**, **Smart Z**. The four strongest were cloned and read. UTD's own conditioning model was read (read-only) to assess fit.

### UTD fit constraint (what a candidate must satisfy) — VERIFIED (source)
- `field/MobBehaviorActuator` scans `MobEntity` **per chunk area** and, for `AnimalEntity`/`HostileEntity`, uses `setTarget()`, `getNavigation()` movement, `setBreedingAge()`, and additive **attribute modifiers** (`GENERIC_MOVEMENT_SPEED`, `GENERIC_FOLLOW_RANGE`) with fixed UUIDs.
- Runs on the **5-tick substrate cadence**, loaded chunks only, driven by `SubstrateSemantics` + `IntentType` (read-only from the interpretation layer).
- **Does not replace entities and does not use the vanilla Brain system.** It lightly conditions *existing* vanilla mobs. This is the single most important fit constraint.

---

## 2. Candidate records (Section-I fields)

### 2.1 SmartBrainLib (SBL)

| Field | Value | Evidence |
|---|---|---|
| Project name | SmartBrainLib | VERIFIED (web) |
| Official repository | https://github.com/Tslat/SmartBrainLib | VERIFIED (source) |
| Latest relevant release | `1.14.1` (`1.20.4` branch) | VERIFIED (source: `gradle.properties`) |
| MC + loader compatibility | MC **1.20.4**, Fabric Loader 0.15.10, Fabric API 0.97.0+1.20.4; NeoForge 20.4.232; Quilt/Forge on other branches | VERIFIED (source) |
| License | **MPL-2.0** | VERIFIED (source: `LICENSE`, `fabric.mod.json`) |
| Dependencies | Fabric: `fabricloader>=0.15`, `fabric-api`, `minecraft>=1.20`, `java>=17`. No third-party mod deps. | VERIFIED (source) |
| Source archive / commit | `1.20.4` @ `3e8cbe451f8ad4d83d213ed1010f4ae218f5d928` (2024-04-24) | VERIFIED (source) |
| Build requirements | Gradle multi-project (Common/Fabric/NeoForge); parchment `2024.04.14`; `-Xmx3G` | VERIFIED (source) |
| Goal/AI architecture | Re-implements the vanilla **Brain**: `SmartBrain extends Brain`, `ExtendedBehaviour`, `GroupBehaviour`/`SequentialBehaviour`/`OneRandomBehaviour`, `ExtendedSensor`, `SmartBrainSchedule`, activity groups. | VERIFIED (source) |
| Entity coverage | **Only Brain entities implementing `SmartBrainOwner`** | VERIFIED (source) |
| Tick/update strategy | Per-entity brain tick with SBL cooldowns; sensors on their own intervals; **not** a global scheduled scan. | VERIFIED (source) |
| Pathfinding/navigation | `ExtendedNavigator`, `SmoothGroundNavigation`; behaviours set walk targets. | VERIFIED (source) |
| Memory / group coordination | Memory-module based; no built-in multi-entity group/hive beyond shared-memory patterns. | VERIFIED (source) |
| Estimated overhead | Low-to-moderate; author claim (not benchmarked here). | UNCONFIRMED |
| Extractable components | **Yes, at class granularity** (behaviours, sensors). MPL-2.0 = file-level copyleft. | VERIFIED (source) |
| Conflicts with vanilla AI / UTD actuator model | **High** — SBL *replaces* AI for brain entities; cannot condition goal-based vanilla mobs without converting each mob. Minimal mixins. | VERIFIED (source) |
| Mapping note | SBL uses **Mojmap/parchment** (`ServerLevel`, `net.minecraft.world.entity.ai.Brain`); UTD is **Yarn** (`ServerWorld`). Literal extraction needs remapping. | VERIFIED (source) |

**Takeaway:** the only candidate with an **exact Fabric 1.20.4 / Loader 0.15.10** match and a permissive-ish license, but it targets the **Brain** system while UTD conditions **goal-based** mobs → **study / class-extraction** source, not a direct fit.

### 2.2 Zombie Awareness

| Field | Value | Evidence |
|---|---|---|
| Repository | https://github.com/Corosauce/ZombieAwareness | VERIFIED (web) |
| Latest relevant version | `1.20.1-1.13.1` (`1.20` branch) | VERIFIED (source) |
| MC + loader | MC **1.20.1**, Fabric Loader 0.14.21; Forge 47.1.0 also built. **No 1.20.4 branch.** | VERIFIED (source) |
| License | **All Rights Reserved** | VERIFIED (source: `gradle.properties`, `fabric.mod.json`) |
| Dependencies | Requires **CoroUtil** (external library) | VERIFIED (source) |
| Source / commit | `1.20` @ `3b15771a2cdf72dc61aeadf644e0ee16e18345a7` (2024-09-14) | VERIFIED (source) |
| Build requirements | Dual Gradle scripts; CoroUtil; parchment `2023.06.26` | VERIFIED (source) |
| Goal/AI architecture | **Not** a goal/Brain library — a "senses" layer: `EnumSenseType {SCENT_BLOOD, SOUND, WAYPOINT}`; a **custom entity** `EntityScent` (`MAX_AGE ≈ 30 s`) investigated by mobs; mixins into targeting/sound/path recompute. | VERIFIED (source) |
| Entity coverage | Configurable mob lists; default zombies + others. | VERIFIED (source) |
| Tick/update strategy | Event-driven sound capture + per-entity tick list; scent nodes age. | VERIFIED (source) |
| Pathfinding/navigation | Re-computes paths toward scent nodes; no custom navigator. | VERIFIED (source) |
| Memory / group coordination | Per-entity persistent `HashMap<UUID, CompoundTag>`; **emergent** group behaviour via shared scent nodes + alert timing. | VERIFIED (source) |
| Estimated overhead | Moderate (adds world entities). | UNCONFIRMED |
| Extractable components | **No** — ARR. | VERIFIED (source) |
| Conflicts with vanilla AI / UTD actuator model | Adds a custom entity type + mixes into targeting/sound; coexists but does not integrate into UTD's chunk actuator. | VERIFIED (source) |

**Takeaway:** best **conceptual** reference for **memory (decaying nodes)** and **emergent group coordination**; **ARR forbids reuse**, targets 1.20.1, needs CoroUtil. **Study only.**

### 2.3 Improved Mobs

| Field | Value | Evidence |
|---|---|---|
| Repository | https://github.com/Flemmli97/ImprovedMobs | VERIFIED (source) |
| Latest relevant version | `1.13.7` (`1.20.1` branch) | VERIFIED (source) |
| MC + loader | MC **1.20.1** (Fabric + Forge). Branches 1.20.1/1.20.6/1.21. **No 1.20.4.** | VERIFIED (source) |
| License | **ARR** | VERIFIED (source: `fabric.mod.json`) |
| Dependencies | **tenshilib** (required), cloth-config, modmenu, Architectury | VERIFIED (source) |
| Source / commit | `1.20.1` @ `029b8c20302a76bac1af9f5140e2abb6f73fea5c` (2026-06-19) | VERIFIED (source) |
| Build requirements | Architectury Loom + shared external Gradle script; common/fabric/forge modules | VERIFIED (source) |
| Goal/AI architecture | **Goal-based** variant goals (`BlockBreakGoal`, `LadderClimbGoal`, `StealGoal`, `Water/FlyRidingGoal`) + pathfinding mixins making breakable blocks pathable; spawn-time difficulty scaling. | VERIFIED (source) |
| Entity coverage | All hostile mobs (config-driven). | VERIFIED (web) |
| Tick/update strategy | Difficulty computed once at spawn; added goals run per-entity; pathfinding mixins. | VERIFIED (source) |
| Pathfinding/navigation | Custom `WaterNavigation`, `FlyNodeEvalRider`; pathfinding mixins. | VERIFIED (source) |
| Memory / group coordination | None identified. | VERIFIED (source, absence) |
| Estimated overhead | Moderate. | UNCONFIRMED |
| Extractable components | **No** — ARR. | VERIFIED (source) |
| Conflicts with vanilla AI / UTD actuator model | Heavily mixin-based goal injection; not compatible with UTD's light actuator model; needs tenshilib. | VERIFIED (source) |

**Takeaway:** conceptual reference for **selective abilities + spawn-time scaling**; ARR + 1.20.1 + tenshilib make it unusable for reuse.

### 2.4 AI Improvements (Built Broken Modding)

| Field | Value | Evidence |
|---|---|---|
| Repository | https://github.com/BuiltBrokenModding/AI-Improvements | VERIFIED (web) |
| Version in cloned branch | `0.5.2`, `AI-Improvements-1.18.2` | VERIFIED (source) |
| MC + loader | Cloned branch = MC **1.18.2, Forge**. Web: later builds **NeoForge** (1.20.2–1.20.6+); Forge stopped after 1.20.1. **No Fabric.** | VERIFIED (source/web) |
| License | **MIT, "Applies to Code only"** (© 2022 Built Broken Modding) | VERIFIED (source: `LICENSE`) |
| Dependencies | None (Forge mod) | VERIFIED (web) |
| Source / commit | `1.18` @ `32239351ec6c8aae519b492f318f2debf38605a7` (2022-10-05) | VERIFIED (source) |
| Build requirements | Gradle, Forge `1.18.2-40.1.80`, parchment `2022.09.04-1.18.2`; small (~19 Java files) | VERIFIED (source) |
| Goal/AI architecture | **Config-driven modifier/editor system** (closest in spirit to UTD): `ModifierSystem`, `ModifierLayer`/`Level`/`Node`, `IEntityAiModifier`, `ConfigDrivenEdit`, `FilterLayer`/`FilterNode`/`IFilterNode`, editors `GenericRemove`/`FilteredRemove`, plus `FixedLookControl` and `FastTrig`. | VERIFIED (source) |
| Entity coverage | Selectable via filters/config; removes/edits idle goals. | VERIFIED (web) |
| Tick/update strategy | **Very low** — cached look math, removes per-tick idle goals, no world scan. | VERIFIED (web) |
| Pathfinding/navigation | Not the focus; operates on goal lists. | VERIFIED (source) |
| Memory / group coordination | None. | VERIFIED (source, absence) |
| Estimated overhead | **Lowest** (author VisualVM claim). | UNCONFIRMED |
| Extractable components | **Yes** — MIT (code only). The **filter → select entities → edit/remove** pattern is a strong template. | VERIFIED (source) |
| Conflicts with vanilla AI / UTD actuator model | Removes vanilla goals (behaviour change) but is additive/opt-out, not AI replacement; main blockers: **no Fabric**, **1.18.2 branch**, mapping/loader port. | VERIFIED (source) |

**Takeaway:** best **license (MIT code)** and closest **conceptual match** to UTD's selection/conditioning model; strongest reference for **minimal per-tick cost**. No Fabric build; branch is 1.18.2.

### 2.5 Briefly assessed (not downloaded)

| Project | Repo | MC/Loader | License | Note | Evidence |
|---|---|---|---|---|---|
| Adaptive Mob AI | github.com/smokydastona/Adaptive-Minecraft-Mob-Ai | 1.20.1 Fabric+Forge | **MIT** | Per-mob Deep Q-Network ML; 70+ mobs; heavy compute/persistence. Overkill vs UTD's light actuator. | VERIFIED (web) |
| Enhanced AI | github.com/Insane96/EnhancedAI | 1.20.x **Forge** | **None declared** (→ ARR) | Ability tweaks; Forge-only, no licence file. | VERIFIED (web) |
| Simplified AI Logic | Modrinth `simplified-ai-logic` | 1.20.1 Fabric (+Architectury) | UNCONFIRMED | Optimisation (cooldown looks, no wandering); no source repo found. | UNCONFIRMED |
| Smart Z | CurseForge only | 1.20.1/1.19.2/1.16.5 **Forge** | **ARR** | Zombie rework; no OSS reuse. | VERIFIED (web) |

---

## 3. Recommendation (feeds deliverable 09)

1. **Best to study:** **SmartBrainLib** (exact 1.20.4 Fabric, MPL-2.0) — modular behaviours/sensors/memories/schedules. Secondary: **Zombie Awareness** for memory + emergent group coordination (ideas only, ARR).
2. **Best to extract code:** **AI Improvements** (MIT, code only) for the filter→select→edit pattern and minimal-cost look control; **SmartBrainLib** (MPL-2.0) if a 1.20.4-Fabric-native class is preferred. Both need **Mojmap→Yarn** remap.
3. **Best for direct compatibility:** **NONE** — no candidate is a drop-in; SBL is drop-in only for Brain entities.
4. **Preferred approach:** **a small custom UTD adapter**, adopting the *patterns* of AI Improvements (MIT) and SmartBrainLib (MPL-2.0), while keeping UTD's lightweight `setTarget()`/navigation/attribute-modifier model. Do **not** import an entire independent simulation.

---

## 4. Downloaded sources (exact paths, commits, licenses)

All under `/home/lenovo/Git/utd_mob_research/` (**outside** the production source tree):

| Path | Project | Branch | Commit | Date | License |
|---|---|---|---|---|---|
| `/home/lenovo/Git/utd_mob_research/SmartBrainLib` | SmartBrainLib | `1.20.4` | `3e8cbe451f8ad4d83d213ed1010f4ae218f5d928` | 2024-04-24 | **MPL-2.0** |
| `/home/lenovo/Git/utd_mob_research/ZombieAwareness` | Zombie Awareness | `1.20` | `3b15771a2cdf72dc61aeadf644e0ee16e18345a7` | 2024-09-14 | **ARR** |
| `/home/lenovo/Git/utd_mob_research/ImprovedMobs` | Improved Mobs | `1.20.1` | `029b8c20302a76bac1af9f5140e2abb6f73fea5c` | 2026-06-19 | **ARR** |
| `/home/lenovo/Git/utd_mob_research/AI-Improvements` | AI Improvements | `1.18` | `32239351ec6c8aae519b492f318f2debf38605a7` | 2022-10-05 | **MIT** (code only) |

Download command: `git clone --depth 1 --branch <branch> <repo-url> <dir>`.

---

## 5. Claims marked UNCONFIRMED (do not rely on these)

- Exact computational overhead for any candidate (not benchmarked here; AI Improvements' "50–80% AI CPU reduction" is the **author's** VisualVM claim).
- Whether SBL entities are in practice more efficient than goal-based mobs (author claim).
- Licensing for Simplified AI Logic (no source repo found).
- Whether any newer AI-Improvements build has a Fabric variant (**none found**).
- Any Fabric 1.20.4 build of Zombie Awareness or Improved Mobs (**no such branch**).
- Adaptive Mob AI source quality / runtime cost (not cloned).

## 6. Explicit non-fabrication note

No compatibility or licence claim here is invented. Where a 1.20.4 Fabric branch does not exist, it is stated as absent (verified by branch listing). Licences were read from each repository's own files (`LICENSE`, `gradle.properties`, `fabric.mod.json`) and/or GitHub API metadata. Unverifiable items are tagged **UNCONFIRMED**.
