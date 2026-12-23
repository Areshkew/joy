# Joy for VS Code

Syntax coloring for Joy (`.joy` files), and the errors of `joy check` in the Problems panel.

## What it does

- Colors comments (also nested `/* */`), strings and their escapes (a bad escape is marked), `#string` texts, numbers, keywords, directives such as `#import` and `#run`, notes such as `@test`, built-in types, `$T`, and the names of declared procedures and types. The colors come from your color theme.
- Comments with Ctrl+/, matching brackets, auto-closing of brackets and quotes, indentation after `{`.
- A problem matcher, `$joy`, that turns each error line of `joy check`, `joy build` or `joy run` into an entry of the Problems panel, at its file, line and column; and `$joy-run`, for the `bounds check failed`, `cast check failed`, `integer overflow` and `the enum union holds another member` lines of a program that `joy run` runs.

It has no language server: no go to definition, hover or completion yet.

## Install

In the Joy repository:

```text
joy run editors/vscode/pack.joy
code --install-extension build/editor/joy-0.1.0.vsix
```

## Tasks

The Joy repository has `.vscode/tasks.json` with "joy check" (Ctrl+Shift+B: the current file as a program), "joy check folder" (all `.joy` files of the current file's folder as one module, such as `lib/std/str` or `src/joyc`, with `--obj` so no `main` is needed), "joy build" (into `build/`) and "joy run". In another project, put this in `.vscode/tasks.json` (with `joy` on your PATH, or its full path):

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "joy check",
      "type": "process",
      "command": "joy",
      "args": ["check", "${file}"],
      "problemMatcher": "$joy",
      "group": { "kind": "build", "isDefault": true }
    }
  ]
}
```

## Limits

- `joy check` counts a column in bytes, VS Code in characters. On a line with a non-ASCII character (in a string or comment) before the error, the mark is a few columns to the right.
- What a `#run` program writes before it fails (for example a failed `assert`) is not a Problems entry; the error at the `#run` is.
- A file of a module (most files of `lib/` and `src/joyc/`) gives false errors with "joy check", which checks one file as a whole program; use "joy check folder".
- A TextMate grammar sees text, not meaning: `int`, `float` and `Type` used as a plain variable (`if float {`) keep the type color, and a polymorphic struct with arguments (`Pair(s32, bool)`) has the color of a call.
- Folding follows indentation, so a `#string` whose text starts at column 0 ends the fold of the procedure around it.
- When a program writes text with no line end just before a failed check, that text joins the check's line and `$joy-run` cannot find the file.
