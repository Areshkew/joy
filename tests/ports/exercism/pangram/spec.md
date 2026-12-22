# pangram

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/pangram` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 10

## Behavior

`is_pangram(sentence: string) -> bool` says whether `sentence` uses every letter of the English alphabet from a to z at least once, ignoring case. Characters other than letters do not count toward the letters.

## Cases

The exercise's 10 test cases, each a sentence and the expected answer: "" no; "abcdefghijklmnopqrstuvwxyz" yes; "the quick brown fox jumps over the lazy dog" yes; "a quick movement of the enemy will jeopardize five gunboats" no; "five boxing wizards jump quickly at it" no; "the_quick_brown_fox_jumps_over_the_lazy_dog" yes; "the 1 quick brown fox jumps over the 2 lazy dogs" yes; "7h3 qu1ck brown fox jumps ov3r 7h3 lazy dog" no; "\"Five quacking Zephyrs jolt my wax bed.\"" yes; "abcdefghijklm ABCDEFGHIJKLM" no.

## Output

`main` runs every case, prints a few of them with their answers, then `pangram: 10 tests passed`.
