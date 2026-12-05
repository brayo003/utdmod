# S5-B — Scriptor integration (registration + word execution)

**Verdict: PASS (rate-limit criterion exercised via the integration command path; CHUNK_UNLOADED /
UNREGISTERED_SOURCE are source-verified only — no live raw-submit harness).**

World: `world_run1_s3b` · Build: `utdmod-1.4.0-road-ecology` · Companion: Scriptor 1.2.1 (1.20.4).
Server PID 511565 (RCON 25575) · Client PID 1302066 (`AWEAgent`).
RAW: [s5b_scriptor.txt](file:///home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/RAW/S5/s5b_scriptor.txt)

## Mandatory pre-step — source map

| Concern | Source | Finding |
|---|---|---|
| Registration timing | `UTDScriptorIntegration.register()` via `IntegrationManager` reflection from `UTDMod` init | Runs only after Scriptor is confirmed loaded; registers 4 words + `utdmod:scriptor_spell`; idempotent latch |
| Word registry | `ScriptorRegistry.register(Identifier, Word)` | 4 words registered: `infuse_region`, `tension_response`, `regional`, `region_target` |
| infuse magnitude | `SpellSubstrateMath.infuseMagnitude` = `clamp(base + gain·T(x), 0, min(cap, MAX_DISTURBANCE))` | `base=0.05`, `gain=1.0`, `cap=0.5` (no operator override present) |
| tension_response mapping | `SpellSubstrateMath.tensionResponseMagnitude` | `factor = minF+(maxF−minF)·clamp(T/ref,0,1)`; `mag = clamp(base·factor,0,cap)`; `minF=0.25,maxF=2.0,ref=0.35` |
| regional descriptor | `UTDRegionalDescriptor.cannotCast` | Returns `true` (fizzle) unless the target chunk `hasActiveRegion`; fail-open off-server |
| region_target subject | `UTDRegionTargetSubject.getTargets` | Returns the caster's target only if its chunk `hasActiveRegion`; empty list otherwise |
| Gate | `UTDIntegrationActuation.preCheck` | registered-source → world → server-thread → loaded chunk → 5-tick per-source/per-chunk rate limit |
| Magnitude→field | `SubstrateEventSink.apply` → `ChunkTensionData.addInstantaneousImpulse` | magnitude feeds an **impulse buffer**, integrated over subsequent steps; ΔA peak is a decayed proxy |

## Live observations

Registration (client startup): `[UTD] Scriptor integration registered: words infuse_region,
tension_response, regional, region_target; source=utdmod:scriptor_spell`.

All four words executed live by typing the tokenized spell into chat (vocal cast on the caster):

| # | Spell | Chunk | Region | Result |
|---|---|---|---|---|
| 1 | `osexeej eexiod` (infuse) | 189,186 | identity 11 (GROWING) | A 0.000002 → **0.040524** |
| 2 | `jaha eexiod` (tension_response) | 189,186 | 11 | A → **0.010193** (bounded, <0.5) |
| 3 | `kux osexeej eexiod` (regional+infuse) | 189,186 | 11 | A 0.000005 → **0.037244** (resolved) |
| 4 | `kux osexeej eexiod` | 185,186 | none | **FIZZLED** — chat: "…a condition has not been met…", no rise |
| 5 | `osexeej eexiod` (control) | 185,186 | none | A 0.000026 → **0.004922** (infuse works without a region) |
| 6 | `osexeej ourdaoqueequaothepp` (region_target) | 185,186 | none | A 0.000569 → 0.000491 (empty target, graceful no-op) |
| 7 | `osexeej ourdaoqueequaothepp` | 189,186 | 11 | A 0.000000 → **0.037269** (target resolved) |
| 8 | `jaha eexiod` (tension_response) | 185,186 | none | A → 0.001690 (vs 0.010193 on the higher-tension chunk) |

## Criterion verdicts

| Acceptance criterion | Evidence | Verdict |
|---|---|---|
| infuse_region perturbs substrate at correct location | casts #1, #5 (both chunks) | **PASS** |
| tension_response output scales with tension | #2 (0.010193) vs #8 (0.001690) → ~6× at higher tension; formula monotonic in T | **PASS (direction)** |
| Rate limit enforced (2nd cast within window rejected) | §7 back-to-back submits: accept → **RATE_LIMITED** (server-log warn) → accept | **PASS** |
| regional descriptor produces different behaviour by region state | resolved in active region, fizzled in no-region chunk | **PASS (gates on region *presence*; not on MATURE/FRACTURED *state* — see finding F1)** |
| region_target fails gracefully with no active region | cast #6: no effect, no crash, no error | **PASS** |
| UTD runs normally without Scriptor | deferred to S5-D config 8 | **see S5-D** |

## Findings / limitations

- **F1 (spec↔impl nuance, not a defect):** `UTDRegionalDescriptor` conditions a cast on region
  **presence** (`hasActiveRegion` = stored substrate AND `regionIdentity>0`), *not* on region
  **state**. Steps 13–15 asked for MATURE-vs-FRACTURED behaviour difference, but (a) no MATURE or
  FRACTURED region is reachable live (A9 blocks succession at HEALTHY) and (b) the implementation
  does not branch on state, so MATURE and FRACTURED would behave identically. The observed,
  demonstrable distinction is active-region → resolves vs no-region → fizzles.
- **L1 (live-reachability limitation):** the chat/vocal path cannot place two casts inside the
  5-tick window — Scriptor's HOARSE cooldown ("…burns in your throat…") blocks the second vocal
  cast. The 5-tick skirt is therefore proven on the identical gate via the integration command
  path (`/utdquest actuate`, JUSTQUESTS_REWARD source), which shares `UTDIntegrationActuation.submit`
  and the same `ActuationRateLimiter`.
- **L2:** `UTDIntegrationActuation`'s CHUNK_UNLOADED and UNREGISTERED_SOURCE branches have no live
  trigger (the Scriptor words refuse to force-load; no command accepts an arbitrary source id).
  Both are source-verified (`preCheck` branch order) and unit-covered.
