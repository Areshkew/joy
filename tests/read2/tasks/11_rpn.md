# Reverse Polish calculator

Standard input holds lines; every line ends with `\n`. Each line is an expression in reverse Polish notation: tokens separated by one or more spaces. A token is an integer (digits, maybe after one `-`, as in `-12`) or one of the operators `+`, `-`, `*`, `/`. An integer pushes itself on a stack. An operator takes the top value b and the value a under it, and pushes `a + b`, `a - b`, `a * b` or `a / b`. Division rounds toward zero, so `-7 2 /` is `-3`. All values fit in a signed 64-bit integer.

For each line, write the one value left on the stack. Write `error` instead when the line is not valid: a token that is neither an integer nor an operator, an operator with fewer than two values on the stack, a division by zero, or not exactly one value left at the end (an empty line is not valid).

The exit code is the number of lines that gave `error` (0 when all were valid).

Example input:

```
3 4 + 2 *
5 1 2 + 4 * + 3 -
1 +
-7 2 /
```

Output, and exit code 1:

```
14
14
error
-3
```
