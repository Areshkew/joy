from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
rng = random.Random(20231202)

COLORS = ("red", "green", "blue")
LIMITS = (12, 13, 14)
GAMES = 100


def max_counts_for(game_id):
    if game_id == 1:
        return [12, 13, 14]
    if game_id == 2:
        return [4, 2, 15]
    if game_id == 3:
        return [13, 1, 1]
    if rng.random() < 0.35:
        return [rng.randint(1, LIMITS[c]) for c in range(3)]
    counts = [rng.randint(1, LIMITS[c] + 6) for c in range(3)]
    while counts[0] <= LIMITS[0] and counts[1] <= LIMITS[1] and counts[2] <= LIMITS[2]:
        c = rng.randrange(3)
        counts[c] = LIMITS[c] + rng.randint(1, 5)
    return counts


lines = []
for game_id in range(1, GAMES + 1):
    maxc = max_counts_for(game_id)
    n_subsets = rng.randint(3, 5)
    subsets = [[0, 0, 0] for _ in range(n_subsets)]
    for s in range(n_subsets):
        for c in range(3):
            if rng.random() < 0.72:
                subsets[s][c] = rng.randint(1, maxc[c])
        if all(v == 0 for v in subsets[s]):
            c = rng.randrange(3)
            subsets[s][c] = rng.randint(1, maxc[c])
    if game_id == 1:
        subsets[-1] = list(maxc)
    for c in range(3):
        if max(subsets[s][c] for s in range(n_subsets)) < maxc[c]:
            s = rng.randrange(n_subsets)
            subsets[s][c] = maxc[c]
    rendered = []
    for subset in subsets:
        order = [0, 1, 2]
        rng.shuffle(order)
        entries = [f"{subset[c]} {COLORS[c]}" for c in order if subset[c] > 0]
        rendered.append(", ".join(entries))
    lines.append(f"Game {game_id}: " + "; ".join(rendered))

(HERE / "input.txt").write_bytes(("\n".join(lines) + "\n").encode("ascii"))
