import os, random, string

here = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(190019)
M = 28
K = 40

names = ["in"]
used = {"in"}
while len(names) < M:
    n = "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(2, 4)))
    if n not in used and n not in ("A", "R"):
        used.add(n)
        names.append(n)

wf_lines = []
for i in range(M):
    rules = []
    for _ in range(rng.randint(1, 3)):
        cat = rng.choice("xmas")
        op = rng.choice("<>")
        th = rng.randint(50, 3950)
        dest = rng.choice(["A", "R"] + names[i + 1:])
        rules.append(f"{cat}{op}{th}:{dest}")
    if i < M - 1:
        final = names[i + 1]
    else:
        final = rng.choice(["A", "R"])
    rules.append(final)
    wf_lines.append(f"{names[i]}{{{','.join(rules)}}}")

part_lines = []
for _ in range(K):
    vals = {c: rng.randint(1, 4000) for c in "xmas"}
    part_lines.append("{x=%d,m=%d,a=%d,s=%d}" % (vals["x"], vals["m"], vals["a"], vals["s"]))

with open(os.path.join(here, "input.txt"), "w", newline="\n") as f:
    for line in wf_lines:
        f.write(line + "\n")
    f.write("\n")
    for line in part_lines:
        f.write(line + "\n")