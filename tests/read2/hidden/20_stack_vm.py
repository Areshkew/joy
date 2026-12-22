import re

LABEL = re.compile(rb"([A-Za-z0-9_]{1,30}):")
INT = re.compile(rb"-?[0-9]+")
NAME = re.compile(rb"[A-Za-z0-9_]{1,30}")
NEEDS = {b"pop": 1, b"dup": 1, b"swap": 2, b"add": 2, b"sub": 2, b"mul": 2, b"print": 1, b"jz": 1}

def wrap(v):
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >= 1 << 63 else v

def solve(data):
    lines = data.split(b"\n")[:-1]
    prog = []        # (line number, op, arg) or None
    labels = {}
    errors = []      # (line number, message)
    for n, line in enumerate(lines, 1):
        s = line.strip(b" ")
        if not s:
            prog.append(None)
            continue
        m = LABEL.fullmatch(line)
        if m:
            if m.group(1) in labels:
                errors.append((n, b"duplicate label"))
            else:
                labels[m.group(1)] = n - 1
            prog.append(None)
            continue
        t = s.split()
        op = t[0]
        ok = False
        if op in (b"pop", b"dup", b"swap", b"add", b"sub", b"mul", b"print", b"halt") and len(t) == 1:
            ok = True
        elif op == b"push" and len(t) == 2 and INT.fullmatch(t[1]):
            ok = True
        elif op in (b"jmp", b"jz") and len(t) == 2 and NAME.fullmatch(t[1]):
            ok = True
        if not ok:
            errors.append((n, b"bad instruction"))
            prog.append(None)
            continue
        prog.append((n, op, t[1] if len(t) == 2 else None))
    for p in prog:
        if p and p[1] in (b"jmp", b"jz") and p[2] not in labels:
            errors.append((p[0], b"unknown label"))
    if errors:
        n, msg = min(errors)
        return b"error: %s at line %d\n" % (msg, n), 1
    out, stack, pc, steps = [], [], 0, 0
    while pc < len(prog):
        p = prog[pc]
        pc += 1
        if p is None:
            continue
        steps += 1
        if steps > 1000000:
            out.append(b"error: too many steps\n")
            return b"".join(out), 1
        n, op, arg = p
        if len(stack) < NEEDS.get(op, 0):
            out.append(b"error: stack underflow at line %d\n" % n)
            return b"".join(out), 1
        if op == b"push": stack.append(int(arg))
        elif op == b"pop": stack.pop()
        elif op == b"dup": stack.append(stack[-1])
        elif op == b"swap": stack[-1], stack[-2] = stack[-2], stack[-1]
        elif op in (b"add", b"sub", b"mul"):
            b, a = stack.pop(), stack.pop()
            stack.append(wrap(a + b if op == b"add" else a - b if op == b"sub" else a * b))
        elif op == b"print": out.append(b"%d\n" % stack.pop())
        elif op == b"jmp": pc = labels[arg]
        elif op == b"jz":
            if stack.pop() == 0:
                pc = labels[arg]
        elif op == b"halt": break
    return b"".join(out), 0

TESTS = [
    b"push 3\nloop:\ndup\nprint\npush 1\nsub\ndup\njz done\njmp loop\ndone:\nhalt\n",
    b"push 9223372036854775807\npush 1\nadd\nprint\npush -3\npush 4\nmul\nprint\npush 5\npush 2\nswap\nsub\nprint\n",
    b"push 1\nprint\n\n   \nfoo bar\npush\njmp nowhere\n",
    b"x:\npush 1\njz y\nx:\ny:\nhalt\n",
    b"push 1\nprint\npop\nprint\n",
    b"spin:\njmp spin\n",
    b"  push 7\n  push 0\n  jz skip\n  print\nskip:\n  print\n  jmp gone\n",
    b"push 10\nloop:\ndup\nprint\npush 1\nsub\ndup\njz end\njmp loop\nend:\npop\npush 42\nprint\n",
]
