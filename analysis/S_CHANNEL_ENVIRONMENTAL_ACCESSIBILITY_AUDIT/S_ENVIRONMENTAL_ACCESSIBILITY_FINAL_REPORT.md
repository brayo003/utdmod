# S_ENVIRONMENTAL_ACCESSIBILITY_FINAL_REPORT

**UTD-MARL — S-CHANNEL ENVIRONMENTAL ACCESSIBILITY AUDIT**
Deliverable §10.6. Read-only, additive, isolated. No Minecraft launch, no new gameplay, no
production changes, no parameter tuning. Corrections to the earlier audit are recorded **here**
only; the earlier audit's own files are untouched.

Machine outputs backing this report: `results/burst_ewma_accessibility.json`,
`results/joint_qualification.json`, `results/campaign_reconstruction.json`,
`results/marl_accessibility.json`. Companion deliverables: `S_ACTION_TO_IMPULSE_MAPPING.md`,
`S_BURST_EWMA_ACCESSIBILITY.md`, `S_QUALIFICATION_REACHABILITY.md`,
`S_EXISTING_CAMPAIGN_RECONSTRUCTION.md`, `S_MARL_ACCESSIBILITY_ANALYSIS.md`.

---

## 1. Executive findings

1. S formation is **mathematically reachable** and requires a **narrow, sustained per-step
   impulse band of ≈ [0.0114, 0.0397]** for **≥120 s without lapse**.
2. The band's upper edge is the **burst-EWMA ceiling (0.04)**; the lower edge is the
   **activation floor (A ≥ 0.08)**. This is an exact antagonism: too little input cannot raise A
   to the gate; too much makes burst exceed the ceiling.
3. The **dominant environmental action (mining)** sits **on or above** the ceiling (stone base
   0.042, amplified up to ~1.045), so it can **never** hold the conjunction — and its rate
   multiplier drives S **down** via `rateLoss`.
4. The only environmental inputs that fit the band are **(a) continuous same-chunk locomotion
   accumulated over the 5-tick window (≈0.015–0.022/step)** and **(b) dense forestry
   (0.015–0.025/event)** — neither is a sustained mechanic the substrate is designed around.
5. The archived campaign **never** satisfied the conjunction (0 of 7,862 snapshots; stability
   timer 0.000 s everywhere); S was **never formed**, and was occasionally **driven below
   neutral** by mining.
6. **MARL is *more* accessible than Java** on this question — because MARL HARVEST is a **flat
   0.042** with no rate multiplier, a 1-in-2…1-in-5 harvest rhythm forms S; Java cannot.

---

## 2. Verified S formation conditions (restated exactly)

Frozen source: [FieldDerivative.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/FieldDerivative.java),
[ParameterSet.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ParameterSet.java#L125-L144),
[SubstrateState.java]. All four terms of `dS`:

- `organizationBuild = sBuildGain·min(M/(1+M), D/(1+D))·stabilityFormationGate·coherenceGate·(1−S)`
- `recenter = −(S − 0.5)·sRecenterRate`, `sRecenterRate = 1/(6·3600/0.25) ≈ 1.16e-5` (≈6 h game time)
- `impulseLoss = sImpulseGain·max(0, impulse − 0.060)²` (instantaneous, per step)
- `rateLoss = sBurstGain·max(0, burst − 0.04)²` (EWMA, per step)

Reachability requires the conjunction
`A∈[0.08,1] ∧ M≥0.03 ∧ D≥0.05 ∧ burst<0.04` to hold unbroken for **120 s** (then the gate ramps
0→1 over 180 s). **Verified: 0.0114–0.0397 is the per-step impulse band that produces it.**

---

## 3. Burst-EWMA calculation (correct)

`α = dt/τ = 0.25/5.0 = 0.05`, half-life **3.378 s**. A single stone break (0.042) peaks the
EWMA at **0.0021** — *never* near the 0.04 threshold. Only a *sustained* ≥0.04/step input
reaches the ceiling (stone at 0.042/step: 60 steps = **15 s**; amplified mining: **1 step**).
Full tables in `S_BURST_EWMA_ACCESSIBILITY.md`.

---

## 4. Joint-qualification reachability

| per-step impulse | A steady | burst | conjunction |
|---|---|---|---|
| 0.0050 (below band) | 0.035 | 0.005 | fails (A<0.08) |
| **0.0114–0.0397 (band)** | 0.080–0.171 | <0.04 | **holds; S→0.729** |
| 0.0402 (above band) | 0.280 | 0.040 | fails (burst) |
| mining 0.042 + rate mult. | high | 0.08–0.29 | fails |

Mid-band run: conjunction first true at 90.5 s, gate opens at 210.5 s, **S_max = 0.729**,
continuity 609.5 s. Full details in `S_QUALIFICATION_REACHABILITY.md`.

---

## 5. Campaign reconstruction (summary)

Conjunction `0.00000` across all snapshots; stability timer 0.000 s; the best-A sample had
burst 0.836. MINING effective impulses up to **1.045** (rate multiplier up to **24.88×**).
Movement-only run: burst fine, A stuck at 0.038. Burst-EWMA replay matched recorded values
(max abs diff 0.049). Full detail in `S_EXISTING_CAMPAIGN_RECONSTRUCTION.md`.

---

## 6. Accessibility classification (spec §7)

**Category A — formation-compatible:** accumulated continuous **MOVEMENT** (≈0.015–0.022/step),
dense **FORESTRY** (0.015/0.025/event).
**Category B — formation-enabling but temporarily disruptive:** a mixed regime where a
formative baseline (movement) is briefly interrupted by mining (recovers after ≤ ~1 s).
**Category C — formation-disruptive:** **MINING** (base 0.042 ≥ ceiling; amplified far above),
high-rate mining, **PORTAL** (0.05) when sustained, boss **COMBAT** (0.2).
**Category D — insufficient evidence / neutral:** **DEEP_MINING** (0.0015), **EXPLORATION**
(0.0010), **BULK_BUILD / ENCHANT** (0.010, just below the band), **SLEEP** (relief only),
**THERMAL / HYDROLOGICAL** (no gameplay source).

**Three-way separation:**

| reachability sense | result |
|---|---|
| mathematically reachable | **yes** — band [0.0114, 0.0397] |
| reachable through *existing environmental inputs* | **conditionally yes** — only sustained locomotion / dense forestry (BOUNDED INFERENCE) |
| demonstrated in *archived gameplay* | **no** — 0 qualifying snapshots |

---

## 7. Reassessment of the earlier audit (spec §9 — corrections live here only)

1. **Test C "S INERT" is imprecise.** It merged two distinct phenomena:
   *lack of formation* (S staying at 0.5 because no gate opened) and *actual S damage*
   (S driven **below** 0.5 by `rateLoss`). The main campaign shows S min = 0.000 — that is
   **damage**, not inertness; the MARL continuous-harvest case shows S driven to **0.0005**.
   Correct label: **"S not formed (gate never opened) and, under mining burst, S actively
   eroded."**
2. **Test E's "S increase during inactivity" is recentring, not formation.** With the gate
   closed, `organizationBuild = 0`; only `recenter` moves S. The MARL idle trace (S 0→0.0114
   over 500 s) demonstrates this exactly. Formation requires `stabilityGate > 0`, which is
   impossible during inactivity.
3. **Do NOT compare the 0.042 stone impulse with the 0.04 EWMA threshold.** They are different
   quantities (instantaneous vs rate). A single 0.042 impulse produces an EWMA of **0.0021**.
4. **5 s EWMA recomputed with the real timestep/sequence** (`α=0.05`): stone-at-speed crosses
   0.04 after 15 s; a single stone break never does.
5. **JAR↔source provenance is UNRESOLVED.** `class_fingerprint_comparison =
   "COMPARISON_NOT_POSSIBLE"`, `provenance_complete = false`; the running JAR cannot be proven
   equivalent to the audited source from the archive. All source-derived claims in this audit
   hold *for the audited working tree*.

---

## 8. Recommended engineering decision (spec §11)

**Outcome 2 — Accessible only under restrictive conditions.**

The mechanism is *not* structurally inaccessible (Outcome 3): existing mechanics **can** feed
the band. But it is **not** environmentally accessible in practice (Outcome 1): the band is
**narrow**, **hard-capped at 0.04 by the burst EWMA**, and the action family the world actually
exercises (**mining**) is **structurally antagonistic** because of the rate multiplier.

**The exact conflict to surface to the owner (not a threshold change):**
> The substrate requires a per-step perturbation in **[0.0114, 0.0397]** to be sustained for
> 120 s. Every mining impulse is **≥ 0.042** and grows with sustained mining. The variable that
> S is meant to represent — *structural resistance accumulating under gentle, persistent load* —
> is therefore **inconsistent with the dominant load mechanic (discrete, escalating block
> breaking)**. Resolving this is a **design decision about what S represents**, e.g. whether
> mining should contribute to structural *formation* at all, or whether S is intended only for
> soft, continuous loads (footfall, growth, weather).

This audit does **not** recommend adjusting S thresholds, the burst EWMA, or the mining
impulses. It recommends an **owner-level decision** on the intended semantics of S before any
tuning is considered. If a decision is deferred, the mechanism should be documented as
*conditionally accessible — not reachable through the primary production action*.

---

## 9. Acceptance-criteria & evidence-limitation register

- All work read-only; no production file, no existing evidence modified. ✔
- Deliverables additive and isolated under `analysis/S_CHANNEL_ENVIRONMENTAL_ACCESSIBILITY_AUDIT/`. ✔
- No hypothetical input sequence presented as observed gameplay; every such sequence is labelled. ✔
- Every action traced to its implementation before any impulse claim. ✔
- All values tagged DIRECTLY OBSERVED / RECONSTRUCTED / BOUNDED INFERENCE / UNOBSERVABLE. ✔
- JAR provenance limitation carried forward (UNRESOLVED). ⚠ documented
- No claim that Python MARL faithfully represents Java (they differ materially — §1 of `S_MARL_ACCESSIBILITY_ANALYSIS.md`). ✔

---

## 10. Required final response (spec §13)

**(1) Can existing environmental actions produce the S formation conditions?**
Yes, but only under restrictive conditions. A sustained per-integration-step impulse in
**0.0114–0.0397** for **≥120 s** produces full formation (S→0.73). Existing mechanics that can
supply this are **continuous same-chunk locomotion** (accumulated ≈0.015–0.022/step) and
**dense forestry** (0.015–0.025/event). *(BOUNDED INFERENCE.)*

**(2) Which action / combination is compatible with formation?**
Sustained continuous **MOVEMENT** (locomotion accumulation) — possibly with **FORESTRY** — as
the formative baseline. Mining is **not** compatible. A mixed regime where movement holds the
band and mining only interrupts briefly is compatible if the interruptions are short.

**(3) Does the burst EWMA create an operational conflict?**
Yes — a **hard** one. The stability predicate needs `burst < 0.04`; a steady per-step impulse
≥ 0.04 forces `burst ≥ 0.04`. Since the A-floor needs ≥ 0.0114 and mining is ≥ 0.042, the
action that raises activation simultaneously breaches the ceiling.

**(4) Can the required conditions persist for 120 s?**
In principle yes (mid-band run held 609.5 s continuous), but it requires **unbroken** input in
the band; any lapse resets the stability timer to 0. No environmental action in the campaign
held it.

**(5) Did the archived campaign approach or achieve that state?**
It **approached but never achieved** it: conjunction 0 of 7,862 snapshots; stability timer
0.000 s everywhere; the best-A samples always had above-ceiling burst. S was never formed and
was occasionally eroded below neutral.

**(6) Can the current MARL environment generate it?**
Yes, **conditionally** — a HARVEST rhythm of ≈1-in-2…1-in-5 steps forms S (up to 0.98), because
MARL HARVEST is a flat 0.042 with no rate multiplier. Continuous harvest (every step) fails and
erodes S to ~0. Default 500-step episodes are too short for full formation.

**(7) Is the mechanism environmentally accessible, restrictive, inaccessible, or unresolved?**
**Restrictive** (Outcome 2) — accessible only under a narrow sustained-input regime that the
primary production action cannot supply.

**(8) What is the next justified engineering decision?**
An **owner-level design decision** on the semantics of S (what load it represents), because the
conflict is structural: the dominant load mechanic (mining) is incompatible with the band S
requires. Do **not** auto-tune thresholds. Options: (a) accept S as a soft-load-only variable;
(b) redefine how mining couples to S; (c) extend the MARL episode horizon and adopt the
1-in-2/1-in-3 harvest rhythm as the reference formation policy.
