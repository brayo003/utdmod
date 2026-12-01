# UTD Mod Capability Gaps and Roadmap

This is a mod engineering roadmap, not a theory program. No implementation is authorized by this audit.

| Priority | Classification | Gap / evidence | Recommended work | Acceptance evidence |
|---|---|---|---|---|
| 1 | Missing production evidence | AWE-7 headless harness does not prove live server event order, actual placement or TPS; AWE-8 remains not implemented in programme status | After architecture decisions, execute authorized AWE-8, then separate live campaign | Reproducible headless metrics plus live campaign records; keep verdicts distinct |
| 2 | Existing capability exposure | `UTDEnvironmentApi` is versioned and read-only but no companion consumer found | Document stable API contract and build a test companion adapter through event sink | API compatibility, unloaded-chunk no-load, thread and validation tests |
| 3 | Missing production connection | Bundled magic/AI/quest artifacts have no detected UTD source adapters | Inventory actual loaded profile and inspect mod APIs before selecting integrations | Exact metadata/dependency record; one tested adapter per chosen channel |
| 4 | Existing capability exposure | Eight actuator implementations register; live mutation outcome not established uniformly | Track evaluation vs plan vs accepted mutation vs confirmed mutation per actuator | Runtime telemetry and controlled effect tests |
| 5 | Critical operational clarity | Fabric API asset reports 0.97.3 while `gradle.properties` says 0.92.1; built artifact/runtime version unknown | Reconcile artifact provenance before campaign (without changing versions absent authorization) | Build provenance and loader report agree |
| 6 | Optional demonstration enhancement | JustQuests has no observed integration | Only add event adapter if it improves controlled UTD experiments | Quest event → validated UTD event → attributable downstream response |

## Not recommended now

- Do not add arbitrary modality dimensions or mod-specific substrate fields as part of this mod audit.
- Do not select an AI/magic mod from names alone; metadata is insufficient API evidence.
- Do not add more actuators before measuring and validating current actuator outcome stages.
- Do not use research agents or Baritone to manufacture autonomous ecological outcomes.

## Decisions still open

1. Which exact launcher profile is the target runtime and which JARs does it load?
2. Is the Spell Library a required Scriptor dependency for the intended profile, or a separate gameplay mod?
3. Which AI candidate exposes supported events/API and has acceptable runtime overhead?
4. Is the public API intended for third-party mod authors, or currently internal/experimental?
