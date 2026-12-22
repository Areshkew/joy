# aoc2023 day 07: Camel Cards

Source: Advent of Code 2023, day 7 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input

One or more lines, each with a five-card hand, one space, and a positive integer bid. A card is one of `A K Q J T 9 8 7 6 5 4 3 2`. This input has 72 lines with distinct hands; bids are positive integers below 1000.

## Part 1

Card strength from weakest to strongest: `2 3 4 5 6 7 8 9 T J Q K A`.

Hand types from weakest to strongest:
- high card: all five labels different;
- one pair: one label appears twice;
- two pair: two labels each appear twice;
- three of a kind: one label appears three times;
- full house: one label appears three times and another twice;
- four of a kind: one label appears four times;
- five of a kind: all five labels equal.

Compare two hands first by type. If types are equal, compare the cards from left to right; at the first different card, the hand with the stronger card is stronger. Sort all hands from weakest (rank 1) to strongest (rank n). The answer is the sum over hands of bid * rank.

## Part 2

Part 2 was written from memory of the puzzle.

`J` is a joker: each `J` may act as any card label, chosen to make the hand as strong as possible (so the hand type is the best type achievable by replacing every `J` with any label; for example `T3T3J` becomes a full house). Card strength for tie-breaking changes: `J` is now the weakest card, and the order is `J 2 3 4 5 6 7 8 9 T Q K A`. Ranks and total winnings are computed exactly as in part 1.

## Examples

Example input:

44J9A 137
T3T3J 52
6JJ82 301
QQQ2Q 19
A5K7J 640
TTT93 88

Part 1 order (weakest to strongest): A5K7J, 44J9A, 6JJ82, T3T3J, TTT93, QQQ2Q; total 640*1 + 137*2 + 301*3 + 52*4 + 88*5 + 19*6 = 2579.
Part 2: with jokers, 44J9A and 6JJ82 become three of a kind and T3T3J becomes a full house; the order is A5K7J, 44J9A, 6JJ82, TTT93, T3T3J, QQQ2Q, giving 2543.

## Output

Print exactly these two lines, each ending in `\n`:

day 07 part 1: <answer>
day 07 part 2: <answer>