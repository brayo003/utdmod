# Provisioning and Integrity Report
## Phase 2.2 Gate F

---

## Artifact hashes — final verified values

| Artifact | SHA-256 | Size |
|---|---|---|
| nox-2.7.1+1.20.4.jar | `3087d43dfa89cf5f14e76f850d4eaaa4ac4c584eeb9b86663ea1a3e43bbe4eb9` | 750,303 |
| mob-ai-tweaks-1.6.4-1.20.4.jar | `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` | 363,773 |
| fabric-api-0.97.3+1.20.4.jar | `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1` | 2,187,523 |
| utdmod-1.4.0-road-ecology-mobtest.jar (test build) | `8c3102a8a7fc05f0de66f9a9684981b4e9da7772fe0f7fcfc11db40843d6abfb` | 2,691,390 |
| utdmod-1.4.0-road-ecology.jar (release, original) | `110283ff…` (prefix from Phase 2.1) | — |

MAT SHA-256 matches Phase 2.1 record exactly: **PASS**

---

## Test instance state (L0-ready)

| Item | Status |
|---|---|
| Minecraft 1.20.4 | PASS |
| Fabric Loader 0.18.1 | PASS |
| Fabric API 0.97.3+1.20.4 installed | PASS |
| UTD test JAR installed | PASS (utdmod-1.4.0-road-ecology-mobtest.jar) |
| mob_conditioning_enabled in test JAR | true ✅ |
| modal_enabled in test JAR | false ✅ |
| MobConditioningDiagnostics.class in test JAR | PRESENT ✅ |
| MobAwareness | ABSENT ✅ |
| Baritone | ABSENT ✅ |
| Nox installed | ABSENT ✅ |
| MAT installed (L0) | ABSENT ✅ (staged only; not in mods/) |
| Duplicate UTD versions | ABSENT ✅ |

## For L1 — before run

Move `staged_enhancement/mob-ai-tweaks-1.6.4-1.20.4.jar` → `mods/`.
Deploy `configs/L1_mat_restricted.txt` as `config/mob-ai-tweaks/general_config.txt`.
Verify SHA-256 of installed MAT JAR matches `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3`.

## Original instance integrity

`/home/lenovo/.minecraft/instances/utd/` — not modified during Phase 2.2.
Release artifact `utdmod-1.4.0-road-ecology.jar` present and unmodified.
No Phase 2.2 files copied into the original instance.

**Result: PASS — original instance preserved byte-for-byte.**

---

## No Minecraft launched

Phase 2.2 performs provisioning only.
Minecraft was not launched. No server was started. No gameplay experiments were executed.
Test environment readiness is PROVISIONING-level only, not RUNTIME-verified.
