#!/usr/bin/env python3
"""Live gameplay control harness: Baritone chat input + RCON telemetry + screenshots."""
import os, re, subprocess, sys, time, glob, json, shutil
sys.path.insert(0, os.path.dirname(__file__))
from rcon import Rcon

DISPLAY = ":1"
GAMEDIR = "/home/lenovo/.minecraft/instances/utd"
SHOTDIR = os.path.join(GAMEDIR, "screenshots")
CLIENT_LOG = "/home/lenovo/.minecraft/instances/utd/logs/latest.log"
# Relaunched clients may resolve log4j's relative "logs/latest.log" against a different CWD.
CLIENT_LOG_CANDIDATES = [
    CLIENT_LOG,
    "/tmp/opencode/utd140pc/logs/latest.log",
]
EVIDENCE = "/home/lenovo/Git/new_world/validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION"


class Ctl:
    def __init__(self):
        self.r = Rcon()
        self.win = subprocess.check_output(
            ["xdotool", "search", "--name", "Minecraft.*1.20.4"], env={**os.environ, "DISPLAY": DISPLAY}
        ).decode().split()[0]
        self._shot_n = 0

    # ---- window / input -------------------------------------------------
    def focus(self):
        subprocess.run(["xdotool", "windowactivate", "--sync", self.win],
                       env={**os.environ, "DISPLAY": DISPLAY}, check=False)
        time.sleep(0.25)

    def key(self, k):
        subprocess.run(["xdotool", "key", "--clearmodifiers", k],
                       env={**os.environ, "DISPLAY": DISPLAY}, check=False)

    def _clip(self, text):
        subprocess.run(["xclip", "-selection", "clipboard"],
                       input=text.encode(), env={**os.environ, "DISPLAY": DISPLAY}, check=False)

    def _send_chat(self, text):
        self.focus()
        self.key("t")
        time.sleep(0.4)
        self.key("BackSpace")   # MC may insert the chat-opening 't' after the screen opens
        time.sleep(0.1)
        self._clip(text)
        self.key("ctrl+v")
        time.sleep(0.25)
        self.key("Return")

    def chat(self, text, settle=0.35, tries=3):
        """Send chat with clipboard paste; retry until the client log echoes it."""
        for attempt in range(tries):
            self._send_chat(text)
            time.sleep(settle)
            tail = self.log_tail(12)
            if ("[CHAT] <" in tail) or ("[Baritone] >" in tail) or ("[System] [CHAT]" in tail):
                return True
            self.key("Escape")
            time.sleep(0.2)
        raise RuntimeError("chat send failed after %d tries: %r" % (tries, text))

    def baritone(self, cmd, settle=0.5, tries=3, timeout=4.0):
        """Baritone command with echo verification (guards against dropped keystrokes)."""
        want = "#" + cmd
        tail = ""
        for attempt in range(tries):
            self._send_chat(want)
            t0 = time.time()
            while time.time() - t0 < timeout:
                tail = self.log_tail(16)
                if ("[Baritone] > " + cmd) in tail:
                    time.sleep(settle)
                    return True
                time.sleep(0.2)
            self.key("Escape")
            time.sleep(0.2)
            self.baritone_stop_if_any()
        raise RuntimeError("baritone command not acknowledged: %r (tail=%r)" % (cmd, tail[-200:]))

    def baritone_stop_if_any(self):
        self._send_chat("#stop")
        time.sleep(0.3)

    # ---- telemetry ------------------------------------------------------
    def cmd(self, c, timeout=30):
        return self.r.cmd(c, timeout=timeout)

    def pos(self):
        out = self.cmd("data get entity brayo003 Pos")
        m = re.search(r"\[(-?[\d.]+)d, (-?[\d.]+)d, (-?[\d.]+)d\]", out)
        if not m:
            return None
        return tuple(float(x) for x in m.groups())

    def dim(self):
        return self.cmd("data get entity brayo003 Dimension")

    def gm(self):
        return self.cmd("data get entity brayo003 playerGameType")

    def log_tail(self, n=60):
        best = None
        for path in CLIENT_LOG_CANDIDATES:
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

    def wait_log(self, pattern, timeout=300, since_lines=None):
        t0 = time.time()
        rx = re.compile(pattern)
        while time.time() - t0 < timeout:
            txt = self.log_tail(400)
            if rx.search(txt):
                return True
            time.sleep(2)
        return False

    def wait_arrive(self, x, z, tol=2.5, timeout=600, label=""):
        """Poll player position until within tol of (x,z). Returns (ok, elapsed, last_pos)."""
        t0 = time.time()
        last = None
        while time.time() - t0 < timeout:
            p = self.pos()
            if p:
                last = p
                if abs(p[0] - x) <= tol and abs(p[2] - z) <= tol:
                    return True, time.time() - t0, p
            time.sleep(2)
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
                # wait until the file stops growing and is a valid size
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
    elif len(sys.argv) > 1 and sys.argv[1] == "shot":
        print(c.shot(sys.argv[2]))
    elif len(sys.argv) > 1 and sys.argv[1] == "pos":
        print(c.pos())
    else:
        print("usage: chat|shot|pos")
    c.close()
