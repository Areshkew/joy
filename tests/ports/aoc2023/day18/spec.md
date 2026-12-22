# aoc2023 day 18: Lavaduct Lagoon
Source: Advent of Code 2023, day 18 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input
48 lines, each of the form `D L (#xxxxxx)` with single spaces: `D` is one of `U`, `D`, `L`, `R`; `L` is a positive decimal integer; the last token is `(#` followed by six lowercase hexadecimal digits and `)`. Example: `R 8 (#dc0720)`. The lines form a closed loop; in `input.txt` the decimal commands form a simple closed orthogonal loop, and the hexadecimal commands also form a simple closed orthogonal loop.

## Part 1
Start at a hole at coordinate (0, 0). Each line digs straight in direction `D` (up/down/left/right) for the decimal distance `L` meters, clearing a 1x1x1 cube at each meter entered (including the starting cube at (0,0)). The loop returns to the start. Then dig out the entire interior one meter deep as well. The lagoon's capacity is the number of unit cubes (boundary loop plus interior). Since the loop is a simple closed lattice polygon, compute it as Pick's theorem / shoelace: with doubled signed area `A2 = sum(x_i*y_{i+1} - x_{i+1}*y_i)` and boundary length `B = sum L`, capacity = `(abs(A2) + B) / 2 + 1`. (The color is ignored in Part 1.)

## Part 2
Part 2 was written from memory of the puzzle (its text is not public). The six hexadecimal digits in each line's color actually encode the real dig command, and the direction letter and decimal number are ignored. The first five hexadecimal digits are the distance in hex (a positive integer); the last hexadecimal digit is the direction: `0` = right, `1` = down, `2` = left, `3` = up. Apply these decoded commands to compute the same lagoon capacity as in Part 1 (they form a closed simple loop). The answer can exceed 32-bit range; use 64-bit signed integers.

## Examples

`example.txt`:
```
R 8 (#dc0720)
D 3 (#3d2841)
L 3 (#77ecc2)
D 4 (#6dbe31)
R 2 (#3be1f0)
D 2 (#1b6d21)
L 7 (#9ffc52)
U 4 (#5c8ff3)
R 2 (#1d6190)
U 3 (#519813)
L 2 (#1d6192)
U 2 (#182b93)
```
Part 1 answer: 74. Part 2 answer: 443463776991.

## Output
Print exactly two lines, each ending in a newline:
```
day 18 part 1: <answer>
day 18 part 2: <answer>
```