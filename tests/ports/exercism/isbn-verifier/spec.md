# isbn-verifier

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/isbn-verifier` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 21

## Behavior

`is_valid(isbn: string) -> bool` says whether `isbn` is a valid ISBN-10. Dashes are ignored; what remains must be exactly 10 characters: nine digits 0 to 9, then a check character that is a digit or `X` (value 10). The weighted sum d1*10 + d2*9 + ... + d9*2 + d10*1 must be divisible by 11. Any other character, a wrong count, or an `X` before the last place makes it invalid.

## Cases

The exercise's 21 test cases, each an ISBN string and the expected answer: "3-598-21508-8" yes, "3-598-21508-9" no, "3-598-21507-X" yes, "3-598-21507-A" no, "4-598-21507-B" no, "3-598-P1581-X" no, "3-598-2X507-9" no, "3-598-21508-96" no, "3-598-2X507-5" no, "3598215088" yes, "359821507X" yes, "359821507" no, "3598215078X" no, "00" no, "3-598-21507" no, "3-598-21515-X" no, "" no, "134456729" no, "3132P34035" no, "3598P215088" no, "98245726788" no.

## Output

`main` runs every case, prints a few of them with their answers, then `isbn-verifier: 21 tests passed`.
