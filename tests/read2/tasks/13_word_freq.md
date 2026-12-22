# Most common words

Read all of standard input. A word is a run of one or more ASCII letters (`A` to `Z`, `a` to `z`); every other byte separates words. Words are compared in lower case, so `The` and `the` are the same word.

Write the 10 most common words, one per line, as `<word> <count>` with the word in lower case. Order them by count, largest first; words with the same count are in byte order (`a` before `ab` before `b`). When there are fewer than 10 different words, write all of them. When there are none, write nothing.

Example input:

```
The cat and the hat. THE END, and the cat!
```

Output:

```
the 4
and 2
cat 2
end 1
hat 1
```
