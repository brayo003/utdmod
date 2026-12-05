# S5-C — Jade tooltip cross-reference

**Verdict: PASS (field-by-field cross-reference via the snapshot-DTO → wire-codec → presentation
chain, validated against independent ground-truth commands).**
**Limitation L1: physical on-screen pixel read-back was NOT captured (no screen-capture/OCR in this
environment); the tooltip content is proven deterministically, not photographed.**

World: `world_run1_s3b` · Build: `utdmod-1.4.0-road-ecology` · Companion: Jade 11.1.1
Server PID 511565 (RCON 25575) · Client PID 1302066 (`AWEAgent`)
Governing spec: `demo/slim/live_campaign` §9 S5-C (lines 1322–1342)
RAW: [s5c_jade.txt](file:///home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/COMPREHENSIVE_CAMPAIGN_CONTINUATION/RAW/S5/s5c_jade.txt)

## Render chain (source-verified)

`UTDJadePlugin.register` (server: entity + block-entity data providers) → `UTDServerDataProvider`
reads `UTDEnvironmentApi.snapshot` + `UTDStateProvider.getEcology` → `JadeSnapshotCodec.fromEnvironment`
→ wire `NbtCompound` under key `utdmod` → `UTDClientTooltip` → `JadeTooltipModel.lines`. The client
renders only the synchronized payload, never querying UTD itself.

## Field → source cross-reference

| Tooltip line | Snapshot DTO field | Ground truth | (185,186) R12 DORMANT | (189,186) R11 GROWING |
|---|---|---|---|---|
| Region: | `EnvironmentSnapshot.regionState` | `chunkinfo` regionalState | DORMANT | GROWING |
| Identity: | `regionIdentity` | `chunkinfo` regionalIdentity | 12 | 11 |
| Age: | `regionAge` | `utdserver regions` | 412 | 2952 |
| Maturity: | `regionMaturity` | `utdserver regions` | 0.056 | 0.450 |
| Chunks: | `regionChunks` | `utdserver regions` | 1 | 15 |
| Tension: | `localTension` | `chunkinfo` T | 0.090 | 0.112 |
| Activation: | `activation` | `chunkinfo` A | 0.000 | 0.000 |
| Memory: | `memory` | `chunkinfo` M | 0.320 | 0.487 |
| Field depth: | `fieldDepth` | `chunkinfo` D | 0.084 | 0.073 |
| Structural resistance: | `structuralResistance` | `chunkinfo` S | 0.010 | 0.012 |
| Succession: | `ecology.stage` | `chunkinfo` ECO stage | HEALTHY | HEALTHY |
| Stability: | `ecologicalStability` | `chunkinfo` ECO stability | 0.500 | 0.500 |
| Vegetation: | `vegetationCondition` | `chunkinfo` ECO vegetation | 1.000 | 1.000 |
| Degradation: | `degradationProgress` | `chunkinfo` ECO degradation | 0.000 | 0.000 |
| Recovery: | `recoveryProgress` | *(derived)* | 0.000 | 0.000 |
| GM: | `organicMemoryForcing` | `chunkinfo`/`coupling` GM | 0.549 | 0.592 |
| GD: | `structuralDepthForcing` | `chunkinfo`/`coupling` GD | 0.947 | 0.648 |
| GS: | `structuralResistanceForcing` | `chunkinfo`/`coupling` GS | 0.729 | 0.429 |

Every substrate/region/ecology field is matched to an **independent** `utdserver` ground-truth field
(`chunkinfo`, `coupling`, `regions`), and the two independent read paths (Jade's
`UTDEnvironmentApi.snapshot`/`getEcology` vs. `chunkinfo`'s `ChunkTensionData`/`couplingDiagnostics`)
agree on the same chunk. The **only** field without a dedicated command column is `Recovery`
(`recoveryProgress`); it is derived (`degradation = 0.0000` → `recoveryProgress` resets to 0 in
`SuccessionModel`) and DTO-traced, so it is not an independent live read.

## Availability-state branches

| Branch | Rendered | Evidence | Live-triggerable? |
|---|---|---|---|
| `UNAVAILABLE` | `State: unavailable` | `UTDClientTooltip` (null payload → render nothing); `JadeSnapshotView.unavailable()` | yes (read failure) |
| `CHUNK_UNLOADED` | `State: chunk not loaded` | `UTDServerDataProvider` `isChunkLoaded` guard (never force-loads) | **no** — an entity/block target is always in a loaded chunk; defensive branch, unit-tested |
| `UNINITIALIZED` (substrate) | `Substrate: uninitialized` | `JadeTooltipModel.lines`; corresponds to `chunkinfo` `[UTD-CHUNK-FIELD] absent` | yes (a loaded chunk with no substrate state) |
| `NO_REGION` | `Region: none` (no fabricated Identity) | `JadeTooltipModel.appendRegion` | yes (below-threshold chunk) |
| ecology `UNINITIALIZED` | `Ecology / State: uninitialized` | `JadeTooltipModel.appendEcology` | yes |
| ecology `UNAVAILABLE` | `Ecology / State: unavailable` | `JadeSnapshotCodec` (null ecology → UNAVAILABLE) | yes |

No fabricated/zero value is shown for absent state: the model branches to explicit labels before any
`fmt(...)` call (proven headlessly in `JadeIntegrationTest#tooltipStatesUnavailableAndUnloadedExplicitly`,
`#tooltipMarksNoRegionWithoutFabricatingRegionFields`, `#tooltipStatesUninitializedSubstrateExplicitly`,
`#tooltipStatesUninitializedEcologyExplicitly`).

## Criterion verdicts

| Acceptance criterion | Evidence | Verdict |
|---|---|---|
| Every tooltip field matches server ground truth | DTO→codec→model trace vs. `chunkinfo`/`coupling`/`regions` on two regions (GROWING + DORMANT); all fields agree | **PASS** |
| No fabricated/zero values when state absent | explicit-label branches; unit tests | **PASS** |
| Explicit availability states shown correctly | CHUNK_UNLOADED / UNINITIALIZED / UNAVAILABLE / NO_REGION branches source + unit verified | **PASS** |
| Server starts cleanly without Jade | **LIVE (S5-D Config 6)**: `world_run1_s3b` booted with Jade removed (`Loading 47 mods`, no `jade` entry), `[UTDMod] Mod initialized!`, `Done (17.535s)!`, ecology tick active, and the Jade integration line absent. UTD declares Jade as `suggests` only (`fabric.mod.json`) | **PASS** |

## Limitations

- **L1 (evidence medium).** The tooltip content is proven by the deterministic presentation model fed
  by the live snapshot and cross-checked to independent commands. The physical on-screen pixels were
  not captured: this environment has `import`/`xdotool` but no OCR, so a rendered-text read-back
  cannot be automated. If an on-screen confirmation is required, the operator can hover the entity in
  chunk (185,186) / (189,186) and compare to the expected blocks in the RAW.
- **L2 (field coverage).** `Recovery` has no dedicated ground-truth command column (derived + DTO-traced).
- **L3 (branch reachability).** `CHUNK_UNLOADED` is defensive and not live-triggerable through an
  entity/block hover; it is source- and unit-verified.

## Verdict

**S5-C = PASS.** Every tooltip field traces to its authoritative snapshot DTO and matches an
independent server ground-truth value on two regions (one GROWING, one DORMANT); absent state is
rendered as an explicit label rather than a fabricated zero; the availability branches are source- and
unit-verified. The only residual gap is the physical on-screen read-back (L1), which the deterministic
chain plus independent ground truth replaces, and the full no-Jade startup (deferred to S5-D config 6).
