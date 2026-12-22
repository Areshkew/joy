# binary-search

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/binary-search` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 11

## Behavior

`binary_search(items: []s64, target: s64) -> bool, s64` searches the sorted slice `items` for `target`. It returns whether `target` is found and its index, or `false` and `-1` when it is not in the list.

## Cases

The exercise's 11 test cases: `[6]` target 6 -> found at 0; `[1, 3, 4, 6, 8, 9, 11]` targets 6 -> 3, 1 -> 0, 11 -> 6, 7 -> not found, 0 -> not found, 13 -> not found; the odd-length list `[1, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 634]` target 144 -> 9; the even-length list `[1, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377]` target 21 -> 5; the empty list `[]` target 1 -> not found; `[1, 2]` target 0 -> not found with the bounds crossed.

## Output

`main` runs every case, prints a short showcase of searches with their results, then `binary-search: 11 tests passed`.
