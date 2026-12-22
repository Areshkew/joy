# Stack machine

Standard input holds a program for a small stack machine, one instruction per line; every line ends with `\n`. Lines are numbered from 1. A line is one of:

- empty, or only spaces: does nothing,
- `<name>:`: a label, where the name is 1 to 30 ASCII letters, digits or `_`; does nothing,
- an instruction, maybe with spaces before it, and its argument after one or more spaces:
  - `push <integer>`: pushes the integer (digits, maybe after one `-`; it fits in a signed 64-bit integer),
  - `pop`: removes the top value,
  - `dup`: pushes a copy of the top value,
  - `swap`: swaps the two top values,
  - `add`, `sub`, `mul`: take the top value b and the value a under it and push `a + b`, `a - b` or `a * b` (wrapping around on overflow as two's complement 64-bit integers),
  - `print`: removes the top value and writes it and `\n`,
  - `jmp <label>`: goes on at the label,
  - `jz <label>`: removes the top value and goes on at the label if it is 0,
  - `halt`: stops.

The program starts at line 1 with an empty stack and stops after its last line or at `halt`. The exit code is 0.

Error messages go to standard output, like all other output.

Before the program runs, check it. If a line is none of the above, write `error: bad instruction at line <n>` for the first such line and stop with exit code 1. If a `jmp` or `jz` names a label that no line defines, write `error: unknown label at line <n>` for the first such line and stop with exit code 1. If a label is defined twice, write `error: duplicate label at line <n>` for its second line, and stop with exit code 1. Report only the first error by line number.

While it runs: if an instruction needs more values than the stack holds, write `error: stack underflow at line <n>` and stop with exit code 1. If the program runs more than 1000000 instructions (labels and empty lines do not count), write `error: too many steps` and stop with exit code 1. Output written before an error stays.

Example input:

```
push 3
loop:
dup
print
push 1
sub
dup
jz done
jmp loop
done:
halt
```

Output:

```
3
2
1
```
