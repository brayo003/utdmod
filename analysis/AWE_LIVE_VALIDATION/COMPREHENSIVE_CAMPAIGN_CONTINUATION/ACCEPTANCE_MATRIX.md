# ACCEPTANCE_MATRIX — COMPREHENSIVE_CAMPAIGN_CONTINUATION (checkpoint)

Authoritative completion ledger for the project is the campaign's
`CRITERION_INVENTORY.csv` (30/53 criteria classified `RUNTIME_REQUIRED`).
This file is the **checkpoint view** of the current continuation batch only and
does not replace historical evidence.

Status values: `PASS` · `FAIL` · `PARTIAL PASS` · `BLOCKED` · `NOT EXERCISED`

## Stage 1 — Initialization and baseline
| Exp | Status | Note |
|---|---|---|
| S1-A | PASS (prior) | Startup / mod initialization — reuse prior evidence |
| S1-B | PASS (prior) | Optional dependency isolation |
| S1-C | PASS (prior) | Public state provider / Jade |
| S1-D | PASS (prior) | Baseline performance |

## Stage 2 — Substrate and autonomous development
| Exp | Status | Note |
|---|---|---|
| S2-A | PASS (prior) | Deterministic initialization |
| S2-B | PASS (prior) | Loaded autonomous development |
| S2-C | PASS (prior) | Endogenous coupling |
| S2-D | PASS (prior, G-13 open) | Spatial differentiation; rectangular-edge owner decision outstanding |
| S2-E | PASS (prior) | Controlled perturbation and recovery |

## Stage 3 — Ecology and actuators
| Exp | Status | Note |
|---|---|---|
| S3-A | PASS (last completed live stage) | Vegetation establishment |
| S3-B | **FAIL (preserved) / rerun4 partial** | Full recovery gate OUTSTANDING; uniform-degradation fix confirmed live; first-ground tick 2,168 vs 2,000 bound; control not independent; ancient not observed |
| S3-C | **FAIL** | mining vs forestry — both arms FAILED to produce the required surface. Forestry arm (`utd-18`, oak_log×24 @ 188,186): 8/24 cuts, registered `localDisturbance=5.773` but chunk stayed `HEALTHY`→no treatment. Mining arm (`utd-19`, stone×16 @ 189,186): 0 blocks mined (buried stone unreachable, timed out). Census: both chunks 238 `grass_block`, **0 gravel, 0 coarse_dirt** → not distinguishable. Reproduces the S3-B stage-advance blocker at EARLY_DISTURBANCE (class F) + reachability (class D). See `EXPERIMENTS/S3-C_mining_vs_forestry.md` |
| S3-D | **PASS** | terrain wear / path formation — 10 movement passes (`utd-8…17`); DIRT + DIRT_PATH placed following the walked route (7 dirt_path / 4 dirt at chunk 187,187); control route clean; ledger + surface persist after reload. See `EXPERIMENTS/S3-D_terrain_wear.md`. Two findings: threshold-granularity mismatch (chunk 31.0 eligibility ≠ per-cell 20/40 wear) and agent ends passes at Y=0 |
| S3-E | **PASS (live)** | resource regeneration: 133 ore deposits placed live while idle |
| S3-F | **INCONCLUSIVE** | weather coupling — regional/chunk `ecologicalStress=0` throughout (<< `RAIN_STRESS_START=0.38`); `StormChunks=0`; 0 `weather_regional`/`START_RAIN` events in any log. No rain/thunder transition exercised; the disturbance→stress path did not register at the scale used. Observability gap: weather predicates absent. See `EXPERIMENTS/S3-F_weather_coupling.md` |
| S3-G | **FAIL** (safety PASS) | combined actuator interference — 5000-tick zone in chunk (189,186) with two 3×3 wool test structures + 200 synthetic mines. **Structure intact (18/18, 0 mutations) and no exceptions (safety PASS)**, but `causal_mutation` telemetry shows **40 positions toggled** between `GROUND_RESTORATION` (dirt→grass) and `ROAD_WEAR` (grass→dirt) — up to 9 flips at (3070,66,2994) → the "no toggling" criterion FAILS. 4/8 registered actuators fired (resource_regen, grass_wear, ecological_veg, settlement). New anomaly **A12**, class F (design/semantic). See `EXPERIMENTS/S3-G_actuator_interference.md` |
| S3-H | **PARTIAL (mob_behavior)** | individual actuator coverage — `mob_behavior`: registration+dispatch **PASS** (1,098,505 live invocations, all `NO_CHANGE`); disabled default **PASS** (no UTD modifiers on summoned cow/zombie/skeleton); enabled conditioning output **BLOCKED** (class G — `mob_conditioning_enabled=false` in the deployed JAR, no live toggle, flip needs rebuild outside authorization). See `EXPERIMENTS/S3-H_mob_behavior.md` |
| S3-I | **PASS (village)** | individual actuator coverage — `village`: registration+dispatch **PASS** (1,142,725 live invocations, all `NO_TARGET` with no villagers); trigger **PASS** (2 villagers in chunk (189,186) → **957 `SUCCESS`**); intended output **PASS** (breeding-age `Age` `6000 → 5797 → 0` observed live; ecological-stress brake SUCCESS at Age=0). COLLAPSE/TRADE/MIGRATION/SETTLEMENT/PROSPERITY branches NOT EXERCISED (thresholds unreachable in a HEALTHY region — scope caveat). See `EXPERIMENTS/S3-I_village.md` |
| S3-J | **PARTIAL PASS (particle_visual)** | individual actuator coverage — `particle_visual`: registration+dispatch **PASS** (1,261,105 live invocations, **100 % `SUCCESS`**, 0 `THRESHOLD_NOT_MET`); trigger **PASS** (chunk (189,186) semantics → 3/5 branches qualify: SMOKE 0.656>0.55, HAPPY 0.530>0.50, COMPOSTER 0.779>0.55); server-side spawn action **PASS** (SUCCESS ⇒ `spawnParticles` invoked); rendered visual **NOT VERIFIED** (class E) and negative control **NOT AVAILABLE** (COMPOSTER fires on 100 % of chunks — semantic degeneracy, class F, reported). CLOUD (1/328,848) / ASH (0) NOT EXERCISED. See `EXPERIMENTS/S3-J_particle_visual.md` |
| S3-K | **BLOCKED / INCONCLUSIVE (weather)** | individual actuator coverage — `weather`: registration **PASS** (8/8). Per-chunk path hard-skipped — `FieldActuatorRegistry.actuateAll` `continue`s `"weather"`; `WeatherActuator.actuate()` is a deliberate `NO_CHANGE` no-op → **0 live invocations** (record A14), so per-chunk coverage is **BLOCKED by design as shipped**. World-level authority `RegionalWeatherCoordinator.applyWorldWeather` **runs live** (`TensionServerTick` L454/L481) and, from live `interpretation_snapshot` telemetry (420,888 snapshots: meanStress **0.594**, stability **max 0.665 < 0.72**), `decide()` resolves to **`RAIN` on ~every tick**; but the world is **already raining** (`level.dat raining=1`) so `applyDecision` emits **0** `weather_regional`/`START_RAIN`/`STOP_RAIN` records → the effect is **not isolable** (class E). Weather has no command query surface (predicates inert). See `EXPERIMENTS/S3-K_weather.md` |
| S3-L | NOT EXERCISED | ancient ecological treatment (reachable only via the A9 succession path) |

## Stage 4 — Persistence, dormancy and lifecycle (THIS BATCH)
| Exp | Status | Note |
|---|---|---|
| S4-A | **PARTIAL PASS** | dormant evolution observed (unloaded region evolves + actuates); unload-event/3-durations/control not done |
| S4-B | **PARTIAL PASS** | mechanism proven for the single DORMANT region; 4-region matrix (GROWING/STRAINED/ANCIENT) not present |
| S4-C | **PASS** | save/reload restored evolved state; not re-initialized |
| S4-D | **INCONCLUSIVE** | restart under load coherent, but no epoch telemetry to confirm pending-work capture |
| S4-E | NOT EXERCISED | region identity through split/merge |
| S4-F | **PARTIAL PASS** | scheduler + `[RESEARCH_OBSERVER]` interpretation observed; no explicit epoch/backlog/abort telemetry |
| S4-G | **PARTIAL/INCONCLUSIVE** | no force-load; UTD commands not dimension-scoped; no 2nd-dimension region to test |

## Stage 5 — Companion integrations and public API
| Exp | Status | Note |
|---|---|---|
| S5-A | **PASS** | JustQuests: all four `utdmod:*` objective types evaluated positive **and** negative; completion → `justquests:command` → `utdquest actuate 0.30` → bounded substrate ΔA `0.000000→0.003033`; duplicate completion did not re-fire. See `EXPERIMENTS/S5-A_justquests.md` |
| S5-B | **PASS** | Scriptor: 4 words registered (`infuse_region`, `tension_response`, `regional`, `region_target`); all executed live (infuse `A→0.040524`; tension_response scales ~6× with tension; `regional` fizzles on a no-region chunk; `region_target` no-op without a region). CHUNK_UNLOADED/UNREGISTERED_SOURCE source-verified only. See `EXPERIMENTS/S5-B_scriptor.md` |
| S5-C | **PASS** (L1: on-screen pixels not captured) | Jade: full field→DTO→codec→model trace matched to independent `utdserver chunkinfo/coupling/regions` ground truth on a GROWING (11) and a DORMANT (12) region; absent state labelled (`unavailable`/`chunk not loaded`/`uninitialized`/`none`), never a fabricated zero. See `EXPERIMENTS/S5-C_jade.md` |
| S5-D | **PASS** (reduced subset: C1/C5/C6/C7/C8; C2/C3/C4 NOT EXERCISED) | optional-dependency matrix — UTD boots and its ecology tick runs with any/all companions removed (`Loading` 43/47/46/47 vs baseline 48); no crash in any config; the held-out companion's integration line is absent (gated, not eagerly referenced); C6 provides **live** "server starts cleanly without Jade". See `EXPERIMENTS/S5-D_optional_dependency.md` |
| S5-E | **BLOCKED** | mob conditioning attribute mapping — blocked on A13 (`mob_conditioning_enabled=false`, no live toggle) |
| S5-F | **BLOCKED** | mob conditioning causal chain — blocked on A13 |
| S5-G | **BLOCKED** | event-system live delivery — all 4 event types are wired (`SUCCESSION_CHANGED` `RegionEcologyManager:1049`, `SUBSTRATE_DISTURBED` `SubstrateEventSink:93`, `ACTUATOR_EXECUTED` `FieldActuatorRegistry:58`, `REGION_*` `RegionManager:672`), but a live subscriber requires a diagnostic-listener build (= source change + redeploy, separate approval). Mechanism unit-covered (`UTDEventProviderTest`, `RegionLifecycleEventTest`) |
| S5-H | **PASS** | SubstrateSourceRegistry/gate: 5-tick per-source/per-chunk rate limit enforced LIVE (accept → `RATE_LIMITED` with server-log WARN → accept after window); `UNREGISTERED_SOURCE` branch source+unit verified. See `EXPERIMENTS/S5-H_registry.md` |

## Stage 6 — Long-duration and combined operation
| Exp | Status | Note |
|---|---|---|
| S6-A…S6-D | NOT EXERCISED | S6-B blocked pending OD-01 (MSPT threshold unset) |

## Overall
**Campaign NOT complete.** Bounded batches executed to date: (1) Stage-4 persistence
(S4-B partial / S4-C **PASS**); (2) server-observable sweep (S4-A/F/G, S3-E **PASS live**);
(3) first client+Baritone session; (3b) fresh-site continuation (S4-A walk-away **PASS**);
(3c) S3-D **PASS**; (3d) S3-C **FAIL**; (3e) S3-F **INCONCLUSIVE**; (3f) S3-G **FAIL**
(safety PASS, no-toggling FAIL — anomaly A12); (3g) **S3-H `mob_behavior` PARTIAL**
(dispatch + safe-default PASS; enabled conditioning output BLOCKED on a config gate);
(3h) **S3-I `village` PASS** (trigger + live breeding-age output observed); (3i)
**S3-J `particle_visual` PARTIAL PASS** (dispatch + trigger-proven + server-side spawn PASS;
rendered visual & negative control unobservable); (3j) **S3-K `weather` BLOCKED / INCONCLUSIVE**
(registered PASS; per-chunk path hard-skipped → 0 invocations, A14; world-level authority runs live
and decides RAIN ~every tick but the world is already raining → 0 transitions, effect not isolable);
(4) Stage-5 companion integrations (S5-A/S5-B/S5-C/S5-D/S5-H **PASS**; S5-E/S5-F **BLOCKED** A13;
S5-G **BLOCKED**).
Global PASS must not be issued while mandatory criteria failed or remain unexercised.
All eight registered actuators now have an individual verdict. Stage 5 is now **substantially** exercised:
S5-A/S5-B/S5-C/S5-D/S5-H **PASS** (S5-D reduced subset C1/C5/C6/C7/C8; C2/C3/C4 not exercised);
S5-E/S5-F **BLOCKED** (A13), S5-G **BLOCKED** (live subscriber needs a rebuild). Stage 6 (endurance) is
entirely unexercised; the remaining Stage-3 item is **S3-L ancient ecological treatment** (reachable
only via the A9 succession path).

---

## ADDENDUM — 2026-12-06 — PASS FREEZE AND RECONCILIATION (additive)

This addendum does not delete or alter any entry above; it is the reconciliation view after the
campaign-evidence freeze. Authoritative details:
`analysis/AWE_LIVE_VALIDATION/PASS_FREEZE/` (`PASS_FREEZE_MANIFEST.md`,
`PASS_FREEZE_INDEX.md`, `RECONCILED_MASTER_MATRIX.md`, `RECONCILIATION_REPORT.md`) and the
appended `demo/slim/live_campaign` amendment.

- **Frozen PASS (19):** S1-A/B/C/D, S2-A/B/C/D/E, S3-A/D/E/I, S4-C, S5-A/B/C/D/H. These must not
  be rerun merely to regenerate evidence.
- **No verdict was upgraded.** After reconciliation the 40 Stage 1–6 experiments stand at:
  PASS **19** · FAIL **3** (S3-B, S3-C, S3-G) · PARTIAL **6** (S3-H, S3-J, S4-A, S4-B, S4-F, S4-G)
  · INCONCLUSIVE **2** (S3-F, S4-D) · BLOCKED **4** (S3-K, S5-E, S5-F, S5-G) · NOT EXERCISED **6**
  (S3-L, S4-E, S6-A/B/C/D).
- **Run outcomes retained:** S3-B original FAIL vs rerun-4 partial; S4-B single-region PARTIAL.
- **Global PASS still prohibited** while mandatory criteria are FAIL or NOT EXERCISED.
