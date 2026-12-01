# AWE-5 State-to-World Mapping

**Stage:** AWE-5 — Interpretation and Actuator Integration
**Date:** 2026-11-19 (recheck; original AWE-5 record dated 2026-11-18)
**Machine-readable companion:** `analysis/AWE5_VALIDATION/state_to_world_mapping.csv`

This document states exactly which interpreted substrate and ecological values produce which visible
Minecraft block, through which actuator, under which guards. It is the human-readable counterpart of
the CSV and of the pure policy in
`src/main/java/com/utdmod/field/VegetationEstablishment.java`.

---

## 1. Mapping summary

| Effect | Source state | Substrate variables | Interpretation rule | Actuator | World operation | Verdict |
|---|---|---|---|---|---|---|
| herbaceous colonisation | interpreted substrate + local ecology | `deepHistory`, `memory`, `activation`, `soilMaturity`, `vegetationCondition` | score ≥ 0.18 after authorisation gates; no woody/ancient gate | `ecological_vegetation` | place `SHORT_GRASS` into one verified air block | **PASS** (decision, headless) |
| established herbaceous cover | as above | adds `regenerationPotential`, `localDensity`, propagule | score ≥ 0.50, woody gate not met | `ecological_vegetation` | place `FERN` into one verified air block | **PASS** (decision, headless) |
| woody establishment | as above + AWE-4 neighbour source | `deepHistory ≥ 0.55`, `memory ≥ 0.12`, (`propagule ≥ 0.02` or `soilMaturity ≥ 0.30`) | woody gate and score ≥ 0.45 | `ecological_vegetation` | place `OAK_SAPLING` into one verified air block | **PASS** (decision, headless) |
| mature ground cover | as above | `deepHistory ≥ 0.70`, `soilMaturity ≥ 0.30`, `mature` | ancient composition and score ≥ 0.55 | `ecological_vegetation` | place `MOSS_CARPET` into one verified air block | **PASS** (decision, headless) |
| ore deposit | substrate A/M/D | raw depth/memory/activation | existing mining-potential rule | `resource_regeneration` | ore into stone/deepslate | **PASS** (unchanged) |
| crop/surface recovery | substrate + ecology | recovery/prosperity | existing AWE-2/2.5 rule | `resource_regeneration` | advance crop age / restore grass | **PASS** (unchanged) |
| road formation | substrate transport | corridor/road tendency | existing road gate | `grass_wear` | grass → dirt path, dirt → coarse dirt | **PASS** (unchanged) |
| settlement traces | substrate semantics | settlement/expansion/collapse | existing thresholds | `settlement_structure` | hay/campfire/torch/dead bush | **PASS** (unchanged) |
| mob conditioning | substrate semantics | stress/migration/prosperity | existing thresholds | `mob_behavior` | transient entity modifiers | **PASS** (unchanged) |
| village behaviour | substrate semantics | collapse/recovery/trade | existing thresholds | `village` | breeding/navigation | **PASS** (unchanged) |
| weather | regional interpretation | regional inputs | existing coordinator | `weather` | world weather | **RUNTIME DISABLED** |
| particle marker | substrate semantics | stress/prosperity/corridor | existing thresholds | `particle_visual` | client particles | **PASS** (unchanged) |

All twelve rows are also present in `state_to_world_mapping.csv`.

---

## 2. The vegetation decision, precisely

### 2.1 Authorisation gates (necessary conditions)

```
finite(deepHistory) ∧ finite(memory) ∧ finite(stress)
deepHistory ≥ 0.10
memory      ≥ 0.04
stress      ≤ 0.65
vegetationCondition ≥ 0.35
```

Failure of any gate returns `Cover.NONE` before any local-state read, world read or world write.
A degraded or barren unit therefore cannot be "greened" by the actuator; it must first recover
through the AWE-2.5 succession path.

### 2.2 Continuous establishment score

With all inputs clamped to `[0,1]` and `p = clamp01(propagulePressure / 0.09)`:

```
score = 0.30·deepHistory
      + 0.20·memory
      + 0.10·activation
      + 0.15·soilMaturity
      + 0.10·vegetationCondition
      + 0.05·regenerationPotential
      + 0.05·localDensity
      + 0.10·p
      − 0.40·max(0, stress − 0.45)
```

The score is clamped to `[0,1]`. Substrate memory and depth dominate (0.50 of the weight); the local
ecological condition modulates whether that potential can be expressed; neighbour propagules add a
bounded spatial term; stress above the neutrality point subtracts continuously.

`deepHistory`, `memory`, `activation` and `ecologicalStress` are the **normalised** values exposed by
`ChunkInterpretation.semantics` (`SubstrateInterpretationEngine`), not the raw unbounded
`SubstrateState` fields. The actuator consumes these semantics directly, so the gates and weights
above are applied on the same scale they were calibrated for.

### 2.3 Composition ladder (evaluated in order)

| Order | Condition | Cover |
|---|---|---|
| 1 | `mature` ∧ `deepHistory ≥ 0.70` ∧ `soilMaturity ≥ 0.30` ∧ `score ≥ 0.55` | `MOSS_CARPET` |
| 2 | `deepHistory ≥ 0.55` ∧ `memory ≥ 0.12` ∧ (`propagule ≥ 0.02` ∨ `soilMaturity ≥ 0.30`) ∧ `score ≥ 0.45` | `OAK_SAPLING` |
| 3 | `score ≥ 0.50` | `FERN` |
| 4 | `score ≥ 0.18` | `SHORT_GRASS` |
| 5 | otherwise | `NONE` |

The ladder is a **composition** choice, not a difficulty ladder: woody and mature cover require
additional necessary conditions, so a high score alone cannot fabricate a tree on a thin substrate.

### 2.4 Why the stage label is not the cause

`stageIndex`, `mature` and `recovering` influence the discrete candidate variant and are necessary
for mature composition, but they never bypass the substrate gates. A mature stage on a stressed or
barren unit still yields `NONE`, and an immature unit never yields woody cover on the strength of a
label. This is verified by V3, V5, V16 and scenario B.

---

## 3. State regimes observed in evidence

Representative decisions from `gameplay_scenarios.csv` and `experiments.csv`:

| Regime | Example inputs (D, M, stress, veg, soil, propagule) | Score | Cover |
|---|---|---|---|
| new area, no history | 0.02, 0.01, 0.05, 1.00, 0.00, 0.00 | 0.000 | `NONE` |
| colonising | 0.12, 0.05, 0.10, 1.00, 0.05, 0.00 | 0.2065 | `SHORT_GRASS` |
| established herbaceous | 0.35, 0.12, 0.12, 0.95, 0.15, 0.01 | 0.3156 | `SHORT_GRASS` |
| deep substrate | 0.70, 0.25, 0.15, 0.95, 0.25, 0.05 | 0.5131 | `OAK_SAPLING` |
| ancient/mature | 0.85, 0.30, 0.10, 1.00, 0.60, 0.05 | 0.6306 | `MOSS_CARPET` |
| disturbed developed | 0.80, 0.30, 0.85, 0.20, 0.50, 0.05 | 0.000 | `NONE` |
| recovering developed | 0.60, 0.25, 0.25, 0.80, 0.35, 0.03 | 0.4608 | `OAK_SAPLING` |
| deep but no propagule, thin soil | 0.70, 0.25, 0.15, 0.95, 0.10, 0.00 | 0.4425 | `SHORT_GRASS` |
| same, with neighbour source | 0.70, 0.25, 0.15, 0.95, 0.15, 0.06 | 0.5092 | `OAK_SAPLING` |

The last two rows are the AWE-4 spatial contribution: identical local substrate, different result
because a bounded neighbour propagule source exists. It is a modifier, never a bypass — the woody
gate still requires `deepHistory ≥ 0.55` and `memory ≥ 0.12`.

---

## 4. World operation mapping

The decision names a `Cover`; the actuator maps it to a vanilla block and performs **one** write:

| `Cover` | Block | Placement site |
|---|---|---|
| `SHORT_GRASS` | `minecraft:short_grass` | one air block directly above plantable natural soil |
| `FERN` | `minecraft:fern` | as above |
| `OAK_SAPLING` | `minecraft:oak_sapling` | as above |
| `MOSS_CARPET` | `minecraft:moss_carpet` | as above |
| `NONE` | — | no world access beyond the cheap gates |

Site resolution (`resolveTarget`) uses the world's `MOTION_BLOCKING_NO_LEAVES` heightmap, starts at
the first position above the highest motion-blocking block, and walks down at most three steps. A
position is accepted only when it is air **and** the block below it classifies as plantable soil
(`GRASS_BLOCK`, `DIRT`, `COARSE_DIRT`). Existing ground cover, trunks, walls, fluids and structures
therefore prevent a target rather than being replaced.

---

## 5. Mapping from state change to observable replay

A causality trace for one successful placement is emitted through the existing channels:

```
[CAUSAL-CHAIN] Vegetation establishment tick=... chunk=x,z pos=(x,y,z) cover=block
               score=... deepHistory=... memory=... stress=... propagule=... stage=...
ExperimentLogger.actuator_invocation  actuator=ecological_vegetation outcome=SUCCESS
ExperimentLogger.actuator_decision    decision=VEGETATION_ESTABLISHMENT reason=<rationale>
                                      execution=setBlockState(minecraft:...)
```

No new telemetry format was introduced; AWE-5 reuses `ExperimentLogger.logActuatorDecision` and
`DiagnosticLogs.causalInfo`. The `runtimeSnapshot()` counters are observational only and are never
read by a decision path.

---

## 6. What the mapping does **not** claim

- It does not claim that a placement has happened in a live world. The write is `NOT EXERCISED`
  headlessly; the mapping is verified at decision and structural-safety level.
- It does not claim biome correctness beyond what the real world reports (soil type, air, openness,
  light). No biome table exists.
- It does not claim persistence of the placed block beyond vanilla chunk persistence; AWE-6 owns
  dormant evolution and any ecological provenance.
- It does not claim that existing vegetation is replaced, thinned or restored. The actuator never
  removes a block.
