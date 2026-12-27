"""Certificates for the tests of std/tls, made new for each run: with keys on the
curve P-256, or of RSA for a server, signed with ECDSA and SHA-256 (RFC 5280, RFC 5480, RFC 5915,
RFC 8017). Python has
nothing for this, and a file with certificates would not stay valid. The keys come from
a random number generator that is not for secrets, so they are for tests only."""

import base64
import datetime
import hashlib
import ipaddress
import random

P = 2**256 - 2**224 + 2**192 + 2**96 - 1
N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
G = (0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
     0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)


def add(a, b):
    """The sum of two points of the curve; None is the zero point."""
    if a is None or b is None:
        return a or b
    if a[0] == b[0]:
        if (a[1] + b[1]) % P == 0:
            return None
        m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, P) % P
    else:
        m = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (m * m - a[0] - b[0]) % P
    return x, (m * (a[0] - x) - a[1]) % P


def times(k, point):
    out = None
    while k:
        if k & 1:
            out = add(out, point)
        point = add(point, point)
        k >>= 1
    return out


# --- DER ---

def der(tag, *parts):
    data = b"".join(parts)
    size = bytes([len(data)]) if len(data) < 128 else (
        lambda n: bytes([128 + len(n)]) + n)(len(data).to_bytes((len(data).bit_length() + 7) // 8, "big"))
    return bytes([tag]) + size + data


def seq(*parts):
    return der(0x30, *parts)


def integer(n):
    return der(2, n.to_bytes(n.bit_length() // 8 + 1, "big"))


def oid(text):
    numbers = [int(x) for x in text.split(".")]
    out = b""
    for n in [40 * numbers[0] + numbers[1]] + numbers[2:]:
        part = [n & 127]
        while n > 127:
            n >>= 7
            part.append(n & 127 | 128)
        out += bytes(reversed(part))
    return der(6, out)


def bits(data):
    return der(3, b"\0", data)


def moment(t):
    """A time: with two digits for the year before 2050."""
    if t.year < 2050:
        return der(0x17, t.strftime("%y%m%d%H%M%SZ").encode())
    return der(0x18, t.strftime("%Y%m%d%H%M%SZ").encode())


def name(text):
    return seq(der(0x31, seq(oid("2.5.4.3"), der(12, text.encode()))))


def extension(number, critical, data):
    return seq(oid(number), *([der(1, b"\xff")] if critical else []), der(4, data))


def pem(kind, data):
    text = base64.b64encode(data).decode()
    lines = [text[k:k + 64] for k in range(0, len(text), 64)]
    return "-----BEGIN %s-----\n%s\n-----END %s-----\n" % (kind, "\n".join(lines), kind)


CURVE = seq(oid("1.2.840.10045.2.1"), oid("1.2.840.10045.3.1.7"))
ECDSA = seq(oid("1.2.840.10045.4.3.2"))
SERVER = "1.3.6.1.5.5.7.3.1"
CLIENT = "1.3.6.1.5.5.7.3.2"


def prime():
    """A prime number of 1024 bits, the first two set."""
    r = random.SystemRandom()
    small = [n for n in range(3, 2000, 2) if all(n % k for k in range(3, int(n**0.5) + 1, 2))]
    while True:
        n = r.getrandbits(1024) | 3 << 1022 | 1
        if n % 65537 != 1 and all(n % k for k in small) and all(
                pow(a, n >> 1, n) in (1, n - 1) for a in (2, 3, 5, 7, 11, 13, 17, 19)):
            return n


class Certificate:
    """A key and its certificate, signed by issuer, or by itself for None. names are the
    names and addresses of a server; days says from and to when it is valid, from now. The key
    is there as key, and as key8 in the form PKCS #8."""

    def __init__(self, subject, issuer=None, names=(), ca=False, days=(-1, 90), usage=SERVER, rsa=False):
        r = random.SystemRandom()
        self.subject = subject
        self.secret = r.randrange(1, N)
        x, y = times(self.secret, G)
        self.point = b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")
        kind, public = CURVE, self.point
        secret = seq(integer(1), der(4, self.secret.to_bytes(32, "big")),
                     der(0xA0, oid("1.2.840.10045.3.1.7")), der(0xA1, bits(self.point)))
        if rsa:
            p, q = prime(), prime()
            d = pow(65537, -1, (p - 1) * (q - 1))
            kind, public = seq(oid("1.2.840.113549.1.1.1"), der(5)), seq(integer(p * q), integer(65537))
            secret = seq(*map(integer, (0, p * q, 65537, d, p, q, d % (p - 1), d % (q - 1), pow(q, -1, p))))
        self.key = pem("RSA PRIVATE KEY" if rsa else "EC PRIVATE KEY", secret)
        self.key8 = pem("PRIVATE KEY", seq(integer(0), kind, der(4, secret)))
        self.id = hashlib.sha1(self.point).digest()
        by = issuer or self
        now = datetime.datetime.now(datetime.timezone.utc)
        extensions = [extension("2.5.29.14", False, der(4, self.id)),
                      extension("2.5.29.35", False, seq(der(0x80, by.id))),
                      extension("2.5.29.19", True, seq(der(1, b"\xff")) if ca else seq()),
                      extension("2.5.29.15", True, der(3, b"\x01\x06") if ca else der(3, b"\x07\x80"))]
        if not ca:
            extensions.append(extension("2.5.29.37", False, seq(oid(usage))))
        if names:
            extensions.append(extension("2.5.29.17", False, seq(*(self.san(n) for n in names))))
        body = seq(der(0xA0, integer(2)), integer(r.randrange(1 << 64, 1 << 120)), ECDSA, name(by.subject),
                   seq(*(moment(now + datetime.timedelta(days=d)) for d in days)), name(subject),
                   seq(kind, bits(public)), der(0xA3, seq(*extensions)))
        self.der = seq(body, ECDSA, bits(by.sign(body)))
        self.pem = pem("CERTIFICATE", self.der)

    @staticmethod
    def san(text):
        try:
            return der(0x87, ipaddress.ip_address(text).packed)
        except ValueError:
            return der(0x82, text.encode())

    def sign(self, data):
        h = int.from_bytes(hashlib.sha256(data).digest(), "big")
        k = random.SystemRandom().randrange(1, N)
        r = times(k, G)[0] % N
        return seq(integer(r), integer(pow(k, -1, N) * (h + r * self.secret) % N))
