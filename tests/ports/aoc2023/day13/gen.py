import pathlib
import random

rng = random.Random(20231213)


def mism_v(grid, k):
    W = len(grid[0])
    total = 0
    for d in range(min(k, W - k)):
        lc = k - 1 - d
        rc = k + d
        for row in grid:
            if row[lc] != row[rc]:
                total += 1
    return total


def mism_h(grid, r):
    H = len(grid)
    total = 0
    for d in range(min(r, H - r)):
        up = grid[r - 1 - d]
        down = grid[r + d]
        for a, b in zip(up, down):
            if a != b:
                total += 1
    return total


def valid(grid):
    H = len(grid)
    W = len(grid[0])
    zeros = []
    ones = []
    for k in range(1, W):
        m = mism_v(grid, k)
        if m == 0:
            zeros.append(("v", k))
        if m == 1:
            ones.append(("v", k))
    for r in range(1, H):
        m = mism_h(grid, r)
        if m == 0:
            zeros.append(("h", r))
        if m == 1:
            ones.append(("h", r))
    return len(zeros) == 1 and len(ones) == 1


def make_pal(length):
    half = [rng.choice(".#") for _ in range(length // 2)]
    return half + half[::-1]


patterns = []
for idx in range(6):
    while True:
        if idx % 2 == 0:
            # Mode A: horizontal perfect line, one vertical smudge in the
            # unpaired bottom row (H odd, W even).
            H = rng.choice([9, 11])
            W = rng.choice([10, 12])
            m = (H - 1) // 2
            rows = [None] * H
            for i in range(m):
                row = "".join(make_pal(W))
                rows[i] = row
                rows[H - 2 - i] = row
            last = list(make_pal(W))
            c = rng.randrange(W // 2)
            last[c] = "#" if last[c] == "." else "."
            rows[H - 1] = "".join(last)
        else:
            # Mode B: vertical perfect line, one horizontal smudge in the
            # unpaired right column (W odd, H even).
            W = rng.choice([9, 11])
            H = rng.choice([10, 12])
            m = (W - 1) // 2
            rows = ["".join(make_pal(W - 1)) + rng.choice(".#") for _ in range(H)]
            r = H // 2
            for d in range(min(r, H - r) - 1):
                rows[r + d] = rows[r - 1 - d]
            ch = rows[H - 1][-1]
            rows[0] = rows[H - 1][:-1] + ("#" if ch == "." else ".")
        if valid(rows):
            patterns.append("\n".join(rows))
            break

text = "\n\n".join(patterns) + "\n"
pathlib.Path(__file__).with_name("input.txt").write_bytes(text.encode())
