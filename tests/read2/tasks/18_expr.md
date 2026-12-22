# Expression evaluator

Standard input holds lines; every line ends with `\n`. Each line is an integer expression with:

- non-negative integer literals (digits only),
- the binary operators `+`, `-`, `*`, `/` and `%`,
- unary minus, as in `-3` or `-(2+1)` or `2*-3`,
- parentheses,
- any number of spaces between tokens.

`*`, `/` and `%` bind tighter than `+` and `-`; operators of the same level go from left to right, so `8-3-2` is 3. `/` rounds toward zero and `%` has the sign of the left operand, as in C: `-7/2` is -3 and `-7%2` is -1. All values fit in a signed 64-bit integer.

For each line, write its value. Write `error` instead when the line is not a valid expression (an empty line is not valid) or when it divides by zero (with `/` or `%`). The exit code is 0.

Example input:

```
1 + 2 * 3
(1+2)*3
-7 % 2
2 * (3
10 / (5 - 5)
```

Output:

```
7
9
-1
error
error
```
