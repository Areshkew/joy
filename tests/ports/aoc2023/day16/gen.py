import os, random

rng = random.Random(160015)
W = H = 30
chars = "." * 50 + "/" * 14 + "\\" * 14 + "|" * 11 + "-" * 11
grid = [[rng.choice(chars) for _ in range(W)] for _ in range(H)]
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "input.txt"), "w", newline="\n") as f:
    for row in grid:
        f.write("".join(row) + "\n")