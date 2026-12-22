# proverb

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/proverb` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 6

## Behavior

`compose_proverb(items: []string) -> string` generates the proverb for a list of things. For each thing except the last, one line says that the next thing was lost for want of it: "For want of a <thing> the <next> was lost." The last line says "And all for the want of a <first>.". An empty list gives the empty string.

## Cases

The exercise's 6 test cases, each a list of things and the expected text: [] gives ""; ["nail"] gives "And all for the want of a nail."; ["nail", "shoe"] gives "For want of a nail the shoe was lost.\nAnd all for the want of a nail."; ["nail", "shoe", "horse"] gives "For want of a nail the shoe was lost.\nFor want of a shoe the horse was lost.\nAnd all for the want of a nail."; ["nail", "shoe", "horse", "rider", "message", "battle", "kingdom"] gives the full seven-line proverb ending "And all for the want of a nail."; ["pin", "gun", "soldier", "battle"] gives "For want of a pin the gun was lost.\nFor want of a gun the soldier was lost.\nFor want of a soldier the battle was lost.\nAnd all for the want of a pin.".

## Output

`main` runs every case, prints the proverb for two of the lists, then `proverb: 6 tests passed`.