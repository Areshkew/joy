"""FLOAT-1 reference for tests/joy2/meta/031_float1.joy.

Computes the IEEE 754 results of the test's vectors with exact fractions
(round to nearest, ties to even, subnormal numbers and overflow) and
compares them with the first two lines of the test's .out file. NaN and
infinity results are written as their bits, a NaN with the sign bit 0.

Run:  py tests/joyc/float1_ref.py
"""

import math
import pathlib
import struct
import sys
from fractions import Fraction as F

OUT = pathlib.Path(__file__).resolve().parents[1] / "joy2" / "meta" / "031_float1.out"


def f64(b): return struct.unpack('<d', struct.pack('<Q', b))[0]
def f32(b): return struct.unpack('<f', struct.pack('<I', b))[0]
def round_to(q, single):
    # exact Fraction (or inf/nan float) -> bits, nearest, ties to even
    mbits, emin, emax, bias = (23, -126, 127, 127) if single else (52, -1022, 1023, 1023)
    neg = q < 0; q = abs(q)
    sign = (1 << (31 if single else 63)) if neg else 0
    if q == 0: return sign
    e = q.numerator.bit_length() - q.denominator.bit_length()
    while F(2)**e > q: e -= 1
    while F(2)**(e+1) <= q: e += 1
    if e < emin: e = emin
    ulp = F(2)**(e - mbits)
    m = q / ulp
    n = math.floor(m); r = m - n
    if r > F(1,2) or (r == F(1,2) and n % 2 == 1): n += 1
    if n >= 2**(mbits+1): n //= 2; e += 1
    if e > emax: return sign | (0x7F800000 if single else 0x7FF0000000000000)
    if n < 2**mbits: return sign | n  # subnormal
    return sign | ((e + bias) << mbits) | (n - 2**mbits)
def to32(b): return F(f32(b))
def rd(b): return F(f64(b))


def vectors():
    o = []
    tenth=rd(round_to(F(1,10),False)); fifth=rd(round_to(F(2,10),False)); one=F(1); three=F(3)
    P=lambda q: o.append(round_to(q, False))
    P(tenth+fifth); P(one/three); P(tenth*3); P(one-tenth)
    tiny=rd(1); huge=rd(0x7FEFFFFFFFFFFFFF)
    P(tiny/2); P(tiny*F(3,2)); P(rd(round_to(tiny*3,False))/2)
    o.append(0x7FF0000000000000); o.append(0xFFF0000000000000); o.append(0x7FF0000000000000)
    o.append(0x7FF8000000000000); o.append(0x7FF8000000000000)
    o.append(1<<63); o.append(0); o.append(1<<63)
    P(rd(0x3FF0000000000001)*rd(0x3FEFFFFFFFFFFFFF))
    S=lambda q: o.append(round_to(q, True))
    a=F(16777216); c=F(1); d=to32(round_to(F(1,10),True)); e=to32(round_to(F(2,10),True))
    S(a+c)
    x=to32(round_to(a+c,True)); x=to32(round_to(x+c,True)); S(x+c)
    S(d+e); S(c/3); S(to32(1)/2); o.append(0x7F800000); o.append(0x7FC00000)
    S(to32(round_to(d*d,True))*d)
    for bb in (0x3FF0000010000000,0x3FF0000030000000,0x3FF0000010000001,1,0x47EFFFFFF0000000): S(rd(bb))
    S(tenth); P(d)
    for i in (9007199254740993,9007199254740995,0x7FFFFFFFFFFFFFFF): P(F(i))
    S(F(0x4000004000000001)); S(F(-16777217))
    for u in (0xFFFFFFFFFFFFFFFF,0x8000000000000401,0x8000000000000400): P(F(u))
    S(F(0xFFFFFFFFFFFFFFFF)); S(F(0x8000008000000001)); S(F(0xFFFFFFFF)); P(F(0xFFFFFFFF))
    o.append((-3) & (2**64-1)); o.append(0); o.append(int(rd(0x43EFFFFFFFFFFFFF)))
    o.append(int(to32(0xCF000000)) & (2**64-1)); o.append(int(to32(0x4F7FFFFF)))
    o.append(2+16)
    # integer constants as float literals, and the same integers at run time
    S(F(16777217))
    S(F(16777217))
    P(F(9007199254740993))
    P(F(9007199254740993))
    return o


def main():
    o = vectors()
    want = " ".join(str(v) for v in o) + " \n" + "%d 0\n" % len(o)
    got = OUT.read_bytes().decode("ascii").replace("\r\n", "\n")
    if not got.startswith(want):
        print("031_float1.out differs from the reference:")
        print(want)
        return 1
    print("031_float1.out matches the reference (%d vectors)" % len(o))
    return 0


if __name__ == "__main__":
    sys.exit(main())
