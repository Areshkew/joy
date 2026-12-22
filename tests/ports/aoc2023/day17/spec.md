# aoc2023 day 17: Clumsy Crucible
Source: Advent of Code 2023, day 17 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 4

## Input
15 lines of 15 digit characters `0`-`9`, no spaces or blank lines. `input.txt` is 15 by 15. The top-left block is the start; the bottom-right block is the destination.

## Part 1
A crucible starts in the top-left block and must reach the bottom-right block, moving one block at a time orthogonally (up, down, left, right). Entering a block costs its digit; the start block is not charged (unless a path later re-enters it, which is allowed and charged normally). The crucible may not reverse direction (no immediate 180-degree turn); after a block it may continue straight, turn left, or turn right. It may move at most 3 consecutive blocks in the same direction before it must turn. The first straight segment starts with the first move (from the top-left corner only right or down is inside the grid) and may have length 1 to 3. The final segment may have any valid length 1 to 3. Minimize total heat loss over all valid paths to the bottom-right block.

## Part 2
Part 2 was written from memory of the puzzle (its text is not public). The crucible is an ultra crucible: it must move at least 4 and at most 10 consecutive blocks in the same direction before it may turn, and its final straight segment into the destination must also be at least 4 blocks long (it cannot stop early after fewer than 4 blocks in a direction). It still cannot reverse; the first segment must be 4 to 10 blocks (first move right or down), and each intermediate segment is 4 to 10 blocks. Minimize total heat loss by the same charging rules.

## Examples

`example.txt`:
```
524183362
276451829
813926475
449275138
635819247
187364592
962543713
351782684
728419356
```
Part 1 answer: 57. Part 2 answer: 67.

`example2.txt` (cheap path; the ultra crucible may not stop early):
```
2222222288
8888888288
8888888288
8888888288
8888888288
8888888222
```
Part 1 answer: 56. Part 2 answer: 64.

## Output
Print exactly two lines, each ending in a newline:
```
day 17 part 1: <answer>
day 17 part 2: <answer>
```