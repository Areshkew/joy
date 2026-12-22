"""The other end of tests/std/peer.joy (run_std's test_peer).

Usage: peer.py <the words that run peer.joy's program>
Prints what is wrong, if anything, and exits with 1 then."""
import hashlib
import random
import socket
import struct
import subprocess
import sys
import threading
import time

problems = []


def check(what, got, want):
    if got != want:
        problems.append("%s: %.300r, want %.300r" % (what, got, want))


def reset(s):
    """Closes s so that the other end gets a reset."""
    s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh" if sys.platform == "win32" else "ii", 1, 0))
    s.close()


def echo(port, data):
    """What the server sends back for data, which goes in random pieces."""
    s = socket.create_connection(("127.0.0.1", port), 20)

    def send():
        i = 0
        while i < len(data):
            n = random.choice([1, 100, 5000, 100000])
            s.sendall(data[i:i + n])
            i += n
        s.shutdown(socket.SHUT_WR)

    t = threading.Thread(target=send)
    t.start()
    back = b""
    while True:
        piece = s.recv(65536)
        if not piece:
            break
        back += piece
    t.join()
    s.close()
    return back


def test_server(words):
    p = subprocess.Popen(words + ["serve"], stdout=subprocess.PIPE)
    port = int(p.stdout.readline())
    want = []
    for size in [0, 1, 1000, 70000, 1500000]:
        data = random.Random(size).randbytes(size)
        check("echo of %d bytes" % size, echo(port, data) == bytes((c + 1) & 255 for c in data), True)
        want.append(b"%d" % size)
    s = socket.create_connection(("127.0.0.1", port), 20)
    s.sendall(b"x")
    check("one byte", s.recv(10), b"y")
    reset(s)
    want.append(b"connection broken")
    s = socket.create_connection(("127.0.0.1", port), 20)       # says nothing
    check("a silent client", s.recv(10), b"")
    s.close()
    want.append(b"timed out")
    s = socket.create_connection(("127.0.0.1", port), 20)
    s.sendall(b"end")
    check("the end", s.recv(10), b"foe")
    s.close()
    check("the server's lines", p.stdout.read().split(b"\n"), want + [b""])
    check("the server's exit code", p.wait(20), 0)


def test_client(words):
    l = socket.create_server(("127.0.0.1", 0))
    l.settimeout(60)
    p = subprocess.Popen(words + ["call", str(l.getsockname()[1])], stdout=subprocess.PIPE)
    s = l.accept()[0]
    h = hashlib.sha256()
    while True:
        piece = s.recv(100000)
        if not piece:
            break
        h.update(piece)
    s.sendall(h.hexdigest().encode())
    s.close()
    pieces = l.accept()[0]
    pieces.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    for c in b"hello":
        pieces.send(bytes([c]))
        time.sleep(0.01)
    pieces.close()
    silent = l.accept()[0]
    broken = l.accept()[0]
    reset(broken)
    sent = b"".join(bytes((done + i) % 251 for i in range(1000)) for done in range(0, 1000000, 1000))
    want = [hashlib.sha256(sent).hexdigest().encode() + b" no error", b"hello no error", b" timed out", b" connection broken", b""]
    check("the client's lines", p.stdout.read().split(b"\n"), want)
    check("the client's exit code", p.wait(20), 0)
    silent.close()


test_server(sys.argv[1:])
test_client(sys.argv[1:])
for line in problems:
    print(line)
sys.exit(1 if problems else 0)
