#!/usr/bin/env python3
"""Source RCON client with a persistent connection + batch execution for the UTD 1.4.0 campaign."""
import socket, struct, sys, time

HOST = "127.0.0.1"
PORT = 25585
PASSWORD = "utdclosure"


def _pack(rid, ptype, body: str) -> bytes:
    data = struct.pack("<ii", rid, ptype) + body.encode("utf-8") + b"\x00\x00"
    return struct.pack("<i", len(data)) + data


def _recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("socket closed")
        buf += chunk
    return buf


def _read_packet(sock):
    (length,) = struct.unpack("<i", _recv_exact(sock, 4))
    data = _recv_exact(sock, length)
    rid, ptype = struct.unpack("<ii", data[:8])
    body = data[8:-2].decode("utf-8", "replace")
    return rid, ptype, body


class Rcon:
    def __init__(self, host=HOST, port=PORT, password=PASSWORD, timeout=30.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.sock.sendall(_pack(1, 3, password))
        rid, ptype, _ = _read_packet(self.sock)
        if rid == -1:
            raise PermissionError("RCON auth failed")
        self.rid = 10

    def cmd(self, command, timeout=30.0):
        self.rid += 1
        rid = self.rid
        self.sock.sendall(_pack(rid, 2, command))
        parts = []
        self.sock.settimeout(timeout)
        while True:
            r, t, body = _read_packet(self.sock)
            parts.append(body)
            self.sock.settimeout(0.15)
            try:
                r2, t2, body2 = _read_packet(self.sock)
                parts.append(body2)
                self.sock.settimeout(timeout)
            except socket.timeout:
                break
        return "".join(parts)

    def batch(self, commands, timeout=30.0):
        """Sequential send/read on one connection (Minecraft RCON drops pipelined packets).

        Returns a list of response strings aligned with the input commands.
        """
        out = []
        self.sock.settimeout(timeout)
        for c in commands:
            self.rid += 1
            rid = self.rid
            self.sock.sendall(_pack(rid, 2, c))
            body = ""
            while True:
                r, t, part = _read_packet(self.sock)
                if r == rid:
                    body += part
                    break
                # ignore stale packets from earlier commands
            out.append(body)
        return out

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


if __name__ == "__main__":
    r = Rcon()
    if len(sys.argv) > 1 and sys.argv[1] == "--batch":
        # read commands from stdin, print response blocks delimited
        for line in sys.stdin:
            c = line.rstrip("\n")
            if not c.strip():
                continue
            print("###CMD " + c)
            print(r.cmd(c))
        r.close()
    else:
        print(r.cmd(" ".join(sys.argv[1:]) or "list"))
        r.close()
