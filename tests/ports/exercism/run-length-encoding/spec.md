# run-length-encoding

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/run-length-encoding` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 13

## Behavior

`encode(source: string) -> string` replaces each run of the same character with its count (left out when the run has length 1) followed by the character. `decode(encoded: string) -> string` reverses this: a run of decimal digits is the count of the character right after it, and a character with no digits before it stands for itself once. Decoding an encoded string gives the original string back.

## Cases

The exercise's 13 test cases. Encode: "" -> ""; "XYZ" -> "XYZ"; "AABBBCCCC" -> "2A3B4C"; "WWWWWWWWWWWWBWWWWWWWWWWWWBBBWWWWWWWWWWWWWWWWWWWWWWWWB" -> "12WB12W3B24WB"; "  hsqq qww  " -> "2 hs2q q2w2 "; "aabbbcccc" -> "2a3b4c". Decode: "" -> ""; "XYZ" -> "XYZ"; "2A3B4C" -> "AABBBCCCC"; "12WB12W3B24WB" -> "WWWWWWWWWWWWBWWWWWWWWWWWWBBBWWWWWWWWWWWWWWWWWWWWWWWWB"; "2 hs2q q2w2 " -> "  hsqq qww  "; "2a3b4c" -> "aabbbcccc". Round trip: decode(encode("zzz ZZ  zZ")) -> "zzz ZZ  zZ".

## Output

`main` runs every case, prints a few encoded and decoded strings, then `run-length-encoding: 13 tests passed`.