# hamming

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/hamming` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 9

## Behavior

`hamming_distance(a: string, b: string) -> bool, s64` compares two DNA strands of equal length and returns whether that was possible and how many positions differ. Strands of different lengths are an error (`false`, with distance 0).

## Cases

The exercise's 9 test cases: `("", "")` -> 0; `("A", "A")` -> 0; `("G", "T")` -> 1; `("GGACTGAAATCTG", "GGACTGAAATCTG")` -> 0; `("GGACGGATTCTG", "AGGACGGATTCT")` -> 9; `("AATG", "AAA")` -> error; `("ATA", "AGTG")` -> error; `("", "G")` -> error; `("G", "")` -> error.

## Output

`main` runs every case, prints each pair with its result, then `hamming: 9 tests passed`.
