import re

def trunc_div(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q

def evaluate(line):
    stack = []
    for t in line.split():
        if re.fullmatch(rb"-?[0-9]+", t):
            stack.append(int(t))
        elif t in (b"+", b"-", b"*", b"/"):
            if len(stack) < 2:
                return None
            b, a = stack.pop(), stack.pop()
            if t == b"+": stack.append(a + b)
            elif t == b"-": stack.append(a - b)
            elif t == b"*": stack.append(a * b)
            else:
                if b == 0:
                    return None
                stack.append(trunc_div(a, b))
        else:
            return None
    return stack[0] if len(stack) == 1 else None

def solve(data):
    out, errors = [], 0
    for line in data.split(b"\n")[:-1]:
        v = evaluate(line)
        if v is None:
            errors += 1
            out.append(b"error\n")
        else:
            out.append(b"%d\n" % v)
    return b"".join(out), errors

TESTS = [
    b"3 4 + 2 *\n5 1 2 + 4 * + 3 -\n1 +\n-7 2 /\n",
    b"42\n",
    b"\n1 2\n4 0 /\nx 1 +\n2 3 ^\n",
    b"  10   -3   -  \n-1 -1 *\n7 -2 /\n-8 -2 /\n0 5 -\n",
    b"1000000 1000000 * 3 /\n" * 50 + b"1 2 3 4 5 + + + +\n",
]
