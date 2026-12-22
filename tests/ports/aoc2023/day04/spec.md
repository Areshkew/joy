# aoc2023 day 04: Scratchcards

Source: Advent of Code 2023, day 4 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

One scratchcard per line, ending in `\n`; `input.txt` has 180 cards on 180 lines, with IDs 1 through 180 in order and no blank lines. Each line has the exact shape:

```
Card <id>: <winning numbers> | <owned numbers>
```

After `Card <id>: ` there are 10 winning numbers, then ` | `, then 25 owned numbers. Every number is a decimal integer from 1 through 99, right-aligned in a width-2 field, and consecutive fields are separated by one space (so single-digit numbers have a leading space, and there can be two spaces between two tokens, for example `Card 1:  7 19 | 22  5 90`). Within a card the 10 winning numbers are distinct from each other and the 25 owned numbers are distinct from each other; a number may occur in both lists. The number of matches `k` is from 0 through 10. The file ends with a newline. The same input.txt is used for both parts.

## Part 1

For each card, count `k`, the number of distinct numbers that appear in both its winning list and its owned list (order and spacing do not matter). The card is worth 0 points if `k == 0`; otherwise it is worth `2^(k-1)` points (1 for the first match, doubled for each additional match). Sum the points of all cards.

## Part 2

Part 2 was written from memory of the puzzle.

Start with one original copy of every card. Process the cards in increasing ID order. When processing a card (an original or any copy) with `k` matching numbers, each copy of that card wins one additional copy of each of the next `k` cards: card `i` with `k` matches adds its own current number of copies to cards `i+1` through `min(N, i+k)`, where `N` is the number of cards. Copies are identical to the card they copy and produce their own copies in the same way when their card's turn is processed. Cards with `k == 0` add nothing. After processing all cards, sum the number of copies (original plus won copies) of every card.

## Examples

Both parts use the same example (`example.txt`):

```
Card 1:  7 19 22 64 90 | 22  5 90 11  7 38 41 18
Card 2: 31  4 58 76 12 | 76 99 31 50  2 63 27  8
Card 3: 45 81  9 23 67 | 10 23 14 88  3 72 55 60
Card 4: 16 52 39 70  1 | 70  1 52 84 33 95 47 20
Card 5: 28 66 91 34 80 | 17 24 43 57 65 79 86 92
Card 6:  6 48 59 73 85 | 13 29 37 46 54 62 78 96
```

The match counts are 3, 2, 1, 3, 0, 0. Part 1 points are 4, 2, 1, 4, 0, 0, summing to 11. Part 2 copy counts after processing are 1, 2, 4, 8, 9, 9, summing to 33.

## Output

Print exactly these two lines, each ending in `\n`, and nothing else:

```
day 04 part 1: <answer>
day 04 part 2: <answer>
```

The answers are the decimal integers for `input.txt`.
