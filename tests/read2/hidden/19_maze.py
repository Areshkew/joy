import collections
import random

def solve(data):
    grid = [l for l in data.split(b"\n") if l]
    h, w = len(grid), len(grid[0])
    start = next((y, x) for y in range(h) for x in range(w) if grid[y][x:x + 1] == b"S")
    dist = {start: 0}
    q = collections.deque([start])
    while q:
        y, x = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and grid[ny][nx:nx + 1] != b"#" and (ny, nx) not in dist:
                dist[(ny, nx)] = dist[(y, x)] + 1
                q.append((ny, nx))
    end = next((y, x) for y in range(h) for x in range(w) if grid[y][x:x + 1] == b"E")
    return b"%d\nreachable %d\n" % (dist.get(end, -1), len(dist)), 0

r = random.Random(19)
def rand_maze(h, w, walls):
    cells = [[b"#" if r.random() < walls else b"." for _ in range(w)] for _ in range(h)]
    cells[0][0] = b"S"
    cells[0][1] = cells[1][0] = b"."
    cells[h - 1][w - 1] = b"E"
    return b"".join(b"".join(row) + b"\n" for row in cells)
TESTS = [
    b"S.#.\n.##E\n....\n",
    b"SE\n",
    b"S#E\n",
    b"S\nE\n",
    rand_maze(100, 100, 0.3),
    rand_maze(100, 100, 0.4),
    b"S" + b"." * 98 + b"#\n" +b"".join((b"." * 99 + b"#\n") if i % 2 else (b"#" + b"." * 99 + b"\n") for i in range(98)) + b"." * 99 + b"E\n",
]
