# rotational-cipher

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/rotational-cipher` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 10

## Behavior

`rotate(text: string, key: s64) -> string` shifts each letter of the Latin alphabet in `text` by `key` places (modulo 26; a negative key shifts backward), keeping uppercase letters uppercase and lowercase letters lowercase. Spaces, digits, punctuation and all other characters are left unchanged.

## Cases

The exercise's 10 test cases, each a text, a key and the expected result: ("a", 0) -> "a"; ("a", 1) -> "b"; ("a", 26) -> "a"; ("m", 13) -> "z"; ("n", 13) -> "a"; ("OMG", 5) -> "TRL"; ("O M G", 5) -> "T R L"; ("Testing 1 2 3 testing", 4) -> "Xiwxmrk 1 2 3 xiwxmrk"; ("Let's eat, Grandma!", 21) -> "Gzo'n zvo, Bmviyhv!"; ("The quick brown fox jumps over the lazy dog.", 13) -> "Gur dhvpx oebja sbk whzcf bire gur ynml qbt.".

## Output

`main` runs every case, prints a few rotated strings, then `rotational-cipher: 10 tests passed`.