# aoc2023 day 03: Gear Ratios

Source: Advent of Code 2023, day 3 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

An engine schematic grid of `H` lines, each ending in `\n`, with no blank lines and no spaces; `input.txt` has 45 lines of 60 characters each. Every character is an ASCII digit (`0`-`9`), a period (`.`), or a symbol (any other printable ASCII character used in the grid; `*` is the gear symbol). Digits form numbers as maximal horizontal runs of consecutive digits; a number does not continue across a newline. Numbers in `input.txt` have no leading zero and 1 to 3 digits. The file ends with a newline. The same input.txt is used for both parts.

## Part 1

Every maximal horizontal run of digits is a number. A number is a part number if at least one of its digit cells is adjacent (horizontally, vertically, or diagonally; all 8 neighboring cells) to at least one symbol cell. Periods are not symbols, and digits are not symbols. Include each qualifying number once regardless of how many symbols or symbol-adjacent digits it has, then sum all part numbers.

## Part 2

Part 2 was written from memory of the puzzle.

For each `*` cell (a gear), collect the distinct numbers that have at least one digit in one of the 8 neighboring cells of that `*`. A number is counted only once for a gear even if several of its digits touch that same `*`. If the `*` is adjacent to exactly two distinct numbers, it is a valid gear and its gear ratio is the product of those two numbers. Ignore `*` cells adjacent to 0, 1, or 3 or more numbers. Sum the gear ratios of all valid gears. A number may be adjacent to more than one `*` and then participates in each of those gears' checks.

## Examples

Both parts use the same example (`example.txt`):

```
...58...921
.....*.....
....13.....
$..........
72......4..
.....#.....
..306...88.
...*.....*.
..45.......
.7......6+.
```

Part 1: the numbers are 58, 921, 13, 72, 4, 306, 88, 45, 7, and 6; only 921, 4 and 7 are not adjacent to a symbol, so the answer is 588.

Part 2: the two valid gears are `58 * 13 = 754` and `306 * 45 = 13770`, and the sum of all gear ratios is 14524.

## Output

Print exactly these two lines, each ending in `\n`, and nothing else:

```
day 03 part 1: <answer>
day 03 part 2: <answer>
```

The answers are the decimal integers for `input.txt`.
