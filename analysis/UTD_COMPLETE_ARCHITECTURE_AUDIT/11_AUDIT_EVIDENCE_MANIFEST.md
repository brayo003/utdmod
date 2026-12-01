# 11 — Audit evidence manifest and method

## Initial state

- Repository: `/home/lenovo/Git/new_world`
- Branch: `main`
- HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`
- Existing stash count: 2
- `git status --short --untracked-files=all` returned 8,870 lines at baseline (includes pre-existing large untracked directories/files); saved outside the repository during this audit at `/tmp/utd-audit-initial-status.txt`.
- Output directory was absent at start. This audit created `analysis/UTD_COMPLETE_ARCHITECTURE_AUDIT/` only.
- Source tree: 289 production Java files; `src/test`: 167 files; `/assets`: 1,844 files, including exploded archives.

## Environment and build metadata inspected

- Minecraft 1.20.4; Yarn 1.20.4+build.2; Fabric Loader 0.15.10; Fabric API 0.92.1+1.20.4; Java toolchain 17; Loom 1.4.6.
- `gradle/wrapper/gradle-wrapper.properties` declares Gradle 8.6. No tests/build were run. The earlier attempt to query Gradle 7.6 failed while loading native-platform library; it did not modify source. The repository's configured wrapper is the authoritative project build config, not a claim about the owner’s standalone installation.
- Source references inspected: `UTDMod`, `TensionServerTick`, `FieldDerivative`, `SubstrateState`, `ChunkTensionData`, `RegionManager`, `RegionPersistentState`, `EndogenousCoupling`, `RegionEcologyManager` (selected sections), `SpatialEcologyTransport`, `TensionSpawnEcology`, `InterpretationService`, `ChunkInterpretation`, `FieldActuator`, actuator registry, `MobBehaviorActuator`, `EcologicalVegetationActuator`, `WeatherActuator`, build files and Fabric metadata.
- Every source file is listed with current content SHA-256 and status in `01_REPOSITORY_AND_SOURCE_INVENTORY.md`. 44 core files have section-level semantic inspection; the other 245 are metadata-only. This is a material scope limitation and forces a PARTIALLY COMPLETE verdict.

## Search/inspection method

- Enumerated `src/main/java/**/*.java`, `src/main/resources`, tests, `/assets`, `run/mods`, `test_server/mods`, AWE evidence directories and live-campaign directory.
- Read project build and Fabric metadata. Searched callers/registrations/loaded-chunk checks, integration, interpretation, actuators, persistence and AWE references with `rg`.
- Inspected top-level JAR `fabric.mod.json` entries and archive entry counts using Python `zipfile`; recorded nested JARs, dependencies, entrypoints, mixins, access wideners and class packages. Exploded directories were treated as archive copies.
- Consulted project pages/source links for MobAwareness, Mob AI Tweaks, Nox and Scriptor. External pages corroborate broad descriptions only; local metadata is used for declared versions and dependency claims.
- Did not inspect all 1,844 `/assets` files semantically, nor decompile every mod class. Eight top-level JARs are individually metadata-inventoried; public API guarantees remain unverified where not exposed.
- AWE stage documentation read from `demo/slim/uul:882-1097`; existing analysis directories and AWE-7 summary/CSV files enumerated. No test, validation harness, performance campaign, Minecraft client/server, or world was launched.

## Existing AWE evidence observed

All evidence below is pre-existing and was not modified. AWE-7 `SUMMARY.txt` reports 38 checks (37 PASS, 0 FAIL, 1 NOT EXERCISED), integrated headless chain PASS, live Minecraft NOT EXERCISED, AWE-8 NOT IMPLEMENTED. Its numerical CSV records digest `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f`. Those are historical evidence claims, not re-executed in this audit. Stage folders AWE-1, 2, 2.5, 3, 4, 5, 6 and 7 contain reports/CSV/checksum files; source stage-by-stage review remains partial.

## Output hashes

This table is populated by the final audit-generation pass. Hashes cover the twelve deliverables in this directory except this manifest itself, to avoid self-reference.

## Preservation check and unexplained asset disappearance

At initial inventory, `assets/the-spell-library-1.0.8/` was present as an exploded JAR copy and its files appeared as pre-existing untracked entries. During final comparison, that directory was absent: **109** baseline status entries under that directory are now missing. The JAR `assets/the-spell-library-1.0.8.jar` remains. No removal, cleanup, restore, or move command was run by this audit; the cause and timing of the directory disappearance cannot be established from the available evidence. The audit did not recreate or restore it. This is an unexplained repository-state change and prevents claiming full preservation. New Git status entries outside the audit output directory: **0**. Branch and HEAD remain unchanged.

## Output hashes (SHA-256)

- `01_REPOSITORY_AND_SOURCE_INVENTORY.md` — `58841b0fffee49530530dca5dcff2226a357a64f2eeb0a99dcd666cfa7a88d8d`
- `02_UTD_SUBSYSTEM_ARCHITECTURE.md` — `592cb5cc5e00ec20885429f423c79f9cd86b8595e9033d5bd86ee042587440a4`
- `03_PRODUCTION_EXECUTION_FLOW.md` — `94952e4d1dd1b4dec28018af38a6ba37b77d4de7574a220b41a71947819b9aa7`
- `04_UTD_CAPABILITY_INVENTORY.md` — `1002155f13366e9f823ec11abe023bf7f5e401732bdbd3229d1febf41ba23b8b`
- `05_CAPABILITY_OWNERSHIP_MATRIX.csv` — `4ccc8a33d8970596e6d4e1dc05bfc5ad8bcfd3ca925d8e32c01654f0afc226c2`
- `06_ASSETS_MOD_INVENTORY.md` — `2c649ae2a5327420b0fc83138212655076f3c90b25e94838cc19fceb2d418c98`
- `07_MOD_SELECTION_AND_COMPARISON.md` — `9d8560bd92e7d64891fff9e4a69774a5425afbec8e3154169aa6572f92e2a2d2`
- `08_UTD_MOD_INTEGRATION_ARCHITECTURE.md` — `f2f29e6c16e7d63f6a380219dfd150617e7b88b8d995dfaa9d5b919bdd4d4195`
- `09_ARCHITECTURAL_QUALITY_AND_GAP_REPORT.md` — `ac5bcee39ad8eb6bd50c7010750a7d7e4d03baaeeb2bbee509893a8c800190ae`
- `10_IMPLEMENTATION_AND_INTEGRATION_ROADMAP.md` — `7fa418383dde2d0fdb070f30c727fda761b2a432e5f2522bd6fd0f6e29ba02fc`
- `12_FINAL_ARCHITECTURE_AUDIT_VERDICT.md` — `401851ff2f95b56d042e444800a3d6c4c3fd97ec9c2e2a2ceb60e8718c9323e3`
- `13_MULTIVECTOR_AND_API_TRACE.md` — `b44e67173baa35a1085574a2cd172a511f5f85bab79cb4ee3accc9480c755384`
- `14_CLIENT_VISUALIZATION_TRACE.md` — `9d90a3dea3bdcd1974d94223b2b00c804424a7f89be0f38dfe9c35ab786a86e9`
