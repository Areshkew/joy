# series

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/series` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 11

## Behavior

`to_slices(text: string, length: s64) -> bool, []string` finds every contiguous substring of `text` that has `length` bytes, in the order they appear, including overlapping and duplicate ones. The result is `false` and an empty list when `length` is less than 1, greater than the length of `text`, or when `text` is empty; otherwise the result is `true` and the slices.

## Cases

The exercise's 11 test cases, each a text, a length, whether it is valid and the expected slices: ("1", 1) valid -> ["1"]; ("12", 1) valid -> ["1", "2"]; ("35", 2) valid -> ["35"]; ("9142", 2) valid -> ["91", "14", "42"]; ("777777", 3) valid -> ["777", "777", "777", "777"]; ("918493904243", 5) valid -> ["91849", "18493", "84939", "49390", "93904", "39042", "90424", "04243"]; ("12345", 6) invalid -> false; ("12345", 42) invalid -> false; ("12345", 0) invalid -> false; ("123", -1) invalid -> false; ("", 1) invalid -> false.

## Output

`main` runs every case, prints the slices for a few inputs, then `series: 11 tests passed`.