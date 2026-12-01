# PHASE 8 DEPLOYMENT AND BACKUP

**Status:** Passed
**Deployed artifact:** `utdmod-1.3.jar`, SHA-256 `b3c40785a91254de945ad0ac3fab79020a83cc00809cb0467a5b68a764802c18`
**Replaced artifact:** `449be72da95c8fe39714cf254bfdc359d19de9aac18f49e1b8bd5991aae831d0`

This report records the backup-before-replace procedure, the hash verification on both sides of
the copy, and the exact set of files changed in the SKlauncher instance.

---

## 1. Target instance

| Item | Value |
|---|---|
| Launcher | SKlauncher |
| Profile | `utd` |
| Instance id | `8e3ff0939d294536a42bfd2a900e96e9` |
| Mods directory | `/home/lenovo/.minecraft/instances/utd/mods` |

Profile enumeration was performed first. Exactly one profile named `utd` exists, so the
"multiple plausible UTD instances" stop condition was **not** triggered and deployment was
allowed to proceed.

---

## 2. Backup procedure

Two independent backups were taken **before** the copy, and both were hash-verified:

| Backup path | Bytes | SHA-256 |
|---|---|---|
| `/tmp/opencode/phase8/backups/utdmod-1.3.jar.pre-phase8-20261115-170506` | 2,556,741 | `449be72d…` |
| `~/.minecraft/instances/utd/mods/utdmod-1.3.jar.bak-20261115-170506` | 2,556,741 | `449be72d…` |

Both digests equal the digest of the file being replaced, so neither backup is a partial or
truncated copy. A pre-existing Phase 7 backup (`utdmod-1.3.jar.bak-20261112-174713`, 2,535,971
bytes) was left untouched.

---

## 3. Deployment

1. Copied `build/libs/utdmod-1.3.jar` over `instances/utd/mods/utdmod-1.3.jar`.
2. Re-hashed the destination: `b3c40785…` — identical to the build output.
3. Re-hashed the test server copy: `b3c40785…` — identical.
4. Parsed the deployed `fabric.mod.json`: id `utdmod`, version `1.3`.

No other file in the instance was created, deleted or modified. The mod list after deployment:

| File | Bytes | Note |
|---|---|---|
| `baritone-api-fabric-1.10.7.jar` | 4,808,368 | pre-existing |
| `baritone-standalone-fabric-1.10.4.jar` | 1,492,577 | pre-existing |
| `fabric-api-0.97.3+1.20.4.jar` | 2,187,523 | pre-existing |
| `utdmod-1.3.jar` | 2,563,255 | **replaced** (`b3c40785…`) |
| `utdmod-1.3.jar.bak-20261112-174713` | 2,535,971 | pre-existing backup |
| `utdmod-1.3.jar.bak-20261115-170506` | 2,556,741 | new backup (`449be72d…`) |

---

## 4. Rollback path

Rollback is a single verified copy:

```
cp ~/.minecraft/instances/utd/mods/utdmod-1.3.jar.bak-20261115-170506 \
   ~/.minecraft/instances/utd/mods/utdmod-1.3.jar
```

Both backups remain on disk at the time of writing; nothing was deleted.

---

## 5. Deployment safety properties

| Property | Result |
|---|---|
| Backup existed before overwrite | Yes, two copies |
| Backup hash verified | Yes (`449be72d…`) |
| Deployed hash verified | Yes (`b3c40785…`) |
| Deployed hash equals build output | Yes |
| Any user world touched | No |
| Any other instance file touched | No |
| Graphical client launched | No |

---

## 6. Verdict

**Passed.** The replacement was reversible at every step, the deployed bytes are provably the
fresh build, and the instance diff is limited to one JAR plus its timestamped backup.
