# Matrix product

Standard input starts with a line of three numbers `n m p` (each 1 to 50). Then come n lines of m integers each: the matrix A. Then come m lines of p integers each: the matrix B. Numbers on a line are separated by one or more spaces. Every value in the input and in the product fits in a signed 64-bit integer. Every line ends with `\n`.

Write the product A times B: n lines of p integers each, separated by one space.

Example input:

```
2 3 2
1 2 3
4 5 6
7 8
9 10
11 12
```

Output:

```
58 64
139 154
```
