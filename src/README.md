# The source of the compiler

Joy builds itself from a small program in assembly, so no other compiler is needed. Each folder here is one step of that chain. Only `joyc` is the compiler that people use; the others exist to build it from nothing, or to test it.

| Folder | Written in | What it is | Used by |
|---|---|---|---|
| `seed/` | assembly (fasm) | `joy0`, a compiler for Joy-0, a small part of Joy | step A of the chain |
| `boot0/` | Joy-0 | The support library of `joy1`: files, memory, tables, the system | step B of the chain |
| `joy1/` | Joy-0 | `joy1`, a compiler for a larger part of Joy, enough for `joyc` | step C of the chain; its parser is the reference for `tests/joyc/compare_trees.joy` |
| `joyc/` | Joy | The compiler: `joyc build`, `run`, `check`, `test`, `fmt`, `lsp` and the rest | everyone |
| `proto/` | Joy | An early prototype of the IR and its interpreter, from which `joyc/ir/ir.joy` grew | only as input files for `tests/joyc/compare_trees.joy` |

## The chain

`bootstrap/chain.joy` runs these steps. `.github/setup.sh` starts it, and [Install](../docs/install.md) says how.

| Step | What runs | What it makes |
|---|---|---|
| A | fasm on `seed/joy0.asm` | `joy0` |
| B | `joy0` on `boot0/` and `joy1/` | `joy1` |
| C | `joy1` on `joyc/` | `joyc-a` |
| D | `joyc-a build` with `build.joy` | `joyc-b` |
| E | `joyc-b build` with `build.joy` | `joyc-c` |

The chain passes only when `joyc-b` and `joyc-c` are the same bytes: the compiler then builds itself to the same result. `bootstrap/seed.sha256` holds the SHA-256 of the seed as it was last reviewed, and `tests/docs/check_docs.joy` checks it.

Step C means that the source of `joyc` must stay in the part of Joy that `joy1` compiles. A program written in Joy may use every feature; the source of the compiler may not. The one exception is `joyc/cmd/threads.joy`, which step C replaces with `bootstrap/threads.joy`. A new feature of the language goes in `joyc` alone. `joy1` changes only when the source of `joyc` itself needs more than `joy1` has.

## Where to start in joyc

`joyc/cmd/main.joy` reads the command line and calls each step. Each file starts with a comment that says what it does.

All files of `joyc` are one module, in these folders:

| Folder | What it has |
|---|---|
| `joyc/front/` | Source text to syntax tree |
| `joyc/check/` | Names and types |
| `joyc/ir/` | The intermediate code |
| `joyc/run/` | Compile-time execution (`#run`) and `joyc run` |
| `joyc/opt/` | `--optimize` |
| `joyc/cg/` | The shared code generator, object model and assembler |
| `joyc/x64/` | The x64 processor, with its calling rules |
| `joyc/arm64/` | The arm64 processor, with its calling rules |
| `joyc/wasm/` | WebAssembly, with its calling rules |
| `joyc/link/` | Object files and executables |
| `joyc/debug/` | Debug information |
| `joyc/cmd/` | The command line, threads and the system |
