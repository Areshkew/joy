# resistor-color-duo

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/resistor-color-duo` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 7

## Behavior

`value(colors: []string) -> s64` gives the two-digit resistance value of the first two color bands: ten times the code of the first plus the code of the second. Any later colors are ignored. The codes are black 0, brown 1, red 2, orange 3, yellow 4, green 5, blue 6, violet 7, grey 8, white 9.

## Cases

The exercise's 7 test cases, each a color list and its value: brown black 10, blue grey 68, yellow violet 47, white red 92, orange orange 33, green brown orange 51, black brown 1.

## Output

`main` runs every case, prints several color lists with their value, then `resistor-color-duo: 7 tests passed`.