# collatz-conjecture

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/collatz-conjecture` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 6

## Behavior

`steps(n: s64) -> bool, s64` returns whether `n` is a positive integer and, if so, how many steps it takes to reach 1 under the Collatz rules: an even number is divided by 2, and an odd number is multiplied by 3 and then increased by 1. A zero or negative `n` is an error (`false`, with 0 steps).

## Cases

The exercise's 6 test cases: 1 -> 0 steps; 16 -> 4 steps; 12 -> 9 steps; 1000000 -> 152 steps; 0 -> error; -15 -> error.

## Output

`main` runs every case, prints each number with its result, then `collatz-conjecture: 6 tests passed`.
