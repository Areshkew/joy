import sys
from pathlib import Path


def tilt(grid, direction):
    H = len(grid)
    W = len(grid[0])
    g = [list(row) for row in grid]
    if direction == "N":
        for c in range(W):
            dest = 0
            for r in range(H):
                ch = g[r][c]
                if ch == "#":
                    dest = r + 1
                elif ch == "O":
                    if dest != r:
                        g[r][c] = "."
                        g[dest][c] = "O"
                    dest += 1
    elif direction == "S":
        for c in range(W):
            dest = H - 1
            for r in range(H - 1, -1, -1):
                ch = g[r][c]
                if ch == "#":
                    dest = r - 1
                elif ch == "O":
                    if dest != r:
                        g[r][c] = "."
                        g[dest][c] = "O"
                    dest -= 1
    elif direction == "W":
        for r in range(H):
            dest = 0
            for c in range(W):
                ch = g[r][c]
                if ch == "#":
                    dest = c + 1
                elif ch == "O":
                    if dest != c:
                        g[r][c] = "."
                        g[r][dest] = "O"
                    dest += 1
    elif direction == "E":
        for r in range(H):
            dest = W - 1
            for c in range(W - 1, -1, -1):
                ch = g[r][c]
                if ch == "#":
                    dest = c - 1
                elif ch == "O":
                    if dest != c:
                        g[r][c] = "."
                        g[r][dest] = "O"
                    dest -= 1
    return tuple("".join(row) for row in g)


def load(grid):
    H = len(grid)
    total = 0
    for r, row in enumerate(grid):
        total += row.count("O") * (H - r)
    return total


def spin(grid):
    g = tilt(grid, "N")
    g = tilt(g, "W")
    g = tilt(g, "S")
    g = tilt(g, "E")
    return g


def solve2(text, cycles):
    grid = tuple(line.strip() for line in text.splitlines() if line.strip() != "")
    states = [grid]
    seen = {grid: 0}
    while len(states) < cycles + 1:
        nxt = spin(states[-1])
        if nxt in seen:
            start = seen[nxt]
            period = len(states) - start
            idx = start + (cycles - start) % period
            return load(states[idx])
        seen[nxt] = len(states)
        states.append(nxt)
    return load(states[cycles])


def solve1(text):
    grid = tuple(line.strip() for line in text.splitlines() if line.strip() != "")
    return load(tilt(grid, "N"))


base = Path(__file__).resolve().parent
ex = (base / "example.txt").read_text()
assert solve1(ex) == 88
assert solve2(ex, 1000000000) == 53
inp = (base / "input.txt").read_text()
a = solve1(inp)
b = solve2(inp, 1000000000)
sys.stdout.buffer.write(f"day 14 part 1: {a}\nday 14 part 2: {b}\n".encode())
