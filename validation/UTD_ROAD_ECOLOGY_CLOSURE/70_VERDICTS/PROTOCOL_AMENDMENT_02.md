# Protocol amendment 02 — regional vs local succession stage, and D5 event semantics

Pre-registered before the E1b/E1c analysis and the final D5 restart. Not a post-hoc rescue of a
failed criterion: it records a measurement-scope distinction discovered while executing the
pre-registered plan.

## 1. Which succession state is observable

The `/utdserver ecology` region line prints the **regional** succession state. Its input is the
increment of the six history counters between two region steps (every 4 ticks), normalised by
`DisturbanceInterpreter.REFERENCE = 6.0` and capped at `MAX_PER_STEP = 2.0`:

* mining = 0.12 / 6 = 0.02 energy per block;
* recovery = 0.25 × support × regeneration = 0.175 degradation progress removed per idle step;
* one stage band requires degradation progress ≥ 1.0.

A genuine survival player breaking ~1 block/s therefore cannot lift the regional index to 1.0
inside one step; the regional line reads HEALTHY after recovery regardless of how much work was
done. This is a rate-scope property of the model, not a registration defect.

The **local** per-chunk units (`LocalEcologyState`) receive disturbance at block-break time
(0.02 per mined block, capped at 2.0) and are the states that select treatments. They are
persisted in `world/data/utd_region_state.dat` and can be sampled from the save while the game
runs. E1 drove all four local units to `FRACTURED` (degradation 4.0), and those units are the
source of the observed gravel / dead-bush / cobblestone treatments.

Consequence for the verdict: the gameplay claim is **local succession activation and its
observable effects**, supported by persisted local state and world diff. A live *regional*
stage excursion is recorded as NOT EXERCISED with the quantified reason above. No coefficient was
changed to make the regional line move.

## 2. D5 lifecycle events

`[REGION_CREATED]` means "a new ecological identity appeared". An identity present in the durable
store when the server was hydrated is a continuation, whichever path materialises it (dormant
restoration or ordinary threshold discovery). Announcing it as CREATED is spurious and was
observed in run 6 (pre-fix). The repaired rule suppresses CREATED for hydrated identities and is
covered by `RegionRestorationTest`. A genuinely new identity (never persisted) still emits
CREATED.

## 3. Local-unit sampling method

`tools/probe_local_stage.py` performs genuine gameplay disturbance and, every few seconds, issues
`save-all flush` and reads the persisted local units. The save is observational evidence of
runtime state; it is not a diagnostic override and does not alter production behaviour. Samples
in `logs/E1c2_local_stage.json` were taken while Baritone was really mining
(`history mined 128 → 140`, `trees 0 → 2`).
