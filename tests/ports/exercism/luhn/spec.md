# luhn

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/luhn` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 22

## Behavior

`is_valid(number: string) -> bool` says whether `number` is valid under the Luhn formula. Spaces are stripped; any other character that is not a digit 0 to 9 makes it invalid, and so does one digit or none. Starting from the rightmost digit, every second digit going left is doubled (and 9 subtracted if the result is over 9); the sum of all digits must be divisible by 10.

## Cases

The exercise's 22 test cases, each a string and the expected answer: "1" no, "0" no, "059" yes, "59" yes, "055 444 285" yes, "055 444 286" no, "8273 1232 7352 0569" no, "1 2345 6789 1234 5678 9012" no, "1 2345 6789 1234 5678 9013" no, "095 245 88" yes, "234 567 891 234" yes, "059a" no, "055-444-285" no, "055# 444$ 285" no, " 0" no, "0000 0" yes, "091" yes, "9999999999 9999999999 9999999999 9999999999" yes, "109" yes, "055b 444 285" no, ":9" no, "59%59" no.

## Output

`main` runs every case, prints a few of them with their answers, then `luhn: 22 tests passed`.
