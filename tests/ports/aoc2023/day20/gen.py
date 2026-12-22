import os

here = os.path.dirname(os.path.abspath(__file__))
branches = [("a", 7), ("b", 9), ("c", 11), ("d", 13)]
lines = []
lines.append("broadcaster -> " + ", ".join(letter + "0" for letter, _ in branches))
for letter, k in branches:
    qs = [f"{letter}{j}" for j in range(k)]
    c = f"{letter}c"
    inv = f"{letter}i"
    for j, q in enumerate(qs):
        dests = [c]
        if j + 1 < k:
            dests.append(qs[j + 1])
        lines.append(f"%{q} -> {', '.join(dests)}")
    lines.append(f"&{c} -> {inv}")
    lines.append(f"&{inv} -> fin")
lines.append("&fin -> rx")
with open(os.path.join(here, "input.txt"), "w", newline="\n") as f:
    for line in lines:
        f.write(line + "\n")