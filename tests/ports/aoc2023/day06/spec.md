# aoc2023 day 06: Wait For It

Source: Advent of Code 2023, day 6 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input

Two lines. The first line starts with `Time:` and the second with `Distance:`. After the colon each line has n positive integers separated by one or more spaces; both lines have the same n. This input has n = 4, with each time written as two digits and each distance as three digits.

## Part 1

For each race with time t and record distance d, choosing a whole number h of milliseconds to hold the button (0 <= h <= t) moves the boat for t-h milliseconds at speed h, for a distance of h * (t-h). Count the values of h with h * (t-h) > d (strictly greater). Multiply the n counts together and print the product. Every race in this input has at least one winning h.

## Part 2

Part 2 was written from memory of the puzzle.

There is one race. Form its time T by concatenating the decimal digits of all numbers on the Time line in order, ignoring all spaces between them; form D the same way from the Distance line. Count the values of h with 0 <= h <= T and h * (T-h) > D, and print that count. T and D fit in a signed 64-bit integer, and so does h * (T-h) for the generated input. Count with an integer method (for example binary search for the first winning h on the left half, then use symmetry); do not loop over all h.

## Examples

Example input:

Time:      9   22   41
Distance: 12   90  305

Part 1: the winning counts are 6, 11 and 22, so the product is 1452.
Part 2: Time becomes 92241 and Distance becomes 1290305, giving 92214 winning values of h.

## Output

Print exactly these two lines, each ending in `\n`:

day 06 part 1: <answer>
day 06 part 2: <answer>