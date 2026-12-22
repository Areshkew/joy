# sum-of-multiples

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/sum-of-multiples` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 16

## Behavior

`sum_of_multiples(factors: []s64, limit: s64) -> s64` gives the sum of every whole number from 1 up to but not including `limit` that is a multiple of at least one of `factors`. Each such number is counted once, even when several factors divide it; the factor 0 has no positive multiples and adds nothing.

## Cases

The exercise's 16 test cases, each a list of factors, a limit and the expected sum: [3, 5], 1 -> 0; [3, 5], 4 -> 3; [3], 7 -> 9; [3, 5], 10 -> 23; [3, 5], 100 -> 2318; [3, 5], 1000 -> 233168; [7, 13, 17], 20 -> 51; [4, 6], 15 -> 30; [5, 6, 8], 150 -> 4419; [5, 25], 51 -> 275; [43, 47], 10000 -> 2203160; [1], 100 -> 4950; [], 10000 -> 0; [0], 1 -> 0; [3, 0], 4 -> 3; [2, 3, 5, 7, 11], 10000 -> 39614537.

## Output

`main` runs every case, prints the sums of a few examples, then `sum-of-multiples: 16 tests passed`.