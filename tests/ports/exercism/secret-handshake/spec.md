# secret-handshake

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/secret-handshake` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 11

## Behavior

`decode_commands(number: s64) -> []string` reads the five lowest bits of `number` and gives the corresponding commands in order: bit 0 is "wink", bit 1 is "double blink", bit 2 is "close your eyes", bit 3 is "jump", and bit 4 reverses the order of the chosen commands. Bits above the fifth are ignored.

## Cases

The exercise's 11 test cases, each a number and its commands: 1 -> ["wink"]; 2 -> ["double blink"]; 4 -> ["close your eyes"]; 8 -> ["jump"]; 3 -> ["wink", "double blink"]; 19 -> ["double blink", "wink"]; 24 -> ["jump"]; 16 -> []; 15 -> ["wink", "double blink", "close your eyes", "jump"]; 31 -> ["jump", "close your eyes", "double blink", "wink"]; 0 -> [].

## Output

`main` runs every case, prints the commands for a few numbers, then `secret-handshake: 11 tests passed`.