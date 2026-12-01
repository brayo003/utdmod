# Candidate Selection Decision
## Phase 2.2 Gate A §3.4

**Decision: MAT PREFERRED for the initial baseline campaign.**

---

## Rationale

Both MAT 1.6.4 and Nox 2.7.1+1.20.4 are technically compatible with the test environment (Fabric Loader 0.18.1, MC 1.20.4). Both carry the same unconditional MoveControlMixin residual risk. The decision therefore rests on the practical and architectural differences below.

### Why MAT over Nox

**1. No additional dependency.**
MAT requires only Fabric API, which is already present in the test instance.
Nox requires midnightlib >=1.4.1. This introduces an additional variable into the test environment. Provisioning an extra library creates an independent failure point and complicates the L0 baseline (midnightlib itself may register event callbacks). This is not a disqualifying concern, but it increases provisioning complexity relative to MAT.

**2. Configuration system maturity for test isolation.**
MAT's configuration is a plain text file (mob-ai-tweaks/general_config.txt) that maps one-to-one with its feature list. Every relevant key was extracted directly from bytecode. Explicit disable values are documented and verified in this phase.
Nox's MidnightConfig system writes its config on first run; default values were confirmed from NoxConfig.class bytecode, but runtime file generation is an additional step.

**3. Prior audit.**
MAT was fully audited in Phase 2.1. Its mixin list, config keys, and ungated MoveControlMixin were already documented. Using it as the Phase 2.2 L1 candidate means the comparison baseline is already established; L1 results can be directly compared to the Phase 2.1 audit predictions.

### Why Nox is not rejected — retained as a separate profile candidate

Nox has two genuine advantages over MAT:
- It does not modify passive animals (no ChickenEntityMixin, no SnifferEntityMixin).
- It does not modify villagers (no VillagerEntityMixin, no competing goal injection).

These advantages make Nox the preferred candidate for L2d (passive animal) and L2e (villager) profile experiments IF those campaigns are separately authorized. Nox profiles should be preserved and not discarded.

**Nox is not installed alongside MAT in the initial L0/L1/L2 campaign.**

### Ungated risk acknowledgement
Both candidates contain an unconditional MoveControlMixin. This cannot be disabled via configuration. Its interaction with UTD's navigation writes is the primary unknown for L2c. This applies equally to both candidates; it is not a reason to prefer one over the other.

---

## Formal decision

| Item | Value |
|---|---|
| Selected candidate (L0/L1/L2 campaign) | **Mob AI Tweaks 1.6.4** (`mob-ai-tweaks-1.6.4-1.20.4.jar`) |
| SHA-256 | `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` |
| Alternative retained | Nox 2.7.1+1.20.4 — for separate L2d/L2e passive animal and villager profiles |
| Both installed together | NO — not in the initial baseline campaign |
| Evidence basis | Direct bytecode inspection, fabric.mod.json, config keys from javap output |
