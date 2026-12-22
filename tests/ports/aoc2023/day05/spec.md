# aoc2023 day 05: If You Give A Seed A Fertilizer

Source: Advent of Code 2023, day 5 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

The almanac, ending in `\n`. The first line is `seeds: ` followed by 20 nonnegative decimal integers separated by single spaces (`input.txt` has 10 start/length pairs). A blank line follows. Then there are exactly seven map sections in this fixed order:

```
seed-to-soil map:
soil-to-fertilizer map:
fertilizer-to-water map:
water-to-light map:
light-to-temperature map:
temperature-to-humidity map:
humidity-to-location map:
```

Each header line is followed by 13 to 16 lines, each with three nonnegative decimal integers `destination_start source_start length` separated by single spaces (`length > 0`). Within one map the source ranges `[source_start, source_start + length)` are pairwise disjoint; the lines in a map may be in any order. Blank lines separate sections; there is no blank line after the final map line and no trailing spaces. All numbers, mapped values, and answers fit in signed 64-bit integers. The same input.txt is used for both parts.

## Part 1

The integers on the `seeds:` line are the initial seed numbers. For each seed, apply the seven maps in order, always using the output of one map as the input to the next. In a map, if the current value `x` lies in a range with `source_start <= x < source_start + length`, its result is `destination_start + (x - source_start)`. Otherwise `x` is unchanged. Find the minimum final location value over all initial seeds.

## Part 2

Part 2 was written from memory of the puzzle.

The `seeds:` line is instead interpreted as consecutive pairs `(start, length)`, left to right. Each pair describes every seed number from `start` through `start + length - 1` inclusive (for example, `37 11` means seeds 37 through 47). Apply the same seven maps in order to every seed in all of these ranges, and find the minimum final location. The ranges are large (lengths are tens to hundreds of millions in `input.txt`), so this must be done by splitting and mapping intervals, not by enumerating every seed. The minimum location can come from the interior of a seed range. Both the minimum location and all intermediate values fit in signed 64-bit integers.

## Examples

Both parts use the same example (`example.txt`):

```
seeds: 37 11 82 9

seed-to-soil map:
70 40 6
40 70 6

soil-to-fertilizer map:
5 80 10
80 5 10

fertilizer-to-water map:
20 35 12
35 20 12

water-to-light map:
0 50 25
50 0 25

light-to-temperature map:
90 22 8
22 90 8

temperature-to-humidity map:
14 64 20
64 14 20

humidity-to-location map:
100 0 9
3 100 9
```

Part 1: the locations for seeds 37, 11, 82, and 9 are 22, 86, 57, and 84, so the answer is 22.

Part 2: the seed ranges are 37-47 and 82-90, and the minimum location among them is 14 (from seed 89), so the answer is 14.

## Output

Print exactly these two lines, each ending in `\n`, and nothing else:

```
day 05 part 1: <answer>
day 05 part 2: <answer>
```

The answers are the decimal integers for `input.txt`.
