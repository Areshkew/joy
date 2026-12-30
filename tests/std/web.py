"""The other end of tests/std/web.joy (run_std's test_peer), for std/http.

The requests of BAD and GOOD are our own; many are for the ways in which HTTP Garden
(https://github.com/narfindustries/http-garden) found servers to disagree on where a
request ends, as those let one request hide in another.

Usage: web.py <the words that run web.joy's program>
Prints what is wrong, if anything, and exits with 1 then."""
import concurrent.futures
import gzip
import http.client
import http.cookiejar
import http.server
import random
import re
import socket
import socketserver
import subprocess
import sys
import threading
import time
import zlib

from ports import hold

problems = []


def check(what, got, want):
    if got != want:
        problems.append("%s: %.400r, want %.400r" % (what, got, want))


def exchange(port, data, pieces=None):
    """All that the server sends for data, until it closes the connection."""
    s = socket.create_connection(("127.0.0.1", port), 20)
    try:
        if pieces:
            for piece in pieces:
                s.sendall(piece)
                time.sleep(0.01)
        else:
            s.sendall(data)
        back = b""
        while True:
            piece = s.recv(65536)
            if not piece:
                return back
            back += piece
    except ConnectionError as e:
        return b"broken: %s" % str(e).encode()
    finally:
        s.close()


def answers(back):
    """The answers in back: (status, body) of each."""
    out = []
    while back:
        head, end, rest = back.partition(b"\r\n\r\n")
        if not end:
            return out + [("not an answer", back)]
        m = re.search(rb"\r\nContent-Length: (\d+)", head)
        n = int(m.group(1)) if m else 0
        out.append((int(head.split(b" ")[1]), rest[:n]))
        back = rest[n:]
    return out


H = b"GET / HTTP/1.1\r\nHost: a\r\n"
P = b"POST / HTTP/1.1\r\nHost: a\r\n"
C = P + b"Transfer-Encoding: chunked\r\n\r\n"
NEXT = b"GET /hidden HTTP/1.1\r\nHost: a\r\n\r\n"

# Each of these gets one answer with the status, and then the connection ends.
BAD = [(400, x) for x in [
    # sizes
    P + b"Content-Length: +5\r\n\r\n01234", P + b"Content-Length: -5\r\n\r\n01234",
    P + b"Content-Length: 0x5\r\n\r\n01234", P + b"Content-Length: 1_0\r\n\r\n0123456789",
    P + b"Content-Length: 5 5\r\n\r\n01234", P + b"Content-Length: 5,5\r\n\r\n01234",
    P + b"Content-Length: 5Z\r\n\r\n01234", P + b"Content-Length: \r\n\r\n" + NEXT,
    P + b"Content-Length:\r\nContent-Length: 33\r\n\r\n" + NEXT, P + b"Content-Length: 5.0\r\n\r\n01234",
    P + b"Content-Length: 0\r\nContent-Length: 33\r\n\r\n" + NEXT,
    P + b"Content-Length: 33\r\nContent-Length: 0\r\n\r\n" + NEXT,
    P + b"Content-Length: 5\r\nContent-Length: 5\r\n\r\n01234",
    P + b"Content-Length: 99999999999999999999\r\n\r\n01234",
    P + b"Content-Length: 18446744073709551621\r\n\r\n01234",
    P + b"Content-Length : 5\r\n\r\n01234", P + b"Content-Length\t: 5\r\n\r\n01234",
    P + b"Content-Length\x85: 5\r\n\r\n01234", P + b"Content-Length\xa0: 5\r\n\r\n01234",
    P + b"Content-Length\x00: 5\r\n\r\n01234", P + b"Content-Length: \x005\r\n\r\n01234",
    P + b"Content-Length 5\r\n\r\n01234", P + b" Content-Length: 5\r\n\r\n01234",
    P + b"X: y\r\n Content-Length: 5\r\n\r\n01234", P + b"Content-\r\nLength: 5\r\n\r\n01234",
    P + b"Content-Length: \xa05\r\n\r\n01234", P + b"Content-Length: \x0b5\r\n\r\n01234",
    # both ways to say where the body ends, or one of them twice
    P + b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n" + NEXT,
    P + b"Transfer-Encoding: chunked\r\nContent-Length: 5\r\n\r\n0\r\n\r\n" + NEXT,
    P + b"Transfer-Encoding: chunked\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n" + NEXT,
    P + b"Transfer-Encoding: chunked\r\nTransfer-Encoding: identity\r\n\r\n0\r\n\r\n" + NEXT,
    P + b"Transfer-Encoding : chunked\r\n\r\n0\r\n\r\n", P + b"Transfer-Encoding\r\n: chunked\r\n\r\n0\r\n\r\n",
    b"POST / HTTP/1.0\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n",
    # the size of a chunk
    C + b"0x5\r\n01234\r\n0\r\n\r\n", C + b"+5\r\n01234\r\n0\r\n\r\n", C + b"-5\r\n01234\r\n0\r\n\r\n",
    C + b"0_5\r\n01234\r\n0\r\n\r\n", C + b"5 5\r\n01234\r\n0\r\n\r\n", C + b" 5\r\n01234\r\n0\r\n\r\n",
    C + b"5 \r\n01234\r\n0\r\n\r\n", C + b"5\t\r\n01234\r\n0\r\n\r\n", C + b"5Z\r\n01234\r\n0\r\n\r\n",
    C + b"\r\n\r\n" + NEXT, C + b";a\r\n\r\n" + NEXT, C + b"Z\r\n\r\n" + NEXT,
    C + b"10000000000000005\r\n01234\r\n0\r\n\r\n", C + b"FFFFFFFFFFFFFFFF\r\n01234\r\n0\r\n\r\n",
    C + b"8000000000000000\r\n01234\r\n0\r\n\r\n",
    # the lines around chunks
    C + b"5\n01234\r\n0\r\n\r\n", C + b"5\r\n01234\n0\r\n\r\n", C + b"5\r\n01234\r\n0\n\r\n", C + b"5\r\n01234\r\n0\r\n\n",
    C + b"5\r01234\r\n0\r\n\r\n", C + b"5\r\r\n01234\r\n0\r\n\r\n", C + b"5\r\n012345\r\n0\r\n\r\n",
    C + b"5\r\n01234X\n0\r\n\r\n", C + b"5\r\n01234XX0\r\n\r\n", C + b"5\r\r;a\r\n01234\r\n0\r\n\r\n",
    C + b"5;a=b\r\rX\r\n01234\r\n0\r\n\r\n", C + b"5;a\x00\r\n01234\r\n0\r\n\r\n", C + b"5;a\nb\r\n01234\r\n0\r\n\r\n",
    C + b"0\r\nX:POST / HTTP/1.1\r\n\n", C + b"0\r\nno colon\r\n\r\n", C + b"0\r\na b: c\r\n\r\n", C + b"0\r\na: b\x00\r\n\r\n",
    C + b"0\r\n: b\r\n\r\n",
    # headers
    b"GET / HTTP/1.1\r\n\r\n", H + b"Host: b\r\n\r\n", H + b"Host: a\r\n\r\n",
    H + b": x\r\n\r\n", H + b":\r\n\r\n", H + b"no colon\r\n\r\n", H + b"a b: c\r\n\r\n", H + b"a\r\n\r\n",
    H + b"X: va\rlue\r\n\r\n", H + b"X: value\r\r\n\r\n", H + b"X: va\x00lue\r\n\r\n", H + b"X: value\x00\r\n\r\n",
    H + b"X: a\nY: b\r\n\r\n", H + b"X:\n\n" + NEXT, H + b"X: \x7f\r\n\r\n", H + b"X: \x01\r\n\r\n",
    H + b"X: a\r\n b\r\n\r\n", H + b"X: a\r\n\tb\r\n\r\n", H + b"\xefoo: bar\r\n\r\n", H + b"\r Z\r\n" + NEXT, H + b"\rZ" + NEXT,
    b"GET / HTTP/1.1\r\n Host: a\r\n\r\n", b"GET / HTTP/1.1\r\n\tHost: a\r\n\r\n", b"GET / HTTP/1.1\nHost: a\n\n",
    b"GET / HTTP/1.1\r\nHost: a\n\r\n", H + b"\n", b"GET / HTTP/1.1\r\nHost: a\r\nX: \r\n \r\n\r\n",
    ] + [H + b"X" + bytes([c]) + b": y\r\n\r\n" for c in b"\"(),/;<=>?@[\\]{}\x01\x08\x0b\x0c\x1f\x7f\x80\xff"] + [
    # the first line
    b"GET /\r\n\r\n", b"GET\r\n\r\n", b"GET / \r\n\r\n", b" GET / HTTP/1.1\r\nHost: a\r\n\r\n", b"GET  / HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /  HTTP/1.1\r\nHost: a\r\n\r\n", b"GET / HTTP/1.1 \r\nHost: a\r\n\r\n", b"GET /a b HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET\t/\tHTTP/1.1\r\nHost: a\r\n\r\n", b"GET /\x00 HTTP/1.1\r\nHost: a\r\n\r\n", b"GET /\x80 HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /#a HTTP/1.1\r\nHost: a\r\n\r\n", b"GET ! HTTP/1.1\r\nHost: a\r\n\r\n", b"GET a HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET * HTTP/1.1\r\nHost: a\r\n\r\n", b"GET http:// HTTP/1.1\r\nHost: a\r\n\r\n", b"GET ftp://a/ HTTP/1.1\r\nHost: a\r\n\r\n",
    b"G=\":<>(e),[T];?\" / HTTP/1.1\r\nHost: a\r\n\r\n", b"\x00 / HTTP/1.1\r\nHost: a\r\n\r\n", b"G\xc9T / HTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET / HTTP/1.32\r\nHost: a\r\n\r\n", b"GET / HTTP/11.1\r\nHost: a\r\n\r\n", b"GET / HTTP/1\r\nHost: a\r\n\r\n",
    b"GET / HTTP/1.x\r\nHost: a\r\n\r\n", b"GET / http/1.1\r\nHost: a\r\n\r\n", b"GET / HTTP 1.1\r\nHost: a\r\n\r\n",
    b"GET / HTTP/4294967295.255\r\nHost: a\r\n\r\n", b"GET / HTTP/\r\r1.1\r\nHost: a\r\n\r\n", b"GET /\nHTTP/1.1\r\nHost: a\r\n\r\n",
    b"GET /\r HTTP/1.1\r\nHost: a\r\n\r\n", b"GET / HTTP/1.1\r\rHost: a\r\n\r\n", b"\n\nGET / HTTP/1.1\r\nHost: a\r\n\r\n",
    b"\x16\x03\x01\x02\x00\x01\x00\x01\xfc\x03\x03\n" + bytes(50),
]] + [
    (505, b"GET / HTTP/2.0\r\nHost: a\r\n\r\n"), (505, b"GET / HTTP/1.2\r\nHost: a\r\n\r\n"), (505, b"GET / HTTP/0.9\r\nHost: a\r\n\r\n"),
    (505, b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n"),
    (501, P + b"Transfer-Encoding: blegh\r\n\r\n1\r\nZ\r\n0\r\n\r\n"), (501, P + b"Transfer-Encoding: ,chunked\r\n\r\n0\r\n\r\n"),
    (501, P + b"Transfer-Encoding: chunked,\r\n\r\n0\r\n\r\n"), (501, P + b"Transfer-Encoding: gzip, chunked\r\n\r\n0\r\n\r\n"),
    (501, P + b"Transfer-Encoding: \xffchunked\r\n\r\n0\r\n\r\n"), (501, P + b"Transfer-Encoding: \xa0chunked\xa0\r\n\r\n0\r\n\r\n"),
    (501, P + b"Transfer-Encoding: \"chunked\"\r\n\r\n0\r\n\r\n"), (501, P + b"Transfer-Encoding: chunked;a=b\r\n\r\n0\r\n\r\n"),
    (501, P + b"Transfer-Encoding: identity\r\n\r\n"), (501, P + b"Transfer-Encoding:\r\n\r\n"), (501, b"CONNECT a:80 HTTP/1.1\r\nHost: a:80\r\n\r\n"),
    # the limits
    (413, P + b"Content-Length: 1000001\r\n\r\n"), (413, P + b"Content-Length: 999999999999999999\r\n\r\n"), (413, C + b"F4241\r\n"),
    (413, C + b"7FFFFFFFFFFFFFF\r\n"), (413, C + b"1;" + b"a" * 5000 + b"\r\nx\r\n0\r\n\r\n"), (413, C + (b"1;" + b"a" * 4000 + b"\r\nx\r\n") * 20),
    (413, C + b"0\r\n" + b"X: y\r\n" * 300 + b"\r\n"),
    (431, H + b"X: " + b"a" * 70000 + b"\r\n\r\n"), (431, H + b"X: y\r\n" * 250 + b"\r\n"), (431, b"GET /" + b"a" * 70000 + b" HTTP/1.1\r\nHost: a\r\n\r\n"),
    (431, H + b"X: y\r\n" * 20000),
]


def summary(method, url, path, query, body, headers):
    text = "%s|%s|%s|%s|%d|%d\n" % (method, url, path, query, len(body), zlib.crc32(body))
    return (text + "".join("%s=%s\n" % h for h in headers)).encode("latin-1")


def good(port):
    """Requests that are right, though some look odd."""
    big = random.Random(1).randbytes(200000)
    a = ("Host", "a")
    te = ("Transfer-Encoding", "chunked")
    cases = [
        ("simple", H + b"\r\n", [summary("GET", "/", "/", "", b"", [a])]),
        ("a query", b"GET /x/%20y?a=1&b=?2 HTTP/1.1\r\nHost: a\r\n\r\n", [summary("GET", "/x/%20y?a=1&b=?2", "/x/%20y", "a=1&b=?2", b"", [a])]),
        ("a whole URL", b"GET http://b:80/x?y HTTP/1.1\r\nHost: a\r\n\r\n", [summary("GET", "http://b:80/x?y", "/x", "y", b"", [("Host", "b:80")])]),
        ("a URL with no path", b"GET HTTP://b?y HTTP/1.1\r\nHost: a\r\n\r\n", [summary("GET", "HTTP://b?y", "/", "y", b"", [("Host", "b")])]),
        ("OPTIONS *", b"OPTIONS * HTTP/1.1\r\nHost: a\r\n\r\n", [summary("OPTIONS", "*", "*", "", b"", [a])]),
        ("a method of its own", b"M-SEARCH / HTTP/1.1\r\nHost: a\r\n\r\n", [summary("M-SEARCH", "/", "/", "", b"", [a])]),
        ("an empty line before", b"\r\n\r\n" + H + b"\r\n", [summary("GET", "/", "/", "", b"", [a])]),
        ("an empty Host", b"GET / HTTP/1.1\r\nHost:\r\n\r\n", [summary("GET", "/", "/", "", b"", [("Host", "")])]),
        ("values", H + b"X:y\r\nX: \t a b\t \r\nY:\r\nZ: \xe9\r\n\r\n", [summary("GET", "/", "/", "", b"", [a, ("X", "y"), ("X", "a b"), ("Y", ""), ("Z", "\xe9")])]),
        ("a body", P + b"content-LENGTH: 0005\r\n\r\n01234", [summary("POST", "/", "/", "", b"01234", [a, ("content-LENGTH", "0005")])]),
        ("a body of a GET", H + b"Content-Length: 5\r\n\r\n01234", [summary("GET", "/", "/", "", b"01234", [a, ("Content-Length", "5")])]),
        ("a large body", P + b"Content-Length: 200000\r\n\r\n" + big, [summary("POST", "/", "/", "", big, [a, ("Content-Length", "200000")])]),
        ("chunks", C + b"5\r\n01234\r\n00A;x=\"y\" ; z\r\n0123456789\r\n000\r\nX: y\r\nZ:\r\n\r\n",
         [summary("POST", "/", "/", "", b"012340123456789", [a, te])]),
        ("CHUNKED", P + b"Transfer-Encoding: CHUNKED\r\n\r\n2 ;a\r\n\r\n\r\n0\r\n\r\n",
         [summary("POST", "/", "/", "", b"\r\n", [a, ("Transfer-Encoding", "CHUNKED")])]),
        ("large chunks", C + b"30d40\r\n" + big + b"\r\n1\r\nx\r\n0\r\n\r\n", [summary("POST", "/", "/", "", big + b"x", [a, te])]),
        ("three at once", P + b"Content-Length: 33\r\n\r\n" + NEXT + C + b"0\r\n\r\n" + H + b"\r\n",
         [summary("POST", "/", "/", "", NEXT, [a, ("Content-Length", "33")]), summary("POST", "/", "/", "", b"", [a, te]),
          summary("GET", "/", "/", "", b"", [a])]),
    ]
    for name, data, want in cases:
        # Then one that ends the connection.
        data += b"GET /last HTTP/1.1\r\nHost: a\r\nConnection: x, Close\r\n\r\n"
        want = [(200, w) for w in want] + [(200, summary("GET", "/last", "/last", "", b"", [a, ("Connection", "x, Close")]))]
        check(name, answers(exchange(port, data)), want)
        r = random.Random(name)
        cuts = sorted(r.sample(range(1, len(data)), 15)) if len(data) > 20 else []
        pieces = [data[i:j] for i, j in zip([0] + cuts, cuts + [len(data)])]
        check(name + ", in pieces", answers(exchange(port, None, pieces)), want)


def old_version(port):
    back = exchange(port, b"GET /a HTTP/1.0\r\n\r\n" + NEXT)
    check("HTTP/1.0", (answers(back), b"\r\nConnection: close\r\n" in back), ([(200, summary("GET", "/a", "/a", "", b"", []))], True))
    back = exchange(port, b"GET /a HTTP/1.0\r\nConnection: keep-alive\r\n\r\nGET /b HTTP/1.0\r\n\r\n")
    check("HTTP/1.0 with keep-alive", ([x[0] for x in answers(back)], back.count(b"\r\nConnection: keep-alive\r\n")), ([200, 200], 1))
    s = socket.create_connection(("127.0.0.1", port), 20)
    s.sendall(P + b"Expect: 100-continue\r\nContent-Length: 1\r\n\r\n")
    check("100-continue", s.recv(1000), b"HTTP/1.1 100 Continue\r\n\r\n")
    s.sendall(b"x")
    check("the answer after it", b"|1|" in s.recv(1000), True)
    s.close()
    check("nothing", exchange(port, b""), b"")          # after the time limit
    check("half a request", [x[0] for x in answers(exchange(port, H))], [408])
    check("half a body", [x[0] for x in answers(exchange(port, P + b"Content-Length: 9\r\n\r\nabc"))], [408])


def with_http_client(port, seed):
    r = random.Random(seed)
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    for k in range(60):
        body = r.randbytes(r.choice([0, 1, 100, 5000, 70000]))
        kind = r.randrange(6)
        if kind == 0:
            n = r.choice([0, 1, 32768, 32769, 500000])
            c.request("GET", "/big/%d" % n)
            a = c.getresponse()
            check("a body of %d" % n, a.read() == bytes(i % 251 for i in range(n)), True)
        elif kind == 1:
            c.request("HEAD", "/big/1000")
            a = c.getresponse()
            check("HEAD", (a.read(), a.getheader("Content-Length"), a.will_close), (b"", "1000", False))
        elif kind == 2:
            n = r.choice([204, 304, 404, 500, 299])
            c.request("GET", "/status/%d" % n)
            a = c.getresponse()
            check("status %d" % n, (a.status, a.read()), (n, b"" if n in (204, 304) else b"a body"))
        elif kind == 3:
            c.request("PUT", "/x", iter([body[:100], body[100:200], body[200:]]), {"X": "y"}, encode_chunked=True)
            a = c.getresponse()
            check("chunks of http.client", a.read().split(b"\n")[0], b"PUT|/x|/x||%d|%d" % (len(body), zlib.crc32(body)))
        elif kind == 4:
            c.request("GET", "/cookies?x=1&a+b=c%26+d&&e")
            a = c.getresponse()
            check("headers", (a.headers.get_all("Set-Cookie"), a.headers.get_all("X"), a.read()), (["a=1", "b=2"], ["2"], b"c& d"))
            check("the date", abs(time.time() - http.cookiejar.http2time(a.getheader("Date"))) < 5, True)
        else:
            c.request("POST", "/x?y", body)
            a = c.getresponse()
            check("a body of http.client", a.read().split(b"\n")[0], b"POST|/x?y|/x|y|%d|%d" % (len(body), zlib.crc32(body)))
    c.request("POST", "/bad", b"a\r\nEvil: 1")
    a = c.getresponse()
    check("a bad header of the handler", (a.status, a.getheader("Evil"), a.read()), (500, None, b""))
    c.request("GET", "/status/42")
    a = c.getresponse()
    check("a status that is none", (a.status, a.read()), (500, b""))
    c.close()


def start_server(words, ms):
    p = subprocess.Popen(words + ["serve", str(ms)], stdout=subprocess.PIPE)
    return p, int(p.stdout.readline())


def test_server(words):
    p, port = start_server(words, 1500)
    # On a busy machine a client may need longer than that between two requests or two pieces.
    patient, patient_port = start_server(words, 20000)
    with concurrent.futures.ThreadPoolExecutor(32) as pool:
        jobs = [pool.submit(with_http_client, patient_port, k) for k in range(8)]
        jobs += [pool.submit(good, patient_port), pool.submit(old_version, port)]
        bad = [(status, data, pool.submit(exchange, port, data)) for status, data in BAD]
        for status, data, job in bad:
            check("the status for %r" % data[:200], [x[0] for x in answers(job.result())], [status])
        for job in jobs:
            job.result()
    for p, port in (p, port), (patient, patient_port):
        exchange(port, b"GET /stop HTTP/1.0\r\n\r\n")
        check("the server's lines", p.stdout.read().split(), [b"no", b"error"])
        check("the server's exit code", p.wait(20), 0)


# --- The client ---

class Raw(socketserver.StreamRequestHandler):
    """Answers /<n> with the bytes of ANSWERS[n], and keeps the request."""

    def handle(self):
        self.server.connections += 1
        while True:
            head = b""
            while not head.endswith(b"\r\n\r\n"):
                line = self.rfile.readline()
                if not line:
                    return
                head += line
            m = re.search(rb"\r\nContent-Length: (\d+)", head)
            body = self.rfile.read(int(m.group(1))) if m else b""
            self.server.requests.append((head, body))
            n = int(re.match(rb"\S+ /(\d+)", head).group(1))
            data, close = self.server.answers[n]
            for piece in data if isinstance(data, list) else [data]:
                self.wfile.write(piece)
                time.sleep(0.02 if isinstance(data, list) else 0)
            if close == "wait":
                time.sleep(6)       # longer than the client waits
            if close:
                return


OK = b"HTTP/1.1 200 OK\r\n"
TEXT = b"The quick brown fox jumps over the lazy dog. " * 40
DEFLATE = zlib.compressobj(9, zlib.DEFLATED, -15)
RAW_DEFLATE = DEFLATE.compress(TEXT) + DEFLATE.flush()


def one(n):
    return b"Content-Length: %d\r\n" % n


# The answers of a raw server, whether it closes the connection then, and what the client
# must make of it: an error, or the status and the body.
CLIENT = [
    (OK + one(5) + b"\r\nhello", False, (200, b"hello")),
    (OK + b"\r\nuntil the end", True, (200, b"until the end")),
    (OK + b"Transfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n1;x\r\n!\r\n0\r\nA: b\r\n\r\n", False, (200, b"hello!")),
    ([OK[:7], OK[7:] + b"Transfer-Enc", b"oding: chunked\r\n\r\n5\r", b"\nhel", b"lo\r", b"\n0\r\n", b"\r\n"], False, (200, b"hello")),
    (b"HTTP/1.1 404\r\n" + one(2) + b"\r\nno", False, (404, b"no")),
    (b"HTTP/1.0 200 OK\r\n" + one(2) + b"\r\nhi", True, (200, b"hi")),
    (b"HTTP/1.1 204 No Content\r\n\r\n", False, (204, b"")),
    (b"HTTP/1.1 304 Not Modified\r\nContent-Length: 77\r\n\r\n", False, (304, b"")),
    (b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 103 Early Hints\r\nX: y\r\n\r\n" + OK + one(1) + b"\r\nx", False, (200, b"x")),
    (OK + b"X: a\r\n  b\r\n\tc\r\n" + one(1) + b"\r\nx", False, (200, b"x")),
    (OK + b"Content-Encoding: gzip\r\n" + one(len(gzip.compress(TEXT))) + b"\r\n" + gzip.compress(TEXT), False, (200, TEXT)),
    (OK + b"Content-Encoding: deflate\r\n\r\n" + zlib.compress(TEXT), True, (200, TEXT)),
    (OK + b"Content-Encoding: deflate\r\n\r\n" + RAW_DEFLATE, True, (200, TEXT)),
    (OK + b"Content-Encoding: br\r\n\r\nabc", True, (200, b"abc")),
    (OK + b"Content-Encoding: gzip\r\n" + one(0) + b"\r\n", False, (200, b"")),
    (OK + b"Content-Encoding: gzip\r\n\r\nabc", True, "BAD_ANSWER"),
    (OK + b"Content-Encoding: gzip\r\n\r\n" + gzip.compress(bytes(1000001)), True, "TOO_LONG"),
    (OK + one(1000001) + b"\r\n", True, "TOO_LONG"),
    (OK + b"\r\n" + bytes(1000001), True, "TOO_LONG"),
    (OK + b"X: " + b"a" * 70000 + b"\r\n\r\n", True, "TOO_LONG"),
    (OK + one(9) + b"\r\nhello", True, "RESET"),
    (OK + b"Transfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n", True, "RESET"),
    (OK + b"X: y", True, "RESET"),
    (b"", True, "RESET"),
    (OK + one(9) + b"\r\nhello", "wait", "TIMED_OUT"),
    (b"", "wait", "TIMED_OUT"),
    (b"hello\r\n\r\n", True, "BAD_ANSWER"), (b"HTTP/2 200 OK\r\n\r\n", True, "BAD_ANSWER"), (b"HTTP/1.1 20 OK\r\n\r\n", True, "BAD_ANSWER"),
    (b"HTTP/1.1 2000 OK\r\n\r\n", True, "BAD_ANSWER"), (b"HTTP/1.1  200 OK\r\n\r\n", True, "BAD_ANSWER"), (b"HTTP/1.1 101 X\r\n\r\n", True, "BAD_ANSWER"),
    (OK + one(5) + one(5) + b"\r\nhello", True, "BAD_ANSWER"), (OK + b"Content-Length: +5\r\n\r\nhello", True, "BAD_ANSWER"),
    (OK + one(5) + b"Transfer-Encoding: chunked\r\n\r\n0\r\n\r\n", True, "BAD_ANSWER"), (OK + b"Transfer-Encoding: gzip\r\n\r\nx", True, "BAD_ANSWER"),
    (OK + b"Transfer-Encoding: chunked\r\n\r\nhello\r\n", True, "BAD_ANSWER"), (OK + b" X: y\r\n\r\n", True, "BAD_ANSWER"),
    (OK + b"X : y\r\n\r\n", True, "BAD_ANSWER"), (b"HTTP/1.1 200 OK\nX: y\n\n", True, "BAD_ANSWER"), (OK + b"X: a\x00b\r\n\r\n", True, "BAD_ANSWER"),
    (b"HTTP/1.1 100 Continue\r\n\r\n" * 200, True, "BAD_ANSWER"),
]


def raw_server(answers):
    class Server(socketserver.ThreadingTCPServer):
        daemon_threads = True
        request_queue_size = 100
    s = Server(("127.0.0.1", 0), Raw)
    s.answers, s.requests, s.connections = answers, [], 0
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, "http://127.0.0.1:%d" % s.server_address[1]


def fetch(words, ms, lines):
    p = subprocess.run(words + ["fetch", str(ms)], input="".join("\t".join(line) + "\n" for line in lines).encode(), capture_output=True, timeout=100)
    check("the client's exit code", (p.returncode, p.stderr[-600:]), (0, b""))
    return [line.split("|") for line in p.stdout.decode("latin-1").split("\n")[:-1]]


def test_client(words):
    s, url = raw_server([(data, close) for data, close, want in CLIENT])
    # A slow machine may need more than a second for an answer in pieces.
    out = fetch(words, 3000, [("GET", "%s/%d" % (url, n), "") for n in range(len(CLIENT))])
    for n, ((data, close, want), got) in enumerate(zip(CLIENT, out)):
        if not isinstance(want, str):
            want = ["NONE", str(want[0]), "%s/%d" % (url, n), str(len(want[1])), str(zlib.crc32(want[1]))]
            got = got[:5]
        else:
            got = got[0]
        check("answer %.100r" % (data,), got, want)
    check("a value on three lines", out[9][5], "X=a    b  \tc")
    check("the answers", len(out), len(CLIENT))
    s.shutdown()

    # Redirects, and what a second server gets to know.
    other, other_url = raw_server([(OK + one(2) + b"\r\nhi", False)])
    move = lambda status, place: (b"HTTP/1.1 %d Moved\r\nLocation: %s\r\n" % (status, place.encode()) + one(3) + b"\r\nold", False)
    s, url = raw_server([
        (OK + one(2) + b"\r\nhi", False), move(302, "/0"), move(301, "1"), move(303, "0?x#y"), move(307, "./0"), move(308, "//127.0.0.1/../0"),
        move(302, other_url + "/0"), move(302, "7"), move(302, "http://[/"), move(302, "wss://127.0.0.1/"), move(302, "ftp://a/"),
        (b"HTTP/1.1 302 Moved\r\n" + one(0) + b"\r\n", False), (b"HTTP/1.1 303 X\r\nLocation: 0\r\n\r\n", True)])
    port = url.rsplit(":", 1)[1]
    s.answers[5] = move(308, "//127.0.0.1:%s/../0" % port)
    secret = ["Authorization: secret", "Cookie: a=b", "X: y"]
    lines = [("POST", url + "/1", "body"), ("POST", url + "/2", "body"), ("PUT", url + "/3", "body"), ("POST", url + "/4", "body"),
             ("PUT", url + "/5", "body"), ("GET", url + "/6", *secret, ""), ("GET", url + "/1", *secret, ""), ("GET", url + "/7", ""),
             ("GET", url + "/8", ""), ("GET", url + "/9", ""), ("GET", url + "/10", ""), ("GET", url + "/11", ""), ("HEAD", url + "/1", ""),
             ("GET", url.replace("//", "//me:p%40ss@") + "/0", ""), ("GET", url + "/0", "Host: evil", "Content-Length: 5", "User-Agent: me", ""),
             ("GET", url + "/0", "X: a\rb", ""), ("GET", url + "/0", "a b: c", ""), ("G T", url + "/0", ""), ("GET", "ftp://a/", ""), ("GET", "/0", ""),
             ("GET", url + "/0?a b#c", "")]
    out = fetch(words, 10000, lines)
    ok = ["NONE", "200", url + "/0", "2"]
    want = [ok, ok, ["NONE", "200", url + "/0?x#y", "2"], ok, ok, ["NONE", "200", other_url + "/0", "2"], ok, ["TOO_MANY_REDIRECTS", "0", "", "0"],
            ["BAD_ANSWER", "0", "", "0"], ["BAD_URL", "0", "", "0"], ["BAD_ANSWER", "0", "", "0"], ["NONE", "302", url + "/11", "0"],
            ["NONE", "200", url + "/0", "0"], ["NONE", "200", url.replace("//", "//me:p%40ss@") + "/0", "2"], ok, ["BAD_REQUEST", "0", "", "0"],
            ["BAD_REQUEST", "0", "", "0"], ["BAD_REQUEST", "0", "", "0"], ["BAD_URL", "0", "", "0"], ["BAD_URL", "0", "", "0"],
            ["NONE", "200", url + "/0?a%20b#c", "2"]]
    check("redirects", [x[:4] for x in out], want)
    seen = [(h.split(b"\r\n")[0].decode(), b) for h, b in s.requests]
    check("the requests", [x for x in seen if "/7" not in x[0]], [
        ("POST /1 HTTP/1.1", b"body"), ("GET /0 HTTP/1.1", b""), ("POST /2 HTTP/1.1", b"body"), ("GET /1 HTTP/1.1", b""), ("GET /0 HTTP/1.1", b""),
        ("PUT /3 HTTP/1.1", b"body"), ("GET /0?x HTTP/1.1", b""), ("POST /4 HTTP/1.1", b"body"), ("POST /0 HTTP/1.1", b"body"),
        ("PUT /5 HTTP/1.1", b"body"), ("PUT /0 HTTP/1.1", b"body"), ("GET /6 HTTP/1.1", b""), ("GET /1 HTTP/1.1", b""), ("GET /0 HTTP/1.1", b""),
        ("GET /8 HTTP/1.1", b""), ("GET /9 HTTP/1.1", b""), ("GET /10 HTTP/1.1", b""), ("GET /11 HTTP/1.1", b""), ("HEAD /1 HTTP/1.1", b""),
        ("HEAD /0 HTTP/1.1", b""), ("GET /0 HTTP/1.1", b""), ("GET /0 HTTP/1.1", b""), ("GET /0?a%20b HTTP/1.1", b"")])
    check("one connection for all", s.connections < 5, True)
    text = b"".join(h for h, b in other.requests)
    check("a secret for another server", (b"secret" in text, b"Cookie" in text, b"X: y" in text), (False, False, True))
    text = b"".join(h for h, b in s.requests)
    check("the headers", (text.count(b"secret"), b"Authorization: Basic bWU6cEBzcw==\r\n" in text, b"evil" in text, b"User-Agent: me\r\n" in text,
                          b"Host: 127.0.0.1:" + port.encode() in text), (3, True, False, True, True))
    s.shutdown()
    other.shutdown()

    # A server that closes a connection after its answer, but does not say so.
    s, url = raw_server([(OK + one(2) + b"\r\nhi", True), (OK + one(2) + b"\r\nhixx", False)])
    out = fetch(words, 5000, [("GET", url + "/0", ""), ("GET", url + "/0", ""), ("wait",), ("POST", url + "/0", "x"), ("GET", url + "/1", ""), ("GET", url + "/0", "")])
    check("closed connections", [x[:4] for x in out], [["NONE", "200", "%s/%d" % (url, n), "2"] for n in (0, 0, 0, 1, 0)])
    s.shutdown()

    # The server of Python.
    s, held = hold(lambda port: http.server.ThreadingHTTPServer(("127.0.0.1", port), Files))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = "http://localhost:%d" % s.server_address[1]
    out = fetch(words, 10000, [("GET", "%s/%d" % (url, k * 7000), "") for k in range(50)])
    check("http.server", [x[:5] for x in out], [["NONE", "200", "%s/%d" % (url, k * 7000), str(k * 7000), str(zlib.crc32(bytes(k * 7000)))] for k in range(50)])
    s.shutdown()


class Files(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        n = int(self.path[1:])
        self.send_response(200)
        self.send_header("Content-Length", str(n))
        self.end_headers()
        self.wfile.write(bytes(n))

    def log_message(self, *args):
        pass


def main():
    words = sys.argv[1:]
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for job in [pool.submit(test_server, words), pool.submit(test_client, words)]:
            job.result()
    for problem in problems[:20]:
        print(problem)
    if problems:
        sys.exit("%d problems" % len(problems))


if __name__ == "__main__":
    main()
