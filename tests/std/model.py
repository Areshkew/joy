"""The expected output of each tests/std/<name>_test.joy main, made with
Python's own code (zlib, hashlib, str, dict, sorted, bisect, math,
ntpath, datetime, subprocess's list2cmdline rules), and what
tests/std/run_std.joy gives each program (setup).

Usage: py tests/std/model.py <name> [run|exe|linux|wasm]
       py tests/std/model.py setup <name> [run|exe|linux|wasm]
       py tests/std/model.py all <folder> <name> <mode> [<name> <mode> ...]

"all" answers many questions with one Python: for each name and mode it writes
<folder>/<name>-<mode>.json, the setup, then <name>-<mode>.out, the output, and
then a line, so that a runner that waits for the file wakes up.

The mode wasm is for tests/wasm/run_wasm.joy: paths and line ends as for
linux, files only in the program's folder, and no child processes.
"""
import base64
import bisect
import datetime
import hashlib
import hmac
import ipaddress
import json
import math
import ntpath
import os
import posixpath
import random
import struct
import sys
import zlib
from fractions import Fraction

M64 = (1 << 64) - 1


class Rand:
    """splitmix64, as rand_next in tests/std/common/common.joy."""

    def __init__(self, seed):
        self.state = seed

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & M64
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def below(self, n):
        return self.next() % n

    def text(self, alphabet, max_count):
        n = self.below(max_count + 1)
        return bytes(alphabet[self.below(len(alphabet))] for _ in range(n))


def fnv1a(data, offset, prime, mask):
    h = offset
    for c in data:
        h = ((h ^ c) * prime) & mask
    return h


def model_hash(out, s=None):
    r = Rand(1)
    for _ in range(200):
        n = r.below(201)
        data = bytes(r.below(256) for _ in range(n))
        r.below(n + 1)      # the cut, which does not change the hash
        out.append("%d %d %d %d %d %s %s %s" % (
            n, zlib.crc32(data), zlib.adler32(data),
            fnv1a(data, 0x811C9DC5, 0x01000193, 0xFFFFFFFF),
            fnv1a(data, 0xCBF29CE484222325, 0x100000001B3, M64),
            hashlib.sha256(data).hexdigest(), hashlib.sha1(data).hexdigest(),
            hashlib.sha512(data).hexdigest()))


# The curve of RFC 7748 and RFC 8032, with the formulas of the two and plain integers.
P25519 = 2**255 - 19
L25519 = 2**252 + 27742317777372353535851937790883648493
D25519 = -121665 * pow(121666, -1, P25519) % P25519


def x25519(secret, public):
    k = int.from_bytes(secret, "little") & ~7 & (2**255 - 1) | 2**254
    x1 = int.from_bytes(public, "little") % 2**255 % P25519
    x2, z2, x3, z3 = 1, 0, x1, 1
    for t in reversed(range(255)):
        if k >> t & 1:
            x2, z2, x3, z3 = x3, z3, x2, z2
        a, b, c, d = x2 + z2, x2 - z2, x3 + z3, x3 - z3
        x3, z3 = pow(d * a + c * b, 2, P25519), x1 * (d * a - c * b)**2 % P25519
        e = a * a - b * b
        x2, z2 = a * a * b * b % P25519, e * (a * a + 121665 * e) % P25519
        if k >> t & 1:
            x2, z2, x3, z3 = x3, z3, x2, z2
    return (x2 * pow(z2, -1, P25519) % P25519 if z2 else 0).to_bytes(32, "little")


def ed_add(p, q):
    x1, y1 = p
    x2, y2 = q
    t = D25519 * x1 * x2 * y1 * y2
    return ((x1 * y2 + x2 * y1) * pow(1 + t, -1, P25519) % P25519,
            (y1 * y2 + x1 * x2) * pow(1 - t, -1, P25519) % P25519)


def ed_times(n, p):
    r = (0, 1)
    while n:
        if n & 1:
            r = ed_add(r, p)
        p = ed_add(p, p)
        n >>= 1
    return r


def ed_bytes(p):
    return (p[1] | (p[0] & 1) << 255).to_bytes(32, "little")


def ed_point(b):
    """The point of its bytes, or None."""
    y = int.from_bytes(b, "little")
    odd, y = y >> 255, y % 2**255
    if y >= P25519:
        return None
    xx = (y * y - 1) * pow(D25519 * y * y + 1, -1, P25519) % P25519
    x = pow(xx, (P25519 + 3) // 8, P25519)
    if x * x % P25519 != xx:
        x = x * pow(2, (P25519 - 1) // 4, P25519) % P25519
    if x * x % P25519 != xx or (x == 0 and odd):
        return None
    return (x if x & 1 == odd else P25519 - x), y


ED_BASE = ed_point((4 * pow(5, -1, P25519) % P25519).to_bytes(32, "little"))


def sha512_int(*parts):
    return int.from_bytes(hashlib.sha512(b"".join(parts)).digest(), "little")


def ed25519(secret, message):
    """The public key and the signature."""
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little") & ~7 & (2**255 - 1) | 2**254
    public = ed_bytes(ed_times(a, ED_BASE))
    r = sha512_int(h[32:], message) % L25519
    first = ed_bytes(ed_times(r, ED_BASE))
    s = (r + sha512_int(first, public, message) * a) % L25519
    return public, first + s.to_bytes(32, "little")


def ed25519_verify(public, message, signature):
    a = ed_point(public)
    s = int.from_bytes(signature[32:], "little")
    if len(signature) != 64 or s >= L25519 or a is None:
        return False
    k = sha512_int(signature[:32], public, message) % L25519
    r = ed_add(ed_times(s, ED_BASE), ed_times(k, (P25519 - a[0], a[1])))
    return ed_bytes(r) == signature[:32]


def chacha_block(key, count, nonce):
    start = list(struct.unpack("<16I", b"expand 32-byte k" + key + struct.pack("<I", count) + nonce))
    w = start[:]

    def quarter(a, b, c, d):
        for x, y, z, n in ((a, b, d, 16), (c, d, b, 12), (a, b, d, 8), (c, d, b, 7)):
            w[x] = (w[x] + w[y]) & 0xFFFFFFFF
            w[z] ^= w[x]
            w[z] = (w[z] << n | w[z] >> (32 - n)) & 0xFFFFFFFF
    for _ in range(10):
        for i in range(4):
            quarter(i, 4 + i, 8 + i, 12 + i)
        for i in range(4):
            quarter(i, 4 + (i + 1) % 4, 8 + (i + 2) % 4, 12 + (i + 3) % 4)
    return struct.pack("<16I", *((a + b) & 0xFFFFFFFF for a, b in zip(w, start)))


def chacha_seal(key, nonce, text, extra):
    """The box of RFC 8439, section 2.8."""
    stream = b"".join(chacha_block(key, 1 + i, nonce) for i in range(len(text) // 64 + 1))
    box = bytes(a ^ b for a, b in zip(text, stream))
    first = chacha_block(key, 0, nonce)
    r = int.from_bytes(first[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    h = 0
    data = extra + bytes(-len(extra) % 16) + box + bytes(-len(box) % 16)
    data += struct.pack("<QQ", len(extra), len(box))
    for i in range(0, len(data), 16):
        h = (h + int.from_bytes(data[i:i + 16], "little") + 2**128) * r % (2**130 - 5)
    return box + ((h + int.from_bytes(first[16:32], "little")) % 2**128).to_bytes(16, "little")


def hkdf_sha256(secret, salt, info, n):
    key = hmac.digest(salt, secret, "sha256")
    out = part = b""
    for i in range(1, n // 32 + 2):
        part = hmac.digest(key, part + info + bytes([i]), "sha256")
        out += part
    return out[:n]


def setup_crypto(mode):
    return {"args": ["1000", "12"] if mode in ("exe", "linux") else ["1", "3"]}


def model_crypto(out, s):
    rounds, keys = map(int, s["args"])
    r = Rand(13)

    def some(n):
        return bytes(r.below(256) for _ in range(n))
    base = bytes([9]) + bytes(31)
    k = u = base
    for _ in range(rounds):
        k, u = x25519(k, u), k
    out.append("rounds " + k.hex())
    for _ in range(keys):
        a, b = some(32), some(32)
        text = some(r.below(1501))
        extra = some(r.below(151))
        public, signature = ed25519(a, text)
        r.below(64)         # the byte that is changed
        nonce = some(12)
        n = r.below(101)
        times = 1 + r.below(30)
        for name, v in (
                ("x25519", x25519(a, x25519(b, base))),
                ("public", public),
                ("signature", signature),
                ("box", chacha_seal(a, nonce, text, extra)),
                ("hmac256", hmac.digest(extra, text, "sha256")),
                ("hmac512", hmac.digest(extra, text, "sha512")),
                ("hkdf", hkdf_sha256(text, extra, b"a name", n)),
                ("pbkdf2", hashlib.pbkdf2_hmac("sha256", extra, text, times, n) if n else b"")):
            out.append("%s %s" % (name, v.hex()))


WYCHEPROOF = ["x25519", "ed25519", "chacha20_poly1305", "hmac_sha256", "hmac_sha512",
              "hkdf_sha256", "pbkdf2_hmacsha256"]


def setup_wycheproof(mode):
    folder = os.path.join(pinned_assets(), "wycheproof")
    if mode == "wasm":
        return {"args": ["wycheproof", "40"], "copy": {"wycheproof": folder}}
    # joyc run takes too long for all of them.
    return {"args": [path_for(folder, mode), "40" if mode == "run" else "1"]}


def model_wycheproof(out, s):
    for name in WYCHEPROOF:
        name += "_test.json"
        with open(os.path.join(pinned_assets(), "wycheproof", name), encoding="utf-8") as f:
            groups = json.load(f)["testGroups"]
        out.append(name + " true")
        step = int(s["args"][1])
        for g, t in [(g, t) for g in groups for t in g["tests"]][step - 1::step]:
            ok = t["result"] == "valid"
            # Both answers are right for these: ours is that of RFC 7748, section 6.1, and for
            # a signature that of the equation without the factor 8 (RFC 8032, section 5.1.7).
            if t["result"] == "acceptable" and "shared" in t:
                ok = t["shared"].strip("0") != ""
            elif t["result"] == "acceptable":
                ok = ed25519_verify(*map(bytes.fromhex, (g["publicKey"]["pk"], t["msg"], t["sig"])))
            out.append("%d %d" % (t["tcId"], ok))


def to_signed(u):
    return u - (1 << 64) if u >> 63 else u


def in_base(v, base):
    """v in base base, lowercase letters, with '-' when negative."""
    if v < 0:
        return "-" + in_base(-v, base)
    digits = ""
    while True:
        digits = "0123456789abcdefghijklmnopqrstuvwxyz"[v % base] + digits
        v //= base
        if v == 0:
            return digits


def parse(s, base, signed):
    """str.to_int (signed) or str.to_u64: the value and 1, or 0 and 0."""
    body = s
    if signed and s[:1] in (b"+", b"-"):
        body = s[1:]
    if not body or not all(chr(c).isalnum() and int(chr(c), 36) < base for c in body):
        return 0, 0
    v = int(s, base)
    lo, hi = (-(1 << 63), (1 << 63) - 1) if signed else (0, M64)
    if not lo <= v <= hi:
        return 0, 0
    return v, 1


def text(b):
    return b.decode("latin-1")


def model_str(out, s=None):
    spaces = b" \t\n\v\f\r"
    r = Rand(2)
    for _ in range(400):
        s = r.text(b"ab, \t", 14)
        sub = r.text(b"ab,", 2)
        start = r.below(len(s) + 2)
        parts = s.split(sub or b",")
        line = "[%s] [%s] %d %d %d %d %d %d %d %d [%s] [%s] [%s] %d" % (
            text(s), text(sub), s.find(sub), s.rfind(sub), s.find(sub, start),
            s.startswith(sub), s.endswith(sub), sub in s, (s > sub) - (s < sub),
            s.find(b","), text(s.strip(spaces)), text(s.lstrip(spaces)),
            text(s.rstrip(spaces)), len(parts))
        changed = text(s.replace(sub or b",", b"<b>"))
        out.append(line + "".join(" [%s]" % text(p) for p in parts) + " [%s] [%s]" % (changed, changed.upper()))

    r = Rand(3)
    utf8_bytes = bytes([0x41, 0x7F, 0x80, 0x8F, 0x90, 0x9F, 0xA0, 0xBF, 0xC0, 0xC2,
                        0xDF, 0xE0, 0xED, 0xEF, 0xF0, 0xF4, 0xF5, 0xFF])
    for _ in range(400):
        s = r.text(utf8_bytes, 8)
        runes = [ord(c) for c in s.decode("utf-8", "replace")]
        try:
            s.decode("utf-8")
            valid = 1
        except UnicodeDecodeError:
            valid = 0
        out.append("%s %d %d :%s" % (s.hex(), valid, len(runes),
                                      "".join(" %d" % x for x in runes)))
    for k in range(300):
        x = r.below(0x110000)
        if k % 10 == 0:
            x = 0xD800 + r.below(0x800)
        if k % 10 == 1:
            x = 0x110000 + r.below(0x1000000)
        size = 1 if x < 0x80 else 2 if x < 0x800 else 3 if x < 0x10000 or x > 0x10FFFF else 4
        y = 0xFFFD if 0xD800 <= x <= 0xDFFF or x > 0x10FFFF else x
        out.append("%d %d %s" % (x, size, chr(y).encode().hex()))

    r = Rand(4)
    for _ in range(300):
        u = r.next() >> r.below(64)
        v = to_signed(r.next() >> r.below(64))
        if r.below(2) == 0:
            v = to_signed(-v & M64)
        base = 2 + r.below(35)
        out.append("%d %d %d %s %s 1" % (u, v, base, in_base(u, base), in_base(v, base)))
    for k in range(400):
        base = 2 + r.below(35)
        s = r.text(b"+-019aZz", 4)
        if k % 4 == 0:
            s = in_base(r.next(), base).encode()
        if k % 4 == 1:
            s = in_base(r.next(), base).encode() + b"1"
        v, ok = parse(s, base, True)
        u, ok2 = parse(s, base, False)
        out.append("[%s] %d %d %d %d %d" % (text(s), base, v, ok, u, ok2))

    r = Rand(5)
    for k in range(600):
        s = r.text(b"0123456789.eE+-", 8)
        if k % 3 != 0:
            t = ["", "-", "+"][r.below(3)]
            n = 1 + r.below(900 if k % 3 == 2 else 20)
            dot = r.below(n + 1)
            for i in range(n):
                if i == dot:
                    t += "."
                t += str(r.below(10))
            if dot == n:
                t += "."
            if r.below(2) == 0:
                t += "e"
                if r.below(2) == 0:
                    t += "-"
                t += str(r.below(400))
            s = t.encode()
        try:
            v, ok = float(s), 1
        except ValueError:
            v, ok = 0.0, 0
        out.append("[%s] %d %d %s" % (text(s), ok, bits(v), repr(v)))
    for k in range(1000):
        u = r.next()
        if k % 4 == 1:
            u = u >> 12 | 0x3FF0000000000000
        if k % 4 == 2:
            u = u >> (12 + r.below(52))
        out.append("%d %s" % (u, repr(from_bits(u))))
    for e in range(-345, 311):
        for k in range(3):
            s = "%de%d" % (1 if k == 0 else r.next() >> r.below(60), e)
            out.append("%s %d %s" % (s, bits(float(s)), repr(float(s))))


def print_dict(out, d):
    out.append("=" + "".join(" %s:%d" % (k, v) for k, v in d.items()))


def model_map(out, s=None):
    r = Rand(5)
    a = {}
    b = {}
    for k in range(3000):
        key = text(r.text(b"abc", 3))
        n = r.below(40) - 20
        op = r.below(4)
        if op < 2:
            a[key] = k
            b[n] = k
            out.append("put [%s] %d" % (key, n))
        elif op == 2:
            out.append("get [%s] %d %d %d %d %d" % (key, a.get(key, 0), key in a,
                                                    n, b.get(n, 0), n in b))
        else:
            out.append("remove [%s] %d %d %d" % (key, a.pop(key, None) is not None,
                                                 n, b.pop(n, None) is not None))
        if k % 100 == 99:
            print_dict(out, a)
            print_dict(out, b)
        if k == 1500:
            a.clear()
            b.clear()


def model_set(out, s=None):
    r = Rand(6)
    a = {}
    b = {}
    for k in range(3000):
        item = text(r.text(b"xyz", 3))
        n = r.below(30)
        op = r.below(3)
        if op == 0:
            added_a = item not in a
            a.setdefault(item)
            added_b = n not in b
            b.setdefault(n)
            out.append("add [%s] %d %d %d" % (item, added_a, n, added_b))
        elif op == 1:
            where = list(a).index(item) if item in a else -1
            out.append("has [%s] %d %d %d %d" % (item, item in a, where, n, n in b))
        else:
            gone_a = item in a
            a.pop(item, None)
            gone_b = n in b
            b.pop(n, None)
            out.append("remove [%s] %d %d %d" % (item, gone_a, n, gone_b))
        if k % 100 == 99:
            out.append("=" + "".join(" [%s]" % x for x in a) + "".join(" %d" % x for x in b))


def model_sort(out, s=None):
    r = Rand(7)
    for _ in range(300):
        n = r.below(100)
        numbers, words, pairs = [], [], []
        for i in range(n):
            numbers.append(r.below(50) - 25)
            words.append(r.text(b"ab", 4))
            pairs.append((r.below(8), i))
        x = r.below(56) - 28
        w = r.text(b"ab", 3)
        numbers.sort()
        words.sort()
        pairs.sort(key=lambda p: p[0])
        i = bisect.bisect_left(numbers, x)
        j = bisect.bisect_left(words, w)
        out.append("%d %d:%s" % (n, x, "".join(" %d" % v for v in numbers)))
        out.append("%d %d [%s] %d %d:%s" % (
            i, i < n and numbers[i] == x, text(w), j, j < n and words[j] == w,
            "".join(" [%s]" % text(s) for s in words)))
        out.append("".join(" %d.%d" % p for p in pairs))


def bits(x):
    """The bits of x, and one NaN for every NaN (canon in math_test.joy)."""
    if math.isnan(x):
        return 0x7FF8000000000000
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def from_bits(u):
    return struct.unpack("<d", struct.pack("<Q", u))[0]


def whole(x, f):
    """f (an int function) of x as a float; x itself when it is not
    finite; a 0 result with the sign of x."""
    if math.isinf(x) or math.isnan(x):
        return x
    return math.copysign(0.0, x) if f(x) == 0 else float(f(x))


def round_away(x):
    """x rounded to the nearest whole number, halves away from zero."""
    t = math.trunc(x)
    d = Fraction(x) - t
    if d >= Fraction(1, 2):
        return t + 1
    if d <= Fraction(-1, 2):
        return t - 1
    return t


def rand_f64(r):
    kind = r.below(4)
    if kind == 0:
        return from_bits(r.next())
    if kind == 1:
        return (r.below(4001) - 2000) / 8.0
    if kind == 2:
        x = from_bits(((993 + r.below(85)) << 52) | (r.next() >> 12))
    else:
        x = [0.0, math.inf, math.nan, 0.5, from_bits(1), from_bits(0x7FEFFFFFFFFFFFFF),
             from_bits(0x3FDFFFFFFFFFFFFF), from_bits(0x432FFFFFFFFFFFFF)][r.below(8)]
    if r.below(2) == 0:
        x = -x
    return x


def nearest_f32(q):
    """The bits of the f32 nearest to the fraction q, not 0; half goes to the even one."""
    sign = 0x80000000 if q < 0 else 0
    q = abs(q)
    e = max(q.numerator.bit_length() - q.denominator.bit_length() - 25, -149)
    while q >= Fraction(2) ** (e + 24):
        e += 1
    m = round(q / Fraction(2) ** e)     # half to even
    if m == 1 << 24:
        m, e = m >> 1, e + 1
    if e > 104:
        return sign | 0x7F800000
    if m < 1 << 23:
        return sign | m
    return sign | (e + 150) << 23 | m & 0x7FFFFF


def f32_from(u):
    return struct.unpack("<f", struct.pack("<I", u))[0]


def f32_bits(x):
    if math.isnan(x):
        return 0x7FC00000
    if math.isinf(x) or x == 0:
        return struct.unpack("<I", struct.pack("<f", x))[0]
    return nearest_f32(Fraction(x))


def multiply_add(a, b, c, nearest):
    """The bits of a * b + c, rounded once by nearest, or a float when there is nothing to round."""
    if not (math.isfinite(a) and math.isfinite(b)) or a == 0 or b == 0:
        return a * b + c
    if not math.isfinite(c):
        return c
    q = Fraction(a) * Fraction(b) + Fraction(c)
    return nearest(q) if q != 0 else 0.0


def nearest_f64(q):
    try:
        return q.numerator / q.denominator
    except OverflowError:
        return math.inf if q > 0 else -math.inf


def rand_f32(r):
    u = r.next() >> 32
    if r.below(3) > 0:
        u = u & 0x807FFFFF | (100 + r.below(56)) << 23
    return f32_from(u)


def model_multiply_add(r):
    a, b, c = rand_f64(r), rand_f64(r), rand_f64(r)
    if r.below(4) == 0:
        c = -(a * b)
    x, y, z = rand_f32(r), rand_f32(r), rand_f32(r)
    if r.below(4) == 0:
        # The product of two f32 is exact as a float.
        z = -(x * y) if not math.isfinite(x * y) or x * y == 0 else f32_from(nearest_f32(Fraction(-(x * y))))
    v = multiply_add(x, y, z, nearest_f32)
    return "%d %d" % (bits(multiply_add(a, b, c, nearest_f64)), v if isinstance(v, int) else f32_bits(v))


def model_math(out, s=None):
    r = Rand(8)
    for _ in range(3000):
        x = rand_f64(r)
        if math.isnan(x) or x < 0:
            root = math.nan if x != 0 else x
        else:
            root = math.sqrt(x)
        out.append("%d %d %d %d %d %d %d %d %d" % (
            bits(x), bits(whole(x, math.trunc)), bits(whole(x, math.floor)),
            bits(whole(x, math.ceil)), bits(whole(x, round_away)), bits(root),
            bits(abs(x)), math.isnan(x), math.isinf(x)))
    for _ in range(1000):
        u = r.next() >> r.below(64)
        a = to_signed(r.next())
        b = to_signed(r.next())
        lo, hi = min(a, b), max(a, b)
        c = to_signed(r.next())
        y = (r.below(4001) - 2000) / 8.0
        z = (r.below(4001) - 2000) / 8.0
        absc = to_signed(abs(c) & M64)
        out.append("%d %d %d %d %d %d %d %d %d %d %d" % (
            u, bin(u).count("1"), 64 - u.bit_length(),
            (u & -u).bit_length() - 1 if u else 64, u != 0 and u & (u - 1) == 0,
            lo, hi, max(lo, min(c, hi)), absc, bits(z if z < y else y), bits(z if z > y else y)))
    out.append("functions 5873133862160393853")   # what every target must give
    r = Rand(9)
    for _ in range(3000):
        out.append(model_multiply_add(r))


def lines_of(data):
    """The lines that io.read_line gives: split at "\n", one "\r" before
    it dropped; a last line with no "\n" as it is."""
    parts = data.split(b"\n")
    lines = [p[:-1] if p.endswith(b"\r") else p for p in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def setup_os(mode):
    r = random.Random(17)
    # Under "joyc run", joyc splits its own command line by simpler rules
    # and quotes the words again (os.args says how): no '"', and no '\'
    # at the end of a word it quotes.
    alphabet = 'a \\"\t' if mode != "run" else "a \\\t"
    words = []
    for _ in range(15):
        w = "".join(r.choice(alphabet) for _ in range(r.randrange(6)))
        if mode == "run" and (w == "" or " " in w or "\t" in w):
            w = w.rstrip("\\")
        words.append(w)
    return {"args": words, "exit": 3,
            "env": {"JOY_TEST_TEXT": "h\u00e9llo \u20ac \U0001F600 \u65e5\u672c",
                    "JOY_TEST_PYTHON": "/usr/bin/python3" if mode == "linux" else sys.executable,
                    "JOY_TEST_NONE": None},
            "files": {"input.bin": random.Random(18).randbytes(100000)}}


def random_path(r):
    parts = ["a", "b.c", ".x", "..", ".", "d."]
    sep = lambda: "\\" if r.below(2) == 0 else "/"
    p = ["", "C:", "c:", "D:"][r.below(4)]
    if r.below(3) == 0:
        p += sep()
    n = r.below(4)
    for i in range(n):
        if i > 0:
            p += sep()
            if r.below(4) == 0:
                p += sep()
        p += parts[r.below(6)]
    if n > 0 and r.below(4) == 0:
        p += sep()
    return p


def model_os(out, s):
    wasm = s["mode"] == "wasm"
    linux = s["mode"] == "linux" or wasm
    path = posixpath if linux else ntpath
    end = "\n" if linux else "\r\n"         # what a Python program prints at a line end
    out.append("args %d" % len(s["args"]))
    out.extend("[%s]" % w.encode().hex() for w in s["args"])
    out.append("env 1 %s" % s["env"]["JOY_TEST_TEXT"].encode().hex())
    out.append("env 0 []")
    out.append("set 1 1 %s" % "\u20ac1".encode().hex())
    data = s["files"]["input.bin"]
    out.append("input 1 %d %s" % (len(data), hashlib.sha256(data).hexdigest()))

    r = Rand(9)
    for _ in range(500):
        a = random_path(r)
        b = random_path(r)
        out.append("[%s] [%s] [%s] [%s] [%s] [%s]" % (a, b, path.basename(a), path.dirname(a),
                                                      path.splitext(a)[1], path.join(a, b)))

    r = Rand(10)
    for _ in range(300):
        t = r.text(b"a\x7f\x80\xc3\xa9\xe2\x82\xac\xf0\x9f\x98\x80\xed\xa0", 10)
        d = t.decode("utf-8", "replace")
        out.append("%s %d %s" % (t.hex(), len(d.encode("utf-16-le")) // 2, d.encode().hex()))

    r = Rand(11)
    out.append("dir 0 1 1")
    files = {}
    for _ in range(40):
        suffix = ""
        if r.below(3) == 0:
            suffix = "\u00e9"
        if r.below(3) == 0:
            suffix = "\u65e5\u672c"
        name = "f%d-%s.txt" % (r.below(30), suffix)
        files[name] = r.text(b"xyz\n", 3000)

    def show():
        names = sorted(files, key=lambda n: n.encode())
        out.append("list 1 %d:%s" % (len(names), "".join(
            " %s %d/%d" % (n.encode().hex(), len(files[n]), zlib.crc32(files[n])) for n in names)))

    show()
    out.append("remove full 0")
    for name in sorted(files, key=lambda n: n.encode()):
        if r.below(2) == 0:
            del files[name]
    show()
    out.extend(["empty 1 0", "remove 1 0", "gone 0 0"])

    if wasm:
        out.extend(["info 1 10 0 0 1", "info dir 1 1 0"])
        return
    r = Rand(12)
    for _ in range(20):
        words = [text(r.text(b'a \\"\t', 5)) for _ in range(r.below(5))]
        out.append("argv 1 0 %r" % words)
    data = r.text(b"0123456789", 400000)
    out.append("reverse 1 7 0 %d %s 300000" % (len(data), hashlib.sha256(data[::-1]).hexdigest()))
    out.append("slow 1 1 []")
    out.append("chatty 1 1 1")
    out.append("closer 1 1")
    out.append("drips 0 54 104 1")
    out.append("where 0 [%s]" % ("sub" + end).encode().hex())
    out.append("none 0")
    out.append("measures 0 1 1 1 1")
    out.append("info 1 10 0 0 1")
    out.append("info dir 1 1 0")
    # Linux deletes a read-only file, so there is none left to make writable.
    out.append("read only 1 1 0 0" if linux else "read only 1 0 1 1")
    for k in range(12):
        d = r.text(b"abc", 30).decode()
        out.append("many 1 %d 0 [%d %s%s]" % (k, k, d[::-1], end))
    out.append("many 1 1 1 []")
    out.append("many 0 -1 0 []")
    out.append("at once 39 1")
    out.append("closed pipes 5 0 1 0 1000000")
    out += ["shown input", "1 4 0 0 1", "1 1 1"] + ["1 3 0"] * 6
    out += ["beside a thread 1 7"] * 4
    out.append("closed input 1 0 [hello]")


def setup_io(mode):
    r = random.Random(16)
    parts = []
    for i in range(300):
        n = r.choice([0, 1, 80, 70000, 300000]) if i % 50 == 0 else r.randrange(100)
        parts.append(bytes(r.choice(b"abc \r") for _ in range(n)) + r.choice([b"\n", b"\r\n"]))
    parts.append(b"the last line, with no end")
    return {"stdin": b"".join(parts)}


def model_io(out, s):
    lines = lines_of(s["stdin"])
    for i, line in enumerate(lines):
        out.append("%d %d %d" % (i, len(line), zlib.crc32(line)))
    out.append("lines %d" % len(lines))
    r = Rand(13)
    parts = []
    for k in range(20000):
        parts.append(r.text(b"ab\n", 20))
        if k % 3 == 0:
            parts.append(b"!")
        if k % 5000 == 0:
            parts.append(r.text(b"q", 200000))
    data = b"".join(parts)
    out.append("flush true")
    out.append("file %d %s" % (len(data), hashlib.sha256(data).hexdigest()))
    first = data.split(b"\n", 1)[0]
    rest = data[len(first) + 1:]
    out.append("first %d rest %d %d" % (len(first), len(rest), zlib.crc32(rest)))
    out.append("blocks %d %d" % (len(data), zlib.crc32(data)))


def setup_time(mode):
    return {"now": True}


def model_time(out, s):
    r = Rand(14)
    for k in range(2000):
        ns = to_signed(r.next())
        if k % 2 == 0:
            ns = abs(ns) // 10**6 * (1 if ns >= 0 else -1)
        seconds, nano = divmod(ns, 10**9)
        d = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=seconds)
        out.append("%d %d %d %d %d %d %d %d" % (ns, d.year, d.month, d.day, d.hour, d.minute,
                                                d.second, nano))
    for k in range(500):
        n = to_signed(r.next())
        ns = abs(n) // 2 * (1 if n >= 0 else -1)
        seconds, nano = divmod(ns, 10**9)
        minutes = r.below(2879) - 1439
        if k % 5 == 0:
            nano = nano // 10**6 * 10**6
        zone = datetime.timezone(datetime.timedelta(minutes=minutes))
        d = datetime.datetime(1970, 1, 1, tzinfo=zone) + datetime.timedelta(seconds=seconds)
        text = d.isoformat()
        if nano:
            text = text[:19] + (".%09d" % nano).rstrip("0") + text[19:]
        text = text.replace("+00:00", "Z")
        out.append("%s 1 %d 1" % (text, (seconds - minutes * 60) * 10**9 + nano))
    out.extend(["monotonic 1", "sleep 1", "now 1 1"])


def f64_text(v):
    """v as the runtime's print writes it (rt_out_f64), the same steps."""
    x = v
    if x != x:
        return "nan"
    sign = ""
    if x < 0.0:
        sign = "-"
        x = -x
    if x > 1.7976931348623157e308:
        return sign + "inf"
    power = 0
    if x >= 1000000000000000.0:
        while x >= 10.0:
            x = x / 10.0
            power += 1
    elif 0.0 < x < 0.0001:
        while x < 1.0:
            x = x * 10.0
            power -= 1
    whole = int(x)
    part = int((x - float(whole)) * 1000000.0 + 0.5)
    if part >= 1000000:
        whole += 1
        part -= 1000000
    if power != 0 and whole == 10:
        whole = 1
        power += 1
    digits = ("%06d" % part).rstrip("0") or "0"
    return sign + str(whole) + "." + digits + ("e%d" % power if power != 0 else "")


def setup_fmt(mode):
    return {"stderr": b"err 42 [x]\n"}


def model_fmt(out, s):
    r = Rand(15)
    for _ in range(500):
        v = to_signed(r.next() >> r.below(64))
        if r.below(2) == 0:
            v = to_signed(-v & M64)
        kind = "bodx"[r.below(4)]
        width = r.below(25)
        fill = " 0*"[r.below(3)]
        if fill == "0":
            spec = "0%d%s" % (width, kind) if width else kind
        else:
            spec = "%s>%d%s" % (fill, width, kind)
        out.append("[%s]" % format(v, spec))
    for _ in range(300):
        t = text(r.text(b"ab", 6))
        width = r.below(9)
        out.append("[%s] [%s]" % (t.rjust(width), t.ljust(width, ".")))
    values = ("{x = -3, y = 2.5, name = pt, color = GREEN} [1, 65535] "
              "[{x = 0, y = 0.0, name = , color = RED}, {x = 0, y = 0.0, name = , color = BLUE}] "
              "-128 false null RED string")
    out.extend([values, values, "1 % %"])
    for k in range(1000):
        x = (r.below(2000001) - 1000000) / (1 + r.below(1000))
        if k % 4 == 1:
            x = x * 10000000000000.0
        if k % 4 == 2:
            x = x / 100000.0
        if k % 8 == 7:
            x = x / 1e12
        out.append("%s %s" % (f64_text(x), f64_text(x)))
    for k in range(3000):
        x = fixed_number(r, k)
        decimals = r.below(12)
        if k % 50 == 0:
            decimals = r.below(1200)
        width = r.below(20)
        spec = ("0%d.%df" if r.below(2) == 1 and x - x == 0.0 else "%d.%df") % (max(width, 1), decimals)
        out.append("[%s]" % format(x, spec))


def fixed_number(r, k):
    """fixed_number of fmt_test.joy."""
    if k % 4 == 0:
        return from_bits(r.next())
    if k % 4 == 1:
        return to_signed(r.next()) / 1e15
    if k % 4 == 2:
        return (r.below(20001) - 10000) / 8.0
    return (r.below(20001) - 10000) / 1000.0


def json_text(v, indent=None):
    """v as std/json writes it: Python's json.dumps, UTF-8."""
    if indent:
        return json.dumps(v, ensure_ascii=False, indent=indent)
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def no_infinity(v):
    """v with null for each infinity and NaN, as std/json writes them."""
    if isinstance(v, float) and v - v != 0.0:
        return None
    if isinstance(v, list):
        return [no_infinity(x) for x in v]
    if isinstance(v, dict):
        return {k: no_infinity(x) for k, x in v.items()}
    return v


def json_string(r):
    out = []
    for _ in range(r.below(8)):
        k = r.below(5)
        if k == 0:
            c = 0x20 + r.below(95)
        elif k == 1:
            c = r.below(0x20)
        elif k == 2:
            c = ord('"') if r.below(2) == 0 else ord("\\")
        elif k == 3:
            c = 0x80 + r.below(0xD000)
        else:
            c = 0x10000 + r.below(0x10000)
        out.append(chr(c))
    return "".join(out)


def json_value(r, depth):
    """random_value of json_test.joy."""
    k = r.below(8)
    if depth >= 3:
        k = r.below(6)
    if k == 0:
        return None
    if k == 1:
        return r.below(2) == 1
    if k == 2:
        return to_signed(r.next())
    if k == 3:
        u = r.next()
        if (u >> 52) & 0x7FF == 0x7FF:
            u ^= 0x4000000000000000
        return from_bits(u)
    if k == 4:
        return (r.below(4001) - 2000) / 8.0
    if k == 5:
        return json_string(r)
    n = r.below(5)
    if k == 6:
        return [json_value(r, depth + 1) for _ in range(n)]
    o = {}
    for i in range(n):
        key = "%s#%d" % (json_string(r), i)
        o[key] = json_value(r, depth + 1)
    return o


def json_data():
    """The trees of data.json, from Python's own random numbers."""
    g = random.Random(7)

    def value(depth):
        k = g.randrange(8 if depth < 3 else 6)
        if k == 0:
            return None
        if k == 1:
            return g.random() < 0.5
        if k == 2:
            return g.randrange(-10 ** 30, 10 ** 30)
        if k == 3:
            return g.choice([0.0, -0.0, 1e-7, 1e16, 1e300, 5e-324]) * g.random()
        if k == 4:
            return g.uniform(-1e6, 1e6)
        if k == 5:
            return "".join(chr(g.choice([g.randrange(0x20, 0x7F), g.randrange(0x20), g.randrange(0x80, 0xD800),
                                         g.randrange(0xE000, 0x110000)])) for _ in range(g.randrange(10)))
        n = g.randrange(6)
        if k == 6:
            return [value(depth + 1) for _ in range(n)]
        return {chr(g.randrange(0x61, 0x7B)) + str(i): value(depth + 1) for i in range(n)}
    return [value(0) for _ in range(60)]


def setup_json(mode):
    return {"files": {"data.json": json.dumps(json_data(), indent=1).encode()}}


def model_json(out, s=None):
    r = Rand(6)
    for _ in range(40):
        v = json_value(r, 0)
        out.append(json_text(v))
        out.append(json_text(v, 2))
        out.append("1")
    out.append("1 " + json_text(json_data()))
    for _ in range(400):
        t = r.text(b'[]{}",:01.-eEtrufalsn \\u', 10)
        try:
            v = json.loads(t.decode(), parse_constant=lambda c: 1 / 0)
            out.append("[%s] 1 %s" % (text(t), json_text(no_infinity(v))))
        except (ValueError, ZeroDivisionError):
            out.append("[%s] 0" % text(t))


def model_random(out, s=None):
    seeds = [0, 1, 42, 4294967296 + 5, -7, 4611686018427387904, 9223372036854775807, 123456789]
    r = random.Random()
    for seed in seeds:
        r.seed(seed)
        line = "seed %d:" % seed + "".join(" %d" % r.getrandbits(32) for _ in range(3))
        out.append(line)
        out.append(" bits" + "".join(" %d" % r.getrandbits(k) for k in range(65)))
        ns, n = [], 1
        for _ in range(40):
            ns.append(r.randrange(n))
            n = n * 3 + 1
        out.append(" below" + "".join(" %d" % x for x in ns))
        out.append(" range %d %d %d" % (r.randrange(-50, 50), r.randint(1, 6), r.randrange(1000000, 1000001)))
        out.append(" floats" + "".join(" " + repr(r.random()) for _ in range(5)))
        xs = [i * i for i in range(20)]
        r.shuffle(xs)
        out.append(" shuffle" + "".join(" %d" % x for x in xs))
        out.append(" choice %d" % r.choice(xs[:7]))
    r.seed(2026)
    out.append("sum %d" % sum(r.randrange(1000003) for _ in range(5000)))


ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def pinned_assets():
    """The folder of the external suites, after a check that every file
    has the SHA-256 written in assets/SHA256SUMS (STD-1)."""
    with open(os.path.join(ASSETS, "SHA256SUMS"), encoding="ascii") as f:
        for line in f:
            want, name = line.split("  ", 1)
            with open(os.path.join(ASSETS, name.strip()), "rb") as g:
                got = hashlib.sha256(g.read()).hexdigest()
            if got != want:
                sys.exit("model.py: %s has SHA-256 %s, not the pinned %s" % (name.strip(), got, want))
    return ASSETS


# The i_ files of JSONTestSuite, where a parser may accept or reject: std/json
# accepts these numbers (too big or too small for f64 or s64, read as the
# nearest f64) and rejects the rest (bad UTF-8, lone surrogates, a byte order
# mark, 500 nested arrays, which pass its depth limit).
JSON_I_ACCEPTED = {
    "i_number_double_huge_neg_exp.json", "i_number_huge_exp.json", "i_number_neg_int_huge_exp.json",
    "i_number_pos_double_huge_exp.json", "i_number_real_neg_overflow.json", "i_number_real_pos_overflow.json",
    "i_number_real_underflow.json", "i_number_too_big_neg_int.json", "i_number_too_big_pos_int.json",
    "i_number_very_big_negative_int.json",
}


def path_for(path, mode):
    """path as the program names it: a program for Linux runs in WSL, or on
    Linux itself."""
    if mode != "linux" or os.name != "nt":
        return path
    return "/mnt/" + path[0].lower() + path[2:].replace("\\", "/")


def low_first(n, width):
    return format(n, "0%db" % width)[::-1] if width else ""


def table_block(literals, distances, symbols):
    """A last block of DEFLATE: how many bits the code of each symbol has, for the two
    tables, and then symbols, a text of bits. The sizes of 0 to 15 bits have 4 bits each."""
    bits = "101" + low_first(len(literals) - 257, 5) + low_first(len(distances) - 1, 5) + low_first(15, 4)
    bits += "000" * 3 + low_first(4, 3) * 16 + "".join(format(n, "04b") for n in literals + distances) + symbols
    bits += "0" * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8][::-1], 2) for i in range(0, len(bits), 8))


def table_items():
    """Blocks with full tables, and with too few and too many codes, for each number of
    symbols that a table can have. Before them is text for the distances to reach."""
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    text = c.compress(bytes(range(251)) * 120) + c.flush(zlib.Z_SYNC_FLUSH)
    literals = [0] * 97 + [2] + [0] * 158 + [2] + [0] * 28 + [1]    # "a" 10, the end 11, 258 bytes 0
    blocks = []
    for n in range(1, 31):
        more = "0" * max(0, (n - 1) // 2 - 1)       # the bits after the code of the last distance
        one = [0] * (n - 1) + [1]
        blocks += [
            (literals, one, "00" + more + "11"),
            (literals, one, "01" + more + "11"),                    # not a code
            (literals, [0] * n, "1011"),
            (literals, [0] * n, "00" + more + "11"),
            (literals, [0] * (n - 1) + [2], "00" + more + "011"),   # too few
        ]
        if n > 1:
            blocks.append((literals, [1] + one[1:], "01" + more + "11"))
            blocks.append((literals, [1] + [0] * (n - 2) + [2], "010" + more + "11"))
        if n > 2:
            blocks.append((literals, [1, 1] + one[2:], "00" + more + "11"))     # too many
    for n in range(257, 287):
        rest = [0] * (n - 257)
        blocks += [
            ([0] * 256 + [1] + rest, [0], "0"),
            ([0] * 256 + [1] + rest, [0], "1"),
            ([0] * 256 + [2] + rest, [0], "00"),
            ([0] * 97 + [1] + [0] * 158 + [1] + rest, [0], "01"),
            ([1] * 2 + [0] * 254 + [1] + rest, [0], "0"),
        ]
    return [(0, text + table_block(*b)) for b in blocks]


def compress_items():
    """What theirs.bin has: a format (0 DEFLATE, 1 zlib, 2 gzip) and data in it,
    right or damaged."""
    r = random.Random(21)
    items = []
    for k in range(240):
        n = r.choice([0, 1, 5, r.randrange(300), r.randrange(3000)])
        data = bytes(r.choice(b"abcdefgh"[:r.randrange(1, 9)]) for _ in range(n)) if k % 2 else r.randbytes(n // 9) * 9
        c = zlib.compressobj(r.randrange(10), zlib.DEFLATED, WINDOW_BITS[k % 3], 9, r.randrange(5))
        packed = c.compress(data) + c.flush()
        items.append((k % 3, packed))
        for how in range(6):
            bad = bytearray(packed)
            at = r.randrange(len(bad) if how < 3 else min(len(bad), 40))
            if how == 0:
                del bad[at:]
            elif how == 1:
                bad += r.choice([b"\0", b"x", packed])
            elif how == 2:
                bad[at] = r.randrange(256)
            else:
                bad[at] ^= 1 << r.randrange(8)
            items.append((k % 3, bytes(bad)))
    return items + table_items()


WINDOW_BITS = [-15, 15, 31]


def setup_compress(mode):
    return {"files": {"theirs.bin": b"".join(
        bytes([f]) + struct.pack(">I", len(data)) + data for f, data in compress_items())}}


def zlib_unpack(f, data):
    """The bytes that data in format f is for, or None."""
    out = b""
    try:
        while True:
            d = zlib.decompressobj(WINDOW_BITS[f])
            out += d.decompress(data)
            if not d.eof:
                return None
            data = d.unused_data.lstrip(b"\0") if f == 2 else d.unused_data
            if not data:
                return out
            if f != 2:
                return None
    except zlib.error:
        return None


def model_compress(out, s):
    for f, data in compress_items():
        back = zlib_unpack(f, data)
        out.append("BROKEN 0 0" if back is None else "NONE %d %d" % (len(back), zlib.crc32(back)))


def model_base64(out, s=None):
    r = Rand(23)
    for _ in range(300):
        out.append(base64.b64encode(bytes(r.below(256) for _ in range(r.below(100)))).decode())


# Names with letters outside ASCII: std/http does not take them, as it has no tables
# for IDNA. A browser changes them to a name with "xn--" or to ASCII.
URL_NAMES_REFUSED = {
    "http://\xe9@\xe9", "http://GOO\u200b\u2060\ufeffgoo.com", "http://www.foo\u3002bar.com",
    "http://\uff27\uff4f.com", "http://\u4f60\u597d\u4f60\u597d", "https://fa\xdf.ExAmPlE/",
    "http://%E4%BD%A0%E5%A5%BD\u4f60\u597d", "http://\u0442(", "ws://Unicode\u0046\xeate/",
    "http://\uff10\uff38\uff43\uff10\uff0e\uff10\uff12\uff15\uff10\uff0e\uff10\uff11",
    "https://%e2%98%83", "https://a%C2%ADb/",
}


def url_cases():
    """The cases of urltestdata.json; those that are strings are comments."""
    with open(os.path.join(pinned_assets(), "web-platform-tests", "urltestdata.json"), encoding="utf-8") as f:
        return [c for c in json.load(f) if isinstance(c, dict)]


def setup_http(mode):
    def in_hex(text):       # half of a surrogate pair is U+FFFD, as in a browser
        return (text or "").encode("utf-16", "surrogatepass").decode("utf-16", "replace").encode().hex()
    return {"files": {"urls.txt": "".join(
        "%s %s\n" % (in_hex(c.get("base")), in_hex(c["input"])) for c in url_cases()).encode()}}


def model_http(out, s=None):
    ports = {"http:": "80", "ws:": "80", "https:": "443", "wss:": "443"}
    for c in url_cases():
        if c.get("failure") or c["protocol"] not in ports or c["input"] in URL_NAMES_REFUSED:
            out.append("no")
            continue
        out.append(" ".join([
            c["href"], c["protocol"][:-1], c["username"], c["password"], c["hostname"],
            c["port"] or ports[c["protocol"]], c["pathname"], c["search"][1:], c["hash"][1:]]))


def setup_jsonsuite(mode):
    if mode == "wasm":
        return {"args": ["JSONTestSuite"],
                "copy": {"JSONTestSuite": os.path.join(pinned_assets(), "JSONTestSuite")}}
    return {"args": [path_for(os.path.join(pinned_assets(), "JSONTestSuite"), mode)]}


def model_jsonsuite(out, s):
    folder = os.path.join(pinned_assets(), "JSONTestSuite", "test_parsing")
    for name in sorted(os.listdir(folder), key=lambda n: n.encode()):
        ok = name.startswith("y_") or name in JSON_I_ACCEPTED
        out.append("%s %d" % (name, 1 if ok else 0))


def setup_utf8suite(mode):
    if mode == "wasm":
        return {"args": ["UTF-8-test.txt"],
                "copy": {"UTF-8-test.txt": os.path.join(pinned_assets(), "UTF-8-test.txt")}}
    return {"args": [path_for(os.path.join(pinned_assets(), "UTF-8-test.txt"), mode)]}


def model_utf8suite(out, s):
    with open(os.path.join(pinned_assets(), "UTF-8-test.txt"), "rb") as f:
        lines = f.read().split(b"\n")
    for n, line in enumerate(lines, 1):
        try:
            t = line.decode("utf-8")
            out.append("%d 1 %d %d" % (n, len(t), sum(map(ord, t))))
        except UnicodeDecodeError:
            out.append("%d 0" % n)


def model_atomic(out, s=None):
    r = Rand(11)
    for bits in (8, 16, 32, 64):
        for signed in (False, True):
            def cut(v):
                v &= (1 << bits) - 1
                return v - (1 << bits) if signed and v >> (bits - 1) else v
            cells = [cut(r.next()) for _ in range(3)]
            for _ in range(200):
                op = r.below(9)
                v = cut(r.next())
                now = cells[1]
                if op in (0, 5, 6):
                    out.append("load %d" % now)
                elif op in (1, 7, 8):
                    cells[1] = v
                elif op == 2:
                    out.append("swap %d" % now)
                    cells[1] = v
                elif op == 3:
                    out.append("add %d" % now)
                    cells[1] = cut(now + v)
                else:
                    same = r.below(2) != 0
                    out.append("compare_swap %s" % ("true" if same else "false"))
                    if same:
                        cells[1] = v
            out.append("%d %d %d" % tuple(cells))


def model_thread(out, s=None):
    def mix(n):
        z = n * 0x9E3779B97F4A7C15 & M64
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9 & M64
        return z ^ (z >> 27)
    for round in range(20):
        sums = [sum(mix(round * 100000 + k * 1000 + i) for i in range(100 * (k + 1))) & M64 for k in range(16)]
        out.append(" ".join("%d" % v for v in sums + [sum(sums) & M64]))


def ip_text(text):
    """The address text as RFC 5952 writes it, or "no"."""
    ip, _, scope = text.partition("%")
    if "%" in text and not (scope.isdigit() and scope[0] != "0" and int(scope) < 1 << 32):
        return "no"
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return "no"
    if a.version == 4:
        return "no" if "%" in text else str(a)
    if a.ipv4_mapped:           # Python before 3.13 writes it with no dots
        ip = "::ffff:%s" % a.ipv4_mapped
    else:
        ip = str(a)
    return ip + "%" + scope if scope else ip


def model_net(out, s=None):
    r = Rand(21)
    for _ in range(4000):
        parts = r.below(10) if r.below(8) == 0 else 8
        if r.below(6) == 0:
            text = ".".join(str(r.below(260)) for _ in range(4))
        else:
            gap = r.below(12)
            text = ""
            k = 0
            while k < parts:
                if k == gap:
                    text += ":"
                if k > 0:
                    text += ":"
                text += "0" if r.below(3) == 0 else "%x" % (r.next() & 0xFFFF)
                if k > gap:
                    parts -= r.below(2)
                k += 1
            if r.below(5) == 0:
                text += ":1.2.3.4"
        if text and r.below(4) == 0:
            i = r.below(len(text))
            text = text[:i] + ":.0f%g"[r.below(6)] + text[i + 1:]
        out.append("%s %s" % (text, ip_text(text)))


MODELS = {
    "atomic": model_atomic,
    "base64": model_base64,
    "compress": model_compress,
    "cpu": lambda out, s=None: None,
    "crypto": model_crypto,
    "fmt": model_fmt,
    "hash": model_hash,
    "http": model_http,
    "json": model_json,
    "jsonsuite": model_jsonsuite,
    "utf8suite": model_utf8suite,
    "maybe": lambda out, s=None: None,
    "io": model_io,
    "map": model_map,
    "math": model_math,
    "net": model_net,
    "os": model_os,
    "random": model_random,
    "set": model_set,
    "soa": lambda out, s=None: None,
    "sort": model_sort,
    "str": model_str,
    "names": lambda out, s: None,       # these eight do their own checks
    "params": lambda out, s: None,
    "poll": lambda out, s: None,
    "serve": lambda out, s: None,
    "tcp": lambda out, s: None,
    "udp": lambda out, s: None,
    "tls": lambda out, s: None,
    "websocket": lambda out, s: None,
    "thread": model_thread,
    "time": model_time,
    "wycheproof": model_wycheproof,
}

SETUPS = {
    "compress": setup_compress,
    "crypto": setup_crypto,
    "fmt": setup_fmt,
    "http": setup_http,
    "json": setup_json,
    "jsonsuite": setup_jsonsuite,
    "utf8suite": setup_utf8suite,
    "io": setup_io,
    "os": setup_os,
    "time": setup_time,
    "wycheproof": setup_wycheproof,
}


def setup(name, mode):
    """What a runner gives the program of test name in mode (run, exe, linux
    or wasm): args (the words after its name), env (None removes a variable),
    stdin, files (made in its folder first), now (JOY_TEST_NOW set to the
    time just before it starts), copy (files and folders to copy into its
    folder, for wasm), and what it must do: exit (its exit code)
    and stderr (its standard error, when that is checked)."""
    s = {"mode": mode, "args": [], "env": {}, "stdin": b"", "files": {}, "copy": {}, "now": False, "exit": 0, "stderr": None}
    s.update(SETUPS.get(name, lambda mode: {})(mode))
    return s


def expected(name, mode):
    """The standard output that the program of test name must write."""
    out = []
    MODELS[name](out, setup(name, mode))
    return "".join(line + "\n" for line in out).encode()


def setup_json_text(name, mode):
    s = setup(name, mode)
    return json.dumps({"args": s["args"], "env": s["env"], "stdin": s["stdin"].hex(),
                       "files": {k: v.hex() for k, v in s["files"].items()}, "copy": s["copy"],
                       "now": s["now"], "exit": s["exit"],
                       "stderr": None if s["stderr"] is None else s["stderr"].hex()})


def write_all(folder, words):
    """Does the work of "all"; a name that fails does not stop the others."""
    os.makedirs(folder, exist_ok=True)
    problems = 0
    for name, mode in zip(words[::2], words[1::2]):
        path = os.path.join(folder, name + "-" + mode)
        try:
            for end, data in ((".json", setup_json_text(name, mode).encode()), (".out", expected(name, mode))):
                with open(path + ".new", "wb") as f:
                    f.write(data)
                os.replace(path + ".new", path + end)       # so that a file with this name is complete
        except (Exception, SystemExit) as e:
            problems += 1
            sys.stderr.write("%s %s: %r\n" % (name, mode, e))
        print(name, mode, flush=True)
    return problems


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "all":
        sys.exit(1 if write_all(sys.argv[2], sys.argv[3:]) else 0)
    if len(sys.argv) > 1 and sys.argv[1] == "setup":
        sys.stdout.write(setup_json_text(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "exe"))
        return
    sys.stdout.buffer.write(expected(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "exe"))


if __name__ == "__main__":
    main()
