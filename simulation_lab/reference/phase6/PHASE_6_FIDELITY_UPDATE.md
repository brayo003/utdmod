# PHASE 6 FIDELITY UPDATE

**Purpose:** update the Phase 5 mechanism-level fidelity matrix with Phase 6 evidence, without
inflating any classification. Phase 5 classes are preserved unless new executed evidence genuinely
changes the regime covered.

Classification vocabulary (unchanged from Phase 5): `EXACT`, `PARTIAL`, `REFERENCE_ONLY`, `MISSING`,
`NOT_VERIFIED`, `INVALID`.

**Evidence classes:** CLASS A = headless production-reference execution; LIVE = historical
Minecraft telemetry; SOURCE = direct production inspection; UNIT = JVM unit/regression test.
Classifications below state which evidence supports them.

---

## 1. Changes to the Phase 5 matrix

| Mechanism | Phase 5 class | Phase 6 delta | New class | Basis |
|---|---|---|---|---|
| Field dynamics (coupled A/M/D/B/S) | EXACT | No equation change; parity re-run after contract refresh | **EXACT** (unchanged) | CLASS A: 28/28 parity, ≤ `8.2e-15` |
| Activation | EXACT | No change | **EXACT** | CLASS A |
| Memory | EXACT | Config mapping added; defaults identical | **EXACT** (equation) | CLASS A parity; mapping covered by UNIT |
| Depth | EXACT | Corrected 3×3 experiment; bound clarified | **EXACT** (equation/short horizon) | CLASS A; saturation still not exhausted |
| Structural resistance S | EXACT | Reachability re-tested at live-like rates | **EXACT** (equation); reachability remains PARTIAL | CLASS A + LIVE |
| Transport | EXACT | No change | **EXACT** | CLASS A |
| Regional coupling (Moore baseline target) | EXACT (local) | No change | **EXACT** (local) | CLASS A |
| Aspect contributions | EXACT | No change | **EXACT** | CLASS A |
| Modal integration | EXACT | No change | **EXACT** | CLASS A |
| Global tension aggregation | EXACT (sampled) | No change | **EXACT** (sampled) | CLASS A |
| Region formation | PARTIAL | Identity contract added and unit/parity tested | **PARTIAL** (identity semantics improved) | CLASS A + UNIT; live refresh not run |
| Region lifecycle (merge/split/disappear/reform) | PARTIAL | Lifecycle/ecology/player keys now stable; split/merge semantics defined | **PARTIAL** (closer to EXACT; composition not run) | SOURCE + UNIT; LIVE not executed |
| Region identity across refresh | not present | New mechanism, additive `identityId` | **PARTIAL** | UNIT + CLASS A id parity; live cross-refresh pending |
| Path numerical decisions | PARTIAL | Live non-eligibility quantified | **PARTIAL** | CLASS A + LIVE |
| Path persistence | PARTIAL | No change | **PARTIAL** | Phase 3C |
| Actuator decisions | PARTIAL | Accounting defect fixed; parity unchanged | **PARTIAL** | CLASS A + UNIT |
| Event input magnitudes | PARTIAL | No change | **PARTIAL** | Phase 2 + CLASS A |
| Event registration (Fabric callbacks) | MISSING | Not executed | **MISSING** | Requires live |
| Persistence codecs (NBT) | PARTIAL | No change | **PARTIAL** | Phase 3C |
| Real save-file I/O | MISSING | Not executed | **MISSING** | Requires live |
| World mutation (blocks/entities) | MISSING | Not executed | **MISSING** | CLASS D excluded |
| Production telemetry | MISSING (in oracle) | Accounting/provenance/cover-sheet defects fixed and unit-tested; still no live artifact | **PARTIAL** (implementation) / **MISSING** (live artifact) | UNIT; LIVE not executed |
| Experiment orchestration | PARTIAL | Corrected geometry/schedule experiments run | **PARTIAL** | CLASS A |
| Measurement extraction | PARTIAL | Region identity column added; provenance fallback fixed | **PARTIAL** | CLASS A + UNIT |
| Initialization / state restoration | PARTIAL | No change | **PARTIAL** | Phase 5 |
| Parameter override isolation | EXACT | No change | **EXACT** | Phase 5 |
| Config→parameter connectivity | not classified | Two Memory keys connected; inert cluster documented | **PARTIAL** | SOURCE + UNIT; live tuning not run |
| Determinism | EXACT (trajectory) | Repeat runs byte-identical | **EXACT** | CLASS A |
| Insertion-order invariance | EXACT | No change | **EXACT** | Phase 5 |
| Source contract enforcement | EXACT | Explicit refresh exercised and recorded | **EXACT** | CLASS A contract check |

---

## 2. Mechanism-by-mechanism notes

### 2.1 Region formation / lifecycle / identity

Phase 5 marked formation and lifecycle PARTIAL because they were verified in a separate harness,
not composed with field dynamics. Phase 6 does **not** change that composition gap. What it changes
is the *key*: region aggregates are correct, but lifecycle/ecology/player state previously keyed on
an identifier reassigned every refresh.

Phase 6 evidence:

- `RegionIdentityTest` proves the legacy constructor keeps `identityId == id` and that identity is
  independent of the ephemeral id.
- `verifyPhase3Regions` still passes 13 fixtures / 441 comparisons / 0 failures, including the 1..N
  id assertions.
- Live `corrected_region_timeline.jsonl` demonstrates that refreshes do occur and that a region can
  appear/disappear, so stable identity matters.

It does **not** prove live inheritance across a split/merge. Therefore PARTIAL, not EXACT.

### 2.2 Structural resistance S

The equation remains EXACT. Reachability is a separate axis:

- CLASS A: `P6_stable_band_all_cells` reaches `S = 0.991889` with a `2914.25 s` qualification timer.
- CLASS A: all realistic live-like arms stay at neutral `S = 0.5`.
- LIVE: historical max `S = 0.5`, stability timer 0.

So the mechanism works and is reachable under a synthetic sub-burst schedule, but ordinary live play
did not reach it. That is a gameplay-distribution finding, not an equation-fidelity loss.

### 2.3 Production telemetry

This is deliberately split:

- **Implementation fidelity** improves from MISSING-in-oracle to PARTIAL: the double-count, provenance
  fallback and cover-sheet semantics are fixed; `ExperimentLoggerAccountingTest` exercises the
  accounting contract.
- **Live artifact fidelity** remains MISSING: no Phase 6 session produced a real cover sheet or
  summary, so the end-to-end live path is unverified.

Do not cite "telemetry EXACT" anywhere.

### 2.4 Config→parameter connectivity

Phase 5 did not have a row for this; F14 implicitly relied on the documented keys. Phase 6 adds the
row as PARTIAL: source read sites are established (`analysis/FACTOR_READ_SITES.md`) and the fixed
mapping is unit-tested, but the live tuning effect was not observed.

### 2.5 Experiment design as a fidelity issue

Phase 5 F04 executed four arms as 1×1 despite a binding 3×3 pre-registration. Phase 6 repeats the
correct geometry. This is an **experiment-design** correction; it does not change production
fidelity, but it changes which conclusions the Phase 6 report is entitled to draw:

- 3×3 growth shows strong spatial dilution (`D/dynamicCapacity ≤ 0.0077`).
- The 1×1 `D = 2.042594` figure is not evidence of a production saturation defect.
- Erosion half-life on the corrected geometry is `1443.97 s`, `r² = 1.0`.

---

## 3. What remains outside the verified architecture

| Area | Class | Why Phase 6 cannot upgrade it |
|---|---|---|
| Live Fabric event dispatch | MISSING | No Minecraft launch |
| Real save-file I/O | MISSING | Not exercised |
| World mutation / CLASS D | MISSING | Explicitly excluded |
| Region ecology activation | MISSING / designed-off | Registration disabled; authorization required |
| Live region cross-refresh identity | PARTIAL | Requires a live session with splits/merges |
| Live S reachability | PARTIAL | Requires authorized live activity campaign |
| Live path eligibility & mutation | PARTIAL | Requires authorized live movement campaign |
| Forestry-specific attribution | NOT_VERIFIED | Historical session mixed inputs |

---

## 4. Fidelity verdict

**Core field dynamics remain EXACT. Region, path, actuator and orchestration mechanisms remain
PARTIAL with improved identity/measurement semantics. Live-server mechanisms remain MISSING.**

Phase 6 raised confidence in:

1. region identity as a stable key (unit + parity),
2. parameter reachability documentation (source),
3. telemetry accounting/provenance semantics (unit),

and did **not** upgrade any live mechanism, any world-mutation claim, or any gameplay conclusion.

The matrix still authorizes field-dynamics and orchestration arguments within their verified regimes.
It still blocks claims that depend on live dispatch, save I/O, world mutation or ecology activation.
