# Phase 9 — Mixin Compatibility Review

**Status:** Complete; 8 build warnings explicitly dispositioned
**Config:** `src/main/resources/utdmod.mixins.json` registers **only** `SpawnHelperMixin`

---

## 1. Warning inventory [measured from the Phase 9 build log]

| # | Class | Warning |
|---:|---|---|
| 1 | `PiglinBrainMixin` | Unable to determine descriptor for `@Inject` target method |
| 2 | `VillagerEntityTradeMixin` | Unable to determine descriptor for `@Inject` target method |
| 3 | `CatEntityPhantomMixin` | Unable to determine descriptor for `@Inject` target method |
| 4 | `EndermanEntityMixin` | Unable to determine descriptor for `@Inject` target method |
| 5 | `PiglinBrainMixin` | Cannot find target for `@Shadow` field in `PiglinEntity` |
| 6 | `VillagerEntityTradeMixin` | Cannot find target for `@Shadow` field in `VillagerEntity` |
| 7 | `CatEntityPhantomMixin` | Cannot find target for `@Shadow` field in `CatEntity` |
| 8 | `EndermanEntityMixin` | Cannot find target for `@Shadow` field in `EndermanEntity` |

The build still prints 8 warnings because the Java/Mixin annotation processor compiles every
source file, including classes that are not in the mixin config.

## 2. Registration audit [measured]

`utdmod.mixins.json` contains exactly:

```json
"mixins": ["SpawnHelperMixin"]
```

The six other mixin source files (`PiglinBrainMixin`, `VillagerEntityTradeMixin`,
`CatEntityPhantomMixin`, `EndermanEntityMixin`, `LootTableMixin`, `RaidManagerMixin`) are not
registered. They are dead source, not runtime mixins.

## 3. Runtime evidence [measured]

On every Phase 9 disposable-server boot:

- `SpongePowered MIXIN Subsystem Version=0.8.7 ... Env=SERVER` initialized;
- MixinExtras initialized;
- no mixin apply failure, no `InvalidMixinException`, no `ClassNotFoundException` for a mixin
  target, and no UTD mixin-related crash;
- the server reached "Done" and processed live gameplay.

`SpawnHelperMixin` is the only registered mixin; no warning is attributed to it.

**Interpretation:** the eight warnings do not indicate a runtime-incompatible applied mixin,
because the four warned classes are not applied at all. They do indicate dead/incomplete source
that cannot be used without a proper mapping-target fix.

## 4. Dispositions

| Warning group | Disposition | Rationale |
|---|---|---|
| 4 × `@Inject` descriptor | **Confirmed harmless with evidence (unregistered)** | Class is not in the mixin config and never loads |
| 4 × `@Shadow` field | **Known limitation (dead source)** | Target fields do not match 1.20.4 mappings; class is unregistered |

No warning was silenced by weakening `injectors.defaultRequire`, deleting diagnostics or
registering a broken mixin. The classes were not deleted because they are pre-existing user
source and deleting them is outside the release-hardening scope.

## 5. Residual risk

- If a future change registers any of these classes without fixing targets, startup will fail.
  The config is the guardrail: only `SpawnHelperMixin` is listed.
- Features that were intended to depend on the dead mixins are not active. No Phase 9 release
  claim depends on piglin/villager/cat/enderman mixin behavior.
- `SpawnHelperMixin` application itself was not independently observed with verbose mixin
  auditing; the evidence is successful registration plus absence of runtime mixin errors.

## 6. Gate

| Gate | Verdict |
|---|---|
| Every warning classified | PASS |
| Runtime compatibility verified for applied mixins | PASS (no errors; only SpawnHelperMixin registered) |
| All warnings eliminated | NO — documented known limitation |
| Broken mixin silently ignored | NO |

## 7. Measured evidence vs interpretation

**Measured:** the warning text/classes, the mixin config contents, startup log lines, absence of
mixin exceptions.

**Interpretation:** that the warnings are harmless for this release because the classes are
unregistered. That is an evidence-based disposition, not a claim that the dead source is correct.
