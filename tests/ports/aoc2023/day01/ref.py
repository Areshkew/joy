from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent

WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
}


def calibration(line, spelled):
    first = None
    last = None
    for i, ch in enumerate(line):
        value = None
        if "0" <= ch <= "9":
            value = ord(ch) - ord("0")
        elif spelled:
            for word, number in WORDS.items():
                if line.startswith(word, i):
                    value = number
                    break
        if value is not None:
            if first is None:
                first = value
            last = value
    if first is None:
        raise ValueError(f"line has no digit: {line!r}")
    return first * 10 + last


def solve(text, spelled):
    return sum(calibration(line, spelled) for line in text.splitlines())


def main():
    example = (HERE / "example.txt").read_text(encoding="ascii")
    assert solve(example, False) == 247
    example2 = (HERE / "example2.txt").read_text(encoding="ascii")
    assert solve(example2, True) == 415

    data = (HERE / "input.txt").read_text(encoding="ascii")
    part1 = solve(data, False)
    part2 = solve(data, True)
    out = f"day 01 part 1: {part1}\nday 01 part 2: {part2}\n"
    sys.stdout.buffer.write(out.encode("ascii"))


if __name__ == "__main__":
    main()
