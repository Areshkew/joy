# allergies

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/allergies` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 50

## Behavior

`is_allergic_to(allergen: Allergen, score: s64) -> bool` says whether the bit of that allergen is set in `score`, where the allergens are eggs (1), peanuts (2), shellfish (4), strawberries (8), tomatoes (16), chocolate (32), pollen (64), and cats (128). `allergens_for(score: s64) -> []Allergen` gives the allergies in `score` in ascending score order. Bits above 128 (scores 256, 512, ...) are ignored.

## Cases

The exercise's 50 test cases. For each of the 8 allergens, `is_allergic_to` is checked with 5 scores: eggs 0 no, 1 yes, 3 yes, 2 no, 255 yes; peanuts 0 no, 2 yes, 7 yes, 5 no, 255 yes; shellfish 0 no, 4 yes, 14 yes, 10 no, 255 yes; strawberries 0 no, 8 yes, 28 yes, 20 no, 255 yes; tomatoes 0 no, 16 yes, 56 yes, 40 no, 255 yes; chocolate 0 no, 32 yes, 112 yes, 80 no, 255 yes; pollen 0 no, 64 yes, 224 yes, 160 no, 255 yes; cats 0 no, 128 yes, 192 yes, 64 no, 255 yes. For `list`: 0 gives none; 1 gives eggs; 2 gives peanuts; 8 gives strawberries; 3 gives eggs, peanuts; 5 gives eggs, shellfish; 248 gives strawberries, tomatoes, chocolate, pollen, cats; 255 gives all 8; 509 gives eggs, shellfish, strawberries, tomatoes, chocolate, pollen, cats (7); 257 gives eggs (1).

## Output

`main` runs every case, prints the allergy list for several scores and two `is_allergic_to` answers, then `allergies: 50 tests passed`.