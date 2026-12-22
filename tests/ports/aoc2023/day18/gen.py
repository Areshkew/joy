import os, random

here = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(180018)


def simple_polygon(k, big):
    if big:
        def gap(): return rng.randint(1000, 20000)
        def pick():
            while True:
                b = rng.randint(0, 5000)
                t = b + rng.randint(400000, 500000)
                yield b, t
    else:
        def gap(): return rng.randint(1, 12)
        def pick():
            while True:
                b = rng.randint(0, 5)
                t = b + rng.randint(7, 14)
                yield b, t
    xs = [0]
    for _ in range(k):
        xs.append(xs[-1] + gap())
    gen = pick()
    B = []
    T = []
    for _ in range(k):
        while True:
            b, t = next(gen)
            if (not B or b != B[-1]) and (not T or t != T[-1]):
                break
        B.append(b)
        T.append(t)
    edges = []
    for i in range(k):
        edges.append(("R", xs[i + 1] - xs[i]))
        if i < k - 1:
            if B[i + 1] > B[i]:
                edges.append(("U", B[i + 1] - B[i]))
            else:
                edges.append(("D", B[i] - B[i + 1]))
    if T[k - 1] > B[k - 1]:
        edges.append(("U", T[k - 1] - B[k - 1]))
    else:
        edges.append(("D", B[k - 1] - T[k - 1]))
    for i in range(k - 1, -1, -1):
        edges.append(("L", xs[i + 1] - xs[i]))
        if i > 0:
            if T[i - 1] > T[i]:
                edges.append(("U", T[i - 1] - T[i]))
            else:
                edges.append(("D", T[i] - T[i - 1]))
    if T[0] > B[0]:
        edges.append(("D", T[0] - B[0]))
    else:
        edges.append(("U", B[0] - T[0]))
    assert len(edges) == 4 * k
    x = y = 0
    dxdy = {"R": (1, 0), "L": (-1, 0), "U": (0, 1), "D": (0, -1)}
    for d, l in edges:
        dx, dy = dxdy[d]
        x += dx * l
        y += dy * l
    assert (x, y) == (0, 0)
    return edges


k = 12
A = simple_polygon(k, False)
B = simple_polygon(k, True)
code = {"R": 0, "D": 1, "L": 2, "U": 3}
lines = []
for (da, la), (db, lb) in zip(A, B):
    assert 1 <= lb <= 0xFFFFF
    color = f"{lb:05x}{code[db]:x}"
    lines.append(f"{da} {la} (#{color})")
with open(os.path.join(here, "input.txt"), "w", newline="\n") as f:
    for line in lines:
        f.write(line + "\n")