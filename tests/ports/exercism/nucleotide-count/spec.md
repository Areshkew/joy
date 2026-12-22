# nucleotide-count

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/nucleotide-count` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 5

## Behavior

`nucleotide_counts(strand: string) -> bool, NucleotideCounts` counts the nucleotides in a DNA strand. `NucleotideCounts` holds `a`, `c`, `g` and `t`. When every character is one of `A`, `C`, `G` or `T`, the result is `true` and the counts of each; any other character makes the result `false` (and the counts are then not meaningful).

## Cases

The exercise's 5 test cases: "" gives ok with A 0, C 0, G 0, T 0; "G" gives ok with A 0, C 0, G 1, T 0; "GGGGGGG" gives ok with A 0, C 0, G 7, T 0; "AGCTTTTCATTCTGACTGCAACGGGCAATATGTCTCTGTGTGGATTAAAAAAAGAGTGTCTGATAGCAGC" gives ok with A 20, C 12, G 17, T 21; "AGXXACT" gives not ok.

## Output

`main` runs every case, prints the counts or failure for each test input, then `nucleotide-count: 5 tests passed`.
