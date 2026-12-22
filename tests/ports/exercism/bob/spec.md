# bob

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/bob` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 25

## Behavior

`response(statement: string) -> string` gives Bob's reply. After trimming leading and trailing whitespace: silence (nothing left) gives "Fine. Be that way!"; an all-uppercase statement with at least one letter is yelling; a statement ending with "?" is a question. Yelling a question gives "Calm down, I know what I'm doing!", yelling gives "Whoa, chill out!", a question gives "Sure.", and anything else gives "Whatever.".

## Cases

The exercise's 25 test cases, each an input and Bob's reply: "Tom-ay-to, tom-aaaah-to." -> "Whatever."; "WATCH OUT!" -> "Whoa, chill out!"; "FCECDFCAAB" -> "Whoa, chill out!"; "Does this cryogenic chamber make me look fat?" -> "Sure."; "You are, what, like 15?" -> "Sure."; "fffbbcbeab?" -> "Sure."; "Hi there!" -> "Whatever."; "It's OK if you don't want to go work for NASA." -> "Whatever."; "WHAT'S GOING ON?" -> "Calm down, I know what I'm doing!"; "1, 2, 3 GO!" -> "Whoa, chill out!"; "1, 2, 3" -> "Whatever."; "4?" -> "Sure."; "ZOMG THE %^*@#$(*^ ZOMBIES ARE COMING!!11!!1!" -> "Whoa, chill out!"; "I HATE THE DENTIST" -> "Whoa, chill out!"; "Ending with ? means a question." -> "Whatever."; ":) ?" -> "Sure."; "Wait! Hang on. Are you going to be OK?" -> "Sure."; "" -> "Fine. Be that way!"; spaces -> "Fine. Be that way!"; tabs -> "Fine. Be that way!"; "         hmmmmmmm..." -> "Whatever."; "Okay if like my  spacebar  quite a bit?   " -> "Sure."; newline, carriage return, space, tab -> "Fine. Be that way!"; "This is a statement ending with whitespace      " -> "Whatever."; a newline then "Does this cryogenic chamber make" then a newline then " me look fat?" -> "Sure.".

## Output

`main` runs every case, prints a few inputs with Bob's replies, then `bob: 25 tests passed`.