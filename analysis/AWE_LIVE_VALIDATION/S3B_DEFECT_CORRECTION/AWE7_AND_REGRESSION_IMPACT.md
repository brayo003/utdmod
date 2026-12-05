# S3-B Defect Correction: AWE-7 and Regression Impact Analysis

**Date:** 2026-12-05  
**Branch:** `defect-correction-baseline` @ `a63713e`  
**Purpose:** Assess impact of proposed corrections on AWE-7 reference digest and historical evidence compatibility.

---

## 1. AWE-7 Reference Overview

### 1.1 What AWE-7 Is
AWE-7 (Adopted Workstream 7) is the **canonical numerical reference** for the ecological/substrate system. It consists of:
- **Reference digest:** SHA-256 of concatenated headless test outputs (7 CSV files)
- **Headless test corpus:** Deterministic simulations of the substrate/ecology equations without Minecraft
- **Adoption criteria:** All M1–M5 milestones must verify against this digest before live campaign
- **Location:** `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/AWE7_REFERENCE/`

### 1.2 Current AWE-7 Status
| Item | Status |
|------|--------|
| AWE-7 reference digest | `analysis/AWE_LIVE_VALIDATION/AWE_LIVE_MANIFEST.sha256` |
| Headless verification | `./gradlew runOfflineVerification` → **PASSED** (7 CSVs) |
| Test count | 1,514 tests (0 failures) |
| Adopted for | WP1–WP7, M1–M5 closure |

---

## 2. Impact Assessment Per Correction

### D1 — Recovery Latency Wiring

| Aspect | Impact |
|--------|--------|
| **SuccessionModel equations** | **CHANGED** — `update()` now calls `recoveryQualified()` before `recover()`; latency gate added |
| **Headless test outputs** | **WILL CHANGE** — Recovery timing altered; degradation trajectories differ during sustained disturbance |
| **AWE-7 digest** | **MUST BE REGENERATED** — Numerical trajectories differ |
| **Historical evidence** | **PRESERVED** — Run 1 evidence is read-only; no world modification |
| **Deployed JAR compatibility** | **BREAKING** — New JAR required; old JAR cannot run corrected logic |

**Why intentional:** The latency gate is an **approved design decision** (FINAL_DESIGN_DECISIONS §2, SuccessionModel patch comment). The current headless corpus reflects the *defective* behavior (immediate recovery). The corrected behavior is the *intended* behavior.

**Migration path:** Regenerate AWE-7 reference after all corrections deployed and validated. Document the digest change with before/after comparison.

### D2 — H-Recurrence Deployment

| Aspect | Impact |
|--------|--------|
| **SuccessionModel equations** | **CHANGED** — Formulation B recurrence + gate now active in production (was in working tree only) |
| **Headless test outputs** | **WILL CHANGE** — H-gate suppresses recovery during sustained disturbance |
| **AWE-7 digest** | **MUST BE REGENERATED** — Combined with D1, changes degradation/recovery dynamics |
| **Historical evidence** | **PRESERVED** — Run 1 used deployed JAR without H-recurrence |
| **Deployed JAR compatibility** | **BREAKING** — Working tree has H-recurrence; deployed JAR does not |

**Why intentional:** Formulation B is the **approved recurrence** (FINAL_DESIGN_DECISIONS §4). The deployed JAR predates this decision. The working tree already contains the correct implementation.

### D3 — VisualPattern Exposure Correction

| Aspect | Impact |
|--------|--------|
| **VisualPattern equations** | **CHANGED** — `EXPOSURE_TARGET` values increased; `REFUGE_EXPOSURE_SUPPRESSION` reduced; biome factor added |
| **Headless test outputs** | **WILL CHANGE** — Surface exposure eligibility changes; visual counters differ |
| **AWE-7 digest** | **MUST BE REGENERATED** — VisualPattern is part of offline verification |
| **Historical evidence** | **PRESERVED** — Run 1 world unchanged; census data unchanged |
| **Biome compatibility** | **NEW TEST REQUIREMENT** — Must verify across dark forest, plains, forest, desert |

**Why intentional:** Current exposure targets are **demonstrably unreachable** in dark forest (mathematical proof in MATHEMATICAL_REACHABILITY_ANALYSIS §5). The correction makes the approved surface treatment reachable.

**Risk:** Over-correction could cause exposure in healthy regions. Mitigated by L1 tests (D3-L1-03: healthy region must not expose) and L5 live validation (D3-L5-03).

### D4 — Disturbance Energy Telemetry Alignment

| Aspect | Impact |
|--------|--------|
| **Production equations** | **UNCHANGED** — Energy accounting identical; only semantic telemetry labels change |
| **Headless test outputs** | **UNCHANGED** — Offline verification uses energy values, not telemetry labels |
| **AWE-7 digest** | **UNCHANGED** — No numerical impact |
| **Historical evidence** | **PRESERVED** — Run 1 semantic.jsonl preserved as-is |
| **Observability** | **IMPROVED** — Telemetry now matches energy accounting |

**Why intentional:** Pure observability fix. No behavioral change.

### D5 — Ecological Stability Ratchet Fix

| Aspect | Impact |
|--------|--------|
| **SuccessionModel equations** | **CHANGED** — Stability update modified (Option A: substrate-coupled; Option B: decay to baseline) |
| **Headless test outputs** | **WILL CHANGE** — Stability trajectories differ; per-tree damage no longer decays |
| **AWE-7 digest** | **MUST BE REGENERATED** — Stability is a core progression variable |
| **Historical evidence** | **PRESERVED** — Run 1 final stability=0.9989 unchanged |
| **Architectural consistency** | **IMPROVED** — Stability now coupled to substrate S (Option A) or bounded (Option B) |

**Why intentional:** WP7 explicitly identified the stability ratchet as an S3-B defect. The ratchet causes per-tree damage to halve (0.1167 → 0.0667), making repeated disturbance progressively less effective — contrary to approved ecology.

**Option A preferred:** Couples stability to substrate S (structural resistance), creating architectural unity.
**Option B fallback:** Adds decay toward baseline (0.5) during quiet periods; simpler, testable.

### D6 — Policy Routing Fix (Rule R)

| Aspect | Impact |
|--------|--------|
| **RegionEcologyManager logic** | **CHANGED** — Rule R now respects authoritative local state over blended effectiveStage |
| **Headless test outputs** | **MAY CHANGE** — Surface routing differs when local degraded but blended recovery |
| **AWE-7 digest** | **MAY CHANGE** — If headless tests cover this scenario |
| **Historical evidence** | **PRESERVED** — Run 1 region was RECOVERY with local DEGRADED; visual_restored incremented |
| **Correctness** | **RESTORED** — Local degraded units no longer misrouted to recovery by neighbour averaging |

**Why intentional:** Rule R as implemented allows a genuinely degraded unit to be "healed" by healthier neighbours — violating the documented principle that "a genuinely recovering unit is not re-presented as degradation" (and vice versa).

---

## 3. Combined Digest Impact

### 3.1 AWE-7 Regeneration Required

**All corrections that change production equations (D1, D2, D3, D5) will alter the AWE-7 reference digest.** The combined effect is non-linear due to interactions:

| Correction | Digest Change | Magnitude |
|------------|---------------|-----------|
| D1 (latency) | Recovery trajectories | High |
| D2 (H-recurrence) | Degradation accumulation | High |
| D3 (exposure) | Visual counters | Medium |
| D5 (stability) | Damage per tree, recovery speed | High |
| D6 (policy) | Surface routing in edge cases | Low |

**Total digest change: SIGNIFICANT** — New reference must be generated and adopted.

### 3.2 Regeneration Procedure

1. **Deploy all corrections** to working tree
2. **Rebuild JAR** (`./gradlew build`)
3. **Run offline verification** (`./gradlew runOfflineVerification`)
4. **Capture 7 CSV outputs** from `build/offline_verification/`
5. **Generate new manifest** (`sha256sum *.csv > AWE_LIVE_MANIFEST.sha256`)
6. **Compare with old manifest** — document every changed value with root cause
7. **Archive old reference** as `AWE7_REFERENCE_v1/`
8. **Install new reference** as `AWE7_REFERENCE_v2/`
9. **Update `AWE_LIVE_MANIFEST.sha256`** in repository
10. **Owner ratification** of new reference

### 3.3 Historical Compatibility

| Evidence | Compatibility | Action |
|----------|---------------|--------|
| Run 1 world (`world_run1_s3b`) | **READ-ONLY** — Never modified | Preserve as `CAMPAIGN_EVIDENCE/S3-B/` |
| Run 1 semantic telemetry | **READ-ONLY** — 137 MB preserved | Preserve |
| Run 1 census JSONs | **READ-ONLY** | Preserve |
| Run 1 screenshots | **READ-ONLY** | Preserve |
| Deployed JAR (session-01) | **PRESERVED** as `.bak-pre-run1` | Preserve |
| `FINAL_DESIGN_DECISIONS.md` | **UNCHANGED** — design record | Preserve |
| `OWNER_APPROVAL_RECORD.md` | **UNCHANGED** — decisions | Preserve |
| WP1–WP7 headless corpus | **REGENERATED** with new digest | Archive v1, adopt v2 |
| `AWE_LIVE_MANIFEST.sha256` | **UPDATED** to v2 digest | Commit new manifest |

---

## 4. Regression Test Requirements

### 4.1 Must Remain Byte-Identical (Zero Tolerance)

| Test | Expected Output | Tolerance |
|------|-----------------|-----------|
| `SuccessionState` NBT round-trip (legacy schema) | Identical field values | Exact |
| `LocalEcologyState` NBT round-trip (legacy schema) | Identical field values | Exact |
| `DisturbanceInterpreter.interpret()` with same counters | Identical `Breakdown` | Exact |
| `VisualPattern.intactnessField()` same seed/coords | Identical double | Exact (deterministic hash) |
| `VisualPattern.refugeField()` same seed/coords | Identical double | Exact |
| `ChunkTensionManager.addForestryTension()` same inputs | Identical `AppliedImpulse` | Exact |
| `ParameterSet.runtime()` defaults | Identical values | Exact |

### 4.2 Expected Numerical Changes (Documented)

| Test | Old Behavior | New Behavior | Root Cause |
|------|--------------|--------------|------------|
| Sustained forestry degradation (100 ticks) | D peaks ~2.0, recovers immediately | D accumulates to ≥3.0, no recovery during cutting | D1 + D2 |
| Recovery onset after 1 tree | Immediate (next quiet step) | ~330 ticks later | D1 |
| Recovery onset after SEVERELY_DEGRADED | Immediate | ~1,300 ticks later | D1 |
| Per-tree damage at S=0.9989 | 0.0667 | 0.1167 (S≈0.5) | D5 |
| Stability after 100 quiet steps | 0.9989 | ~0.5 (Option B) or substrate-coupled (Option A) | D5 |
| Dark forest severity 2 exposure | 0 columns | ~25 columns (with biome factor) | D3 |
| Local degraded in RECOVERY region | Routed to recovery (visual_restored) | Routed to severity 2 (visual_exposed) | D6 |

### 4.3 Headless Test Corpus Updates

The 7 CSV files from `runOfflineVerification` will change. Each must be documented:

| CSV | Expected Changes |
|-----|------------------|
| `succession_trajectory.csv` | Degradation/recovery curves; latency visible |
| `substrate_fields.csv` | Unchanged (substrate equations untouched) |
| `visual_counters.csv` | Exposure/thinning counts increase |
| `region_policy.csv` | Policy transitions may shift timing |
| `disturbance_accounting.csv` | Unchanged (energy accounting same) |
| `h_recurrence.csv` | H values now match Formulation B |
| `stability_trajectory.csv` | No ratchet; stability bounded |

---

## 5. Implementation Sequence Impact on AWE-7

### 5.1 Phased Regeneration

| Phase | Corrections | AWE-7 Action |
|-------|-------------|--------------|
| 1 | D2 (deploy working tree H-recurrence) | Regenerate — H-recurrence now active |
| 2 | D5 (stability fix) | Regenerate — stability trajectories change |
| 3 | D1 (latency wiring + clock unify) | Regenerate — recovery timing changes |
| 4 | D3 (exposure + biome) | Regenerate — visual counters change |
| 5 | D6 (policy routing) | Verify — may not change digest |
| 6 | D4 (telemetry alignment) | No regeneration — no numerical change |

**Alternative:** Single regeneration after all corrections deployed (simpler, but harder to isolate issues).

### 5.2 Owner Decisions Required for AWE-7

| Decision | Options | Recommendation |
|----------|---------|----------------|
| Stability fix variant | Option A (substrate-coupled) vs Option B (decay to baseline) | Option A — architecturally superior; Option B — simpler, lower risk |
| Biome factor values | Exact multipliers per biome | Start conservative (dark_forest=1.3); calibrate in live |
| Regeneration strategy | Phased vs single | Single after all corrections — cleaner audit trail |
| Legacy schema migration | Test with pre-correction saves | Required for L2 tests |

---

## 6. Risk Mitigation

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| AWE-7 digest change breaks downstream tools | Medium | High | Document exact changes; provide migration script |
| Stability fix Option A introduces substrate coupling bugs | Low | Medium | L1 tests for `getSubstrateStructuralResistance()` mock; Option B fallback |
| Biome detection fails in edge cases (modded biomes) | Low | Low | Default factor 1.0; log unknown biome |
| Clock unification breaks region/local sync | Medium | High | L3 replay tests with mixed clock scenarios; verify `world.getTime()` monotonic |
| H-recurrence + latency double-suppresses recovery | Low | Medium | L1 tests for combined gates; verify recovery still starts post-cessation |
| VisualPattern change causes exposure in healthy regions | Low | High | L1 test D3-L1-03 (healthy region must not expose); L5 test D3-L5-03 |

---

## 7. Summary

| Item | Status |
|------|--------|
| AWE-7 reference digest | **WILL CHANGE** — must be regenerated and ratified |
| Historical Run 1 evidence | **PRESERVED** — read-only, never modified |
| Deployed JAR (session-01) | **PRESERVED** as `.bak-pre-run1` |
| WP1–WP7 headless corpus | **REGENERATED** as v2 |
| `FINAL_DESIGN_DECISIONS.md` | **UNCHANGED** |
| `OWNER_APPROVAL_RECORD.md` | **UNCHANGED** |
| Regression tests L1–L4 | **NEW** — must pass before L5 |
| Live validation L5 | **REQUIRES OWNER AUTHORIZATION** |

**No correction weakens existing acceptance criteria.** All changes restore consistency with approved design (FINAL_DESIGN_DECISIONS, WP1–WP7, M1–M5). The AWE-7 digest change is an **intentional correction of the reference to match the approved architecture**, not a weakening of standards.