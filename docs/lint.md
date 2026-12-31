# joyc lint

`joyc lint` finds probable mistakes and needless complexity in a program that compiles.

```text
> joyc lint copy.joy
copy.joy:7:11: error unread-error: nothing reads if the call worked: test ok, or name it _
1 findings
```

With no file it takes the program of `build.joy`. It reports only files below the current folder. Every finding is an error, and the exit code is then 1. The other commands never show these findings.

| Option | What it does |
|---|---|
| `--rule <name>` | Uses only this rule. It can be given more than once. |
| `--no-rule <name>` | Uses all rules but this one. |
| `--target <target>` | Checks the program as built for this system. With several, it checks it for each of them. |
| `--allow-c`, `--dll`, `--obj` | As for `joyc check` and `joyc build`. |

Code inside `#if` can be the only code that reads a variable. Give each system that the program is for with `--target`. The rules unused-local, unused-param, unread-error, dead-store and unused-declaration then report only what is true for all of them.

## Rules

Probable mistakes:

| Rule | What it reports |
|---|---|
| `mixed-logic` | `&&` inside `\|\|` with no parentheses |
| `enum-ifs` | Three or more `if`s that test values of one enum, where a new value would be left out with no message |
| `open-switch` | A `switch` on an enum that leaves values out, with no `#all_cases` and no `case:` |
| `literal-result` | A procedure with an `allocator` parameter that returns a string literal, which the caller then frees |
| `unread-error` | A result that says if the call worked, and that nothing reads |
| `dead-store` | A value that is replaced or dropped before anything reads it |
| `repeated-condition` | The same condition twice in `&&` and `\|\|`, where the second one changes nothing. Not with a call between the two, which could change it |
| `missing-must-use` | A procedure that returns an error, or a value and a `bool`, with no `#must_use` |

Code that nothing uses:

| Rule | What it reports |
|---|---|
| `unused-local` | A variable that nothing reads |
| `unused-param` | A parameter that the procedure does not read |
| `unused-declaration` | A procedure, type, constant, global or import that nothing uses |

Complexity:

| Rule | What it reports |
|---|---|
| `complexity` | A procedure with a complexity over 25: each branch and loop counts 1, and 1 more for each level that it is inside of |
| `nesting` | Blocks more than 4 levels deep |
| `many-params` | More than 7 parameters |
| `simpler-form` | Code with a shorter form in Joy, such as `x = x + 1` |
| `copied-code` | 100 or more tokens that are the same in two places |

Comments:

| Rule | What it reports |
|---|---|
| `unexplained-opt-out` | `#no_bounds_check`, `#wrap` and similar marks with no comment that says why |
| `stale-path` | A comment that names a file that does not exist. `xx` and `NN` in a name stand for any number. |
| `exception` | An exception with no reason, for a rule that does not exist, or with nothing to except |

A variable whose name starts with `_` may stay unread.

## Exceptions

A comment takes out one finding of one rule. It stands on the line of the finding, or alone on the line before it, and gives a reason:

```joy
// lint: many-params: C calls it with these
draw :: (a: s32, b: s32, c: s32, d: s32, e: s32, f: s32, g: s32, h: s32) {}
```

An exception that no longer matches a finding is an error, so old ones do not stay in the code.
