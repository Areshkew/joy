from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
rng = random.Random(20231204)

N = 180
WEIGHTS = [48, 35, 11, 4, 1.5, 0.3, 0.1, 0.05, 0.02, 0.02, 0.01]

match_counts = rng.choices(range(11), weights=WEIGHTS, k=N)
match_counts[12] = 10
match_counts[47] = 7
match_counts[46] = 0
match_counts[48] = 0

# Keep the total copy count inside signed 64-bit range.
copies = [1] * N
for i, k in enumerate(match_counts):
    for j in range(i + 1, min(N, i + 1 + k)):
        copies[j] += copies[i]
assert sum(copies) < 2**63

lines = []
for card_id, k in enumerate(match_counts, start=1):
    winning = rng.sample(range(1, 100), 10)
    shared = rng.sample(winning, k)
    others = [x for x in range(1, 100) if x not in winning]
    owned = shared + rng.sample(others, 25 - k)
    rng.shuffle(owned)
    winning_text = " ".join(f"{x:2d}" for x in winning)
    owned_text = " ".join(f"{x:2d}" for x in owned)
    lines.append(f"Card {card_id}: {winning_text} | {owned_text}")

(HERE / "input.txt").write_bytes(("\n".join(lines) + "\n").encode("ascii"))
