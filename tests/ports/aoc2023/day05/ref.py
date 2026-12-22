from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def parse(text):
    lines = [line.strip() for line in text.splitlines()]
    if not lines[0].startswith("seeds:"):
        raise ValueError("missing seeds line")
    seeds = list(map(int, lines[0].split(":", 1)[1].split()))
    maps = []
    i = 1
    while i < len(lines):
        if not lines[i]:
            i += 1
            continue
        if not lines[i].endswith(" map:"):
            raise ValueError(f"expected map header, got {lines[i]!r}")
        i += 1
        ranges = []
        while i < len(lines) and lines[i]:
            dst, src, length = map(int, lines[i].split())
            ranges.append((dst, src, length))
            i += 1
        maps.append(ranges)
    return seeds, maps


def apply_value(x, ranges):
    for dst, src, length in ranges:
        if src <= x < src + length:
            return dst + (x - src)
    return x


def part1(seeds, maps):
    best = None
    for seed in seeds:
        x = seed
        for ranges in maps:
            x = apply_value(x, ranges)
        if best is None or x < best:
            best = x
    return best


def merge(intervals):
    intervals.sort()
    merged = []
    for lo, hi in intervals:
        if lo >= hi:
            continue
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def apply_intervals(intervals, ranges):
    source_ranges = sorted((src, src + length, dst) for dst, src, length in ranges)
    out = []
    for lo, hi in intervals:
        cur = lo
        for src, src_end, dst in source_ranges:
            if src_end <= cur:
                continue
            if src >= hi:
                break
            if cur < src:
                out.append((cur, src))
                cur = src
            if cur < hi and cur < src_end:
                end = min(hi, src_end)
                out.append((dst + (cur - src), dst + (end - src)))
                cur = end
            if cur >= hi:
                break
        if cur < hi:
            out.append((cur, hi))
    return merge(out)


def part2(seeds, maps):
    intervals = []
    for i in range(0, len(seeds), 2):
        start, length = seeds[i], seeds[i + 1]
        if length > 0:
            intervals.append((start, start + length))
    for ranges in maps:
        intervals = apply_intervals(intervals, ranges)
    return min(lo for lo, _hi in intervals)


def main():
    example = (HERE / "example.txt").read_text(encoding="ascii")
    ex_seeds, ex_maps = parse(example)
    assert len(ex_maps) == 7
    assert part1(ex_seeds, ex_maps) == 22
    assert part2(ex_seeds, ex_maps) == 14

    data = (HERE / "input.txt").read_text(encoding="ascii")
    seeds, maps = parse(data)
    assert len(maps) == 7
    a1 = part1(seeds, maps)
    a2 = part2(seeds, maps)
    out = f"day 05 part 1: {a1}\nday 05 part 2: {a2}\n"
    sys.stdout.buffer.write(out.encode("ascii"))


if __name__ == "__main__":
    main()
