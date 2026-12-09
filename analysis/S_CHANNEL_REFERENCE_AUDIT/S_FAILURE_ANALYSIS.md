# S_FAILURE_ANALYSIS.md

**Why did S fail to develop during the Minecraft campaign?**
Isolated audit: `analysis/S_CHANNEL_REFERENCE_AUDIT/`. Read-only.

Evidence tiers used throughout (the project's own standard):

- **LIVE OBSERVED** — directly recorded in archived telemetry.
- **TELEMETRY CORROBORATED** — inference from recorded telemetry fields.
- **UNIT-HARNESS** — produced by this audit's offline reference harness on the frozen equations.
- **INFERRED** — reasoned from source + harness, not directly recorded.
- **HYPOTHETICAL** — plausible but unproven.
- **NOT VERIFIED** — could not be established.

---

## 0. Summary verdict

The failure is **predominantly Category 3 (Environmental accessibility failure)**, with a
material **Category 2 (Qualification restriction)** contribution, and a residual
**Category 5 (Evidence insufficiency)** caveat. There is **no evidence of Category 1 or
Category 4** in the Java production path.

> **S is mathematically capable of forming** (UNIT-HARNESS, Test B: S rose 0.5 → 0.623 under
> a sustained qualifying input). The campaign failed to form it because ordinary discrete
> mining never produced the required **simultaneous, continuously-held** condition set.

---

## 1. The decisive observation, restated precisely

Two archived runs contain `substrate_snapshot` data; six contain none; one is a 4-sample idle tail.

| Run | snapshots | activity | max A | max M | max D | max burst | **S range** | **stabilityTimer max** |
|-----|-----------|----------|-------|-------|-------|-----------|-------------|------------------------|
| `2026-12-05T06-06-15` | 497 | light | 0.038 | 0.253 | 0.0115 | 0.0153 | **0.5…0.5** | 0.0 |
| `2026-12-05T15-36-33` | 7361 | **sustained mining** | 0.706 | 0.570 | 0.247 | 0.183 | **0.0…0.5** | 0.0 |
| `2026-12-05T22-23-57` | 4 | idle/recovery | 0.0017 | 0.509 | 0.324 | 0.0003 | **0.039…0.067** | 0.0 |
| other six runs | 0 | — | — | — | — | — | — | — |

**(LIVE OBSERVED)** In the sustained-mining run:
- `stability_timer_seconds == 0` in **every** sample (max over 7361 samples = 0.0) ⇒ the
  stability timer never accumulated at all.
- `structural_resistance` **never rose above neutral 0.5**; it *fell below* 0.5 down to **0.0**
  (`S_exactly_neutral_all = false`).
- S in the idle tail sits at **0.039–0.067**, i.e. below neutral, recovering upward only
  through the slow recenter toward 0.5.

**(TELEMETRY CORROBORATED)** Per-condition coincidence rates over the sustained run:

| Condition | fraction of samples true |
|-----------|--------------------------|
| `A ≥ 0.08` | 21.87 % |
| `M ≥ 0.03` | 74.46 % |
| `D ≥ 0.05` | 17.96 % |
| `burst < 0.04` | 83.60 % |
| **all four simultaneously (`stable`)** | **0.00 %** |

Every necessary condition is individually attainable; the **conjunction is never met**.
This is the direct, recorded reason `stabilityTimer` stayed at 0.

---

## 2. Mechanism of failure (UNIT-HARNESS + INFERRED)

`organizationBuild` is multiplied by `stabilityFormationGate`, which is zero until
`stabilityTimer ≥ 120 s`. `stabilityTimer` resets to 0 whenever `stable` is false.
Therefore S can only rise if the conjunction

```
(0.08 ≤ A ≤ 1.0) ∧ (M ≥ 0.03) ∧ (D ≥ 0.05) ∧ (burstEwma < 0.04)
```

holds **continuously** for 120 s (480 steps). The harness shows this is achievable only
under a smooth, sub-0.04-per-step input held continuously; discrete mining violates it.

Three specific breaks of the conjunction are identified:

1. **A is transient, not continuous.** A spikes when blocks break and decays (rate ≈ 0.015·A
   per step) within seconds. The 120 s continuous window is far longer than any A plateau
   produced by a mining burst. The stability timer resets on every gap.

2. **A ≥ 0.08 and burst < 0.04 are partially antagonistic.** The conditions that push A up
   (dense mining) also push `burstEwma` up; the burst-rate threshold (0.04) sits **below** the
   single stone-break impulse (0.042). Test C (harness) shows an alternating regime
   `[0.05×100, 0.0×100]` never got `stabilityTimer` past **8.5 s** (77 resets).

3. **D lags A.** `D ≥ 0.05` held in only ~18 % of samples while `A ≥ 0.08` held in ~22 %;
   the two windows did not overlap enough to form the conjunction. (This matches the earlier
   project lesson that "activation spikes and mature depth are anti-correlated".)

**(INFERRED)** In addition, because sustained moderate input drives `rateLoss > 0`, the
recorded S *decline toward 0* in the mining run is explained by the burst-rate damage term,
not by lack of build alone. This is corroborated by UNIT-HARNESS Tests D and E (S driven to
exactly 0.0 under sustained input ≥ 0.04/step).

---

## 3. Category classification

### Category 1 — Mathematical / specification defect
**NOT SUPPORTED.** Under valid controlled conditions the documented mechanism reproduces
its documented behaviour (UNIT-HARNESS Test B: S FORMED 0.5 → 0.623; Test A neutral-stable;
Test F exact recenter). No internal inconsistency was found *within the implementation*.
*However*, the **theory narrative is weaker than the implementation**: the source comment and
the `P-SIM` docstring ("grows over sessions after M and D are established") imply ordinary
sustained play should eventually form S. That expectation is not met, but this is a mismatch
between narrative and gate design — recorded in `S_REFERENCE_SPECIFICATION.md` §12 — rather
than a self-contradictory equation. **Owner-level review of the narrative/gate relationship
is warranted but is not a mathematical defect.**

### Category 2 — Qualification restriction
**SUPPORTED (partial).** The implementation adds a **continuous 120 s + 180 s ramp**
requirement on top of `M`, `D` and burst thresholds. The theory narrative mentions none of
this. The burst threshold (0.04) being below the minimum block-break impulse (0.042) makes
the qualifying regime narrow. Per the audit's rules, **no threshold change is recommended**;
this is reported as a restriction to be reviewed by the owner, with the evidence being the
conjunction test (0.00 % coincidence) and Test C.

### Category 3 — Environmental accessibility failure
**SUPPORTED (primary).** S forms under controlled qualifying conditions (Test B) but the
campaign's activity pattern (discrete mining with gaps) does not produce the required
simultaneous, continuously-held conditions (0.00 % conjunction over 7862 recorded samples).

### Category 4 — Implementation defect
**NOT SUPPORTED for Java.** S is updated every step (its value *changes*, dropping below
neutral, in telemetry), the timer logic matches source, and the harness — built from the same
source — reproduces the inert behaviour. No calculation or update-order defect was found.
*(A separate implementation-divergence finding exists in Python — see §5 and the parity
report — but it does not change the conclusion for the live campaign, which ran Java.)*

### Category 5 — Evidence insufficiency
**PARTIAL.** The telemetry **lacks**:
- the true **per-integration-step impulse** (only a 20-tick sampled `external_input`, which is
  0 at most sample points);
- the transient **coherence/disorder** and **stabilityFormationGate** values (only the raw
  timer is serialised);
- and the run **provenance is incomplete** (`git_dirty=true`,
  `class_fingerprint_comparison=COMPARISON_NOT_POSSIBLE`, `provenance_complete=false`).

Consequently the running binary cannot be *proven* bit-identical to the source read here, and
the exact per-step impulse train cannot be replayed. The conclusion therefore rests on the
**recorded timer/state fields** plus the harness, not on a full input replay.

---

## 4. Directly demonstrated vs inferred vs hypothetical vs undetermined

- **Directly demonstrated (LIVE OBSERVED):** `stabilityTimer` = 0 in all samples of the
  relevant runs; S never exceeded 0.5 and reached 0.0; each gate condition individually holds
  but the conjunction holds 0 % of the time.
- **Directly demonstrated (UNIT-HARNESS):** S forms (0.5→0.623) under a sustained qualifying
  input; intermittent input (Test C) never qualifies; sustained input ≥ 0.04 drives S to 0.
- **Inferred:** the conjunction break is driven by (i) A transience and (ii) the A/burst
  antagonism. Consistent with all recorded fields, but the per-step impulse train was not
  recorded, so it is inference, not replay.
- **Hypothetical:** that a *different but still ordinary* mining cadence could, in principle,
  keep A ≥ 0.08 while burst < 0.04 (Test B suggests a smooth ≈0.012/step regime would, but
  such a regime is not obviously producible by discrete gameplay).
- **Cannot be determined from existing evidence:** whether the running JAR's constants are
  bit-identical to the audited source; the exact discrete impulse sequence the player produced.

---

## 5. Note on the Python side (relevant to Categories 4/5)

A Java↔Python divergence was found (Python MARL env: `memoryFormationThreshold=0.02`,
S init 0.0, legacy D/B heads). It is **not** part of the live-campaign failure (live ran
Java) but it *does* affect any MARL conclusion drawn from the Python environment. See
`JAVA_PYTHON_PARITY_REPORT.md`.

---

## 6. Answer to the targeted question

> *"Pay particular attention to the reported observation that the stability timer remained
> zero throughout the supplied telemetry audit."*

**Consistent with the source implementation.** The source resets `stabilityTimer` to 0
whenever `stable` is false, and `stable` requires a four-way conjunction that the telemetry
shows is satisfied 0 % of the time. The zero timer is therefore **expected behaviour under
the observed inputs**, not a bug. **The absence of a positive timer does NOT prove S is
mathematically incapable of formation** — Test B disproves that directly.

---

*End of S_FAILURE_ANALYSIS.md*
