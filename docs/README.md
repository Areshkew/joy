# The Joy Programming Language

![The Joy runner: a laughing figure running in front of the sun](../site/joy.svg)

**Joy is an open-source systems language in the style of Jai.** It compiles straight to machine code, runs your own code at compile time, and gives you full control of memory. The compiler is written in Joy and builds itself from a small assembly program.

Joy needs nothing else to build a program: no linker, no C compiler and no SDK. It is free to use, under the [MIT licence](../LICENSE).

[Website](https://joy.areshk.dev) · [Install](install.md) · [Getting started](getting-started.md) · [Examples](../examples/README.md) · [Roadmap](roadmap.md)

## Why Joy

- **Fast builds.** A program of 100,000 lines builds in 0.06 s, and one of a million lines in 0.4 s.
- **Fast programs.** With `--optimize`, ten test programs need 1.05 times the time of C.
- **Code at compile time.** `#run` runs your procedures while the program compiles, and `#insert` adds the code it writes.
- **Your memory, your rules.** Allocators, temporary memory and an implicit `context`, as in Jai.
- **Mistakes found early.** Debug builds check indexes, overflow, casts and leaks, and `--race` finds data races.
- **One download.** About 1 MB, with the compiler, the library, a language server, a formatter, tests and packages.

## A first look

```joy
// A table of squares, made while the program is compiled.
SQUARES :: #run make_squares();

make_squares :: () -> []s64 {
    t: [..]s64;
    for i in 0..<10 { array_add(*t, i * i); }
    return t;
}

// One procedure for every type of item.
largest :: (items: []$T) -> T {
    best := items[0];
    for x in items { if x > best { best = x; } }
    return best;
}

main :: () -> s64 {
    print("The largest square is %.\n", largest(SQUARES));
    return 0;
}
```

```text
> joyc run squares.joy
The largest square is 81.
```

## Joy in numbers

| What | Joy |
|---|---:|
| Time to build a program of 100,000 lines | 0.06 s |
| Memory that this build uses | 63 MB |
| Time to build a program of a million lines | 0.4 s |
| Size of the compiler with its library | 2.8 MB |
| Size of a hello world program on Windows, without debug data | 14 KB |

Measured on one PC on 27 December 2026. The [comparison](../site/comparison.md) has the same numbers for other compilers, and says how they were measured.

## Where it runs

| System | Builds programs for it | The compiler runs on it |
|---|---|---|
| Windows x64 | yes | yes |
| Linux x64 | yes | yes |
| Linux arm64 | yes | yes |
| macOS arm64 | yes | yes |
| WebAssembly (WASI and the browser) | yes | no |

Windows, Linux and macOS each build programs for every system in this table.

## Get started

[Install](install.md) has the downloads, and how to build Joy from its source. Then:

```text
joyc run hello.joy                             run it with no build
joyc build hello.joy                           write hello, or hello.exe on Windows
joyc build --target linux-x64 hello.joy        build it for another system
joyc test hello.joy                            run the procedures noted @test
joyc help                                      show every command
```

[New versions keep your programs working](compatibility.md).

## Where Joy is going

Joy's aim is a fast, open-source language with what Jai offers, and more. The [roadmap](roadmap.md) lists what is done, what is missing, and the order of the work. Bugs come first: each stage starts only when the bugs found in the one before it are fixed.

## Documentation

| Page | What it holds |
|---|---|
| [Install](install.md) | How to install Joy, and how to build it from its source |
| [Getting started](getting-started.md) | From installing Joy to a tested program, with a short tour of the language |
| [Examples](../examples/README.md) | Every feature in a small program, with its output |
| [Types](types.md) | Every type, with its size and examples |
| [Language rules](language/spec.md) | The rules of the language, as numbered clauses, each with the tests that check it |
| [Standard library](../lib/std/README.md) | Every module and procedure, with examples |
| [Packages](packages.md) | How to use packages |
| [Compatibility](compatibility.md) | What stays the same in later versions |
| [C headers](c-headers.md) | How to use a C library: Joy declarations from its header |
| [Fast programs](fast-programs.md) | `--optimize`, vectors, all processors at once and newer processors |
| [Lint](lint.md) | `joyc lint`: the rules that find probable mistakes, and how to make an exception |
| [Assembly](assembly.md) | How to write a procedure in assembly, with the list of instructions |
| [Error messages](errors/) | One page per compile error, with a wrong and a fixed example |
| [VS Code](../editors/vscode/README.md) | The extension for VS Code |
| [Roadmap](roadmap.md) | What comes next, and in which order |
| [Compiler source](../src/README.md) | The folders of `src/`, and how Joy builds itself from assembly |
| [Licences](licences.md) | Files and tools from other projects, with their licences |

`tests/joy2/` and `tests/ports/` have several hundred more small programs.

## Help with Joy

- Found a bug? Open an [issue](https://github.com/Areshkew/joy/issues) with a small program that shows it, the command, and what you expected.
- A security problem goes by the way that [SECURITY.md](../SECURITY.md) gives, not in a public issue.
- Run every test before you send a change:

```text
build/joyc/joyc.exe run tests/run_all.joy
```

## Licence

Joy is under the [MIT licence](../LICENSE). Files from other projects keep their own licences, which [licences.md](licences.md) lists.
