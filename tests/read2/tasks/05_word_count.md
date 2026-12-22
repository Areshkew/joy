# Count lines, words and bytes

Read all of standard input (any bytes). Write one line with three numbers separated by one space:

1. the number of line breaks (`\n` bytes),
2. the number of words: a word is a run of one or more bytes that are not a space, tab (`\t`), `\n` or `\r`,
3. the number of bytes.

Example input (the last line ends with `\n`):

```
one two  three
four
```

Output:

```
2 4 20
```
