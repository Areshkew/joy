"""The other end of tests/std/host.joy (run_std's test_peer), for a server with std/tls:
clients of Python, with certificates of certs.py.

Usage: host.py <the words that run host.joy's program>
Prints what is wrong, if anything, and exits with 1 then."""
import base64
import hashlib
import http.client
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import warnings

from certs import Certificate

MANY = 3000000
PATTERN = bytes(k * 7 % 251 for k in range(251 * 40)) * (MANY // (251 * 40) + 1)
warnings.simplefilter("ignore", DeprecationWarning)     # for the old versions of TLS
FOLDER = tempfile.TemporaryDirectory()
problems = []


def check(what, got, want):
    if got != want:
        problems.append("%s: %.300r, want %.300r" % (what, got, want))


def write(name, text):
    path = os.path.join(FOLDER.name, name)
    with open(path, "w") as f:
        f.write(text)
    return path


def trusting(root):
    x = ssl.create_default_context(cadata=root.pem)
    # The LibreSSL of macOS refuses a client that names more than 32 of these. OpenSSL 4.1 does.
    # The name is that of OpenSSL: what a server may sign with.
    if sys.platform == "darwin" and hasattr(x, "set_server_sigalgs"):
        x.set_server_sigalgs("ecdsa_secp256r1_sha256:rsa_pss_rsae_sha256:rsa_pkcs1_sha256")
    return x


def client(root, version=None):
    x = trusting(root)
    if version:
        x.minimum_version = x.maximum_version = version
    return x


def connect(port, x=None, session=None):
    c = socket.create_connection(("127.0.0.1", port), 20)
    c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    if x:
        c = x.wrap_socket(c, server_hostname="localhost", session=session, suppress_ragged_eofs=False)
    return c


def read(c, n=1 << 60):
    """n bytes, or all until the end; and what ended it."""
    data = b""
    try:
        while len(data) < n:
            piece = c.recv(min(65536, n - len(data)))
            if not piece:
                return data, "end"
            data += piece
    except OSError as e:
        return data, type(e).__name__
    return data, ""


def finish(c):
    """Says that nothing more comes, and waits until the server says it too."""
    try:
        c.unwrap().close()
        return "end"
    except OSError as e:
        c.close()
        return type(e).__name__


def talk(port, x, line, name):
    """All that a client can do, one connection after the other."""
    c = connect(port, x)
    check("the version", c.version(), name)
    c.sendall(b"e")
    for size in (1, 100, 16384, 16385, 200000):
        c.sendall(PATTERN[:size])
        check("%s, echo of %d" % (name, size), read(c, size)[0] == PATTERN[:size], True)
    check(name + ", the end after echo", finish(c), "end")
    check(name + ", echo", line(), "NONE %d NONE" % 232870)

    c = connect(port, x)
    c.sendall(b"c")
    check(name + ", bye", read(c), (b"bye", "end"))
    c.close()
    check(name + ", bye", line(), "NONE")

    c = connect(port, x)
    c.sendall(b"f")
    time.sleep(0.2)
    data, end = read(c)
    check(name + ", many bytes", (data == PATTERN[:MANY], end), (True, "end"))
    finish(c)
    check(name + ", finish", line(), "NONE NONE")

    if sys.platform == "linux":
        c = connect(port, x)
        c.sendall(b"l")
        c.sendall(b"x")
        check(name + ", a receive that cannot send", line(), "NONE 1 NONE")
        # Not as TLS: that would break off at the bytes that are missing.
        with socket.socket(fileno=c.detach()) as raw:
            read(raw)
        check(name + ", the send after it", line(), "TIMED_OUT")

    c = connect(port, x)
    c.sendall(b"b")
    c.settimeout(None)
    got, sent = b"", 0
    c.setblocking(False)
    while len(got) < MANY or sent < MANY:
        moved = False
        try:
            piece = c.recv(65536)
            got += piece
            moved = True
        except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
            pass
        if sent < MANY:
            try:
                sent += c.send(PATTERN[sent:min(sent + 16384, MANY)])
                moved = True
            except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
                pass
        if not moved:
            time.sleep(0.001)
    c.setblocking(True)
    c.settimeout(20)
    check(name + ", both", got == PATTERN[:MANY], True)
    finish(c)
    check(name + ", both", line(), "NONE true %d NONE" % MANY)


def by_hand(port, x, change):
    """A client that changes its bytes after the handshake."""
    given, out = ssl.MemoryBIO(), ssl.MemoryBIO()
    c = connect(port)
    t = x.wrap_bio(given, out, server_hostname="localhost")
    while True:
        try:
            t.do_handshake()
            break
        except ssl.SSLWantReadError:
            c.sendall(out.read())
            given.write(c.recv(65536))
    c.sendall(out.read())
    t.write(b"e")
    first = out.read()
    t.write(PATTERN[:50])
    c.sendall(change(first, out.read()))
    c.shutdown(socket.SHUT_WR)
    read(c)
    c.close()


def flip(data, k):
    return data[:k] + bytes([data[k] ^ 1]) + data[k + 1:]


def broken(port, short, x, root, line):
    """Clients that the server has to refuse, or that break the connection."""
    by_hand(port, x, lambda a, b: a + b)
    check("no end from the client", line(), "NONE 50 RESET")
    by_hand(port, x, lambda a, b: a + b[:-1])
    check("a cut record", line(), "NONE 0 RESET")
    by_hand(port, x, lambda a, b: a + flip(b, 20))
    check("a changed record", line(), "NONE 0 BAD_TLS")
    by_hand(port, x, lambda a, b: a + a)
    check("a record twice", line(), "NONE 0 BAD_TLS")
    old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    old.check_hostname, old.verify_mode = False, ssl.CERT_NONE
    old.set_ciphers("ALL:@SECLEVEL=0")
    old.minimum_version, old.maximum_version = ssl.TLSVersion.TLSv1, ssl.TLSVersion.TLSv1_1
    try:
        connect(port, old).close()
        problems.append("TLS 1.1 works")
    except OSError:
        pass
    check("TLS 1.1", line(), "BAD_TLS")
    c = connect(port)
    c.sendall(b"GET / HTTP/1.1\r\nHost: a\r\n\r\n")
    read(c)
    c.close()
    check("no TLS", line(), "BAD_TLS")
    connect(port).close()
    check("nothing", line(), "RESET")
    c = connect(short)
    c.sendall(b"\x16\x03\x01")
    check("a client that is slow", line(), "TIMED_OUT")
    c.close()
    try:
        connect(port, trusting(Certificate("other", ca=True))).close()
        problems.append("a client trusts the server without a reason")
    except ssl.SSLCertVerificationError:
        pass
    # With TLS 1.3 the server is done before the client says that.
    if line() not in ("BAD_TLS", "NONE BAD_TLS", "RESET", "NONE RESET"):
        problems.append("a client that does not trust the server")


def request(c, path, body=None, more=""):
    text = "%s %s HTTP/1.1\r\nHost: localhost\r\n%s" % ("GET" if body is None else "POST", path, more)
    if body is not None:
        text += "Content-Length: %d\r\n" % len(body)
    c.sendall(text.encode() + b"\r\n" + (body or b""))


def answer(c, rest=b""):
    """The next answer: its body, and what came after it."""
    while b"\r\n\r\n" not in rest:
        piece = c.recv(65536)
        if not piece:
            return None, rest
        rest += piece
    head, _, rest = rest.partition(b"\r\n\r\n")
    size = [int(h.split(b":")[1]) for h in head.split(b"\r\n") if h.lower().startswith(b"content-length:")][0]
    parts = [rest]
    n = len(rest)
    while n < size:
        parts.append(c.recv(65536))
        if not parts[-1]:
            break
        n += len(parts[-1])
    data = b"".join(parts)
    return data[:size], data[size:]


def websocket(port, x, path):
    c = connect(port, x)
    key = base64.b64encode(b"0123456789abcdef").decode()
    request(c, path, more="Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
            "Origin: https://localhost\r\nSec-WebSocket-Key: %s\r\n" % key)
    head = b""
    while b"\r\n\r\n" not in head:
        head += c.recv(1)
    check("wss", head.split()[1], b"101")
    return c


def web(port, x, second):
    """Requests to the server of std/http."""
    c = connect(port, x)
    for path in ("/one", "/medium", "/two", "/large", "/three"):
        request(c, path)
        body, rest = answer(c)
        want = {"/medium": PATTERN[:200000], "/large": PATTERN[:MANY]}.get(path, path.encode())
        check("https " + path, (body == want, rest), (True, b""))
    body = PATTERN[:1000000]
    request(c, "/", body)
    check("https, a large request", answer(c)[0] == body, True)
    # Several requests in one record, and one in many.
    c.sendall(b"".join(b"GET /%d HTTP/1.1\r\nHost: a\r\n\r\n" % k for k in range(20)))
    rest, bodies = b"", []
    for k in range(20):
        body, rest = answer(c, rest)
        bodies.append(body)
    check("https, 20 requests at once", bodies, [b"/%d" % k for k in range(20)])
    for b in b"GET /slow HTTP/1.1\r\nHost: a\r\n\r\n":
        c.sendall(bytes([b]))
    check("https, a byte at a time", answer(c)[0], b"/slow")
    request(c, "/last", more="Connection: close\r\n")
    check("https, the last one", answer(c)[0], b"/last")
    check("https, the end", read(c), (b"", "end"))
    c.close()

    # A client that takes its answer late, and one that goes away before.
    c, away = connect(port, x), connect(port, x)
    request(c, "/large")
    request(away, "/large")
    time.sleep(0.5)
    away.close()
    check("https, a late client", answer(c)[0] == PATTERN[:MANY], True)
    request(c, "/again")
    check("https, after it", answer(c)[0], b"/again")
    c.close()

    # More connections than threads, and clients that stop in the handshake.
    stuck = [connect(port) for _ in range(50)]
    for s in stuck[:25]:
        s.sendall(b"\x16\x03\x01\x02\x00")
    # Each one asks at once: on a slow machine 100 handshakes take more than the 2 seconds
    # after which the server ends an idle connection.
    many = []
    for _ in range(100):
        many.append(connect(port, x))
        request(many[-1], "/many")
    check("https, 100 connections", {answer(c)[0] for c in many}, {b"/many"})
    check("https, a time limit", read(stuck[0])[0] + read(stuck[49])[0], b"")
    # An idle connection ends after 2 seconds, and TLS says so.
    check("https, idle", read(many[0]), (b"", "end"))
    for c in stuck + many:
        c.close()

    c = websocket(port, x, "/talk")
    for text in (b"hello", b"again"):
        c.sendall(bytes([0x81, 0x85, 0, 0, 0, 0]) + text)
        check("wss, a message", read(c, 7)[0], b"\x81\x05" + text)
    c.sendall(b"\x88\x82\0\0\0\0\x03\xe8")
    check("wss, the end", read(c), (b"\x88\x02\x03\xe8", "end"))
    finish(c)

    # A client that takes its bytes late, while the server waits for the rest of a frame.
    c = websocket(port, x, "/much")
    c.sendall(b"\x81\x85\0\0\0\0he")
    time.sleep(0.5)
    c.sendall(b"llo")
    data, end = read(c)
    message = b"\x82\x7f" + MANY.to_bytes(8, "big") + PATTERN[:MANY]
    check("wss, a late client", (len(data), data.count(message), b"\x81\x05hello" in data, end),
          (7 * len(message) + 11, 7, True, "end"))
    finish(c)

    c = connect(port)
    request(c, "/plain")
    check("http to https", b"200" in read(c)[0], False)
    c.close()

    # Another certificate while the server runs. The connections that are there stay.
    c = connect(port, x)
    request(c, "/bad")
    check("https, a bad certificate", answer(c)[0], b"certificate and key that are damaged or no pair")
    request(c, "/renew")
    check("https, a new certificate", answer(c)[0], b"no error")
    d = connect(port, x)
    check("https, the certificate now", d.getpeercert(True), second.der)
    for one in (c, d):
        request(one, "/after")
        check("https, after a new certificate", answer(one)[0], b"/after")
        one.close()
    stop(port, x)


def stop(port, x):
    h = http.client.HTTPSConnection("localhost", port, context=x, timeout=20)
    h.request("GET", "/stop")
    check("https, stop", h.getresponse().read(), b"/stop")
    h.close()


def main():
    words = sys.argv[1:]
    root = Certificate("root", ca=True)
    middle = Certificate("middle", root, ca=True)
    names = ["localhost", "127.0.0.1"]
    good = Certificate("good", middle, names)
    other = Certificate("other", root, names)
    rsa = Certificate("rsa", root, names, rsa=True)
    chain = good.pem + middle.pem
    x = client(root)
    pairs = [
        # The certificates and the key, and what load_identity says.
        (chain, good.key, "NONE"),
        ("Text before.\n" + other.pem, other.key8, "NONE"),
        (rsa.pem, rsa.key, "NONE"),
        (rsa.pem, rsa.key8, "NONE"),
        (good.pem, other.key, "BAD_CERTIFICATE"),
        (rsa.pem, good.key8, "BAD_CERTIFICATE"),
        (good.pem, "", "BAD_CERTIFICATE"),
        ("", good.key, "BAD_CERTIFICATE"),
        (good.pem, good.key.replace("M", "N", 1), "BAD_CERTIFICATE"),
        (good.pem.replace("M", "N", 1), good.key, "BAD_CERTIFICATE"),
        (chain, good.key, "NONE"),      # the one with a short time limit
    ]
    args = []
    for k, (certificates, key, _) in enumerate(pairs):
        args += [write("%d.pem" % k, certificates), write("%d.key" % k, key)]
    p = subprocess.Popen(words + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def line():
        return p.stdout.readline().decode().rstrip("\r\n")

    ports = []
    for k, (_, _, want) in enumerate(pairs):
        said, _, port = line().partition(" ")
        check("load_identity %d" % k, said, want)
        ports.append(int(port or 0))
    said, _, port = line().partition(" ")
    check("use_https", said, "NONE")
    if not problems:
        try:
            newest = "TLSv1.3"
            if sys.platform == "win32" and sys.getwindowsversion().build < 20348:
                newest = "TLSv1.2"
            talk(ports[0], x, line, newest)
            talk(ports[0], client(root, ssl.TLSVersion.TLSv1_2), line, "TLSv1.2")
            for k in (1, 2, 3):
                c = connect(ports[k], x)
                c.sendall(b"c")
                check("identity %d" % k, read(c), (b"bye", "end"))
                c.close()
                check("identity %d" % k, line(), "NONE")
            broken(ports[0], ports[-1], x, root, line)
            web(int(port), x, other)
            check("a second start without use_https", line(), "BAD_CERTIFICATE")
            said, _, port = line().partition(" ")
            check("a second start", said, "NONE")
            stop(int(port), x)
            check("the exit code", p.wait(20), 0)
        except (OSError, subprocess.TimeoutExpired) as e:
            problems.append("%s: %s, line %d" % (type(e).__name__, e, e.__traceback__.tb_next.tb_lineno))
    p.kill()
    rest, errors = (text.decode() for text in p.communicate())
    if problems and rest:
        problems.append("the server said: " + rest[-300:])
    if sys.platform == "win32":
        # The chain must not come from the store of Windows: SChannel sees late what is new in it.
        words = ["certutil", "-user", "-store", "CA", hashlib.sha1(middle.der).hexdigest()]
        check("the store has the certificate", subprocess.run(words, capture_output=True).returncode == 0, False)
    if errors:
        problems.append(errors[-1500:])
    for problem in problems[:20]:
        print(problem)
    if problems:
        sys.exit("%d problems" % len(problems))


if __name__ == "__main__":
    main()
