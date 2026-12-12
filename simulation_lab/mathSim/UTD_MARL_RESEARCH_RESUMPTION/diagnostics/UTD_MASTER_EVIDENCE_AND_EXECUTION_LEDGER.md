# UTD Master Evidence and Execution Ledger

**Read-only consolidation audit.** No experiment was rerun; no frozen source, coefficient,
reward, or hyperparameter was modified; no Git operation was performed. This ledger is the
authoritative reference for what is established, what is inconclusive, what was contradicted,
what remains pending, and what must not change.

> **Revision 2 (2026-12-10).** Scope is bounded to `simulation_lab/mathSim` — the simulation/
> MARL line only. Two changes: (i) the Minecraft / in-game forward path (former §4 Stages 4–5 and
> the "proceed to Minecraft" recommendation in §7) is **removed** — it is out of scope and is no
> longer a candidate next step; (ii) the F7 entry carries an explicit **budget-sufficiency
> qualification** (§3) and the next milestone is **Stage 2b-D** — a redesigned, two-gate learning
> experiment. No result, number, frozen invariant, or evidence class was altered.

> **Revision 3 (2026-12-10).** Records Stage 2b-D **execution-infrastructure** work only. Added:
> the targeted design audit (`STAGE2B_D_DESIGN_AUDIT.md`), the two-gate preregistration
> (`STAGE2B_D_PREREGISTRATION.md`), the resolved §5 runtime gate (`STAGE2B_D_RUNTIME_GATE.md`:
> single-session FAIL retained; **block-scheduled PASS**; budget NOT reduced), and the
> episode-boundary checkpoint/resume implementation + isolated validation
> (`STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md`, result **CHECKPOINT/RESUME VALIDATED**). The
> Stage 2b-D milestone row is updated in §4 and infrastructure records are collected in §8. **No
> scientific parameter, result, number, frozen invariant, or evidence class was altered**, and no
> Gate-1/Gate-2 training or Stage 2b-D campaign was run.

> **Revision 4 (2026-12-10).** Records the **Stage 2b-D Gate 1** scientific campaign (arm A
> learnability control) and its determination. Added: established finding **E10** (§1), the Gate-1
> milestone update in §4, the Gate-1 artifacts in §6, infrastructure records **X6–X7** (§8), and an
> additive audit-conclusion point in §7. Result: **`Gate1 = PASS`** (G1-a/G1-b/G1-c each 5/5 seeds)
> against the preregistered criteria in `STAGE2B_D_PREREGISTRATION.md`, computed from
> `stage2b_d_gate1_runs/gate1_decision.json` and consolidated in `STAGE2B_D_GATE1_REPORT.md`. **No
> prior result, number, frozen invariant, or evidence class was altered**, and Gate 2 / Stage 3 /
> the randomized-location campaign were **not** started.

> **Revision 5 (2026-12-10).** Records the **Stage 2b-D Gate-2 preflight + diagnostic feasibility**
> investigation (non-registered). Added: the implementation preflight **X8** and the preflight
> findings **X9** (§8). Result: the registered randomized-location design **passes preflight** — arm
> masks / position / physics are correct, the reward is patch-specific, and at the registered `d = 4`
> band the memory channel is **informational** (perfect-reader hill-climb oracle discovery ≈**1.00**
> vs blind ≈**0.65**; spatially-scrambled-memory control ≈**0.02**). The *absolute* memory magnitude
> at the start band is **sub-threshold** (median observable `M ≈ 0.0095 < 0.10`), so the signal is
> usable only by **relative ordering**; the residual risk is therefore **PPO learnability**, not
> information access. The registered design was **not altered**, **no registered campaign training
> was run**, and a small (30-episode, seed 0) labelled diagnostic smoke was run and is
> **inconclusive by design**. Gate 2 / Stage 3 remain **not started** and require explicit
> authorization.

> **Revision 6 (2026-12-10).** Records the **Stage 2b-D Gate-2 one-seed learnability pilot**
> (non-registered diagnostic; user "Decision B"), run on a seed **outside** the registered set
> (`seed 6`), arms **A** and **B**, 250 episodes each, under the *registered* randomized-centre
> geometry, observation/reward configuration, checkpoint schema and RNG discipline (config
> fingerprint `937f907e…`, snapshot `5889ebc7e3ee20b5` — identical to Gate 1). Added: diagnostic
> record **X10** (§8) and the pilot section in §6. Result (**descriptive, N = 1**): on the primary
> estimator (sampled recovery on `E_prim`, 32 held-out geometries) arm **B ≈ 50.90** vs arm
> **A ≈ 2.29** (median 61.79 vs 1.70); B's advantage is **monotone** across the registered curve
> checkpoints (sampled-recovery Δ(B−A) ≈ 0.06 / 1.42 / 3.90 / 48.61 at eps 16 / 64 / 128 / 250);
> **policy divergence** grows (sampled action-distribution TV ≈ 0.45) and B's policy **entropy
> collapses** (≈1.58 → ≈0.67) while A stays near-uniform (≈1.58); B's held-out-centre `E_gen`
> recovery ≈ **57.46** ≈ its `E_prim` value, i.e. the policy appears to **transfer**. **Discovery
> is saturated** (A = 1.000, B = 0.875), so discovery is **uninformative** as a discriminator here
> (measure saturation, *not* a confound). **This is a non-registered diagnostic with N = 1**: it
> can **not** establish statistical superiority, can **not** attribute the effect to *useful
> spatial* memory (sham arm C / ablation arm D were **not** run), and does **not** establish
> generalization or Stage-3 readiness. **No registered parameter, result, number, frozen
> invariant, or evidence class was altered**; the registered Gate-2 campaign and Stage 3 remain
> **not started**.

> **Revision 7 (2026-12-10).** Records the **Stage 2b-D Gate-2 one-seed sham-arm extension** of the
> Decision-B pilot (non-registered diagnostic; user addendum "extend pilot: add sham C"). Arm **C**
> (spatial cell-permutation sham — channel-count- and marginal-preserving) was trained at **seed 6**,
> 250 episodes, under the *registered* geometry / observation / reward / checkpoint / RNG machinery
> (config fingerprint `937f907e…`, snapshot `5889ebc7e3ee20b5`). Arms **A** and **B** were loaded
> **read-only** from disk and **not** modified; seed 6 was **not** added to the registered six-seed
> set. Added: diagnostic record **X11** (§8). Result (**descriptive, N = 1**): on the primary
> estimator (sampled recovery, `E_prim`, 32 held-out geometries) arm **C ≈ 1.38** — level with the
> resource-baseline arm **A ≈ 2.29** and far below arm **B ≈ 50.90** (Δ(B−C) ≈ **49.52**; `E_gen`
> C ≈ 0.55 vs B ≈ 57.46); C's policy stayed **near-uniform** (entropy ≈1.59; action-distribution TV
> vs B ≈ **0.48**) and barely adapted from initialization (TV ≈0.14). **B's advantage therefore
> survives the sham contrast**: it is **not** explained by merely adding an extra observation channel
> with identical marginals — it requires the **spatially organised** (non-permuted) memory. This
> **supports the mechanism (useful-spatial-memory) reading over the generic-extra-channel
> alternative**, but remains a **non-registered N = 1 diagnostic** (no statistics; ablation arm D
> not run; no generalization claim). **No registered parameter, result, number, frozen invariant, or
> evidence class was altered**; the registered Gate-2 campaign and Stage 3 remain **not started**.

> **Revision 8 (2026-12-10).** Records the **Stage 2b-D Gate-2 one-seed M-ablation extension** of the
> Decision-B pilot (non-registered diagnostic; user decision "run arm D … keep the registered
> campaign unauthorized until D has been evaluated"). Arm **D** (`obs_mode="m_ablation"` — the memory
> field **M** only is zeroed, `blocks[:,1]==0`; the other four substrate fields A/D/B/S remain
> resident and spatially organised) was trained at **seed 6**, 250 episodes, under the *registered*
> geometry / observation / reward / checkpoint / RNG machinery (config fingerprint `937f907e…`,
> snapshot `5889ebc7e3ee20b5`). Arms **A/B/C** were loaded **read-only** from disk and **not**
> modified; seed 6 was **not** added to the registered six-seed set. Added: diagnostic record **X12**
> (§8). Result (**descriptive, N = 1**): on the primary estimator (sampled recovery, `E_prim`, 32
> held-out geometries) arm **D ≈ 50.00** — essentially **level with the full-UTD arm B ≈ 50.90**
> (Δ(B−D) ≈ **0.90**; action-distribution TV B↔D ≈ **0.056**; entropy B ≈0.67 vs D ≈0.70;
> adaptation-from-init TV B ≈0.51 vs D ≈0.55), and **far above** the resource baseline arm **A ≈
> 2.29** and the permutation sham arm **C ≈ 1.45**. That is, unlike the sham arm C (which collapsed to
> the A level once spatial organisation was destroyed, X11), the advantage **survives removing the M
> field entirely**. Taken with X11, the pilot's B-advantage therefore **requires spatially organised
> substrate structure but is not carried by the M field alone** — zeroing M leaves the effect intact,
> so the useful signal resides in the *remaining* spatially organised fields. **A single-policy nuance
> is recorded**: under **greedy** decoding D's recovery is much lower than B's (≈4.39 vs ≈26.85;
> B−D ≈22.46) with far lower discovery (0.094 vs 0.469), i.e. the sampled and greedy policies of D
> diverge — the **registered primary estimator is sampled**, on which B ≈ D. This remains a
> **non-registered N = 1 diagnostic** (no statistics; no generalization claim; not part of the
> registered campaign). **No registered parameter, result, number, frozen invariant, or evidence
> class was altered**; the registered Gate-2 campaign and Stage 3 remain **not started**.

> **Revision 9 (2026-12-10).** Records **execution** of the registered Stage 2b-D **Gate-2** campaign
> (4 arms {A,B,C,D} × 6 seeds {0..5} × 500 eps = 24 runs / 12,000 episodes) and one operational
> execution **deviation**, with **no** scientific change. The campaign was launched under the
> *registered* configuration (accelerated backend; numba `parallel=True` substrate
> `accelerated_substrate.py` SHA-256 `3a6033ec…` **unchanged**; snapshot `5889ebc7e3ee20b5`; config
> fingerprint `937f907e…`; RNG bases, geometry `geometry_for(seed,e)`, checkpoint schema
> `stage2b_d-ckpt-1` all unchanged). **Deviation (logged):** a user-proposed **two-worker** split
> (W1 = seeds 0,1,2; W2 = seeds 3,4,5; disjoint per-run directories; same output root) was attempted
> to shorten wall time; **both workers and the subsequent six-seed aggregation terminated with
> SIGSEGV** (`rc=-11`, signal 11), each within ≈15 s of launch, with the runner producing **no
> buffered output** (stdout to a pipe is lost on SIGSEGV) and one run directory left before even
> `run_meta.json` was written. The fault is **intermittent**: the same launch path could **not** be
> reproduced in controlled retries (a single runner, two concurrent runners, and two concurrent
> campaign parents all ran cleanly to a checkpoint), so **no root cause is asserted** — the working
> hypothesis (a numba/threading-layer interaction, the TBB layer being disabled on this host) is
> recorded as **UNRESOLVED**, and per the user's mandate was **not** "fixed" by changing threading,
> backend or numerical configuration. **Remediation (operational only):** reverted to the
> **registered single-worker** design and added a **retry-on-crash supervisor**
> (`gate2_single_worker_supervisor.sh`) that re-invokes the *unmodified* orchestrator on any
> non-zero exit, waits for the failed process tree to clear, resumes from the latest valid
> episode-boundary checkpoint (bit-identical by construction), preserves a log per attempt, never
> restarts a completed run (completed runs are skipped and episodes are never duplicated), and stops
> only after N consecutive attempts with **no episode progress**. **No** numerical, threading,
> reward, observation, action, RNG, geometry, checkpoint or arm-definition change was made; the
> accelerated backend is retained and **no fallback** to the reference substrate was introduced.
> Added: infrastructure record **X13** (§8).

> **Revision 10 (2026-12-12).** Records the **B5 receiver-production fine-tuning** (registered under
> **`MULTI_AGENT_B5_PREREGISTRATION.md` Rev 3.1 → Rev 3.2**): the additive `multi_agent/ma_receiver_train.py`
> trained the **P-B receiver** and its **training-matched C-Tr control** for **6 seeds each (`{500..505}`),
> 300 episodes, 800 steps** under the *registered* configuration (frozen `PPO_KW`; randomized deposit target
> over the opportunity lattice `{8,16,24}²`; frozen cyclic receiver starts; held-out env seeds `{600..602}`).
> **12 / 12 runs completed** (all `done_episodes = 300`); all 12 episode-boundary checkpoints preserved with
> recorded SHA-256. The **pre-registered learning-signal acceptance criteria were individually met**: **A**
> (train `r_harvest` curve increases; 65.567 → 74.884 aggregate, **6/6** seeds) = **true**; **B** (final
> HARVEST fraction **0.9361** ≥ `max(0.05, 3×prior)` = **0.35458**) = **true**; **C** (held-out trained
> HARVEST fraction **0.9420**, greedy **1.000** > untrained prior **0.1182**) = **true** →
> `exploitation_capable = true` (`"LEARNING SIGNAL CONFIRMED — receiver exploitation-capable"`). The
> **matched C-Tr control** — identical protocol, **5-action head** (HARVEST structurally unavailable) — shows
> held-out HARVEST fraction **0.0000** (all six seeds), confirming the contrast is **training-matched**, not
> trained-vs-untrained. Added: established finding **E11** (§1), milestone row (§4), infrastructure record
> **X14** (§8). One **operational, non-scientific** deviation (**D-B5-5**): the initial launch was interrupted
> after **8/12** runs (`pb 500–505`, `ctr 500–501`); the remaining **`ctr 502–505`** were completed by a
> resumed `nohup` invocation from episode 0 under the identical registered configuration (no re-tuning; no
> completed artifact overwritten). **No** scientific parameter, threshold, budget, distribution, reward,
> observation, action, RNG, or frozen source was changed; the frozen sources remain **`52bacdac…` /
> `e06d3878…` / `24b6b1c2…` / `3a6033ec…`** (unchanged). **The B5 campaign was NOT implemented and NOT run**,
> and **B6** remains not authorized. **Boundary:** E11 establishes **receiver capability under the training
> protocol** only; it does **not** establish that the receiver exploits **sender-created** substrate
> information, which is precisely B5's question.

> **Revision 11 (2026-12-12).** Records (a) the **B5 campaign implementation + preflight** and (b) a
> **pre-execution clarification** frozen under **`MULTI_AGENT_B5_PREREGISTRATION.md` Rev 3.2-C**.
> **Implementation (additive):** `multi_agent/ma_campaign.py` (registered arms A/B/C/D2/D1 + frozen R\*
> reference; estimators `T_recv`, `D_recv_harvest`, `D_recv`, `D_coll`; B5a pre-outcome null calibration;
> paired sign-flip + Holm over `{G3,G4,G5}`; atomic persistence + content-based resume). **No protected file
> was modified.** **Preflight:** `python multi_agent/ma_campaign.py --mode preflight` → **15/15 checks pass**
> (`multi_agent/stage_b5_campaign_preflight.json`); all **7** frozen SHA-256 and all **12** Rev 3.2 receiver
> checkpoints match; Gate-2 ckpt `8760b4ff…` unchanged. The `--mode campaign` gate raises `SystemExit` (not
> authorized). **Clarification (Rev 3.2-C, prereg §15 — pre-outcome, no design/threshold change):** **A1**
> froze the receiver↔evaluation-seed map as `eval_seed 1000+i ↔ trained P-B policy 500+i`; **A5** fixed the
> persistence criterion as an **operational definition** (delayed receiver harvest reward > deposit-off null
> mean + `m_R`), *not* a direct per-delay measurement of the isolated sender contribution. Neither changes the
> substrate equations or the main objective. **The B5 confirmatory campaign remains a separate authorization.**
> **Boundary unchanged:** E11 = receiver capability; B5 = sender-created-substrate attribution (R1/R2); B6 not
> authorized.

> **Revision 12 (2026-12-12).** Records the **Stage B5 confirmatory campaign** (§13 authorization given
> 2026-12-12) and its determination. **Executed:** the registered **84-episode** plan (seeds `{1000..1005}` ×
> directions `0→1`/`1→0` × arms A / A_without=D2 / B / C / D1 / persistence / observability), sampled policy,
> receiver = Rev 3.2 **P-B six-action** policy (A1-frozen map `1000+i ↔ pb_seed{500+i}`). **Result: `NO
> EVIDENCE`.** The sender **creates** substrate that **reaches the receiver's observation** — **G1 PASS**
> (ΔM `1.50419…`) and **G2 PASS** (obs effect `1.2425e-3`) — but the receiver's **behaviour does not depend**
> on it and **productive exploitation is not established**: `T_recv(A_with,D2) = 0.0` (**G3** null, p `1.0`),
> `T_recv(A_with,C) = 0.003125 ≪ 0.05` (**G4** null, p `0.13846`), `D_coll(A_with,B) = 0.0` (**G5** null, p
> `1.0`; `D_recv_harvest = 0.0`); **Holm family `{G3,G4,G5}` → 0 rejections** (`holm_reject_count = 0`). **G7
> persistence FAILS** (Arm-A delay curve `{75.667, 72.083, 68.300, 60.783}` — monotonically decreasing, no
> delay retains). Both directions are **identical** per seed (§10 role-reversal control satisfied) and the
> contrasted effect is null (**G6** symmetric-null; the decision artifact pools directions and emits no
> standalone G6 field — a disclosed reporting limitation). `T_recv = 0` was **verified genuine** (matched
> `seed1000/0→1`: `A_with` and `A_without` byte-identical action histograms — `[784,6,2,4,2,2]`, harvest
> `0.98`, `r_harvest 78.400` — despite substrate divergence `M_at_target 1.724` vs `0.219`), i.e. a real
> **behavioural invariance** of the `resource_only`, near-greedy receiver, not a wiring artifact. **R1
> (reception) is not achieved behaviourally; R2 (productive exploitation) is not achieved.** **Artifacts:**
> `multi_agent/stage_b5_campaign.json` (`5591c1a2…`), `multi_agent/multi_agent_decision.json` (`cae9b893…`),
> `multi_agent/stage_b5_thresholds.json` (`27c7e4c0…`), `multi_agent/campaign_runs/` (84 records, combined
> `e8dc5248…`); report **`diagnostics/MULTI_AGENT_RESULTS.md`** (§11 deliverable). **Pre-execution
> clarification (Rev 3.2-C §15):** **A1** froze the receiver↔seed map; **A5** the G7 persistence criterion is
> an **operational definition**, not a per-delay isolation of the sender's contribution. **Disclosed execution
> deviation `D-B5-6`:** a **greedy companion** pass (84 units, **argmax only**) was run as a **supplementary,
> non-gating** execution **outside the §8 84-episode budget** to satisfy §11's "sampled *and* greedy"
> reporting requirement; it used the **same** registered units/checkpoints/conditions, wrote to a **separate**
> output dir (`campaign_greedy_runs/`, all records labelled `companion: greedy`), and the **sampled dataset was
> SHA-verified untouched** (combined `e8dc5248…` unchanged; `0` sampled records labelled greedy). Greedy is
> **arm-invariant** too (HARVEST every step, `r_harvest 80.0`) → confirms the sampled null.
> **Reporting/implementation disclosures (outcome-neutral; no gate flips).** (i) **D-B5-7** — sign-flip
> p-values: the prereg registers **exhaustive** enumeration (`2^6 = 64`, exact `p = k/64`); the
> implementation **does enumerate all 64** (`B = 1 << n`; JSON `"B": 64`) **but applies the plus-one
> correction** `(k+1)/65`, a Monte-Carlo convention. Reported as exact `k/64` (G4 `0.125` vs impl.
> `0.13846…`; G5 `D_recv_harvest` `0.5` vs `0.50769…`; all other sign-flip tests `k = 64` → `1.0` either
> way). G4 stays above its Holm threshold and G5 stays non-significant under **either** convention. (ii)
> **D-B5-8** — **G6** is a **descriptive symmetric-null**, not an independent test: both directions are
> byte-identical per seed, but the decision artifact pools directions (`n = 6`) and emits **no standalone
> directional field**. (iii) **D-B5-9** — the campaign ran **84 episodes** (sampled) + **84 episodes**
> (greedy); the inferential unit is the paired `(seed, direction)` → **six paired seeds** (`{1000..1005}`);
> **not** `n = 84`. (iv) **G7** is reported as **"operational criterion not met"** (§15/A5) — the
> forced-rest delay protocol does not isolate the sender's *physical* persistence. **Three layers stand:**
> substrate deposition **established** (G1), observation effect **established** (G2), behavioural +
> productive-exploitation response **not established** (G3/G4/G5 null; R1/R2 not achieved). **No threshold,
> gate, estimator, arm, control, budget, or frozen source was changed after a result was seen; no
> recalibration used sampled or greedy outcomes.** Frozen SHA-256 unchanged (`52bacdac…` / `e06d3878…` /
> `24b6b1c2…` / `3a6033ec…`); Gate-2 ckpt `8760b4ff…` unchanged. **Boundary:** bounded negative under the
> **frozen configuration** only — it does **not** refute UTD in general and does **not** address **B6** learned
> sender–receiver coordination (**not authorized**). This closes the B5 question at **R1/R2 not achieved**;
> the substrate channel carries the sender's footprint, but this frozen resource-only receiver does not convert
> it into a behavioural or utility advantage.

> **Revision 13 (2026-12-12).** Records the **B5.1 Stage II** execution — "Direct-M Information Channel
> and Receiver-Learning Correction" under the Rev 4 specification (`MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md`,
> §13 = registered fixed-sequence C1–C4). **Executed in full:** (i) **training** Arms A (`full`, M visible)
> and B (`resource_only` control), 6 seeds each `{700..705}`, **300 episodes × 800 steps → 12/12 runs,
> 3,600/3,600 episodes**, matched initialization, atomic checkpoints, **0 saturation trips**; (ii)
> **checkpoint verification** — all 12 checkpoints identity/config-verified (`identity =
> ma_six_action_receiver_pb_v1`, `n_actions = 6`, `train_eps = 300`, correct arm/seed), manifest
> `all_verified = true` (combined SHA-256 `2ce6b737…`); (iii) **evaluation** of all **nine** registered
> conditions × both directions × six eval seeds `{1100..1105}`, policies resolved through the registered
> pairing `train_seed_for(eval_seed)` (`1100↔700 … 1105↔705`), zero load errors, all six contrasts
> `ANALYZED` — `sampled` primary plus a `greedy` companion (`D-B5.1-2`). **Result: `NO EVIDENCE`.** The
> **primary** M-specific productive contrast (C1: `A_with` vs `A_m_ablation`, R2) is **null** (exact
> p `0.59375`); the **fixed-sequence confirmatory hierarchy stops at C1** (`n_confirmed = 0`) and C2–C4
> are descriptive only. **Gates 4/5/6 all fail** (Gate 6 **not assessed** — no productive advantage to
> attribute; `adv_with 0.150` vs `adv_scr 0.517`). All secondary contrasts are null (largest `T_shift`
> = `0.0065 ≪ m_TV = 0.05`); receiver harvest is essentially **invariant** across the M-present /
> M-removed / M-scrambled Arm-A conditions (`A_with 72.57` ≈ `A_m_ablation 72.63` ≈ `C_scramble 72.93`).
> **Disclosed deviations (operational/reporting only):** **`D-B5.1-1`** — a pre-execution defect in
> `b51_eval.py` resolved the policy checkpoint by the **eval** seed instead of the trained policy
> (`train_seed_for` unused); reported before the affected run and corrected under explicit
> authorization, touching **only `b51_eval.py`** (no threshold/sample-size/endpoint/roster/statistical/
> substrate/PPO/numerical change; seeds preserved). **`D-B5.1-2`** — greedy companion run to a separate
> non-gating artifact to satisfy §6's "sampled *and* greedy" reporting. **`D-B5.1-3`** — the initial
> training-manifest script read the checkpoint metadata under the wrong key (`"metadata"` vs stored
> `"meta"`); a reporting-script defect only, fixed by regenerating the manifest. **Artifacts:**
> `b51_train_runs/` (12 ckpts), `b51_stage2/stage2_{provenance,training_manifest}.json`, `b51_eval_report.json`
> (`163e9a7b…`), `b51_eval_report_greedy.json` (`7ea9986c…`); report **`diagnostics/MULTI_AGENT_B5_1_RESULTS.md`**.
> Frozen sources unchanged (`52bacdac…`/`e06d3878…`/`24b6b1c2…`/`50e3cb73…`/`3a6033ec…`). **Boundary:**
> bounded negative under the **frozen configuration** (direct-M variant of the B5 question) — it does **not**
> refute UTD in general and does **not** address **B6** learned sender–receiver coordination (not authorized).

**Repository root:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Audit date:** 2026-12-10 (original consolidation); **updated 2026-12-12** (Revisions 11–13, Stage-B/B5 and B5.1 lines).
**Artifacts audited:** reports and JSON under `diagnostics/` and `multi_agent/` (Stage 0 through Stage 2b-B, plus the Stage-B/B5 receiver-production and confirmatory-campaign artifacts, and the B5.1 Stage-I package + Stage-II campaign under `multi_agent/b5_1_direct_m/`).

---

## 0. Evidence classification taxonomy

Every result carries exactly one of:

| class | meaning |
|---|---|
| **Established within tested scope** | Supported by a completed experiment under the tested conditions; not a general claim. |
| **Positive but preliminary** | Directionally supported, bounded sample/scope; not yet replicated broadly. |
| **Inconclusive** | The experiment did not answer its question (invalid opportunity, execution failure, or confounding). |
| **Negative within tested scope** | A claim contradicted by a valid experiment under the tested conditions. |
| **Untested** | No direct evidence yet. |

---

## 1. Established findings

| # | Finding | Evidence | Scope / caveat | Class |
|---|---|---|---|---|
| E1 | Java-faithful substrate and Python port are bit-identical on tested trajectories (max abs Δ = 0.0) | frozen `java_faithful_substrate.py`; differential validation; dormancy report | tested trajectories/workloads only | Established within tested scope |
| E2 | Accelerated backend (`AccelGrid`) reproduces the frozen reference on validated workloads | `accelerated_substrate.py`; Stage 2a/2b-A equivalence checks; activation hash `3a6033ec…` | broader/new workloads pending | Established within tested scope |
| E3 | Memory forms in the functional regime `impulse≈0.12`, low yield | Stage 0 (154 s, 54 rollouts) | tested parameter range only | Established within tested scope |
| E4 | Memory persistence across the tested horizons | Stage 1b; Stage 2b-A (peak M ≈ 0.381 at H=800) | tested snapshot/centre | Established within tested scope |
| E5 | Formation and recovery are distinct; recovery requires disengaging so `A<0.01` while `M>0.1` | Stage 0 (form-then-rest vs stay) | tested policies | Established within tested scope |
| E6 | A spatially organised memory field can guide a **scripted** seeker to exploit it | Stage 1b: true recovery 16.96 vs sham 0.00 vs blind 0.51, 6/8 pairs, sign-flip p=0.016 | 8 pairs; local-detectability exploitation; scripted policy only | Positive but preliminary |
| E7 | The opportunity-validated task is reachable at D=6, H=800 | Stage 2b-A: random 0.54, blind 0.88, scripted 0.97; 840/840 runs; selection D=6,H=800 | one snapshot/centre; three policies | Established within tested scope |
| E8 | With harvesting disabled, the substrate is action-invariant across arms (physical divergence exactly 0) | Stage 2a; Stage 2b-B seed 0; **Stage 2b-C all 3 seeds** | harvest-disabled configuration | Established within tested scope |
| E9 | A one-seed, four-arm block on 4 single-threaded workers completes in ~266–270 s, safely inside a 600 s session | Stage 2b-C blocks 1–3 (265.6 / 269.9 / 266.9 s) | this 4-CPU machine; no other workload | Established within tested scope |
| E10 | Under the registered Stage 2b-D Gate 1 budget (arm A, 500 eps, one worker), PPO training is **learnable** on the fixed-centre task: all 5 registered seeds improved sampled eval recovery from a near-zero baseline (0.00–1.27) to 12.76–31.49, and G1-a/G1-b/G1-c were each met 5/5 seeds | `stage2b_d_gate1_runs/gate1_decision.json`; `STAGE2B_D_GATE1_REPORT.md`; per-seed `gate1_seed.json` | Gate-1 learnability control only; arm A is resource-only (no memory channel); eval starts at D=6 lie outside the ≈2–3-cell memory horizon, so this is **not** a memory-utility result | Established within tested scope |
| E11 | Under the registered **B5 §D5-7** fine-tuning protocol (P-B six-action receiver + training-matched C-Tr control; 6 seeds each, 300 eps, 800 steps), the **P-B receiver passes its pre-registered learning-signal criterion** and is **exploitation-capable**: **A** train `r_harvest` curve increases (65.567→74.884, 6/6 seeds), **B** final HARVEST fraction **0.9361 ≥ `max(0.05,3×prior)=0.35458`**, **C** held-out trained HARVEST fraction **0.9420** (greedy **1.000**) > untrained prior **0.1182** → `exploitation_capable = true`; the matched **C-Tr** control (5-action head) harvests **0.0000** | `multi_agent/stage_b5_receiver_learning.json` (SHA-256 `fedeebce…`); `multi_agent/receiver_train_runs/*.pt` (SHA-256 in prereg §D5-7); `ma_receiver_train.py` (`78d31810…`) | **Receiver capability under the training protocol only** — establishes *that a trained receiver can learn to harvest its own task reward*; does **NOT** establish exploitation of **sender-created** substrate information (no sender/no-sender attribution contrast was run — that is B5's question). Verdict is **report-preserved, not independently re-verified**; scope = the frozen substrate/config/budget | Established within tested scope (capability); attribution to sender-created substrate = **Untested** |

## 2. Inconclusive findings

| # | Finding | Evidence | Why inconclusive | Class |
|---|---|---|---|---|
| I1 | Original Stage 1 true-vs-sham effect | `STAGE1_TRUE_VS_SHAM_REPORT.md` | confounded design; superseded by Stage 1b | Inconclusive |
| I2 | PPO screen at 500 steps / far start | Stage 2a (277.2 s, 8/8 runs) | opportunity check failed (random/initial never reached patch) | Inconclusive |
| I3 | PPO learned exploitation at D=6,H=800 (Stage 2b-B attempt) | Stage 2b-B (8/12 complete, 4 partial) | campaign exceeded 600 s ceiling; not all runs complete. **Resolved separately by Stage 2b-C → see F7** | Inconclusive (2b-B only) |
| I4 | Broader backend parity under new workloads | — | only previously tested workloads validated | Inconclusive / Untested |

## 3. Failed hypotheses (contradicted within tested scope)

| # | Hypothesis | Contradicting evidence | Class |
|---|---|---|---|
| F1 | Default Stage C settings (`impulse 0.037`, `yield 10`) support functional memory | Stage 0 + dormancy report: memory below functional threshold; null result explained | Negative within tested scope |
| F2 | The B-vs-M evaluation difference reflects a functional memory channel | Dormancy report: sub-threshold training-time perturbation; observations byte-identical at evaluation | Negative within tested scope |
| F3 | Recovery can be collected while continuously harvesting | Stage 0: activation stays high (`A≥0.01`), so recovery never fires | Negative within tested scope |
| F4 | `resource_regen_rate` is a useful lever in these policy families | Stage 0: rows identical across regen values | Negative within tested scope |
| F5 | A 500-step horizon from a ~20-cell start gives PPO a realistic learning opportunity | Stage 2a opportunity check failed | Negative within tested scope |
| F6 | A single-worker benchmark linearly extrapolates to a 4-worker campaign under 600 s | Stage 2b-B: 127.7 s bench → 516 s projected; actual 601.6 s; ~1.7× per-run contention | Negative within tested scope |
| F7 | PPO learns to exploit spatially organised UTD memory under the registered budget (D=6, H=800, 16 episodes, this PPO config) | **Stage 2b-C**: 12/12 complete, all controls valid, block gate passed; B eval recovery 0.00/19.12/0.00 vs controls, B never exceeds any control in any seed, L1–L5 all fail | Negative within tested scope (NO EVIDENCE) — **budget-sufficiency not demonstrated** (see qualification below) |

> **F7 budget-sufficiency qualification.** The tested budget was **16 episodes × 800 steps = 12,800
> environment steps**, trained at **one PPO update per episode** (`epochs=4`, `mini_batch_size=128`
> ⇒ ⌊800/128⌋·4 = **24 gradient updates/episode**, ≈**384 total**). This budget was **not
> demonstrated to be sufficient** for a sparse-reward spatial search task. Two points prevent F7 from
> being read as a capability ceiling: (i) the trained policies remained **high-entropy** (training
> entropy ≈1.3–1.5 against the 1.609 maximum), so the greedy evaluator's repeated constant actions
> reflect **argmax over a near-uniform distribution**, not a confidently collapsed policy; (ii) the
> tested configuration also carries a **positional-shortcut and information-access confound** (fixed
> patch at (16,16), fixed cardinal eval starts, memory detectable only within ≈1–2 cells while starts
> are at D=6). F7 therefore stands as a bounded negative **for the exact registered configuration
> only**, and must **not** be used as evidence that the broader learning approach cannot work. These
> distinctions are the object of the Stage 2b-D redesign (`STAGE2B_D_DESIGN_AUDIT.md`,
> `STAGE2B_D_PREREGISTRATION.md`).

## 4. Pending milestones

| milestone | purpose | status | blocking dependency |
|---|---|---|---|
| **Stage 2b-C — Reliable PPO completion** | Complete the learned-agent test with the unchanged design and L1–L5, using a contention-safe execution budget | **Complete — NO EVIDENCE** (12/12 runs; L1–L5 fail; labelled in `STAGE2B_C_REPORT.md`) | — |
| Stage 3 — Learned-agent mechanism verification | Establish that any learned behaviour depends on genuine spatial memory (correspondence, ablation, sham, recovery, policy stability, varied starts) | **Cannot run as designed** — no positive learned behaviour exists to verify. Deferred until a positive Stage 2b-D result | a positive Stage 2b-D (not yet obtained) |
| **Stage 2b-D — Redesigned learning experiment (Gate 1 → Gate 2)** | Establish task learnability under a validated budget (Gate 1: fixed-patch, position-visible control), then test genuine substrate-mediated information use (Gate 2: randomized patch location, position retained, memory-attribution across A/B/C/D) | **Gate 1 COMPLETE — PASS** (arm A, seeds 0–4, 500 eps each; G1-a/G1-b/G1-c each 5/5). Gate 2 **not** started — awaiting separate explicit authorization | Gate 2 requires explicit separate sign-off (not yet granted) |
| **Stage B / B5 — Receiver production (§D5-7)** | Produce a receiver that is **exploitation-capable under the registered learning protocol** (P-B six-action transfer+extend; training-matched C-Tr control) so B5's R2 claim is structurally reachable | **Complete — receiver exploitation-capable** (12/12 runs; individual A/B/C results all `true`; `exploitation_capable = true`) — **E11** | — |
| **Stage B / B5 — Indirect-coordination campaign** | Establish **sender-created** substrate attribution (R1 reception `T_recv`; R2 exploitation `D_recv_harvest`) — the sender/no-sender contrast that E11 does *not* provide | **Complete — NO EVIDENCE** (84/84 units; G1/G2 PASS — deposit reaches the receiver's observation; G3/G4/G5 Holm non-rejections; G7 fails; R1/R2 **not** achieved) — `stage_b5_campaign.json` (`5591c1a2…`); `MULTI_AGENT_RESULTS.md`. Greedy companion (`D-B5-6`) = supplementary/non-gating | — (Rev 3.2-C clarification frozen; §13 authorization given 2026-12-12; outcome recorded in Revision 12) |
| **Stage B / B5.1 — Direct-M information channel and receiver-learning correction** | Test whether a receiver that **directly observes M** exploits a sender-created M trace **because of M** (primary = M-specific productive contrast `A_with` vs `A_m_ablation`, R2; Rev 4 fixed-sequence C1–C4) | **Complete — NO EVIDENCE** (training 12/12, 3,600 eps; all 12 ckpts verified; 9 conditions × 2 dirs × 6 seeds, 0 errors; C1 null p `0.59375`, hierarchy stops at C1; Gates 4/5/6 fail) — `MULTI_AGENT_B5_1_RESULTS.md`; `b51_eval_report.json` (`163e9a7b…`). Greedy companion (`D-B5.1-2`) = supplementary/non-gating | — (Stage II authorized 2026-12-12 under Rev 4; outcome recorded in Revision 13) |
| Stage 6 — Independent scientific audit | Mathematical consistency, dynamical stability, sensitivity, reproducibility, alternative explanations; simulation vs computational claims separated | Future | Stage 2b-D results |
| Broader runtime parity | Re-validate backend parity under new workloads | Pending | any new workload |

**Untested claims:** generalisation to unseen farmer paths/starts/seeds; whether any different
learning budget/architecture could learn exploitation (this is precisely the Stage 2b-D question);
any general UTD/MARL-superiority claim. (PPO learned exploitation under the registered 16-episode
budget is no longer untested — it is a bounded negative, F7, subject to the budget-sufficiency
qualification in §3.)

## 5. Frozen invariants

### 5.1 Frozen source files (SHA-256, verified)

| file | SHA-256 |
|---|---|
| `UTD_STAGE_C_CALIBRATION/scripts/java_faithful_substrate.py` | `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5` |
| `UTD_STAGE_C_CALIBRATION/scripts/faithful_marl_env.py` | `e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377` |

Accelerated backend activation hash observed: `3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13`.

### 5.2 Reward and recovery coefficients (unchanged)

`reward_resource=1.0`, `reward_degradation=-0.5`, `reward_recovery=0.3`, `reward_survival=0.01`,
`initial_resource=100.0`; recovery gate `A<0.01 ∧ M>0.1`; economic-rest gate `M>0.333`.

### 5.3 Task substrate parameters (unchanged for the learned-agent test)

`impulse_magnitude=0.12`, `harvest_yield=0.1`, `resource_regen_rate=0.02`; farmer dwell 140/cell +
cooldown 160; centre (16,16); start distance D=6; horizon 800; harvesting structurally disabled;
5-action map `0→REST,1→N,2→S,3→E,4→W`.

### 5.4 PPO configuration (unchanged)

`obs_dim=32`, `hidden=64`, 5 actions, `lr=3e-4`, `gamma=0.99`, `lam=0.95`, `clip=0.2`,
`entropy_coeff=0.01`, `value_coeff=0.5`, `grad_clip=0.5`, 4 epochs, minibatch 128.

### 5.5 Experimental protocol invariants

- Seeds 0,1,2; arms A resource-only, B full, C sham, D M-ablation.
- 16 training episodes × 800 steps; cyclic 8-compass training starts; eval starts N,E,S.
- Matched per-seed actor initialisation across arms; isolated RNG streams; independent sham
  permutations; atomic per-run writes; all runs (including failures) preserved.
- L1–L5 criteria fixed; no post-hoc threshold changes, no seed exclusion, no selective rerun.
- No Git operations; no frozen-source edits; no coefficient/hyperparameter tuning.

## 6. Artifact inventory and reproducibility from preserved data

All JSON files parse successfully. "Re-aggregation" means the published summary can be recomputed
from the preserved records without new execution; it does not mean a full re-run was performed here.

| artifact | size | role | re-aggregation possible |
|---|---|---|---|
| `diagnostics/MEMORY_DORMANCY_RESOLUTION_REPORT.md` + `memory_dormancy_diagnostic.json` | 10 KB / 3 KB | dormancy contradiction resolution | yes |
| `diagnostics/STAGE0_REGIME_SCAN_REPORT.md` + `stage0_regime_scan.json` | 6.5 KB / 66 KB | regime identification (54 rollouts) | yes |
| `diagnostics/STAGE1_TRUE_VS_SHAM_REPORT.md` + `stage1_true_vs_sham.json` | 5.3 KB / 41 KB | confounded Stage 1 (not evidence) | yes |
| `diagnostics/STAGE1B_FARMER_SEEKER_REPORT.md` + `stage1b_farmer_seeker.json` | 9.2 KB / 1.2 MB | scripted spatial exploitation | yes |
| `diagnostics/STAGE2A_PPO_SCREEN_REPORT.md` + `stage2a_ppo_screen.json` + `stage2a_runs/` (8) | 6.1 KB / 18.6 MB | 500-step PPO screen (inconclusive) | yes |
| `diagnostics/STAGE2B_A_REPORT.md` + `stage2b_a_opportunity.json` | 5.4 KB / 31 KB | opportunity calibration (840 runs) | yes |
| `diagnostics/STAGE2B_B_PPO_REPORT.md` + `stage2b_b_ppo.json` + `stage2b_b_runs/` (12: 8 complete, 4 partial) | 8.3 KB / 151 KB | learned-agent test (inconclusive) | yes |
| `diagnostics/stage2b_b_ppo_validation.json` | 1.4 KB | pre-PPO harness validation | yes |
| `diagnostics/STAGE2B_C_REPORT.md` + `stage2b_c_ppo.json` + `stage2b_c_runs/` (12) | ~10 KB / ~150 KB | reliable completion campaign (12/12 complete, NO EVIDENCE) | yes |
| `diagnostics/stage2b_c_block{0,1,2}.json` + `stage2b_c_ppo_validation.json` | small | block timings/gates and pre-PPO validation | yes |
| `diagnostics/STAGE2B_D_DESIGN_AUDIT.md` + `stage2b_d_audit.json` | small | Stage 2b-D targeted design audit | yes |
| `diagnostics/STAGE2B_D_PREREGISTRATION.md` | small | Stage 2b-D two-gate preregistration | — (spec) |
| `diagnostics/STAGE2B_D_RUNTIME_GATE.md` + `stage2b_d_runtime_gate.json` | small | §5 runtime gate (single-session FAIL; block-scheduled PASS) | yes |
| `diagnostics/stage2b_d_randomized_opportunity.py` + `.json` | small | randomized-location opportunity precondition | yes |
| `diagnostics/STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md` + `stage2b_d_checkpoint_validation/**` | small | episode-boundary checkpoint/resume infra + validation (Tests A–F) | n/a (infra) |
| `diagnostics/stage2b_d_ckpt.py`, `stage2b_d_ckpt_harness.py`, `stage2b_d_ckpt_validation.py` | small | checkpoint module + block harness + validation harness | n/a (infra) |
| `diagnostics/STAGE2B_D_GATE1_REPORT.md` | small | consolidated Gate-1 report (completeness, G1-a/b/c, accounting, inventory) | yes (from preserved JSON) |
| `diagnostics/stage2b_d_gate1_runner.py`, `stage2b_d_gate1_eval.py`, `stage2b_d_gate1_selftest.py` | small | Gate-1 runner + eval machinery + isolated self-test (not registered evidence) | n/a (infra) |
| `diagnostics/stage2b_d_gate1_runs/gate1_decision.json` | small | registered Gate-1 decision (`Gate1 = PASS`) + baselines/thresholds | yes |
| `diagnostics/stage2b_d_gate1_runs/seed_{0..4}/` (run_meta, latest.ckpt.pt, blocks/, curve/, gate1_seed.json) | small | Gate-1 per-seed evidence: 5 blocks each, 5 curve points, final/initial sampled+greedy eval | yes |
| `multi_agent/ma_receiver_train.py` | small | B5 §D5-7 fine-tuning + acceptance module (additive; SHA-256 `78d31810…`) | n/a (code) |
| `multi_agent/stage_b5_receiver_learning.json` | small | B5 §D5-7 acceptance report (A/B/C results, per-seed curves, held-out; SHA-256 `fedeebce…`) | yes (from preserved JSON) |
| `multi_agent/receiver_train_runs/` (12 `*.pt` + 12 `*.progress.json` + `train.log`, `train_resume.log`, `accept.log`) | small | B5 §D5-7 per-run checkpoints (all `done_episodes = 300`) + logs; SHA-256 in prereg §D5-7 | n/a (run artifacts) |

**Preservation rule:** `diagnostics/stage2b_b_runs/` (12 files) and `stage2b_b_ppo.json` are
archived evidence for the inconclusive Stage 2b-B. They must not be overwritten, edited, deleted,
or combined with any other campaign to manufacture a complete dataset. Stage 2b-C
(`stage2b_c_runs/`, `stage2b_c_ppo.json`) is a **separate, independent** 12-run dataset and must
likewise never be merged with Stage 2b-B. Stage 2b-D Gate 1
(`stage2b_d_gate1_runs/`) is a **separate, independent** 5-run dataset (arm A only) and must
likewise never be overwritten, edited, or merged with any other campaign. The B5 receiver-training
runs (`multi_agent/receiver_train_runs/`, 12 checkpoints) are a **separate, independent** dataset for
the **receiver-production** step only; they must likewise never be overwritten, edited, or merged with
any B5 campaign artifact.

**Key recorded numbers (verified against reports):**
- Stage 0: 154 s; 54 rollouts; regime `impulse 0.12`, `yield 0.1`, `regen 0.02`.
- Stage 1b: 154.2 s; 8 pairs; true 16.96 / sham 0.00 / blind 0.51 recovery; p=0.016; reach 267–858 steps.
- Stage 2a: 277.2 s; 8/8 runs; divergence 0; INCONCLUSIVE (opportunity false); peak M ≈0.381.
- Stage 2b-A: 13.9 s; 840/840 runs; selected D=6,H=800; random 0.54 / blind 0.88 / scripted 0.97.
- Stage 2b-B: 127.7 s bench; 516 s projected; 601.6 s actual; 8 complete / 4 partial; INCONCLUSIVE;
  4-worker contention ≈1.7×; seed-0 descriptive: B 0.00, A 23.24, C 0.00, D 19.12 eval recovery.
- Stage 2b-C: blocks 265.6 / 269.9 / 266.9 s (all ≤420 s gate); 12/12 complete; controls valid;
  eval recovery A 14.12, **B 6.37**, C 12.25, D 12.75; B discovery 0.00/0.33/0.00; L1–L5 fail;
  label **NO EVIDENCE**. All recoveries were axis-aligned approach + farmer parking (796/800 steps).
- Stage 2b-D Gate 1: arm A, seeds 0–4, 500 eps each, one worker; 25 blocks (5/seed), stops
  `ceiling×4 + complete`; resume pattern `[false, true, true, true, true]` per seed; total training
  wall 13452.5 s = 3.74 h; peak RSS ≈725.5 MiB; min MemAvailable ≈2070.8 MiB. Final sampled eval
  recovery 19.71 / 12.76 / 31.49 / 14.52 / 17.92; final greedy 32.77 / 48.38 / 51.18 / 21.40 /
  43.20; discovery (sampled) 1.00 for all seeds; random baseline recovery 0.3781 / discovery 0.4883;
  G1-b threshold 0.51. G1-a/G1-b/G1-c each **5/5** → **`Gate1 = PASS`**.
- B5 §D5-7 receiver production: P-B + C-Tr, 6 seeds each `{500..505}`, 300 eps × 800 steps; **12/12** complete
  (all `done_episodes = 300`); P-B train `r_harvest` 65.567 → 74.884 (first/last 20 %, 6/6 seeds);
  final HARVEST fraction **0.9361** (threshold 0.35458); held-out HARVEST fraction **0.9420** (greedy
  **1.000**) vs untrained prior **0.1182**; C-Tr held-out **0.0000** (all seeds). A/B/C each **true** →
  `exploitation_capable = true`. Report `fedeebce…`; modules/checkpoints per §8 X14 / prereg §D5-7.

## 7. Audit conclusions

1. The evidence base is internally consistent and its preserved data are sufficient to re-derive
   the published summaries.
2. Stage 2a failed on opportunity and Stage 2b-B failed on execution; neither is evidence about UTD
   memory utility.
3. Stage 2b-C resolved the learned-agent question under the registered scope: 12/12 runs completed
   with valid controls, and **B never exceeded any control in any seed** (L1–L5 fail). The
   registered label is **NO EVIDENCE**, classified here as **Negative within tested scope** for the
   specific claim (F7). This is a bounded negative, not proof that no learning is possible under a
   different budget or architecture.
4. Because no positive learned behaviour exists, **Stage 3 mechanism verification cannot run as
   designed**. The programme therefore proceeds to **Stage 2b-D** — a redesigned, two-gate learning
   experiment that first establishes task learnability (Gate 1) and then tests genuine
   substrate-mediated information use (Gate 2). It must not be started implicitly: it is gated on
   the Stage 2b-D preregistration and its runtime gate.
5. No broader UTD or physical claim is advanced by Stage 2b-C. The ledger entry for learned
   exploitation is now explicit: bounded negative, **bounded to the tested budget** (§3
   qualification), not "untested" and not "positive".
6. Stage 2b-D **Gate 1** resolved the learnability question under the registered scope: arm A,
   5/5 seeds, G1-a/G1-b/G1-c each 5/5 → **`Gate1 = PASS`** (E10). This establishes only that the
   fixed-centre task is *learnable* under the validated budget; because arm A carries no memory
   channel and the eval starts lie outside the memory horizon, Gate 1 is **not** a memory-utility
   result and does not revise F7, Stage 2b-C, or any §1–§3 classification. Gate 2 — the
   substrate-memory attribution test — requires a separate explicit authorization and was not
   started.
7. On the **Stage B / B5** line, the §D5-7 **receiver-production** step is now complete (E11 / X14):
   a trained P-B six-action receiver passes its pre-registered learning-signal criterion and is
   **exploitation-capable under the training protocol** (held-out HARVEST 0.942 vs prior 0.118; matched
   C-Tr control 0.000). This is **capability**, not **attribution**: it does **not** establish that
   the receiver exploits **sender-created** substrate information, and it does not revise F7 or any
   §1–§3 classification. The **B5 campaign** (reception `T_recv` + exploitation `D_recv_harvest`
   attribution) was **not implemented or run** and remains gated (prereg §13); **B6** likewise not
   authorized.
8. On the **B5.1** line (direct-M information channel, Rev 4), Stage II has now been **executed in
   full** (Revision 13 / X15). The registered confirmatory result is **`NO EVIDENCE`**: the primary
   M-specific productive contrast (C1, `A_with` vs `A_m_ablation`, R2) is null (exact p `0.59375`),
   the fixed-sequence hierarchy stops at C1, and Gates 4/5/6 fail (Gate 6 not assessed). Receiver
   behaviour is essentially invariant across the M-present / M-removed / M-scrambled Arm-A conditions.
   This is a **bounded negative under the frozen configuration** (the direct-M variant of the B5
   question) and does **not** revise F7, Stage 2b-C, E10, E11, or any §1–§3 classification; it does
   **not** address **B6** (learned sender–receiver coordination, not authorized).

## 8. Execution-infrastructure records (non-scientific)

These entries record **execution capability**, not scientific findings, and carry **no** evidence
class. They do not alter any §1–§3 classification.

| # | Record | Evidence | Notes |
|---|---|---|---|
| X1 | Stage 2b-D preregistered as a two-gate design (Gate 1 learnability → Gate 2 randomized-location attribution) | `STAGE2B_D_PREREGISTRATION.md`; `STAGE2B_D_DESIGN_AUDIT.md` | design only; no run |
| X2 | §5 runtime gate resolved: single-session = **FAIL** (retained); block-scheduled = **PASS**; registered budget (500 eps/run, 25 runs) **NOT** reduced | `STAGE2B_D_RUNTIME_GATE.md`; `stage2b_d_runtime_gate.json` | ≈55 resumable sessions at 4 workers (4-worker figure **superseded**, see X5) |
| X3 | Frozen `PPOAgent.save_checkpoint` is incomplete (uncalled, raises, no RNG/identity/schema/atomicity); superseded by out-of-line `stage2b_d_ckpt.py` | source audit; §1 of the validation report | frozen source **unmodified** |
| X4 | Episode-boundary checkpoint/resume is **bit-identical** (uninterrupted vs 2+2 resume vs 1+1+1+1 chain; arm B and sham arm C) and passes failure-handling and accounting tests | `STAGE2B_D_CHECKPOINT_RESUME_VALIDATION.md`; `stage2b_d_checkpoint_validation/**` | verdict **CHECKPOINT/RESUME VALIDATED**; isolated config, not a campaign |
| X5 | Safe worker count on this machine is **1** (peak RSS ≈724 MiB/worker; MemAvailable ≈1.44 GiB) — four workers **not** viable | `stage2b_d_checkpoint_validation/worker_memory.json` | single-worker campaign projection ≈**19.8 h** (supersedes X2 4-worker ≈9.13 h) |
| X6 | Stage 2b-D **Gate 1 campaign executed** (arm A, seeds 0–4, 500 eps, one worker) via the validated block harness: 25 blocks, all episode-boundary stops, resume pattern `[false,true,true,true,true]`/seed, total 13452.5 s; config fingerprint + snapshot hash identical across all blocks | `stage2b_d_gate1_runs/seed_{0..4}/` (run_meta, blocks, curve) | measured peak RSS ≈725.5 MiB; min MemAvailable ≈2070.8 MiB; actual wall 3.74 h (below X5's 19.8 h projection, machine freed) |
| X7 | Gate-1 decision computed from registered criteria → **`Gate1 = PASS`** (G1-a/G1-b/G1-c each 5/5 seeds) | `stage2b_d_gate1_runs/gate1_decision.json`; `STAGE2B_D_GATE1_REPORT.md` | scientific result recorded as E10 (§1); Gate 2 not started |
| X8 | Gate-2 execution stack **implemented** (§10 geometry/eval/stats runner, checkpointed block harness, two-tier eval, sign-flip + Holm–Bonferroni) and **design-preflight validated**: arm observation masks (A substrate-zero, D memory-zero, C sham-scrambled, B full), position present in every arm, physics action-invariant across arms, HARVEST structurally disabled | `stage2b_d_gate2_{common,runner,eval,stats,campaign,selftest}.py`; `stage2b_d_gate2_preflight.json` P0 | non-registered; frozen sources/modules imported **unmodified** |
| X9 | Gate-2 **preflight + diagnostic feasibility** (non-registered): memory channel is **informational** at the registered `d=4` band (oracle discovery ≈1.00 vs blind ≈0.65; scrambled-memory control ≈0.02; oracle ttd ≈3 steps) but **sub-threshold in magnitude** at start (median observable `M ≈ 0.0095`, max ≈0.019, none ≥0.10). 30-episode labelled diagnostic smoke (A/B/C/D, seed 0) **inconclusive** (near-uniform, all recoveries→0) — consistent with Gate-1's ~500-episode learnability floor | `stage2b_d_gate2_preflight.json`; `stage2b_d_gate2_preflight.py` | preflight verdict **ACCESSIBLE / proceed**; residual risk = PPO **learnability**, not access. Registered design unchanged. |
| X10 | Gate-2 **one-seed learnability pilot** (non-registered diagnostic; seed **6** ∉ registered seeds, arms **A/B**, 250 eps, registered geometry/eval/checkpoint machinery reused unmodified) → **arm B shows a large, checkpoint-monotone, transferable sampled-recovery advantage over arm A** (`E_prim` ≈50.90 vs ≈2.29; `E_gen` ≈57.46 vs ≈1.25) with policy divergence (TV ≈0.45) and entropy collapse (1.58→0.67); **discovery saturated** (A 1.000, B 0.875) so uninformative | `stage2b_d_gate2_pilot.py`; `stage2b_d_gate2_pilot_seed6/pilot_report.json`, `arm{A,B}_seed6/` | **N = 1 diagnostic** — not a statistical confirmation; **mechanism not attributed** (sham C / ablation D not run). Registered campaign **not** started. |
| X11 | Gate-2 **one-seed sham-arm extension** (non-registered diagnostic; seed **6**, arm **C** only, 250 eps; A/B loaded **read-only**; registered machinery reused unmodified) → **sham C tracks baseline A, not B** (`E_prim` sampled ≈1.38 vs A ≈2.29 vs B ≈50.90; Δ(B−C) ≈49.52; `E_gen` C ≈0.55 vs B ≈57.46), C stays **near-uniform** (entropy ≈1.59; TV vs B ≈0.48; adaptation-from-init TV ≈0.14) → **B's advantage is not attributable to a generic extra observation channel; it requires the spatially organised memory** | `stage2b_d_gate2_pilot.py` (extended); `stage2b_d_gate2_pilot_seed6/pilot_report_shamC.json`, `armC_seed6/` | **N = 1 diagnostic** — **supports (does not establish)** the mechanism reading; ablation arm **D** not run; seed 6 **not** added to registered set; registered campaign **not** started. |
| X12 | Gate-2 **one-seed M-ablation extension** (non-registered diagnostic; seed **6**, arm **D** only (`m_ablation`, memory field **M** zeroed), 250 eps; A/B/C loaded **read-only**; registered machinery reused unmodified) → **ablation D ≈ full-UTD B** (`E_prim` sampled D ≈50.00 vs B ≈50.90 vs A ≈2.29 vs C ≈1.45; **Δ(B−D) ≈0.90**; TV B↔D ≈0.056; entropy B ≈0.67 / D ≈0.70; adaptation-from-init TV B ≈0.51 / D ≈0.55), but under **greedy** decoding D ≪ B (≈4.39 vs ≈26.85; B−D ≈22.46) → the advantage **survives removal of the M field** and is **not carried by M alone**; it resides in the **remaining spatially organised** substrate fields (consistent with X11's spatial-organisation requirement) | `stage2b_d_gate2_pilot.py` (extended); `stage2b_d_gate2_pilot_seed6/pilot_report_ablationD.json`, `armD_seed6/` | **N = 1 diagnostic** — no statistics, no generalization claim; seed 6 **not** added to registered set; registered campaign **not** started. |
| X13 | Gate-2 **registered campaign execution** started (single worker, 4 arms × seeds 0–5 × 500 eps = 24 runs) under a **retry-on-crash supervisor** that resumes from the last valid episode-boundary checkpoint on any non-zero exit | `gate2_single_worker_supervisor.sh`; `gate2_single_worker_supervisor.log`, `gate2_worker_attempt_*.log`, `stage2b_d_gate2_runs/` | A user-proposed **two-worker** split was attempted then reverted after **both workers + the aggregation SIGSEGV'd** (`rc=-11`); fault **intermittent / not reproduced**; root cause **UNRESOLVED**; accelerated backend and all numerical/threading config **unchanged** |
| X14 | **B5 §D5-7 receiver-production fine-tuning executed** by the additive `multi_agent/ma_receiver_train.py`: **12/12 runs** (P-B `{500..505}` + C-Tr `{500..505}`; 300 eps × 800 steps; frozen `PPO_KW`; randomized deposit target `{8,16,24}²`; frozen cyclic receiver starts), all `done_episodes = 300`, all 12 episode-boundary checkpoints preserved (SHA-256 in prereg §D5-7; report `stage_b5_receiver_learning.json` = `fedeebce…`; module = `78d31810…`). Acceptance computed from the registered criteria → **A/B/C individually `true`** → `exploitation_capable = true`. **Operational deviation D-B5-5:** initial launch interrupted after 8/12; `ctr 502–505` completed by a resumed `nohup` invocation from ep 0 under identical registered config (no re-tuning; no completed artifact overwritten). | `multi_agent/receiver_train_runs/` (12 `*.pt` + `*.progress.json`, `train.log`, `train_resume.log`, `accept.log`); `multi_agent/stage_b5_receiver_learning.json`; prereg §D5-7 | **Capability-only** record (scientific reading is **E11**, §1); **B5 campaign NOT implemented / NOT run**; no frozen source changed (`52bacdac…`/`e06d3878…`/`24b6b1c2…`/`3a6033ec…`) |
| X15 | **B5.1 Stage II campaign executed** under Rev 4: training 12/12 runs (A/B × `{700..705}`, 300 eps × 800 steps = 3,600 eps; 0 saturation trips), all 12 checkpoints identity/config-verified (`all_verified = true`; combined SHA `2ce6b737…`), then all **nine** evaluation conditions × both directions × six eval seeds `{1100..1105}` (`sampled` + `greedy` companion), 0 load errors, all contrasts `ANALYZED`. Policies resolved via the registered pairing `train_seed_for(eval_seed)` (`1100↔700 … 1105↔705`). **Deviations:** `D-B5.1-1` (pre-execution `b51_eval.py` checkpoint-path defect — reported then fixed under explicit authorization, **only** `b51_eval.py`), `D-B5.1-2` (greedy companion = supplementary/non-gating), `D-B5.1-3` (training-manifest reporting-script key error, fixed). Frozen sources unchanged (`52bacdac…`/`e06d3878…`/`24b6b1c2…`/`50e3cb73…`/`3a6033ec…`). | `multi_agent/b5_1_direct_m/b51_train_runs/` (12 ckpts); `b51_stage2/stage2_{provenance,training_manifest}.json`; `b51_eval_report.json` (`163e9a7b…`); `b51_eval_report_greedy.json` (`7ea9986c…`); `MULTI_AGENT_B5_1_RESULTS.md` | **Confirmatory result is `NO EVIDENCE`** (scientific reading = Revision 13, §4 row, §7.8); does **not** alter any §1–§3 classification |

**Boundary:** Stage 2b-D **Gate 1** (arm A learnability control) has now been run and passed (E10).
The Gate-2 execution stack is implemented and passes preflight (X8), and the Gate-2 **preflight /
diagnostic feasibility** investigation is complete (X9): the memory channel is *informationally*
accessible at the registered band, with learnability as the remaining risk. A **non-registered
one-seed learnability pilot** (Decision B) has now also completed (X10 / Revision 6): arm **B**
developed a large, checkpoint-monotone, transferable recovery advantage over arm **A** under the
registered randomized-centre geometry, with policy divergence and entropy collapse — **descriptive
evidence at N = 1 only**, with **no** mechanism attribution (sham C / ablation D untested) and
**no** statistical claim. A subsequent **non-registered one-seed sham extension** (X11 / Revision 7)
trained arm **C** (permutation sham) at the same seed: **C tracked the resource baseline A, not B**
(Δ(B−C) ≈49.52), so the pilot's B-advantage is **not** explained by a generic extra observation
channel and instead is **consistent with** (does not establish) spatially organised memory use —
still **descriptive at N = 1**. A final **non-registered one-seed M-ablation extension** (X12 /
Revision 8) trained arm **D** (memory field **M** zeroed) at the same seed: **D tracked the full-UTD
arm B, not the baseline** (Δ(B−D) ≈0.90; TV ≈0.056), so the B-advantage **survives removing M
entirely** and is **not carried by the M field alone** — it resides in the *remaining spatially
organised* substrate fields (consistent with X11's spatial-organisation requirement). The complete
pilot contrast is **A ≈2.29 / B ≈50.90 / C ≈1.45 / D ≈50.00** (`E_prim` sampled) — all **descriptive
at N = 1**, with **no** statistics and **no** generalization claim. Gate 2 (the randomized 4-arm ×
6-seed × 500-episode attribution campaign), Stage 3, and any registered training were **not** started
and require separate explicit authorization.

**B5 line (separate from Stage 2b-D).** On the **Stage B / deliverable-B5** line, the current state is:

* **B5 receiver-production training:** **complete** (Rev 3.2 / **E11** / X14). A trained P-B six-action
  receiver passes its pre-registered learning-signal criterion (`exploitation_capable = true`); the
  training-matched **C-Tr** control harvests **0.0000**. This establishes **receiver capability under the
  training protocol**.
* **B5 sender-created-substrate attribution campaign:** **complete** — **`NO EVIDENCE`** (Rev 12,
  2026-12-12). The sender's deposit **is** created and **does** reach the receiver's observation (G1/G2
  PASS), but the receiver's behaviour does **not** depend on it and productive exploitation is **not**
  established (G3/G4/G5 null; G7 operational criterion not met; **R1/R2 not achieved**). Report:
  `MULTI_AGENT_RESULTS.md`.
* **B6 learned sender–receiver coordination:** **not authorized** — requires separate explicit sign-off.
* **Stage 2b-D Gate 2** (the randomized 4-arm × 6-seed attribution campaign) is a **separate research
  line**; it is **not** the B5 campaign and must **not** be conflated with it. It remains not started and
  requires its own explicit authorization.
