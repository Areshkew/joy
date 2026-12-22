import sys
from functools import lru_cache
from pathlib import Path


def count_row(pattern, groups):
    n = len(pattern)
    k = len(groups)

    @lru_cache(maxsize=None)
    def f(i, gi, cur):
        # gi = number of completed groups, cur = current # run length
        # (belonging to group index gi when cur > 0)
        if i == n:
            if cur == 0:
                return 1 if gi == k else 0
            return 1 if (gi + 1 == k and cur == groups[gi]) else 0
        c = pattern[i]
        total = 0
        # Place '#'
        if c in "#?" and gi < k and cur < groups[gi]:
            total += f(i + 1, gi, cur + 1)
        # Place '.'
        if c in ".?":
            if cur == 0:
                total += f(i + 1, gi, 0)
            elif cur == groups[gi]:
                total += f(i + 1, gi + 1, 0)
        return total

    return f(0, 0, 0)


def parse(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        pattern, nums = line.split()
        groups = [int(x) for x in nums.split(",")]
        rows.append((pattern, groups))
    return rows


def part1(rows):
    return sum(count_row(p, g) for p, g in rows)


def part2(rows):
    total = 0
    for p, g in rows:
        total += count_row("?".join([p] * 5), g * 5)
    return total


base = Path(__file__).resolve().parent
ex = parse((base / "example.txt").read_text())
assert part1(ex) == 30
assert part2(ex) == 19206055
inp = parse((base / "input.txt").read_text())
a = part1(inp)
b = part2(inp)
sys.stdout.buffer.write(f"day 12 part 1: {a}\nday 12 part 2: {b}\n".encode())
