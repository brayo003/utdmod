# Phase 9 — Server Termination Investigation

**Status:** Unresolved historical incident; no Phase 9 recurrence
**Historical event:** Phase 8 JVM/server termination at approximately 17:10:51

---

## 1. What the Phase 8 evidence shows [measured]

The Phase 8 server console log for the affected boot ends at **17:10:51**, in the middle of a
normal actuator log sequence:

- last lines are `[CAUSAL-CHAIN]` ore-crystallization evaluations at tick 7405;
- the last complete FIELD/REGIONS block is tick 7400;
- there is no `Stopping server`, no `Saving worlds`, no shutdown banner;
- there is no Java exception, stack trace, `OutOfMemoryError` or `hs_err_pid` file;
- there is no `crash-reports` entry for the event;
- a new server boot begins at **17:11:42**, about 51 seconds later.

No shell/tmux termination record, process exit status, kernel log or OOM-killer record was
retained with the Phase 8 evidence. `dmesg` is not available to reconstruct that historical
window.

## 2. What can and cannot be concluded

| Hypothesis | Evidence | Verdict |
|---|---|---|
| UTD Java exception | No stack trace, no crash report | Not supported |
| JVM OOM | No `OutOfMemoryError`, no hs_err, no OOM-killer evidence | Not supported (absence of evidence, not proof) |
| Kernel OOM killer | No retained kernel record | Unknown |
| Intentional shutdown | No `Stopping server`/save lines | Not supported |
| External process/tmux/session termination | Abrupt mid-tick end, 51 s to next boot, no JVM record | **Plausible but not proven** |

The event is classified as an **unresolved historical operational incident**. It is not
attributed to a UTD exception, and it is not called a UTD crash.

## 3. Phase 9 monitoring and recurrence [measured]

- Phase 9 ran multiple disposable-server sessions, including a sustained soak.
- All Phase 9 intentional stops used the normal stop path and logged `Stopping server` /
  world save.
- No Phase 9 session ended abruptly without a shutdown record.
- No Phase 9 `OutOfMemoryError`, `hs_err_pid`, crash report or unexplained mixin/runtime
  exception was observed.
- Server memory stayed within the configured heap during sampled observations; the server
  process remained alive for the soak.

## 4. Residual risk

- The original cause cannot be reconstructed from the retained evidence. It may have been an
  external process termination that left no artifact.
- Phase 9's absence of recurrence over a bounded soak does not prove the historical event can
  never recur.
- If a future session terminates abruptly, the next investigation should preserve: process exit
  status, tmux/shell history, `journalctl`/kernel log, jcmd heap/GC snapshot, and the exact last
  console line.

## 5. Gate

| Gate | Verdict |
|---|---|
| Historical cause established | NO — unresolved |
| Historical incident accurately classified | PASS |
| Phase 9 recurrence attributable to UTD | NONE OBSERVED |
| Clean Phase 9 shutdowns | PASS |
| Evidence preserved for recurrence | Partial (console/logs preserved; process exit/kernel record unavailable) |

## 6. Measured evidence vs interpretation

**Measured:** the abrupt log end, timestamps, absence of shutdown/exception/OOM evidence, next
boot time, Phase 9 clean stops.

**Interpretation:** "external termination is plausible" is an inference from the absence of a
JVM shutdown path; it is not a proven cause. The report deliberately does not name one.
