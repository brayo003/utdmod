# Bundled Mod Ecosystem Audit

## Evidence boundary

`assets/` contains JARs and extracted artifacts. These establish local artifact presence only. The repository inspection did not identify an authoritative SKLauncher instance path or active `mods/` profile manifest; therefore loaded status is **UNVERIFIED**. No mods were installed, removed, or configured.

| Artifact / metadata ID | Local version | Role from local evidence | UTD source integration | Recommendation |
|---|---|---|---|---|
| Fabric API (`fabric-api`) | JAR `0.97.3+1.20.4`; build config declares `0.92.1+1.20.4` | Required platform event/API library; versions disagree between asset and build metadata | UTD imports Fabric APIs throughout | RETAIN required dependency; resolve actual runtime artifact before campaign |
| Architectury (`architectury`) | `11.1.17` | Cross-platform infrastructure | No direct UTD references observed | DEFER unless a selected dependency requires it |
| MobAwareness (`mobawareness`) | JAR naming indicates `1.0.0`, MC 1.20.4 | Candidate mob awareness system | No direct UTD source integration found | DEFER pending API and loaded-profile verification |
| Nox (`nox`) | `2.7.1+1.20.4` | Candidate mob behaviour/AI; includes nested Polymer and protection API JARs | No direct UTD source integration found | DEFER pending API, dependencies, overlap and performance review |
| Mob AI Tweaks (`mob-ai-tweaks`) | `1.6.4` | Candidate AI tuning | No direct UTD source integration found | DEFER; assess hooks and compatibility before selecting |
| Scriptor (`scriptor`) | `1.2.1-1.20.4` | Magic gameplay mod; local data includes spell/tome definitions | No UTD source integration found | PROVISIONAL INTEGRATE candidate, subject to API/event verification |
| The Spell Library (`the-spell-library`) | `1.0.8` | Spell classes, registry, ticking manager and ritual classes in extracted artifact | No UTD source integration found | DEFER choice; determine whether Scriptor depends on it before declaring one primary system |
| JustQuests (`justquests`) | `0.5.3` | Quest system; nested Fabric Permissions API | No UTD source integration found | DEFER; optional event adapter only if quest signals have clear demonstration value |
| Baritone | project references external API path; test_server has standalone JAR | Player control/tooling for research interventions | Direct adapters under `research/player/baritone`; optional runtime detection | RETAIN only as player-control instrument; not ecological simulator |

## Candidate integration

Native Fabric event APIs already provide the preferred route for block break, entity, sleep, movement and tick inputs. Third-party adapters should use UTD’s validated event sink rather than mutate substrate fields directly. Magic/AI candidates need verified event/API surfaces and a loaded-profile record before ranking one as primary. Source/API availability, licence, maintenance, and compatibility beyond local metadata were not established; no external web research was part of this repository-bounded audit.
