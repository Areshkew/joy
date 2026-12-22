import sys
from pathlib import Path


def parse(text):
    lines = text.strip("\n").splitlines()
    times = [int(x) for x in lines[0].split(":", 1)[1].split()]
    dists = [int(x) for x in lines[1].split(":", 1)[1].split()]
    assert len(times) == len(dists)
    return times, dists


def ways(t, d):
    # Count h in 0..t with h * (t - h) > d.
    mid = t // 2
    if mid * (t - mid) <= d:
        return 0
    lo, hi = 0, mid
    while lo < hi:
        m = (lo + hi) // 2
        if m * (t - m) > d:
            hi = m
        else:
            lo = m + 1
    return t - 2 * lo + 1


def solve(text):
    times, dists = parse(text)
    p1 = 1
    for t, d in zip(times, dists):
        p1 *= ways(t, d)
    big_t = int("".join(str(x) for x in times))
    big_d = int("".join(str(x) for x in dists))
    p2 = ways(big_t, big_d)
    return p1, p2


def main():
    here = Path(__file__).resolve().parent
    ex1, ex2 = solve((here / "example.txt").read_text(encoding="utf-8"))
    assert ex1 == 1452, ex1
    assert ex2 == 92214, ex2
    p1, p2 = solve((here / "input.txt").read_text(encoding="utf-8"))
    sys.stdout.buffer.write(f"day 06 part 1: {p1}\nday 06 part 2: {p2}\n".encode())


if __name__ == "__main__":
    main()