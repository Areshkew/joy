# aoc2023 day 13: Point of Incidence

Source: Advent of Code 2023, day 13 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

Several rectangular patterns of `.` (ash) and `#` (rock), separated by a single blank line. Each pattern is one or more lines of equal length; no spaces; the file ends with `\n`. Patterns are separated by `\n\n` (a blank line), and there is no blank line before the first or after the last pattern. Both parts use the same input.

## Part 1

For each pattern, find a line of reflection that is either vertical (between two adjacent columns, after column `k` for `1 <= k < W`) or horizontal (between two adjacent rows, after row `r` for `1 <= r < H`). The line is a perfect reflection when every cell with a mirrored partner across the line equals its partner: column `k-d` equals column `k+1+d` for `d = 0,1,...` while both columns are inside the pattern (0-indexed: columns `k-1-d` and `k+d`), or rows `r-1-d` and `r+d` are identical for all rows inside the pattern. Cells on the far side with no partner inside the pattern are ignored. Each pattern has exactly one perfect line.

For a vertical line after column `k`, its value is `k` (the number of columns to its left). For a horizontal line after row `r`, its value is `100 * r` (100 times the number of rows above it). Sum these values over all patterns.

## Part 2

Part 2 was written from memory of the puzzle.

Each pattern has exactly one smudge: flipping one cell (`.` to `#` or `#` to `.`) would make a different line of reflection perfect. Equivalently, for each pattern find the unique reflection line (vertical after column `k` or horizontal after row `r`) for which exactly one mirrored pair of cells differs and all other mirrored pairs are equal; cells without a mirrored partner are ignored just as in part 1. A line with zero differences is not the part 2 line. Use the same scoring as part 1 (`k` for a vertical line, `100 * r` for a horizontal line) and sum over all patterns.

## Examples

`example.txt`:

```
..##...
.#..#..
#....#.
#.##.#.
#.##.#.
#....#.
.#..#.#

#...###
..##.##
..##.##
#...###
##.#..#
..#.###
```

Part 1 answer: 203 (first pattern vertical after column 3, second horizontal after row 2).

Part 2 answer: 406.

## Output

Exactly two lines, each ending in `\n`:

```
day 13 part 1: <answer>
day 13 part 2: <answer>
```

`<answer>` is a decimal integer with no leading zeros or sign.
