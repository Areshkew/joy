# aoc2023 day 09: Mirage Maintenance

Source: Advent of Code 2023, day 9 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input

One history per line; each line is a nonempty list of integers separated by spaces (negative values would be allowed in general, though this input has only values from 0 to 99). This input has 40 lines with 11 values each, including an all-zero line and a constant line.

## Part 1

For each history, build successive difference rows: from a row `a[0..m-1]` make the row `a[1]-a[0], a[2]-a[1], ..., a[m-1]-a[m-2]`. Repeat until the newest row is all zeros (an all-zero history produces no difference rows; a constant history has one all-zero difference row). Extrapolate the next value to the right: initialize `v = 0` and process the rows from the bottom (all-zero row) upward, setting `v = last_element_of_row + v` for each row including the original history. Sum these next values over all histories.

## Part 2

Part 2 was written from memory of the puzzle.

For each history, extrapolate the value one step to the left of the first element (the previous value), using the same difference rows, and sum those extrapolated values instead. With rows ordered from the original history down to the all-zero row, the previous value is the alternating sum `row0[0] - row1[0] + row2[0] - row3[0] + ...` (equivalently, process rows bottom-up setting `v = first_element_of_row - v`, starting with `v = 0`). The answer may be negative; print it as a signed decimal integer.

## Examples

Example input:

7 11 15 19 23 27
4 6 12 25 48 84
30 24 19 15 12 10

Part 1: the next values are 31, 136 and 9, with sum 176.
Part 2: the previous values are 3, 3 and 37, with sum 43.

## Output

Print exactly these two lines, each ending in `\n`:

day 09 part 1: <answer>
day 09 part 2: <answer>