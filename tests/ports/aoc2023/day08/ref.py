import re
import sys
from pathlib import Path

NODE_RE = re.compile(r"^([A-Z0-9]{3}) = \(([A-Z0-9]{3}), ([A-Z0-9]{3})\)$")


def parse(text):
    lines = text.strip("\n").splitlines()
    instr = lines[0].strip()
    nodes = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        m = NODE_RE.match(line.strip())
        assert m, line
        name, l, r = m.groups()
        nodes[name] = (l, r)
    return instr, nodes


def part1(instr, nodes, start="AAA", target="ZZZ"):
    pos = start
    steps = 0
    k = len(instr)
    while pos != target:
        l, r = nodes[pos]
        pos = l if instr[steps % k] == "L" else r
        steps += 1
    return steps


def part2(instr, nodes):
    pos = [n for n in nodes if n.endswith("A")]
    steps = 0
    k = len(instr)
    while not all(p.endswith("Z") for p in pos):
        c = instr[steps % k]
        if c == "L":
            pos = [nodes[p][0] for p in pos]
        else:
            pos = [nodes[p][1] for p in pos]
        steps += 1
    return steps


def main():
    here = Path(__file__).resolve().parent
    ex_instr, ex_nodes = parse((here / "example.txt").read_text(encoding="utf-8"))
    assert part1(ex_instr, ex_nodes) == 3
    ex2_instr, ex2_nodes = parse((here / "example2.txt").read_text(encoding="utf-8"))
    assert part2(ex2_instr, ex2_nodes) == 10
    instr, nodes = parse((here / "input.txt").read_text(encoding="utf-8"))
    p1 = part1(instr, nodes)
    p2 = part2(instr, nodes)
    sys.stdout.buffer.write(f"day 08 part 1: {p1}\nday 08 part 2: {p2}\n".encode())


if __name__ == "__main__":
    main()