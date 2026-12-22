# triangle

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/triangle` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 18

## Behavior

`is_equilateral(sides)`, `is_isosceles(sides)` and `is_scalene(sides)` take the three side lengths of a triangle as a slice of `s64` and give whether the triangle has that kind. A shape is a triangle when every side is greater than 0 and the sum of any two sides is at least the third; a shape that is not a triangle is none of the three kinds. An equilateral triangle has all three sides equal; an isosceles triangle has at least two sides equal (so an equilateral triangle is also isosceles); a scalene triangle has all three sides different.

## Cases

The exercise's 18 test cases, each a list of calls and expected answers: equilateral [2, 2, 2] -> true, [2, 3, 2] -> false, [5, 4, 6] -> false, [0, 0, 0] -> false; isosceles [3, 4, 4] -> true, [4, 4, 3] -> true, [4, 3, 4] -> true, [4, 4, 4] -> true, [2, 3, 4] -> false, [1, 1, 3] -> false, [1, 3, 1] -> false, [3, 1, 1] -> false; scalene [5, 4, 6] -> true, [4, 4, 4] -> false, [4, 4, 3] -> false, [3, 4, 3] -> false, [4, 3, 3] -> false, [7, 3, 2] -> false.

## Output

`main` runs every case, prints some side lists with their classifications, then `triangle: 18 tests passed`.