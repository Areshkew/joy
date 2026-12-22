# Caesar shift

The first line of standard input holds a shift k, an integer from -1000 to 1000, and a line break. The rest of the input is the text.

Write the text with each letter moved k places forward in the alphabet, wrapping around: with k = 3, `a` becomes `d` and `z` becomes `c`; with k = -1, `a` becomes `z`. Upper-case letters stay upper case and lower-case letters stay lower case. All other bytes, line breaks included, are written as they are. Write nothing else.

Example input:

```
3
Hello, World! xyz
```

Output:

```
Khoor, Zruog! abc
```
