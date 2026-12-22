from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
LIMITS = {"red": 12, "green": 13, "blue": 14}
COLORS = ("red", "green", "blue")


def parse_games(text):
    games = []
    for line in text.splitlines():
        if not line.strip():
            continue
        left, right = line.split(":", 1)
        game_id = int(left.split()[1])
        reveals = []
        for part in right.split(";"):
            counts = {"red": 0, "green": 0, "blue": 0}
            for amount, color in re.findall(r"(\d+)\s+(red|green|blue)", part):
                counts[color] += int(amount)
            reveals.append(counts)
        games.append((game_id, reveals))
    return games


def part1(games):
    total = 0
    for game_id, reveals in games:
        if all(counts[color] <= LIMITS[color] for counts in reveals for color in COLORS):
            total += game_id
    return total


def part2(games):
    total = 0
    for _game_id, reveals in games:
        minimums = [max(counts[color] for counts in reveals) for color in COLORS]
        total += minimums[0] * minimums[1] * minimums[2]
    return total


def main():
    example = (HERE / "example.txt").read_text(encoding="ascii")
    example_games = parse_games(example)
    assert part1(example_games) == 9
    assert part2(example_games) == 2848

    data = (HERE / "input.txt").read_text(encoding="ascii")
    games = parse_games(data)
    a1 = part1(games)
    a2 = part2(games)
    out = f"day 02 part 1: {a1}\nday 02 part 2: {a2}\n"
    sys.stdout.buffer.write(out.encode("ascii"))


if __name__ == "__main__":
    main()
