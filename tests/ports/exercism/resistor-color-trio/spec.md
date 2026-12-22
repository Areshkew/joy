# resistor-color-trio

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/resistor-color-trio` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 10

## Behavior

`label(colors: []string) -> string` reads the first two colors as a two-digit number and the third as a count of zeros after it, giving resistance in ohms, or in kiloohms, megaohms or gigaohms when the value is a whole multiple of 1000, 1000000 or 1000000000. Later colors are ignored. The codes are black 0, brown 1, red 2, orange 3, yellow 4, green 5, blue 6, violet 7, grey 8, white 9.

## Cases

The exercise's 10 test cases, each a color list and its label: orange orange black "33 ohms", blue grey brown "680 ohms", red black red "2 kiloohms", green brown orange "51 kiloohms", yellow violet yellow "470 kiloohms", blue violet blue "67 megaohms", black black black "0 ohms", white white white "99 gigaohms", black grey black "8 ohms", blue green yellow orange "650 kiloohms".

## Output

`main` runs every case, prints several color lists with their label, then `resistor-color-trio: 10 tests passed`.