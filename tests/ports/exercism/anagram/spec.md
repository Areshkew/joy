# anagram

Source: exercism/jai at `a5ceb4587d`, `exercises/practice/anagram` (MIT). Written from the exercise's instructions and test values, not from its Jai code.
Tests: 16

## Behavior

`find_anagrams(word: string, candidates: []string) -> []string` gives the candidate words that are anagrams of `word`. Letters are compared ignoring case, but each result keeps the candidate's own case and the candidates' order. A word is not its own anagram, even when only its case differs; an anagram must use all letters exactly once.

## Cases

The exercise's 16 test cases: "diaper" with ["hello", "world", "zombies", "pants"] -> []; "solemn" with ["lemons", "cherry", "melons"] -> ["lemons", "melons"]; "good" with ["dog", "goody"] -> []; "listen" with ["enlists", "google", "inlets", "banana"] -> ["inlets"]; "allergy" with ["gallery", "ballerina", "regally", "clergy", "largely", "leading"] -> ["gallery", "regally", "largely"]; "nose" with ["Eons", "ONES"] -> ["Eons", "ONES"]; "mass" with ["last"] -> []; "Orchestra" with ["cashregister", "Carthorse", "radishes"] -> ["Carthorse"]; "Orchestra" with ["cashregister", "carthorse", "radishes"] -> ["carthorse"]; "orchestra" with ["cashregister", "Carthorse", "radishes"] -> ["Carthorse"]; "go" with ["goGoGO"] -> []; "tapper" with ["patter"] -> []; "BANANA" with ["BANANA"] -> []; "BANANA" with ["Banana"] -> []; "BANANA" with ["banana"] -> []; "LISTEN" with ["LISTEN", "Silent"] -> ["Silent"].

## Output

`main` runs every case, prints a few anagram results, then `anagram: 16 tests passed`.