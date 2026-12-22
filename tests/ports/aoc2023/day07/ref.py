import sys
from collections import Counter
from pathlib import Path


def kind(counts):
    c = sorted(counts, reverse=True)
    if c == [5]:
        return 6
    if c == [4, 1]:
        return 5
    if c == [3, 2]:
        return 4
    if c == [3, 1, 1]:
        return 3
    if c == [2, 2, 1]:
        return 2
    if c == [2, 1, 1, 1]:
        return 1
    return 0


def type1(hand):
    return kind(Counter(hand).values())


def type2(hand):
    jokers = hand.count("J")
    if jokers == 5:
        return 6
    c = Counter(ch for ch in hand if ch != "J")
    top = max(c.values()) + jokers
    rest = sorted((v for v in c.values()), reverse=True)
    # replace the largest count by top; the rest are the other labels
    rest.remove(max(c.values()))
    return kind([top] + rest)


def solve(text, joker):
    rows = []
    for line in text.strip().splitlines():
        hand, bid = line.split()
        rows.append((hand, int(bid)))
    if joker:
        order = "J23456789TQKA"
        tfn = type2
    else:
        order = "23456789TJQKA"
        tfn = type1
    value = {ch: i for i, ch in enumerate(order)}
    rows.sort(key=lambda r: (tfn(r[0]), [value[ch] for ch in r[0]]))
    total = 0
    for rank, (hand, bid) in enumerate(rows, 1):
        total += bid * rank
    return total


def main():
    here = Path(__file__).resolve().parent
    text = (here / "example.txt").read_text(encoding="utf-8")
    assert solve(text, False) == 2579
    assert solve(text, True) == 2543
    data = (here / "input.txt").read_text(encoding="utf-8")
    p1 = solve(data, False)
    p2 = solve(data, True)
    sys.stdout.buffer.write(f"day 07 part 1: {p1}\nday 07 part 2: {p2}\n".encode())


if __name__ == "__main__":
    main()