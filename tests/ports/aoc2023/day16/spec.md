# aoc2023 day 16: The Floor Will Be Lava
Source: Advent of Code 2023, day 16 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input
30 lines of 30 characters, no spaces or blank lines. Each character is `.` (empty), `/` or `\` (mirror), `|` or `-` (splitter). The grid is square; input.txt is 30 by 30.

## Part 1
A beam enters the top-left tile (row 0, column 0) heading right. It moves one tile at a time in its current direction. At each tile:
- `.`: continue in the same direction.
- `/`: reflect 90 degrees: right->up, up->right, left->down, down->left.
- `\`: reflect 90 degrees: right->down, down->right, left->up, up->left.
- `|`: if moving vertically (up or down), continue; if moving horizontally (left or right), split into two beams, one moving up and one moving down.
- `-`: if moving horizontally (left or right), continue; if moving vertically (up or down), split into two beams, one moving left and one moving right.
A beam that would leave the grid disappears. Beams do not interact. A tile is energized if any beam occupies (passes into, reflects in, or splits in) it. A beam state is (row, column, direction); if the same state is reached again, that beam's further path repeats and can be ignored. Count the number of distinct energized tiles.

## Part 2
Part 2 was written from memory of the puzzle (its text is not public). Instead of only entering at the top-left heading right, consider every configuration where a beam enters the grid from outside an edge tile heading inward: for each tile in the top row heading down, each tile in the bottom row heading up, each tile in the left column heading right, and each tile in the right column heading left (corners are tried once per edge, so 4*30 = 120 starting configurations). For each, count energized tiles by the Part 1 rules. Report the maximum count.

## Examples

`example.txt` (10 by 10):
```
..-..\....
..|...\...
/......|..
..\-...../
.....-....
..\....-./
.|..../.\.
-...//....
..-....|..
.\.../.-..
```
Part 1 beam starts at top-left heading right: 19 energized tiles. Part 2 maximum over all edge entries: 36.

## Output
Print exactly two lines, each ending in a newline:
```
day 16 part 1: <answer>
day 16 part 2: <answer>
```