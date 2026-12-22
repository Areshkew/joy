from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
rng = random.Random(20231201)

LETTERS = "abcdefghijklmnopqrstuvwxyz"
WORDS = [
    "one", "two", "three", "four", "five",
    "six", "seven", "eight", "nine",
]
OVERLAPS = [
    "eightwo", "oneight", "twone", "threeight",
    "sevenine", "fiveight", "nineight", "eighthree",
]

lines = []
for i in range(240):
    parts = []
    has_char_digit = False
    for _ in range(rng.randint(3, 7)):
        if rng.random() < 0.55:
            if rng.random() < 0.45:
                parts.append(str(rng.randrange(10)))
                has_char_digit = True
            else:
                parts.append(rng.choice(WORDS))
        else:
            n = rng.randint(1, 8)
            parts.append("".join(rng.choice(LETTERS) for _ in range(n)))
    if not has_char_digit:
        parts.append(str(rng.randrange(10)))
    if i % 9 == 0:
        pos = rng.randrange(len(parts) + 1)
        parts.insert(pos, rng.choice(OVERLAPS))
    lines.append("".join(parts))

(HERE / "input.txt").write_bytes(("\n".join(lines) + "\n").encode("ascii"))
