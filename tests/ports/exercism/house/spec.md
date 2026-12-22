# house

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/house` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 14

## Behavior

`recite(start_verse: s64, end_verse: s64) -> string` gives the verses from `start_verse` through `end_verse` inclusive of "This is the House that Jack Built", one verse per line with no blank lines and no trailing newline. Verse n starts "This is " and nests the clauses of items n down to 1: 1 "the house that Jack built."; 2 "the malt that lay in "; 3 "the rat that ate "; 4 "the cat that killed "; 5 "the dog that worried "; 6 "the cow with the crumpled horn that tossed "; 7 "the maiden all forlorn that milked "; 8 "the man all tattered and torn that kissed "; 9 "the priest all shaven and shorn that married "; 10 "the rooster that crowed in the morn that woke "; 11 "the farmer sowing his corn that kept "; 12 "the horse and the hound and the horn that belonged to ".

## Cases

The exercise's 14 test cases: each single verse `recite(n, n)` for n from 1 to 12 gives that verse, from "This is the house that Jack built." for 1 through "This is the horse and the hound and the horn that belonged to ... that Jack built." for 12; `recite(4, 8)` gives verses 4 (the cat) through 8 (the man) on five lines; `recite(1, 12)` gives the full rhyme, all 12 verses on 12 lines.

## Output

`main` runs every case, prints verses 1, 2 and 3 and verses 4 to 5, then `house: 14 tests passed`.