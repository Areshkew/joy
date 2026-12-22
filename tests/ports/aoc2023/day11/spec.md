# aoc2023 day 11: Cosmic Expansion

Source: Advent of Code 2023, day 11 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 3

## Input

A rectangular grid of `.` (empty space) and `#` (galaxy). Each line is one row of the grid; every line has the same number of characters, at least 1. There are no blank lines. The file ends with `\n`. Both parts use the same input.

## Part 1

Every row that contains no `#` and every column that contains no `#` expands to twice its size (the row or column is duplicated once, inserting one extra row or column). All galaxies keep their relative positions in the expanded grid.

The distance between two galaxies is the length of a shortest up/down/left/right path in the expanded grid. Because nothing blocks movement, this is simply the Manhattan distance between their expanded coordinates:
`|r1 - r2| + |c1 - c2|` (equivalently, the original Manhattan distance plus 1 for every empty row or empty column whose index lies strictly between the two galaxies).

Sum this distance over every unordered pair of distinct galaxies exactly once (`i < j`).

## Part 2

Part 2 was written from memory of the puzzle.

Same as part 1, except each empty row and each empty column expands by a factor of 1,000,000 instead of 2: an empty line occupies 1,000,000 rows or columns, so crossing it adds 1,000,000 to the expanded coordinate difference instead of 1. Equivalently, the distance between two galaxies is the original Manhattan distance plus `(1000000 - 1)` times the number of empty rows and columns strictly between them. Sum over all unordered pairs of galaxies. Answers fit in a signed 64-bit integer.

## Examples

Part 1 (`example.txt`):

```
....#......
..........#
.#.........
...........
.......#...
#..........
...........
....#...#..
```

Part 1 answer: 238.

Part 2 uses the same example. With expansion factor 10 the answer is 814; with factor 1,000,000 the answer is 72000094. ref.py checks 238 (factor 2) and 814 (factor 10) on example.txt.

## Output

Exactly two lines, each ending in `\n`:

```
day 11 part 1: <answer>
day 11 part 2: <answer>
```

`<answer>` is a decimal integer with no leading zeros or sign.
