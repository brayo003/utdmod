# MULTI_AGENT_B5_PREREGISTRATION.md

**Stage B, deliverable B5 — PRE-REGISTRATION of the multi-agent indirect-coordination campaign.**
**Written BEFORE any B5 episode is run. No post-hoc relaxation permitted.**

Companion documents:
[MULTI_AGENT_DESIGN.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_DESIGN.md) (Stage A design) ·
[MULTI_AGENT_STAGE_B4_REVIEW.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_STAGE_B4_REVIEW.md) (review gate #2) ·
machine artifacts
[stage_b4_pilot.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/stage_b4_pilot.json),
[stage_b5_preflight.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/stage_b5_preflight.json).

> **STATUS: PRE-REGISTERED (REV 3.2), NOT AUTHORIZED TO RUN.** B5 (the campaign) requires a **separate
> explicit authorization**. This document fixes the question, arms, controls, registered parameters,
> thresholds, statistics, episode/seed budget, and interpretation rules so that none of them can be chosen
> after seeing a result. `ma_sender.py` and `ma_b5_preflight.py` exist and pass; the campaign runner
> (`multi_agent/ma_campaign.py`) does **not** exist yet and will be written only on authorization.
>
> **Rev 2 (receiver-capability amendment).** Per
> [MULTI_AGENT_RECEIVER_CAPABILITY_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_RECEIVER_CAPABILITY_AUDIT.md)
> and the review decision that the frozen 5-action receiver **cannot demonstrate harvest-based exploitation**,
> the **primary B5 receiver is now a separately identified six-action variant** (§D5-6; §14). The frozen
> Gate-2 receiver is **demoted to an optional reference**. No training was executed for this amendment
> (protocol **P-C**, design-only scaffold `ma_sender.make_six_action_receiver`, preflight **P7**).
>
> **Rev 3 (receiver-production decision).** The production protocol is resolved to **P-B (transfer + extend)**
> (§D5-6, §D5-7): the **initialization** is implemented (`ma_sender.make_pb_receiver`) and validated by
> preflight **P8** — frozen navigation rows preserved, HARVEST row **independently initialised**, frozen
> checkpoint **SHA-256 unchanged**. The **fine-tuning is NOT executed** and is a **separately authorized**
> step; until it passes the §D5-7 learning-signal criterion, B5 remains **INCONCLUSIVE-by-construction for R2**.
>
> **Rev 3.1 (fine-tuning authorization).** The **P-B receiver + C-Tr control fine-tuning IS authorized**
> (6-seed budget: `TRAIN_EPS=300`, `STEPS=800`, seeds `{500..505}`; held-out `{600..602}`; randomized
> deposit target over the opportunity lattice; frozen cyclic receiver starts). The budget and the training
> distribution were fixed **before execution** (§D5-7). The **B5 campaign** remains **NOT AUTHORIZED** (§13).
>
> **Rev 3.2 (fine-tuning outcome recorded; no campaign).** The Rev 3.1 §D5-7 fine-tuning has now been
> **executed and its outcome recorded** in §D5-7 "Outcome (Rev 3.2)": the **P-B receiver** and the
> training-matched **C-Tr** control each trained for **6 seeds / 300 episodes** (12/12 checkpoints
> preserved with recorded SHA-256), and the pre-registered learning-signal criteria **A / B / C each
> passed** → `exploitation_capable = true`. This establishes **receiver capability under the training
> protocol**; it does **not** establish that the receiver exploits **sender-created** substrate
> information — that remains B5's question. **Rev 3.1 text above is preserved verbatim**; this amendment
> only *appends* the outcome. No B5 campaign was implemented or run; B5 remains **NOT AUTHORIZED** (§13).

---

## 0. Provenance and immutability

- **Frozen, never modified:** `java_faithful_substrate.py` (`52bacdac…`), `faithful_marl_env.py`
  (`e06d3878…`), `ppo_architecture.py` (`24b6b1c2…`), `stage2b_b_ppo.py` (`50e3cb73…`),
  `phase8_stage3_env.py`, `stagec_env.py`, the Gate-2 checkpoints, and the accelerated backend
  (`accelerated_substrate.py`, pinned SHA `3a6033ec…`). Every B5 module is **additive**, under
  `UTD_MARL_RESEARCH_RESUMPTION/multi_agent/`, and imports those sources **read-only**.
- **Substrate numerics untouched.** Numba `parallel=True`, threads pinned to 1, `float64`,
  `fastmath=False`, FMA contraction disabled — identical to the B3-verified configuration.
- **Persistence.** Atomic (temp + `os.replace`); each compute session writes to a **unique output
  directory**; a valid completed run artifact is never overwritten.
- **No Git operations. No training executed by this document.** Effective with Rev 2–3 (§14), the B5
  **primary receiver is a separately identified six-action variant**, produced by **protocol P-B** and
  implemented as `ma_sender.make_pb_receiver` (transfer + extend; frozen navigation rows preserved; HARVEST
  row independently initialised; preflight **P8**). The frozen Gate-2 checkpoint is retained **only as an
  optional reference**, is **never** modified, and is never treated as equivalent to the 6-action variant.
  The **fine-tuning** required to make the receiver exploitation-capable (§D5-7) is **not run here** and is a
  **separate authorization**.
- **Deviation discipline.** Any departure from this document is logged in §12 (evidence ledger) and
  re-registered; it is never applied silently.

---

## 1. Central question and hypotheses

**Central question (unchanged):** *Can one agent deposit useful information into UTD, and can another
independently exploit it, with measurable causal and collective consequences?*

The brief's evidence chain — **`substrate modification → cross-agent reception → behavioural response
→ collective utility`** — is tested link by link. Passing one link does **not** establish the next.

- **H1 (transfer):** an agent can modify the shared UTD substrate such that another agent
  **subsequently exploits** it, without direct communication.
- **H2 (utility):** that deposited information **improves collective task performance** relative to
  private substrates.

**Negative prior to beat (from the resumption findings):** two independent learned agents on the same
`FaithfulMARLEnv(n_agents=2)` produced a blind (`resource_only`) agent that **tied/beat** the sighted
agents — because the default trace is faint and not worth walking to. B5 keeps the W2 succession-
fertility coupling (design §2, Option 2) specifically to make the trace **consequential**.

---

## 2. Resolved design decisions (locked)

These encode the resolutions of the three B4-review §7 open decisions and the issues raised with B4.

### D5-1 — Sender capability: **scripted sender** (resolves the B4 blocker)

The reused Gate-2 head is **5-action** (`ACT_MAP = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W]`); HARVEST
is **structurally excluded**, so the frozen policy **cannot deposit** and **cannot be a sender**
(B4-review §4). B5 therefore uses a **scripted sender** (`ma_sender.ScriptedSender`): a deterministic
navigate-to-opportunity-then-HARVEST controller (`HARVEST` on the target cell).

- **ESTABLISHES:** given a deposit exists, whether a receiver exploits it — i.e. the
  `modification → reception → behavioural response` links, in the cleanest possible setting.
- **DOES NOT ESTABLISH:** that a *learned* agent acquires sender behaviour. That needs a 6-action
  head (brief retrain) and is an **explicitly deferred, separate objective**.

### D5-2 — Registered W2 coupling (Issue A)

**Registered pair:** `kappa_cap (κM) = 0.5`, `kappa_regen (κR) = 1.0`, `M_ref = 0.05`.
This is the **consequential-but-unsaturated** pair (B4 `effect_patch = 4.449`, `frac_cells_at_cap =
0.0`). `κM` is **not discriminated** by the B4 probe (the patch never reaches capacity over the probe
horizon) and is retained at `0.5` **provisionally**; a `κM ∈ {0.5,1.0,2.0}` sensitivity is reported as
**secondary**. The B4 pilot did **not** establish optimality — only adequacy without saturation.

### D5-3 — Arm C level (Issue B): **M-only permutation**

Registered Arm C = the **M-only task-coupling scramble** (`coupling_input="shuffle"`): the M delivered
to the W2 coupling is spatially permuted, **preserving the exact M value multiset** while destroying
spatial structure. B4 confirmed this structurally (Moran's I `0.6615 → −0.0083`).

- This tests whether **the spatial organisation of M matters to W2 fertility** — the direct
  content-vs-amount question for the W2 channel.
- The design §4 **nominal** Arm C (`ShamMARLEnv` observation-level joint A/M/D/B/S permutation) is a
  **different** intervention and is **NOT run in B5**. It is retained as a **separate, optional
  sub-arm** that requires its **own** re-registration; the two are never treated as interchangeable.

### D5-4 — Arm D removal method: **D2 replay primary; D1 shadow cross-check** (Issue C)

- **D2 (primary):** run the **identical** scripted sender trajectory twice, once **with** and once
  **without** the sender's impulse (`suppress_agents=(0,)`); compare the receiver.
- **D1 (secondary, provisional):** receiver observes `shared − shadow_sender`. Approximate
  counterfactual; **cross-check only** (design §11.3).
- **Registered limitation (must survive into interpretation).** D2 removes the sender's impulse
  **and** its resource-side consequences, because resource regeneration is inhibited by the shared
  substrate through the **always-on** term `inh = 1/(1 + A + D)`. D2 therefore establishes dependence
  on the sender's **full environmental footprint**, **not** on the substrate observation channel in
  isolation. (B4 measured `resource_diff = 0.178 ≠ 0`; this is **expected**, reported for transparency,
  and is **not** a failure condition.)

### D5-5 — Receiver observability (revised in Rev 2)

Observation modes are unchanged: `full` (all 32 features), `m_ablation` (M zeroed), `resource_only`
(all five substrate fields `[A,M,D,B,S]` zeroed) — verified by preflight **P3**. In `resource_only` the
receiver **cannot directly perceive M**; its response can only be **resource-mediated** (sender deposit →
M → W2 fertility → resource → receiver obs).

- With the **Rev 2 primary receiver** (the six-action variant, §D5-6), observability is a **registered
  configuration axis**; both `resource_only` and `full` are available. The **primary confirmatory
  claims remain resource-mediated** (`resource_only`), with `full` reported as a **secondary**,
  exploratory sensitivity probe (see below).
- **SECONDARY (registered, exploratory):** running the receiver with `obs_mode ∈ {full, m_ablation}` is an
  **input-channel perturbation**; it is **not** evidence of learned direct-M perception and is **excluded
  from the confirmatory family**.
- **DIRECT-M perception is NOT claimed by B5** unless the receiver's own production protocol includes a
  `full`-observation training (a §D5-6 decision), in which case that claim requires its own re-registration.

### D5-6 — Primary receiver: **separately identified six-action variant** (Rev 2; resolves the capability issue)

**Fact (audit §1–§2).** The frozen Gate-2 receiver has a **5-action** head (`ACT_MAP` excludes HARVEST),
so it **cannot** earn `r_harvest`, **cannot** acquire resource, and therefore **structurally cannot
demonstrate R2 (harvest-based exploitation)** — it can demonstrate **R1 (reception)** and only a
non-harvest `r_recovery` proxy. The review's resolution: add a **six-action receiver**, without modifying
the frozen checkpoint.

- **PRIMARY (registered):** the B5 receiver is a **separately identified six-action variant**
  (`n_actions = 6`; HARVEST reachable). Production: **protocol P-B** (transfer + extend, §D5-7).
- **Frozen receiver (optional reference):** the 5-action Gate-2 receiver may be run as a **reference arm**
  (`ma_sender.load_frozen_receiver`; `obs_mode = resource_only`). It is **never** treated as equivalent to
  the six-action variant, and its results never substitute for the primary claims.
- **PRODUCTION PROTOCOL — RESOLVED (Rev 3).** The variant is produced by **P-B** (transfer + extend),
  **with an independently initialised HARVEST row and a documented, separately authorized learning
  protocol** (§D5-7). The **initialization** is implemented and validated (preflight **P8**); the
  **fine-tuning** is **not** executed until separately authorized. **P-A** (fresh six-action training)
  is retained as an **independent replication** if P-B yields ambiguous results.
- Until §D5-7 fine-tuning is executed and validated, B5 remains **INCONCLUSIVE-by-construction** for R2.

### D5-7 — P-B receiver production: initialization + **documented learning protocol** (Rev 3)

**Initialization (implemented; no training).** `ma_sender.make_pb_receiver(policy_seed, init_seed)`
builds a native 6-action head, copies the frozen **feature extractor exactly** and the **five navigation
rows** to the correct **env-action** indices (`{0→1,1→2,2→3,3→4,4→5}`; native head indexes env actions
directly, the frozen head was remapped through `ACT_MAP`), and **independently initialises the HARVEST
row** (env index 0) from a dedicated RNG stream (`PB_INIT_BASE + init_seed`) using the architecture's own
distribution (xavier-uniform, ReLU gain; zero bias). The **frozen checkpoint is never modified** — verified
by preflight **P8** (SHA-256 unchanged `8760b4ff…`; `nav_rows_copied_to_env_indices=true`;
`harvest_row_distinct=true`; `harvest_reachability.reachable=true`). The result is **untrained**.

**The receiver is treated as exploitation-capable only after it passes the documented learning protocol
below (separately authorized; not run under this Rev).**

- **Object of learning.** The receiver's PPO objective on its own task reward
  (`r_harvest + r_recovery + r_survival + r_degrade`), with the **scripted sender ACTIVE** so
  sender-created deposits are present in the training distribution (matched to the B5 test distribution).
- **Environment.** Arm A (shared substrate, `coupling=real`, **registered W2** `κM=0.5, κR=1.0,
  M_ref=0.05`); `obs_mode = resource_only` (primary); grid/impulse/yield/regen as frozen
  (`make_ma_env` defaults). A `full`-observation variant is an **exploratory** secondary, not confirmatory.
- **Procedure (registered, not tuned).** PPO with the **frozen** `PPO_KW` (lr/gamma/lam/clip/entropy/value/
  grad-clip unchanged); a **dedicated training seed set disjoint from the B5 evaluation seeds
  `{1000..1005}`**; fixed training starts; `TRAIN_EPS`/`STEPS` chosen **before** execution and recorded.
  Data/params persisted atomically per episode boundary; all training runs logged in the evidence ledger.
- **Registered budget (Rev 3.1; chosen before execution).** `TRAIN_EPS = 300`, `STEPS = 800`;
  **6 training seeds** `{500, 501, 502, 503, 504, 505}` (disjoint from `{1000..1005}`);
  **3 held-out seeds** `{600, 601, 602}` for the learning-signal corroboration (never used for updates);
  PPO update `epochs = 4`, `mini_batch_size = 128` (frozen harness convention). Both variants (**P-B** and
  **C-Tr**) receive the identical budget and treatment.
- **Registered training distribution (Rev 3.1; mechanism-isolation decision).**
  - **Deposit target (scripted-sender opportunity cell): RANDOMIZED per episode** — drawn uniformly from the
    registered opportunity lattice `{8,16,24} × {8,16,24}` (9 cells; contains the B5 test cell `(16,16)`).
    Deterministic per `(seed, episode)` via a dedicated RNG stream (`TARGET_BASE = 700000`). Rationale: the
    observation exposes normalised **position**, so a fixed deposit cell would admit a positional shortcut;
    randomising the opportunity forces the receiver to use the **resource/substrate** signal
    (matches the design's "matched opportunity distributions" control, §6).
  - **Sender:** starts **on** the drawn target and HARVESTs from step 0 (matches the B5 test structure, where
    the sender is at the opportunity). **Receiver start:** the frozen cyclic 8-compass starts
    `F.TRAIN_STARTS` (`e mod 8`); the B5 test start `(16,20)` is **held out** from training.
- **Acceptance criterion (learning signal).** Before use, the receiver must show a **documented,
  pre-registered learning signal**: the per-episode cumulative `r_harvest` (and/or harvest rate) **increases
  over training** and the receiver uses HARVEST **non-trivially** (HARVEST action mass ≫ the
  independently-initialised prior). Concretely (registered now): over the 6 training seeds, the mean
  `r_harvest` of the **last 20 %** of episodes must exceed the **first 20 %**, and the final HARVEST action
  fraction must be `≥ max(0.05, 3 × prior)`, where `prior` is the untrained P-B receiver's HARVEST fraction;
  the same direction must hold on the **held-out seeds**. **If no learning signal, the receiver is NOT
  exploitation-capable** → escalate to P-A or reconfigure; do **not** proceed to B5 with it.
- **Matched controls (all must receive the SAME fine-tuning treatment).**
  - **C-Tr (training-matched control):** the frozen actor fine-tuned under an **identical** protocol but
    with its **5-action head** (HARVEST structurally unavailable). Isolates **action capability** from
    **training treatment** — the review's key requirement.
  - **C-Fr (frozen reference):** the frozen actor, no fine-tune (optional reference).
  - **C-Ab (HARVEST-ablation):** the P-B receiver with HARVEST **masked at action selection**; isolates the
    *act* of harvesting from the presence of the row.
- **Anti-pattern (FORBIDDEN).** Comparing a **trained** 6-action receiver against an **untrained** 5-action
  receiver and attributing the difference to the substrate. Every exploitation contrast must be
  **training-matched** (or the untrained state reported explicitly as such).
- **Authorization.** Executing the fine-tuning (and any control fine-tuning) is a **separate, explicit
  authorization**. **Rev 3.1: the P-B receiver + C-Tr control fine-tuning IS authorized (6-seed budget);
  the B5 campaign remains separately gated (§13).**

#### Outcome (Rev 3.2) — fine-tuning result recorded; no campaign run

The Rev 3.1 fine-tuning was **executed** by the additive module
[ma_receiver_train.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/ma_receiver_train.py)
(`--mode train` then `--mode accept`) under the registered configuration (frozen `PPO_KW`; `TRAIN_EPS=300`,
`STEPS=800`; seeds `{500..505}`; held-out env seeds `{600..602}`; randomized deposit target over the
opportunity lattice `{8,16,24}²`; frozen cyclic receiver starts). **12 / 12 runs completed** (6 P-B + 6
C-Tr); all 12 episode-boundary checkpoints are **present** and preserved (SHA-256 below). No threshold,
budget, distribution, or frozen source was altered. Full report preserved verbatim:
[stage_b5_receiver_learning.json](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent/stage_b5_receiver_learning.json)
(SHA-256 `fedeebcebc3724b4829a404655dc16c4d77ef1aca78078d6d3c517ec129c3560`).

**Registered training runs (12/12 complete; each `done_episodes = 300`):**

| variant | seed | checkpoint | SHA-256 |
|---|---|---|---|
| P-B | 500 | `receiver_train_runs/pb_seed500.pt` | `f00179721ca0e8ab134bc5557ee18947f1aaee199907686e64403725eae622c5` |
| P-B | 501 | `receiver_train_runs/pb_seed501.pt` | `16969a8b8a4483ef97e5ba3a712c2f1901a1b20751f8fe2d2338c1bb2c0cd6d9` |
| P-B | 502 | `receiver_train_runs/pb_seed502.pt` | `d050322cae1742bf0b523c72e211c22b9c3604103f608ca5de470fd8de46f55d` |
| P-B | 503 | `receiver_train_runs/pb_seed503.pt` | `a09b65022c5b6e1633ba5328a74e25de84ec22ab045f5d763fb67761797482f1` |
| P-B | 504 | `receiver_train_runs/pb_seed504.pt` | `6c3b81714977b31e2c04711888157e22264d0d3a89d1a74db954abf46a353aa5` |
| P-B | 505 | `receiver_train_runs/pb_seed505.pt` | `4dde7b0bea389bc32699f958d97c6454cdef40c43651fc7df215b0b5c9989046` |
| C-Tr | 500 | `receiver_train_runs/ctr_seed500.pt` | `d83f1437e8672b7a68c4ce450019d905086dd7581e368e74556c04c24f9bce06` |
| C-Tr | 501 | `receiver_train_runs/ctr_seed501.pt` | `82e018f36f80f756b5850618b1b2ec3408d3665a3aa5b4c68c5a9713c92ec043` |
| C-Tr | 502 | `receiver_train_runs/ctr_seed502.pt` | `d322c7002a70336047dc0749c75dcdb890c58bba6ca86d34d1991db0640c3d67` |
| C-Tr | 503 | `receiver_train_runs/ctr_seed503.pt` | `838f61aedcb30ef947b5653bf7c5b99f26f3913290ca1993f81e82e8810cadd7` |
| C-Tr | 504 | `receiver_train_runs/ctr_seed504.pt` | `d41a56f4b4f3b5225f8e404bd78ebd496dbf1fe2df168185be05269d697478d1` |
| C-Tr | 505 | `receiver_train_runs/ctr_seed505.pt` | `6adf95cf8c30cc998a2b6ba8c1c6f3c5fd00ccaf8f176876562212664e26f181` |

**P-B per-seed learning curve (`r_harvest` first-20 % → last-20 %; HARVEST fraction last-20 %; entropy first → last):**

| seed | r_harvest first20 | r_harvest last20 | HARVEST frac last20 | entropy first → last | signal |
|---|---|---|---|---|---|
| 500 | 67.103 | 76.845 | 0.9606 | 1.748 → 0.120 | ✅ |
| 501 | 68.155 | 71.967 | 0.8996 | 1.749 → 0.289 | ✅ |
| 502 | 66.658 | 74.467 | 0.9308 | 1.737 → 0.370 | ✅ |
| 503 | 64.490 | 75.212 | 0.9401 | 1.705 → 0.270 | ✅ |
| 504 | 65.373 | 75.177 | 0.9397 | 1.727 → 0.356 | ✅ |
| 505 | 61.623 | 75.640 | 0.9455 | 1.726 → 0.319 | ✅ |

**Individual acceptance results (not merely the aggregate verdict).** All three pre-registered conditions
were individually `true`:

| component | criterion | value | threshold | result |
|---|---|---|---|---|
| **A — train curve increases** | mean `r_harvest` last-20 % > first-20 %, ≥5/6 seeds | 65.567 → 74.884 (agg); **6/6** seeds `signal_increase=true` | 6 seeds | **true** |
| **B — HARVEST non-trivial** | final HARVEST fraction ≥ `max(0.05, 3×prior)` | **0.9361** | 0.35458 (3 × prior 0.11819) | **true** |
| **C — held-out trained > prior** | trained held-out HARVEST fraction > untrained prior | **0.9420** (greedy 1.000) | prior 0.11819 | **true** |

**Controlled contrast (C-Tr, training-matched).** Under the **identical** protocol but with the **5-action
head** (HARVEST structurally unavailable), the matched control's held-out HARVEST fraction is **0.0000**
(greedy **0.0** and sampled **0.0**, all six seeds) — as required by construction. The P-B gain
(held-out 0.942 vs prior 0.118) is therefore attributable to the **added HARVEST capability under the
matched training treatment**, exactly the contrast the registered anti-pattern obliges; it is **not** a
trained-vs-untrained comparison. `errors = {}` (no run failures).

**Verdict (as reported):** `exploitation_capable = true` — `"LEARNING SIGNAL CONFIRMED — receiver
exploitation-capable"` [report-preserved `[LIVE OBSERVED]`; **not independently re-verified** in this
amendment].

**Interpretation boundary (recorded).** This outcome establishes **receiver capability under the training
protocol** — a trained six-action receiver can learn to HARVEST its own task reward to a non-trivial,
held-out, greedy-stable level. It does **not** establish that the receiver exploits **sender-created**
substrate information. The training distribution contained a scripted sender (so sender deposits were
present), but **no contrast isolating sender-created substrate information from the receiver's own
capability was run** here. That attribution is exactly what **B5** must establish (§1, §6, §9); R2
remains **not established** by this rev.

---

## 3. Units, subjects, and environment

- **Sender:** `ma_sender.ScriptedSender(target)` — deterministic (preflight P2: identical substrate
  hash across runs), task-agnostic to the receiver.
- **Receiver (primary):** the **separately identified six-action variant** (§D5-6),
  `ma_sender.make_six_action_receiver` (6-action head; HARVEST reachable; preflight **P7**), driven with
  `run_episode_scripted(..., receiver_action_map=None)`. Its production protocol is the open §D5-6 decision.
- **Receiver (optional reference):** the **frozen Gate-2 actor** via `ma_sender.load_frozen_receiver`
  (5-action head wired through `ACT_MAP`; structurally **cannot HARVEST** — preflight **P4**). Reference
  only; never equivalent to the primary receiver.
- **Environment:** `ma_env.MATwoAgentEnv` (subclass of the frozen `Stage3Env`), `n_agents=2`,
  `GRID=(32,32)`, `STEPS=800`, `memory_coupling="succession_fertility"`.
- **Contract (frozen):** 32-D local obs `[A,M,D,B,S,res] + 4 neighbours + position`; 6 integer env
  actions `{HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W}`. **No messaging; no access to the other
  agent's position/action/reward/history.** The substrate is the only channel.
- **Roles:** agent 0 = sender, agent 1 = receiver; **reversed** for the reverse direction
  (`ma_runner.assign_roles`).

### 3.1 Experimental unit (registered deviation from the training-run convention)

Because **neither agent is trained in B5**, the "independent training run" experimental unit does not
apply. The **unit of analysis is the paired rollout** indexed by `(seed, direction)`. Seeds control
the environment RNG, initial state, and receiver action sampling; they are **matched across arms**
(identical initial state per `(seed, direction)`, hash-verified). This is registered explicitly as a
departure from the project's training-run convention and applies **only** to B5.

### 3.2 Registered seeds

`SEEDS = [1000, 1001, 1002, 1003, 1004, 1005]` (**n = 6**). Drawn from the project's held-out
evaluation seed set `{1000…1049}`; **not** any Gate-2 training seed. `n = 6` is the project's
established minimum for which a sign-flip + Holm family is attainable (min corrected p
`3·2⁻⁶ = 0.046875 ≤ 0.05`, mirroring Stage 2b-D §10.7).

### 3.3 Directions

Direction A: **0 → 1** (agent 0 deposits, agent 1 exploits). Direction B: **1 → 0** (roles reversed).
Both are run; **G6** requires them analysed **separately**.

---

## 4. Arms (matched conditions)

| Arm | Configuration | Purpose | Runner path |
|---|---|---|---|
| **A** | Shared full UTD; sender deposits; **receiver = six-action variant (primary)** | **main treatment** | `make_ma_env("A")` |
| **B** | **Private** substrates (one grid per agent) → sender's deposit stays on the sender's grid | does *sharing* matter? (utility baseline) | `make_ma_env("B")` |
| **C** | Shared, **M-only scrambled** W2 coupling (`coupling_input="shuffle"`) | does *spatial M organisation* matter? | `make_ma_env("C")` |
| **D2** | Identical sender trajectory replayed **with vs without** the sender's impulse | does the receiver use **the sender's** deposit? (**primary** causal test) | `suppress_agents=(0,)` |
| **D1** | Receiver observes `shared − shadow_sender` | approximate causal cross-check (**secondary**) | shadow grid |
| **R*** | Same as Arm A but **receiver = frozen 5-action Gate-2 actor** | **optional reference** (reception/`r_recovery` only; cannot harvest) | `make_ma_env("A")` + `load_frozen_receiver` |

**Matched conditions across arms:** same snapshot (`5889ebc7e3ee20b5`), same start cells, same
target, same seeds, same rewards/objectives. Only the registered intervention differs.

---

## 5. Tests → gates

Tests follow design §5; gates follow design §7 (G1–G7).

- **Test 1 — cross-agent transfer (mandatory):** A(with) vs A(without): measure **deposition** (G1),
  **reception** (G2), **behavioural response** (G3). Both directions.
- **Test 2 — complementary collective task (mandatory):** **shared vs private** (A vs B) collective
  recovery (G5); **A vs C** spatial dependence (G4). Reward alone is never proof of coordination —
  establish **causal association with the sender's deposit** (via D2).
- **Test 3 — persistence (mandatory):** A(with) with receiver start delays `{0, 40, 80, 160}`; **G7**.

| Gate | Criterion (structure) | B5 realisation |
|---|---|---|
| **G1** Deposition | Sender measurably modifies substrate at the opportunity | `ΔM` at target vs a deposit-off control cell |
| **G2** Reception | Receiver receives sender-origin info without direct comms | receiver-observation effect, A(with) vs A(without) |
| **G2b** Exploitation (R2, Rev 2) | Receiver **acquires resource** using sender-origin info | `D_recv_harvest` (six-action variant only; frozen receiver cannot produce this) |
| **G3** Causal dependence | Removing the sender's contribution reduces exploitation | Arm A vs D2 (paired) |
| **G4** Spatial dependence | Scrambling spatial M organisation reduces exploitation | Arm A vs C (paired) |
| **G5** Collective utility | Shared UTD > private substrates on the task | Arm A vs B (paired); includes `D_recv_harvest` |
| **G6** Directional transfer | Works both 0→1 and 1→0 | both directions independently |
| **G7** Persistence | ≥1 non-zero delay retains usable info | delay curve on Arm A |

**Rev 2 note.** **G2b** is a **mechanism check** (not in the Holm family); its threshold is produced
**pre-outcome** by the §7.2(c) B5a null calibration (`3 × SD_null` of `D_recv_harvest` on deposit-off
rollouts). `D_recv_harvest` and the non-harvest `D_recv` (`r_recovery` proxy) are **always reported
separately** (§6, §9.2).

---

## 6. Estimators (pre-registered)

Let `p̂_recv^cond(a)` be the receiver's mean action distribution over a condition (6 env actions). With the
**Rev 2 primary receiver** all six actions (incl. HARVEST) are reachable; with the **optional frozen
reference** the mass lies on `{REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W}` (HARVEST structurally excluded).

- **Primary (behavioural, R1):** `T_recv = ½ · Σ_a | p̂_recv^{A_with}(a) − p̂_recv^{A_without}(a) |`
  — total-variation distance between the receiver's action distribution **with** vs **without** the
  sender's deposit. Direct analogue of the project's registered `T_shift`. Computed **per unit**
  `(seed, direction)` and pooled.
- **Primary (exploitation, R2 — Rev 2):** `D_recv_harvest = Ĥ_recv(A_with) − Ĥ_recv(A_without)`, where
  `Ĥ_recv` = cumulative `r_harvest` (equivalently harvested resource) acquired by the receiver over the
  episode. This is the **resource-acquisition** contrast that the frozen 5-action receiver structurally
  cannot produce (audit §2) and the **primary reason** for the six-action variant.
- **Secondary (utility):**
  `D_recv = R̄_recv(A_with) − R̄_recv(A_without)` (receiver **recovery**-reward difference, the non-harvest
  `r_recovery` proxy — reported **separately** so it is never conflated with `D_recv_harvest`);
  `D_coll = R̄_coll(A) − R̄_coll(B)` (collective reward, shared − private).
- **Reported, not gating:** action entropy; discovery/occupancy ratio; the B4 `D_f`-style spatial
  disruption for Arm C; `κM` sensitivity.

**W2-effect reporting rule (Rev 2, from audit §3).** Any reported W2/coupling effect must state **(a)**
spatial aggregation (single-cell patch vs whole-grid sum over 1024 cells), **(b)** horizon in steps
(120-step deposit-only vs 280-step deposit+relax), and **(c)** the coupling contrast (`real − zero`).
The single-cell and grid-summed effects are reported **side by side**; magnitudes are **never** compared
across different aggregations or horizons (this reconciles the B4 `effect_patch ≈ 4.45` and preflight P5
`coupling_effect_total ≈ 89.3`).

**Policy evaluation:** **sampled** receiver policy is **primary**; **greedy** (`argmax`) is reported
alongside and must never replace it.

---

## 7. Statistics and thresholds

### 7.1 Decision procedure (fixed now)

- **Paired sign-flip permutation test**, one-sided, over the **n = 6** paired units. Each unit's
  contrast value = the mean over the **2 directions** (so both directions are always represented);
  direction-consistency is then verified separately (§7.3, G6).
- **Primary confirmatory family** = `{G3, G4, G5}` (m = 3). **Holm–Bonferroni** at `α = 0.05`.
  At n = 6 the smallest corrected p is `3·2⁻⁶ = 0.046875 ≤ 0.05`, so a strong verdict is attainable.
- **G1, G2, G7** are **mechanism / persistence** checks evaluated against the frozen thresholds below
  (G1, G2) and the delay curve (G7); they are **not** in the Holm family.
- **A failed/skipped run, an invalid control, or a failed manipulation check ⇒ INCONCLUSIVE**,
  regardless of apparent outcome.

### 7.2 Thresholds

**(a) Frozen now (anchored in B4, pre-outcome):**

| Gate | Observable | Frozen threshold | B4 anchor |
|---|---|---|---|
| **G1** | `ΔM` at the opportunity (vs control cell) | `ΔM ≥ 1e-9` | pilot `2.112e-2` (control `1.79e-48`) |
| **G2** | receiver-observation effect (A_with − A_without) | `≥ 5.1489e-6` (= 3 × M_center_sd) | pilot `2.895e-1` |
| **G3** | receiver causal effect scale | reported with G2; substrate effect reference `1.475e1` | pilot substrate diff `12.25` |

**(b) Meaningful-effect thresholds (practically-meaningful, registered now):**

- **Behavioural (G3, G4):** `T_recv ≥ m_TV = 0.05` — reuses the project's registered meaningful
  behavioural effect on action distributions. (Statistical significance alone is insufficient.)
- **Utility (G5, G7):** `≥ m_R` where `m_R = 3 × SD_null` and `SD_null` is the **seed-to-seed SD of
  the collective/receiver recovery** measured on the **deposit-off / frozen-receiver null** rollouts.

**(c) B5a — prespecified null calibration (pre-outcome; the only place a threshold number is computed
at run time).** Before **any** treatment contrast is computed or inspected, B5 runs a **null
calibration phase** using **only** deposit-off data:

1. Run the deposit-off configuration (`A_without`) and Arm B/C controls for all `6 × 2` units.
2. Compute `SD_null` for each gating observable (receiver-obs effect, `T_recv`, `R_recv`, `R_coll`).
3. Freeze `G4/G5/G7` thresholds = `3 × SD_null` (rule fixed here; the number is produced pre-outcome).
4. **Write the threshold artifact and the config fingerprint** (`stage_b5_thresholds.json`) **before**
   examining any treatment rollout.

This mirrors B4's own G1–G3 calibration methodology and design §7 ("calibrate against the environment's
own seed-to-seed variability, then register"). The **rule** is pre-registered; the resulting number is
produced from no-treatment data only. No threshold is ever adjusted after a treatment result is seen.

### 7.3 Evidence tiers (declared before execution)

- **Tier 1 — directional:** each primary contrast positive in aggregate, but not per-seed consistent.
- **Tier 2 — consistent paired:** each of `{G3,G4,G5}` positive in **≥ 5/6** seeds and the paired
  median has the same sign.
- **Tier 3 — strong:** Tier 2 **and** all three Holm-significant **and** each behavioural effect
  `T_recv ≥ 0.05` / utility effect `≥ m_R` **and** both directions independently reproduce the
  pattern (G6) **and** G1 and G2 pass.
- **NO EVIDENCE:** no primary contrast reliably positive.
- **INCONCLUSIVE:** any run failed/skipped, any control invalid, or any manipulation check failed.

---

## 8. Episode and seed budget

Derived from the B4 runtime pilot (`153.7` policy steps/s, `160.9` scripted steps/s), `STEPS = 800`
(≈ 5.2 s/episode policy-driven).

| Block | Composition | Episodes |
|---|---|---|
| A_with (treatment) | 6 seeds × 2 dir | 12 |
| A_without (D2 counterfactual; = null) | 6 seeds × 2 dir | 12 |
| B (private) | 6 seeds × 2 dir | 12 |
| C (M-only scramble) | 6 seeds × 2 dir | 12 |
| D1 (shadow cross-check) | 6 seeds × 1 dir | 6 |
| Persistence (Test 3) | delays {40,80,160} × 6 × 1 dir | 18 |
| Observability probe (secondary) | {full, m_ablation} × 6 × 1 dir | 12 |
| **Total** | | **84** |

At ≈ 5.2 s/episode the campaign is ≈ **7–8 minutes** of compute; the design's "~1 hour" is an
**engineering ceiling, not a target**.

**Registered fallback order if the measured campaign exceeds the session ceiling** (applied in this
order; primary-family episode/seed counts are **never** reduced below the registered values):
(1) drop D1 (6 eps); (2) reduce persistence delays to `{80,160}` (−6); (3) reduce the observability
probe to `{full}` (−6); (4) if still over, mark the affected non-primary blocks **INCONCLUSIVE** and
report — never silently shrink the primary family. Headroom exists (≈ 675 eps/hour), but any
**expansion** (e.g. more seeds) is a **new, separately pre-registered** decision, not a mid-run one.

---

## 9. Interpretation rules (fixed)

1. **Resource-mediated vs direct-M.** B5's confirmatory claims are **resource-mediated** only
   (D5-5). Direct-M perception is **NOT established** and is deferred. The §5 observability probe is
   exploratory and excluded from the confirmatory family.
2. **Receiver variants are never equivalent (Rev 2).** The primary receiver is the **six-action
   variant**; the frozen **5-action** Gate-2 actor is an **optional reference** only. Their results are
   **never** pooled or substituted. Claim **R2 (harvest-based exploitation)** can be asserted **only**
   from the six-action variant; the frozen receiver can support **only R1 (reception)** and the
   non-harvest `r_recovery` proxy (`D_recv`), which is reported separately from `D_recv_harvest`.
3. **D2 footprint limitation.** G3 is evidence about the sender's **full environmental footprint**,
   not the substrate channel alone (D5-4). `resource_diff ≠ 0` is expected and reported.
4. **Scripted sender.** H1 is tested with a **non-learned** depositor. "A learned agent acquires
   sender behaviour" is **out of scope** for B5.
5. **Arm C scope.** Arm C is the **M-only** intervention (D5-3). Results say nothing about the joint
   A/M/D/B/S observation-level permutation, which is a **different** hypothesis.
6. **Do not force a pass.** Any gate not reliably evaluable within budget ⇒ **INCONCLUSIVE**. In
   particular, **R2 is INCONCLUSIVE-by-construction** until the §D5-6 receiver-production protocol is
   fixed and executed.
7. **W2-effect magnitudes** are labelled by aggregation, horizon, and contrast (§6) and never compared
   across different aggregations/horizons.
8. **Three-level separation** in reporting: **observed measurement** vs **implementation fact** vs
   **interpretation**, each tagged `LIVE OBSERVED` / `TELEMETRY CORROBORATED` / `UNIT TESTED` /
   `NOT VERIFIED`.
9. **No generalization** beyond the frozen substrate, this configuration, and this budget.

---

## 10. Controls (must pass; reported explicitly)

- Identical initial state across arms per `(seed, direction)` — **hash-verified**.
- **Role reversal** (both directions) for G6.
- No direct messaging; no access to the other agent's position/action/reward/history.
- Identical task objective/reward across arms.
- **D2** uses a bit-identical replayed sender trajectory (deterministic; preflight P2).
- **Arm C** manipulation check (`multiset_preserved AND Moran's I destroyed`) evaluated **before**
  examining Arm-C outcomes; Arm B isolation check (peer grid/obs unaffected by owner harvest).
- Deterministic replay where feasible; unavoidable differences documented.
- `n = 6` paired units per contrast (all with both directions represented).
- A failed/skipped run or invalid control ⇒ **INCONCLUSIVE**.

---

## 11. Deliverables

- **Runner:** `multi_agent/ma_campaign.py` (to be written **on authorization**; read-only w.r.t. every
  frozen source; atomic writes; unique output dir per session).
- **Raw artifact:** `multi_agent/stage_b5_campaign.json` (per-unit arm results, metrics, hashes).
- **Threshold artifact:** `multi_agent/stage_b5_thresholds.json` (B5a, pre-outcome).
- **Decision artifact:** `multi_agent/multi_agent_decision.json` (G1–G7 passed/failed/inconclusive).
- **Report:** `diagnostics/MULTI_AGENT_RESULTS.md` — per seed, per direction, and aggregate; both
  sampled and greedy; entropy; the G-verdict table; the interpretation boundaries of §9.

---

## 12. Evidence & deviation ledger

**Deviations (registered, non-destructive):**

| ID | Deviation | Rationale |
|---|---|---|
| D-B5-0 | Registered the **scripted-sender / frozen-receiver** design and the departures it entails (non-learned depositor; rollout-paired unit instead of training run; resource-mediated-only claim). | Direct consequences of the B4 blocker (§D5-1, §3.1, §D5-5); recorded so they are not mistaken for oversights later. |
| D-B5-1 (Rev 2) | Changed the **primary receiver** from the frozen 5-action Gate-2 actor to a **separately identified six-action variant** (§D5-6); demoted the frozen receiver to an **optional reference**; added the `D_recv_harvest` (R2) estimator and the W2-effect reporting rule. Registered **before execution** (pre-outcome); no threshold altered. | The frozen receiver **structurally cannot harvest** (P4) and therefore cannot demonstrate R2 (audit §1–§2). The correction is required before the campaign (review decision); no campaign was run under it. |
| D-B5-2 (Rev 2) | Selected receiver-production protocol **P-C (design-only scaffold)** now; left **P-A vs P-B** as an open registered decision to be fixed before execution. | Review scope: audit-and-correct, not the campaign; avoids arbitrary training while preserving a defined correction path. |
| D-B5-3 (Rev 3) | Resolved the production protocol to **P-B** (transfer + extend) with an **independently initialised HARVEST row** and a **documented learning protocol** (§D5-7); implemented the initialization (`ma_sender.make_pb_receiver`) and validated it (**P8**); registered **matched controls** (C-Tr / C-Fr / C-Ab) and an **anti-pattern** forbidding trained-vs-untrained comparisons. Registered **before execution**; no threshold altered. | Review recommendation (experimental attribution): preserve the established Gate-2 navigation policy and add the missing action; **P-A** retained as replication. The fine-tuning is separately authorized; no training was run. |
| D-B5-4 (Rev 3.1) | Fixed the fine-tuning **budget** (`TRAIN_EPS=300`, `STEPS=800`, 6 training seeds `{500..505}`, held-out `{600..602}`) and **training distribution** (**randomized** deposit target over the opportunity lattice `{8,16,24}²`; **frozen cyclic** receiver starts `F.TRAIN_STARTS`) **before execution**; authorized the P-B + C-Tr fine-tuning. | User authorization (Standard 6-seed budget) + mechanism-isolation decision: an observable position with a fixed deposit cell would admit a positional shortcut, so the opportunity is randomized. No threshold altered; the B5 campaign remains gated. |
| D-B5-5 (Rev 3.2) | **Operational (non-scientific) execution deviation.** The initial fine-tuning launch was interrupted after **8/12** runs had completed (`pb 500–505`, `ctr 500–501`); the remaining four (`ctr 502–505`) were completed by a **second, resumed invocation** launched under `nohup`. The resumed runs were (re)started from **episode 0** (they had no completed checkpoint at interruption) but under the **identical** registered configuration — same frozen `PPO_KW`, seeds, `TRAIN_EPS`/`STEPS`, randomized-deposit distribution, receiver starts, and RNG bases — so the `ctr 502–505` artifacts are the **registered deterministic** results, not re-tuned ones. No completed run artifact was overwritten. | Terminal-loss during a long run; the harness/launch path is unaffected. **No** scientific parameter, threshold, budget, distribution, or frozen source changed; the 12 checkpoints are the registered runs. |

(New deviations to be appended during B5 execution — none may alter a threshold after a result is seen.)

---

## 13. Authorization gate

**B5 is NOT authorized by this document.** It fixes the experiment; it does not run it. Execution
requires a **separate, explicit authorization**. Until then: no campaign, no training, no threshold
computation on treatment data, no frozen-source edits.

Any change to §1–§12 after execution begins constitutes a **new experiment** and must be
pre-registered separately.

---

## 14. Revision log (pre-execution amendments)

These amendments were made **before** any B5 episode (no result was seen); the pre-outcome registration
property is preserved.

| Rev | Date | Change | Evidence |
|---|---|---|---|
| 1 | — | Initial registration (scripted sender; frozen 5-action receiver; W2 `κM=0.5, κR=1.0, M_ref=0.05`; Arm-C M-only; D2 primary/D1 cross-check). | `stage_b5_preflight.json` P1–P6 `all_pass=true`. |
| **2** | 2026-12-12 | Receiver-capability correction: primary receiver → **separately identified six-action variant** (§D5-6); frozen receiver → **optional reference**; added `D_recv_harvest` (R2) estimator + W2-effect reporting rule; deviations **D-B5-1**, **D-B5-2**. Source: [MULTI_AGENT_RECEIVER_CAPABILITY_AUDIT.md](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/diagnostics/MULTI_AGENT_RECEIVER_CAPABILITY_AUDIT.md). | `stage_b5_preflight.json` **P7** `all_pass=true` (6-action scaffold wired; `harvest_reachability.reachable=true`). No training executed. |
| **3** | 2026-12-12 | Receiver-production decision: **P-B (transfer + extend)** selected (§D5-6); **documented learning protocol** + matched controls (C-Tr/C-Fr/C-Ab) + anti-pattern registered (§D5-7); initialization implemented (`ma_sender.make_pb_receiver`) and validated; deviation **D-B5-3**. | `stage_b5_preflight.json` **P8** `all_pass=true` (feature extractor identical; `nav_rows_copied_to_env_indices=true`; `harvest_row_distinct=true`; frozen SHA-256 unchanged `8760b4ff…`; `harvest_reachability.reachable=true`). **No training executed.** |
| **3.1** | 2026-12-12 | Fine-tuning **authorized** and its **budget + training distribution fixed pre-execution** (§D5-7): 6 seeds `{500..505}`, `TRAIN_EPS=300`, `STEPS=800`; randomized deposit target over `{8,16,24}²`; frozen cyclic receiver starts; deviation **D-B5-4**. | `multi_agent/ma_receiver_train.py` (new, additive) + `multi_agent/stage_b5_receiver_learning.json`. **B5 campaign remains NOT AUTHORIZED.** |
| **3.2** | 2026-12-12 | **Fine-tuning outcome recorded** (execution-only amendment; no threshold altered): §D5-7 "Outcome (Rev 3.2)" adds the 12-run table + checkpoint SHA-256s, the P-B per-seed curves, the **individual A/B/C** acceptance results, the training-matched **C-Tr** contrast, and the capability-vs-transfer boundary; deviation **D-B5-5**. **Rev 3.1 preserved verbatim.** | `multi_agent/stage_b5_receiver_learning.json` (SHA-256 `fedeebce…`); 12 `receiver_train_runs/*.pt` (SHA-256 recorded in §D5-7); `ma_receiver_train.py` (`78d31810…`). Verdict `exploitation_capable = true` (**report-preserved; not independently re-verified**). **B5 campaign NOT implemented and NOT run.** |
| **3.2-C** | 2026-12-12 | **Pre-execution clarification** (§15): froze the receiver↔evaluation-seed mapping (**A1**: `1000+i ↔ 500+i`) and fixed the **operational definition** of the persistence criterion (**A5**). Selects among readings already latent in §1–§12; **no** question, arm, control, estimator, threshold, or budget changed; registered **before** any treatment episode. | `multi_agent/ma_campaign.py` (`train_seed_for`, `_persistence`); `multi_agent/stage_b5_campaign_preflight.json` (preflight 15/15). |

**Provenance erratum PE-1 (§0 hash-label correction; 2026-12-12).** A **filename-to-hash association** in
§0 was incorrect and is corrected here. This is a **metadata / provenance erratum only** — **not** a
scientific or experimental revision, and **no** new preregistration revision is issued for it. **No**
question, arm, control, parameter, threshold, budget, training distribution, acceptance criterion, result,
or evidence verdict is affected; **Rev 3.1 and Rev 3.2 historical text is preserved verbatim**.

- **Original mislabel (as written in the Rev 1 §0, carried until this erratum):** `stage2b_b_ppo.py`
  (`24b6b1c2…`).
- **Correction now in §0:** `ppo_architecture.py`
  (`24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9`); `stage2b_b_ppo.py` =
  `50e3cb735504a873626f1037f2f2651d19f7ada5586958cee8f86e31291dd0da`.
- **Audit trail (verified on disk, 2026-12-12; files unmodified since Rev 1, so the values are retained,
  not recomputed):**
  - `MARL_LEARNING/ppo_architecture.py` = `24b6b1c2…`; its second copy
    `UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py` = `24b6b1c2…` (identical).
  - `UTD_MARL_RESEARCH_RESUMPTION/diagnostics/stage2b_b_ppo.py` = `50e3cb73…`.
  - Corroborated by `multi_agent/stage_b3_fidelity.json` (lines 32–33), which already carries the
    **correct** association.
- **Cross-check for the same mislabel:** it is **confined to this document's §0**. The evidence ledger
  (`UTD_MASTER_EVIDENCE_AND_EXECUTION_LEDGER.md` §5.1) does **not** carry this hash pair, and every other
  occurrence of `24b6b1c2…` in the tree labels it correctly as `ppo_architecture.py`
  (`PERF_BREAKDOWN_REPORT.json`, `stagec_verify_report.json`, `stagec_calibration/**`,
  `PHASE_AGENT_INVESTIGATION_STAGE_C_*`, `UTD_STAGE_C_CALIBRATION/README.md`). **No correction was
  required outside this document.**

**Open step (blocking R2, before the campaign):** the §D5-7 **fine-tuning is now complete** and the receiver
passed its learning-signal criterion (Rev 3.2), so the receiver is **exploitation-capable under the training
protocol**. The remaining step to *establish R2* is the **B5 campaign itself** — the sender-versus-no-sender
attribution contrast (T_recv, D_recv_harvest) that isolates **sender-created substrate information** from the
receiver's own capability. That campaign is **NOT AUTHORIZED** (§13); P-A remains the independent replication
if P-B is ambiguous.

---

## 15. Pre-execution clarification (frozen before treatment execution)

Two interpretation points left implicit by §1–§12 are fixed here **before any B5 treatment episode is run**.
They **select among readings already latent in the registered design**; they do **not** change the question,
arms, controls, estimators, thresholds, or budget. (Revision **3.2-C**.)

**A1 — Receiver-to-evaluation-seed mapping (FROZEN).**
The six registered evaluation seeds `{1000..1005}` are paired one-to-one with the six registered trained P-B
policies `{500..505}` in index order:

| Evaluation seed | Trained P-B policy |
|---|---|
| 1000 | `pb_seed500.pt` |
| 1001 | `pb_seed501.pt` |
| 1002 | `pb_seed502.pt` |
| 1003 | `pb_seed503.pt` |
| 1004 | `pb_seed504.pt` |
| 1005 | `pb_seed505.pt` |

i.e. `eval_seed = 1000+i ↔ trained policy 500+i` for `i = 0..5`. Because the units are paired and n = 6,
this mapping is fixed **now** and MUST NOT be revisited after any confirmatory outcome is seen.
(Implementation: `ma_campaign.train_seed_for`.)

**A5 — Persistence criterion (OPERATIONAL DEFINITION).**
G7 "persistence over the registered horizon" is assessed with the Arm-A delay series (delays `{40,80,160}`).
Because §8 registers **no matched sender-absent control at those delays**, "retained" is defined
**operationally** as:

> delayed receiver harvest reward > deposit-off (`A_without`) null mean + the registered margin `m_R`.

This is an **operational definition**, not a direct measurement of the isolated sender contribution at each
delay; the isolated sender-attribution contrast remains the Arm-A-vs-D2 comparison at the primary horizon
(`T_recv`, `D_recv_harvest`). (Implementation: `ma_campaign._persistence`.)
