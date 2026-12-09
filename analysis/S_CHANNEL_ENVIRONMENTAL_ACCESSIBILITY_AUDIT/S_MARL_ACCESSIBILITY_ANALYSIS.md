# S_MARL_ACCESSIBILITY_ANALYSIS

**Deliverable §8 / §10.5** — separation of *environmental* accessibility (Minecraft) from
*MARL* accessibility (Python `utd_marl_env`).

Method: the **verbatim Python MARL single-cell step** (from the prior reference harness) is
driven by the six-action disturbance family. Source read read-only:
`simulation_lab/mathSim/utd_marl_env.py`. Machine output: `results/marl_accessibility.json`.

---

## 1. Java(Minecraft) vs Python(MARL) — the differences that matter for S

| aspect | Java / Minecraft | Python / MARL | S consequence |
|---|---|---|---|
| initial S | **0.5** (field-contract neutral) | **0.0** (`init_structural = 0.0`) | MARL S starts far from neutral; needs recenter or formation |
| disturbance granularity | per-block, **rate-amplified** (×1–25) | flat **0.042** per HARVEST | Java mining overshoots the ceiling; MARL does not |
| movement | MOVEMENT **injects** a substrate impulse | MOVEMENT **only moves position** (`_resolve_movements`) — **no impulse** | MARL has no sustained-locomotion input path |
| rest | SLEEP gives −0.02 relief | REST gives **no input** | both are quiescent |
| A-raising actions | mining, forestry, movement, combat | **only HARVEST** | MARL has a single disturbance lever |
| memory threshold | `memoryFormationThreshold = 0.012` | `0.020` | MARL memory gate slightly stricter |
| D equation | Java depth **ledger** | legacy `coupling_d + depth_growth − depthDecay·D` | D trajectory differs (parity gap) |
| recenter rate | `1/(6·3600/dt)` | same | ≈6 h game time to recenter |
| episode | unbounded world | `max_steps = 500` (125 s) | barely above the 120 s qualification |

---

## 2. Why S in MARL starts near zero and why that is *not* formation

`idle` (no input at all, 2000 steps): **S rises 0.000 → 0.0114**, purely from the recenter term.
Because `sRecenterRate = 1/86400 ≈ 1.16e-5`, returning 0 → 0.5 by recentering alone would take
**~86 400 steps (6 simulated hours)**. Within one 500-step episode S sits essentially at 0.
→ Any S increase from a near-zero start on short horizons is **recentering**, not structural
formation. (This is exactly the distinction §9 demands for the earlier audit's "Test E".)

---

## 3. HARVEST duty cycles — can MARL hold the conjunction?

Impulse = flat 0.042 applied every `period` steps (otherwise 0). The stability conjunction is
Java-identical.

| policy (harvest 0.042 every …) | burst max | A max | stable fraction | max stability timer | S max |
|---|---|---|---|---|---|
| every 1 step (continuous) | **0.0420 ✗** | 0.402 | **0.0000** | 0.00 s | **0.0005** |
| **every 2 steps** | 0.0215 | 0.209 | **0.9820** | **1473 s** | **0.983** |
| every 3 steps | 0.0147 | 0.145 | 0.9303 | 736 s | 0.797 |
| every 4 steps | 0.0113 | 0.111 | 0.9098 | 444 s | 0.471 |
| every 5 steps | 0.0093 | 0.098 | 0.8225 | 215 s | 0.129 |
| every 8 steps | 0.0062 | 0.067 | 0.0000 | 0.00 s | 0.034 |
| every 20 steps | 0.0033 | 0.025 | 0.0000 | 0.00 s | 0.034 |

**Findings:**
- **Continuous harvest (every step)** pushes burst to 0.042 ≥ 0.04 → the conjunction never
  holds and `rateLoss` drives **S down to 0.0005** — genuine S **damage**, not inertness.
- A **rhythmic harvest of roughly 1-in-2 to 1-in-5 steps** keeps burst below the ceiling while
  A stays above the 0.08 gate → the conjunction holds and **S forms** (up to 0.98 at 1-in-2).
- Sparse harvest (≥1-in-8) drops A below 0.08 → no formation.
- So MARL **is** formation-accessible, but only through a *specific structured rhythm* that the
  six-action space makes reachable.

**Important qualifier:** MARL succeeds where Java mining fails **only because MARL HARVEST is
flat 0.042** — it lacks the Java rate multiplier. The moment the per-step impulse is steady at
the ceiling (harvest every step), MARL exhibits the *same* antagonism as Java.

---

## 4. Does the default episode allow full formation?

The stability gate needs **120 s = 480 steps** of unbroken conjunction. With
`max_steps = 500` (125 s), formation can only *begin* near the very end of an episode. A
1-in-2 harvest rhythm starting at step 0 reaches the gate at ~step 480 ⇒ full S formation is
**not** achievable inside one default episode; it requires either longer episodes or an agent
trained across episodes that preserves substrate state. (The 500-step bound is a MARL-only
limitation with no Minecraft counterpart.)

---

## 5. MARL accessibility classification

| scope | reachable? | note |
|---|---|---|
| mathematically reachable | yes | per-step input ∈ [0.0114, 0.0397] |
| reachable through MARL actions | **conditionally yes** | HARVEST at ≈1-in-2…1-in-5 step rhythm |
| reachable through MARL *defaults* | no | 500-step episodes + continuous harvest both fail |
| reachable through Minecraft environmental actions | conditionally yes (see §`S_QUALIFICATION_REACHABILITY.md`) | requires sustained locomotion; mining fails |

MARL is therefore **not** a faithful proxy for the Java environment on the S question: its
single flat disturbance lever *makes the band reachable*, whereas the Java rate amplifier
*makes it unreachable via the dominant action*.
