# UTD PROJECT STATE AND AGENT-EXPERIMENT READINESS AUDIT

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Date:** 2026-12-09
**Artifact type:** READ-ONLY AUDIT. Additive. This is the only file created.
**Authority:** the frozen substrate [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py) (sha256 `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5`) remains the reference implementation.

> **Execution boundaries honoured.** No new substrate trajectory was run; no interpreter experiment was run; Minecraft was not launched; no agent was trained or executed; no substrate equation, coefficient, threshold, update order, script or result was modified; N1/N2/N3 specifications were not altered; Git state was not changed; no existing artifact was deleted, overwritten, renamed or regenerated. Everything below is derived by inspecting source, documentation, logs and completed outputs.
>
> **Evidence discipline.** Claims are tagged: `[SRC]` read in source; `[ART]` read in a completed result artifact; `[DOC]` read in a governing document; `[INFER]` reasoned. Where a required robustness output is absent, that is stated explicitly rather than substituted.

---

## 0. Executive verdict

1. **The reported P-only figure is verified but is degenerate for its intended purpose.** The "99.8%" is the mean of the *primary* repeated grouped 5-fold CV accuracy, `0.997872` → **0.9979** (`[ART]` `scripts/n1d_ae_interpreter_results.json` §`phase_CD_interpreter.primary_repeated_grouped_cv.per_model_accuracy.P.mean`). It **is** genuinely held-out and leakage-guarded. However it is **interpreter-dependent** (a weaker permitted interpreter drops P-only to `0.778`) and is explained by an **incomplete-matching present-state residual**, not by leakage and not by a legitimate conditional-information result.

2. **The AE comparison is conclusive for its narrow statement and invalid for the broad D2 claim.** Across every permitted interpreter, activationExposure (AE) **never adds** and sometimes *subtracts* (`Δ_AE = +0.0000` primary; `−0.0697` under nearest-centroid). So: **`NO AE ADVANTAGE DEMONSTRATED`** is upheld. But the design cannot answer the intended D2 question because the class labels are already decodable from present-state activation residual (`[ART]` D2 feasibility, F-3 not cleared: Spearman(AE, residual activation) ≈ 0.997).

3. **N1 exists as a frozen specification; N2 and N3 do not exist as specifications at all.** N1 has a full pre-registered spec with acceptance criteria AC-N1-A…AC-N1-V (`[DOC]` [PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md#L385-L391)). N2 and N3 appear **only as taxonomy labels** inside the Phase-9 audit (`[DOC]` [PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md#L136-L145)). **The missing documents are identified in §2; their contents are not fabricated.**

4. **The repository does not define an authoritative agent-integration milestone.** The last-authorized direction is the N1-D Stage-2 / confirmatory-D2 gate, which is **NOT AUTHORIZED** (`[DOC]` [PHASE_N1D_PART14_DECISION_SIGNOFF.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_PART14_DECISION_SIGNOFF.md)). No document anywhere names an "agent integration" or "agent-utilisation" milestone with acceptance criteria.

5. **Agent integration is technically READY on the Python path and BLOCKED on the live/Minecraft path.** A frozen-substrate MARL environment and a custom PPO implementation already exist; read/inject/repeat/determinism all work at code level without touching substrate equations. The Java companion API exists but is server-thread-only with no third-party integration and Minecraft launch is unauthorized.

6. **The immediate next task is to *define* the missing agent-integration milestone and produce a minimal, authorized integration smoke test** (§7). This is blocked today only by the absence of an authorizing specification — not by any interface, computational or substrate obstacle.

---

## 1. P-only / AE result verification

### 1.1 What was tested

The artifact is an **exploratory D2-like interpreter test** over the *already-generated* D2 feasibility dataset (188 records from 94 jointly-qualifying matched pairs; 17 independent schedule groups). Source: [analyze_n1d_ae_interpreter.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/analyze_n1d_ae_interpreter.py) and its results report [PHASE_N1D_AE_INTERPRETER_FEASIBILITY_RESULTS.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_AE_INTERPRETER_FEASIBILITY_RESULTS.md). Labels are pair member roles: A = early intake `[0,h)`, B = late intake `[D-h,D)`.

### 1.2 Verification of the figures (`[ART]` `n1d_ae_interpreter_results.json`)

| Quantity | Reported | Verified value | Location |
|---|---|---|---|
| Records / groups / classes | — | 188 / 17 / {0:94, 1:94} | `phase_CD_interpreter` |
| **Primary P-only accuracy** | ~99.8% | **0.997872** (min 0.9787, max 1.000, 10 repeats) | `primary_repeated_grouped_cv.per_model_accuracy.P` |
| Primary P+AE accuracy | ≈ same | 0.997872 | `…P_AE` |
| **Δ_AE (primary)** | ≈ 0 | **+0.0000** (all 10 repeats) | `delta_AE_accuracy` |
| Selected interpreters | — | logistic ×49, knn3 ×1 | `interpreter_selection_counts` |
| P+residual accuracy | — | 0.999468 (`Δ_res = +0.0016`) | `…P_res` |
| P+AE+residual accuracy | — | 0.998936 (`Δ_AE+res = +0.0011`) | `…P_AE_res` |

Robustness (fixed interpreter, pooled held-out, 10 repeats):

| Interpreter | P-only acc | Δ_AE | Δ_res |
|---|---|---|---|
| nearest_centroid | 0.7782 | **−0.0697** | +0.1144 |
| knn3 | 0.9915 | −0.0011 | +0.0085 |
| logistic | 1.0000 | +0.0000 | −0.0005 |

(Source: same JSON, `phase_CD_interpreter.interpreter_robustness`.)

### 1.3 Point-by-point determination

1. **Genuinely held-out?** YES. Models are evaluated on folds excluded from fitting; interpreter selection is done on an inner grouped CV over the *training* slice only; the reported mean is over 10 repeats. `[SRC]` `analyze_n1d_ae_interpreter.py` `_select_interp` / `_cv_eval` / `_grouped_assign`.
2. **Partitioning prevents leakage?** YES at the level implemented: partitions are grouped by the independent schedule tuple `(h_frac, amp)`, so both members of a pair stay on the same side, and no pair crosses the split. `[SRC]` grouping is `groups.append((round(h_frac,3), round(amp,3)))`. **But** the effective number of *independent groups is only 17*, so held-out folds carry 3–4 groups each — a very small, high-variance generalisation base.
3. **Independent experimental unit?** The correct unit is the **matched pair / schedule**, NOT the record. There are **17** independent units, not 188. `[ART]` `phase_CD_interpreter.n_groups = 17`.
4. **Survives every robustness check?** PARTIALLY. Under a fixed *linear* interpreter (logistic) the near-ceiling holds; under a fixed *weak* interpreter (nearest-centroid) P-only collapses to 0.778. The near-ceiling is therefore **not a property of the data alone** — it is a property of the separable linear boundary that logistic finds. No human-independent robustness output beyond these three fixed interpreters is present, and there is **no pre-registered significance test** (the design is explicitly exploratory).
5. **Legitimate present-state distinction, confound, generation signature or leakage?** It is a **present-state residual effect**, i.e. an **incomplete-matching confound**, not leakage. The matching tolerance (`tau_cell = 0.10`) leaves the activation fields of the two members measurably different; member role (A/B) is close to a deterministic function of that residual, and the residual is a *present-state* (P) quantity. This is exactly the F-3 confound flagged in [PHASE_N1D_D2_FEASIBILITY_RESULTS.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_D2_FEASIBILITY_RESULTS.md) (Pearson 0.995 / Spearman 0.997 between AE and residual activation; F-3 "NOT CLEARED"). It is **not** an index/generation artefact and **not** leakage.
6. **Does P+AE genuinely add nothing beyond P?** YES — and this is the genuine, robust part of the finding. AE is never positive under any permitted interpreter, and the only positive channel is `residual activation`. `[ART]` primary `Δ_AE = 0.0000`; `[ART]` nearest-centroid `Δ_AE = −0.0697`. Because AE is near-collinear with the residual present-state activation, it is *structurally incapable* of adding beyond P here.
7. **Do the tested classes/schedules support the intended D2 conclusion?** NO. The tested contrast is one history family (F1 recency: early vs late placement) collapsed across 21 schedules of which only 17 contribute. The AE channel is narrow (only `activationExposure` populates the window; window `L∈{290,…,340}`). This is a feasibility probe, not a test of the four families F1–F4 defined in `[DOC]` `check.txt`.
8. **Conclusive / provisional / invalidated?** **Conclusive for the narrow statement** ("no extractable AE advantage under this design"); **degenerate/inconclusive for the intended D2 claim** (the design cannot separate conditional historical information from residual present-state matching error).

### 1.4 Explicit distinction

- **What the data demonstrate:** (a) the reported P-only mean 0.9979 is correctly computed and held-out; (b) adding AE never helps and sometimes hurts; (c) the only positive signal is residual activation; (d) the effective independent sample is 17 groups.
- **What the data suggest:** the F1-recency class is decodable from a present-state residual, so the matching precision — not the substrate's memory — dominates the test.
- **What remains untested:** history families F2/F3/F4; any non-collinear history representation; any interpreter outside the permitted five; any pre-registered significance procedure.
- **What cannot be concluded:** that `I(X; history | P) = 0`; that AE carries no conditional information in general; that N1-D is resolved; that the substrate lacks memory; that an agent would or would not benefit.

> **Do not describe this as a final scientific finding.** It is a valid **negative for one design** whose degeneracy was foreseeable (cf. `[DOC]` v2 decision rule: "P-only already separates ⇒ X redundant for this task (valid negative)").

---

## 2. Original N1 / N2 / N3 objective reconstruction

### 2.1 N1 — *located*, frozen specification exists

- **Document:** [PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md) (v1.2, frozen). Result: [PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md).
- **Objective:** measure whether the substrate's fields carry information recoverable by an *interpreter instrument* within a declared observation boundary, across four tracks:
  - **N1-A** — memory-field source information;
  - **N1-B** — joint-field incremental information;
  - **N1-C** — neighbourhood/context information;
  - **N1-D** — temporal/historical information (accumulators).
- **Required experiments & acceptance criteria** (`[DOC]` lines 385–391): each track has an explicit criterion; verdict PASS only if all hold, `INCONCLUSIVE` reserved for genuinely unevaluable cases; `AC-N1-V` is the validity precondition (port identity at `0.0`, thresholds/impulse unchanged, deterministic digest reproduced, no hidden truth supplied).
- **Completed:** N1-A FAIL, N1-B PASS, N1-C PASS (amplitude-qualified), N1-D **INCONCLUSIVE** (zero valid matched pairs), AC-N1-V PASS (`[DOC]` report verdict summary).
- **Outstanding:** N1-D only.
- **Prerequisite for agent integration?** NO.
- **Prerequisite for agent utility?** NO.

### 2.2 N2 — *not located as a specification; defined only as a taxonomy label*

- **Missing document:** there is **no** `PHASE_N2_*` specification. Verified: `Glob PHASE_N2*` / `*N2*` returns no specification file.
- **Where N2 is actually defined:** [PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md) §3.3 (line 141), §3.5 mechanism **M3** (lines 174–177), §4.1 (line 202), §5.2 (line 243).
- **Objective (as a category):** **multi-field non-separability** — a receiver-visible readout that depends on the *joint* distribution of ≥2 fields (e.g. `organisation = min(M/(1+M), D/(1+D))`), not reducible to a sum of per-field terms.
- **Hypothesis:** two configurations with equal `ΣM` and `ΣD` but different joint (M,D) structure produce different achievable reward.
- **Required experiments / acceptance criteria:** **not specified** in any standalone document. The generic mechanism acceptance route would be the NRAC (§4.1) + the M3 ablation (lines 175–177).
- **Completed:** none. `[DOC]` RESUMPTION Part 13.8 line 856: "N2 (joint-field) … **NOT TESTED**".
- **Outstanding:** everything.
- **Prerequisite for agent integration?** NO. **Prerequisite for agent utility?** NO (it is an alternative *mechanism*, not a gate).

### 2.3 N3 — *not located as a specification; defined only as a taxonomy label*

- **Missing document:** there is **no** `PHASE_N3_*` specification.
- **Where N3 is actually defined:** Phase-9 audit §3.3 (line 142), §3.5 mechanism **M4** (lines 179–183), §5.3 (line 262).
- **Objective:** **history dependence / non-Markov** behaviour carried by the hidden accumulators `h = (memTimer, stabTimer, burst, aExp, fExp, extent)`.
- **Key structural constraint (verbatim intent, `[DOC]` line 183 & 262):** exploiting M4 "**requires a memory-bearing receiver**; with the frozen **memoryless** scripted receivers it is unobservable … reserved for any future trained phase."
- **Required experiments / acceptance criteria:** none specified; subsumed by whatever receiver experiment is later authorized.
- **Completed:** none. `[DOC]` line 856: "N3 (history) … **NOT TESTED**".
- **Prerequisite for agent integration?** NO — the reverse is true: **N3 requires an agent** (a memory-bearing receiver) to be testable at all.
- **Prerequisite for agent utility?** NO.

### 2.4 Differences between the original specifications and the work actually performed

| Phase | Original specification says | Work actually performed | Difference |
|---|---|---|---|
| N1-D | Held-out paired-accuracy gain; one of three pre-registered outcomes; Markov baseline **measured**, not assumed (`AC-N1-D`, line 390) | Pilot → F1 refinement → D2 feasibility → AE interpreter; N1-D still **INCONCLUSIVE** (zero valid pairs at `tol=0.10`) | The formal AC-N1-D test was **never run to a verdict**; the AE-interpreter test is an *exploratory* surrogate, not AC-N1-D |
| N2 | A mechanism category with an NRAC route | Nothing | No spec, no experiment |
| N3 | A mechanism category requiring a memory-bearing receiver | Nothing | No spec; blocked on the very agent capability this audit is scoping |

---

## 3. Current research milestone

### 3.1 Milestone status table

| Workstream | Original objective | Current evidence | Status | Remaining gate |
|---|---|---|---|---|
| **N1 substrate characterisation** | Whether fields carry interpreter-recoverable information (tracks A–D) | A FAIL, B PASS, C PASS (amp-qualified), D INCONCLUSIVE, AC-N1-V PASS `[DOC]` report | **PARTIAL** — 3/4 tracks resolved | N1-D disposition |
| **N1-D historical-information** | Measure conditional historical information `Δ = acc(P∪X) − acc(P)` | Pilot 0 valid pairs; F1 partially positive but confound not cleared; D2 feasibility F-3 not cleared; AE interpreter `NO AE ADVANTAGE` `[ART]` | **UNRESOLVED / INCONCLUSIVE** | A design yielding matched pairs with a surviving, non-collinear AE channel — **NOT AUTHORIZED** |
| **N2** | Multi-field non-separability readout | none; label only `[DOC]` line 856 | **NOT DEFINED** (no spec) | author a spec (or explicitly drop) |
| **N3** | History dependence via hidden `h` | none; label only; explicitly needs a memory-bearing receiver `[DOC]` line 262 | **NOT TESTED / blocked on an agent** | requires the agent phase |
| **Substrate implementation & interface readiness** | Frozen, bit-identical substrate with usable read/write interfaces | Python port sha256 `52bacdac…`; `FaithfulMARLEnv` + custom PPO; Java `api` package (`API_VERSION=1`) | **DONE (Python)** / **DONE-WITH-LIMITS (Java)** | none for a Python-harness test |
| **Agent integration readiness** | Add a concrete UTD↔agent interface capability | interfaces exist in code; **no integration task defined or authorized** | **NOT ATTEMPTED / NOT DEFINED as a milestone** | author the integration spec (§7) |
| **Agent utilisation experiments** | Demonstrate an agent uses UTD to improve task performance | none | **NOT STARTED** | minimal integration first |

### 3.2 What milestone are we currently trying to reach?

**Answer: the repository does not currently define a single authoritative next milestone.**

- The **last-authorized** direction is the **N1-D Stage-2 / confirmatory-D2 gate**. `[DOC]` [PHASE_N1D_PART14_DECISION_SIGNOFF.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_PART14_DECISION_SIGNOFF.md) approves settle-now rules D-01…D-12 but records: Part-14 review CLOSED; pilot design READY FOR IMPLEMENTATION; **pilot execution NOT AUTHORIZED; Stage-2 freeze NOT AUTHORIZED; confirmatory N1-D NOT AUTHORIZED; N2/N3/receiver/PPO/MARL NOT AUTHORIZED.** Many numerics remain **OPEN** (τ tolerances, `s_f`, `Δ_min`, `N_min`, probe `h`, `L*`, `q`, `σ_pair`).
- The nearest thing to a *named* milestone in a specification is **Phase 10**: `[DOC]` [PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md#L26-L34) Part 0 states the governing question and a one-sentence milestone objective (structure-coupled readout, aggregate-neutral, ablation-collapsing, substrate-invariant). **But** its authorization block (lines 6–12) records **implementation NOT AUTHORIZED** and **PPO training NOT AUTHORIZED**, and its single registered test is now **complete-negative** (`[DOC]` [PHASE10 report](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_REPORT.md#L13-L23) "Negative for SCFR-B at λ=1.0"; `[DOC]` RESUMPTION §13.8).
- There is **no** document that names an agent-integration or agent-utilisation milestone with acceptance criteria. The closest existing plan is the Phase-8 two-workstream spec, whose 7-stage plan ends in trained agents (Stage 6/7) but whose gates (Stages 2–5) returned **NEGATIVE/PARTIAL** (`[DOC]` RESUMPTION §9.3 line 521; §10.5 line 589; §11.7 line 658).

**Consequence:** the project is in a **milestone vacuum** for the agent path. Substrate characterisation has reached successive terminal-or-blocked states (N1-D inconclusive; Phase-10 SCFR negative; Phase-8 Stage 2/3B negative) while no downstream agent milestone has been defined. This is the central finding of the audit.

### 3.3 Latest substrate-characterisation position (for completeness)

- **Phase 11B/11C (`[DOC]`)** establish that multi-source conditioning produces **persistent, separated, source-associated peaks** (11B-1 PASS, 11C-1 PASS, 11C-2 PASS), but neighbourhood non-redundancy (11B-2 / 11C-3) passes **only in the low-amplitude plume skirt**, with **no high-amplitude witness** ([PHASE11C report](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_REPORT.md#L17-L24)).
- **Phase 10 (`[DOC]`)** establishes that the specific aggregate-neutral local-gradient readout (SCFR-B, λ=1.0) yields **no detectable receiver benefit** under the two primary policies.
- **Phase 9 (`[DOC]`)** provides the **Readout-Redundancy Theorem**: every receiver-visible readout under the frozen wiring is **local, Markov and symmetric**, so **M's arrangement is provably invisible to reward** unless a non-separable (non-local and/or history-dependent) readout is wired in.

---

## 4. Substrate interface audit (code-level)

Inspected directly: `[SRC]` [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py), [ppo_architecture.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/MARL_LEARNING/ppo_architecture.py), and the Java `com.utdmod.api` package (`[SRC]` [UTDEnvironmentApi.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/api/UTDEnvironmentApi.java), [UTDStateProvider.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/api/UTDStateProvider.java), [UTDActuationProvider.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/api/UTDActuationProvider.java)).

| Capability required by the task | Python harness | Java / live | Verdict |
|---|---|---|---|
| **Read substrate state** | `[SRC]` `FaithfulMARLEnv.reset/step` return per-agent obs; full grid via `self.grid.states[(x,y)]` (`faithful_marl_env.py#L46-L194`) | `[SRC]` `UTDStateProvider.getSubstrate/getSemantics/getModal/getEcology/getEndogenousCoupling/getRegion/getGlobal` (`UTDStateProvider.java#L62-L119`); `UTDEnvironmentApi.snapshot` (`UTDEnvironmentApi.java#L26-L44`) | **EXISTS** |
| **Write / inject into substrate** | `[SRC]` HARVEST → `grid.integrate(impulse_fn, extent_fn)` (impulse `0.037`) (`faithful_marl_env.py#L108-L128`) | `[SRC]` `UTDActuationProvider.validate/submit/getOutcome` → `SubstrateEventSink.apply()` (`UTDActuationProvider.java#L46-L63`) | **EXISTS** |
| **Retrieve spatially distributed info** | `[SRC]` observation = own cell + **4 von-Neumann neighbours** only; full grid accessible programmatically but **no configurable-radius API** (`faithful_marl_env.py#L181-L194`) | `[SRC]` per-chunk snapshots; no radius/regional read | **PARTIAL** |
| **Interact repeatedly across decision steps** | `[SRC]` `reset`/`step`, `max_steps=500`; PettingZoo `UTDParallelEnv` | `[SRC]` server-thread synchronous submit | **EXISTS** |
| **Usable output format** | `[SRC]` `numpy.float32` vectors; JSON artifacts | `[SRC]` immutable Java records | **EXISTS** |
| **Operate without modifying frozen equations** | `[SRC]` all phase envs (`FaithfulMARLEnv`, `Phase5Env`, `Stage3Env`, `phase10_scfr_env`) import the frozen substrate unmodified | `[SRC]` API is read/actuation only | **EXISTS** |
| **Determinism / reproducibility** | `[SRC]` no RNG in the substrate; permutations use recorded seeds | `[SRC]` explicit server-thread contract | **EXISTS** |

**Observed limitations / conversion requirements.** (i) The agent observation is a **32-dim local vector** (`obs_dim = 6 + 6*4 + 2`, `faithful_marl_env.py#L67`) exposing **only P-type present-state fields** (`A, M, D, B, S, resource`) — it **omits all six accumulators `X`** and provides **no non-local readout**. (ii) Java reads are **server-thread only**, never force-load a chunk, and there is **no third-party integration** path; THERMAL/HYDROLOGICAL channels are reserved. (iii) Any Python→Java bridge would need a value/layout conversion (grid `Dict[(x,y)→State]` vs chunk snapshots) but is not required for a Python-harness test. (iv) Cost context: 4 logical CPUs / 7.6 GiB RAM; the original P-only pilot took **727.6 s for 56 pairs** (`[DOC]` `check.txt`), i.e. substrate generation dominates; a 16×16 substrate step is cheap, and training cost is dominated by episode count × steps.

### 4.1 Agent-readiness verdict

- **Python-harness minimal agent integration test: READY.** A frozen-substrate environment and a custom PPO agent already exist and satisfy every interface row above.
- **Live / Minecraft integration: NOT READY — BLOCKED.** Server-thread-only contract, no third-party integration, and **Minecraft launch is not authorized**.
- **Overall verdict: CONDITIONALLY READY.** The single blocker for the Python path is **not** technical — it is the **absence of an authorizing agent-integration specification** and the **unresolved observation-coverage decision** (does the agent observe `X` and/or a non-local readout?). No frozen equation needs to change to proceed.

> **Interface readiness is separate from agent utility.** The fact that the interface exists says nothing about whether UTD improves agent performance. By the Readout-Redundancy Theorem, a *purely local, Markov* observation cannot express M's arrangement; therefore the current 32-dim observation is **aligned with exactly the class the theorem excludes**. This is a design fact, not a defect, and it determines what the first agent experiment can and cannot show.

---

## 5. Proposed first agent experiment

### 5.1 Agent candidate

**Do not build a new agent.** The suitable candidate already exists: the custom PPO stack (`[SRC]` `PPODiscreteActor` `ppo_architecture.py#L25`, `PPOCritic#L81`, `RolloutBuffer#L134`, `PPOAgent#L291`) driving `[SRC]` `FaithfulMARLEnv` (Discrete(6) actions; deterministic, frozen substrate). The env already exposes the exact masking needed for a controlled contrast: `obs_mode ∈ {"full","m_ablation","resource_only"}` (`faithful_marl_env.py#L21-L24, L168-L179`), and the reward/action space are **identical** across modes — so any behavioural difference is attributable to **information**, not to a changed objective.

### 5.2 Smallest scientifically meaningful experiment — a *functional* test, not a utility claim

**Design (pre-registerable):**

1. **Arms:** (A) baseline agent *without* UTD access; (B) the *same* agent *with* UTD access; (C) ablation arms (sham/permuted readout; `m_ablation`).
2. **Held constant:** task, observation dimensions, action space, training budget, seeds, network size, optimiser.
3. **Explicit read/write rules:** the agent **reads** the local substrate fields exposed in its observation; it **writes** only through the HARVEST impulse path (bounded, `0.037`). No reward term pays for touching/observing M (Phase-8 non-goal).
4. **Measurements:** task return; action-distribution shift `TV(P_intact, P_control)`; M-incremental `ΔR²` beyond `[A,D,B,resource]`; wall-clock overhead per step.
5. **Ablations (mandatory):** `m_ablation`, sham/permuted readout, and a "sealed-channel" run in which the coupling is off (`λ=0` ≡ frozen baseline).

**Most suitable first task and why.** The existing **foraging** task (HARVEST/REST/MOVE) on the frozen substrate with the **succession coupling available as the UTD channel** (the Phase-8/W2 mechanism, harness-level, default-OFF). It is the right first task because the substrate's **demonstrated** capabilities are exactly (i) **production/persistence of a spatially structured trace** (11B-1/11C-1/11C-2 PASS) and (ii) **deterministic, injectable state** — and the foraging task is the minimal setting in which an agent's own actions write that trace and could later read it. **Important honesty constraint:** this tests whether an agent *can* use UTD and whether any effect is **causally attributable** (via ablation); it does **not** and cannot show that UTD *improves* performance unless the causal contrast is positive.

### 5.3 What this experiment can and cannot establish

- **Can establish:** that an agent trains on the frozen substrate without altering it; whether the observation channel (UTD vs masked) changes learned behaviour; whether any change survives the causal ablations.
- **Cannot establish:** agent utility, unless the `intact − ablation` contrast is positive and survives matched controls; nor N3 (history), because the current observation **omits `h`** — testing N3 first requires **exposing `X` in the observation** (a harness decision, not a substrate change).
- **Boundary:** do not claim agent utility has been demonstrated until such an experiment has actually been run and passed its pre-registered gates.

---

## 6. Dependency-aware research sequence

Stages below are ordered by *scientific justification*, not by N-number. **N2/N3 are deliberately not placed ahead of agent integration.**

| Stage | Objective | Exact deliverable | Acceptance criteria | Dependencies | New substrate sims? | Actual agent? | Stopping condition |
|---|---|---|---|---|---|---|---|
| **A. Substrate characterisation close-out** | Give N1-D a formal disposition; freeze the N1 verdict | `PHASE_N1_CONSOLIDATED_VERDICT.md` (additive) | N1-D marked CLOSED (resolved-negative / closed-inconclusive) with cited evidence; no open N1 claims | N1 report; AE-interpreter report | No (unless one targeted run is authorized) | No | N1-D no longer "open"; characterisation explicitly bounded |
| **B. Minimal agent-interface / integration** | Define and execute a minimal UTD↔agent smoke test on the frozen substrate | `PHASE_AGENT_INTEGRATION_SPEC.md` (milestone + observation contract) + `scripts/run_agent_smoke.py` + `stage6_smoke.json` | agent trains N steps on frozen substrate; measurement and digest reproduce; equations unchanged | Stage A (characterisation bounded) | No | Yes (PPO) | smoke run is deterministic and reproducible |
| **C. First agent functionality test** | Does UTD observation change behaviour at all? | `PHASE_AGENT_FUNCTIONALITY.md` | pre-registered UTD-vs-masked contrast + `TV` above seed noise; `m_ablation` collapses | Stage B | No | Yes | contrast computed and reportable whatever its sign |
| **D. Controlled baseline-vs-UTD utilisation** | Is any benefit causal and non-replicable? | `stage6_learning.json` + report | Phase-8 AC-1…AC-7 (`[DOC]` `PHASE8…SPEC.md#L201-L210`): `intact−ablation` sized & significant; `sham` fails; matched controls survive | Stage C | No | Yes | pre-registered ACs evaluated once |
| **E. Follow-up (generalisation / scaling)** | Is the effect robust? | `stage7_robustness.json` + report | replicate across ≥5 seeds and ≥2 configs | Stage D positive | No | Yes | robustness matrix complete |
| **F. Residual N2/N3 (only if required)** | N2 joint-field; N3 history | spec + report | N3 requires exposing `X`/`h`; N2 requires a joint-field readout | merged into Stage B/C observation contract | Possibly | Yes (N3 needs it) | only attempted if Stage D motivates it |
| **G (parallel). Phase-10 SCFR follow-ups** | Non-monotone/multi-source producer re-probe | treat as *separate* from the agent track | see `[DOC]` Phase-11 | independent | Yes | No | decoupled from agent critical path |

**Parallelism.** Stage A can run in parallel with authoring Stage B. Stage G is independent of the agent track. Nothing in Stage F blocks Stages B–D; conversely, **N3 is downstream of the agent**, not a prerequisite.

**What this roadmap prevents:** indefinite substrate characterisation (Stages A/G are explicitly *bounded* and *decoupled*), because Stage A closes N1-D and Stage B–D place a real agent on the critical path.

---

## 7. Immediate next task

1. **What is the immediate next task?** Author the missing **agent-integration milestone specification** — `PHASE_AGENT_INTEGRATION_SPEC.md` — defining (i) the milestone objective and acceptance criteria, (ii) the **observation contract** (does the agent observe only local P, or also `X` and/or a non-local readout?), and (iii) the minimal integration **smoke protocol** (Stage B deliverable). Immediately after, implement `scripts/run_agent_smoke.py` and produce `stage6_smoke.json` **under explicit authorization** (this audit does not authorize execution).
2. **Why is it correct?** Because the audit's central finding is that **no authoritative agent-integration milestone exists**, while every authorized substrate-characterisation path has reached a terminal or blocked state (N1-D inconclusive; Phase-10 SCFR negative; Phase-8 Stage 2/3B negative). Continuing substrate characterisation without defining the agent milestone violates the project's own governing principle ("discover whether the substrate can carry non-redundant information **before** attempting to teach agents to use that information" — `[DOC]` Phase-10 line 34). The interface is already READY, so the missing artifact is a *specification*, not more physics.
3. **What exact artifact/implementation should result?** `PHASE_AGENT_INTEGRATION_SPEC.md` (milestone + observation contract + smoke protocol), then `scripts/run_agent_smoke.py` + `stage6_smoke.json` (deterministic smoke evidence).
4. **What evidence allows us to proceed?** A reproducible smoke run (agent trains N steps on the frozen substrate, equations unchanged, deterministic digest) plus an explicit observation contract; then the Stage-C contrast.
5. **When do we first run an actual agent using UTD?** At **Stage B** (the smoke test), with the UTD-on observation.
6. **Earliest defensible baseline-vs-UTD comparison?** **Stage C** (same agent, identical task/action space/training budget, observation masking), with the **causal utility** comparison in **Stage D**.

**Can we begin minimal agent integration before N2/N3 are complete?** **Yes, and we should.** Justification: (i) N2/N3 have **no specifications, no hypotheses and no acceptance criteria** — they cannot be "completed" because they were never defined; (ii) neither is a **prerequisite** for connecting an agent (the interface already exists); (iii) **N3 actively requires an agent** (a memory-bearing receiver) to be testable at all; (iv) the only true blocker is the **absence of an authorizing specification**, which is exactly what Stage B produces. The one non-trivial design question that must be settled in that spec is **observation coverage** — because the current local/Markov observation cannot express the very (non-local/history-dependent) structure the Readout-Redundancy Theorem identifies.

---

## 8. Missing evidence and unresolved questions

1. **No N2 specification** and **no N3 specification** exist. Missing documents identified; contents not fabricated. (Glob for `PHASE_N2*` / `PHASE_N3*` returns nothing.)
2. **N1-D is unresolved**; `AC-N1-D`'s formal held-out paired-accuracy test was never run to a verdict.
3. **F-3 confound not cleared** (AE ↔ residual activation, Spearman ≈0.997) — the AE-interpreter result is degenerate for the D2 claim.
4. **Effective independent sample is small** (17 schedule groups) — no pre-registered power procedure applies.
5. **No pre-registered significance test** was available for the AE-interpreter design (it is explicitly exploratory).
6. **No agent-integration milestone** (name/location/acceptance criteria) exists anywhere in the repository.
7. **Observation coverage undecided:** whether the agent should observe `X` and/or a non-local readout.
8. **Live/Minecraft path blocked:** server-thread-only, no third-party integration, launch unauthorized.
9. **Phase-10 SCFR negative** stands for the tested operator/geometry; N1 generically "unresolved" (`[DOC]` RESUMPTION line 805).
10. **11B/11C non-redundancy** holds only in the low-amplitude plume skirt (no high-amplitude witness).

---

## 9. Source paths supporting the major conclusions

- Substrate identity: [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py) (sha256 `52bacdac…`, `[ART]` `n1d_ae_interpreter_results.json` `phase_A_integrity`).
- AE-interpreter raw evidence: [n1d_ae_interpreter_results.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/n1d_ae_interpreter_results.json) (`phase_CD_interpreter`); report [PHASE_N1D_AE_INTERPRETER_FEASIBILITY_RESULTS.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_AE_INTERPRETER_FEASIBILITY_RESULTS.md); implementation [analyze_n1d_ae_interpreter.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/analyze_n1d_ae_interpreter.py).
- Confound source: [PHASE_N1D_D2_FEASIBILITY_RESULTS.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_D2_FEASIBILITY_RESULTS.md) (F-3).
- N1 spec + acceptance: [PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md#L381-L391); results [PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1_INFORMATION_INTERPRETATION_REPORT.md).
- N2/N3 definitions: [PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE9_ENVIRONMENTAL_INFORMATION_NON_REDUNDANCY_AUDIT.md#L136-L183) (§3.3/§3.5) and §5.2–5.3.
- Authorization state: [PHASE_N1D_PART14_DECISION_SIGNOFF.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE_N1D_PART14_DECISION_SIGNOFF.md).
- Phase-10 milestone & negative: [PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md#L26-L34); [PHASE10_STRUCTURE_COUPLED_READOUT_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE10_STRUCTURE_COUPLED_READOUT_REPORT.md#L13-L23).
- Phase-8 plan & gates: [PHASE8_TWO_WORKSTREAM_DESIGN_SPEC.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE8_TWO_WORKSTREAM_DESIGN_SPEC.md#L172-L210); negatives [RESUMPTION_FINDINGS_REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/RESUMPTION_FINDINGS_REPORT.md#L521-L860).
- Latest substrate characterisation: [PHASE11B…REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_REPORT.md); [PHASE11C…REPORT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_REPORT.md).
- Interfaces: [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py); [ppo_architecture.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/MARL_LEARNING/ppo_architecture.py); Java [UTDEnvironmentApi.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/api/UTDEnvironmentApi.java), [UTDStateProvider.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/api/UTDStateProvider.java), [UTDActuationProvider.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/api/UTDActuationProvider.java).
- Task source: [check.txt](file:///home/lenovo/Git/new_world/check.txt).

---

*End of audit. This file is additive; no other artifact was created, modified, renamed or regenerated.*
