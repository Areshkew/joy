# Run-length coding

Standard input holds two lines, each ending with `\n`. The first line is `encode` or `decode`. The second line is the text.

For `encode`, the text has only printable ASCII bytes that are not digits (no `0` to `9`). Replace each run of the same byte by the length of the run in decimal, followed by the byte: `aaab` becomes `3a1b`.

For `decode`, the text is the result of an encode, and you write the original text: `3a1b` becomes `aaab`. Run lengths can have more than one digit, as in `12x`.

Write the result and `\n`. An empty text gives an empty line.

Example input:

```
encode
WWWWBBBW  !
```

Output:

```
4W3B1W2 1!
```
