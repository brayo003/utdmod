# B5.1 — Direct-M Information Channel and Receiver-Learning Correction
## Experiment Specification (Stage I)

**Project:** UTD / SXC-IGC — UTD-MARL research resumption
**Governing preregistration:** `MULTI_AGENT_B5_PREREGISTRATION.md` (Rev 3.2) with its preserved revisions/errata
**Package:** `multi_agent/b5_1_direct_m/`
**Status:** Stage I (audit / design / additive implementation / unit + fidelity + positive-control
tests / preflight) — **complete**. Stage II (training + confirmatory campaign) — **NOT authorized**.

**Revision:** **Rev 4** (2026-12-12) — **statistical-design amendment** (registered, *not* silent):
preregisters a **fixed-sequence (hierarchical) gatekeeping** procedure for the confirmatory
hypotheses, so family-wise error is controlled **across the confirmatory family** at α = 0.05 while
each step is tested at the **full** α (the 6-seed exact-test floor `1/64 = 0.015625` stays usable).
It does **not** change the sample size, thresholds, endpoint definitions, or the Gate 4/5/6 decision
rules; only the *multiplicity-correction procedure* for confirmatory claims is amended (see §13).
Stage II remains **NOT authorized**; the `b51_stats`/`b51_eval` implementation of §13 is
**implemented at Stage I and verified by `multi_agent/b5_1_direct_m/b51_preflight.json` (PF6/PF7)**.

**Rev 3** (2026-12-12) — **documentation reconciliation** (*not* a new experimental
redesign). §12: deltas **D1–D4 are now implemented at Stage I**; §6: the registered multiplicity scope
(`HOLM_SCOPE = per_contrast`) is documented and two statistical qualifications are recorded
(per‑contrast Holm is **not** global family‑wise error control; Gate 6's condition‑1 **OR** does
**not** by itself confer M‑specific attribution — §7.1). The registered decision rule (§7.1) and all
thresholds are **unchanged**. Evidence: `MULTI_AGENT_B5_1_IMPLEMENTATION_REPORT.md` (*"Rev 2
implementation pass — deltas D1–D4"*) and `b51_preflight.json` (11/11 pass; protected hashes
unchanged). Rev 3 retains **Stage II as NOT authorized**.

**Rev 2** (2026-12-12) — (a) **attribution correction**: `A vs B` is a *broad
substrate-observation* contrast and does **not** isolate M; M-specific attribution now requires
`A vs m_ablation` (incremental M) and `A vs C` (M spatial organization) — §1, §2.1, §11.
(b) **inferential registration**: R1 estimator semantics stated explicitly (§6); **Gate 6 completed**
into a full decision rule rather than a point-estimate ratio (§7.1). Rev 1 was the initial Stage-I
specification.

> **Reconstruction note.** The original B5.1 task prompt was not retained in the repository
> (`check.txt` holds the session transcript, not the prompt). This specification is
> **reconstructed from the implementation and its preflight evidence**, and each item is tagged
> `[REQ]` (a requirement of the B5.1 design) or `[IMPL]` (an implementation decision made during
> development). No scientific requirement has been invented; where the implementation exceeded
> a requirement it is flagged `[IMPL]`.

---

## 1. Scientific objective  `[REQ]`

B5 (complete) returned a bounded **NO EVIDENCE** result: with a *resource‑only* receiver the
sender's M (memory) deposit was not exploitable — the receiver is structurally blind to M, and
its policy was saturated on HARVEST. B5.1 asks the sharpened question:

> If the receiver is given a **direct observation channel to the substrate memory field M**
> (rather than only the second‑order M→resource coupling path), can the receiver *learn*
> to exploit a sender‑induced M state, and is any such effect attributable to the *spatial
> organization* of M rather than merely its magnitude?

B5.1 therefore has two deliverables:

1. **Direct‑M channel test** — does exposing M directly to the receiver create a learnable,
   exploitable channel that the resource‑only receiver lacked?
2. **Receiver‑learning correction** — correct the B5 policy‑saturation confound by training the
   receiver under a matched A/B protocol (direct‑M vs resource‑only) with a saturation guard.

**Attribution requirement `[REQ]`.** A positive `A vs B` result **cannot by itself establish that M**
caused the improvement. Arm B's `resource_only` mode removes **A, M, D, B and S together**, so
`A vs B` is a *broad substrate‑observation* contrast (the value of exposing the substrate at all),
**not** an M‑isolating contrast. Isolating the contribution of **direct M** requires the M‑specific
contrast `A vs m_ablation` (other substrate fields retained), and isolating the contribution of M's
**spatial organization** requires `A vs C`. Because the objective above is specifically about M, the
design **registers these M‑specific contrasts as required** (§2.1), not optional.

Consistent with the project boundary, the sender remains **scripted** (learned coordination is
B6, not authorized), and **no direct agent‑to‑agent messaging** is introduced.

---

## 2. Arms A, B, C  `[REQ]`

All three arms share the **same** substrate physics, W2 coupling, sender, receiver task reward,
and seed mapping. They differ in **what the receiver observes** — but that single sentence hides the
attribution fact registered in §2.1: **Arm A vs Arm B does not isolate M.**

| Arm | Role | Substrate | Receiver observation | Env mapping |
|-----|------|-----------|----------------------|-------------|
| **A** | **Direct‑M (treatment)** | shared (kind `"A"`, coupling `real`) | `obs_mode="full"` — the full substrate observation (A, M, D, B, S) + `res_norm`; M present at block index `b[1]` | `b51_obs_adapter.make_b51_env("A", obs_mode="full")` |
| **B** | **Broad substrate‑removed control** | shared (kind `"A"`) | `obs_mode="resource_only"` — **all** substrate fields A/M/D/B/S zeroed; only `res_norm` remains | `make_b51_env("A", obs_mode="resource_only")` |
| **C** | **M‑observation scramble (spatial control)** | shared (kind `"A"`) | `obs_mode="full"` **+** M‑observation spatial scramble (other substrate fields retained; M's spatial order destroyed; M's value multiset preserved) | `make_b51_env("A", obs_mode="full", scramble_m_obs=True)` |

### 2.1  Attribution: `A vs B` is a *broad* contrast, not an M‑specific one  `[REQ]`

Arm B is `resource_only`, which zeroes **A, M, D, B and S simultaneously**. It therefore isolates
*none* of the substrate fields by itself. The registered contrasts and what each actually tests are:

| Contrast | What it actually tests | Isolates M? |
|----------|------------------------|-------------|
| **A** (`full`) vs **B** (`resource_only`) | the value of exposing the **broader substrate observation** (any of A/M/D/B/S) — *not* M alone | **No** |
| **A** (`full`) vs **`m_ablation`** | the **incremental contribution of direct M**, with A, D, B, S **retained** | **Yes** (M‑specific) |
| **A** (`full`) vs **C** (M‑observation scramble) | the contribution of M's **spatial organization**, with its value multiset preserved | **Spatial‑M only** |

`[REQ]` Because the B5.1 objective is specifically about M, the confirmatory design **must include a
matched `m_ablation` evaluation condition** — an Arm‑A policy observing `obs_mode="m_ablation"` with
the sender depositing — contrasted against `A_with`. **B is retained as the broad control, not as the
M‑isolation contrast.** A positive `A vs B` result is reported only as a *broad substrate‑observation
advantage*; an M‑causal claim requires the `A vs m_ablation` contrast.

`[IMPL]` `m_ablation` already exists in the frozen `ma_env` (`_block_on` zeros only M), so no new
observation encoding is required. The eval driver adds the condition (`b51_eval.EVAL_RUNS`) and the
corresponding R1/R2 contrast — **implemented at Stage I** (delta D1; see §12).

`[IMPL]` The M value observed in **Arm C** is taken from a **fixed grid‑wide permutation** of the
current M field (multiset preserved, spatial autocorrelation destroyed). The permutation reuses
the *same* construction as the frozen W2 `coupling_input="shuffle"`
(`phase8_stage3_env.Stage3Env.coupling_M_field`), but is applied to the **observation** pathway
(`B51DirectMEnv._block_on`). B5's exact coupling‑only scramble (`kind="C"`) is retained as a
**secondary** comparison (`C_coupling_shuffle`) so the two are never conflated.

---

## 3. Direct‑M observation requirements  `[REQ]`

* **No new observation encoding is introduced.** The direct‑M channel already exists inside the
  *actual* 32‑D tensor produced by `ma_env._obs_single` / `ma_env.MATwoAgentEnv._block_on`:
  * `OBS_DIM = 6 + 6·4 + 2 = 32`
  * blocks: `self`, `N`, `S`, `W`, `E` (von‑Neumann), each 6‑wide
  * per‑block fields: `[activation, memory(M), fieldDepth, baseline, structuralResistance, res_norm]`
  * **M indices = (1, 7, 13, 19, 25)**; position = (30, 31).
* `[REQ]` **No sender state may leak into the receiver observation.** The receiver observes only
  its own cell/neighbourhood and its own normalized position — never the sender's coordinates,
  action, reward, or history.
* `[IMPL]` `b51_obs_adapter` exposes `obs_M_channel(obs)` and `obs_layout()` to *document* the
  channel, and `B51DirectMEnv` is an additive subclass that adds only the optional M‑observation
  scramble. When the scramble is off it must be **bit‑identical** to `MATwoAgentEnv`.

---

## 4. Positive‑control requirements (§5)  `[REQ]`

Before any training, a bounded **positive‑control probe** must demonstrate that the channel is
*present and usable*. `b51_probe.run_positive_control` checks:

1. **Deposition** — the scripted sender builds a localized M trace at the opportunity cell
   (ΔM at target ≫ ΔM at a control cell).
2. **Observation change** — the M‑observation tensor changes between deposit and matched
   no‑deposit.
3. **Distinguishability** — a receiver intersecting the deposit sees a different observation than
   a matched no‑deposit receiver.
4. **Localization** — the receiver's local observation changes *more* when its footprint
   intersects the deposit than when it is far away.
5. **Scramble validity** — the Arm‑C scramble preserves the M multiset, destroys the registered
   spatial autocorrelation (Moran's I), and leaves the **real substrate untouched**.
6. **No coordinate leak** — the receiver observation is invariant to the sender's position.

If the probe fails, training must not proceed.

---

## 5. Receiver‑training requirements  `[REQ]`

* **Object of learning:** the receiver's PPO on its **own ordinary task reward**; the scripted
  sender is **active**. (Learned sender = B6, not authorized.)
* **Matched A/B:** Arms A and B are trained **independently from a matched initialization**
  (`ma_sender.make_pb_receiver(policy_seed=seed, init_seed=seed)`), under the identical task
  reward, sender, schedule and seed mapping. The **only** between‑arm difference is the
  observation mode, so any A/B difference is attributable to the channel.
* **Budget (registered):** `TRAIN_EPS = 300`, `STEPS = 800`, `epochs = 4`, `mini_batch = 128`,
  frozen `PPO_KW` (no tuning).
* **Deposit target:** randomized per episode over the 9‑cell opportunity lattice (dedicated RNG
  stream `B51_TARGET_BASE = 910000`).
* **Receiver starts:** frozen 8‑compass cyclic `stage2b_b_ppo.TRAIN_STARTS` (`e mod 8`).
* **Saturation guard (§6):** record HARVEST fraction, entropy, movement, coverage, distinct cells
  and yield per episode; flag a receiver whose trailing HARVEST fraction is ~constant. The
  preregistered correction (`entropy_coef` bump) is **documented but NOT auto‑applied** — applying
  it is a *new registration*, never a silent post‑hoc tuning of the evaluation policy.
* **Persistence:** atomic per‑episode progress JSON; a completed run is never overwritten; a
  crashed run is re‑run from scratch (full mid‑run resume intentionally not enabled; the
  registered unit is a completed run).

---

## 6. Evaluation & statistical requirements  `[REQ]`

**Conditions** (`b51_eval.EVAL_RUNS`):

| Condition | Policy arm | Sender mode | Purpose |
|-----------|-----------|-------------|---------|
| `A_with` | A | deposit | treatment |
| `A_without` | A | withheld (signals suppressed) | matched sender‑removal (D2 semantics) |
| `A_no_sender` | A | REST | no deposit at all |
| `A_m_ablation` | A | deposit | **M‑specific contrast**: Arm‑A policy, `obs_mode="m_ablation"` (M zeroed; A/D/B/S retained) — required per §2.1 |
| `C_scramble` | A | deposit | M-observation scramble (spatial attribution) |
| `C_coupling_shuffle` | A | deposit | B5's exact coupling‑only scramble (**secondary**) |
| `B_private` | A | deposit | private substrate (channel absent) |
| `B_with` | B | deposit | resource‑only matched control |
| `B_without` | B | withheld | resource‑only matched control |

`[REQ]` **Caveat (recorded):** `A_without` removes the sender's **total** environmental
footprint (including downstream resource consequences); it does **not** isolate M alone. The
**M‑specific** contrast is **`A_with` vs `A_m_ablation`** (M zeroed; other substrate fields
retained); the **spatial‑M** contrast is **`A_with` vs `C_scramble`** (value multiset preserved,
organization destroyed — Gate 6).

**Endpoints:**

* **R1 — behavioural exploitation.** Paired per‑seed receiver action distributions; primary
  estimator `T_shift = ½·Σ_a |mean_s Δ_s(a)|` over the six receiver actions, with
  `Δ_s = P_Awith(s,·) − P_control(s,·)`.

  `[REQ]` **Estimator semantics — R1 is an *aggregate* distribution shift, not per‑seed
  consistency.** `T_shift` measures the Total‑Variation distance between the two **seed‑averaged**
  action distributions. It is **not** the average of the per‑seed TV distances
  `mean_s[ ½·Σ_a |Δ_s(a)| ]`. These answer different questions: `T_shift` can be small even when
  individual seeds respond strongly in **opposing** directions, because the per‑seed deviations
  cancel under averaging. Binding consequences: (i) the confirmatory report **must retain and
  publish the per‑seed action distributions** and per‑seed TV distances (already computed as
  `R1.per_seed_TV`, `R1.mean_TV`); (ii) the R1 primary endpoint is described as an **aggregate
  (population‑level) distribution shift**; (iii) **no per‑seed consistency/homogeneity claim may be
  inferred from `T_shift`** — per‑seed heterogeneity is reported descriptively alongside it.
* **R2 — productive‑harvest exploitation (primary).** Paired per‑seed **productive‑harvest
  reward** (`r_harvest`, recovery **excluded**); `d_s = harvest_Awith(s) − harvest_control(s)`.
  Recovery reward is reported **separately** and never folded into R2.

**Sampling flavour:** `sampled` is primary; `greedy` is a companion — **both** reported.

**Statistics** (`b51_stats`):

* **Exact paired sign‑flip enumeration** over all `2^N` sign assignments. Reported p‑value is the
  **exact** `k/B`; the plus‑one `(k+1)/(B+1)` value is reported **for transparency only** and is
  *not* the registered p‑value (the discipline the B5 G4/G5 audit finding demanded).
* **Multiple comparison — per‑contrast Holm (`HOLM_SCOPE = per_contrast`).** Holm–Bonferroni over the
  registered **two‑endpoint family** `HOLM_FAMILY = {R1_behaviour, R2_productive}` (m = 2), α = 0.05
  (delegated to `stagec_analysis.holm`). The correction is applied **independently inside each
  contrast** (`b51_common.HOLM_SCOPE = per_contrast`); the family is **not pooled** across contrasts,
  and each contrast passes it explicitly (`b51_stats.analyze_endpoints(..., family=HOLM_FAMILY)`),
  which validates that it is exactly the two registered endpoints. The registered confirmatory
  contrasts are `R_Awith_vs_Awithout` (sender removal), `R_Awith_vs_mablation` (M‑specific) and
  `R_Awith_vs_Cscramble` (spatial‑M); `R_Awith_vs_nosender`, `R_Cscramble_vs_Awithout` and
  `R_Bwith_vs_Bwithout` are secondary (descriptive).
  * `[REQ]` **Qualification 1 — per‑contrast Holm is *not* global multiplicity control.** It controls
    the family‑wise error rate **within a single contrast**; it does **not** control the family‑wise
    error rate across all six registered contrasts *collectively*. Per‑contrast Holm must therefore
    **never** be described as global FWER control, and any statement about the *collective*
    confirmatory family requires an explicit hierarchy or a global testing design.
  * `[REQ]` **Resolution constraint at the registered sample size.** With six independent paired
    units, exact one‑sided sign‑flip enumeration has a **minimum attainable p‑value of
    `1/2^6 = 0.015625`**. A single Holm family containing all twelve endpoint‑contrast hypotheses
    would place its first (strictest) threshold at `0.05/12 = 0.00417`, which **no** hypothesis can
    reach — a naive global family is therefore **infeasible** at six seeds. Resolving the collective
    claim (an explicit confirmatory hierarchy, or a justified increase in independent training/
    evaluation units) is a **registration change**: it must be preregistered **before** Stage II and is
    **not** enacted by this revision (the registered decision rule is unchanged).
* **Experimental unit:** the independent trained **run/seed**. Episodes/steps/cells are never
  independent replicates.
* **Direction convention:** `0->1` (sender = agent 0) is **primary**; `1->0` is reported as a
  **descriptive** replication.

**Registered thresholds:** `m_TV = 0.05` (meaningful behavioural effect), `α = 0.05`;
`G1_DEPOSIT_MIN = 1e-9`, `G2_RECV_OBS_MIN = 5.1489e-6` (3·M_center_sd anchor).

---

## 7. Gates 0–6  `[REQ]`

| Gate | Definition | Where set |
|------|------------|-----------|
| **0** | Fidelity — subclass ↔ base bit‑identity; scramble is observation‑only; obs modes; layout | `b51_fidelity.run_all` |
| **1** | Direct‑M observability — M present at the registered indices (full); zeroed (resource_only / m_ablation) | `b51_probe` / `b51_preflight` |
| **2** | Positive control — §5 selection/observability/scramble | `b51_probe` / `b51_preflight` |
| **3** | *(not defined in the B5.1 implementation — mechanism/deposit step is subsumed by Gates 1–2)* | — |
| **4** | Behavioural exploitation — `R1::reject` **and** `T_shift ≥ m_TV` | `b51_eval.analyze` |
| **5** | Productive exploitation — `R2::reject` **and** advantage ≥ relative margin (0.05·|control|) | `b51_eval.analyze` |
| **6** | Spatial M attribution — **complete decision rule (§7.1)**, not the ratio alone | `b51_eval.analyze` |

**Tiered verdict** (`b51_stats.tiered_verdict`): Gate5+Gate6 → *COORDINATION SUPPORTED*; Gate5
only → *productive effect, attribution not established*; Gate4 only → *behavioural response
without productive exploitation*; otherwise **NO EVIDENCE**. Gates 4 and 5 are reported
**individually** and never combined into a single pass.

### 7.1  Gate 6 — complete spatial‑attribution decision rule  `[REQ]`

`adv_scr ≤ 0.5·adv_with` is **necessary but not sufficient**. Read alone it is a point‑estimate
classification: a small, noisy positive `adv_with` could be "reduced by half" in C and satisfy the
ratio while **neither** condition shows convincing productive exploitation — which is not evidence
that spatial organization caused the advantage. Gate 6 is therefore satisfied **only if all four
conditions hold**:

1. **Productive advantage *without* scramble.** The M‑isolating / treatment contrast
   (`A_with` vs `A_m_ablation`, and/or `A_with` vs `A_without`) passes **Gate 5** — i.e. `R2::reject`
   with the registered practical margin. A positive point estimate alone does **not** satisfy this.
2. **Registered A‑vs‑C comparison.** `R2` is computed on the paired `A_with` vs `C_scramble`
   records using the **same** exact sign‑flip + Holm machinery — a registered contrast, not an
   ad‑hoc difference.
3. **Meaningful reduction under scramble.** `adv_scr ≤ 0.5 · adv_with` (the registered effect‑size
   ratio), where `adv_with` and `adv_scr` are the Gate‑5 productive advantages of the WITH and
   SCRAMBLED conditions.
4. **Defined treatment of uncertainty.** The reduction must be **statistically supported**, not a
   point estimate: the scrambled condition must **fail** to show a significant positive productive
   advantage at the corrected level (equivalently, the `C_scramble` vs `A_without` `R2` contrast
   does not reject the null). If the scrambled condition **also** shows a significant positive
   advantage, the advantage is **not attributable to M's spatial organization** → Gate 6 **fails**
   (reported as *productive effect, attribution not established*).

**Reporting rule.** Gate 6 must report the four conditions **individually** and must never be
reduced to the ratio. If condition 1 fails, Gate 6 is **not assessed** (there is no productive
advantage to attribute), and is not reported as "attribution established". A failed or ambiguous
Gate 6 is reported as *attribution not established*, never as evidence of spatial‑M attribution.

`[REQ]` **Qualification 2 — the condition‑1 OR does not confer M‑specific attribution.** Condition 1
is satisfied by Gate 5 on **either** `A_with` vs `A_without` **or** `A_with` vs `A_m_ablation`. Because
`A_without` removes the sender's *total* environmental footprint (§6 caveat), passing condition 1
**through the `A_with` vs `A_without` branch alone does not establish an M‑specific contribution**.
The M‑specific attribution burden therefore rests on the `A_with` vs `A_m_ablation` contrast, and the
**spatial‑M** attribution burden rests on the registered `A_with` vs `C_scramble` comparison
(conditions 2/4). Gate 6 must never be reported as M‑specific or spatial‑M attribution on the strength
of the OR branch by itself. *(This is a recorded qualification of the existing rule; it does not alter
the registered four‑condition decision rule.)*

---

## 8. Stage I / Stage II authorization boundary  `[REQ]`

* **Stage I (authorized)** — read‑only audit; design; additive implementation; unit tests; the §5
  positive‑control probe; Gate‑0 fidelity; preflight; protected‑file hash verification; and these
  reports. **No training, no confirmatory evaluation.**
* **Stage II (NOT authorized here)** — full receiver training, the confirmatory campaign,
  consuming the registered budget, any post‑outcome threshold change, and B6.

The preflight is bounded and **must not become an unregistered campaign**; preflight outcomes may
not change scientific thresholds.

`[REQ]` **Rev 3 boundary (explicit).** Rev 3 is a **documentation reconciliation only**. It does **not**
authorize Stage II, does **not** change any threshold, endpoint definition or decision rule, and does
**not** resolve the collective (global) multiplicity question raised in §6 — `HOLM_SCOPE =
per_contrast` remains the registered correction, with the two qualifications recorded in §6/§7.1.
Stage II (receiver training and the confirmatory campaign) requires a separate, explicit
authorization **and**, before the training budget is spent, a preregistered resolution of the
collective confirmatory hierarchy (§6).

---

## 9. Registered constants (`b51_common`)  `[IMPL]`

| Group | Values |
|-------|--------|
| Grid / horizon | `GRID=(32,32)`, `N_AGENTS=2`, `STEPS=800` |
| Obs / actions | `OBS_DIM=32`, `N_ACTIONS=6` (`HARVEST, REST, MOVE_N/S/E/W`) |
| W2 coupling | `kappa_cap=0.5`, `kappa_regen=1.0`, `M_ref=0.05` |
| Anchor cells | `CENTER=(16,16)`, `RECEIVER_START=(16,20)`, opportunity lattice `{8,16,24}²` (9 cells) |
| Seeds | train `{700..705}` (6), held‑out `{800..802}`, eval `{1100..1105}` (6) |
| Budget | `TRAIN_EPS=300` per arm, `EVAL_EPISODES_PER_UNIT=1` |
| RNG bases | policy‑init `900000`, deposit‑target `910000`, numpy `920000`, scramble `930000` |
| Stats | `m_TV=0.05`, `α=0.05`, Holm family `{R1,R2}` (`HOLM_SCOPE=per_contrast`) |

`[IMPL]` All B5.1 seed sets and RNG bases are **disjoint** from B5's `{500..505}` (training) and
`{1000..1005}` (evaluation); this disjointness is asserted by the preflight (`PF7`).

---

## 10. Frozen boundaries (READ‑ONLY)  `[REQ]`

Substrate equations, coupling equations/coefficients, numerical integration, field
initialization, grid resolution, boundary conditions, RNG semantics, Numba acceleration
(`parallel=True`), threading/torch numerical configuration, the PPO architecture, the Gate‑2
artifacts, and the Rev 3.2 receiver checkpoints are all **READ‑ONLY**. All B5.1 additions are
additive and live under `multi_agent/b5_1_direct_m/`.

The protected set (sources, B5 modules, B5 artifacts) and the frozen Gate‑2 checkpoint are hashed
into `b51_protected_manifest.json`, and re‑verified against the established records on every
preflight (`PF1`–`PF3`).

---

## 11. What Stage I actually establishes  `[REQ]`

Stage I evidence is **bounded**. Each passing item supports exactly the interpretation below — and
**none** of them is a learning or transfer result.

| Component | Reported result | Interpretation (bounded) |
|-----------|-----------------|--------------------------|
| Direct‑M channel | M present at indices `1, 7, 13, 19, 25` | The receiver **can observe** local M |
| Spatial geometry | Moran's I `0.69293 → −0.00815` | The observation scramble **destroys spatial autocorrelation** |
| Substrate integrity | State and resource hashes unchanged under scramble | Scrambling is **observation‑only** |
| Sender deposition | `ΔM` at target `= 0.18823` | The scripted sender produces a **localized M trace** |
| Positive control | 6/6 checks pass | **Channel presence and usability** demonstrated |
| Fidelity | F1–F4 pass | Wrapper and observation behaviour pass the reported tests |
| Preflight | 11/11 pass | Stage‑I **readiness** checks pass |
| Training | Not performed | **No learning result exists** |

**Binding distinction (channel availability ≠ learned exploitation).** The positive‑control probe
establishes that the receiver's **observation changes** when it intersects a sender‑created M trace.
It does **not** establish that **PPO can learn to use** that change, and it does **not** establish
any productive or spatial‑attribution claim. Those are Stage‑II outcomes only.

---

## 12. Implementation deltas D1–D4 — implemented at Stage I  `[IMPL]`

The Rev 2 corrections registered four deltas (D1–D4). They are **now implemented at Stage I** in the
`multi_agent/b5_1_direct_m/` package, so the executable package conforms to this design **before** any
confirmatory work. No protected/frozen file, B5 module, B5 artifact, Gate‑2 artifact or Rev 3.2
checkpoint was modified.

| # | Delta | Implemented in | Evidence |
|---|-------|----------------|----------|
| D1 | `A_m_ablation` evaluation condition + the `A_with` vs `A_m_ablation` `R1`/`R2` contrast | `b51_eval.EVAL_RUNS` (9 conditions), `b51_common.CONFIRMATORY_CONTRASTS` (`R_Awith_vs_mablation`) | `PF7.conditions_ok = true`, `contrast_roster_ok = true` |
| D2 | `PF7` asserts the complete 9‑condition Rev 2 set **and** the contrast roster / per‑contrast scope | `b51_preflight.pf7_train_eval_wiring` | `b51_preflight.json` → `PF7` |
| D3 | Gate 6 completed to the **four‑condition** rule (§7.1), each condition reported individually | `b51_eval.analyze` (`Gate6_detail`) | §7.1; bounded synthetic smoke test |
| D4 | Per‑seed action distributions + per‑seed delta + per‑seed TV persisted alongside the aggregate R1 | `b51_stats.analyze_endpoints` (`R1.per_seed_*`) | §6 R1 semantics |

**Preflight evidence** (`b51_preflight.json`, re‑run after the implementation pass): **`all_pass =
true`**, PF1–PF11 pass, **all protected hashes unchanged** (`PF1.changed = {}`; `PF2.all_match = true`,
12/12; `PF3.match = true`; `PF4.all_present = true`), `PF11.no_training_performed = true`. This
establishes implementation **readiness**, not scientific validation; no receiver was trained and no
confirmatory evaluation was run. The full record is in `MULTI_AGENT_B5_1_IMPLEMENTATION_REPORT.md`
→ *"Rev 2 implementation pass — deltas D1–D4"*.

The deltas changed **no** protected/frozen file; D1–D4 touched only the B5.1 package. They were
implemented as a registered edit, not silently.

---

## 13. Registered confirmatory hierarchy (fixed-sequence gatekeeping) — Rev 4  `[REQ]`

**Why.** §6 Qualification 1: per‑contrast Holm controls FWER **within** a contrast, not across the six
registered contrasts. A single **global** Holm family over the 12 endpoint‑contrast hypotheses is
**infeasible** at the registered sample size — its first (strictest) threshold `0.05/12 = 0.00417` lies
below the exact‑test floor `1/64 = 0.015625`, so the strictest hypothesis could never be rejected. Rev 4
resolves this with a prespecified **fixed‑sequence (hierarchical) gatekeeping** procedure: it controls
FWER **over the confirmatory family** at α = 0.05 while testing each step at the **full** α, so the
floor stays usable and the design remains at **6 seeds** (no sample‑size change).

**Primary scientific hypothesis (H_P).** Direct‑M observation yields **productive exploitation** — the
receiver given direct M productively harvests a sender‑created M trace *because of M*. Operationalized
by the **M‑specific** contrast `A_with` vs `A_m_ablation`, endpoint **R2** (productive harvest; recovery
excluded).

**Confirmatory sequence (C1–C4) — prespecified order; one‑sided exact sign‑flip; α = 0.05 each; proceed
only on rejection:**

| Step | Hypothesis | Contrast | Endpoint | Interpretive claim if confirmed |
|------|-----------|----------|----------|---------------------------------|
| **C1** | M‑specific productive exploitation (**primary**) | `A_with` vs `A_m_ablation` | R2 | direct M is productively exploited |
| **C2** | M‑specific behavioural response | `A_with` vs `A_m_ablation` | R1 | direct M changes behaviour |
| **C3** | spatial‑M productive attribution | `A_with` vs `C_scramble` | R2 | effect attributable to M's spatial organization |
| **C4** | spatial‑M behavioural attribution | `A_with` vs `C_scramble` | R1 | behavioural counterpart of C3 |

**Procedure.** Test **C1** at α = 0.05. **If C1 is not rejected, stop** — C2–C4 are *not* confirmatory
and are reported only descriptively. If C1 is rejected, test **C2** at α = 0.05; if C2 is rejected,
test **C3**; if C3 is rejected, test **C4**. Each step must additionally satisfy its registered
**practical criterion** — Gate 4 (`T_shift ≥ m_TV`) for an R1 step, Gate 5 (registered relative margin)
for an R2 step — **AND**ed to the statistical rejection (a fixed, data‑independent magnitude test, so
ANDing it does not affect FWER control). FWER over {C1–C4} ≤ α = 0.05 by the fixed‑sequence property
(order prespecified and data‑independent; no α is recycled beyond gating).

**Resolution sufficiency (six seeds).** Each step is a **single** test at α = 0.05, and the exact
one‑sided sign‑flip minimum attainable p‑value is `1/64 = 0.015625 < 0.05`; every confirmatory step is
therefore reachable at N = 6. **No sample‑size change is required.**

**Attribution requirements.**
* **M‑specific attribution** requires **C1** (productive) and, for the behavioural statement, **C2** —
  i.e. the `A_with` vs `A_m_ablation` contrast. Passing via the `A_with` vs `A_without` branch **does
  not** confer M‑specificity (§7.1 Qualification 2).
* **Spatial‑M attribution** requires **C3**/**C4** (the `A_with` vs `C_scramble` comparison) **and** the
  Gate 6 four‑condition rule (§7.1), which remains the spatial‑attribution decision rule.

**Which claims receive FWER control.** **Only C1–C4.** All other contrasts — `R_Awith_vs_Awithout`,
`R_Awith_vs_nosender`, `R_Cscramble_vs_Awithout`, `R_Bwith_vs_Bwithout`, the `C_coupling_shuffle`
comparison, the greedy companion, and all recovery endpoints — are **secondary/descriptive**: reported
with **exact** p‑values and the existing per‑contrast Holm over `{R1, R2}`, but **without** confirmatory
status.

**Relationship to the existing machinery (explicit, not silent).** The existing per‑contrast Holm
(`HOLM_SCOPE = per_contrast`) is **retained for the secondary contrasts only**; the confirmatory family
is corrected by the fixed‑sequence procedure above. Per‑contrast Holm is **never** described as global
control. Adopting this hierarchy **explicitly changes the correction procedure for confirmatory
claims**; the sample size, thresholds, endpoint definitions, and the Gate 4/5/6 decision rules are
**unchanged**. The `b51_stats`/`b51_eval` implementation of C1–C4 is a Stage‑I code change to be made
**before** the confirmatory evaluation and is **implemented at Stage I and verified by
`multi_agent/b5_1_direct_m/b51_preflight.json` (PF6/PF7)**; Stage II remains unauthorized.
