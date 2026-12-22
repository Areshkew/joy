import random
from collections import deque
from pathlib import Path

rng = random.Random(20231210)
H, W = 19, 27
left, right = 3, 23

# Random upper and lower boundaries of a simply shaped loop.
top = {}
bot = {}
rt = rng.randint(4, 6)
rb = rng.randint(12, 14)
for c in range(left, right + 1):
    if c > left:
        rt = min(6, max(4, rt + rng.choice((-1, 0, 0, 1))))
        rb = min(14, max(12, rb + rng.choice((-1, 0, 0, 1))))
        while rb - rt < 5:
            rb += 1
    top[c] = rt
    bot[c] = rb

path = []
# Top path, left to right.
path.append((top[left], left))
for c in range(left, right):
    r, nr = top[c], top[c + 1]
    if r != nr:
        path.append((r, c + 1))
        path.append((nr, c + 1))
    else:
        path.append((r, c + 1))
# Right vertical, top to bottom.
for r in range(top[right] + 1, bot[right] + 1):
    path.append((r, right))
# Bottom path, right to left.
for c in range(right, left, -1):
    r, nr = bot[c], bot[c - 1]
    if r != nr:
        path.append((r, c - 1))
        path.append((nr, c - 1))
    else:
        path.append((r, c - 1))
# Left vertical, bottom to top (endpoints excluded).
for r in range(bot[left] - 1, top[left], -1):
    path.append((r, left))

assert len(path) == len(set(path)), "loop repeats a cell"
L = len(path)
for i in range(L):
    r0, c0 = path[i]
    r1, c1 = path[(i + 1) % L]
    assert abs(r0 - r1) + abs(c0 - c1) == 1

directions = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
shape = {
    frozenset(("N", "S")): "|",
    frozenset(("E", "W")): "-",
    frozenset(("N", "E")): "L",
    frozenset(("N", "W")): "J",
    frozenset(("S", "W")): "7",
    frozenset(("S", "E")): "F",
}


def dname(dr, dc):
    for name, (rr, cc) in directions.items():
        if (rr, cc) == (dr, dc):
            return name
    raise AssertionError


grid = [["."] * W for _ in range(H)]
s_idx = rng.randrange(L)
for i, (r, c) in enumerate(path):
    if i == s_idx:
        grid[r][c] = "S"
    else:
        rp, cp = path[(i - 1) % L]
        rn, cn = path[(i + 1) % L]
        a = dname(rp - r, cp - c)
        b = dname(rn - r, cn - c)
        grid[r][c] = shape[frozenset((a, b))]

sr, sc = path[s_idx]
near_s = {(sr, sc), (sr - 1, sc), (sr + 1, sc), (sr, sc - 1), (sr, sc + 1)}
loop_set = set(path)
pipe_chars = "-|LJ7F"
for r in range(H):
    for c in range(W):
        if (r, c) in near_s:
            continue
        if (r, c) not in loop_set and rng.random() < 0.10:
            grid[r][c] = rng.choice(pipe_chars)

# Check that S has exactly two pipe neighbors opening toward it.
opening = {
    "|": {"N", "S"}, "-": {"E", "W"}, "L": {"N", "E"},
    "J": {"N", "W"}, "7": {"S", "W"}, "F": {"S", "E"}, ".": set(),
}
opp = {"N": "S", "S": "N", "E": "W", "W": "E"}
cands = 0
for name, (dr, dc) in directions.items():
    rr, cc = sr + dr, sc + dc
    if 0 <= rr < H and 0 <= cc < W:
        ch = grid[rr][cc]
        if ch != "S" and opp[name] in opening.get(ch, set()):
            cands += 1
assert cands == 2, cands

lines = ["".join(row) for row in grid]
out = Path(__file__).resolve().parent / "input.txt"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")