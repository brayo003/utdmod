# Enhancement Candidate Comparison (Section J)

**Audit:** Section J — comparison matrix and recommendation.
**Basis:** deliverable 08 (`THIRD_PARTY_ENHANCEMENT_RESEARCH.md`), source-verified where noted.
**Type:** analysis only — no code imported, no binaries used.

Scoring: **5 = best fit / lowest risk/cost**, **0 = unusable for that dimension**. "Vanilla compatibility" = can condition *existing* vanilla mobs without replacing them. "Vanilla-AI conflict risk" is scored so **higher = lower risk**.

---

## 1. Comparison matrix

| Criterion | SmartBrainLib | Zombie Awareness | Improved Mobs | AI Improvements |
|---|---|---|---|---|
| **Vanilla compatibility (no replacement)** | 2 | **5** | **5** | **5** |
| **Fabric compatibility** | **5** (official 1.20.4 Fabric) | 4 (Fabric, but 1.20.1) | 4 (Fabric, but 1.20.1) | 0 (Forge/NeoForge only) |
| **Version compatibility (1.20.4)** | **5** (exact) | 2 (1.20.1; port) | 2 (1.20.1; port) | 2 (branch 1.18.2; NeoForge newer) |
| **Computational cost (lower cost = higher)** | 4 | 3 | 3 | **5** |
| **Modularity** | **5** | 3 | 3 | 4 |
| **Source quality** | **5** | 4 | 4 | 3 |
| **Reusability (extract code)** | 4 | 1 | 1 | **4** |
| **Licensing (permissive)** | 4 (MPL-2.0, file-level) | 0 (ARR) | 0 (ARR) | **5** (MIT, code only) |
| **Species coverage** | 2 (Brain entities only) | 4 | 4 | 4 |
| **Ease of UTD integration** | 2 | 2 | 1 | 2 |
| **Low risk of conflicting with vanilla AI (higher = lower risk)** | 3 | 3 | 2 | 3 |

**Per-dimension notes**
- **Vanilla compatibility:** only SBL replaces AI (Brain), scoring 2; the other three leave vanilla mobs intact.
- **Fabric / version:** SBL is the only exact 1.20.4 Fabric match. ZA/IM are Fabric but 1.20.1 (port needed). AI Improvements has no Fabric build at all.
- **Computational cost & modularity:** SBL and AI Improvements are the strongest; ZA adds world entities (scent nodes).
- **Licensing:** AI Improvements (MIT code) is the cleanest; SBL (MPL-2.0) is file-level copyleft; ZA/IM are ARR (**no reuse**).
- **Ease of UTD integration:** no candidate is a drop-in; all require some port/remap (Mojmap→Yarn), so all score low.

---

## 2. Recommendation (Section-J four items)

### 2.1 Best candidate to **study** (architecture)
**SmartBrainLib (1.20.4 branch).**
- Only exact Fabric 1.20.4 / Loader 0.15.10 match, MPL-2.0.
- Rich catalogue of modular behaviours, sensors, memories, group/sequential behaviours, schedules and navigation — directly relevant reading for "modular AI goals / minimal per-tick processing".
- Secondary study source: **Zombie Awareness** for a concrete **memory model (decaying nodes)** and **emergent group coordination** (ideas only — ARR).

### 2.2 Best candidate for **extracting reusable code**
- **AI Improvements (MIT, code only)** — its `FilterLayer`/`FilterNode` + `IEntityAiModifier`/`GenericRemove`/`FilteredRemove` + `FixedLookControl`/`FastTrig` design is the closest match to UTD's "select entities → condition them" model and is the only permissively-licensed candidate. Caveats: **no Fabric**, branch **1.18.2**, needs Mojmap→Yarn remap + loader port.
- **SmartBrainLib (MPL-2.0)** is the alternative if a **Fabric 1.20.4-native** class is required. MPL-2.0 is file-level copyleft: only modified MPL files must remain MPL-2.0/open. Still needs remapping.

### 2.3 Best candidate for **direct compatibility**
**NONE.**
- No candidate is a drop-in for UTD.
- SBL is drop-in *only* for entities using the Brain system (mixins limited to `MemoryTypesInvoker`/`SensorTypeInvoker`); it cannot condition arbitrary goal-based vanilla mobs.
- ZA and IM are **ARR**, target **1.20.1**, and need extra dependencies (CoroUtil / tenshilib).
- AI Improvements has **no Fabric** build.

### 2.4 Is a small custom UTD adapter preferable to adopting an entire mod?
**Yes — build a small custom UTD adapter.**
- Create a UTD-side "mob conditioning profile" layer inspired by AI Improvements' **filter → select → apply** pattern (MIT, safe to re-implement) and by SBL's **behaviour/sensor decomposition** (MPL-2.0, safe to adapt with licence compliance), while keeping UTD's lightweight `setTarget()` / navigation / attribute-modifier model.
- This is consistent with the **only existing precedent** in-repo: `api/example/CompanionCropGrowthAdapter` (read-only public API, bounded multiplier, fail-safe `NEUTRAL`).

---

## 3. Trade-offs

| Approach | Pros | Cons |
|---|---|---|
| **Adopt a whole mod** | Free feature set | AI replacement / substrate conflict; no 1.20.4 Fabric match; heavier per-tick cost (per-entity brains / scent entities); extra dependencies; ARR (ZA/IM) forbids adaptation |
| **Custom UTD adapter** | Preserves UTD design (per-chunk, 5-tick, vanilla-entity-compatible, no AI replacement); no version/loader/mapping churn; clean licensing | Small ongoing maintenance; no free feature set; must re-implement select patterns |

---

## 4. Findings (Section J)

1. **No candidate is directly compatible**; the choice is *what to study* and *what to re-implement*, not what to install.
2. **SBL is the study source; AI Improvements is the reuse source; both need Mojmap→Yarn remapping.**
3. **A small custom UTD adapter is preferred**, matching the in-repo `CompanionCropGrowthAdapter` precedent.
4. **Licensing gates reuse**: ARR candidates (ZA/IM) may be studied conceptually only.
