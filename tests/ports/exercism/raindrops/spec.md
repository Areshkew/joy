# raindrops

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/raindrops` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 18

## Behavior

`convert(n: s64) -> string` gives the raindrop sounds of a number: "Pling" when 3 divides it, "Plang" when 5 divides it, "Plong" when 7 divides it, joined in that order; when none divides it, the number in decimal.

## Cases

The exercise's 18 test cases, each a number and the expected string: 1 "1", 3 "Pling", 5 "Plang", 7 "Plong", 6 "Pling", 8 "8", 9 "Pling", 10 "Plang", 14 "Plong", 15 "PlingPlang", 21 "PlingPlong", 25 "Plang", 27 "Pling", 35 "PlangPlong", 49 "Plong", 52 "52", 105 "PlingPlangPlong", 3125 "Plang".

## Output

`main` runs every case, prints several numbers with their sound, then `raindrops: 18 tests passed`.