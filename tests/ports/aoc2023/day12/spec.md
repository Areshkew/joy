# aoc2023 day 12: Hot Springs

Source: Advent of Code 2023, day 12 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

One condition record per line, no blank lines, file ends with `\n`. Each line is:

```
<pattern> <group1>,<group2>,...,<groupK>
```

`<pattern>` is a non-empty string of `.` (operational), `#` (damaged), and `?` (unknown). A single space separates it from the group list. The group list is one or more positive decimal integers separated by commas with no spaces, in the order the groups appear from left to right. Both parts use the same input.

## Part 1

For each row, replace every `?` with either `.` or `#` (each `?` independently) so that the maximal contiguous runs of `#` in the resulting row have lengths exactly equal to the listed group sizes, in that order. Every group must be matched, no `#` may be left outside a group, and consecutive groups must be separated by at least one `.`. Count the number of distinct completed rows that satisfy the criteria (different replacements of `?` count separately). Sum these counts over all rows.

## Part 2

Part 2 was written from memory of the puzzle.

Unfold each row five times: the pattern becomes `p?p?p?p?p` where `p` is the original pattern and `?` is a single unknown joining adjacent copies, and the group list becomes the original list repeated five times in order (for example `1,1,3` becomes `1,1,3,1,1,3,1,1,3,1,1,3,1,1,3`). Then count valid completions for the unfolded row exactly as in part 1, and sum over all rows. Results and intermediate counts fit in signed 64-bit integers.

## Examples

`example.txt`:

```
??#.?? 2,1
.???.???. 1,1
#?.?#??.? 2,3
??????#?? 1,4
.##?????.. 4,1
?.?#???.??? 3,2
```

Part 1 per-row counts are 2, 11, 2, 9, 2, 4; total 30.

Part 2 answer: 19206055.

## Output

Exactly two lines, each ending in `\n`:

```
day 12 part 1: <answer>
day 12 part 2: <answer>
```

`<answer>` is a decimal integer with no leading zeros or sign.
