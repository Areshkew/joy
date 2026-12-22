import random
import re

class Bad(Exception):
    pass

def tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q

def evaluate(line):
    toks = re.findall(rb"[0-9]+|[-+*/%()]|\S", line)
    pos = [0]
    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None
    def take():
        t = peek()
        if t is None:
            raise Bad()
        pos[0] += 1
        return t
    def expr():
        v = term()
        while peek() in (b"+", b"-"):
            op = take()
            w = term()
            v = v + w if op == b"+" else v - w
        return v
    def term():
        v = unary()
        while peek() in (b"*", b"/", b"%"):
            op = take()
            w = unary()
            if op == b"*":
                v = v * w
            elif w == 0:
                raise Bad()
            elif op == b"/":
                v = tdiv(v, w)
            else:
                v = v - tdiv(v, w) * w
        return v
    def unary():
        if peek() == b"-":
            take()
            return -unary()
        t = take()
        if t == b"(":
            v = expr()
            if take() != b")":
                raise Bad()
            return v
        if t.isdigit():
            return int(t)
        raise Bad()
    try:
        v = expr()
        if pos[0] != len(toks):
            raise Bad()
        return v
    except Bad:
        return None

def solve(data):
    out = []
    for line in data.split(b"\n")[:-1]:
        v = evaluate(line)
        out.append(b"error\n" if v is None else b"%d\n" % v)
    return b"".join(out), 0

r = random.Random(18)
def rand_expr(d):
    if d == 0 or r.random() < 0.3:
        return str(r.randint(0, 99))
    k = r.random()
    if k < 0.15:
        return "-" + rand_expr(d - 1)
    if k < 0.3:
        return "(" + rand_expr(d - 1) + ")"
    return rand_expr(d - 1) + r.choice([" + ", "-", " * ", "/", " % "]) + rand_expr(d - 1)
TESTS = [
    b"1 + 2 * 3\n(1+2)*3\n-7 % 2\n2 * (3\n10 / (5 - 5)\n",
    b"\n42\n   7   \n",
    b"8-3-2\n-7/2\n7%-2\n2*-3\n--4\n-(2+1)*2\n1+\n)(\n3 4\n100/7%5\n",
    b"((((((((1))))))))\n2*(3+4)*(5-6)\n1 % 0\n9 a\n",
    "".join(rand_expr(5) + "\n" for _ in range(400)).encode(),
]
