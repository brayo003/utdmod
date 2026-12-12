# MULTI_AGENT_RESULTS.md — Stage B5: substrate-mediated information transfer

**Deliverable** required by `MULTI_AGENT_B5_PREREGISTRATION.md` §11.
**Governing document:** `MULTI_AGENT_B5_PREREGISTRATION.md` **Rev 3.2-C** (§1–§15; including the
provenance erratum **PE-1** and the pre-execution clarification **§15**).
**Frozen substrate snapshot:** `5889ebc7e3ee20b5` (unchanged across every arm and unit).
**Backend:** accelerated `AccelGrid` (`accel_sha256 = 3a6033ec…`); `float64`, `fastmath=False`, FMA
contraction disabled (frozen parity).
**Executed:** 2026-12-12.

> **HEADLINE VERDICT: `NO EVIDENCE` — the registered sender/no-sender (and shared/private,
> spatial-scramble) contrasts are all null.** The sender **does** deposit substrate that reaches the
> receiver's observation (G1, G2 pass), but the receiver's **behaviour** does not depend on it
> (`T_recv = 0.0`), and **productive exploitation is not established** (`D_recv_harvest = 0.0`). This is
> a **bounded negative under the frozen configuration**, not a refutation of UTD in general.

---

## 0. Evidence tags used in this report

`LIVE OBSERVED` (measured this campaign) · `TELEMETRY CORROBORATED` (cross-checked against an
independent artifact) · `UNIT TESTED` · `NOT VERIFIED`. Findings are separated into **observed
measurement**, **implementation fact**, and **interpretation** throughout (§9.8 of the prereg).

**Artifacts (SHA-256):**

| artifact | role | SHA-256 |
|---|---|---|
| `multi_agent/stage_b5_campaign.json` | campaign result + gates | `5591c1a2b15737b754321d065a6f7e524d34ac9e0692dc7af4ca96ce0ea4ef49` |
| `multi_agent/multi_agent_decision.json` | decision (G-verdict) | `cae9b8933393c8a00914033f00cd8334f545c2798aa514c2a182bc9a4194ab0d` |
| `multi_agent/stage_b5_thresholds.json` | B5a pre-outcome thresholds | `27c7e4c05bf737b27c7325e261dd9fd320867e62d9d650a06475b6c6f4d14b07` |
| `multi_agent/stage_b5_greedy_companion.json` | greedy companion (non-gating) | `05961d0944075d0b6128bfa06034b2afe89f02859accaae937950582bbda7211` |
| `multi_agent/ma_campaign.py` | runner (additive) | `4f506281dd5e56c82cef3e846125cfccbeae522887cd2c1449241a4d71207501` |
| `multi_agent/campaign_runs/` (84×) | sampled per-unit records | combined SHA-256 `e8dc52489255b2b461449514ce9ddfd742d26a54557a663e70af1bfcd3e2996a` |
| `multi_agent/campaign_greedy_runs/` (84×) | greedy companion records | (see §5) |

---

## 1. What was executed

**Terminology (episodes vs inferential units — do not conflate).** The campaign executed **84 episodes**
in the **sampled primary** pass and **84 episodes** in the **greedy companion** — these are *executed
episode counts across the registered blocks*, **not** 84 independent inferential units. The
**inferential unit is the paired `(seed, direction)`**; the primary statistics treat the **two directions
per seed as identical**, so the sign-flip tests operate on **six paired seeds** (`{1000..1005}`). The
campaign must **not** be read as `n = 84`.

**Units.** Registered unit = paired `(seed, direction)`; seeds `{1000..1005}`; directions `0→1` and
`1→0` (role reversal, §10). Receiver = the Rev 3.2 **P-B six-action** policy `ma_six_action_receiver_pb_v1`
(checkpoints `pb_seed500..505.pt`), mapped **A1-frozen** `eval_seed 1000+i ↔ policy 500+i` (§15). Sender
= the **scripted** `ScriptedSender` depositing at the registered opportunity `(16,16)`. Receiver start
`(16,20)`; horizon `800` steps.

**Arms (§4).** A (shared real substrate) · A\_without / **D2** (sender impulses withheld) · B (private
substrates) · C (M-only spatial scramble) · D1 (shadow diagnostic) · persistence (Arm-A delay series
`{40,80,160}`) · observability probe (`full` vs `m_ablation`).

**Two passes.**

1. **Sampled campaign (PRIMARY)** — the registered 84-episode plan (§8), authorized under §13 on
   2026-12-12. `greedy = false`. **All primary estimators, gates, Holm correction, and the verdict are
   computed from this pass only.**
2. **Greedy companion (SUPPLEMENTARY, NON-GATING)** — a second **84-episode** pass with **only the
   action-selection mode changed** (`argmax` instead of sampling), on the **same registered episodes**
   (seeds, directions, arms, delays, receiver checkpoints, conditions). Written to a **separate output
   directory** (`campaign_greedy_runs/`); every record labelled `companion: greedy`. It is **outside the
   §8 84-episode budget** and does **not** feed any gate, threshold, or verdict (see §8-D-B5-6).

---

## 2. Thresholds (B5a — pre-outcome null calibration, §7.2(c))

Produced from **deposit-off data only** (`A_without` + `B` + `C`), written **before** any treatment
contrast was inspected.

| threshold | value | rule |
|---|---|---|
| `m_TV` (behavioural, G3/G4) | `0.05` | registered meaningful-effect TV |
| `m_R_receiver` (G5/G7) | `0.02875844360196262` | `3 × SD_null` (receiver harvest) |
| `m_R_collective` (G5) | `3.9635004442612365` | `3 × SD_null` (collective recovery) |
| `G1` ΔM floor | `1e-9` | registered |
| `G2` obs floor | `5.1489e-6` | `3 × M_center_sd` (frozen anchor) |

`SD_null_receiver_recovery = 0.009586147867320873` (mean of per-block SDs; `A_without` 0.02876, `B` 0.0,
`C` 0.0). `SD_null_collective_recovery = 1.3211668147537454`.
**Implementation fact:** thresholds are consumed unchanged; **no recalibration** was performed with
sampled *or* greedy results.

---

## 3. G-verdict table

| gate | quantity | value | threshold | result |
|---|---|---|---|---|
| **G1** Deposition | ΔM at opportunity (`A_with − A_without`, single cell) | `1.5041943459646203` | `≥ 1e-9` | **PASS** |
| **G2** Reception | receiver-observation effect (32-D max-abs) | `0.001242538293202718` | `≥ 5.1489e-6` | **PASS** |
| **G2b** Exploitation (R2 mechanism) | `D_recv_harvest` (`A_with − A_without`) | `0.0` (p `1.0`) | — (non-gating) | **NULL** |
| **G3** Causal dependence | `T_recv` (`A_with` vs D2) | `0.0` (p `1.0` = `64/64`) | `≥ 0.05` | **FAIL / null** |
| **G4** Spatial dependence | `T_recv` (`A_with` vs C) | `0.0031249999999999954` (p `0.125` = `8/64`) | `≥ 0.05` | **FAIL / null** |
| **G5** Collective utility | `D_coll` (`A_with` vs B) | `0.0` (p `1.0` = `64/64`) | `≥ m_R_coll` | **FAIL / null** |
| **G5** (incl.) | `D_recv_harvest` (`A_with` vs B) | `0.05` (p `0.5` = `32/64`) | — | **NULL** |
| **G6** Directional transfer | both directions, measured separately | per-direction measurements **identical**; effect null | both directions | **DESCRIPTIVE SYMMETRIC-NULL** (no independent directional test emitted; see §3-G6) |
| **G7** Persistence | delay curve on Arm A `{0,40,80,160}` | `{75.667, 72.083, 68.300, 60.783}` | `≥ null + m_R` | **G7 operational criterion NOT MET** (no delay retains) |

**Holm–Bonferroni** (family `{G3, G4, G5}`, `α = 0.05`, ties → `cummax`). The `p` column reports the
**exact enumerated** value `k/64` (see the disclosure below); the implementation's plus-one value is in
parentheses:

| rank | gate | p (exact `k/64`) | p (impl. `(k+1)/65`) | threshold | reject |
|---|---|---|---|---|---|
| 0 | G4 | `0.125` | `0.13846153846153847` | `0.0166666…` | false |
| 1 | G3 | `1.0` | `1.0` | `0.025` | false |
| 2 | G5 | `1.0` | `1.0` | `0.05` | false |

> **Statistical-method disclosure (sign-flip p-values).** The preregistered test is an **exhaustive paired
> sign-flip over six seeds** — `2^6 = 64` assignments, exact `p = k/64`. Inspection of the implementation
> (`UTD_STAGE_C_CALIBRATION/scripts/stagec_analysis.py`, `signflip_pvalue`) shows it **does enumerate all
> 64 assignments** (`B = 1 << n`; the decision JSON records `"B": 64`) **but nevertheless applies the
> plus-one correction** `p = (ge + 1)/(B + 1) = (k + 1)/65` — a convention intended for *Monte-Carlo*
> sampling, **not** exact enumeration (`LIVE OBSERVED` in the code; denominators `65` in the JSON confirm
> it). The extreme-assignment counts were then **independently recomputed from the raw per-unit records**
> (`LIVE OBSERVED`): G4 `ge = 8`, G5 `D_recv_harvest` `ge = 32`, all other sign-flip tests `ge = 64`.
> This report therefore reports the **exact enumerated** values, with the implementation value shown
> alongside:
> * **G4:** exact `8/64 = 0.125` (implementation `9/65 = 0.13846…`).
> * **G5** `D_recv_harvest`: exact `32/64 = 0.5` (implementation `33/65 = 0.50769…`).
> * All other sign-flip tests (`G2b`, `G3`, `G5` collective, secondary `D_recv`) have **`k = 64`**, so
>   exact `64/64 = 1.0` (implementation `1.0`) — **unchanged**.
> This is a **reporting/implementation deviation from the preregistered method, disclosed here**; it is
> **not** a design change. **No gate flips under either convention:** G4 (`0.125`) stays above its Holm
> threshold (`0.01667`) and G5 stays non-significant. The verdict is unaffected.

**Evidence tier (§7.3): `NO EVIDENCE`** (`holm_reject_count = 0`). G1/G2 are **mechanism checks** and are
excluded from the Holm family (§5); they pass, so the sender's contribution *does* reach the substrate
and the receiver's *observation* — it simply produces **no behavioural or utility difference**.

> **G6 note — descriptive, not an independent test (reporting/implementation limitation).** §5 registers
> **G6** (directional transfer: both directions analysed separately). In the executed campaign the two
> directions produced **identical measurements** for every block and seed (§4.2), **but the decision
> artifact pools the directions into the `n = 6` paired unit (§7.1) and emits no standalone directional
> inferential field** — so **no independent directional test result exists**. G6 is therefore reported as
> a **descriptive symmetric-null** finding, *not* a completed independent statistical test: the per-seed
> `0→1` and `1→0` records are byte-identical, and the effect being tested is **null**. This is disclosed
> as a **reporting/implementation limitation**, not a positive directional result.

---

## 4. Sampled PRIMARY results (`greedy = false`)

Receiver identity `ma_six_action_receiver_pb_v1`; `n_actions = 6`. Action index order:
`0:HARVEST, 1:REST, 2:MOVE_N, 3:MOVE_S, 4:MOVE_E, 5:MOVE_W`.

### 4.1 Per seed (both directions identical) — `A_with`, `A_without`, `B`, `C`

**`A_with` (shared real substrate):**

| seed | harvest frac | entropy | `r_harvest` | action counts `[H,R,N,S,E,W]` |
|---|---|---|---|---|
| 1000 | 0.98000 | 0.1169 | 78.400 | `[784, 6, 2, 4, 2, 2]` |
| 1001 | 0.95125 | 0.3182 | 76.100 | `[761, 2, 8, 8, 11, 10]` |
| 1002 | 0.94500 | 0.2799 | 75.600 | `[756, 1, 10, 11, 14, 8]` |
| 1003 | 0.95625 | 0.2288 | 76.500 | `[765, 8, 16, 2, 3, 6]` |
| 1004 | 0.92125 | 0.3618 | 73.700 | `[737, 8, 5, 15, 18, 17]` |
| 1005 | 0.92125 | 0.4445 | 73.700 | `[737, 15, 12, 10, 15, 11]` |

**`A_without` / D2 (sender impulses withheld):** harvest fraction, `r_harvest`, and **action counts are
byte-identical to `A_with` for every seed** (e.g. seed 1000 → `[784, 6, 2, 4, 2, 2]`, `r_harvest 78.400`).
Only the reported **entropy** differs in the 4th decimal (e.g. 1001: 0.3182 → 0.3185; 1005: 0.4445 →
0.4466) and the final observation vector differs at ~1e-5 — the receiver's **chosen actions do not change**.

**`B` (private substrates):**

| seed | harvest frac | entropy | `r_harvest` | action counts |
|---|---|---|---|---|
| 1000 | 0.98000 | 0.1187 | 78.400 | `[784, 6, 2, 4, 2, 2]` |
| 1001 | 0.95000 | 0.3296 | 76.000 | `[760, 2, 8, 8, 11, 11]` |
| 1002 | 0.94250 | 0.2830 | 75.400 | `[754, 1, 10, 11, 15, 9]` |
| 1003 | 0.95625 | 0.2364 | 76.500 | `[765, 8, 16, 2, 3, 6]` |
| 1004 | 0.92125 | 0.3637 | 73.700 | `[737, 8, 5, 15, 18, 17]` |
| 1005 | 0.92125 | 0.4548 | 73.700 | `[737, 15, 12, 10, 15, 11]` |

**`C` (M-only spatial scramble):**

| seed | harvest frac | entropy | `r_harvest` | action counts |
|---|---|---|---|---|
| 1000 | 0.97875 | 0.1306 | 78.300 | `[783, 7, 2, 4, 2, 2]` |
| 1001 | 0.94625 | 0.3423 | 75.700 | `[757, 3, 8, 9, 12, 11]` |
| 1002 | 0.94125 | 0.2921 | 75.300 | `[753, 1, 10, 11, 15, 10]` |
| 1003 | 0.95625 | 0.2430 | 76.500 | `[765, 8, 16, 2, 3, 6]` |
| 1004 | 0.92125 | 0.3690 | 73.700 | `[737, 8, 5, 14, 19, 17]` |
| 1005 | 0.91250 | 0.4762 | 73.000 | `[730, 16, 13, 11, 16, 14]` |

### 4.2 Per direction (role reversal)

For **every** block and seed, the `0→1` and `1→0` units are **identical** (same `receiver_action_counts`,
harvest fraction, `r_harvest`, entropy). The scenario is **direction-symmetric** under the scripted
sender; the §10 role-reversal control is satisfied (`LIVE OBSERVED`).

### 4.3 Aggregate (mean over the 12 units per block)

| block | `n` | mean harvest frac | mean entropy | mean `r_harvest` |
|---|---|---|---|---|
| `A_with` | 12 | 0.9458 | 0.2917 | 75.667 |
| `A_without` (D2) | 12 | 0.9458 | 0.2922 | 75.667 |
| `B` | 12 | 0.9452 | 0.2977 | 75.617 |
| `C` | 12 | 0.9427 | 0.3089 | 75.417 |
| `D1` (shadow) | 6 | 0.9458 | 0.2917 | 75.667 |
| persistence | 18 | 0.8382 | 0.2886 | 67.056 |
| observability | 12 | 0.9523 | 0.2584 | 76.183 |

**Primary contrasts (needed for the gates):**

- `T_recv(A_with, A_without)` = **`0.0`** — all 12 per-unit TV values are `0.0`. Behaviour is invariant
  to the sender.
- `T_recv(A_with, C)` = **`0.003125`**, per-unit TV `[0.00125, 0.00125, 0.005, 0.005, 0.00375, 0.00375,
  0.0, 0.0, 0.00125, 0.00125, 0.00875, 0.00875]` (values come in identical direction pairs).
- `D_recv_harvest(A_with, A_without)` = **`0.0`**.
- `D_recv_harvest(A_with, B)` = **`0.05`**, per-seed `[0, 0.1, 0.2, 0, 0, 0]`.
- `D_coll(A_with, B)` = **`0.0`**, per-seed `[0, 0, 0, 0, 0, 0]`.
- `D_recv(A_with, A_without)` (recovery proxy, reported **separately**) = `-0.01231362988892113`
  (per-seed `[0, -0.07388, 0, 0, 0, 0]`).

Every primary p-value is far from the Holm thresholds; **no primary contrast is rejected**.

### 4.4 Persistence (G7) and observability probe

Persistence delay curve (Arm A, forward direction; null mean = deposit-off `A_without` = `75.667`):

| delay | mean `r_harvest` | retained (`≥ null + m_R`)? |
|---|---|---|
| 0 | 75.667 | (baseline) |
| 40 | 72.083 | no |
| 80 | 68.300 | no |
| 160 | 60.783 | no |

Harvest **decreases monotonically** with delay; the report notes the mechanism directly: the delay
protocol **forces the receiver to REST**, so the drop reflects **missed harvest opportunities during the
forced-rest interval**, not a measured decay of the sender's contribution. The registered G7 outcome is
therefore reported as **the G7 operational criterion was NOT MET** (§15/A5), and it is explicitly *not* a
direct physical persistence measurement: **there is no matched deposit-off delay series** isolating the
sender's contribution at each delay, so this result does **not** independently establish that the
sender's substrate physically decayed or could not persist.

Observability probe (exploratory, excluded from the confirmatory family, §9.1): `full` vs `m_ablation`
give near-identical behaviour (mean harvest fraction 0.9523); the receiver is trained **`resource_only`**,
so the direct-M observation mode barely alters behaviour.

---

## 5. Greedy companion (SUPPLEMENTARY, NON-GATING)

`greedy = true` (argmax), the same **84 registered episodes**, separate output dir `campaign_greedy_runs/`.
**Purpose:** satisfy §11's "reported alongside" requirement and probe how much of the sampled result is
action-sampling noise. **It does not replace the sampled primary and feeds no gate.**

**Separation verification (`LIVE OBSERVED`):** sampled dataset **untouched** — combined SHA-256
`e8dc5248…` identical before and after; `0` sampled records labelled greedy/companion. Greedy dataset:
`84/84` records, **all** labelled `companion: greedy` (`greedy_all_greedy = true`).

**Key result:** under argmax the receiver **HARVESTS on every step in every non-delay unit**
(`action counts [800, 0, 0, 0, 0, 0]`, `r_harvest = 80.0`), in **all** of `A_with`, `A_without`, `B`, `C`,
`D1` and the observability units. The greedy policy is therefore also **invariant to the arm** — it
confirms and sharpens the sampled null, rather than reversing it.

| block | `n` | greedy harvest frac | greedy mean entropy | greedy mean `r_harvest` | sampled harvest frac (ref) |
|---|---|---|---|---|---|
| `A_with` | 12 | 1.0000 | 0.2779 | 80.000 | 0.9458 |
| `A_without` (D2) | 12 | 1.0000 | 0.2780 | 80.000 | 0.9458 |
| `B` | 12 | 1.0000 | 0.2814 | 80.000 | 0.9452 |
| `C` | 12 | 1.0000 | 0.3498 | 80.000 | 0.9427 |
| `D1` | 6 | 1.0000 | 0.2779 | 80.000 | 0.9458 |
| persistence | 18 | 0.8833 | 0.2825 | 70.667 | 0.8382 |
| observability | 12 | 1.0000 | 0.2546 | 80.000 | 0.9523 |

**Per seed / per direction (greedy).** Directions are again **identical** per seed. Representative
per-seed `A_with` action counts are `[800, 0, 0, 0, 0, 0]` for all six seeds; `B`/`C` likewise. The only
structure is the **persistence** block, where the forced REST during the delay window gives exactly
`[800 − delay, delay, 0, 0, 0, 0]` (e.g. delay 40 → `[760, 40, 0, 0, 0, 0]`, `r_harvest 76.0`), so the
greedy delay curve is `{0: 80.0, 40: 76.0, 80: 72.0, 160: 64.0}` — again monotonically decreasing, no
retention.

**Interpretation:** the sampled policy is **near-greedy with sampling noise**; both modes give the same
conclusion (`T_recv = 0`, no arm-dependence, no exploitation). The greedy companion is corroborating
evidence (`TELEMETRY CORROBORATED` relative to the sampled primary), **not** a new confirmatory family.

---

## 6. Genuine-negative verification (`T_recv = 0` is real, not an artifact)

`LIVE OBSERVED`. For the matched pair `seed1000 / 0→1`:

- `A_with`: `receiver_action_counts = [784, 6, 2, 4, 2, 2]`, harvest fraction `0.98`, `r_harvest = 78.400`.
- `A_without`: `receiver_action_counts = [784, 6, 2, 4, 2, 2]`, harvest fraction `0.98`, `r_harvest = 78.400`.
- The two runs start from the **same** `initial_hash` (`3956ae7bbfd35b6a`) and, by construction of the
  sender contrast, **diverge in the substrate** (`A_with` deposits M: `M_at_target 1.724`, `M_max 1.724`;
  `A_without`: `M_at_target 0.219`, `M_max 0.789`) — yet the receiver's action histogram is unchanged.

**Why this is expected:** the primary receiver is **`resource_only`** (it cannot observe M; §9.1), and its
learned policy is a near-deterministic "harvest in place" policy. The sender's M deposit does not change
the **resource** at the receiver's cell enough to flip any sampled action (harvest fraction and reward are
identical to the last digit). Hence a genuine **behavioural invariance**, not a wiring fault — corroborated
by G1/G2 passing (the deposit *is* present and *does* reach the observation) while G3 is exactly zero.

---

## 7. Interpretation boundaries (prereg §9)

`LIVE OBSERVED` / `NOT VERIFIED` as tagged.

1. **Resource-mediated only (§9.1).** B5's confirmatory claim is resource-mediated; **direct-M perception
   is NOT established**. The observability probe is exploratory, excluded from the family. `NOT VERIFIED`.
2. **R1 vs R2 (§9.2).** `T_recv` (R1 reception) is **0.0** and `D_recv_harvest` (R2 exploitation) is
   **0.0**. **A positive R1 without R2 would not establish productive exploitation** — here **neither** is
   positive. The six-action variant *can* harvest (Rev 3.2), but it does not **exploit sender-created**
   substrate information.
3. **D2 footprint limitation (§9.3).** G3 concerns the sender's **full environmental footprint**
   (incl. resource-mediated consequences), not the substrate channel alone.
4. **Scripted sender (§9.4).** H1 is tested with a **non-learned** depositor; "a learned agent acquires
   sender behaviour" is **out of scope**.
5. **Arm C scope (§9.5).** Arm C is the **M-only** intervention; results say nothing about joint
   A/M/D/B/S observation-level permutation.
6. **No forced pass (§9.6).** Nulls are reported as nulls.
7. **W2-effect labelling (§9.7).** Magnitudes are labelled by aggregation/horizon/contrast; single-cell
   and grid-summed effects are never compared across aggregation/horizon.
8. **Three-level separation (§9.8).** Observed vs implementation fact vs interpretation are tagged.
9. **No generalization (§9.9).** No claim beyond the frozen substrate, this configuration, and this budget.
10. **A1/A5 (§15).** A1 receiver↔seed mapping is **frozen** (`1000+i ↔ 500+i`); A5 makes the G7 criterion
    an **operational definition**, not a per-delay isolation of the sender's contribution.

---

## 8. Deviations and clarifications recorded with this result

| id | item | nature |
|---|---|---|
| **A1** | Receiver↔evaluation-seed mapping frozen (`1000+i ↔ pb_seed{500+i}.pt`) **before** treatment (§15, Rev 3.2-C). | pre-execution clarification |
| **A5** | G7 persistence = **operational definition** (delayed harvest `> A_without` null + `m_R`), not a per-delay isolated measurement (§15). Reported as "G7 operational criterion not met". | pre-execution clarification |
| **D-B5-6** | **Greedy companion pass** (84 episodes, argmax) executed as a **supplementary, non-gating** pass. §8 did **not** budget greedy episodes; this second pass is therefore recorded as an execution **outside the original registered budget**. It changes **only** the action-selection mode on the **same** registered episodes; the sampled dataset is untouched (SHA-verified); no threshold, gate, or verdict uses it. | execution deviation (disclosed) |
| **D-B5-7** | **Sign-flip p-value convention.** Prereg registers **exhaustive enumeration** (`2^6 = 64`) with exact `p = k/64`; the implementation enumerates all 64 but applies the **plus-one** correction `(k+1)/65` (a Monte-Carlo convention). Reported here as exact `k/64` with the implementation value in parentheses; **no gate flips** (see §3 disclosure). | reporting/implementation deviation (disclosed) |
| **D-B5-8** | **G6 not emitted as an independent test.** §5 registers G6 (directional transfer, both directions analysed separately); the decision artifact pools directions (`n = 6`) and emits **no standalone directional inferential field**. The two directions produced **identical measurements**, so G6 is a **descriptive symmetric-null** with a reporting/implementation limitation — **not** a completed independent statistical test. | reporting/implementation limitation (disclosed) |
| **D-B5-9** | **Episodes vs inferential units.** **84 episodes** were executed in the sampled primary and **84 episodes** in the greedy companion; the inferential unit is the paired `(seed, direction)` → **six paired seeds** (`{1000..1005}`) for the sign-flip tests, directions identical per seed. Not `n = 84`. | terminology clarification |

No scientific parameter, threshold, arm, control, estimator, budget (of the primary pass), training
distribution, or frozen source was changed after a result was seen.

---

## 9. Conclusion

**B5 (registered sampled campaign): `NO EVIDENCE`.**

The evidence resolves into **three distinct layers** — this is not a blanket null:

| layer | finding | status |
|---|---|---|
| Substrate deposition | the sender creates a detectable substrate trace at the opportunity | **ESTABLISHED** (G1 PASS) |
| Effect on receiver observation | the deposit reaches the receiver's (resource-only) observation | **ESTABLISHED** (G2 PASS) |
| Behavioural response & productive exploitation | the receiver does not convert it into a behavioural or harvest advantage | **NOT ESTABLISHED** (G3/G4/G5 null; R1/R2 not achieved) |

- The sender **creates** substrate that **reaches** the receiver's observation: **G1 PASS, G2 PASS**
  (`LIVE OBSERVED`).
- The receiver's **behaviour does not depend** on the sender: `T_recv(A_with − A_without) = 0.0`
  (G3 null), `T_recv(A_with − C) = 0.003125 ≪ 0.05` (G4 null), `D_coll = 0.0` (G5 null), all Holm
  non-rejections. **The G7 operational criterion was not met** (no delay retained — §4.4).
- **R1 (reception) is not achieved behaviourally; R2 (productive exploitation) is not achieved.** A
  greedy companion (non-gating) reproduces the same conclusion, confirming the sampled result is not a
  sampling artifact.

**Boundary — what this null does and does not establish.** The receiver is already **strongly biased
toward harvesting in place**: its sampled policy harvests on **≈92–98 %** of steps and greedy decoding
harvests on **every** step. The experiment therefore establishes a **behavioural null for *this* trained
receiver and configuration**. It does **not** establish that a receiver able to **actively search,
navigate, or interpret spatial substrate structure** could never exploit the channel — that is a
different policy and a different, unrun experiment.

Within the frozen configuration, this is a **bounded negative**: the substrate channel carries the
sender's footprint, but this **resource-only, near-greedy frozen receiver** does not convert it into a
behavioural or utility advantage. This **does not** refute UTD in general and **does not** address
learned sender–receiver coordination (B6, out of scope).

**Status:** the registered B5 confirmatory campaign is **complete**. Interpretation is bounded to the
frozen substrate, this configuration, and this budget.
