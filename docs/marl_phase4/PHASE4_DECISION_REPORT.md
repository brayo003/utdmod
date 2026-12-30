# Phase 4 Decision Report

**Implementation version:** `utd-marl-phase4-v1`  
**Final status decision:** **`PARTIAL`**

**Decision:** Phase 4 headless multi-agent UTD substrate infrastructure is **Implemented**,
**Tested**, and **Headless-validated**. Headless experiments provide **Empirically supported
(headless)** causal evidence for Tasks A, B, C (persistence), and D (joint/collective relay)
against their primary controls, with important ceiling and control caveats. Task E is **Not
established** due to a wrong-site geometry confound and chance-level accessibility at d2–d3.
No live Minecraft validation was performed. The result is **not** `READY_FOR_CONTROLLED_LIVE_TESTING`
and **not** `BLOCKED`; it is **`PARTIAL`**.

## 1. Evidence classification summary

| Claim | Classification | Basis / qualification |
|---|---|---|
| Java-authoritative production substrate path reused (integration/publication/contribution seam/observation adapter); no Python UTD, synthetic exposure substitute, direct messaging, or shared private memory | **Implemented, Tested, Headless-validated** | Real production classes called from Phase 4 test harness; causal-pathway tests and parity fixtures |
| Versioned observation/action/model contracts; leak-free features; training-only normalization; feature audit | **Implemented, Tested** | Schema validation tests; 4/10-D observations; no hidden/GT/future fields; structural zeros audited |
| Phase 1/2/3 frozen artifacts, hashes, production UTD semantics/defaults preserved | **Tested** | Re-hashed and unchanged; Phase 4 changes confined to test sources, additive Gradle tasks, new tooling/docs/artifacts |
| Reproducible new policy training: 10 independent seeds/condition, disjoint train/dev/held-out, frozen before held-out, no held-out selection | **Implemented, Tested** | 240 checkpoints verified by SHA-256; fixed budget; protocol frozen (`38a1a827…`); dev not used for selection |
| Real contribution → persistent state → independent receiver observation → decision → outcome | **Tested, Headless-validated** | Java tests plus held-out telemetry/probes; behavior change and retrieval measured |
| Task A causal use of substrate spatial resource information | **Empirically supported (headless)** | +0.978 reward vs A_BASELINE/ablation, CI lower >0; controls null/negative; probe 1.000; ceiling caveat |
| Task B causal use of local hazard substrate information | **Empirically supported (headless)** | +0.968 reward vs baseline, controls null/negative; corrected task-latent probe 1.000; ceiling caveat |
| Task C persistence of retrievable information through Δ=160 without producer activity | **Empirically supported (headless)** | Reward +1.010 vs baseline, flat at all Δ; probe 1.000 at all Δ; controls null |
| Task C retention-dependent decay of performance | **Not established** | `B_SHARED` success 1.000 at every Δ; ceiling/horizon prevents observing decay |
| Task D independent relay/decider joint and collective benefit | **Empirically supported (headless)** | Collective +2.229, joint +0.600 vs baseline/ablation; controls including cleared/delayed/irrelevant/shuffled/wrong lower; probes 1.000; C_WRONG double-flip caveat |
| Task D intervention superiority | **Not established** | `D_INTERVENTION` not superior to `B_SHARED` (collective CI includes 0); ceiling |
| Task E overall spatial-separation hypothesis / distance-dependent utility | **Not established** | d2/d3 at chance; overall balanced probe 0.734; `C_WRONG` sham-site control outperforms `B_SHARED` |
| Task E accessible near-distance (d0–d1) substrate use | **Empirically supported (headless, narrow)** | d0/d1 success 1.00; probe 1.000; vs null controls positive; geometry confound limits overall claim |
| Recovery/decay behavior in Task C as a function of Δ | **Not established** | No performance decline through Δ160; memory remains discriminable |
| Control specificity for Task D/E `C_WRONG` | **Not established** | D: double manipulation; E: sham `(2,0)` adjacent to d2/d3 receivers and superior |
| Live Minecraft world/mob behavior, transfer, restart persistence, live safety | **Requires live Minecraft validation** | No Minecraft launch/live testing; headless synthetic tasks only |
| Need to change production UTD semantics/defaults | **Not needed for headless scope / Blocked for any unauthorized change** | No production-semantics modification made; any such change requires separate decision/authorization |

## 2. Answers to the 12 decision questions

1. **Was the Java production substrate path used authoritatively, without synthetic exposure
   substitution, direct messaging, shared private memory, or a parallel Python UTD?**
   **Yes (tested, headless-validated).** Producer effects flow through
   `ZombieSubstrateContributionService.applyCounts` → `ChunkTensionData.addInstantaneousImpulse`
   → production `integrateAllSubstrateStates`/publication → production
   `MinecraftObservationAdapter.sample`; Python only trains/selects/analyzes. No parallel UTD
   evolution or message channel exists. Documented deviation: producer roles are scripted
   deterministic policies, while receiver/relay/decider roles are learned independently.

2. **Are observation/action contracts versioned, validated, leak-free, audited for
   redundancy/normalization, and documented per feature?**
   **Yes (implemented, tested).** `utd-phase4-agent-obs-v1` (4 ordinary + 6 compact substrate
   = 10; `A_BASELINE` ordinary-only 4-D) and `utd-phase4-action-v1` (3 actions/task phase)
   are enforced by Java/Python validation tests. Hidden labels, source site, event presence,
   future events, producer internals, and eval-only variables are excluded from policy input.
   Normalization is frozen training-only (offset 0, no clamp); feature audit reports all
   min/max/nonzero including documented structural zeros.

3. **Were Phase 1/2, Phase 3, Stage 5E, and production UTD equations/coefficients/integration
   order/substrate semantics preserved unchanged?**
   **Yes (tested).** Frozen hashes re-verified: Phase 2 model `cebe20a1…` (packaged same),
   parameters `f8098415…`, provenance `10a3cb5f…`, corpus `f06037b1…`, Phase 1 resource
   `74fd9164…`, Stage 5E NPZ `0123eaf4…`. Only Phase 4 test-source files, additive Gradle
   tasks, and new Phase 4 Python/docs/artifacts were created; production defaults untouched.

4. **Was training new, separate, reproducible, seed-controlled (≥10 seeds), with disjoint
   train/dev/held-out cohorts, frozen checkpoints, no held-out selection, and reported
   stochastic and greedy performance?**
   **Yes (implemented, tested, headless-validated).** 240 new checkpoints across 10 seeds
   (`4101..4110`) × 4 training conditions × tasks (Task D A1/A2 separate), frozen manifest
   SHA-256 `dfc535c6…`, verified before evaluation. Train base 700000, dev 800000
   (diagnostic only), held-out 900000+task offsets (200 scenarios/task). Fixed budgets, final
   checkpoint, pre-registered primary seed 4101, no held-out selection. Greedy primary
   covers all 10 seeds; stochastic diagnostic restricted to primary seed 4101 and reported;
   dev diagnostic unused for selection.

5. **Were conditions and controls matched (population, capabilities, budget, dimensions, seed,
   difficulty, reward, duration) with verified ablation/intervention integrity?**
   **Yes for implemented controls (tested).** Scenario seeds, action spaces, reward rules,
   step budgets, and observation distribution are matched across compared conditions; only
   contribution/observation manipulation differs. Java tests assert disabled seam zero
   impulse, cleared observation zero with impulse present, constant irrelevant slice,
   delayed 0 before/>0 after, wrong-site reversal, intervention >1.5× impulse. **Caveat:**
   Task E `C_WRONG` geometry and Task D `C_WRONG` double manipulation are confounded; Task D
   `D_INTERVENTION` is not superior to `B_SHARED`.

6. **Did Agent A activity causally produce persistent substrate state that an independent
   Agent B observed without private state leakage?**
   **Yes (tested, headless-validated).** Production-path tests show hidden-bit-dependent
   source contribution changes production-integrated published substrate observed at an
   independent receiver chunk while ordinary observations stay identical; contribution
   impulse/calls/published epochs are positive. Substrate-only probes retrieve task latents
   at 1.000 in A/B/C/D and Task E d0–d1.

7. **Did independent receivers retrieve task-relevant information and change behavior
   consequentially in Task A?**
   **Yes, empirically supported (headless).** `B_SHARED` reward +1.000 vs `A_BASELINE`/
   `C_ABLATION` +0.022; paired reward diff `+0.978` CI `[+0.897,+1.059]`, success `+0.489`
   CI `[+0.448,+0.530]`; cleared/delayed/ablation negative, shuffled/wrong always opposite,
   irrelevant near chance; probe 1.000; action change 0.445–1.000. Ceiling limits magnitude.

8. **Did Task B (hazard) and Task C (temporal persistence/decay) establish causal benefit?**
   **Task B yes for hazard information; Task C yes for persistence through Δ=160, no for
   decay of consequential performance.** Task B reward diff `+0.968` CI `[+0.913,+1.023]`
   (success `+0.484`), controls null/negative, corrected task-latent probe 1.000. Task C
   reward diff `+1.010` CI `[+0.967,+1.054]` (success `+0.505`), flat success 1.000 and probe
   1.000 at all Δ; controls null; activation decays and memory evolves across real ticks, but
   no performance decline occurs before the horizon ends (ceiling/horizon limitation).

9. **Did Task D establish multi-agent repeated-interaction benefit for individual and
   collective outcomes, without inferring collective benefit from one agent's reward?**
   **Yes, empirically supported (headless) for the scripted-A0 → learned-A1 → learned-A2
   relay chain.** Collective reward 2.422 vs baseline 0.193 / ablation 0.157; paired
   collective `+2.229` CI `[+2.039,+2.418]`, joint success `+0.600` CI `[+0.447,+0.753]`;
   A1/A2 individual successes 0.954/1.000 and probes 1.000 in both phases; cleared/delayed/
   irrelevant/shuffled/wrong controls lower. `D_INTERVENTION` not superior (CI includes 0).
   Seed 4105 A1 outlier kept. `C_WRONG` is a double-manipulation control (A1 0.000, A2 0.900,
   joint 0.000), limiting clean location-specificity interpretation.

10. **Did Task E establish spatial-separation behavior/retrieval and were negative/confounded
    results handled honestly?**
    **No — overall Task E is not established.** `B_SHARED` beats baseline/ablation/cleared/
    delayed/irrelevant/shuffled and succeeds at d0–d1 (success 1.00, probe 1.00), but d2–d3
    are at chance (success 0.60/0.52; probe balanced 0.500) and overall balanced probe
    accuracy 0.734 is below threshold. Critically, `C_WRONG` sham site `(2,0)` outperforms
    `B_SHARED` (`−0.221` reward CI `[−0.332,−0.110]`, success `−0.111`) because it is near
    d1–d3 receivers. This is reported as a geometry confound and negative control result, not
    concealed. Only the narrow near-distance accessibility claim is supported.

11. **Were validation tests, parity, determinism, lifecycle isolation, invalid-action
    handling, reproducibility, and hash checks completed, and what remains unvalidated?**
    **Yes for headless scope.** Python Phase 2+4: 15 passed (Phase 4 8); Java Phase 4: 10
    tests; targeted Phase 2+4: 4 suites/20 tests; full offline build: 216 suites/1741 tests,
    0 failures/errors/skips; parity fixtures replay bit-identical within tolerance, Java
    inference matches NumPy within 1e-10 including an actual frozen checkpoint; deterministic
    replay/isolation/invalid-action/blocked/error tests pass; frozen hashes unchanged.
    **Unvalidated:** live Minecraft scheduling/chunk/entity behavior, server-restart NBT
    persistence, real mob contribution behavior, transfer, and any live safety/readiness
    claim — **Requires live Minecraft validation**. Headless synthetic task external validity
    is **Not established**.

12. **What is the final decision, and what is required before controlled live testing?**
    **Final decision: `PARTIAL`.** The infrastructure is implemented/tested/headless-validated
    and A/B/C(persistence)/D show headless causal support with caveats, but Task E fails
    (geometry/control and d2–d3 accessibility), control specificity has documented confounds
    (D/E `C_WRONG`), A/B/C/D hit ceiling saturation, stochastic evidence is primary-seed only,
    and there is no live Minecraft validation. **Not `READY_FOR_CONTROLLED_LIVE_TESTING`**;
    **not `BLOCKED`** because no production-semantics blocker prevented headless work.
    Before any controlled live testing, required work/decisions are:
    1. Redesign Task E geometry/controls (matched sham-site distance, probe/decision
       accessibility at d2–d3) and Task D `C_WRONG` to separate producer vs relay manipulation.
    2. Reduce ceiling effects (harder/noisier/longer-horizon tasks, graded signal strengths)
       to test dose-response and Task C decay of consequential performance.
    3. Extend stochastic evaluation beyond the primary seed or pre-register a feasible
       stochastic inference plan; keep greedy primary.
    4. Add a learned independent Agent A producer if the scientific claim requires fully
       learned multi-agent communication rather than scripted production.
    5. Design a separate authorized live-integration protocol (real chunk/entity/scheduler
       timing, NBT persistence across restart, live mob contribution path, safety/fail-closed
       criteria) and validate live behavior before any live claim.
    6. Explicitly decide whether any production-semantics or default-config change is desired;
       none is currently authorized or required for headless scope.

## 3. What Phase 4 does and does not justify

- **Justifies:** continuing headless development and redesign of the specific weak controls
  (Task D/E `C_WRONG`, Task E geometry, ceiling reduction), and using this headless harness
  as the validated substrate-path testbed for those follow-ups.
- **Does not justify:** declaring UTD collective benefit in live Minecraft, declaring Task E
  spatial separation established, declaring decay of utility, claiming learned producer
  behavior, or proceeding to controlled live testing as if the headless evidence were clean
  and confirmatory.
- **Boundary:** no production UTD equations/coefficients/integration order/substrate
  semantics or Phase 1/2/3 frozen artifacts were changed; any change beyond Phase 4
  test/additive scope requires explicit decision and separate authorization.
