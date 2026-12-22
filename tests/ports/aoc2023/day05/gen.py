from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
rng = random.Random(20231207)

STAGES = [
    "seed-to-soil",
    "soil-to-fertilizer",
    "fertilizer-to-water",
    "water-to-light",
    "light-to-temperature",
    "temperature-to-humidity",
    "humidity-to-location",
]
SPAN = 3_000_000_000


def place_intervals(rng, lengths_and_gaps):
    lengths, gaps = lengths_and_gaps
    cur = gaps[0]
    result = []
    for length, gap in zip(lengths, gaps[1:]):
        result.append((cur, length))
        cur += length + gap
    return result


def make_source_intervals(rng, n):
    while True:
        lengths = [rng.randrange(30_000_000, 110_000_001) for _ in range(n)]
        gaps = [rng.randrange(5_000_000, 55_000_001) for _ in range(n + 1)]
        if sum(lengths) + sum(gaps) <= SPAN:
            return place_intervals(rng, (lengths, gaps))


def make_destination_intervals(rng, lengths):
    while True:
        gaps = [rng.randrange(5_000_000, 55_000_001) for _ in range(len(lengths) + 1)]
        if sum(lengths) + sum(gaps) <= SPAN:
            return place_intervals(rng, (lengths, gaps))


seed_pairs = []
for _ in range(10):
    start = rng.randrange(100_000_000, 2_000_000_001)
    length = rng.randrange(40_000_000, 200_000_001)
    seed_pairs.append((start, length))

maps = []
for _stage in STAGES:
    n = rng.randint(13, 16)
    source = make_source_intervals(rng, n)
    lengths = [length for _start, length in source]
    rng.shuffle(lengths)
    destination = make_destination_intervals(rng, lengths)
    entries = []
    for (src_start, length), (dst_start, _length) in zip(source, destination):
        entries.append((dst_start, src_start, length))
    rng.shuffle(entries)
    maps.append(entries)

out = ["seeds: " + " ".join(str(x) for pair in seed_pairs for x in pair)]
for stage, entries in zip(STAGES, maps):
    out.append("")
    out.append(f"{stage} map:")
    for dst_start, src_start, length in entries:
        out.append(f"{dst_start} {src_start} {length}")

(HERE / "input.txt").write_bytes(("\n".join(out) + "\n").encode("ascii"))
