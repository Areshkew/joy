# bottle-song

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/bottle-song` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 7

## Behavior

`recite(starting_bottles: s64, take_down: s64) -> string` gives `take_down` verses of "Ten Green Bottles", starting at the count `starting_bottles` and going down one each verse. Each verse says "Ten green bottles hanging on the wall," twice (with the count word and "bottle" for one, "bottles" otherwise), then "And if one green bottle should accidentally fall,", then "There'll be nine green bottles hanging on the wall." with the next count's word and the same singular/plural rule; the count after one is "no". Verses are separated by a blank line and there is no trailing newline.

## Cases

The exercise's 7 test cases, each starting count and number of verses with the expected lyrics: 10, 1 gives the ten-bottle verse; 3, 1 gives the three-bottle verse down to two; 2, 1 gives the two-bottle verse down to one green bottle; 1, 1 gives the one-bottle verse down to no green bottles; 10, 2 gives verses ten and nine; 3, 3 gives verses three, two and one; 10, 10 gives all ten verses from ten down to one.

## Output

`main` runs every case, prints the verse for 10, 1 and the verse for 2, 1, then `bottle-song: 7 tests passed`.