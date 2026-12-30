# Phase 4 Implementation Report

**Implementation version:** `utd-marl-phase4-v1`  
**Status summary:** Infrastructure **Implemented**, **Tested**, and **Headless-validated**.
Experiments A–E were executed; see decision report for final decision (**PARTIAL**).
No live Minecraft validation was performed.

## 1. Implementation-readiness assessment (six items)

1. **Phase 3 design/protocol read and applied.** All six Phase 3 docs under `docs/marl_phase3/`
   were read. The Phase 3 protocol supplied task families, conditions/controls, seed separation,
   control integrity, paired seed-level inference, and threshold logic. Phase 3 contains no
   implementation code (design/audit only); Phase 4 implements the protocol in a new namespace.
2. **Phase 1/2 preservation verified.** Frozen Phase 2 model `cebe20a1…` (packaged copy same),
   provenance `10a3cb5f…`, corpus `f06037b1…`, Phase 1 resource `74fd9164…`, and Stage 5E NPZ
   `0123eaf4…` were re-hashed and match the frozen expected hashes. Parameters hash
   `f8098415…` is recorded in the preserved Phase 2 model/provenance. No frozen artifact was
   modified.
3. **Production substrate path inspected and reused.** `ChunkTensionData` integration
   (`integrateAllSubstrateStates`), epoch publication (`publishEpochSnapshot`), published view
   (`getPublishedSubstrateView`), impulse seam (`addInstantaneousImpulse`) and
   `SubstrateState.integrateCopy`/`FieldDerivative.computeUnified` were inspected. Phase 4 calls
   them directly through a headless harness; no equations/coefficients/order were reimplemented.
4. **Production contribution seam inspected and reused.** `ZombieSubstrateContributionService.applyCounts`
   and `ZombieSubstrateContributionConfig` are called with test-scoped config; impulses flow
   through the production service. Production defaults were not edited.
5. **Production observation contract inspected and compacted.** `MinecraftObservationAdapter.sample`
   (32-D, blocks SELF,N,S,W,E × A,M,D,B,S,resource) is called and compacted to 6 substrate
   features (SELF/W/E activation+memory) plus 4 ordinary features. Phase 2 defects (all-zero
   N/S, resource sentinel, positions, unused fields, saturation/clamping) were addressed by
   omission/normalization design documented in the contracts report.
6. **Headless multi-agent feasibility verified.** Java test-source bridge runs without
   Minecraft, supports independent environments/agents, deterministic replay, JSON-lines
   Python interoperability, real contribution→integration→publication→observation pathway, and
   all task families A–E. This was **Tested** and **Headless-validated**, not live-validated.

### 1.1 Discrepancies between Phase 3 documents and Phase 4 implementation (documented, not silently resolved)

- **Training seed namespace:** Phase 3 suggested `4001..4010`; Phase 4 froze `4101..4110` to
  avoid collision with any future/other Phase 3 run. 10 independent seeds per condition remain.
- **Producer learning:** Phase 3 Experiment B discussed independent A and B agents; Phase 4
  uses deterministic scripted producer roles (A0 in Task D; producer pulsing tasks A–C/E) and
  learned independent receiver/relay/decider policies (B; A1/A2 in D). This is documented in
  all reports; no claim of learned producer behavior is made.
- **Threshold scale:** Phase 3 combat thresholds (+1.5 reward, >10% relative, kill/damage
  non-inferiority) are combat-specific. Phase 4 rewards are bounded `[-1,+1]` per decision;
  pre-registered MIDs are mean reward `+0.20`, success/joint success `+0.10`, retrieval
  accuracy ≥0.75 with ≥0.20 above chance, behavior change ≥0.10.
- **Observation width:** Phase 3 examples referenced 55-D/32-D Phase 2-style observations;
  Phase 4 intentionally uses compact 4 ordinary + 6 substrate features (10 total) to avoid
  redundant/all-zero features; `A_BASELINE` is 4-D.
- **Task C retention timestamps:** Δ is measured in canonical Java integration steps
  (5 ticks each) via real `integrateAllSubstrateStates`; `Δ∈{0,5,10,20,40,80,160}`. Telemetry
  `retention_delta` in a step response labels the decision just taken; the returned `obs` is
  the next checkpoint. Evaluator/analyzer pair pre-action observation with that decision's
  reward/delta.
- **Harness contribution scaling:** production contribution config defaults are unchanged;
  the harness uses test-scoped `perZombie=0.02`, `maxZombies=16`, `maxImpulse=0.32`,
  cooldown 0, 4 counts (0.08 impulse/call); `D_INTERVENTION` uses 8 counts (0.16). This is an
  explicit harness configuration, not a production change.
- **Stochastic evaluation scope:** greedy held-out evaluation covers all 10 seeds × 200
  scenarios; stochastic diagnostic is restricted to the pre-registered primary seed for
  runtime feasibility (documented in protocol/run manifest). Development diagnostic covers
  the primary seed, 64 scenarios, and was never used for selection.
- **Task D `C_WRONG` double manipulation:** implemented as opposite producer site and opposite
  relay site, which reverses A1's relay action relative to hidden bit; observed A2 can still
  decode the physical relay site, so individual A2 success remains high under `C_WRONG`.
  This control nuance is reported explicitly in causal/validation reports, not ignored.
- **Task E geometry confound:** `C_WRONG` contributes at `(2,0)`, which is close to receivers
  at distances 2–3; this control improves those distances and outperforms `B_SHARED` overall.
  Reported as a negative/confounded result; no silent geometry change after data.

## 2. Implemented code and artifacts

- Java test-source harness/contracts/tasks/bridge/inference under
  `src/test/java/com/utdmod/marl/phase4/` (six classes; production Java untouched).
- Additive Gradle tasks `writePhase4Classpath`, `phase4Bridge` in `build.gradle` (no task
  removed/renamed; production defaults unchanged).
- Python training/evaluation/analysis/fixture/test scripts under `simulation_lab/marl_phase4/`
  (`phase4_core.py`, `train_phase4.py`, `eval_phase4.py`, `analyze_phase4.py`,
  `generate_phase4_fixtures.py`, `tests/test_phase4.py`).
- Frozen protocol `configs/phase4_protocol_frozen.json` (SHA-256 `38a1a827…`).
- 240 frozen checkpoints (5 tasks × 4 conditions × 10 seeds, plus second Task D role),
  normalization, training summaries, 550 held-out eval files (500 greedy + 50 stochastic),
  parity fixtures, dev diagnostic, analysis summary, provenance under
  `simulation_lab/marl_phase4/results/` and `fixtures/`.

## 3. Verification summary

| Check | Result | Evidence |
|---|---|---|
| Java Phase 4 causal/control/lifecycle/schema tests | **Tested**: 10 tests, 0 failures | `./gradlew test --tests 'com.utdmod.marl.phase4.Phase4CausalPathwayTest'` exit 0 |
| Targeted Phase 2 + Phase 4 Java tests | **Tested**: 4 suites, 20 tests, 0 failures/errors/skips | `./gradlew test --tests 'com.utdmod.marl.phase2.*' --tests 'com.utdmod.marl.phase4.Phase4CausalPathwayTest'` exit 0 |
| Full Java build | **Tested**: 216 suites, 1741 tests, 0 failures/errors/skips (baseline 215/1731 + 10 Phase 4) | `./gradlew build --offline --console=plain` exit 0 |
| Python Phase 2 + Phase 4 tests | **Tested**: 15 passed | `python3 -m pytest simulation_lab/marl_phase2/tests simulation_lab/marl_phase4/tests -q` exit 0 |
| Java/Python schema & environment parity | **Tested** | parity fixtures regenerated and replayed bit-identical within tolerance; `test_java_python_environment_parity_on_fixture_runs` |
| Export/inference parity (actual frozen checkpoint + Java `infer`) | **Tested** | Python forward matches Java logits/probs/greedy within 1e-10 |
| Deterministic replay / state isolation | **Tested** | Java test + Python bridge test repeat identical obs/rewards; fresh envs do not leak |
| Invalid/blocked action handling | **Tested** | out-of-range maps to effective 0, invalid flag, blocked reason, reward -1; no crash |
| Frozen Phase 1/2 hashes | **Tested** | hashes unchanged; see `results/provenance.json` |
| Live Minecraft | **Not performed / Requires live Minecraft validation** | No client/server launched |

## 4. Boundary / decisions required

- No hard architectural blocker was encountered for headless implementation.
- **Requires decision/separate work for live validation:** mapping these tasks/controls onto
  real Minecraft agents, chunk loading, scheduler timing, persistence across server restart,
  and live mob contribution behavior. The Phase 4 experiments validate the Java production
  substrate path only in headless form.
- Task D `C_WRONG` control and Task E geometry confounds should be redesigned (or pre-registered
  differently) before using them as clean specificity controls in any confirmatory follow-up.
