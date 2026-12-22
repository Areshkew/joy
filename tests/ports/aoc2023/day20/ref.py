import os
import sys
from collections import deque


def parse(lines):
    types = {}
    dests = {}
    for line in lines:
        if not line.strip():
            continue
        lhs, rhs = line.split(" -> ")
        if lhs[0] in "%&":
            types[lhs[1:]] = lhs[0]
            name = lhs[1:]
        else:
            types[lhs] = "B"
            name = lhs
        dests[name] = [d.strip() for d in rhs.split(",") if d.strip()]
    inputs = {}
    for name in types:
        inputs[name] = []
    for src, ds in dests.items():
        for d in ds:
            inputs.setdefault(d, []).append(src)
    for name in list(types):
        if name not in dests:
            dests[name] = []
    return types, dests, inputs


def simulate(types, dests, inputs, pushes, stop_at_rx=False):
    on = {n: 0 for n, t in types.items() if t == "%"}
    mem = {n: {src: 0 for src in inputs[n]} for n, t in types.items() if t == "&"}
    lows = 0
    highs = 0
    for press in range(1, pushes + 1):
        q = deque()
        # button sends one low pulse to broadcaster
        lows += 1
        q.append(("broadcaster", 0, "button"))
        while q:
            target, ptype, src = q.popleft()
            t = types.get(target)
            out = None
            if t == "B":
                out = ptype
            elif t == "%":
                if ptype == 0:
                    on[target] ^= 1
                    out = 1 if on[target] else 0
            elif t == "&":
                mem[target][src] = ptype
                out = 0 if all(mem[target].values()) else 1
            if out is not None:
                for d in dests.get(target, []):
                    if out == 0:
                        lows += 1
                    else:
                        highs += 1
                    if stop_at_rx and d == "rx" and out == 0:
                        return press
                    q.append((d, out, target))
    if stop_at_rx:
        return None
    return lows * highs


def read_lines(path):
    with open(path, "r", encoding="utf-8") as f:
        return [line.rstrip("\n") for line in f]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ex1 = parse(read_lines(os.path.join(here, "example.txt")))
    assert simulate(*ex1, 1000) == 33750000
    ex2 = parse(read_lines(os.path.join(here, "example2.txt")))
    assert simulate(*ex2, 1000) == 18140625
    mod = parse(read_lines(os.path.join(here, "input.txt")))
    a1 = simulate(*mod, 1000)
    a2 = simulate(*mod, 100000, stop_at_rx=True)
    assert a2 is not None
    sys.stdout.buffer.write(f"day 20 part 1: {a1}\nday 20 part 2: {a2}\n".encode())


if __name__ == "__main__":
    main()