import random
from pathlib import Path

rng = random.Random(20231207)
ranks = "23456789TJQKA"
hands = [
    "AAAAA", "KKKKK", "22222", "99999", "JJJJJ",
    "AA8AA", "K2KKK", "QQQQ9", "7777J", "22223",
    "23332", "77888", "77788", "KKK22", "QQQJJ",
    "TTT98", "QQQJA", "55523", "8889J", "4444A",
    "23432", "KK677", "KTJJT", "A2A33", "JJ992",
    "32T3K", "A23A4", "J2345", "QQ45J", "T9T2K",
    "23456", "9TJQK", "AKQJ9", "A2345", "J7QK9",
]
assert len(hands) == len(set(hands))
while len(hands) < 72:
    h = "".join(rng.choice(ranks) for _ in range(5))
    if h not in hands:
        hands.append(h)
rng.shuffle(hands)
lines = []
for h in hands:
    lines.append(f"{h} {rng.randint(1, 999)}")
out = Path(__file__).resolve().parent / "input.txt"
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")