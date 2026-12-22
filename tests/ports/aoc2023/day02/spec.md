# aoc2023 day 02: Cube Conundrum

Source: Advent of Code 2023, day 2 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

One game per line, ending in `\n`; `input.txt` has 100 games on 100 lines, with IDs 1 through 100 in order and no blank lines. Each line has the form:

```
Game <id>: <subset>; <subset>; ...
```

`<id>` is a positive decimal integer. There is one or more subsets separated by `; ` (semicolon and space). Each subset is a comma-and-space separated list of one to three entries of the form `<count> <color>`, where `<color>` is `red`, `green`, or `blue` and `<count>` is a positive decimal integer. A color appears at most once per subset, the colors within a subset may be in any order, and a subset may omit one or two colors. The same input.txt is used for both parts; the cubes are put back after each reveal, so counts are not cumulative across subsets.

## Part 1

The bag is loaded with exactly 12 red cubes, 13 green cubes, and 14 blue cubes. A game is possible if and only if every subset in that game reveals no more than those amounts of each color (counts equal to the limits are allowed). Sum the IDs of all possible games.

## Part 2

Part 2 was written from memory of the puzzle.

For each game, find the minimum number of cubes of each color that the bag must have contained: for each color, take the maximum count of that color shown in any subset of the game (0 if that color never appears). The power of a game is the product of those three minimum counts (`red_min * green_min * blue_min`). Sum the powers of all games.

## Examples

Both parts use the same example (`example.txt`):

```
Game 1: 7 green, 2 red; 9 blue, 4 green; 1 red
Game 2: 13 red, 1 blue; 2 green, 5 blue
Game 3: 12 red, 13 green, 14 blue; 3 blue
Game 4: 6 blue, 14 green; 2 red
Game 5: 4 green; 10 blue, 3 green
Game 6: 15 blue, 1 red, 2 green; 8 red
```

Part 1: games 1, 3, and 5 are possible, so the answer is 9.

Part 2: the minimum cube counts are game 1 `(2, 7, 9)` power 126, game 2 `(13, 2, 5)` power 130, game 3 `(12, 13, 14)` power 2184, game 4 `(2, 14, 6)` power 168, game 5 `(0, 4, 10)` power 0, and game 6 `(8, 2, 15)` power 240; the answer is 2848.

## Output

Print exactly these two lines, each ending in `\n`, and nothing else:

```
day 02 part 1: <answer>
day 02 part 2: <answer>
```

The answers are the decimal integers for `input.txt`.
