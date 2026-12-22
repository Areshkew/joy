from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
rng = random.Random(20231203)

H, W = 45, 60
grid = [["."] * W for _ in range(H)]
numbers = []

for r in range(H):
    c = 0
    while c < W:
        if rng.random() < 0.30:
            length = rng.randint(1, 3)
            if c + length > W:
                c += 1
                continue
            if c > 0 and grid[r][c - 1].isdigit():
                c += 1
                continue
            text = str(rng.randint(1, 9))
            for _ in range(length - 1):
                text += str(rng.randrange(10))
            for k, ch in enumerate(text):
                grid[r][c + k] = ch
            numbers.append([(r, c + k) for k in range(length)])
            c += length + rng.randint(1, 4)
        else:
            c += rng.randint(1, 2)

adjacent = {}
for idx, cells in enumerate(numbers):
    for r, c in cells:
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W and not grid[nr][nc].isdigit():
                    adjacent.setdefault((nr, nc), set()).add(idx)

pools = {0: [], 1: [], 2: [], 3: []}
for r in range(H):
    for c in range(W):
        if grid[r][c].isdigit():
            continue
        k = len(adjacent.get((r, c), ()))
        pools[min(k, 3)].append((r, c))

stars = set()
for k, wanted in ((2, 32), (1, 8), (0, 8), (3, 8)):
    pool = sorted(pools[k])
    chosen = rng.sample(pool, wanted)
    stars.update(chosen)

star_numbers = set()
for cell in stars:
    star_numbers.update(adjacent.get(cell, ()))

protect_pool = [i for i in range(len(numbers)) if i not in star_numbers]
rng.shuffle(protect_pool)
protected = set(protect_pool[: len(numbers) // 5])
forbidden = set()
for idx in protected:
    for r, c in numbers[idx]:
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W and not grid[nr][nc].isdigit():
                    forbidden.add((nr, nc))

for r, c in stars:
    grid[r][c] = "*"

symbols = "#$+%=@&-/!?"
allowed = [
    (r, c)
    for r in range(H)
    for c in range(W)
    if not grid[r][c].isdigit()
    and (r, c) not in stars
    and (r, c) not in forbidden
]
extra = rng.sample(sorted(allowed), min(len(allowed), 70))
for r, c in extra:
    grid[r][c] = rng.choice(symbols)

lines = ["".join(row) for row in grid]
(HERE / "input.txt").write_bytes(("\n".join(lines) + "\n").encode("ascii"))
