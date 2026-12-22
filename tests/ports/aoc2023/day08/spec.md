# aoc2023 day 08: Haunted Wasteland

Source: Advent of Code 2023, day 8 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 3

## Input

The first line is a nonempty string of `L` and `R` characters. After one blank line come node definitions, one per line, in the exact form `XXX = (YYY, ZZZ)`, where each name is exactly three uppercase letters or digits (three uppercase letters A-Z in this input; the part 2 example uses names like `55A`). Every node name used as a left or right target is defined by some line, and each node name is defined once. In this input `AAA` and `ZZZ` are present, and the network has 139 node lines.

## Part 1

Start at node `AAA` and count steps until the current node is `ZZZ`. On each step, if the instruction at index (steps taken so far) mod (length of the instruction line) is `L`, move to the left target of the current node; if it is `R`, move to the right target. The instruction line repeats from its first character as often as needed. Print the number of steps taken to first reach `ZZZ`.

## Part 2

Part 2 was written from memory of the puzzle.

Start at every node whose name ends in `A`, one ghost per such node. All ghosts move at the same time; on each step every ghost follows the same current instruction character (index = steps taken so far mod instruction line length) using its own node's left or right target. Count the steps until every ghost's current node name ends in `Z`, and print that step count. For this input, each ghost starting at an `...A` node follows a cycle of length L (a multiple of the instruction line length) that contains exactly one `...Z` node, and the ghost is at that `Z` node at steps L-1, 2L-1, 3L-1, ...; therefore all ghosts are at a `Z` node together for the first time at lcm(L) - 1. You may either simulate the steps (the answer is small) or compute that LCM.

## Examples

Part 1, first example (example.txt):

LR

AAA = (KLM, PQR)
KLM = (AAA, NOP)
NOP = (ZZZ, KLM)
PQR = (PQR, PQR)
ZZZ = (ZZZ, ZZZ)

Starting at AAA: L goes to KLM, R goes to NOP, L goes to ZZZ, so part 1 answer is 3.

Part 1, second example: instruction `RRL`, nodes `AAA = (FFF, GGG)`, `FFF = (GGG, ZZZ)`, `GGG = (AAA, AAA)`, `ZZZ = (ZZZ, ZZZ)`; the path takes 4 steps to reach ZZZ.

Part 2 example (example2.txt):

RL

55A = (XXX, 55B)
55B = (55Z, XXX)
55Z = (XXX, 55B)
77A = (77B, 77B)
77B = (77C, 77C)
77C = (77D, 77D)
77D = (77E, 77E)
77E = (77Z, 77Z)
77Z = (77B, 77B)
XXX = (XXX, XXX)

The ghosts start at 55A and 77A. After 10 steps both are at a node ending in Z, so the part 2 answer is 10.

## Output

Print exactly these two lines, each ending in `\n`:

day 08 part 1: <answer>
day 08 part 2: <answer>