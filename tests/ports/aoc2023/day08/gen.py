import random
import string
from pathlib import Path

rng = random.Random(20231208)
k = 6
instr = "".join(rng.choice("LR") for _ in range(k))
lengths = [42, 6, 12, 18, 24, 30]
letters = string.ascii_uppercase

# Ordinary names never end in A or Z.
ordinary = [a + b + c for a in letters for b in letters for c in letters
            if c not in ("A", "Z")]
used = set()
oi = 0


def next_ordinary():
    global oi
    name = ordinary[oi]
    oi += 1
    assert name not in used
    used.add(name)
    return name


filler = [next_ordinary() for _ in range(7)]
nodes = {}
for j, name in enumerate(filler):
    nxt = filler[(j + 1) % len(filler)]
    nodes[name] = (nxt, nxt)

for i, L in enumerate(lengths):
    a_name = "AAA" if i == 0 else letters[i] + letters[i] + "A"
    z_name = "ZZZ" if i == 0 else letters[i] + letters[i] + "Z"
    assert a_name not in used and z_name not in used
    used.add(a_name)
    used.add(z_name)
    cyc = [a_name] + [next_ordinary() for _ in range(L - 2)] + [z_name]
    assert len(cyc) == L
    for p, name in enumerate(cyc):
        nxt = cyc[(p + 1) % L]
        if instr[p % k] == "L":
            nodes[name] = (nxt, filler[0])
        else:
            nodes[name] = (filler[0], nxt)

for name, (l, r) in nodes.items():
    assert l in nodes and r in nodes

lines = [instr, ""]
for name in nodes:
    l, r = nodes[name]
    lines.append(f"{name} = ({l}, {r})")
out = Path(__file__).resolve().parent / "input.txt"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")