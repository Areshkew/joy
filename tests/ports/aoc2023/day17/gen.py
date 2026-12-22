import os, random

here = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(170017)
N = 15
with open(os.path.join(here, "input.txt"), "w", newline="\n") as f:
    for _ in range(N):
        f.write("".join(str(rng.randint(0, 9)) for _ in range(N)) + "\n")