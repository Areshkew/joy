import sys
from pathlib import Path


def solve(text, factor):
    grid = [line.strip() for line in text.splitlines() if line.strip() != ""]
    H = len(grid)
    W = len(grid[0])
    galaxies = [(r, c) for r, row in enumerate(grid)
                for c, ch in enumerate(row) if ch == "#"]
    empty_r = [r for r in range(H) if "#" not in grid[r]]
    empty_c = [c for c in range(W)
               if all(grid[r][c] != "#" for r in range(H))]

    def expand_coords(n, empty, positions):
        out = []
        e = 0
        empty_set = set(empty)
        before = {}
        for i in range(n):
            before[i] = e
            if i in empty_set:
                e += 1
        return [p + before[p] * (factor - 1) for p in positions]

    rows = expand_coords(H, empty_r, [g[0] for g in galaxies])
    cols = expand_coords(W, empty_c, [g[1] for g in galaxies])
    pts = list(zip(rows, cols))
    total = 0
    for i in range(len(pts)):
        r1, c1 = pts[i]
        for j in range(i + 1, len(pts)):
            r2, c2 = pts[j]
            total += abs(r1 - r2) + abs(c1 - c2)
    return total


base = Path(__file__).resolve().parent
ex = (base / "example.txt").read_text()
assert solve(ex, 2) == 238
assert solve(ex, 10) == 814
inp = (base / "input.txt").read_text()
a = solve(inp, 2)
b = solve(inp, 1000000)
sys.stdout.buffer.write(f"day 11 part 1: {a}\nday 11 part 2: {b}\n".encode())
