import sys
from pathlib import Path


def parse(text):
    blocks = []
    cur = []
    for line in text.splitlines():
        if line.strip() == "":
            if cur:
                blocks.append(cur)
                cur = []
        else:
            cur.append(line.strip())
    if cur:
        blocks.append(cur)
    return blocks


def mismatch_v(grid, k):
    W = len(grid[0])
    total = 0
    for d in range(min(k, W - k)):
        lc = k - 1 - d
        rc = k + d
        for row in grid:
            if row[lc] != row[rc]:
                total += 1
    return total


def mismatch_h(grid, r):
    H = len(grid)
    total = 0
    for d in range(min(r, H - r)):
        up = grid[r - 1 - d]
        down = grid[r + d]
        for a, b in zip(up, down):
            if a != b:
                total += 1
    return total


def solve(text, target):
    total = 0
    for grid in parse(text):
        H = len(grid)
        W = len(grid[0])
        found = []
        for k in range(1, W):
            if mismatch_v(grid, k) == target:
                found.append(k)
        for r in range(1, H):
            if mismatch_h(grid, r) == target:
                found.append(100 * r)
        assert len(found) == 1, (grid, found)
        total += found[0]
    return total


base = Path(__file__).resolve().parent
ex = (base / "example.txt").read_text()
assert solve(ex, 0) == 203
assert solve(ex, 1) == 406
inp = (base / "input.txt").read_text()
a = solve(inp, 0)
b = solve(inp, 1)
sys.stdout.buffer.write(f"day 13 part 1: {a}\nday 13 part 2: {b}\n".encode())
