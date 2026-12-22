import random

def balanced(line):
    stack = []
    pairs = {b")": b"(", b"]": b"[", b"}": b"{"}
    for i in range(len(line)):
        c = line[i:i + 1]
        if c in b"([{":
            stack.append(c)
        elif c in pairs:
            if not stack or stack.pop() != pairs[c]:
                return False
    return not stack

def solve(data):
    return b"".join(b"yes\n" if balanced(l) else b"no\n" for l in data.split(b"\n")[:-1]), 0

r = random.Random(10)
def rand_line():
    return "".join(r.choice("()[]{}ab ") for _ in range(r.randint(0, 30))).encode()
TESTS = [
    b"(a[b]{c})\n([)]\nno brackets\n((\n",
    b"\n",
    b")(\n]\n{[()()]}\n",
    b"".join(rand_line() + b"\n" for _ in range(300)),
    b"(" * 5000 + b")" * 5000 + b"\n" + b"[" * 5000 + b")" * 5000 + b"\n",
]
