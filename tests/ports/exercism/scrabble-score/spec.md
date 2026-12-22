# scrabble-score

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/scrabble-score` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 11

## Behavior

`score(word: string) -> s64` sums the Scrabble tile values of the letters in `word`, ignoring case: A, E, I, O, U, L, N, R, S, T are 1; D, G are 2; B, C, M, P are 3; F, H, V, W, Y are 4; K is 5; J, X are 8; Q, Z are 10. An empty word scores 0.

## Cases

The exercise's 11 test cases, each a word and its score: "a" -> 1; "A" -> 1; "f" -> 4; "at" -> 2; "zoo" -> 12; "street" -> 6; "quirky" -> 22; "OxyphenButazone" -> 41; "pinata" -> 8; "" -> 0; "abcdefghijklmnopqrstuvwxyz" -> 87.

## Output

`main` runs every case, prints each word with its score, then `scrabble-score: 11 tests passed`.