# twelve-days

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/twelve-days` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 15

## Behavior

`recite(start: s64, end: s64) -> string` gives the verses of "The Twelve Days of Christmas" from day `start` through day `end`, inclusive. Each verse starts `On the <ordinal> day of Christmas my true love gave to me: `, then lists the gifts from that day back to the first: the gifts of days 2 to 12 in reverse order, each with its comma, and finally `and a Partridge in a Pear Tree.` on days after the first; day 1 alone has just `a Partridge in a Pear Tree.`. Several verses are joined by a newline, with no newline after the last.

## Cases

The exercise's 15 test cases: `recite(n, n)` for each day n from 1 to 12, with that day's exact verse; `recite(1, 3)`, the first three verses; `recite(4, 6)`, verses four to six; and `recite(1, 12)`, the whole song. The multi-verse results have the expected verse lines joined by newlines.

## Output

`main` runs every case, prints verses 1, 2 and 4 to 6, then `twelve-days: 15 tests passed`.
