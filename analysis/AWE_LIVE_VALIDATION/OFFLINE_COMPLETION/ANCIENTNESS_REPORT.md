# WP6 — Ancientness Rule Verification

**Question:** is the ancient rule still exactly `maturity > 2.25 && age > 3200`, and is ancientness
conflated with M/D (memory/depth) or with local ecological succession?
**Method:** instantiate the production `Region` and call `Region.getState()` for an
old/young × low/high maturity and M/D matrix plus strict-boundary cases. No threshold was changed.

## 1. Source of truth

`src/main/java/com/utdmod/core/Region.java:264-281`:

```java
public RegionState getState() {
    if (maturity > 2.25 && age > 3200) {
        return RegionState.ANCIENT;
    }
    if (meanTension >= CHUNK_FRACTURED_THRESHOLD && chunkCount >= 6
            && fracturedChunks >= max(1, chunkCount / 8)) {
        return RegionState.FRACTURED;
    }
    if (meanTension >= CHUNK_STRAINED_THRESHOLD || maturity > 0.5) {
        return RegionState.STRAINED;
    }
    if (meanTension >= 0.35 || maturity > 0.35) {
        return RegionState.GROWING;
    }
    return RegionState.DORMANT;
}
```

The constructor clamps `age = max(1, age)` and `maturity = max(0, maturity)`. **Neither
`meanMemory` nor `meanDepth` appears in `getState()`.** M/D are stored for observation but do not
participate in region-state classification.

## 2. Case matrix

Source: `evidence/wp6_ancientness.csv`. All cases: 2 chunks, mean tension 0.10, no fractured chunks.

| Case | Age | Maturity | Mean M | Mean D | Result | Ancient? |
|---|---:|---:|---:|---:|---|---|
| old, high M/D, high maturity | 4000 | 3.00 | 1.8 | 1.5 | **ANCIENT** | **yes** |
| old, low M/D, low maturity | 4000 | 0.80 | 0.2 | 0.2 | STRAINED | no |
| young, high M/D, high maturity | 1000 | 3.00 | 1.8 | 1.5 | STRAINED | no |
| young, low M/D, low maturity | 1000 | 0.80 | 0.2 | 0.2 | STRAINED | no |
| old, high M/D, **low** maturity | 4000 | 0.80 | 1.8 | 1.5 | STRAINED | **no** |
| old, **low** M/D, high maturity | 4000 | 3.00 | 0.2 | 0.2 | **ANCIENT** | **yes** |
| boundary: age = 3200, maturity 3.00 | 3200 | 3.00 | 1.8 | 1.5 | STRAINED | **no** |
| boundary: age 4000, maturity = 2.25 | 4000 | 2.25 | 1.8 | 1.5 | STRAINED | **no** |
| just above both: age 3201, maturity 2.26 | 3201 | 2.26 | 1.8 | 1.5 | **ANCIENT** | **yes** |

Notes on the non-ancient results: `maturity > 0.5` routes every case with maturity 0.80 or higher
to `STRAINED` (mean tension 0.10 is below both 0.35 and 0.60). That is why “old low maturity” is
`STRAINED`, not `DORMANT`.

## 3. What the matrix proves

1. **Rule unchanged:** ancient requires both strict inequalities. `age = 3200` and
   `maturity = 2.25` are **not** ancient; `3201 / 2.26` is. No `>=` drift.
2. **Age alone is insufficient:** young + high maturity/M/D is not ancient.
3. **Maturity alone is insufficient:** old + high M/D but low maturity is not ancient.
4. **M/D are irrelevant to ancientness:** the two cross cases are decisive:
   - old + high M/D + low maturity → **not** ancient;
   - old + low M/D + high maturity → **ancient**.
   This directly refutes any claim that ancientness is a proxy for accumulated memory or depth.
5. **No hidden M/D term:** varying M from 0.2 to 1.8 and D from 0.2 to 1.5 changes no state result
   when age and maturity are fixed.

## 4. Conflation check

The rule itself is clean, but two distinct “ANCIENT” concepts exist in the codebase:

| Concept | Owner | Meaning |
|---|---|---|
| `RegionState.ANCIENT` | `Region.getState()` | Region is old **and** has high region maturity (`>2.25`, `>3200` ticks) |
| `SuccessionModel.Stage.ANCIENT` | local ecology | A mature local succession stage, independent of region age |

`RegionEcologyManager` maps a region to an `EcologyPolicy`, and `applyAncient` / the composition
selector treat `EcologyPolicy.ANCIENT` **or** `succession.isMature()` as the ANCIENT composition
(`RegionEcologyManager.java:2073`). Consequences:

- A region that satisfies the age+maturity rule can drive ANCIENT local composition even when the
  local succession stage is not itself `ANCIENT`.
- Conversely, a locally mature unit can receive ANCIENT composition without the region being
  ancient.

This is a **documented cross-system coupling**, not a numerical error in the ancient rule. It is
carried to WP7 (`CROSS_SYSTEM_CONSISTENCY.md`) as a terminology/conflation finding. No redesign was
performed.

## 5. Conclusion

- Ancient rule verified as exactly `maturity > 2.25 && age > 3200`, strict on both sides.
- Ancientness is **not** a function of M/D or of substrate tension; those fields are ignored by
  `Region.getState()`.
- The name `ANCIENT` is shared by a region-level and a local-succession concept; the mapping is
  explicit in `RegionEcologyManager`, but the shared label is a consistency risk.

## 6. Reproduction

```bash
./gradlew runOfflineVerification
# evidence/wp6_ancientness.csv
```
