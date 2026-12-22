import random
from pathlib import Path

rng = random.Random(20231206)
times = []
dists = []
for _ in range(4):
    t = rng.randint(40, 79)
    maxp = (t // 2) * (t - t // 2)
    lo = 100
    hi = min(900, maxp - 1)
    assert hi >= lo
    d = rng.randint(lo, hi)
    times.append(t)
    dists.append(d)

text = "Time:      " + "  ".join(str(t) for t in times) + "\n"
text += "Distance:  " + "  ".join(str(d) for d in dists) + "\n"
out = Path(__file__).resolve().parent / "input.txt"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)