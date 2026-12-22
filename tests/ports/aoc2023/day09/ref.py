import sys
from pathlib import Path


def rows_for(line):
    row = [int(x) for x in line.split()]
    rows = [row]
    while len(row) > 1 and any(x != 0 for x in row):
        row = [b - a for a, b in zip(row, row[1:])]
        rows.append(row)
    return rows


def solve(text):
    p1 = 0
    p2 = 0
    for line in text.strip().splitlines():
        if not line.strip():
            continue
        rows = rows_for(line)
        nxt = 0
        prv = 0
        for row in reversed(rows):
            nxt = row[-1] + nxt
            prv = row[0] - prv
        p1 += nxt
        p2 += prv
    return p1, p2


def main():
    here = Path(__file__).resolve().parent
    ex1, ex2 = solve((here / "example.txt").read_text(encoding="utf-8"))
    assert ex1 == 176, ex1
    assert ex2 == 43, ex2
    p1, p2 = solve((here / "input.txt").read_text(encoding="utf-8"))
    sys.stdout.buffer.write(f"day 09 part 1: {p1}\nday 09 part 2: {p2}\n".encode())


if __name__ == "__main__":
    main()