# Substrate and observation

**Evidence level:** Fabric-server-tested and causally validated — 80 trials.

---

## Verified pathway

**Fresh-world isolation.** Each of the 80 trials used a unique disposable world (`level-name`
rotated per trial). The earlier smoke that exposed same-world substrate contamination is excluded
from the cohort; all cohort trials started from zero substrate state.

**A0 contribution to substrate.** `TaskDSubstrateContributionService` called
`ChunkTensionData.addInstantaneousImpulse` at the designated source chunk for all five producer
pulses. `TaskDServerCoordinator` then called `ChunkTensionData.integrateAllSubstrateStates` on
all candidate chunks, advancing the published epoch.

**A1 observation epoch.** `TaskDObservationAdapter.sample` read the authoritative published
substrate state after A0's final integration. All 80 trials recorded A1 at published epoch 7.
The 10-feature observation included activation, memory, transport, field_depth, readiness,
structural_resistance, convergence, baseline, activation_exposure, and flow_exposure from the
source-site chunk.

**A2 observation epoch.** After A1's relay contribution was integrated, A2 independently sampled
a new 10-feature observation. All 80 standard-condition trials recorded A2 at published epoch 13.
In C_RELAY_DELAYED trials, A2 was recorded at epoch 9 — strictly before any relay contribution
was integrated — confirming correct timing separation for that condition.

**Epoch ordering.** The epoch-ordering invariant (A2 epoch > A1 epoch in non-delayed conditions)
held in all 70 standard trials. In the 10 C_RELAY_DELAYED trials the reversed ordering was
intentional and confirmed.

**No observation injection.** A2's observation was sampled from the live substrate state; no
shortcut provided A2 with direct access to A0 or A1 state. The receiver controller received only
the 10-D observation vector and the public target positions.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ 80 trials, all epoch orderings confirmed |
| Causally validated | ✓ |
| Not tested | Multi-dimension substrate (all trials used overworld); substrate state under long-running persistent world |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
  — columns `a1_epoch`, `a2_epoch`
- `simulation_lab/marl_phase6e/results/raw_trials/` — per-trial JSONL with observation records
