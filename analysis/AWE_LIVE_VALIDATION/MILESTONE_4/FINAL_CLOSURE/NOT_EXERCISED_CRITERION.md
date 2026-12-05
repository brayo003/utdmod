# NOT_EXERCISED Criterion

**Date**: 2026-12-05

---

## Criterion identifier

`6_actuator_evaluation / block_placement`

## What it validates

That the production ecological vegetation actuator successfully places vegetation blocks in the game world when the decision pathway reaches a positive plan. This would confirm the full chain: substrate state → semantic interpretation → eligibility gate → plan formation → world mutation.

## Why it was not exercised

Block placement requires `net.minecraft.block.Blocks` to be initialized — this is a static registry bootstrapped by the Minecraft game engine on startup. In a headless JVM (Gradle test runner or `JavaExec` task without the Fabric runtime), this registry is never populated. Any attempt to call `world.setBlockState(pos, Blocks.OAK_SAPLING.getDefaultState())` or equivalent will throw `NoClassDefFoundError` or `IllegalAccessError`.

This limitation exists in the historical baseline and has not changed. The check was always marked NOT_EXERCISED, not FAIL.

## Whether it is headless-specific or a genuine engineering gap

**Headless-specific limitation.** The production code path is correctly implemented — `EcologicalVegetationActuator.place()` exists, calls `world.setBlockState`, and is reachable from a positive plan. The gap is purely environmental: the headless harness cannot provide a functional Minecraft block registry.

## Effect on numerical digest validity

**None.** The numerical digest covers substrate state evolution (A, M, D, B, S trajectories) and semantic interpretation. It does not cover block placement events — those are side effects on world state, not part of the substrate dynamics being verified. A passing digest confirms correct substrate evolution regardless of whether block placements occurred.

## Future validation required

Block placement must be verified in a live Minecraft session. The live campaign protocol (`UTD — COMPREHENSIVE LIVE MINECRAFT VALIDATION CAMPAIGN v2`, stage S3-B and actuator verification sections) covers this. Specifically: observe that vegetation blocks appear in regions with sufficient deepHistory and calm activation after the corrected harness is deployed.

This validation is **explicitly reserved for the live campaign** and does not block M4 engineering closure.

## Verdict

NOT_EXERCISED is correctly classified. It represents a runtime boundary, not a defect or missing implementation. Its continued presence in the AWE-7 results does not invalidate the candidate digest or any other passing check.
