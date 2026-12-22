# aoc2023 day 10: Pipe Maze

Source: Advent of Code 2023, day 10 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 4

## Input

A rectangular grid of H lines, each W characters with no spaces. Characters are `|` (connects north and south), `-` (east and west), `L` (north and east), `J` (north and west), `7` (south and west), `F` (south and east), `.` (ground, no connections), and `S` (starting tile, appears exactly once; its pipe shape is not shown). This input is 19 lines of 27 characters. It contains exactly one simple closed loop of pipe tiles passing through `S`; `S` connects to exactly two of its four orthogonal neighbors, and every other loop tile connects only to its two loop neighbors along the loop. All other pipe tiles and ground tiles are not part of the loop.

## Part 1

Find the single loop starting at `S`, following pipe connections between orthogonally adjacent tiles (the two connections at `S` are the two neighbors whose pipe opens toward `S`). Let L be the number of tiles on the loop, including `S`. Moving along the loop from `S`, the farthest loop tile takes floor(L / 2) steps from `S` (the maximum, over loop tiles, of the shorter of the two distances along the loop from `S`). Print floor(L / 2).

## Part 2

Part 2 was written from memory of the puzzle.

Mark every tile on the main loop found in part 1. Starting from all tiles on the outer border of the grid that are not on the loop, flood fill through non-loop tiles using 4-directional orthogonal steps (up, down, left, right). A tile is enclosed if it is not on the loop and is not reached by this flood fill. Count all enclosed tiles, including ground tiles and non-loop pipe tiles, and print the count. Loop tiles themselves are never counted.

## Examples

Part 1 first example (example.txt):

......
.F--7.
.S..|.
.L--J.
......

The loop has 10 tiles, so part 1 answer is 5. Two tiles are enclosed, so part 2 answer is 2.

Part 1 more complex example (example2.txt):

7F-7|.
.|-L7F
FJ.FJ.
|J.L-7
L--S-J

The loop has 20 tiles, so part 1 answer is 10; part 2 answer is 4.

## Output

Print exactly these two lines, each ending in `\n`:

day 10 part 1: <answer>
day 10 part 2: <answer>