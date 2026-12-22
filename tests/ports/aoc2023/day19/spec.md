# aoc2023 day 19: Aplenty
Source: Advent of Code 2023, day 19 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input
The first section has 28 workflow lines (in `input.txt`), then one blank line, then 40 part-rating lines.

A workflow line is `name{rules}` where `name` is lowercase letters/digits. `rules` is a comma-separated list of rules. Every rule except the last is `category op number:destination` where `category` is one of `x`, `m`, `a`, `s`, `op` is `<` or `>`, and `number` is a decimal integer; the comparison is strict (`<` means part value is less than number, `>` means greater than number). The last rule is just `destination` and always matches. A `destination` is `A` (accept), `R` (reject), or the name of another workflow. No spaces appear inside a workflow line. The workflow graph is acyclic, and every part starts in the workflow named `in`.

A part line is `{x=3012,m=410,a=955,s=1780}` (four categories in order x, m, a, s, comma-separated, no spaces), with each value a positive integer.

## Part 1
For each part, start at the first rule of workflow `in`. Check rules in order: the first conditional rule whose comparison is true sends the part to its destination; if none matched, the last unconditional rule sends it. `A` accepts the part (stop), `R` rejects it (stop), and any other destination switches immediately to the start of that workflow (it never returns). Sum `x + m + a + s` over all accepted parts.

## Part 2
Part 2 was written from memory of the puzzle (its text is not public). Consider every distinct combination of integer ratings `(x, m, a, s)` with each of `x`, `m`, `a`, `s` independently in the range 1 through 4000 inclusive (4000^4 combinations). Count how many of those combinations would ultimately be accepted by the same workflows starting from `in`. Use 64-bit signed integers (the maximum is 4000^4 = 256000000000000). A direct range-splitting search over intervals works: for each conditional rule split the current box into the matching and non-matching sub-boxes, send the matching sub-box to the rule's destination, and continue with the non-matching sub-box to the next rule.

## Examples

`example.txt`:
```
in{x>2400:dock,m<900:shed,yard}
dock{a<1200:A,s>3100:R,crate}
crate{m>2000:A,R}
shed{s<1500:R,gate}
gate{a>3500:A,A}
yard{a>2900:loft,x<750:R,A}
loft{s>2200:A,bin}
bin{x>1100:R,A}

{x=3012,m=410,a=955,s=1780}
{x=2650,m=1502,a=2310,s=3345}
{x=1480,m=620,a=3720,s=2105}
{x=512,m=2875,a=1630,s=980}
{x=1933,m=3310,a=3055,s=1442}
```
Part 1 answer: 14082. Part 2 answer: 162444876000000.

## Output
Print exactly two lines, each ending in a newline:
```
day 19 part 1: <answer>
day 19 part 2: <answer>
```