"""Checks exp, log, pow, sin, cos, tan and atan2 of std/math against exact values.

Usage: py tests/std/floats.py <the words of the command that runs floats.joy>

The exact values are whole numbers of 256 bits or more after the point. The error
of a result is its distance to the exact value in ULP: the distance between two f64
next to each other there. LIMITS has the largest error allowed for each function, the
number that lib/std/README.md gives. The results must have the same bits on every
target: RESULTS is the SHA-256 of all of them.
"""
import hashlib
import math
import os
import random
import struct
import subprocess
import sys
import tempfile

NAMES = ["exp", "log", "pow", "sin", "cos", "tan", "atan2"]
LIMITS = [0.52, 0.51, 0.52, 0.54, 0.54, 0.55, 0.51]
RESULTS = "8ebf887297521fa671427e250a1e09e186c60140ca63681774765a223922f32f"

# --- Exact values: whole numbers that stand for v / 2^B ---

B = 256
ONE = 1 << B
LONG = 1600         # the bits of PI for a large angle


def series(n, sign, bits):
    """The arctangent (sign -1) of 1 / n, or that of the hyperbolic tangent (1)."""
    power = total = (1 << bits) // n
    k = 3
    s = sign
    while power:
        power //= n * n
        total += s * (power // k)
        s *= sign
        k += 2
    return total


HALF_PI = 2 * (4 * series(5, -1, LONG) - series(239, -1, LONG))
LN2 = 2 * series(3, 1, B)


def parts(x):
    """m and e with x = m * 2^e, m a whole number."""
    m, e = math.frexp(x)
    return int(m * 2.0 ** 53), e - 53


def shift(v, n):
    return v << n if n >= 0 else v >> -n


def fixed(x):
    m, e = parts(x)
    return shift(m, e + B)


def exp_fixed(v):
    """e^v as a number from 1 to 2 and a power of 2."""
    k = v // LN2
    r = (v - k * LN2) >> 10
    term = total = ONE
    n = 1
    while term:
        term = (term * r >> B) // n
        total += term
        n += 1
    for _ in range(10):
        total = total * total >> B
    return total, k


def log_fixed(x):
    m, k = math.frexp(x)
    if m < 0.71:
        m, k = m * 2, k - 1
    near = math.log(m)          # one step to three times as many digits
    e, p = exp_fixed(fixed(near))
    e = shift(e, p)
    v = fixed(m)
    return fixed(near) + 2 * ((v - e) << B) // (v + e) + k * LN2


def cos_sin(r):
    """The cosine and sine of r, from 0 to PI / 2."""
    r >>= 8
    c, s, term, n = ONE, 0, ONE, 1
    while term:
        term = (term * r >> B) // n
        if n & 1:
            s += -term if n & 2 else term
        else:
            c += -term if n & 2 else term
        n += 1
    for _ in range(8):
        c, s = (c * c - s * s) >> B, 2 * c * s >> B
    return c, s


def angle(x):
    """The cosine and the sine of x, not below 2^-100."""
    m, e = parts(abs(x))
    quarter, r = divmod(shift(m, e + LONG), HALF_PI)
    c, s = cos_sin(r >> (LONG - B))
    for _ in range(quarter & 3):
        c, s = -s, c
    return c, -s if x < 0 else s


def exact(which, a, b):
    """The value of a function as v * 2^e, v with 150 good bits or more."""
    name = NAMES[which]
    if name == "exp":
        v, k = exp_fixed(fixed(a))
        return v, k - B
    if name == "log":
        return log_fixed(a), -B
    if name == "pow":
        m, e = parts(b)
        v = shift(log_fixed(abs(a)) * m, e)
        v, k = exp_fixed(max(-2000 * ONE, min(2000 * ONE, v)))
        if a < 0 and math.fmod(b, 2) != 0:
            v = -v
        return v, k - B
    if name == "atan2":
        return atan2_exact(a, b)
    if abs(a) < 2.0 ** -100:            # x - x^3 / 6, x + x^3 / 3, 1 - x^2 / 2
        m, e = parts(a)
        near = 1 if (name == "sin") == (m > 0) else -1
        return ((ONE - 1), -B) if name == "cos" else ((m << 200) - near, e - 200)
    c, s = angle(a)
    if name == "sin":
        return s, -B
    if name == "cos":
        return c, -B
    return (s << 2 * B) // c, -2 * B


def atan2_exact(y, x):
    my, ey = parts(y)
    mx, ex = parts(x)
    if x > 0 and ey - ex < -160:        # y / x
        return (my << 400) // mx, ey - ex - 400
    low = max(min(ey, ex), max(ey, ex) - 300)
    my = shift(my, ey - low) or (1 if y > 0 else -1)
    mx = shift(mx, ex - low) or (1 if x > 0 else -1)
    near = math.atan2(y, x)             # and the angle from it to the point
    c, s = angle(near)
    d = ((my * c - mx * s) << B) // (mx * c + my * s)
    return fixed(near) + d - (d * d * d >> 2 * B) // 3, -B


def error(result, v, e):
    """How far result is from v * 2^e, in ULP there."""
    if v == 0:
        return 0.0 if result == 0 else math.inf
    ulp = max(v.bit_length() + e - 53, -1074)
    if math.isnan(result):
        return math.inf
    if math.isinf(result):
        most = (1 << 54) - 1            # from here on the nearest f64 is infinite
        good = (result > 0) == (v > 0) and shift(abs(v), 200) >= shift(most, 970 - e + 200)
        return 0.0 if good else math.inf
    m, me = parts(result)
    low = min(e, me, ulp)
    d = abs((m << me - low) - (v << e - low))
    unit = ulp - low
    return (d >> unit - 60 if unit >= 60 else d << 60 - unit) / 2.0 ** 60


# --- The numbers ---

def any_f64(r, low=-1074, high=1023):
    """A number with any exponent from low to high."""
    x = math.ldexp(1 + r.random(), r.randint(low, high))
    return x if r.random() < 0.5 else -x


def near(r, x):
    """x, or a number a few steps from it."""
    for _ in range(r.randrange(4)):
        x = math.nextafter(x, r.choice([-math.inf, math.inf]))
    return x


def number(r, which):
    """Two arguments of a function that give no special case, the same ones on every
    computer: math.log and the like may differ there."""
    name = NAMES[which]
    kind = r.randrange(8)
    if name == "exp":
        if kind < 4:
            return r.uniform(-745.2, 709.8), 0.0
        if kind == 4:
            return any_f64(r, -70, 9) % 700, 0.0
        if kind == 5:                   # results below the normal numbers
            return r.uniform(-745.2, -708), 0.0
        if kind == 6:                   # between two points of the table
            return near(r, (r.randint(-68000, 65000) + 0.5) * (LN2 / ONE) / 64), 0.0
        return r.uniform(-1, 1), 0.0
    if name == "log":
        if kind < 3:
            return abs(any_f64(r)), 0.0
        if kind == 3:
            return 1 + any_f64(r, -52, -2), 0.0
        if kind == 4:                   # the borders of the parts of the table
            return near(r, r.randrange(180, 361) / 256.0), 0.0
        return r.uniform(0.5, 2), 0.0
    if name == "pow":
        if kind == 0:                   # exact, or half way between two f64
            return float(r.randint(1, 50)), float(r.randint(-12, 12))
        if kind == 1:
            return 1 + any_f64(r, -52, -3), any_f64(r, -5, 9) * 2.0 ** r.randint(0, 50)
        if kind == 2:
            return -float(r.randint(2, 3000)), float(r.randint(-80, 80))
        if kind == 3:
            return abs(any_f64(r, -8, 8)), any_f64(r, -8, 5)
        x = abs(any_f64(r)) if kind < 6 else r.uniform(0.3, 3)
        return x, r.choice([r.uniform(-745, 709.7), r.uniform(-745, -708)]) / (log_fixed(x) / ONE or 1.0)
    if name == "atan2":
        if kind == 0:
            return any_f64(r), any_f64(r)
        x = any_f64(r, -300, 300)
        if kind == 1:                   # the borders of the parts of the table
            return near(r, x * (r.randrange(1, 128) / 128.0)), x
        if kind == 2:
            return x * any_f64(r, -64, 64), x
        if kind == 3:
            return any_f64(r, -1074, -1000), any_f64(r, -1074, -1000)
        if kind == 4:
            return any_f64(r, 1000, 1023), any_f64(r, 1000, 1023)
        return any_f64(r, -7, 0), any_f64(r, -7, 0)
    if kind < 3:
        return r.uniform(-0.8, 0.8), 0.0
    if kind == 3:
        return r.uniform(-100, 100), 0.0
    if kind == 4:                       # near a multiple of PI / 2, and half way
        return near(r, r.randint(1, 2 ** r.randint(1, 30)) * math.pi / r.choice([2, 4])), 0.0
    if kind == 5:
        return any_f64(r), 0.0
    if kind == 6:
        return any_f64(r, 15, 60), 0.0
    return r.uniform(-2000000, 2000000), 0.0


# The f64 nearest to a multiple of PI / 2, and other angles that lose the most bits.
HARD = [6381956970095103 * 2.0 ** 797, 6411027962775774 * 2.0 ** -48, 1e22, 1.7976931348623157e308,
        5319372648326541 * 2.0 ** 416, 11.0, 22.0, 355.0, 710.0, 1048576.0, 1048575.9999999999]

INF = math.inf
NAN = math.nan
SPECIAL = [
    ("exp", INF, 0, INF), ("exp", -INF, 0, 0.0), ("exp", NAN, 0, NAN), ("exp", 0.0, 0, 1.0), ("exp", -0.0, 0, 1.0),
    ("exp", 1e300, 0, INF), ("exp", -1e300, 0, 0.0), ("exp", 709.782712893384, 0, 1.7976931348622732e308),
    ("exp", 709.7827128933841, 0, INF), ("exp", -745.1332191019411, 0, 5e-324), ("exp", -745.1332191019412, 0, 0.0),
    ("log", INF, 0, INF), ("log", -INF, 0, NAN), ("log", NAN, 0, NAN), ("log", 0.0, 0, -INF), ("log", -0.0, 0, -INF),
    ("log", -1.0, 0, NAN), ("log", 1.0, 0, 0.0),
    ("sin", 0.0, 0, 0.0), ("sin", -0.0, 0, -0.0), ("sin", INF, 0, NAN), ("sin", -INF, 0, NAN), ("sin", NAN, 0, NAN),
    ("sin", 5e-324, 0, 5e-324), ("cos", 0.0, 0, 1.0), ("cos", -0.0, 0, 1.0), ("cos", INF, 0, NAN), ("cos", NAN, 0, NAN),
    ("tan", 0.0, 0, 0.0), ("tan", -0.0, 0, -0.0), ("tan", -INF, 0, NAN), ("tan", NAN, 0, NAN), ("tan", -5e-324, 0, -5e-324),
    ("pow", NAN, 0.0, 1.0), ("pow", INF, -0.0, 1.0), ("pow", 1.0, NAN, 1.0), ("pow", 1.0, INF, 1.0), ("pow", -1.0, INF, 1.0),
    ("pow", -1.0, -INF, 1.0), ("pow", NAN, 1.0, NAN), ("pow", 2.0, NAN, NAN), ("pow", 0.0, NAN, NAN), ("pow", 0.5, INF, 0.0),
    ("pow", 0.5, -INF, INF), ("pow", -2.0, INF, INF), ("pow", -2.0, -INF, 0.0), ("pow", 0.0, 3.0, 0.0), ("pow", -0.0, 3.0, -0.0),
    ("pow", -0.0, 2.0, 0.0), ("pow", -0.0, 0.5, 0.0), ("pow", 0.0, -3.0, INF), ("pow", -0.0, -3.0, -INF), ("pow", -0.0, -2.0, INF),
    ("pow", -0.0, -0.5, INF), ("pow", 0.0, INF, 0.0), ("pow", 0.0, -INF, INF), ("pow", INF, 0.5, INF), ("pow", INF, -0.5, 0.0),
    ("pow", -INF, 3.0, -INF), ("pow", -INF, 2.0, INF), ("pow", -INF, 0.5, INF), ("pow", -INF, -3.0, -0.0), ("pow", -INF, -2.0, 0.0),
    ("pow", INF, INF, INF), ("pow", INF, -INF, 0.0), ("pow", -8.0, 0.3333333333333333, NAN), ("pow", -2.0, 3.0, -8.0),
    ("pow", -2.0, 9007199254740992.0, INF), ("pow", -0.5, 9007199254740991.0, -0.0), ("pow", 2.0, 1024.0, INF),
    ("pow", 2.0, 1e300, INF), ("pow", 2.0, -1e300, 0.0), ("pow", 2.0, 5e-324, 1.0), ("pow", 2.0, -1074.0, 5e-324),
    ("pow", 5e-324, -1.0, INF), ("pow", 5e-324, 0.5, 2.2227587494850775e-162), ("pow", 10.0, 22.0, 1e22),
    ("atan2", 0.0, 1.0, 0.0), ("atan2", -0.0, 1.0, -0.0), ("atan2", 0.0, -1.0, math.pi), ("atan2", -0.0, -1.0, -math.pi),
    ("atan2", 0.0, 0.0, 0.0), ("atan2", -0.0, 0.0, -0.0), ("atan2", 0.0, -0.0, math.pi), ("atan2", -0.0, -0.0, -math.pi),
    ("atan2", 1.0, 0.0, math.pi / 2), ("atan2", -1.0, -0.0, -math.pi / 2), ("atan2", INF, 1.0, math.pi / 2),
    ("atan2", -INF, 1.0, -math.pi / 2), ("atan2", 1.0, INF, 0.0), ("atan2", -1.0, INF, -0.0), ("atan2", 1.0, -INF, math.pi),
    ("atan2", -1.0, -INF, -math.pi), ("atan2", INF, INF, math.pi / 4), ("atan2", -INF, INF, -math.pi / 4),
    ("atan2", INF, -INF, 2.356194490192345), ("atan2", -INF, -INF, -2.356194490192345), ("atan2", NAN, 1.0, NAN),
    ("atan2", 1.0, NAN, NAN), ("atan2", 5e-324, 1e300, 0.0), ("atan2", 1.0, 1.0, math.pi / 4),
]


def bits(x):
    return 0x7FF8 << 48 if math.isnan(x) else struct.unpack("<Q", struct.pack("<d", x))[0]


def answers(command, calls):
    """The results of the program for the calls, (function, a, b)."""
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "in"), "wb") as f:
            f.write(b"".join(struct.pack("<qdd", *c) for c in calls))
        p = subprocess.run(command + ["in", "out"], cwd=folder, capture_output=True)
        if p.returncode != 0:
            sys.exit("exit code %d: %s" % (p.returncode, p.stderr[-600:]))
        with open(os.path.join(folder, "out"), "rb") as f:
            return struct.unpack("<%dd" % len(calls), f.read())


def worst(command, seed, count):
    """For each function the largest error and its arguments, and all the results."""
    r = random.Random(seed)
    calls = [(k, *number(r, k)) for k in range(len(NAMES)) for _ in range(count)]
    calls += [(k, s * x, 0.0) for k in (3, 4, 5) for x in HARD for s in (1, -1)]
    results = answers(command, calls)
    most = [(0.0, 0.0, 0.0, 0.0)] * len(NAMES)
    for (k, a, b), result in zip(calls, results):
        most[k] = max(most[k], (error(result, *exact(k, a, b)), a, b, result))
    return most, results


def main():
    command = sys.argv[1:]
    bad = []
    special = answers(command, [(NAMES.index(name), a, b) for name, a, b, _ in SPECIAL])
    for (name, a, b, want), got in zip(SPECIAL, special):
        if bits(got) != bits(want):
            bad.append("%s(%r, %r) is %r, not %r" % (name, a, b, got, want))
    most, results = worst(command, 7, 4000)
    for name, limit, (e, a, b, got) in zip(NAMES, LIMITS, most):
        if e > limit:
            bad.append("%s(%r, %r) is %r: an error of %.4f ULP, more than %s" % (name, a, b, got, e, limit))
    digest = hashlib.sha256(struct.pack("<%dQ" % len(results), *map(bits, results))).hexdigest()
    if digest != RESULTS:
        bad.append("the results have other bits: their SHA-256 is " + digest)
    if bad:
        sys.exit("\n".join(bad[:20]))


if __name__ == "__main__":
    main()
