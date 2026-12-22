import pathlib
import random

rng = random.Random(20231212)
lines = []
for _ in range(8):
    while True:
        n = rng.randint(12, 16)
        cells = ["#" if rng.random() < 0.42 else "." for _ in range(n)]
        groups = []
        run = 0
        for ch in cells:
            if ch == "#":
                run += 1
            elif run:
                groups.append(run)
                run = 0
        if run:
            groups.append(run)
        if not (2 <= len(groups) <= 4):
            continue
        p_q = rng.uniform(0.35, 0.65)
        pattern = "".join("?" if rng.random() < p_q else ch for ch in cells)
        if "?" not in pattern:
            continue
        break
    lines.append(pattern + " " + ",".join(str(g) for g in groups))

text = "\n".join(lines) + "\n"
pathlib.Path(__file__).with_name("input.txt").write_bytes(text.encode())
