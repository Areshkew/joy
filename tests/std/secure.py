"""The other end of tests/std/secure.joy (run_std's test_peer), for std/tls: servers of
Python with certificates of certs.py, most of which a client has to refuse.

Usage: secure.py <the words that run secure.joy's program>
Prints what is wrong, if anything, and exits with 1 then."""
import base64
import hashlib
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import warnings

from certs import CLIENT, Certificate
from ports import hold

BYTES = 300000
warnings.simplefilter("ignore", DeprecationWarning)     # for the old versions of TLS
FOLDER = tempfile.TemporaryDirectory()
files = 0


def context(chain, lowest=ssl.TLSVersion.TLSv1_2, highest=ssl.TLSVersion.TLSv1_3, ciphers=None):
    """How a server speaks TLS that has the certificates of chain, its own first."""
    global files
    files += 1
    path = os.path.join(FOLDER.name, "%d.pem" % files)
    with open(path, "w") as f:
        f.write(chain[0].key + "".join(c.pem for c in chain))
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    if ciphers:
        x.set_ciphers(ciphers)
    x.minimum_version, x.maximum_version = lowest, highest
    x.load_cert_chain(path)
    return x


class Server:
    """Does work(connection) with each connection. x is None for one with no TLS yet."""

    def __init__(self, x, work, family=socket.AF_INET):
        self.x, self.work = x, work
        self.seen = []
        self.connections = 0
        self.name = None
        if x:
            x.sni_callback = lambda c, name, _: setattr(c, "asked", name)
        if family == socket.AF_INET:
            self.socket, self.held = hold(lambda port: socket.create_server(("127.0.0.1", port), backlog=20))
        else:
            self.socket = socket.create_server(("::1", 0), family=family, backlog=20)
        self.port = self.socket.getsockname()[1]
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            c, _ = self.socket.accept()
            self.connections += 1
            threading.Thread(target=self.one, args=(c,), daemon=True).start()

    def one(self, c):
        c.settimeout(20)
        try:
            if self.x:
                c = self.x.wrap_socket(c, server_side=True, suppress_ragged_eofs=False)
                self.name = getattr(c, "asked", None)
                self.seen.append(c.version())
            self.seen.append(self.work(c))
        except (OSError, ValueError) as e:
            self.seen.append(type(e).__name__)
        c.close()


def finish(c):
    """Says that nothing more comes, and waits until the client says it too."""
    try:
        c.unwrap()
    except (OSError, ValueError):
        pass


def nothing(c):
    return "end" if c.recv(1) == b"" else "data"


def echo(c):
    """Sends all back when it is there."""
    data = b""
    while len(data) < BYTES:
        data += c.recv(65536)
    c.sendall(data)
    return nothing(c)


def late(c):
    """Is slow to take what the client sends before it ends."""
    time.sleep(0.5)
    n = 0
    try:
        while piece := c.recv(65536):
            n += len(piece)
    except OSError as e:
        return "%s after %d bytes" % (type(e).__name__, n)
    finish(c)
    return n


def stay(c):
    """Never says that it is the end."""
    while c.recv(65536):
        pass
    time.sleep(1)
    return "end"


def echo_now(c):
    while piece := c.recv(65536):
        c.sendall(piece)
    return "end"


def wait(c):
    c.recv(1)
    time.sleep(0.3)
    c.sendall(b"y")
    time.sleep(0.3)
    finish(c)


def by_hand(x, change):
    """A server that changes the bytes that go out after the handshake."""
    def work(c):
        given, out = ssl.MemoryBIO(), ssl.MemoryBIO()
        t = x.wrap_bio(given, out, server_side=True)
        while True:
            try:
                t.do_handshake()
                break
            except ssl.SSLWantReadError:
                c.sendall(out.read())
                given.write(c.recv(65536))
        c.sendall(out.read())
        t.write(b"first")
        first = out.read()
        t.write(b"second")
        for piece in change(first, out.read()):
            c.sendall(piece)
            time.sleep(0.2)
    return Server(None, work)


def flip(data, k):
    return data[:k] + bytes([data[k] ^ 1]) + data[k + 1:]


def web(c):
    """Answers requests, each as its path says."""
    paths = []
    while True:
        head = b""
        while b"\r\n\r\n" not in head:
            piece = c.recv(65536)
            if not piece:
                return paths
            head += piece
        path = head.split()[1].decode()
        paths.append(path)
        if path == "/size" or path == "/leave":
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\nsize")
        if path == "/leave":
            time.sleep(0.02)
            finish(c)
            return paths
        if path == "/part":
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 40\r\n\r\npart")
            finish(c)
            return paths
        if path == "/end" or path == "/cut":
            c.sendall(b"HTTP/1.1 200 OK\r\n\r\n" + path[1:].encode())
            if path == "/end":
                finish(c)
            return paths


def talk(c):
    """One message back, then the end."""
    head = b""
    while b"\r\n\r\n" not in head:
        head += c.recv(65536)
    key = [x.split(b": ")[1] for x in head.split(b"\r\n") if x.lower().startswith(b"sec-websocket-key:")][0]
    accept = base64.b64encode(hashlib.sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
    c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + accept + b"\r\n\r\n")
    data = b""
    while len(data) < 11:
        data += c.recv(65536)
    text = bytes(b ^ data[2 + k % 4] for k, b in enumerate(data[6:11]))
    c.sendall(bytes([0x81, 5]) + text.upper())
    c.sendall(b"\x88\x02\x03\xe8")
    while c.recv(65536):
        pass
    return text


def main():
    words = sys.argv[1:]
    root = Certificate("root", ca=True)
    other_root = Certificate("root", ca=True)
    middle = Certificate("middle", root, ca=True)
    old_middle = Certificate("old middle", root, ca=True, days=(-20, -1))
    no_ca = Certificate("no ca", root, names=["localhost"])
    lonely = Certificate("lonely", names=["localhost"])
    alone = Certificate("alone", names=["localhost"])
    names = ["localhost", "127.0.0.1", "::1"]
    good = Certificate("good", root, names)
    by_middle = Certificate("by middle", middle, names)
    x = context([good])
    newest = "TLSv1.3"
    if sys.platform == "win32" and sys.getwindowsversion().build < 20348:
        newest = "TLSv1.2"

    # Network.framework does not tell an end that the server did not announce from another,
    # and gives no end at all after that of the client.
    mac = sys.platform == "darwin"
    cut = "NONE" if mac else "RESET"

    def refused(*chain):
        return Server(context(chain), nothing)

    first, by_address, pages = Server(x, echo), Server(x, nothing), Server(x, web)
    older = context([good], highest=ssl.TLSVersion.TLSv1_2)
    plain = Server(None, lambda c: c.sendall(b"HTTP/1.1 400 Bad Request\r\n\r\n") or time.sleep(0.2))
    cases = [
        # what, name, server, what the program says, what the server saw (None: anything)
        ("echo", "localhost", first, "NONE %d NONE" % BYTES, [newest, "end"]),
        ("finish", "localhost", Server(x, late), "NONE NONE", [newest, 3000000]),
        ("stay", "localhost", Server(x, stay), "NONE NONE" if mac else "NONE TIMED_OUT", None),
        ("both", "localhost", Server(x, echo_now), "NONE 3000000 NONE", [newest, "end"]),
        ("wait", "localhost", Server(x, wait), "NONE false true 1 true 0 NONE", None),
        ("open", "LOCALHOST.", Server(x, nothing), "NONE", [newest, "end"]),
        ("open", "127.0.0.1", by_address, "NONE", [newest, "end"]),
        ("open", "localhost", refused(by_middle, middle), "NONE", [newest, "end"]),
        ("open", "localhost", refused(alone), "NONE", [newest, "end"]),
        ("open", "localhost", refused(by_middle), "UNTRUSTED", None),
        ("open", "localhost", refused(lonely), "UNTRUSTED", None),
        ("open", "localhost", refused(Certificate("x", other_root, names)), "UNTRUSTED", None),
        ("open", "localhost", refused(Certificate("x", other_root, names), other_root), "UNTRUSTED", None),
        ("open", "localhost", refused(Certificate("x", no_ca, names), no_ca), "UNTRUSTED", None),
        ("open", "localhost", refused(Certificate("x", root, names, usage=CLIENT)), "UNTRUSTED", None),
        ("open", "localhost", refused(Certificate("x", old_middle, names), old_middle), "EXPIRED", None),
        ("open", "localhost", refused(Certificate("x", root, names, days=(-9, -1))), "EXPIRED", None),
        ("open", "localhost", refused(Certificate("x", root, names, days=(1, 9))), "EXPIRED", None),
        ("open", "localhost", refused(Certificate("x", root, ["other.test", "localhost.test", "a.localhost", "*.localhost"])), "WRONG_NAME", None),
        ("open", "localhost", refused(Certificate("localhost", root)), "WRONG_NAME", None),
        ("open", "localhost", refused(Certificate("localhost", root, ["127.0.0.1"])), "WRONG_NAME", None),
        ("open", "127.0.0.1", refused(Certificate("127.0.0.1", root, ["127.0.0.1.test"])), "WRONG_NAME", None),
        ("open", "127.0.0.1", refused(Certificate("x", root, ["localhost", "127.0.0.2"])), "WRONG_NAME", None),
        ("open", "localhost", Server(context([good], ssl.TLSVersion.TLSv1, ssl.TLSVersion.TLSv1_1, "ALL:@SECLEVEL=0"), nothing), "BAD_TLS", None),
        ("open", "localhost", plain, "BAD_TLS", None),
        ("open", "localhost", Server(None, lambda c: c.recv(1000)), "RESET", None),
        ("slow", "localhost", Server(None, lambda c: time.sleep(2)), "TIMED_OUT", None),
        ("read", "localhost", by_hand(x, lambda a, b: [a, b]), "NONE first second " + cut, None),
        ("read", "localhost", by_hand(x, lambda a, b: [a, b[:-1]]), "NONE first " + cut, None),
        ("read", "localhost", by_hand(x, lambda a, b: [a, flip(b, 9)]), "NONE first BAD_TLS", None),
        ("read", "localhost", by_hand(x, lambda a, b: [b, a]), "NONE BAD_TLS", None),
        ("read", "localhost", by_hand(x, lambda a, b: [a, a]), "NONE first BAD_TLS", None),
        ("web", "localhost", pages, " NONE size NONE size NONE end NONE end RESET  %s NONE size NONE size NONE size" % ("NONE cut" if mac else "RESET "), None),
        ("talk", "localhost", Server(x, talk), " NONE HELLO NONE RESET 1000", [newest, b"hello"]),
        ("web", "localhost", refused(lonely), " UNTRUSTED " * 9, None),
        # Last, as SChannel tries only TLS 1.2 with a name that had nothing better.
        ("echo", "localhost", Server(older, echo), "NONE %d NONE" % BYTES, ["TLSv1.2", "end"]),
        ("finish", "localhost", Server(older, late), "NONE NONE", ["TLSv1.2", 3000000]),
        ("both", "localhost", Server(older, echo_now), "NONE 3000000 NONE", ["TLSv1.2", "end"]),
    ]
    if socket.has_ipv6:
        try:
            cases.append(("open", "::1", Server(x, nothing, socket.AF_INET6), "NONE", [newest, "end"]))
        except OSError:
            pass        # this computer has no IPv6

    roots = os.path.join(FOLDER.name, "roots.pem")
    with open(roots, "w") as f:
        f.write("Text around the certificates has no meaning.\n" + root.pem + "\n" + alone.pem)
    args = [roots]
    for what, name, server, _, _ in cases:
        args += [what, name, str(server.port)]
    r = subprocess.run(words + args, capture_output=True, timeout=100)
    time.sleep(0.2)
    problems = []
    if r.returncode or r.stderr:
        problems.append("exit code %d: %s" % (r.returncode, r.stderr.decode()[-1500:]))
    lines = r.stdout.decode().split("\n")
    for k, (what, name, server, said, saw) in enumerate(cases):
        line = lines[k].rstrip("\r") if k < len(lines) else "nothing"
        if line != said or (saw and server.seen != saw):
            problems.append("case %d, %s %s: %r, want %r; the server: %r" % (k, what, name, line, said, server.seen))
    # The end of the program right after a finish, with a close and without.
    for what in ("finish", "quit"):
        server = Server(x, late)
        q = subprocess.run(words + [roots, what, "localhost", str(server.port)], capture_output=True, timeout=100)
        time.sleep(1)       # the server may still read
        if q.stdout.strip() != b"NONE NONE" or q.returncode or server.seen != [newest, 3000000]:
            problems.append("%s: %r, exit code %d; the server: %r" % (what, q.stdout, q.returncode, server.seen))
    if first.name != "localhost" or by_address.name:
        problems.append("the names that the servers got: %r, %r" % (first.name, by_address.name))
    if pages.connections != 6:
        problems.append("%d connections for the requests" % pages.connections)
    for problem in problems[:20]:
        print(problem)
    if problems:
        sys.exit("%d problems" % len(problems))


if __name__ == "__main__":
    main()
