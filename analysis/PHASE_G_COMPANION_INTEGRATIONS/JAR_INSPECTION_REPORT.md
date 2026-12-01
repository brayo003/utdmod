# Phase G — Companion JAR Bytecode Inspection Report

Status: **INSPECTION COMPLETE — GATE HELD (no integration code written)**
Scope: Phase G companions only — JustQuests, Scriptor, Jade. Native mob audit is Phase-incident scope and not covered here.
Authority: the installed JARs. No documentation for a different Minecraft version was used.

Evidence tags: `[SRC]` = observed in class bytecode / JAR metadata; `[INFER]` = reasoned from
observed bytecode; `[RUNTIME-UNVERIFIED]` = not exercised without launching Minecraft.

---

## 0. Method & tooling

- Tool: `javap -p` / `javap -p -c` from OpenJDK 17.0.17 (`/usr/lib/jvm/java-17-openjdk-amd64/bin`).
- Archives inspected in place, unmodified: `jar`/`unzip` listing + `javap` against the classpath.
- No JAR was extracted, patched, or re-signed. No Minecraft process was launched. No build was run.

### 0.1 JAR provenance `[SRC]`

| Artifact | Bytes | SHA-256 |
|---|---|---|
| `assets/JustQuests-fabric-1.20.4-0.5.3.jar` | 837,921 | `a082dd3cb06e092740d5c964bd870a688c3d6bc20f404663da04e043032854f2` |
| `assets/scriptor-1.2.1-1.20.4-fabric-sgd.jar` | 729,562 | `730d23d070932d91525272befabd6b4b08b143e9bf363f679fc0edd429c668ad` |
| `assets/Jade-1.20.4-fabric-13.3.1.jar` | 587,222 | `1e1356fb4082610d211186fb795144e964e4cb499e31efe4a4d413b76be654da` |

---

## 1. JustQuests — `justquests` 0.5.3

### 1.1 Registry signature (CONFIRMED) `[SRC]`

`com.erikedits.justquests.data.objective.QuestObjective`:

```java
public interface QuestObjective {
    Codec<QuestObjective> CODEC;
    Map<String, MapCodec<? extends QuestObjective>> ADDED;
    static void register(String, MapCodec<? extends QuestObjective>);
    static MapCodec<? extends QuestObjective> codecForType(String);
    abstract String typeId();
    default boolean distinct();
    static Component shown(QuestObjective);
    abstract int requiredCount();
    abstract String displayName();
    abstract Component display();
    default Component goal();
    default Item icon();
}
```

- `register(String, MapCodec)` body is `ADDED.put(key, value)` `[SRC]`.
- `codecForType(String)` dispatches over **18 built-in ids**
  (`justquests:collect_item, kill_mob, place_block, craft_item, tame_animal, gain_advancement,
  visit_dimension, reach_level, reach_location, mine_block, breed_animal, consume_item, smelt_item,
  enchant_item, use_item, have_item, anvil_item, grindstone_item`), and its **`default:` branch reads
  `ADDED.get(typeId)`**, throwing only if absent `[SRC]`.
- ⇒ **`register(...)` genuinely enables a custom `type` string to decode.** The user's requested
  signature `register(String, MapCodec<?>)` is exact.

### 1.2 Registration timing (CONFIRMED) `[SRC]`

`com.erikedits.justquests.JustQuestsFabric.onInitialize()` (this mod's `ModInitializer`, i.e. mod
init, **not** `SERVER_STARTED`) performs, in order:
`QuestNetwork.register()`, `ResourceManagerHelper.get(...).registerReloadListener(...)`,
`CommandRegistrationCallback.EVENT`, `ServerLifecycleEvents.SERVER_STARTING`, `SERVER_STARTED`,
`SERVER_STOPPING`.

- The quest reload listener is registered at **mod init** `[SRC]`.
- Decode of `QuestObjective` happens through `QuestObjective.CODEC` (a `type`-dispatched `Codec`
  whose map function calls `codecForType`) during resource/data loading `[SRC]`.
- ⇒ A custom objective **must register before the quest datapack is decoded**, i.e. during
  `ModInitializer.onInitialize()` — matching the blaac requirement and ruling out `SERVER_STARTED`.
  Registering in UTD's own `onInitialize()` satisfies this (it precedes any server resource reload).

### 1.3 Evaluation constraint (CRITICAL) `[SRC]`

- `com.erikedits.justquests.event.FabricQuestHooks` supplies JustQuests' own progress lambdas.
  `lambda$onPlayerTickReach$11` is `instanceof`-gated to **only** `ReachLocationObjective`,
  `ReachLevelObjective`, `GainAdvancementObjective`. There is **no generic `test()` path** for
  arbitrary registered objectives.
- `com.erikedits.justquests.progress.QuestProgressService` is `public static`:
  `advance(ServerPlayer, QuestProgressService$ObjectiveTest)` (and an `advance(ServerPlayer, String, ...)`
  overload), where `ObjectiveTest` is `public abstract int amount(QuestObjective)` `[SRC]`.
- ⇒ **A UTD custom objective decodes but is not auto-evaluated by JustQuests.** Completion must be
  driven externally: UTD calls `QuestProgressService.advance(player, obj -> <utd amount for obj>)`
  on the appropriate server tick/event. `advance(player, test)` iterates active objectives, calls the
  supplied lambda, then `counted(...)` → `QuestProgress.increment(...)` `[SRC]`.
- `QuestManager extends SimpleJsonResourceReloadListener implements IdentifiableResourceReloadListener`
  (INSTANCE, GSON, DIRECTORY, BUILT_IN set) `[SRC]`.

### 1.4 Packaging `[SRC]`

`environment: *`; entrypoints `main = com.erikedits.justquests.JustQuestsFabric`,
`client = ...client.JustQuestsFabricClient`; depends `fabricloader >=0.16`, `minecraft 1.20.4`,
`java >=17`, `fabric-api *`; bundles `META-INF/jars/fabric-permissions-api-0.3.1.jar`.

---

## 2. Scriptor — `scriptor` 1.2.1-1.20.4

### 2.1 The "binding registry" flag — RESOLVED: it EXISTS `[SRC]`

The blaac document flagged that Scriptor's binding/registration surface was unconfirmed
("may require bytecode inspection to find, or it may not exist"). **It exists and is public.**

`com.ssblur.scriptor.api.ScriptorRegistry`:

```java
public class ScriptorRegistry {
    public static Word register(String, Word);
    public static Word register(Identifier /*class_2960*/, Word);
}
```

- Both requested signatures are present. The `Identifier` overload delegates to the `String`
  overload via `Identifier.toString()` `[SRC]`.
- The `String` overload runtime-dispatches on the `Word`'s concrete type to
  `com.ssblur.scriptor.registry.words.WordRegistry.INSTANCE.register(...)` for `Action`, `Subject`
  or `Descriptor`; any other `Word` subtype throws
  `RuntimeException("Unknown Word type! Expected one of Action, Subject, or Descriptor.")` `[SRC]`.
- Backing store: `WordRegistry` (singleton `INSTANCE`) with three Guava `HashBiMap<String, …>`:
  `actionRegistry`, `descriptorRegistry`, `subjectRegistry` `[SRC]`.

**Consequence:** the Scriptor integration scope is fully supported — no scope reduction needed, no
fabrication, no companion modification.

### 2.2 `Word` / `Action` / `Descriptor` / `Subject` (CONFIRMED) `[SRC]`

```java
public abstract class Word {
    public abstract Word.Cost cost();
}

public final class Word.Cost extends Record {          // record(double cost, COSTTYPE type)
    public static Word.Cost add(double);
    public static Word.Cost multiply(double);
    public static Word.Cost discount(double);
    public double cost(); public COSTTYPE type();
}

public enum COSTTYPE { ADDITIVE, MULTIPLICATIVE, ADDITIVE_POST }

public abstract class Action extends Word {
    public abstract void apply(Targetable caster, Targetable target, Descriptor[] descriptors);
}

public abstract class Descriptor extends Word {
    public boolean allowsDuplicates();                 // concrete, overridable
}

public abstract class Subject extends Word {
    public abstract CompletableFuture<List<Targetable>> getTargets(Targetable caster, Spell spell);
}
```

- The blaac-predicted `void apply(Targetable, Targetable, Descriptor[])` is exact `[SRC]`.
- `Word` has a single abstract method (`cost()`); `Action`/`Descriptor`/`Subject` add the abstract
  methods above. `Descriptor` adds no new abstract method beyond `Word.cost()` `[SRC]`.
- **Cost context caveat (matches blaac §9):** `cost()` takes **no arguments** — it cannot depend on
  caster/target. It is a static per-word cost descriptor. Dynamic, location-conditioned behaviour
  must therefore live in `Action.apply(...)` / `Subject.getTargets(...)`, not in `cost()` `[SRC]`.

### 2.3 `Targetable` — world + position access (CONFIRMED) `[SRC]`

`com.ssblur.scriptor.helpers.targetable.Targetable` exposes (public):

- `Vec3d getTargetPos()` `[SRC]`
- `BlockPos getTargetBlockPos()` / `BlockPos getOffsetBlockPos()` / `BlockPos getOrigin()` `[SRC]`
- `World getLevel()` (`net.minecraft.class_1937`) `[SRC]`
- `Direction getFacing()` `[SRC]`
- `Targetable getFinalTargetable()` / `simpleCopy()` `[SRC]`

`EntityTargetable extends Targetable` with `Entity getTargetEntity()` (`class_1297`) and a
`EntityTargetable(Entity)` constructor `[SRC]`.

⇒ **Yes — caster/target world and position are fully accessible.** A UTD `Action` can resolve world +
chunk + position from `caster`/`target` and route into the UTD snapshot/actuation API.

### 2.4 Registration timing (CONFIRMED) `[SRC]`

- Entrypoint: `main = com.ssblur.scriptor.fabric.ScriptorModFabric implements ModInitializer` →
  `ScriptorModFabricLike.init()` → `ScriptorMod.init()` `[SRC]`.
- `ScriptorMod.init()` registers blocks/items/entities/events/effects/etc., and calls
  `ScriptorEvents.register()`; it does **not** explicitly enumerate built-in words `[SRC]`.
- Built-in words initialize via `WordRegistry`'s static init, which constructs the holder singletons
  `ACTIONS`, `POTION_ACTIONS`, `COLOR_DESCRIPTORS`, `DESCRIPTORS`, `OFFSET_DESCRIPTORS`,
  `INVENTORY_DESCRIPTORS`, `SUBJECTS`; those holders register their words in their own init `[SRC]`.
- Datapack words: `WordReloadListener` (registered at mod init for `class_3264.field_14190`) loads
  `scriptor/actions/*` JSON as `CommandAction`s and registers them via
  `WordRegistry.register(String, Action)` **additively** — its `apply(...)` only replaces its own
  local `HashMap`, and does **not** clear `WordRegistry` `[SRC]`.
- ⇒ UTD can register its words at `ModInitializer.onInitialize()` (first reference to
  `ScriptorRegistry`/`WordRegistry` triggers class-init of the built-ins). Registration is additive
  and survives datapack reloads. No ordering conflict with spell datapacks.

### 2.5 Packaging `[SRC]`

`environment: *`; depends `fabric *`, `minecraft >=1.19.2`, `architectury >=6.2.43`.
Architectury is required by Scriptor — the companion `architectury-11.1.17-fabric.jar` is present in
`assets/`.

---

## 3. Jade — `jade` 13.3.1 (1.20.4 build)

### 3.1 Plugin entrypoint (CONFIRMED) `[SRC]`

`fabric.mod.json` `entrypoints` includes a **`jade`** key:

```json
"jade": [
  "snownee.jade.addon.core.CorePlugin",
  "snownee.jade.addon.vanilla.VanillaPlugin",
  "snownee.jade.addon.universal.UniversalPlugin",
  "snownee.jade.addon.debug.DebugPlugin"
]
```

`CorePlugin implements snownee.jade.api.IWailaPlugin` `[SRC]`. ⇒ In 1.20.4 (Jade 13.3.x) a third-party
plugin registers by declaring a **`jade` Fabric entrypoint** whose value implements `IWailaPlugin`.
This is the 1.20.4 API; the 1.20.5+ approach was not used.

### 3.2 `IWailaPlugin` (CONFIRMED) `[SRC]`

```java
public interface IWailaPlugin {
    default void register(IWailaCommonRegistration);       // common / server side
    default void registerClient(IWailaClientRegistration); // client side
}
```

`interface WailaPlugin extends Annotation { String value(); }` also exists (annotation marker).

### 3.3 Server data providers & client components (CONFIRMED) `[SRC]`

`IWailaCommonRegistration` (server/common):
```java
void registerBlockDataProvider(IServerDataProvider<BlockAccessor>, Class<? extends BlockEntity>);
void registerEntityDataProvider(IServerDataProvider<EntityAccessor>, Class<? extends Entity>);
// + registerItemStorage / registerFluidStorage / registerEnergyStorage / registerProgress
```

`IServerDataProvider<T extends Accessor<?>> extends IJadeProvider`:
```java
void appendServerData(NbtCompound, T);      // class_2487, T
```

`IBlockComponentProvider.appendTooltip(ITooltip, BlockAccessor, IPluginConfig)`;
`IEntityComponentProvider.appendTooltip(ITooltip, EntityAccessor, IPluginConfig)` `[SRC]`.

`Accessor<T>` provides `getLevel()`, `getPlayer()`, `getServerData()` (NbtCompound — server→client
payload), `isServerConnected()`, `getPickedResult()`, `showDetails()`, `getTarget()` `[SRC]`.
`BlockAccessor` adds `getBlock()/getBlockState()/getBlockEntity()/getPosition()/getSide()`;
`EntityAccessor` adds `getEntity()` `[SRC]`.

`Identifiers` exposes `ResourceLocation` keys; `Identifiers.JADE(String)` builds `jade:<name>`.
`IJadeProvider` requires `ResourceLocation getUid()` and `int getDefaultPriority()` `[SRC]`.

⇒ Server→client sync is via `appendServerData(NbtCompound, accessor)` on the server and
`accessor.getServerData()` on the client — consistent with blaac's "do not guess server values
client-side".

### 3.4 Packaging / side-safety `[SRC]`

`main = snownee.jade.util.CommonProxy`, `client = snownee.jade.util.ClientProxy`; depends
`fabricloader >=0.14`, `minecraft >=1.20.3`, `java >=17`. `IWailaClientRegistration` lives in the
common `snownee.jade.api` package (present on both sides), so implementing `registerClient` in one
plugin class does not by itself force client-only MC types into server-loaded classes — but blaac
§13's "no client-only references in server-loaded classes" still governs the UTD plugin's own code.

---

## 4. Cross-cutting prerequisites (build & packaging) `[SRC]`

These are **required before any integration class can compile** and were not present beforehand:

1. **Companion JARs are NOT on UTD's compile classpath.** Current
   [build.gradle](file:///home/lenovo/Git/new_world/build.gradle#L24-L36) declares only minecraft,
   yarn, fabric-loader `0.15.10`, fabric-api `0.92.1+1.20.4`, and Baritone (`modCompileOnly`). The
   three companion JARs in `assets/` are not referenced. Integration code cannot compile until they
   are added (e.g. `modCompileOnly files("assets/…jar")`).
2. **UTD `fabric.mod.json` has no companion entrypoints.**
   [fabric.mod.json](file:///home/lenovo/Git/new_world/src/main/resources/fabric.mod.json#L9-L12)
   declares only `main = com.utdmod.UTDMod` and `client = com.utdmod.client.UTDModClient`. Jade needs
   a new `jade` entrypoint; JustQuests/Scriptor need no entrypoint (imperative registration from
   `UTDMod.onInitialize()`), but optionally a `suggests` block.
3. **Established optional-mod pattern:** `com.utdmod.client.research.BaritoneClientIntegration` uses
   `FabricLoader.getInstance().isModLoaded(id)` — the precedent for `isModLoaded("justquests")`,
   `isModLoaded("scriptor")`, `isModLoaded("jade")`, keeping companion types isolated per blaac §19.
4. **No existing UTD companion integration code exists** in `src/` `[SRC]` (searched justquests /
   scriptor / jade / `com.utdmod.integration` / `isModLoaded`).

---

## 5. Discrepancies vs blaac (recorded, not resolved)

1. **blaac PART II (early audit)** states "Scriptor binding registry: not present … Requires
   Scriptor modification" and "Scriptor external bindings: unverified". **This is superseded:** the
   registry is present, public, and sufficient (see §2). No Scriptor modification is required.
2. **fabric-api version:** blaac §2 lists Fabric API `0.97.3+1.20.4`; the build declares
   `0.92.1+1.20.4`. (Consistent with the known project lesson: build-file declarations may lag the
   runtime environment.) Flagged only; not changed.
3. **JustQuests evaluation model:** blaac's objective plans assume externally-driven evaluation is
   available; confirmed — but note it is **not** automatic (see §1.3). Objective completion must be
   pushed by UTD.

---

## 6. Gate statement

- This report is delivered **before** any integration code is written, per the Phase G gate.
- No source file, build file, `fabric.mod.json`, or companion JAR was modified during inspection.
- Git was not touched (no reset/clean/stash/checkout/commit/push). Working tree preserved.
- Minecraft was not launched. All findings are `[SRC]` unless tagged otherwise; none are `[TEST]`.

## 7. Open decisions needed before implementation

- D-G1: Confirm companion JARs may be added to `build.gradle` as `modCompileOnly` (offline `files(...)`
  from `assets/`), plus any required `suggests` entries.
- D-G2: Confirm UTD drives JustQuests objective completion via `QuestProgressService.advance(...)`
  (no JustQuests auto-eval exists).
- D-G3: Confirm Jade plugin is a new `jade` entrypoint and that UTD may add that entrypoint.
- D-G4: Confirm the exact UTD actuation/source IDs to use for spell- and quest-originated
  disturbances (must be a registered source; no internals).
