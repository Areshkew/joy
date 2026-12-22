import random

def solve(data):
    lines = data.split(b"\n")
    g = int(lines[0])
    grid = [bytearray(l) for l in lines[1:] if l]
    h, w = len(grid), len(grid[0])
    for _ in range(g):
        new = [bytearray(b"." * w) for _ in range(h)]
        for y in range(h):
            for x in range(w):
                n = sum(1 for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                        if (dy or dx) and 0 <= y + dy < h and 0 <= x + dx < w and grid[y + dy][x + dx] == 35)
                if n == 3 or (n == 2 and grid[y][x] == 35):
                    new[y][x] = 35
        grid = new
    return b"".join(bytes(r) + b"\n" for r in grid), 0

r = random.Random(17)
def rand_grid(h, w):
    return b"".join(bytes(r.choice(b"#..") for _ in range(w)) + b"\n" for _ in range(h))
TESTS = [
    b"1\n.....\n..#..\n..#..\n..#..\n.....\n",
    b"0\n#.\n.#\n",
    b"4\n.#....\n..#...\n###...\n......\n......\n......\n",
    b"3\n#\n",
    b"100\n" + rand_grid(60, 60),
    b"7\n" + rand_grid(5, 60),
]
