# INDEPENDENT_RECONSTRUCTION_AUDIT — UTD_DYNAMICAL_VALIDATION_01

**Audit type:** Strictly read-only independent evidence validation  
**Session:** 2026-11-12T18-22-32  
**Audit directory:** `validation/UTD_DYNAMICAL_VALIDATION_01/independent_audit/`  
**Prior package audited:** `validation/UTD_DYNAMICAL_VALIDATION_01/substrate_reconstruction/` + reconciliation extracts + raw telemetry  

**Integrity:** No source, configuration, world, JAR, telemetry, Git state, or prior report was modified. Outputs were written only under `independent_audit/`.

---

## Meta-assessment (genuine vs overengineering)

The substrate equations and Minecraft embodiment are a **genuine** research object. Distinguishing source existence from runtime consequence is also genuine scientific practice.

However, using a single under-driven Minecraft session plus multi-layer forensic reconstruction to claim bistability, hysteresis, full coupling validation, or storm/region-state progression is **overengineering relative to the evidence**. Those questions are better answered by a controlled lattice/ODE experiment with fixed population and designed input sweeps. This audit treats the prior package as an evidence claim set, not as established physics.

---

## Overall findings (executive)

1. **Coupling edges:** The claimed “32” table in `COUPLING_ANALYSIS.md` §3.1 actually contains **31** rows. Independently verified **32** edges by including `Perturbation → ModalState` from `field_dependency_graph.md`. Classifications: {'E': 6, 'D': 10, 'C': 11, 'B': 5}. Core A–M–D–T–region–crystallisation chain reaches **E** in places; storm/serpent/corruption remain **B** (thresholds never reached). Aspect downstream couplings remain **B/C** (not isolable).

2. **Aspect coverage reconciliation:** All **583,542** `semantic_field_snapshot` records contain all six aspect intensity/exposure components (**0 nulls**). The **25,795** extracted records are exactly the four phase-window extracts (3099+4858+11775+6063). Missing extracts are **extraction design**, not missing fields.

3. **Aspect dynamics:** EXTRACTIVE/`industrial` intensity saturated near **0.97** in Phase 3/4 mining chunks. Other channels largely ~0 in these extracts. Downstream aspect→A/D/B effects are **source-verified** but **not empirically isolable** (mining confound; gains 0.05 and 8×10⁻⁵).

4. **Global tension:** Independent reconstruction peak **0.015276** at T14000 with snapshot population N=27. Prior **prose peak ~0.045 is incorrect** relative to `global_tension_reconstruction.jsonl` (peak ≈0.0153) and this audit. Likely confusion with region-scale arithmetic. `experiment.jsonl` `field_summary` **does not store** `TensionManager.getTension()`. Value is **conditional on snapshot population**, not exact loaded SubstrateState set.

5. **Region tracks:** Independent centroid/size tracking recovers **three** spatial tracks consistent with prior S-1/S-2/S-3. Runtime IDs are ephemeral (reset from 1 each 20-tick refresh). Membership overlap ratios **cannot** be computed: field_summary lacks member chunk lists.

6. **DORMANT:** All regions remained DORMANT because **Region.getState()** leave conditions were not met. Controlling statistics are **mean tension**, **maturity**, and **age** — not max chunk tension. Peak meanT≈**0.1358** ≪ 0.35; peak maturity≈**0.16** ≪ 0.35; peak maxT≈**0.186** ≪ 0.35. Age>900 refreshes (~18000 ticks continuous) likely not reached for S-1 (~15000 ticks). Chain stops at **state-transition threshold** after real local response.

7. **Structural Resistance S:** **Present in all 583,542 snapshots** (prior claim “not in telemetry” is false). sNeutral=**0.5**. In phase extracts: S∈[0,0.5], **never above baseline**; many at 0.5; hotspot chunks damaged toward 0. Rest at (21,27): S rises slowly toward 0.5 (recenter/recovery), not “formation above baseline.” Mining **did** change S (damage), consistent with impulse-loss terms.

8. **Rest test:** Independently confirms memory start **0.030576033201275853**, end **0.002429034762957865**, retained **7.94%**, k≈**0.0006389562214775092**/step, half-life≈**271.2 s**, R²≈**0.9969003516970252**, elapsed **16.35 min** (19620 ticks @20 TPS). **Bistability: not established. Hysteresis: not established.**

9. **Non-conservative transport:** Source-verified (`SubstrateTransport.java:19-28,60-69`): pairwise flux conservative; A-sink and depth scaling break conservation by design. Session magnitudes too small for precise mass-balance from telemetry alone.

10. **Coherence verdict:** Prior master report’s cautious core (A–M–D multi-timescale; regions form/dissolve; crystallisation; low T_global) **largely survives**, with **material corrections** on S observability, T_global peak prose, and over-claims about aspect downstream coupling / S≈neutral.

---

## Part A — Coupling edge audit

See `COUPLING_EDGE_AUDIT.csv` (32 rows).

### Count correction
- Claimed: 32 direct math edges in `COUPLING_ANALYSIS.md` §3.1  
- Actual table rows: **31**  
- This audit’s 32nd edge: `Perturbation → ModalState` (from `field_dependency_graph.md`)  
- Additional source edge **omitted from the 32 claim but important for S:** Impulse/Burst → S damage (`FieldDerivative.java:181-184`)

### Evidence class histogram
{'E': 6, 'D': 10, 'C': 11, 'B': 5}

### Notable issues
- **Same-method co-update:** A,M,D,B,S derivatives share `computeUnified` — co-movement can create apparent edges without isolable causation.
- **Overwritten / small gains:** aspect ledger term (8e-5) dominated by other ledger terms.
- **Conditional not reached:** Storm/Serpent/Corruption/STRAINED/path eligibility.
- **Directionally verified but weak:** Transport→A neighbor response not clearly above noise.

No corrected full graph is required for the core; the dependency directions in the prior graph are largely source-correct. The material change is **evidence class**, not edge polarity.

---

## Part B — Aspect-vector phase analysis

See `ASPECT_VECTOR_PHASE_AUDIT.csv`, `ASPECT_VECTOR_COUPLING_EVIDENCE.csv`.

### Coverage reconciliation
| Quantity | Value |
|----------|-------|
| Total semantic_field_snapshot | 583,542 |
| Aspect components null in full semantic | **0** (all six) |
| Extracted aspect_vector_runtime_analysis records | 25,795 |
| Composition | phase3 3099 + phase4 4858 + rest 11775 + phase6 6063 |
| Reason “missing” | Phase-window extraction design only |

### Phase behaviour (intensity)
- **Phase 3:** industrial max ≈ 0.968; other channels ≈ 0 in extract  
- **Phase 4:** industrial max ≈ 0.964  
- **Rest:** industrial decays (max ≈ 0.41 across rest extract chunks)  
- **Phase 6 extract:** industrial ~0 in these corridor snapshots; movement-dominated

### Downstream couplings (central question)
For chunk (3,23) Phase 3, industrial exposure and A/D/B all vary, with nonzero correlations, but **mining external impulse confounds** all three. Gains are small. **Evidence class B/C — not E.** Architecture connects them; this session does **not** isolate measurable aspect-driven effects.

---

## Part C — Global tension reconstruction audit

See `GLOBAL_TENSION_AUDIT.jsonl`.

### Formula (source)
`TensionManager.recompute` (`TensionManager.java:50-107`):
`T_global = (1/N) Σ T(x)` over **loaded** substrate chunks (`isChunkLoaded`), where  
`T(x)=(wA A' + wM M' + wD D')/(wA+wM+wD)` with runtime weights **0.40 / 0.25 / 0.20** (`ParameterSet.java:264-266`; `SubstrateObservationModel.java:16-31`).

- Population: loaded SubstrateState entries only; unloaded skipped  
- Cadence: recompute **every server tick**; substrate changes every **5** ticks  
- Empty population → T_global=0  
- No double-counting in the loop  
- **Not** in `experiment.jsonl` field_summary fields (verified)

### Peak correction
| Source | Peak T_global | N | Tick |
|--------|---------------|---|------|
| Prior prose (`GLOBAL_TENSION_ANALYSIS.md`) | ~0.045 | claimed 3 | 14000 |
| Prior jsonl | ≈0.015276 | 27 | 14000 |
| This audit | ≈0.015276 | 27 | 14000 |

**0.045 is not supported** by the reconstruction file or independent recomputation. Low global mean is the **expected** consequence of spatial averaging over many near-zero chunks (local maxT≈0.186 at same tick).

### Consumers vs observed trajectory
| Consumer | Threshold | Reached? |
|----------|-----------|----------|
| Corruption Subtle | 0.20 | **No** (peak≈0.015) |
| Storm on/off | 0.55 / 0.40 | **No** |
| Serpent | 0.60 | **No** |
| HUD | displays value | Yes (display only) |

Do **not** infer consumers work from non-firing.

### Loading/unloading sensitivity
Snapshot N varies (1→77 in prior jsonl). Population composition **can** move the mean. Without per-tick SubstrateState census identical to `recompute`, T_global is **approximate/conditional**, not exact.

---

## Part D — Region identity and lifecycle

See `REGION_TRACK_ROBUSTNESS.csv`.

### Source behaviour
- Refresh every **20** ticks (`TensionServerTick.java:122-125`)  
- IDs assigned `nextId=1` each refresh (`RegionManager.java:80`) — **ephemeral**  
- Formation: BFS on loaded chunks with T(x)>**0.02** (`CHUNK_REGION_FORMATION_THRESHOLD`)  
- Membership: 4-connected adjacency among active chunks  
- Age/maturity inherited from best chunk-overlap predecessor (`RegionManager.java:172-204`)  
- State from `Region.getState()` (`Region.java:163-178`) after construction/maturity update  

### Spatial tracks
Independent matching by centroid continuity + size recovers three tracks aligning with prior S-1 (≈(2.67,23.33)), S-2 (9,25), S-3 (21,27). ID reuse (runtime id 1 at S-3 after S-1) confirmed as **non-identity**.  
**Ambiguity:** membership overlap unavailable without chunk lists — confidence rests on centroid/size only (still high for these well-separated centroids).

---

## Part E — Why all regions remained DORMANT

See `DORMANT_STATE_CAUSAL_AUDIT.csv`.

### Exact leave-DORMANT logic (`Region.java:163-178`)
1. ANCIENT if maturity>2.25 **and** age>3200  
2. FRACTURED if meanT≥0.60 **and** size≥6 **and** fractured density gate  
3. STRAINED if meanT≥**0.35** **OR** maturity>**0.5** **OR** age>**900**  
4. GROWING if meanT≥0.35 **OR** maturity>0.35 (checked **after** STRAINED; tension path effectively unreachable)  
5. else DORMANT  

**Not used:** max chunk tension; S; explicit duration-above-threshold beyond age refreshes.

### Observed maxima (region summaries)
- mean_tension max ≈ **0.1358** (T14000)  
- max_tension max ≈ **0.1857**  
- maturity max ≈ **0.160**  
- All states logged: DORMANT  

### Causal chain
perturbation → local A/M/D response (**occurred**) → T(x) up to ~0.19 (**occurred**) → region formation at T>0.02 (**occurred**) → regional meanT/maturity/age gates for STRAINED/GROWING (**not reached**) → state remains DORMANT.

### Explanation classification (evidence-based)
Primary: **(6) State-transition threshold not reached**, with supporting **(1) insufficient perturbation magnitude** for meanT≥0.35 and **(5) regional averaging** (maxT also <0.35, so averaging is not the sole story).  
Not selected without evidence: broken transition code; S gate; lifecycle ID bug.

---

## Part F — Structural Resistance S

See `STRUCTURAL_RESISTANCE_RECONSTRUCTION.jsonl` (directly observed values only).

### Source (`FieldDerivative.java:176-191`, `SubstrateState.java:59`, `ParameterSet.java:125-137`)
- Initial / neutral: **sNeutral = 0.5**  
- dS = organizationBuild + recenter − impulseLoss − rateLoss  
- Build requires M/D organisation × stabilityGate × coherenceGate × (1−S)  
- Damage from impulse/burst excesses  
- Recenter toward 0.5 at very slow rate (~6 h game time)  
- Gates external input: `effectiveExternal = external × (1 − ρ S)` with ρ=0.60  
- Does **not** gate transport  

### Empirical correction to prior report
Prior: “S not in snapshots / remained near neutral.”  
**False.** S in **every** snapshot. Phase extracts show S∈[0, 0.5], **0 above baseline**, many exactly 0.5, many damaged below. Rest (21,27): S grows from ~0.004 toward higher-but-still-sub-neutral values (recovery toward baseline).

### User proposition (“perturbations should change S”)
**Supported for damage:** mining impulses can and did drive S below 0.5.  
**Not supported for build-above-neutral:** organisation build above 0.5 was not observed; M×D and gates insufficient / damage dominated.

### Downstream
With S≪0.5, gating **reduces attenuation** (more external gets through) vs neutral. No evidence of S-dependent region transition (regions ignore S). No S in region summaries.

---

## Part G — Rest test

See `REST_DYNAMICS_ANALYSIS.csv`, `BISTABILITY_HYSTERESIS_ASSESSMENT.md`.

| Variable | Trajectory | Notes |
|----------|------------|-------|
| Activation | →0 | Fast recovery |
| Memory | exp. decay | k≈0.0006389562214775092, t½≈271.2s, R²≈0.9969003516970252 |
| Depth | slower decay | Multi-timescale vs memory |
| S | slow rise toward 0.5 | Recovery from damage, not bistable plateau |
| Regions | absent | Dissolved pre-rest |

**Bistability:** D — not established (continuous relaxation).  
**Hysteresis:** D — not established (no matched sweep).

Elapsed rest window: **19620 ticks = 981.00s ≈ 16.35 min** (prior “≈16.35 min” confirmed).

---

## Part H — Non-conservative transport

`SubstrateTransport.java:19-28` states pairwise flux is conservative; **A-sink** `(1 − A/(1+A))` and **depth scaling** in `applyLocalIncomingModifiers` (`:64-69`) deliberately break conservation. Destination receives modified incoming; source removal is via symmetric pairwise term before modifiers. Independent decay of A/M/D occurs in the same integration step via `FieldDerivative`.  

Interpretation: regional/global tension and rest dynamics **cannot** be read as closed mass conservation of “activation fluid.” Apparent losses may be intentional sinks, not bugs. Telemetry lacks per-edge flux needed for exact balance sheets.

---

## Part I — Scientific coherence verdict

Assessing prior `SUBSTRATE_EVOLUTION_MASTER_REPORT.md` claims:

| Behaviour | Math | Source | Runtime exec | Empirical this session |
|-----------|------|--------|--------------|------------------------|
| Local perturbation response | yes | yes | yes | **Demonstrated** |
| Aspect evolution | yes | yes | yes | **Demonstrated** (EXTRACTIVE) |
| Aspect downstream coupling | yes | yes | likely | **Not isolable** |
| Transport | yes | yes | yes | Weak magnitudes; non-conservative by design |
| Memory formation/decay | yes | yes | yes | **Demonstrated** |
| S formation/recovery | yes | yes | yes | **Damage+recovery demonstrated**; build>0.5 not |
| Region formation/lifecycle | yes | yes | yes | **Demonstrated** |
| Region state transitions | yes | yes | code ran | **Not exercised** (gates unmet) |
| Global tension aggregation | yes | yes | yes | **Demonstrated** (approx N) |
| Crystallisation | yes | yes | yes | **Demonstrated** |
| Path formation | yes | yes | evaluated | **Not reached** (CS threshold) |
| Rest behaviour | yes | yes | yes | **Demonstrated** (relaxation) |
| Bistability | intended? | n/a | n/a | **Not established** |
| Hysteresis | storm has hyst. params | yes | not triggered | **Not established** for substrate |

### Overall
The architecture is **internally coherent at source level** and **partially exercised** at runtime. The session validates the **slow memory / depth hierarchy**, **region formation below STRAINED**, and **actuator crystallisation**, while leaving high-threshold consumers untested. Prior coherence language that equates “dependency graph exists” with “physically validated couplings” should be **narrowed**. With that narrowing, the prior cautious conclusion **survives independent scrutiny**.

---

## Evidence gaps blocking stronger conclusions
1. `field_summary` without `TensionManager.getTension()` and without region member chunk lists / age.  
2. No per-tick loaded SubstrateState census (exact T_global N).  
3. No isolable aspect on/off control experiment.  
4. No matched hysteresis input sweep; rest-only cannot prove bistability.  
5. Transport pairwise fluxes not logged (mass balance incomplete).  
6. Wraith/serpent spawn events not clearly telemetered as dedicated events.

## Output index
- `INDEPENDENT_RECONSTRUCTION_AUDIT.md` (this file)  
- `COUPLING_EDGE_AUDIT.csv`  
- `ASPECT_VECTOR_PHASE_AUDIT.csv`  
- `ASPECT_VECTOR_COUPLING_EVIDENCE.csv`  
- `GLOBAL_TENSION_AUDIT.jsonl`  
- `REGION_TRACK_ROBUSTNESS.csv`  
- `DORMANT_STATE_CAUSAL_AUDIT.csv`  
- `STRUCTURAL_RESISTANCE_RECONSTRUCTION.jsonl`  
- `REST_DYNAMICS_ANALYSIS.csv`  
- `BISTABILITY_HYSTERESIS_ASSESSMENT.md`  
- `INDEPENDENT_AUDIT_MANIFEST.txt`  
