# fuzzy-match

Source: philj56/fuzzy-match at `247fdd0` (MIT), with the test values and data set of isomorphic-tech/fuzzy-match-jai (MIT; `ue4_filenames.txt`); written from the C program's behavior, not its Joy or Jai implementation.
Tests: 11

## Behavior

`fuzzy_match(pattern: string, candidate: string) -> s64` scores how well `pattern` matches `candidate` as a subsequence, character by character in order, ignoring ASCII case (only `A`-`Z` and `a`-`z` are folded). `NO_MATCH` is `-2147483648` (`INT32_MIN`).

- An empty pattern scores `100` for any candidate.
- A candidate shorter than the pattern is `NO_MATCH`.
- Otherwise the base score is `100` minus `1` for each candidate letter not used by the match (candidate length minus pattern length). Matching fails with `NO_MATCH` if the pattern's letters cannot all be found in order.
- Each matched pattern letter adds a per-letter score; the result is the base score plus the maximum sum over all valid placements of the pattern letters:
  - Adjacency: `+15` when the letter is not the first matched letter and it comes immediately after the previous matched letter (no skipped candidate letter).
  - Separator: `+30` when the matched candidate letter is alphanumeric (`0`-`9`, `A`-`Z`, `a`-`z`) and the preceding candidate letter is not alphanumeric. For the first matched letter this applies only if it is not at candidate position 0.
  - Camel: `+30` when the matched candidate letter is uppercase `A`-`Z` and the preceding candidate letter is lowercase `a`-`z`. For the first matched letter this applies only if it is not at candidate position 0.
  - First letter: `+15` when the first matched letter is at candidate position 0.
  - Leading penalty: for the first matched letter only, `-5` per candidate letter before it, capped at `-15` (so positions 0, 1, 2, 3... give 0, -5, -10, -15, -15...).
  Case folding is only for finding matching letters; the camel check uses the candidate's original upper/lower case.

## Cases

The 100 lines of `cases.txt` are scores from the Jai port's tests for the pattern `LLL`, each `score|name`; the program keeps them as data in ten `@test` procedures of ten cases each, and all 100 agree with the C reference. One more `@test` checks 12 small cases whose values come from the C reference: `fuzzy_match("", "") == 100`, `fuzzy_match("", "anything") == 100`, `fuzzy_match("a", "") == NO_MATCH`, `fuzzy_match("xyz", "abc") == NO_MATCH`, `fuzzy_match("abc", "ABC") == 145`, `fuzzy_match("ABC", "abc") == 145`, `fuzzy_match("he", "Hello") == 127`, `fuzzy_match("abc", "a_b_c") == 173`, `fuzzy_match("fb", "fooBar") == 141`, `fuzzy_match("a", "xxxxxa") == 80`, `fuzzy_match("ll", "llamas") == 126`, `fuzzy_match("ll", "LogList") == 140`.

## Output

`main` runs the tests, then reads `ue4_filenames.txt` from the current folder (13164 lines, CRLF endings; line endings are stripped). For each pattern in the fixed list `"LLL"`, `"ll"`, `"build"`, `"cpp"`, `"AnimBP"`, `"xyz"`, `"Editor/Module"`, it matches every line in file order and prints:

```
pattern <pattern>: <count> matches, sum <sum of scores>
  <score>|<line>
  ... (the 5 best matches, higher score first; equal scores keep file order)
```

A pattern with no matches prints its header with `0 matches, sum 0` and no score lines. The program ends with `fuzzy-match: 11 tests passed`.

## Reference

`expected.txt` is the output of the original C program, built into `tests/work/ports-ref/fuzzy-match/` and not into this folder: `ref/make_expected.py` compiles `ref/driver.c` with tcc, with `fuzzy_match.c` from `joy-ref/c-ref/philj56__fuzzy-match` included and a small C-locale `strcasestr` shim because tcc's runtime lacks one, then runs the driver in this folder. The driver reads the same `ue4_filenames.txt`, uses the same patterns, order, top-5 tie rule and print format, and writes the same final `fuzzy-match: 11 tests passed` line.