# Stage 3 Preflight — Design Clarifications

**Status:** `DESIGN PROPOSAL` clarifications for the separately authorized Stage 3
preflight. **Not executed.** No Protocol A A1–A8 or Protocol B B1–B8 configuration,
no Stage 3 trajectory, and no policy training were run.

**Evidence labels used in this document:** `VERIFIED FROM SOURCE`,
`INDEPENDENT REPRODUCTION`, `DESIGN PROPOSAL`, `NOT TESTED`, `BLOCKED`.

This document records the three design clarifications required before Stage 3
execution clearance, plus implementation details resolved without amending any
frozen Stage 2 document or result. Frozen protocol documents and manifests were
not edited.

---

## 1. Protocol A `HARVEST_IN_PLACE` is a harvest-only upper benchmark, not a movement-matched control

**Question:** `HARVEST_IN_PLACE` places the receiver at the target at release and
has it `HARVEST` every step, so it is not movement-matched to `VACATED_TRACE`.
Should an additional movement-matched no-trace control be added, and are any
contrasts or protocol amendments required?

**Facts (`VERIFIED FROM SOURCE`):**

- The frozen Protocol A manifest and `SINGLE_CELL_ATTRIBUTION_PROTOCOL.md` define
  `HARVEST_IN_PLACE` as the harvest-only baseline (i), with the receiver placed at
  the target at release and `HARVEST` every step, sender impulses suppressed via
  the existing production `_suppress=(0,)` mechanism.
- The same frozen protocol already includes `SENDER_SUPPRESSED`: the sender executes
  the same `DwellThenLeave` movement and resource-depletion history, with substrate
  impulses suppressed, and the receiver follows the same scripted route and `REST`
  behavior as `VACATED_TRACE`. This is the movement-matched, no-trace control.
- The three registered primary contrasts are:
  `VACATED_TRACE − HARVEST_IN_PLACE` (harvest-only upper benchmark),
  `VACATED_TRACE − SELF_BUILD` (receiver self-conditioning control), and
  `VACATED_TRACE − SENDER_SUPPRESSED` (matched sender-movement, no-trace control).
- `PRIVILEGED_TARGET_ORACLE` is a diagnostic upper bound only; `NO_RECOVERY_CONTROL`
  is an accounting-only counterfactual; `LOCAL_M_GRADIENT_READER` is a deployable
  diagnostic, not a replacement for a primary arm; `SCRAMBLED_TRACE` is an
  interface-level spatial-correspondence diagnostic.

**Decision (`DESIGN PROPOSAL`):**

- Keep `HARVEST_IN_PLACE` as the harvest-only upper benchmark. Do **not** convert it
  into a movement-matched control and do **not** add a new primary arm: the frozen
  design already contains the movement-matched no-trace control
  (`SENDER_SUPPRESSED`).
- No contrast or protocol amendment is required. The runner implements all eight
  frozen arms and computes the three registered primary contrasts with the frozen
  margin `M_c = 0.10 × R_rec^HARVEST_IN_PLACE(c)`.
- A disclosed caveat (`INDEPENDENT REPRODUCTION` / `VERIFIED FROM SOURCE`):
  suppressing sender impulses removes activation/depth inhibition of production
  resource regeneration at the target, so post-step resource at the target can differ
  slightly between `VACATED_TRACE` and `SENDER_SUPPRESSED`, while pre-step resource,
  harvest yield, and direct depletion are identical. This is inherent to the frozen
  production `_suppress` mechanism and is reported as a potential confound in
  `results/harness_fidelity_report.json`; it is not a blocking fidelity defect and
  does not justify changing the frozen protocol.

**Label:** `DESIGN PROPOSAL` (no amendment); mechanics `VERIFIED FROM SOURCE`.

---

## 2. Scalar preflight scope, persistence mismatch, and frozen parameters

**Question:** The preflight must separate scalar implementation, spatial-profile,
temporal-persistence, and observation-wrapper validation from actual
receiver/learned-policy comparisons (prohibited in preflight). After sender-only
persistence validation, do the frozen scalar parameters remain acceptable without
tuning against receiver outcomes?

**What was validated in preflight (`INDEPENDENT REPRODUCTION`):**

- Implementation: `preflight/scalar_field.py` implements the frozen update
  `P_next = decay · ((1 − 4d) P + d (P_N + P_S + P_E + P_W))` with zero-padded
  four-neighbour boundary and unconditional `HARVEST`-only deposition at `delta`.
  Frozen parameters were not refitted:
  `delta = 0.004497752612825716`, `d = 0.0006723946508132617`, `decay = 0.9998`.
- Spatial profile at first recovery-eligible step `t_ready = 485`: RMSE `0.004939`,
  R² `0.997574`, max absolute residual `0.019690` over radius 6, preserving the
  near-field radial ordering. This matches the frozen sender-only calibration.
- Temporal persistence over the registered 800-step horizon after sender departure:
  both UTD `M` and scalar `P` remain above `0.1` for all 800 steps. UTD `M` is
  `0.51515` at horizon end; scalar `P` is `0.22864`. UTD is recovery-eligible
  (`A < 0.01` and `M > 0.1`) for 716 of the 800 horizon steps.
- Observation wrapper: five-cell local geometry (`self, N, S, W, E`), boundary zeros,
  same resource and position information, no target/sender/global access, and all
  registered scalar arms (`RAW`, `LOG`, `BLIND`, `SCRAMBLED`). The scalar observation
  has 12 dimensions (five `(P, resource)` blocks plus position), compared with the
  32-dimensional UTD observation (five 6-entry `(A,M,D,B,S,resource)` blocks plus
  position). No receiver actions, receiver rewards, or receiver performance data were
  read or produced.

**Disclosed substantial temporal-shape mismatch (`INDEPENDENT REPRODUCTION`):**

| Window | RMSE | R² | Max abs residual | UTD `M` end | Scalar `P` end |
|---|---:|---:|---:|---:|---:|
| Wait window 0–300 steps after departure | 0.1270 | −4.633 | 0.2118 | 0.7597 | 0.5479 |
| Post-ready to horizon end | 0.2422 | −3.849 | 0.2915 | 0.5152 | 0.2286 |
| Full 800-step horizon after departure | 0.2306 | −2.417 | 0.2915 | 0.5183 | 0.2313 |

The scalar field rises above `0.1` earlier (step 23 versus step 96 for UTD `M`),
peaks earlier and higher at the target, and decays faster after `t_ready`. It is
therefore matched on the frozen calibration criteria (spatial fit at `t_ready` and
persistence above threshold through the 800-step horizon) but **not** matched on the
full temporal shape. The scalar tail beyond radius 3 is also broader than UTD `M`,
as already disclosed in the frozen specification.

**Decision (`DESIGN PROPOSAL`):**

- Retain the frozen scalar parameters unchanged. Do **not** refit them against
  receiver outcomes and do **not** silently retune them to the UTD temporal curve.
  The frozen stopping rule in `SCALAR_STIGMERGY_BASELINE_SPEC.md` is satisfied
  (optimizer convergence, R² ≥ 0.95, RMSE ≤ 0.02, radial ordering preserved), and
  the persistence requirement (both channels persistent through the 800-step horizon)
  is satisfied.
- Record the temporal-shape and far-tail mismatches as explicit, pre-registered
  limitations of the matched scalar baseline. Any future change to the scalar model
  (for example an additional decay or observation cutoff) requires a versioned
  amendment and sender-only recalibration **before** any receiver comparison; it must
  not be tuned after seeing UTD receiver results.
- Preflight validation is complete for the scalar channel's implementation, spatial
  profile, temporal persistence, and observation wrapper. Actual UTD-versus-scalar
  receiver, discovery, or learned-policy comparisons remain `NOT TESTED` and are
  outside Stage 3 preflight and outside Stage 3 Protocol A/B execution.

**Label:** implementation/spatial/temporal/wrapper validation
`INDEPENDENT REPRODUCTION`; scalar parameter retention and reporting rule
`DESIGN PROPOSAL`; receiver/learned-policy comparisons `NOT TESTED`.

---

## 3. Scope of statistical inference and unit of analysis

**Question:** What can the registered exact tests infer, and how must N be counted
across frozen configurations, independently sampled configurations, random seeds,
and substrate-parameter regimes?

**Clarified distinctions (`DESIGN PROPOSAL`, consistent with
`GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md`):**

1. **Exact inference over the frozen eight configurations.**
   Protocol A units are the eight frozen configurations `A1..A8`; Protocol B units
   are the eight frozen matched configuration/seed pairs `B1..B8`. The exact paired
   sign-flip permutation test enumerates all `2^8 = 256` sign assignments, with
   minimum one-sided `p = 1/256 ≈ 0.00390625` at `α = 0.05`. This is exact
   randomization inference over the registered finite set of eight units. It does
   **not** by itself establish generalization to a population of configurations, and
   the eight units must never be expanded by counting timesteps, cells, repeated
   measurements, or episodes.
2. **Generalization to independently sampled configurations.**
   Claims about new, independently sampled configurations require new
   configurations sampled/registered before observation and evaluated as independent
   units. Reusing the same eight frozen configurations under more timesteps or
   repeated runs does not create new configuration units.
3. **Generalization across random seeds.**
   Seed replication requires independent training or environment seeds treated as
   independent units. Protocol B config/seed pairs are the matched unit; Gate C's
   unit is the independent training seed, with episodes/rollouts averaged within a
   seed and never counted as additional seeds. Gate C requires at least four
   successful independent training seeds, and the registered multiplicity rule
   (fixed-sequence ordered primaries at `α = 0.05`, or at least eight seeds when more
   than three ordered primaries are used) must be honored.
4. **Substrate-parameter regimes.**
   Results apply only to the frozen production substrate parameters and registered
   resource conditions. Generalization across substrate-parameter regimes requires a
   separately registered parameter-regime study; parameter sweeps are not implicit
   in the eight configurations and cannot be inferred from them.

**No alteration of registered tests or thresholds:** Protocol A uses the frozen
7-of-8 configuration criterion, fixed-sequence ordered primary tests at `α = 0.05`,
exact paired sign-flip tests, and the 10% margin
`M_c = 0.10 × R_rec^HARVEST_IN_PLACE(c)`. Protocol B uses the exact paired sign-flip
test at `α = 0.05`, a 10% practical margin with explicit zero-denominator handling,
and invalid/failed runs counted as failures and reported. Gate B and Gate C
implementations keep independent configuration/seed discovery units and training-seed
units respectively, report absolute rates with uncertainty and ratios, and exclude
the privileged oracle from deployable evidence. No thresholds, tests, or
multiplicity rules were changed in preflight.

**Label:** `DESIGN PROPOSAL`.

---

## 4. Additional implementation details resolved during preflight

These details do not amend the frozen protocol; they make the existing frozen
specification executable identically across arms.

- **Protocol B park location (`DESIGN PROPOSAL` / `VERIFIED FROM SOURCE`):**
  `TURNOVER_HANDOVER_STATE_SPEC.md` gives a default park `(31, 31)`, while the
  Protocol B manifest registers a per-configuration park at Manhattan distance 12
  from the target. The runner uses the registered per-configuration manifest park
  identically in both `INHERITANCE` and `RESET` arms and records it in the handover
  state. The frozen default is preserved in the frozen spec; the manifest value is
  the registered configuration parameter.
- **Protocol B active slot (`DESIGN PROPOSAL`):** the active agent slot alternates
  as `g mod 2` across the four generations so the expired agent parks and the new
  generation spawns. The same schedule is used in both arms; only substrate
  persistence/reset differs.
- **Protocol B resource treatment (`DESIGN PROPOSAL`):** the runner API accepts only
  a shared `"preserve"` or `"reset"` treatment applied to both arms. There is no
  one-arm-only resource reset path. Primary comparison preserves resource in both
  arms; the alternative sensitivity resets resource in both arms.
- **Protocol B handover fields (`VERIFIED FROM SOURCE`):** handover delegates to the
  existing frozen `scripts/turnover_handover.py`, snapshots all 13 substrate fields,
  resets step counter and `last_records` identically, and differs between arms only
  in the 13-field substrate state.
- **Protocol A resource condition (`DESIGN PROPOSAL`):** `standard` sets all cells
  to the production initial resource; `target_zero` sets only the target to zero.
  Both are applied identically across all arms within a configuration.
- **Observation wrapper arms (`DESIGN PROPOSAL`):** UTD arms include `RAW`, `LOG`,
  `BLIND`, `M_ONLY`, `B_ONLY`, `A_ONLY`, `D_ONLY`, and `SCRAMBLED` (fixed
  permutation of the observed `M` channel only). Scalar arms include `RAW`, `LOG`,
  `BLIND`, and `SCRAMBLED`. Wrappers copy their input and never mutate production
  observations.
- **Evidence labeling (`DESIGN PROPOSAL`):** every preflight artifact records its
  evidence label and explicitly states that synthetic/mocked unit tests and short
  production fidelity checks are not experimental results. No Stage 3 outcome is
  reported anywhere in preflight.

**Label:** as indicated per item; overall `DESIGN PROPOSAL`.
