# Experimental coverage

**Evidence level:** Causally validated — all 8 conditions × 10 seeds executed.

---

## Condition matrix

| Condition | Geometry | Relay | Source | Verification | Cohort result |
|-----------|----------|-------|--------|-------------|--------------|
| B_SHARED | Correct A0→source, A1→relay (selected site), A2 observes | Correct | Correct | ✓ 10/10 runs | joint_success 10/10 |
| D_SOURCE_WRONG | A0→opposite source site | Correct | **Wrong** | ✓ 10/10 runs | joint_success 0/10 |
| D_RELAY_WRONG | A1→opposite relay site | **Wrong** | Correct | ✓ 10/10 runs | joint_success 2/10* |
| D_BOTH_WRONG | A0→wrong, A1→wrong | **Wrong** | **Wrong** | ✓ 10/10 runs | joint_success 0/10 |
| C_ABLATION | A1 relay contribution disabled | Absent | Correct | ✓ 10/10 runs | joint_success 3/10 |
| C_RELAY_CLEARED | A1 acts; A2 receives zeroed substrate slice | Cleared | Correct | ✓ 10/10 runs | joint_success 3/10 |
| C_RELAY_DELAYED | A1 contribution occurs after A2's observation epoch | Delayed | Correct | ✓ 10/10 runs | joint_success 3/10 |
| C_RELAY_IRRELEVANT | A1 impulse split symmetrically across both relay sites | Symmetric | Correct | ✓ 10/10 runs | joint_success 6/10 |

*Seeds 4105 and 4108 achieved joint_success in D_RELAY_WRONG by chance action agreement, not via
relay substrate signal. See PHASE6E_SEED_LEVEL_RESULTS.md for epoch evidence.

---

## Seed coverage

All ten frozen seeds (4101–4110) executed all eight conditions. Seed 4105 (historically
degenerate) was included without exclusion or special handling.

| Seed | Conditions run | Status |
|-----:|:-------------:|--------|
| 4101 | 8 / 8 | ✓ Complete |
| 4102 | 8 / 8 | ✓ Complete |
| 4103 | 8 / 8 | ✓ Complete |
| 4104 | 8 / 8 | ✓ Complete |
| 4105 | 8 / 8 | ✓ Complete (degenerate; retained) |
| 4106 | 8 / 8 | ✓ Complete |
| 4107 | 8 / 8 | ✓ Complete |
| 4108 | 8 / 8 | ✓ Complete |
| 4109 | 8 / 8 | ✓ Complete |
| 4110 | 8 / 8 | ✓ Complete |

---

## Primary and secondary contrasts

| Contrast | t (df=9) | Exceeds t₀.₀₅=2.262 |
|----------|:--------:|:-------------------:|
| B_SHARED − D_SOURCE_WRONG | 20.39 | ✓ |
| B_SHARED − D_BOTH_WRONG | 21.83 | ✓ |
| B_SHARED − D_RELAY_WRONG | 6.00 | ✓ |
| B_SHARED − C_ABLATION | 4.10 | ✓ |
| B_SHARED − C_RELAY_CLEARED | 4.58 | ✓ |
| B_SHARED − C_RELAY_DELAYED | 4.58 | ✓ |
| B_SHARED − C_RELAY_IRRELEVANT | 2.45 | ✓ |

All seven contrasts are significant. Experimental readiness for the live campaign is not
contingent on any missing condition.

---

## Missing conditions

None. All eight corrected Task D conditions from the Phase 4 contract are operational and
verified.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ All 8 conditions |
| Compiled | ✓ |
| Unit-tested | ✓ |
| Fabric-server-tested | ✓ All 80 trials |
| Causally validated | ✓ All 7 contrasts significant |
| Not tested | Client-side protocol; live experimental world |
