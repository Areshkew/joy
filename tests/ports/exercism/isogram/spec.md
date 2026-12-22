# isogram

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/isogram` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 14

## Behavior

`is_isogram(phrase: string) -> bool` says whether `phrase` is an isogram: no English letter a to z appears more than once, ignoring case. Characters other than letters (spaces, hyphens, and so on) are ignored and may repeat.

## Cases

The exercise's 14 test cases, each a phrase and the expected answer: "" yes, "isogram" yes, "eleven" no, "zzyzx" no, "subdermatoglyphic" yes, "Alphabet" no, "alphAbet" no, "thumbscrew-japingly" yes, "thumbscrew-jappingly" no, "six-year-old" yes, "Emily Jung Schwartzkopf" yes, "accentor" no, "angola" no, "up-to-date" no.

## Output

`main` runs every case, prints a few of them with their answers, then `isogram: 14 tests passed`.
