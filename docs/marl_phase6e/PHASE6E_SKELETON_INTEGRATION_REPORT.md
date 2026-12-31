# Skeleton integration

**Evidence level:** Fabric-server-tested (pre-cohort bounded audit). Task D and the skeleton
controller are distinct systems; this report covers the skeleton independently.

---

## Audit scope

The skeleton integration audit was performed on the disposable Fabric server with Task D disabled
(`marl_skeleton_controller_enabled=true`, `marl_taskd_enabled=false`). It is a bounded operational
check, not a combat performance evaluation.

---

## Verified behaviours

**Controller registration.** `SkeletonController` registered its server-tick callback when
`marl_skeleton_controller_enabled=true`. With Task D disabled, Task D callbacks were absent and
no Task D substrate contributions occurred.

**Skeleton spawn and observation.** A skeleton entity was summoned. The controller constructed
a substrate-informed observation for it and ran the schema compatibility gate.

**Compatibility gate.** The historical Stage 5E policy
(`stage5e_A_seed2000_B_receiver_two_head_v1`) failed the observation/action schema compatibility
check. The gate returned HOLD. Zero actions were applied or executed. This is correct compatibility
behaviour: the Stage 5E policy is incompatible with the current observation/action schema and must
not be allowed to dispatch actions.

**Configuration isolation.** With Task D enabled and skeleton disabled (the Task D cohort
configuration), the skeleton controller produced no callbacks, no observations, and no substrate
contributions. Task D enabling did not accidentally activate the skeleton controller.

---

## What this audit does and does not establish

**Establishes:**
- The skeleton controller is operational: it registers, constructs observations, and runs the
  compatibility gate.
- The Stage 5E policy correctly returns HOLD through the compatibility gate.
- The two systems are configuration-isolated from each other.

**Does not establish:**
- Learned combat behaviour. No compatible combat policy was loaded or tested.
- Line-of-sight handling, attack cooldowns, or successful action dispatch.
- A functioning skeleton combat policy. The Stage 5E policy was incompatible and correctly held.
  Demonstrating learned skeleton combat requires a separately trained compatible policy and a
  separate combat evaluation, neither of which is in scope for Phase 6E.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ Bounded audit hook |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ HOLD probe confirmed |
| Causally validated | N/A — not a causal experiment |
| Not tested | Combat dispatch; LOS; cooldowns; compatible combat policy |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/runtime_check_transcript.txt`
