# Fabric server setup

The verified dedicated-server method in root `gameplay_protocol.md` §10.1 was used with Java 17, Fabric Loader 0.18.1, Minecraft 1.20.4, Fabric API 0.97.3+1.20.4, and RCON on localhost ports 25585/25595. Server files and worlds are isolated under `/tmp/utd-marl-phase6e-server`. The test artifact SHA-256 for the latest run is recorded in `results/final_artifact_inventory.sha256` and the server loaded the UTD mod.

No client was launched. No normal instance or existing experimental world was accessed. Several disposable boots succeeded. The latest headless preflight reached spawn and failed on receiver entity discovery at assignment; Phase 6E-B is therefore partial, not passed.

Implemented/compiled/unit-tested: isolated launcher and config overlay. Fabric-server-tested: startup, entity constructors and spawn calls, bounded earlier Task D smoke, restart abort, and skeleton HOLD. Not tested: reliable fresh-world full lifecycle, renderer, complete 80-trial cohort, client workflow, screenshots, player setup or live controls.

## Evidence classification

- **Implemented:** Phase 6D production Task D path, condition hooks, telemetry/restart handling, disposable harness, and skeleton audit hooks. The spawn short-circuit fix and detailed entity lookup diagnostic are present.
- **Compiled:** yes; latest Java build completed successfully.
- **Unit-tested:** yes; latest `./gradlew build` passed (full test task; exact suite counts are in the build summary).
- **Headless-integrated:** attempted on the production path, but the fresh-world trial stopped at receiver discovery/assignment.
- **Fabric-server-tested:** yes for server boot, entity construction/spawn calls, earlier bounded Task D smoke, controlled restart abort, and skeleton compatibility HOLD; not for the full current fresh-world pathway.
- **Causally validated:** no. No complete seed-condition matrix or estimate exists.
- **Not tested:** complete fresh-world episode, 80-trial cohort, and any client-only protocol step.
