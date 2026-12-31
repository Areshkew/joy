# Joy for VS Code

Colors for Joy (`.joy` files), and the help of the language server `joyc lsp`: errors while you type, go to definition, hover, completion, references, outline and formatting.

## What it does

- Marks errors while you type, also in files that you have not saved. The code of an error, such as `E0401`, is a link to its page.
- Go to definition (F12), also into the standard library, and all references (Shift+F12).
- Hover shows the declaration of a name and the comment above it.
- Completion after a `.` and while you type a name: members, also in `Type{...}`, enum values, names of a module, locals. A module of the standard library that the program does not import yet is offered too, and its `#import` is added.
- The parameters of a call while you write it, after `(` and `,`, with the one that comes next marked.
- An outline of the file, and Format Document (Shift+Alt+F), which does what `joyc fmt` does.
- Colors comments (also nested `/* */`), strings and their escapes (a bad escape is marked), `#string` texts, numbers, keywords, directives such as `#import` and `#run`, notes such as `@test`, built-in types, `$T`, and the names of declared procedures and types. The colors come from your color theme.
- Comments with Ctrl+/, matching brackets, auto-closing of brackets and quotes, indentation after `{`.
- A problem matcher, `$joy`. It turns each error line of `joyc check`, `joyc build` or `joyc run` into an entry of the Problems panel, at its file, line and column.
- A second problem matcher, `$joy-run`, for the lines of a program that `joyc run` runs: `bounds check failed`, `cast check failed`, `integer overflow` and `the enum union holds another member`.

## Install

Download `joy-0.2.0.vsix` from the [release](https://github.com/Areshkew/joy/releases), and run this in its folder:

```text
code --install-extension joy-0.2.0.vsix
```

To make this file yourself, run `joyc run editors/vscode/pack.joy` in the Joy repository.

The extension runs the `joyc` on your PATH. The setting `joy.path` names another one.

When `joyc` checks a program, it runs the compile-time code of that program (`#run`). So in a folder that you do not trust, VS Code shows only colors. That code can call C only with the setting `joy.allowC`, or with `joyc lsp --allow-c` in another editor.

## Which program a file is in

`joyc lsp` looks for the program of each open file in this order:

1. The nearest folder above it with a `build.joy`, when that program has the file.
2. The file alone, when it has a `main`.
3. The program of a file that has a `#load` of it, in the same folder or the one above. A file with a `main` comes first.
4. The program of another open file that imports it.
5. The file alone, when it has a `#load` of a file beside it, as a test has.
6. All files of its folder together, as a module.

## Other editors

Every editor that speaks the Language Server Protocol can use `joyc lsp`, over standard input and output. For Neovim 0.11 or newer:

```lua
vim.filetype.add({ extension = { joy = 'joy' } })
vim.lsp.config('joy', { cmd = { 'joyc', 'lsp' }, filetypes = { 'joy' }, root_markers = { 'build.joy', '.git' } })
vim.lsp.enable('joy')
```

For Helix, in `languages.toml`:

```toml
[language-server.joy]
command = "joyc"
args = ["lsp"]

[[language]]
name = "joy"
scope = "source.joy"
file-types = ["joy"]
comment-token = "//"
indent = { tab-width = 4, unit = "    " }
language-servers = ["joy"]
```

## Tasks

You need no task to see errors. A task shows those of files that are not open.

The Joy repository has `.vscode/tasks.json` with four tasks:

- "joyc check" (Ctrl+Shift+B): the current file as a program.
- "joyc check folder": all `.joy` files of the current file's folder as one module, such as `lib/std/str`. It uses `--obj`, so no `main` is needed.
- "joyc build": into `build/`.
- "joyc run".

In another project, put this in `.vscode/tasks.json` (with `joyc` on your PATH, or its full path):

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "joyc check",
      "type": "process",
      "command": "joyc",
      "args": ["check", "${file}"],
      "problemMatcher": "$joy",
      "group": { "kind": "build", "isDefault": true }
    }
  ]
}
```

## Limits

- References are those of one program: a module that several programs use has more.
- In a generic procedure that nothing calls, only names with a written type have one.
- The entries of a task count columns in bytes, VS Code in characters. On a line with a non-ASCII character (in a string or comment) before the error, the mark of a task is a few columns to the right. Those of the language server are right.
- What a `#run` program writes before it fails (for example a failed `assert`) is not a Problems entry; the error at the `#run` is.
- A file of a module (most files of `lib/` and `src/joyc/`) gives false errors with "joyc check", which checks one file as a whole program; use "joyc check folder". `src/joyc/` is one module in several folders: run `joyc check` in the repository root, which reads `build.joy`.
- A TextMate grammar sees text, not meaning: `int`, `float` and `Type` used as a plain variable (`if float {`) keep the type color, and a polymorphic struct with arguments (`Pair(s32, bool)`) has the color of a call.
- Folding follows indentation, so a `#string` whose text starts at column 0 ends the fold of the procedure around it.
- When a program writes text with no line end just before a failed check, that text joins the check's line and `$joy-run` cannot find the file.
