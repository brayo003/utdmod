# Phase 9 — Documentation and Release Review

**Status:** CONDITIONAL — the artifact and metadata are internally consistent, but the
documentation set is not release-clean and the remaining-gaps register is non-empty.
**Artifact:** `build/libs/utdmod-1.3.jar` (2,599,147 bytes), SHA-256
`afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`
**Review date:** 2026-11-16

Values marked **[measured]** were read from the artifact or repository in this review; the rest
are marked **[interpretation]**.

---

## 1. Artifact and metadata

| Check | Result | Evidence |
|---|---|---|
| Version appears once in build config | PASS — `mod_version=1.3`, `version = '1.3'` | `gradle.properties`, `build.gradle` |
| Version expanded into `fabric.mod.json` | PASS — emitted JAR contains `"version": "1.3"` | `unzip -p … fabric.mod.json` |
| Mod id / entrypoints | PASS — `utdmod`, `main` + `client` | emitted `fabric.mod.json` |
| Minecraft dependency | PASS — exact `1.20.4` | emitted `fabric.mod.json` |
| Loader dependency | PASS — floor `>=0.15.10`; both live runs used Loader 0.18.1 | emitted manifest; server/client logs |
| Fabric API dependency | PASS — declared `fabric-api: *`; runtime used 0.92.1+1.20.4 | build config, client log |
| Java target | Java 17 | `gradle.properties` / build |
| License | MIT, present at repository root | `LICENSE` |
| Sources artifact | present (`utdmod-1.3-sources.jar`, 2,280,556 bytes) | `build/libs/` |
| Provenance manifest | embedded at build time (git state + source fingerprint) | build script; runtime session provenance |

**[interpretation]** The artifact is self-consistent: one version string, a declared
compatibility floor that matches the tested loader, and no undeclared hard dependency beyond
Fabric API.

### Tested runtime matrix

| Runtime | Version | Result |
|---|---|---|
| Dedicated server | Fabric Loader 0.18.1, MC 1.20.4, Java 17, Fabric API 0.92.1 | PASS (live sessions, 35.5-min soak) |
| Graphical client | Fabric Loader 0.18.1, MC 1.20.4, Java 25 runtime, Fabric API 0.92.1, Baritone 1.10.7, 58 mods | PASS with two client resource defects |
| Vanilla comparison server | MC 1.20.4 vanilla, Java 17 | PASS (see `PHASE9_VANILLA_COMPARISON_AND_SOAK.md`) |

The client JVM was the launcher's Java 25 runtime, not the Java 17 build target. The game and
mod loaded and ran, but Java 17 client parity is not separately claimed in this phase.

## 2. Documentation review

The repository has a large documentation set (`README.md`, `START_HERE.md`, `docs/INDEX.md`,
`docs/architecture_audit/`, phase reports, and lab references). The review checked whether a new
operator or reviewer can install, run, and judge the build from the documentation alone.

| Documentation area | Verdict | Finding |
|---|---|---|
| README overview and model description | PASS | Clear statement of the substrate model and implemented systems |
| README build instructions | PASS | `./gradlew build`, Java 17, output path stated |
| README install / server deployment | **FAIL** | No explicit "drop the JAR in `mods/`, install Fabric Loader + Fabric API, start server" procedure |
| Command reference | **FAIL** | `utdserver walk`, `regions`, `chunkinfo` and the client HUD are not documented in README |
| Public API / integration guide | **FAIL** | `UTDEnvironmentApi` and the companion adapter example are only in the Phase 9 report, not in `docs/` |
| `docs/INDEX.md` freshness | **FAIL** | Banner says "Refreshed 2026-11-12", three days before the Phase 9 changes; movement ledger, regional persistence, exploration and the API are unindexed |
| `START_HERE.md` | **FAIL** | Still says "DEBUG BUILD COMPLETE" and describes a 25× mining boost and lowered thresholds; this is historical and actively misleading as a front-page file |
| Changelog / release notes | **FAIL** | No `CHANGELOG.md`; the 1.3 changes are only recoverable from phase reports |
| Known-issues register | CONDITIONAL | The README defers known issues to individual reports, so there is no single release-facing list |
| License | PASS | MIT |
| Phase 9 report set | PASS | Exactly 23 reports plus `SUMMARY.json` under `simulation_lab/reference/phase9_release_hardening/` |

### Specific misleading statements

- `START_HERE.md` describes a debug build with "Mining injection × 25" and "thresholds lowered".
  Those were diagnostic overrides, not the release configuration. Leaving the file at the
  repository root without an archive banner is a release hazard.
- `README.md` ends its status section with "several live (in-game) validations remain
  outstanding". That remains true but is not actionable: it does not say which validations, and
  it does not point to `PHASE9_REMAINING_GAPS.md`.
- The README describes the research harness but not the three new operational commands added in
  Phase 9, so an operator cannot discover them.

**[interpretation]** These are documentation defects, not code defects. They are fixable without
changing the artifact: add an install section, a command/API page, a changelog, and an archive
banner on `START_HERE.md`; refresh `docs/INDEX.md`; and link the remaining-gaps register from
the README status section.

## 3. Release notes (draft, for the 1.3 artifact)

**UTD Mod 1.3 — Minecraft 1.20.4 / Fabric**

- Movement: repeated traversal now accumulates a persisted exposure ledger independent of the
  instantaneous field. A chunk becomes path-eligible at 31.0 exposure; one full chunk pass is
  15.918, two passes 31.765.
- Regional persistence: formed regions and their identity, age, maturity and counters are stored
  in `world/data/utd_region_state.dat` and survive stop/restart.
- Forestry telemetry: a four-log tree is one `mature_tree` plus three `felled_log` events; the
  tree counter advances once.
- Events: first-entry exploration, confirmed fire start, and bounded intentional-placement
  counters.
- Public read API: `UTDEnvironmentApi` plus an example companion crop-growth adapter.
- Commands: `utdserver walk`, `utdserver regions`, `utdserver chunkinfo`.
- Performance: bounded per-tick integration cost; 35.5-minute soak at 19.943 effective TPS
  overall (20.000 during the idle baseline phase).

**Known non-blocking defects:** invalid `sounds.json` (all custom UTD sounds rejected); missing
`tension_stabilizer` item model; HUD is dense and jargon-heavy. See
`PHASE9_REMAINING_GAPS.md`.

## 4. Repository hygiene

- The working tree is dirty with the Phase 9 implementation and is intentionally uncommitted.
  Phase 9 staged nothing, committed nothing, pushed nothing and rewrote no history. Ten
  documentation rename/delete entries were already staged in the initial tree and were left
  untouched.
- Historical Phase 1–8 reports were not modified. Reconciliation is recorded in
  `PHASE9_PHASE8_EVIDENCE_RECONCILIATION.md`.
- The validated server and client both used the same JAR hash as `build/libs/utdmod-1.3.jar`.

## 5. Gate

| Gate | Verdict |
|---|---|
| Version, id, entrypoints and dependencies consistent | PASS |
| Emitted JAR hash matches the deployed server/client JAR | PASS |
| MIT license present | PASS |
| Build/install instructions sufficient for a new operator | **FAIL** |
| Command and API documentation present in `docs/` | **FAIL** |
| Documentation index current as of Phase 9 | **FAIL** |
| Changelog / release notes in repository | **FAIL** |
| Exactly 23 Phase 9 reports plus `SUMMARY.json` | PASS |
| Release documentation clean enough for unconditional release | **FAIL — conditional release** |

## 6. Evidence

- `build/libs/utdmod-1.3.jar`, `build/libs/utdmod-1.3-sources.jar`
- `gradle.properties`, `build.gradle`, `src/main/resources/fabric.mod.json`
- `README.md`, `START_HERE.md`, `docs/INDEX.md`, `LICENSE`
- `evidence/reports_meta/jar_sha256.txt`
- `evidence/logs/client_ui_session_recovered.log` (client resource warnings)
