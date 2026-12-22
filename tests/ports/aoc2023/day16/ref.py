import os, sys
from collections import deque

# directions: 0=right, 1=down, 2=left, 3=up
DR = (0, 1, 0, -1)
DC = (1, 0, -1, 0)
REFLECT = {
    "/": {0: 3, 3: 0, 1: 2, 2: 1},
    "\\": {0: 1, 1: 0, 2: 3, 3: 2},
}


def energized(grid, sr, sc, sd):
    H, W = len(grid), len(grid[0])
    seen = set()
    lit = set()
    q = deque([(sr, sc, sd)])
    while q:
        r, c, d = q.popleft()
        if (r, c, d) in seen:
            continue
        seen.add((r, c, d))
        lit.add((r, c))
        ch = grid[r][c]
        if ch == ".":
            nds = (d,)
        elif ch in "/\\":
            nds = (REFLECT[ch][d],)
        elif ch == "|":
            nds = (d,) if d in (1, 3) else (3, 1)
        else:  # '-'
            nds = (d,) if d in (0, 2) else (2, 0)
        for nd in nds:
            nr, nc = r + DR[nd], c + DC[nd]
            if 0 <= nr < H and 0 <= nc < W and (nr, nc, nd) not in seen:
                q.append((nr, nc, nd))
    return len(lit)


def solve_part1(grid):
    return energized(grid, 0, 0, 0)


def solve_part2(grid):
    H, W = len(grid), len(grid[0])
    best = 0
    for c in range(W):
        best = max(best, energized(grid, 0, c, 1))
        best = max(best, energized(grid, H - 1, c, 3))
    for r in range(H):
        best = max(best, energized(grid, r, 0, 0))
        best = max(best, energized(grid, r, W - 1, 2))
    return best


def read_grid(path):
    with open(path, "r", encoding="utf-8") as f:
        return [line.rstrip("\n") for line in f if line.strip()]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ex = read_grid(os.path.join(here, "example.txt"))
    assert solve_part1(ex) == 19, solve_part1(ex)
    assert solve_part2(ex) == 36, solve_part2(ex)
    grid = read_grid(os.path.join(here, "input.txt"))
    a1 = solve_part1(grid)
    a2 = solve_part2(grid)
    sys.stdout.buffer.write(f"day 16 part 1: {a1}\nday 16 part 2: {a2}\n".encode())


if __name__ == "__main__":
    main()