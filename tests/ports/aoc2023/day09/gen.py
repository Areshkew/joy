import random
from pathlib import Path

rng = random.Random(20231209)
lines = []
for i in range(40):
    if i == 0:
        arr = [0] * 11
    elif i == 1:
        v = rng.randint(1, 99)
        arr = [v] * 11
    else:
        arr = [rng.randint(0, 99) for _ in range(11)]
    lines.append(" ".join(str(x) for x in arr))
out = Path(__file__).resolve().parent / "input.txt"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")