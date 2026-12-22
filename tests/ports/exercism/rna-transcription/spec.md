# rna-transcription

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/rna-transcription` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 6

## Behavior

`transcribe(dna: string) -> string` returns the RNA complement of a DNA strand, replacing each base: G becomes C, C becomes G, T becomes A, and A becomes U. An empty strand gives an empty string.

## Cases

The exercise's 6 test cases, each a DNA strand and its RNA complement: "" gives ""; "C" gives "G"; "G" gives "C"; "T" gives "A"; "A" gives "U"; "ACGTGGTCTTAA" gives "UGCACCAGAAUU".

## Output

`main` runs every case, prints each DNA strand with its complement, then `rna-transcription: 6 tests passed`.