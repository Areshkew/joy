# acronym

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/acronym` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 9

## Behavior

`abbreviate(phrase: string) -> string` turns a phrase into its acronym: the first letter of each word, in uppercase. Whitespace and hyphens separate words; all other punctuation is ignored.

## Cases

The exercise's 9 test cases, each an input phrase and the expected acronym: "Portable Network Graphics" -> "PNG"; "Ruby on Rails" -> "ROR"; "First In, First Out" -> "FIFO"; "GNU Image Manipulation Program" -> "GIMP"; "Complementary metal-oxide semiconductor" -> "CMOS"; "Rolling On The Floor Laughing So Hard That My Dogs Came Over And Licked Me" -> "ROTFLSHTMDCOALM"; "Something - I made up from thin air" -> "SIMUFTA"; "Halley's Comet" -> "HC"; "The Road _Not_ Taken" -> "TRNT".

## Output

`main` runs every case, prints each phrase with its acronym, then `acronym: 9 tests passed`.