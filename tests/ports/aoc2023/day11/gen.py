import pathlib
import random

rng = random.Random(20231111)
H, W = 40, 45
empty_rows = {5, 17, 30}
empty_cols = {3, 20, 33, 44}
grid = [["." for _ in range(W)] for _ in range(H)]

for r in range(H):
    if r in empty_rows:
        continue
    for c in range(W):
        if c in empty_cols:
            continue
        if rng.random() < 0.055:
            grid[r][c] = "#"

# Ensure every non-designated row and column contains at least one galaxy.
for r in range(H):
    if r in empty_rows:
        continue
    if "#" not in grid[r]:
        c = rng.choice([c for c in range(W) if c not in empty_cols])
        grid[r][c] = "#"
for c in range(W):
    if c in empty_cols:
        continue
    if all(grid[r][c] != "#" for r in range(H)):
        r = rng.choice([r for r in range(H) if r not in empty_rows])
        grid[r][c] = "#"

text = "\n".join("".join(row) for row in grid) + "\n"
pathlib.Path(__file__).with_name("input.txt").write_bytes(text.encode())
