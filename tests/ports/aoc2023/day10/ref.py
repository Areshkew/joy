import sys
from collections import deque
from pathlib import Path

DIRS = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
PIPE = {
    "|": {"N", "S"},
    "-": {"E", "W"},
    "L": {"N", "E"},
    "J": {"N", "W"},
    "7": {"S", "W"},
    "F": {"S", "E"},
}
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}


def starts_for_s(grid, sr, sc):
    out = []
    for d, (dr, dc) in DIRS.items():
        rr, cc = sr + dr, sc + dc
        if 0 <= rr < len(grid) and 0 <= cc < len(grid[0]):
            ch = grid[rr][cc]
            if ch in PIPE and OPP[d] in PIPE[ch]:
                out.append((rr, cc, d))
    assert len(out) == 2, out
    return out


def loop_cells(grid):
    H, W = len(grid), len(grid[0])
    sr = sc = None
    for r in range(H):
        for c in range(W):
            if grid[r][c] == "S":
                sr, sc = r, c
    assert sr is not None
    s_neighbors = starts_for_s(grid, sr, sc)
    # direction from S to first neighbor is d; from neighbor back to S is OPP[d]
    nr, nc, d0 = s_neighbors[0]
    loop = [(sr, sc)]
    prev = (sr, sc)
    cur = (nr, nc)
    while cur != (sr, sc):
        loop.append(cur)
        r, c = cur
        ch = grid[r][c]
        assert ch in PIPE, ch
        # direction from cur back to prev
        back = None
        for d, (dr, dc) in DIRS.items():
            if (r + dr, c + dc) == prev:
                back = d
                break
        assert back is not None
        fwd = [x for x in PIPE[ch] if x != back]
        assert len(fwd) == 1, (cur, ch, back)
        dr, dc = DIRS[fwd[0]]
        prev, cur = cur, (r + dr, c + dc)
    return loop


def solve(text):
    grid = text.strip("\n").splitlines()
    loop = loop_cells(grid)
    loop_set = set(loop)
    p1 = len(loop) // 2
    H, W = len(grid), len(grid[0])
    outside = [[False] * W for _ in range(H)]
    q = deque()
    for r in range(H):
        for c in range(W):
            if (r == 0 or r == H - 1 or c == 0 or c == W - 1) and (r, c) not in loop_set:
                if not outside[r][c]:
                    outside[r][c] = True
                    q.append((r, c))
    while q:
        r, c = q.popleft()
        for dr, dc in DIRS.values():
            rr, cc = r + dr, c + dc
            if 0 <= rr < H and 0 <= cc < W and not outside[rr][cc] and (rr, cc) not in loop_set:
                outside[rr][cc] = True
                q.append((rr, cc))
    p2 = 0
    for r in range(H):
        for c in range(W):
            if (r, c) not in loop_set and not outside[r][c]:
                p2 += 1
    return p1, p2


def main():
    here = Path(__file__).resolve().parent
    ex = solve((here / "example.txt").read_text(encoding="utf-8"))
    assert ex == (5, 2), ex
    ex2 = solve((here / "example2.txt").read_text(encoding="utf-8"))
    assert ex2 == (10, 4), ex2
    p1, p2 = solve((here / "input.txt").read_text(encoding="utf-8"))
    sys.stdout.buffer.write(f"day 10 part 1: {p1}\nday 10 part 2: {p2}\n".encode())


if __name__ == "__main__":
    main()