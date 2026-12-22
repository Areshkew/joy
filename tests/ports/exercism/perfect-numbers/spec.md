# perfect-numbers

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/perfect-numbers` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 12

## Behavior

`classify(n: s64) -> Classification` compares a positive integer with its aliquot sum (the sum of its divisors below `n`): `PERFECT` when equal, `ABUNDANT` when the sum is larger, and `DEFICIENT` when the sum is smaller.

## Cases

The exercise's 12 test cases, each a number and the expected classification: 6 perfect, 28 perfect, 33550336 perfect, 12 abundant, 30 abundant, 33550335 abundant, 196 abundant, 2 deficient, 4 deficient, 32 deficient, 33550337 deficient, 1 deficient.

## Output

`main` runs every case, prints several numbers with their classification, then `perfect-numbers: 12 tests passed`.