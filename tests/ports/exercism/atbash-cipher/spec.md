# atbash-cipher

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/atbash-cipher` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 14

## Behavior

`encode(text: string) -> string` applies the Atbash substitution (a <-> z, b <-> y, ...), lowercases letters, keeps digits, drops all other characters, and writes the result in groups of five characters separated by spaces. `decode(text: string) -> string` applies the same letter substitution and drops spaces and punctuation, keeping digits, with no regrouping.

## Cases

The exercise's 14 test cases. Encode: "yes" -> "bvh"; "no" -> "ml"; "OMG" -> "lnt"; "O M G" -> "lnt"; "mindblowingly" -> "nrmwy oldrm tob"; "Testing,1 2 3, testing." -> "gvhgr mt123 gvhgr mt"; "Truth is fiction." -> "gifgs rhurx grlm"; "The quick brown fox jumps over the lazy dog." -> "gsvjf rxpyi ldmul cqfnk hlevi gsvoz abwlt". Decode: "vcvix rhn" -> "exercism"; "zmlyh gzxov rhlug vmzhg vkkrm thglm v" -> "anobstacleisoftenasteppingstone"; "gvhgr mt123 gvhgr mt" -> "testing123testing"; "gsvjf rxpyi ldmul cqfnk hlevi gsvoz abwlt" -> "thequickbrownfoxjumpsoverthelazydog"; "vc vix    r hn" -> "exercism"; "zmlyhgzxovrhlugvmzhgvkkrmthglmv" -> "anobstacleisoftenasteppingstone".

## Output

`main` runs every case, prints a few encoded and decoded strings, then `atbash-cipher: 14 tests passed`.