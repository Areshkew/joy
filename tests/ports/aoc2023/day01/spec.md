# aoc2023 day 01: Trebuchet?!

Source: Advent of Code 2023, day 1 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

One calibration line per line, ending in `\n`. Each line is a non-empty string of lowercase English letters (`a`-`z`) and digits (`0`-`9`), with no spaces. Every line contains at least one digit character (`0`-`9`), so a calibration value exists in both parts. The file ends with a newline. The same input.txt is used for both parts.

## Part 1

For each line, find the first and last decimal digit character (`0`-`9`) on the line. Combine them in that order into a two-digit number: `first * 10 + last`. If a line has only one digit, use that digit for both first and last (for example, `qu7iet` gives 77). Sum the calibration values of all lines.

## Part 2

Part 2 was written from memory of the puzzle.

In addition to the digit characters `0`-`9`, the lowercase spelled-out words `one`, `two`, `three`, `four`, `five`, `six`, `seven`, `eight`, and `nine` also count as digits with values 1 through 9. For each line, find the first and last digit in the line, where a digit is either a single digit character or one of those words. Combine them as in part 1 (`first * 10 + last`) and sum over all lines.

Words can overlap, and every occurrence counts. For example, in `eightwo` the first digit is 8 (from `eight` at the start) and the last is 2 (from `two` overlapping its final `t`), giving 82; in `oneight` the first is 1 and the last is 8, giving 18. Do not assume words are separated by non-letters or that replacing a word cannot destroy another overlapping word. A line may contain digit characters only, words only, or a mix. The first digit is the match starting at the earliest character position, and the last digit is the match starting at the latest character position (equivalently, the match ending at the latest character position). A line with only one matching digit uses it for both.

## Examples

Part 1 example (`example.txt`):

```
5kite
mo3th8er2
x9y4z
lan6tern
```

Calibration values are 55, 32, 94, and 66; part 1 answer: 247.

Part 2 example (`example2.txt`):

```
six4fig
threeighty
pear9sevenine
qoneight5
2plumfivetwone
nineteen3four
rr8zzkfour
```

Calibration values are 64, 38, 99, 15, 21, 94, and 84; part 2 answer: 415.

## Output

Print exactly these two lines, each ending in `\n`, and nothing else:

```
day 01 part 1: <answer>
day 01 part 2: <answer>
```

The answers are the decimal integers for `input.txt`.
