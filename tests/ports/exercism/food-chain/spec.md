# food-chain

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/food-chain` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 9

## Behavior

`recite(start_verse: s64, end_verse: s64) -> string` gives the verses from `start_verse` through `end_verse` inclusive of "I Know an Old Lady Who Swallowed a Fly", with verses separated by a blank line and no trailing newline. The eight animals in order are fly, spider, bird, cat, dog, goat, cow and horse. Each verse starts "I know an old lady who swallowed a <animal>."; then the spider has "It wriggled and jiggled and tickled inside her.", the bird "How absurd to swallow a bird!", the cat "Imagine that, to swallow a cat!", the dog "What a hog, to swallow a dog!", the goat "Just opened her throat and swallowed a goat!", the cow "I don't know how she swallowed a cow!", and the horse "She's dead, of course!" and ends there. Every other verse goes on with "She swallowed the <animal> to catch the <previous animal>." from its animal down to the spider catching the fly (with " that wriggled and jiggled and tickled inside her" after "the spider" when it is the catch), and then "I don't know why she swallowed the fly. Perhaps she'll die.".

## Cases

The exercise's 9 test cases, each `recite(start, end)`: 1, 1 gives the fly verse; 2, 2 the spider verse; 3, 3 the bird verse; 4, 4 the cat verse; 5, 5 the dog verse; 6, 6 the goat verse; 7, 7 the cow verse; 8, 8 the horse verse; 1, 3 gives the fly, spider and bird verses with blank lines between them. `tests.jai` also defines a `full_song` test that its `run_tests` leaves commented out and does not list, so it is not one of the 9 cases here.

## Output

`main` runs every case, prints the fly, spider and horse verses, then `food-chain: 9 tests passed`.