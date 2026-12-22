import pathlib
import random

rng = random.Random(20231214)
H, W = 20, 20
grid = []
for _ in range(H):
    row = []
    for _ in range(W):
        x = rng.random()
        if x < 0.18:
            row.append("#")
        elif x < 0.43:
            row.append("O")
        else:
            row.append(".")
    grid.append("".join(row))

assert any("O" in row for row in grid)
assert any("#" in row for row in grid)
text = "\n".join(grid) + "\n"
pathlib.Path(__file__).with_name("input.txt").write_bytes(text.encode())
