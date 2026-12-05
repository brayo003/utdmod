# S5-H — SubstrateSourceRegistry / integration-gate enforcement

**Verdict: PASS (rate-limit criterion exercised LIVE on the shared gate; UNREGISTERED_SOURCE branch
is source-verified + unit-covered only — no live command accepts an arbitrary source id).**

World: `world_run1_s3b` · Build: `utdmod-1.4.0-road-ecology` · Server PID 511565 (RCON 25575)
Governing spec: `demo/slim/live_campaign` §9 S5-H (lines 1445–1460)
RAW: [s5h_registry.txt](file:///home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/RAW/S5/s5h_registry.txt)

## Mandatory pre-step — source map

| Concern | Source | Finding |
|---|---|---|
| Gate entry | `UTDIntegrationActuation.submit` → `preCheck(world, sourceId, chunk, gameTime)` | Ordered rejection, first failure wins |
| Order | `preCheck` | 1 registered-source → 2 world≠null → 3 server-thread → 4 chunk≠null → 5 `world.isChunkLoaded` (never force-load) → 6 `LIMITER.allow(...)` |
| Registration | `IntegrationSourceRegistry.isRegistered(sourceId)` → `UNREGISTERED_SOURCE` | Mirrors each id into public `SubstrateSourceRegistry` |
| Rate limit | `ActuationRateLimiter.allow(source, dim, x, z, tick)` | key = (sourceId, dimension, x, z); `DEFAULT_INTERVAL_TICKS = 5L` |
| Reject detail text | `"rate limit: one event per source per chunk per " + DEFAULT_INTERVAL_TICKS + " ticks"` | Emitted in the server-log WARN |
| Second enforcement layer | `SubstrateEventSink.apply` → `SubstrateSourceRegistry.tryAccept(source, x, z, tick)` | applied after the integration gate |
| Registered ids | `SCRIPTOR_SPELL="utdmod:scriptor_spell"`, `JUSTQUESTS_REWARD="utdmod:justquests_reward"` | the only two live submit paths |
| Live driver used | `/execute as AWEAgent run utdquest actuate 0.25` | `UTDJustQuestsActuationCommand` → `submit(..., JUSTQUESTS_REWARD, TEST chunk, 0.25, time)` |

## Live observations

Spec steps 3–6 (rate-limit window) were exercised on the identical gate via the JustQuests command
path (the source id differs from the spec's example `utdmod:scriptor_spell`, but the gate, the
limiter and the reject path are shared, and the Scriptor *vocal* path cannot place two casts inside
5 ticks — see L1).

Three back-to-back submissions, same source, same chunk (185,186):

| # | Result |
|---|---|
| submit #1 | `[UTD] quest reward actuation accepted at 185,186 (magnitude=0.25)` |
| submit #2 | `[UTD] quest reward actuation rejected: RATE_LIMITED` |
| submit #3 | `[UTD] quest reward actuation accepted at 185,186 (magnitude=0.25)` |

Server log (authoritative):

```
[21:39:13] [Server thread/WARN]: [UTD] quest reward actuation rejected:
  reason=RATE_LIMITED detail=rate limit: one event per source per chunk per 5 ticks
```

The command returned a failing result code on rejection and logged reason+detail; it never claimed a
successful actuation (per `UTDJustQuestsActuationCommand.actuate`).

## Criterion verdicts

| Acceptance criterion | Evidence | Verdict |
|---|---|---|
| Unregistered source rejected (`UNREGISTERED_SOURCE`) | `preCheck` step 1, first branch; `UTDIntegrationActuationTest` unit coverage; no live raw-submit path exists (both callers use fixed registered ids) | **PASS (source + unit)** |
| Rate limit enforced at 5-tick window | live triple-submit accept → **RATE_LIMITED** → accept + server-log WARN | **PASS (LIVE)** |
| Acceptance after window expires | submit #3 (after the window) accepted | **PASS (LIVE)** |

## Findings / limitations

- **L1 (live-reachability).** The spec's example source `utdmod:scriptor_spell` cannot be driven
  twice inside 5 ticks through chat: Scriptor's HOARSE cooldown blocks the second vocal cast
  (see S5-B L1). The window is therefore proven on the shared gate via `utdmod:justquests_reward`.
- **L2 (no live unregistered path).** Both integration callers pass a fixed, registered source id
  (`SCRIPTOR_SPELL`, `JUSTQUESTS_REWARD`); no command accepts an arbitrary source string. The
  `UNREGISTERED_SOURCE` branch is source-verified (`preCheck` order) and unit-covered, not
  live-triggered.
- **Dual-registry note (not a defect).** `IntegrationSourceRegistry.register()` mirrors each id into
  the public `SubstrateSourceRegistry`, and `SubstrateEventSink.apply()` enforces
  `SubstrateSourceRegistry.tryAccept` a second time — so registration/rate limiting is enforced at
  both the integration gate and the public sink when reached through it.

## Verdict

**S5-H = PASS.** The 5-tick per-source/per-chunk rate limit is enforced live (accept → RATE_LIMITED
with the exact reject detail → accept after the window), and the unregistered-source branch is
confirmed by source order and unit coverage. The only unexercised clause (a live submit with a
fabricated source id) has no command surface and is inherently non-live-reachable.
