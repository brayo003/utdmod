# FIELD_ABLATION_V2_COMPATIBILITY_REPORT

**Stage 2b-D Per-Field Observation Ablation V2**
**Date:** 2026-12-21
**Check Command:** `python3 -c "import field_ablation_integrity as INT; res = INT.check_legacy_units_v2(); print(f'{res[\"n_reusable\"]}/{res[\"n_units\"]} reusable')"`

## Executive Summary

All nine existing historical evaluation units are **fully reusable** under the V2 design. No modifications, regenerations, or rejections are required.

## Historical Units

### 1. BASE_seed0

**Path:** `diagnostics/stage2b_d_field_ablation/runs/BASE_seed0.json`

**File SHA-256:** `b1611149a693095a4f2932643d809ae380f1500adba7bd220548ea46a7cb7b02`

**Condition:** BASE (full-substrate observation)

**Seed:** 0

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `[]` (no fields masked)

**Zeroed Absolute Indices:** `[]` (no fields masked)

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:**
- File SHA-256 matches design manifest
- Condition = BASE
- Seed = 0
- Arm policy = B
- Snapshot hash matches design
- Config fingerprint matches design
- Zeroed block fields = `[]` (correct for BASE)
- Zeroed absolute indices = `[]` (correct for BASE)
- All integrity checks pass

---

### 2. BASE_seed1

**Path:** `diagnostics/stage2b_d_field_ablation/runs/BASE_seed1.json`

**File SHA-256:** `31b757769516a8e16fe9f9ebf8f55c6a7984d5a9a2e23eaa67a49523c9c8e86b`

**Condition:** BASE

**Seed:** 1

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `[]`

**Zeroed Absolute Indices:** `[]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as BASE_seed0

---

### 3. BASE_seed2

**Path:** `diagnostics/stage2b_d_field_ablation/runs/BASE_seed2.json`

**File SHA-256:** `c6fb849538d9c62a53a93829b42361cd68e0b87dd0f8be19630d69fc19bdad26`

**Condition:** BASE

**Seed:** 2

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `[]`

**Zeroed Absolute Indices:** `[]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as BASE_seed0

---

### 4. BASE_seed3

**Path:** `diagnostics/stage2b_d_field_ablation/runs/BASE_seed3.json`

**File SHA-256:** `be7abb3929c55a9c3b29b91439a3db808b51a58ad2f2b7acc452457a5c5f86e1`

**Condition:** BASE

**Seed:** 3

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `[]`

**Zeroed Absolute Indices:** `[]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as BASE_seed0

---

### 5. BASE_seed4

**Path:** `diagnostics/stage2b_d_field_ablation/runs/BASE_seed4.json`

**File SHA-256:** `efb735cf2ed219a38d8d5a209684f58585a646e5aad922403bd9f4fe1bd1e1da`

**Condition:** BASE

**Seed:** 4

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `[]`

**Zeroed Absolute Indices:** `[]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as BASE_seed0

---

### 6. BASE_seed5

**Path:** `diagnostics/stage2b_d_field_ablation/runs/BASE_seed5.json`

**File SHA-256:** `142ee2ce88afa79c69efec058b0201eb202a9316f51234f87a0d930b77f61ac5`

**Condition:** BASE

**Seed:** 5

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `[]`

**Zeroed Absolute Indices:** `[]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as BASE_seed0

---

### 7. A_ZERO_seed0

**Path:** `diagnostics/stage2b_d_field_ablation/runs/A_ZERO_seed0.json`

**File SHA-256:** `8ce56962abe38483591887065912e09c2da8e3f5eb339785a7d579b007376665`

**Condition:** A_ZERO (mask field A only)

**Seed:** 0

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `["A"]`

**Zeroed Absolute Indices:** `[0, 6, 12, 18, 24]` (indices for field A across five blocks)

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:**
- File SHA-256 matches design manifest
- Condition = A_ZERO
- Seed = 0
- Arm policy = B
- Snapshot hash matches design
- Config fingerprint matches design
- Zeroed block fields = `["A"]` (correct for A_ZERO)
- Zeroed absolute indices = `[0, 6, 12, 18, 24]` (correct for field A)
- All integrity checks pass
- Cross-check with BASE_seed0: probes identical (grid state, resource, reward components)

---

### 8. A_ZERO_seed1

**Path:** `diagnostics/stage2b_d_field_ablation/runs/A_ZERO_seed1.json`

**File SHA-256:** `2a6b6b75e3749c6576b879b7d40601f84f627477e38ee7f99b5a6ba3c12f542c`

**Condition:** A_ZERO

**Seed:** 1

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `["A"]`

**Zeroed Absolute Indices:** `[0, 6, 12, 18, 24]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as A_ZERO_seed0

---

### 9. A_ZERO_seed2

**Path:** `diagnostics/stage2b_d_field_ablation/runs/A_ZERO_seed2.json`

**File SHA-256:** `ed224e3aaa580f33c5ee8bd2454ab2b1584291228b81574bc5045d5c6e7cb34b`

**Condition:** A_ZERO

**Seed:** 2

**Arm Policy:** B

**Snapshot Hash:** `5889ebc7e3ee20b5`

**Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e`

**Zeroed Block Fields:** `["A"]`

**Zeroed Absolute Indices:** `[0, 6, 12, 18, 24]`

**Arm Policy:** B

**Status:** ✅ **REUSABLE**

**Reasons:** Same as A_ZERO_seed0

---

## Cross-Condition Checks

For seeds that have both BASE and A_ZERO units, the implementation performs cross-checks:

| Seed | Cross-Check Result | Details |
|------|-------------------|---------|
| 0 | ✅ PASS | Probes identical (grid state, resource, reward components); A_ZERO intended indices zeroed; other indices identical to BASE |
| 1 | ✅ PASS | Same as seed 0 |
| 2 | ✅ PASS | Same as seed 0 |

All cross-checks pass, confirming that the observation-only intervention semantics are correctly preserved.

## Checkpoint Compatibility

All six legacy arm-B checkpoints (seeds 0–5) have:

- **File SHA-256:** Matches design manifest
- **Snapshot Hash:** `5889ebc7e3ee20b5` (matches design)
- **Config Fingerprint:** `937f907e6175fdc2ff875179fe1378d9cc6a34600b991b84b7fd3f03e116b57e` (matches design)
- **Actor Hash:** Correct for each seed
- **Episodes Done:** 500

All six legacy arm-C checkpoints (seeds 0–5) have:

- **File SHA-256:** Matches design manifest
- **Episode Index:** 501
- **Episodes Done:** 500
- **Status:** ✅ Confirms deterministic sham anchor convention

## Reusability Summary

| Metric | Value |
|--------|-------|
| Total historical units | 9 |
| Reusable units | 9 |
| Non-reusable units | 0 |
| Reusability rate | 100% |

## Decision

**All nine existing historical units are fully reusable under the V2 design.**

No modifications, regenerations, or rejections are required. The V2 implementation correctly validates their integrity, preserves their semantics, and can seamlessly integrate them into the n=9 per-field observation-ablation experiment.

## Checkpoint Integrity

**Legacy arm-B checkpoints (seeds 0–5):**

| Seed | SHA-256 | Exists | Status |
|------|---------|--------|--------|
| 0 | `9de5d5268394feac270bde0966872ab3e3e423b294ce36704b378c0d5efdc2f3` | ✅ | Match |
| 1 | `8ccdb9e11c4ceda857933529771962a9db1f86c55925e02e8a53f0959c1ed71a` | ✅ | Match |
| 2 | `f28e6ed46e26cf2a5ff3547561f2fecaa3323133143279e573ba8f2e19b81010` | ✅ | Match |
| 3 | `678ae5bd27ddab762fbf0ccbd33cfcf35977defd0f90abe28fed8bbfd8a47b47` | ✅ | Match |
| 4 | `fe107887b4a95cb8da8e668347a1f0cc8a6f37698f1390ad3d09e722c3a07fe4` | ✅ | Match |
| 5 | `accb731a63169dd7f9c1e35b08874b83d0c10d5110fff36175284e152ed7c9fa` | ✅ | Match |

**Legacy arm-C checkpoints (seeds 0–5):**

| Seed | SHA-256 | Episode Index | Episodes Done | Status |
|------|---------|---------------|---------------|--------|
| 0 | `07537cd2a92d6f171ebcb96b0e54a5582c38583c3b2e819f877387d45ce99d48` | 501 | 500 | ✅ Match |
| 1 | `f4624de33a60e8384574b533ff78e6707ad5ad1e022e9b0ab818b8c3d0d534a8` | 501 | 500 | ✅ Match |
| 2 | `d240d207481f5d9c1c929faf9a41ce9e59b51732f2ef17e3e63b6b440bb9b345` | 501 | 500 | ✅ Match |
| 3 | `f7247ddb3c1475ead7e3abf43b3b9099e9bd9690294c3366db92c2cf24c401c7` | 501 | 500 | ✅ Match |
| 4 | `1a00552b6722ced296ff5be933aecde5329308d81a7bad7b5a395678c59a6fce` | 501 | 500 | ✅ Match |
| 5 | `ab224d204e36c60a43af8de7422b29228a514579bf8b4a1e2bea08930f41e501` | 501 | 500 | ✅ Match |

All checkpoint hashes match the design manifest, confirming integrity.

## Conclusion

The V2 implementation is **fully backward compatible** with the nine existing historical units. No changes to historical artifacts are required, and all compatibility checks pass successfully.
