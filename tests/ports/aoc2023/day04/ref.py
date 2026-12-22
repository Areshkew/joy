from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def parse_cards(text):
    cards = []
    for line in text.splitlines():
        if not line.strip():
            continue
        left, owned_text = line.split("|", 1)
        _label, winning_text = left.split(":", 1)
        winning = set(map(int, winning_text.split()))
        owned = set(map(int, owned_text.split()))
        cards.append(len(winning & owned))
    return cards


def solve(text):
    matches = parse_cards(text)
    part1 = sum(0 if k == 0 else 1 << (k - 1) for k in matches)

    n = len(matches)
    copies = [1] * n
    for i, k in enumerate(matches):
        for j in range(i + 1, min(n, i + 1 + k)):
            copies[j] += copies[i]
    part2 = sum(copies)
    return part1, part2


def main():
    example = (HERE / "example.txt").read_text(encoding="ascii")
    assert solve(example) == (11, 33)

    data = (HERE / "input.txt").read_text(encoding="ascii")
    a1, a2 = solve(data)
    out = f"day 04 part 1: {a1}\nday 04 part 2: {a2}\n"
    sys.stdout.buffer.write(out.encode("ascii"))


if __name__ == "__main__":
    main()
