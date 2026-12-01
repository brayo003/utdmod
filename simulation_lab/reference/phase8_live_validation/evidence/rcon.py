#!/usr/bin/env python3
"""Minimal Source RCON client for the Phase 8 disposable server."""
import socket, struct, sys, time

HOST = "127.0.0.1"
PORT = 25585
PASSWORD = "utdphase8rcon"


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


def command(cmd: str, timeout: float = 15.0) -> str:
    s = socket.create_connection((HOST, PORT), timeout=timeout)
    s.settimeout(timeout)
    try:
        s.sendall(_pack(1, 3, PASSWORD))
        rid, ptype, _ = _read_packet(s)
        if rid == -1:
            raise PermissionError("RCON auth failed")
        # Some servers send an empty SERVERDATA_RESPONSE_VALUE before the real one.
        s.sendall(_pack(2, 2, cmd))
        parts = []
        while True:
            rid, ptype, body = _read_packet(s)
            parts.append(body)
            # Drain: stop when we get the terminal response for id 2 with no more data.
            s.settimeout(0.25)
            try:
                rid2, ptype2, body2 = _read_packet(s)
                parts.append(body2)
                s.settimeout(timeout)
                continue
            except socket.timeout:
                break
        return "".join(parts)
    finally:
        s.close()


if __name__ == "__main__":
    cmd = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "list"
    print(command(cmd))
