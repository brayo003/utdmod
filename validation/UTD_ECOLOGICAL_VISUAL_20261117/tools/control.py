#!/usr/bin/env python3
"""Live gameplay control harness for UTD_ECOLOGICAL_VISUAL_20261117.

Baritone chat input (real client movement/breaking) + RCON telemetry + F2 screenshots.
"""
import os, re, subprocess, sys, time, glob, json, shutil
sys.path.insert(0, os.path.dirname(__file__))
from rcon import Rcon

DISPLAY = ":1"
GAMEDIR = "/home/lenovo/.minecraft/instances/utd"
SHOTDIR = os.path.join(GAMEDIR, "screenshots")
EVIDENCE = "/home/lenovo/Git/new_world/validation/UTD_ECOLOGICAL_VISUAL_20261117"
CLIENT_LOG_CANDIDATES = [
    "/tmp/opencode/utd_visual/logs/client_console_run1.log",
    os.path.join(GAMEDIR, "logs/latest.log"),
]
PLAYER = "brayo003"


class Ctl:
    def __init__(self):
        self.r = Rcon()
        self.win = subprocess.check_output(
            ["xdotool", "search", "--name", "Minecraft.*1.20.4"],
            env={**os.environ, "DISPLAY": DISPLAY}
        ).decode().split()[0]
        self._shot_n = 0

    # ---- window / input -------------------------------------------------
    def focus(self):
        subprocess.run(["xdotool", "windowactivate", "--sync", self.win],
                       env={**os.environ, "DISPLAY": DISPLAY}, check=False)
        time.sleep(0.2)

    def key(self, k):
        subprocess.run(["xdotool", "key", "--clearmodifiers", k],
                       env={**os.environ, "DISPLAY": DISPLAY}, check=False)

    def _clip(self, text):
        # xclip forks a resident selection server; detach its stdio so it never holds a pipe
        # open (which would keep a caller's pipeline from ever seeing EOF).
        subprocess.run(["xclip", "-selection", "clipboard"],
                       input=text.encode(), env={**os.environ, "DISPLAY": DISPLAY},
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

    def _send_chat(self, text):
        self.focus()
        self.key("t")
        time.sleep(0.35)
        self.key("BackSpace")
        time.sleep(0.08)
        self._clip(text)
        self.key("ctrl+v")
        time.sleep(0.22)
        self.key("Return")

    def chat(self, text, settle=0.35, tries=3):
        for _ in range(tries):
            self._send_chat(text)
            time.sleep(settle)
            tail = self.log_tail(12)
            if ("[CHAT] <" in tail) or ("[Baritone]" in tail) or ("[System] [CHAT]" in tail):
                return True
            self.key("Escape")
            time.sleep(0.2)
        raise RuntimeError("chat send failed: %r" % text)

    def baritone(self, cmd, settle=0.4, tries=3, timeout=4.0):
        want = "#" + cmd
        tail = ""
        for _ in range(tries):
            self._send_chat(want)
            t0 = time.time()
            while time.time() - t0 < timeout:
                tail = self.log_tail(20)
                if ("[Baritone] > " + cmd.split()[0]) in tail:
                    time.sleep(settle)
                    return True
                time.sleep(0.2)
            self.key("Escape")
            time.sleep(0.2)
            self._send_chat("#stop")
            time.sleep(0.3)
        raise RuntimeError("baritone command not acknowledged: %r (tail=%r)" % (cmd, tail[-200:]))

    # ---- telemetry ------------------------------------------------------
    def cmd(self, c, timeout=40):
        return self.r.cmd(c, timeout=timeout)

    def pos(self):
        out = self.cmd("data get entity %s Pos" % PLAYER)
        m = re.search(r"\[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]", out)
        if not m:
            return None
        return tuple(float(x) for x in m.groups())

    def log_tail(self, n=60):
        # Current run's log first: MC_LOG points at the console file the launcher is writing to,
        # and every runN file is a candidate. Picking only run1/latest.log made Baritone
        # acknowledgements invisible after a client restart (the harness then sent #stop).
        candidates = list(CLIENT_LOG_CANDIDATES)
        env_log = os.environ.get("MC_LOG")
        if env_log:
            candidates.insert(0, env_log)
        candidates.extend(glob.glob("/tmp/opencode/utd_visual/logs/client_console_run*.log"))
        best = None
        for path in candidates:
            try:
                mt = os.path.getmtime(path)
            except OSError:
                continue
            if best is None or mt > best[0]:
                best = (mt, path)
        if best is None:
            return ""
        try:
            with open(best[1], "r", errors="replace") as f:
                lines = f.readlines()
            return "".join(lines[-n:])
        except OSError:
            return ""

    def wait_pos(self, x, z, tol=2.5, timeout=600):
        t0 = time.time()
        last = None
        while time.time() - t0 < timeout:
            p = self.pos()
            if p:
                last = p
                if abs(p[0] - x) <= tol and abs(p[2] - z) <= tol:
                    return True, time.time() - t0, p
            time.sleep(1.5)
        return False, time.time() - t0, last

    # ---- screenshots ----------------------------------------------------
    def shot(self, name, subdir="screenshots"):
        before = set(glob.glob(os.path.join(SHOTDIR, "*.png")))
        self.focus()
        self.key("F2")
        new = None
        t0 = time.time()
        while time.time() - t0 < 8:
            now = set(glob.glob(os.path.join(SHOTDIR, "*.png"))) - before
            if now:
                new = sorted(now)[-1]
                last = -1
                for _ in range(40):
                    try:
                        sz = os.path.getsize(new)
                    except OSError:
                        sz = 0
                    if sz > 1000 and sz == last:
                        break
                    last = sz
                    time.sleep(0.25)
                if os.path.getsize(new) > 1000:
                    break
            time.sleep(0.5)
        if not new:
            return None
        dst = os.path.join(EVIDENCE, subdir, name + ".png")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(new, dst)
        return dst

    def close(self):
        self.r.close()


if __name__ == "__main__":
    c = Ctl()
    if len(sys.argv) > 1 and sys.argv[1] == "chat":
        c.chat(" ".join(sys.argv[2:]))
        print("sent")
    elif len(sys.argv) > 1 and sys.argv[1] == "pos":
        print(c.pos())
    elif len(sys.argv) > 1 and sys.argv[1] == "shot":
        print(c.shot(sys.argv[2]))
    c.close()
