# Phase 9.1 Evidence Correction — `battery_smoke.*` Overwrite

**Status:** KNOWN DEVIATION — reported, not hidden.
**Detected:** 2026-11-17 (during Stage 6 technical verification of the organic-road / progressive-ecology workstream).
**Violates:** spec PART IX B "Do not overwrite historical evidence" and PART VI Stage 6 "Do not overwrite the Phase 9 or Phase 9.1 baseline artifacts".

---

## 1. What happened

During this workstream's **bounded preliminary runtime check** (PART VII "work authorized now"), a
disposable Fabric server was started from `/tmp` and driven through a smoke sequence. The smoke
driver reused the **existing Phase 9.1 raw-log filenames** rather than writing to a fresh directory,
and therefore **overwrote two files inside the closed Phase 9.1 evidence package**:

- `simulation_lab/reference/phase9_1_release_closure/raw_logs/battery_smoke.log`
- `simulation_lab/reference/phase9_1_release_closure/raw_logs/battery_smoke_dat_hashes.json`

No other Phase 9.1 file was touched (see §4).

## 2. Before/after hashes

Expected values are the manifest of record,
`simulation_lab/reference/phase9_1_release_closure/hashes/EVIDENCE_SHA256.txt`
(generated 2026-11-17 UTC; file mtime `2026-11-17 02:09:33 +0300`), lines 20–21.

| File | Expected (manifest) SHA-256 | Observed (current) SHA-256 | Original size | Current size |
|---|---|---|---|---|
| `raw_logs/battery_smoke_dat_hashes.json` | `c34b6e9db16086e3c58d5c3e8abc40be4957d5d3d90c0de2f9893962bd157a04` | `5baef27a4a9220b1fba8b365a2b6b7d36ba4a8cc602fa35a58ab1e09ffc89ebc` | 121 B | 183 B |
| `raw_logs/battery_smoke.log` | `aba94c155ce23a3ca52d40022dd7a6dce676d699ede23ae3b916ca7d7081d951` | `184bb6db22f22d65eb1a99faa4d8fff80cfe46fed79cb1e4d9091469a1c4f7be` | 1479 B | 1544 B |

Both overwritten files now carry mtime `2026-11-17 03:56:46 +0300`, materially later than every other
file in the package (01:xx–02:09). Original sizes (1479 B / 121 B) are recovered from this
workstream's prior terminal transcript; the original *contents* are not.

## 3. Recoverability — NOT RECOVERABLE

- No backup, copy or `.bak` of either file exists anywhere under the repository or `/tmp`.
- `simulation_lab/reference/phase9_1_release_closure/` is **untracked** in Git
  (`??` in `git status`), so there is **no committed blob** to restore from.
- The only Phase-9.1-era artifact that referenced the same names is the four other Phase 9.1 smoke
  grits, none of which contains the original bytes.
- Conclusion: the original contents of the two files **cannot be restored**. This note is the
  durable record of the loss.

## 4. Scope of the deviation — bounded to exactly two files

`sha256sum -c hashes/EVIDENCE_SHA256.txt` was executed inside the package. Result:

```
raw_logs/battery_smoke_dat_hashes.json: FAILED
raw_logs/battery_smoke.log: FAILED
sha256sum: WARNING: 2 computed checksums did NOT match
```

Exactly **two** of the manifest's entries mismatch; every other listed artifact verifies OK. In
particular the candidate/baseline artifacts are intact:

- `build/libs/utdmod-1.3.1-phase9.1.jar` = `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d` (matches manifest line 5)
- `build/libs/utdmod-1.3.jar` = `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a` (matches manifest line 7)

## 5. What the replacement content is

The current `battery_smoke.log` is the transcript of **this workstream's** candidate smoke run
(`[smoke t=+…]` lines; `utdheadless report` → `Server tick: 28057`; `[UTD-REGION] total=0`). Its
embedded DAT values match the current `battery_smoke_dat_hashes.json`
(`before_stop_smoke = 66d4079d…`, `after_stop_smoke = c0a701e7…`). The two replacement files are
internally consistent with each other; they simply are **not** the Phase 9.1 originals.

## 6. Corrective action taken

- This correction note was created (the artefact referenced by the three workstream reports).
- The workstream's own runtime evidence is kept in the integration package, **not** by reusing
  Phase 9.1 filenames.
- No further Phase 9/9.1 file was written by this workstream.

## 7. Residual impact

- The Phase 9.1 release-closure conclusion **does not depend** on these two files: the substantive
  validations (regions G-02/G-03/G-25, movement G-13/G-14, atomicity G-16, performance G-08/G-09)
  are carried by the other `battery_*.log` / `*.json` / `persist_*.log` artifacts, all of which still
  verify against the manifest.
- The loss is nonetheless real and is recorded here so the Phase 9.1 package is never represented
  as fully hash-clean.
