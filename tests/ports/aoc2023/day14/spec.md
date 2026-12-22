# aoc2023 day 14: Parabolic Reflector Dish

Source: Advent of Code 2023, day 14 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

A rectangular platform grid: one line per row, every line the same length, characters `.` (empty), `O` (rounded rock that rolls), `#` (cube rock that stays fixed). No spaces or blank lines; file ends with `\n`. Both parts use the same input.

## Part 1

Tilt the platform north: every `O` slides straight up in its column as far as possible until it reaches the top edge, a `#`, or another `O` that is already stopped. The resulting configuration is the same as, in each column from top to bottom, placing each `O` at the next free cell after the most recent `#` or `O`; `#` positions never move and `O`s keep their relative order within each column. Equivalently, within each block of consecutive non-`#` cells, the `O`s occupy the topmost cells of the block and the remaining cells are `.`.

The load contributed by a single `O` at 1-based row `r` (counting from the top, `1 <= r <= H`) is `H - r + 1`, i.e. the number of rows from that rock to the bottom edge including its own row. `#` and `.` contribute 0. Compute the total load after tilting north.

## Part 2

Part 2 was written from memory of the puzzle.

Tilt the platform north, then west, then south, then east; these four tilts in that order make one spin cycle. In each tilt, `O`s roll as far as possible in the tilt direction until blocked by the edge, a `#`, or another `O`, preserving their relative order within each row or column; `#` stays fixed. Note south and east roll toward the high-index edge, so order of processing must respect that.

The control panel runs 1,000,000,000 spin cycles starting from the input configuration. After all cycles, compute the total load on the north support beams using the same load formula as part 1. The sequence of grids is finite, so it eventually repeats; use cycle detection to skip cycles (do not simulate all 1,000,000,000 one by one). Answers fit in signed 64-bit integers.

## Examples

`example.txt`:

```
.O..#.O.
O#..O...
....O.#O
#.O.....
.O#..O..
O....#.O
..O.O...
.#...O#.
```

Part 1 answer: 88 (after tilting north).

Part 2 answer: 53 (after 1,000,000,000 spin cycles).

## Output

Exactly two lines, each ending in `\n`:

```
day 14 part 1: <answer>
day 14 part 2: <answer>
```

`<answer>` is a decimal integer with no leading zeros or sign.
