# PHASE N1-D — D2 Feasibility Refinement: Pre-Registration

> **STATUS: PRE-REGISTRATION (frozen before data generation).** Authorized by the owner on 2026-12-09
> ("Approve & launch now"). This document fixes the design of the **D2 feasibility refinement** — an
> **experiment** (it generates trajectories and runs matching) — **before** any new trajectory is
> generated. It does **not** authorize the confirmatory D2, a Stage-2 freeze, N2/N3, receivers, PPO or
> MARL. It does **not** modify the substrate, the matcher, the thresholds, or any existing artifact.

**Workstream:** `simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/`
**Governing review:** `PHASE_N1D_D2_DESIGN_FEASIBILITY_REVIEW.md`
**Harness:** `scripts/run_n1d_d2_feasibility.py` (imports `run_n1d_pilot` — the frozen generator,
integrator, P-only matcher and thresholds — verbatim).

---

## 1. Purpose — the four feasibility questions

- **F-1** Can **independent** history schedules generate **valid matched pairs**?
- **F-2** Can **accumulator (`X`) differences survive after present-state (`P`) convergence**?
- **F-3** Can the surviving differences be **distinguished from residual activation** (pre-registered control)?
- **F-4** Is there **sufficient independent-condition yield** to justify confirmatory D2?

This is a **feasibility** stage. It does **not** train/evaluate the D2 interpreter, does **not** compute
the confirmatory endpoint $\Delta_{\mathrm{D2}}$, and reaches **no** scientific verdict on the central
hypothesis $I(X;\text{history}\mid P)>0$.

## 2. Frozen apparatus (unchanged)

`java_faithful_substrate.py` (unmodified) via `run_n1d_pilot`: `T=400`, `16×16`, `DW=25`,
`impulse=0.037`, interior mask 14×14, `P = {activation, memory, fieldDepth, baseline,
structuralResistance, transport}`, `X = {memoryTimerSeconds, stabilityTimerSeconds, burstEwma,
activationExposure, flowExposure, extentE}`.

## 3. The independence design (the core fix)

Prior pools were **spatial replicas of one schedule** → ≈2 independent units, not 24. Here each
**independent condition** is a **distinct history schedule** defined by two pre-registered parameters,
applied at a **single canonical source** (`(8,8)`) so that **location no longer multiplies the sample**:

- **Recency split** `h_frac ∈ {0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8}` — member A intakes over `[0, h)`,
  member B over `[D−h, D)`, where `h = max(1, round(h_frac·D))` and `D = T − L`.
- **Amplitude** `a ∈ {0.75, 1.0, 1.25}` — impulse per active step = `a · 0.037`.

Members of a pair share the **same source**, the **same total input** (`h · a · 0.037`), and differ
**only** in timing (early vs late). `(h_frac, a)` is the experimental unit; the common tail `[D, T)` is a
**pure rest** for both members.

**Anchor:** `h_frac = 0.5, a = 1.0` reproduces the pilot's F1 schedule exactly (`h = D//2`, impulse `0.037`).

## 4. Tail grid (F-2 search)

`L ∈ {280, 290, 300, 310, 320, 330, 340, 350}` — refined around the F1 window (`L=300` valid / `L=350`
retention-lost) to test whether a region exists where `P` converges **and** non-degenerate `X`
differences survive across **multiple independent schedules**.

## 5. Matching (P-only, frozen — no loosening)

`run_n1d_pilot.p_only_match` + `provisional_pass`, **unchanged**, with the **pilot-frozen** per-field
scale `s_f` (`n1d_pilot.json:pilot_scales_sf`). The matcher reads `P` only; the blindness guard
(`P.test_matcher_blindness`) is re-run. Boundary/other reject reasons are recorded.

## 6. Retention criterion (frozen, descriptive)

`X` field retained iff `mag > 1e-6` **and** `rel > 0.20` (`run_n1d_pilot` constants).

## 7. Pre-registered residual-activation control (F-3) — sensitivity only

Fixed **now**, before data generation; **never** a post-hoc regression of `AE` on `activation`:

- **D-A "vanish-under-convergence":** report, per `L`, the median normalized `activation` residual
  (`cell_norm`) and the median/retained-fraction of `activationExposure`. A **history** signal must
  **not** vanish as the `activation` residual → 0. If `AE` retention collapses exactly as `cell_norm` → 0,
  the surviving difference is **consistent with residual present-state**, not history.
- **D-B "tighter-activation subset":** the sub-pool with `activation cell_norm ≤ 0.05` (half of
  `τ_cell`); report its `AE` retention fraction separately. This is a **pre-registered tighter matching
  subset**, not a lowered threshold on the primary rule.
- Recorded for the eventual results report: **a positive $\Delta_{\mathrm{D2}}$ supports
  $H$ only within the tested conditions; a zero $\Delta_{\mathrm{D2}}$ does not prove conditional MI is zero.**

The control is a **diagnostic**; the approved primary endpoint
$\Delta_{\mathrm{D2}}=\mathrm{acc}(P\cup X)-\mathrm{acc}(P)$ is **unchanged** and is **not** computed here.

## 8. Deliverables

- `scripts/n1d_d2_feasibility.json` / `.log` / `_pairs.npz`
- `PHASE_N1D_D2_FEASIBILITY_RESULTS.md` addressing F-1…F-4 with an explicit classification.

## 9. Scale, runtime, integrity

- **Scale:** `7 × 3 × 8 = 168` pairs (each = two 400-step trajectories).
- **Runtime (projected from measured ≈52 CPU-s/pair):** ≈ 2200 s ≈ **37 min** on all **4 cores**.
- **Determinism:** no RNG; a pair is identified by `(L, h_frac, a)`; one in-process re-run digest check.
- **Integrity:** substrate + pilot-artifact SHA-256 recorded; **no** existing artifact overwritten.
- **Resource guard:** keep ≤ 4 workers (≈60 MB/worker); machine has ~1.4 GiB free.

## 10. Explicit non-authorization

The **confirmatory D2** remains **NOT AUTHORIZED**; a **Stage-2 specification freeze** requires a
**positive** feasibility result on F-1…F-4 **and** separate explicit authorization. No N2/N3, receiver,
PPO or MARL work is authorized.

*End of pre-registration.*
