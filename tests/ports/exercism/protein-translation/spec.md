# protein-translation

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/protein-translation` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 30

## Behavior

`translate_proteins(rna: string) -> bool, []string` translates an RNA strand into a list of protein names. The strand is read in codon triplets: AUG is Methionine; UUU and UUC Phenylalanine; UUA and UUG Leucine; UCU, UCC, UCA and UCG Serine; UAU and UAC Tyrosine; UGU and UGC Cysteine; UGG Tryptophan; UAA, UAG and UGA are STOP and end translation, ignoring the rest of the strand. The result is `true` and the proteins translated before any STOP codon. A codon not in the table makes the result `false`; a strand with fewer than three bases left before a STOP codon also makes it `false`.

## Cases

The exercise's 30 test cases, each an RNA strand and whether it translates, with the expected protein list when it does: "" yes, none; "AUG" yes, [Methionine]; "UUU" yes, [Phenylalanine]; "UUC" yes, [Phenylalanine]; "UUA" yes, [Leucine]; "UUG" yes, [Leucine]; "UCU" yes, [Serine]; "UCC" yes, [Serine]; "UCA" yes, [Serine]; "UCG" yes, [Serine]; "UAU" yes, [Tyrosine]; "UAC" yes, [Tyrosine]; "UGU" yes, [Cysteine]; "UGC" yes, [Cysteine]; "UGG" yes, [Tryptophan]; "UAA" yes, none; "UAG" yes, none; "UGA" yes, none; "UUUUUU" yes, [Phenylalanine, Phenylalanine]; "UUAUUG" yes, [Leucine, Leucine]; "AUGUUUUGG" yes, [Methionine, Phenylalanine, Tryptophan]; "UAGUGG" yes, none; "UGGUAG" yes, [Tryptophan]; "AUGUUUUAA" yes, [Methionine, Phenylalanine]; "UGGUAGUGG" yes, [Tryptophan]; "UGGUGUUAUUAAUGGUUU" yes, [Tryptophan, Cysteine, Tyrosine]; "AUGAUG" yes, [Methionine, Methionine]; "XYZ" no; "AUGU" no; "UUCUUCUAAUGGU" yes, [Phenylalanine, Phenylalanine].

## Output

`main` runs every case, prints several strand translations with whether they succeeded, then `protein-translation: 30 tests passed`.