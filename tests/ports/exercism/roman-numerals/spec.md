# roman-numerals

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/roman-numerals` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 27

## Behavior

`to_roman_numeral(number: s64) -> string` converts an Arabic number from 1 to 3999 to its traditional Roman numeral. Values are written from largest to smallest: M 1000, CM 900, D 500, CD 400, C 100, XC 90, L 50, XL 40, X 10, IX 9, V 5, IV 4 and I 1, each repeated as often as it fits.

## Cases

The exercise's 27 test cases, each a number and its Roman numeral: 1 I; 2 II; 3 III; 4 IV; 5 V; 6 VI; 9 IX; 16 XVI; 27 XXVII; 48 XLVIII; 49 XLIX; 59 LIX; 66 LXVI; 93 XCIII; 141 CXLI; 163 CLXIII; 166 CLXVI; 402 CDII; 575 DLXXV; 666 DCLXVI; 911 CMXI; 1024 MXXIV; 1666 MDCLXVI; 3000 MMM; 3001 MMMI; 3888 MMMDCCCLXXXVIII; 3999 MMMCMXCIX.

## Output

`main` runs every case, prints several numbers with their Roman numerals, then `roman-numerals: 27 tests passed`.