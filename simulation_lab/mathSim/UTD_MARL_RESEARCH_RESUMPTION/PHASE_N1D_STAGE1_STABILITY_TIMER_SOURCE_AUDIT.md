# PHASE N1-D — STAGE 1: STABILITY-TIMER SOURCE AUDIT

> ## STATUS: **READ-ONLY EVIDENCE ARTIFACT — ADDITIVE**
> Stage 1 of the stability-timer interruption investigation. This document **records** what the
> frozen source establishes. It runs **no** simulation, **changes no** code, and **modifies no**
> existing protocol. It is subject to the corrections register in §8.
>
> **Target:** `stabilityTimerSeconds` (primary) and `memoryTimerSeconds` (secondary/contrast).
> **Substrate:** [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py)
> — sha256 `52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5`, **unmodified**.

**Evidence classes:** `ESTABLISHED` (read verbatim from source) · `INFERENCE` (reasoned, not executed)
· `OPEN` (cannot be resolved read-only).

**Scope guard.** No new substrate trajectory was run; no interpreter experiment was run; no agent
was trained; no frozen equation, coefficient, threshold, ordering, script or result was modified;
no Git state was changed; no existing artifact was deleted, overwritten, renamed or regenerated.
Only this file was created.

---

## 1. Method and scope

The two reset-on-violation timers `memoryTimerSeconds` and `stabilityTimerSeconds` were read in
their full dynamic context: the state dataclass, the field-step update, the gate functions, the
parameters, the consumers of the gate outputs, and every place the timers are serialised or
observed. The audit answers the six feasibility checks the investigation requires (§7) and fixes
the arithmetic that governs the whole design (§3, §8).

---

## 2. Timer equations and reset conditions — `ESTABLISHED`

Both timers are updated inside `State.apply_unified_field_step`, with
`dt = INTEGRATION_DT_SECONDS = 0.25 s` (`[SRC]` [java_faithful_substrate.py#L84](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L84)); i.e. **4 steps = 1 s**.

### 2.1 `memoryTimerSeconds` — `[SRC]` [#L555-L560](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L555-L560)

```
if prevA >= memoryFormationThreshold:        # 0.012
    memoryTimerSeconds += dt
else:
    memoryTimerSeconds  = 0.0                 # single-sample reset
memory_gate = ramp_gate(memoryTimerSeconds, 10.0, 5.0)
```

- Reset driver: **`prevA` only** (previous-step activation, a P field).
- Reset rule: one sample with `prevA < 0.012` sets the timer to `0.0`.
- ⇒ `memoryTimerSeconds` is exactly the **age of the current episode of `prevA ≥ 0.012`** — a pure
  functional of the **activation trajectory**.

### 2.2 `stabilityTimerSeconds` — `[SRC]` [#L562-L572](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L562-L572)

```
stable = (prevA in [0.08, 1.0]) and (prevM >= 0.03) and (prevD >= 0.05) and (burstEwma < 0.04)
if stable: stabilityTimerSeconds += dt
else:      stabilityTimerSeconds  = 0.0
stability_gate = ramp_gate(stabilityTimerSeconds, 120.0, 180.0)
```

- Reset drivers: **`prevA`, `prevM`, `prevD` (P fields) and `burstEwma` (an X accumulator, τ = 5 s)**.
- Reset rule: one sample failing **any** conjunct sets the timer to `0.0`.
- ⇒ `stabilityTimerSeconds` is the **age of the current episode of the joint stability condition**,
  and unlike the memory timer it depends on a quantity (`burstEwma`, the EWMA of the impulse) that
  is **not** in P.

### 2.3 Parameters (`[SRC]` [#L51-L84](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L51-L84))

| Parameter | Value | Used by |
|---|---|---|
| `memoryFormationThreshold` | 0.012 | memory reset |
| `memoryQualificationSeconds` | 10.0 s | memory gate |
| `memoryFormationRampSeconds` | 5.0 s | memory gate |
| `sStableActivationMin / Max` | 0.08 / 1.0 | stability reset |
| `sStableMemoryMin` | 0.03 | stability reset |
| `sStableDepthMin` | 0.05 | stability reset |
| `sBurstRateThreshold` | 0.04 | stability reset |
| `sBurstEwmaTauSeconds` | 5.0 s | `burstEwma` dynamics |
| `sStabilityQualificationSeconds` | 120.0 s | stability gate |
| `sStabilityRampSeconds` | 180.0 s | stability gate |

### 2.4 Gate function — `[SRC]` [#L129-L133](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L129-L133)

`ramp_gate(t, q, r) = 0` while `t < q`; then `min(1, (t − q)/r)`; then `1`.

---

## 3. Timing windows (corrected arithmetic) — `ESTABLISHED`

Two independent horizons must not be confused:

- **The substrate clock:** `dt = 0.25 s` ⇒ `steps × 0.25 = seconds`.
- **The existing N1-D apparatus horizon:** `T_TOTAL = 400` **steps** (`[SRC]` [run_n1d_pilot.py#L53](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py#L53)), i.e. **100 seconds**, not 400 seconds. (The default tail grid `DEFAULT_GRID = (25,…,300)` and the AE-test tails (`280…350`) are likewise in **steps**.)

Gate windows in **both** units:

| Timer | Qualifies (`gate > 0`) | Saturated (`gate = 1`) | Window live |
|---|---|---|---|
| memory | 10 s = 40 steps | 15 s = 60 steps | 5 s = 20 steps |
| stability | 120 s = 480 steps | 300 s = 1200 steps | 180 s = 720 steps |

**Principal consequence (`ESTABLISHED`).** The existing 400-step (100 s) horizon is **shorter than
the stability qualification time (120 s)**. Therefore under the current apparatus the
`stability_gate` is **identically 0** for the whole run, and the stability timer is **never
gate-live from a reset start**. Any test that requires a gate-live stability regime (Regime II, or
the saturated sub-variant of Regime I) **must adopt a longer horizon** — the design must state it
explicitly. No change to `dt` or to the timer implementation is permitted.

**Correction to the earlier Stage-1 draft:** prior text gave `T_TOTAL = 400 s` and described a
"70 vs 16" pair as *saturated*. Both were wrong; see §8.

---

## 4. Where the timers feed — `ESTABLISHED`

| Timer | gate | consumer | effect |
|---|---|---|---|
| `memoryTimerSeconds` | `memoryFormationGate` | `ctx.memoryFormationGate` → `dM` ([#L398-L400](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L398-L400)) | multiplies memory formation |
| `stabilityTimerSeconds` | `stabilityFormationGate` | `ctx.stabilityFormationGate` → `dS` ([#L461-L462](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py#L461-L462)) | multiplies structural-resistance build |

The **only** dynamic use of either timer is through its gate. There is no other consumer.

---

## 5. Visibility — `ESTABLISHED`

- **Not in P.** `P = {activation, memory, fieldDepth, baseline, structuralResistance, transport}`;
  both timers are in `X` (`[SRC]` [run_n1d_pilot.py#L58-L60](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py#L58-L60)).
  ⇒ The frozen P-only matcher **cannot** see either timer; your "no timer values in matching"
  safeguard is satisfied **by construction**.
- **Not in the observation.** obs = local `[A,M,D,B,S,resource]` + 4 von-Neumann neighbours +
  position = 32 (`[SRC]` [faithful_marl_env.py#L12, #L67](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py#L12-L67)). No timer entries; **no `burstEwma`** either.
- **Not in the reward.** `R = yield·y + degrade·max(0,ΔD) + survival + 0.3·M·[A<0.01 ∧ M>0.1]`
  (`[SRC]` [faithful_marl_env.py#L14-L15, #L145-L151](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py#L145-L151)). No timer term.

The timers are therefore **hidden from a snapshot** (interpreter view) and **hidden from the
instantaneous observation** (agent view). Whether they are hidden from a *memory-bearing* receiver
is a separate question (§6, §9 — Claim D).

---

## 6. Regime structure — `INFERENCE` (design logic, not executed)

Two regimes, because the timer's *function* and its *fingerprint* are the same phenomenon:

**Regime I — equal-gate retention (primary).** Both trajectories have the **same gate output** at
measurement, with **different raw timer values**:
- **I-a — sub-threshold:** both timers `< 120 s`, so **both gates = 0**. (Not "saturated"; see §8.)
- **I-b — saturated:** both timers `≥ 300 s`, so **both gates = 1**. Requires a horizon `≥ 1200`
  steps plus margin.

Equal gate ⇒ identical P dynamics at the measurement point ⇒ P can remain matched; the raw timer
difference is **retained but dynamically inert at that instant**.

Caveat (`INFERENCE`): equal gate output is **not** permanent dynamical equivalence. Two sub-threshold
timers cross qualification at **different future times** under a continued qualifying input ⇒ latent
future divergence. This must be treated as a distinct downstream question, not folded into Regime I.

**Regime II — gate-live difference (secondary).** One timer qualifies (`gate > 0`) and the other does
not ⇒ **different P dynamics** ⇒ a **functional** effect, but also **irreducible P divergence during
the common sequence**. Regime II results must **not** be pooled with Regime I Δ-history analysis; a
failed match here is **not** evidence against historical information.

**The tension (`INFERENCE`):** the clean information test lives where the gate is equal (Regime I);
the functionally-live case (Regime II) is exactly where P cannot be held fixed. There is no regime in
which a *live* timer difference coexists with *exact* P equivalence.

---

## 7. Verdict against the six feasibility checks

| Check | Verdict | Basis |
|---|---|---|
| Exact update equations and reset conditions | **ESTABLISHED** | §2 (`ESTABLISHED`) |
| Whether the gates depend on fields already in P | **PARTIAL** | reset *drivers* are P-derived (memory: `A`; stability: `A,M,D` **plus `burstEwma`∈X**); gate *value* is X (§2.1–2.2) |
| Whether interruption can yield different timers after a common sequence | **PLAUSIBLE / OPEN** | mechanically sound (§6); P-convergence-with-equal-gate requires a pilot |
| Whether P-matching is achievable without timer values | **ESTABLISHED (blind); feasibility limited** | matcher blind to X (§5); exact matching only in Regime I (§6) |
| Whether timer differences survive to measurement | **ESTABLISHED (non-decaying)** | timers persist until next violation (§2); *functional* inertness caveat (§6) |
| Whether there are enough independent schedules | **OPEN** | design/pilot question; D-12 floor ≥ 8 held-out per class |

**Cannot be concluded read-only:** that matching succeeds; that a surviving difference is
gate-*live*; that the timer is non-reconstructible by a memory-bearing receiver.

---

## 8. Corrections register (binding on Stage 2)

1. **Timing.** The N1-D horizon `T_TOTAL = 400` is **400 steps = 100 s**, not 400 s. The stability
   gate qualifies at **120 s (480 steps)** and saturates at **300 s (1200 steps)**; therefore the
   current 100 s horizon **cannot** exhibit a gate-live stability regime from a reset timer. Stage 2
   must define a longer horizon where a gate-live or saturated regime is required. No change to `dt`
   or to the timer implementation.
2. **Terminology — inert vs saturated.** Raw values below qualification (e.g. `70` and `16` **seconds**,
   both `< 120 s`) both give **gate = 0**: they are **gate-inert**, **not saturated**. A *saturated*
   pair requires **both** timers `≥ 300 s` (both gate = 1).
3. **Agent implication.** `stabilityTimerSeconds` is **not necessarily reconstructible** by the
   current receiver: its reset depends on `burstEwma`, which is **absent from the 32-dim
   observation**. A receiver with sufficient state/input access *might* reconstruct it, but this is
   **not demonstrated**. The protocol must distinguish **snapshot-level historical information**
   (Claims A–C) from **information unavailable to a memory-bearing agent** (Claim D).
4. **Primary target.** `stabilityTimerSeconds` is the **primary** target; `memoryTimerSeconds` is a
   contrast (it is determined by the activation trajectory alone, and its gate saturates within 15 s,
   so its differences are usually inert).

---

## 9. Claim boundary (carried into Stage 2 §8)

| Claim | Meaning | Established by |
|---|---|---|
| **A** | matched P retains a measurable timer difference | Regime I construction + measurement |
| **B** | a permitted interpreter decodes history from the timer after conditioning on P | interpreter test (later stage) |
| **C** | a standardised subsequent input yields different responses due to the timer | Regime II / probe |
| **D** | an agent cannot reconstruct the timer from its own observation/action history | **separate** receiver-information analysis — **not** implied by A–C |

---

## 10. Sources inspected (line references)

- [java_faithful_substrate.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/java_faithful_substrate.py): `JParams` #L40-L108; `ramp_gate` #L129-L133; `_memory_formation` #L348-L354; `compute_unified` (dM via gate) #L398-L400; (dS via gate) #L461-L462; `State` fields #L506-L520; `apply_unified_field_step` #L528-L590; CSV serialisation #L700-L708.
- [run_n1d_pilot.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/run_n1d_pilot.py): apparatus `W,H,T_TOTAL,DW,IMPULSE` #L52-L56; `P_FIELDS`/`X_FIELDS` #L58-L60; matcher tolerances #L63-L80; `gen_members` families F1–F4 #L95-L113.
- [faithful_marl_env.py](file:///home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/scripts/faithful_marl_env.py): obs definition #L12, #L67; reward #L14-L15, #L145-L151; `obs_mode` #L43.

---

*End of Stage-1 evidence artifact. Additive; no other artifact created, modified, renamed or regenerated.*
