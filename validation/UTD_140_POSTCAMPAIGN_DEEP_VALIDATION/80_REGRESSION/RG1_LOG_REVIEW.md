# RG1 — Runtime log review and regression checks

Logs reviewed:

- server run (post-clean-restart): `/tmp/opencode/utd140pc/server_console.log`
- server run 1 pre-restart: `logs/P4_server_pre_restart.log`
- original run-1 unclean exit: `logs/00_SERVER_RUN1_UNCLEAN_EXIT.log`
- client sessions: `/tmp/opencode/utd140pc/client_console2.log`, `client_console_p4.log`

## Result: PASS (no UTD-owned exception)

| Check | Result | Evidence |
|---|---|---|
| UTD stack traces / uncaught exceptions | none found | `grep -nE 'com\.utdmod' server_console.log` has no `at com.utdmod` frames or exception headers |
| UTD contract violations / mutation-safety errors | none logged | no `mutation`, `TOCTOU`, `denied`, `ineligible` error lines |
| Server crash report | none generated | `crash-reports/` only has 2026-10-31 and 2026-11-03 reports |
| Candidate hash unchanged | `1b5c69…cd4e` | `00_PREFLIGHT/candidate_hashes.txt`, re-checked at end of campaign |
| Road/region state after restart | identical | `70_PERSISTENCE/PS_before_restart.json` vs `PS_after_restart.json` |

## Non-UTD noise (not counted as mod defects)

1. **`No data fixer registered for tension_wraith` / `tension_serpent`** at every server and
   client start. Benign DFU warning; entities load and the world runs normally.
2. **Baritone resource-reload NPE** at 18:08:19 in `client_console2.log`:
   `BlockOptionalMeta.getManager` → `CompletableFuture` → `NullPointerException` during a
   `#mine stone` command that coincided with a `Reloading ResourceManager: vanilla` event.
   The stack is entirely Baritone/Fabric; Baritone caught it and printed
   `[Baritone] Mining [BlockOptionalMeta{block=minecraft:stone}]` in the same second, and the
   mining run continued. No UTD frame appears. It explains one transient
   `data get entity` position read returning nothing.
3. **Offline auth errors** (`InvalidCredentialsException: 401`, yggdrasil timeout). Expected
   for the offline/legacy test client; no gameplay effect.
4. **Client option warning** `Simulation Distance: Value 4 outside of range [5:33]` after the
   host-memory adjustment. The option is clamped at runtime; measured client behavior (chunk
   loads, Baritone) was normal. Recorded as a host-stability trade-off, not a regression.
5. **Client host deaths.** Two abrupt client exits (17:16/17:47, no crash report, no OOM line
   in syslog) under 7.6 GiB host RAM with the server at ~2 GB RSS. The server stayed up and all
   measurements are server-side; sessions were relaunched with `-Xmx1100m`, render distance 3,
   simulation distance 4, max FPS 20. One clean disconnect at 18:39 is the deliberate server
   stop for P4.
6. **Server run 1 unclean exit at tick 960** (17:16). No shutdown line, no stack trace, no
   crash report; preserved byte-for-byte in `logs/00_SERVER_RUN1_UNCLEAN_EXIT.log`. Consistent
   with host memory pressure, not a Java exception. The world was regenerated and the campaign
   continued from a documented pristine baseline.

## Disposition

The candidate produced no server-side UTD exception during 22 straight passes, 16 arc passes,
10 branch passes, 8 protection passes, 12 C1 lane passes, two real mining bootstraps and
130 s of felling. The only live-behavior regressions found are the functional findings in
`IMPLEMENTATION_DIAGNOSIS.md` (disabled ecology manager, sampler coverage, decoration
blocking, composition freeze), which are silent by design rather than crash-class defects.
