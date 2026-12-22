# darts

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/darts` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 13

## Behavior

`score(x: f64, y: f64) -> s64` gives the points for a dart at coordinates `(x, y)`, measured from the target's center at (0, 0): 10 points within the inner circle of radius 1, 5 points within the middle circle of radius 5, 1 point within the outer circle of radius 10, and 0 points outside.

## Cases

The exercise's 13 test cases: (-9, 9) -> 0; (0, 10) -> 1; (-5, 0) -> 5; (0, -1) -> 10; (0, 0) -> 10; (-0.1, -0.1) -> 10; (0.7, 0.7) -> 10; (0.8, -0.8) -> 5; (-3.5, 3.5) -> 5; (-3.6, -3.6) -> 1; (-7, 7) -> 1; (7.1, -7.1) -> 0; (0.5, -4) -> 5.

## Output

`main` runs every case, prints each point with its score, then `darts: 13 tests passed`.
