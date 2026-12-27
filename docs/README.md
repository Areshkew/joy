# Joy

Joy is an open-source (MIT) systems language like Jai. It compiles to small native programs, runs code at compile time, and its compiler is written in Joy.

It builds programs for Windows x64, Linux x64 and arm64, macOS arm64 and WebAssembly (WASI and the browser). The compiler runs on Windows, Linux and macOS. [New versions keep your programs working](compatibility.md).

The website is https://joy.areshk.dev.

## Get the compiler

[Install](install.md) has the downloads, and how to build Joy from its source.

## First program

```joy
main :: () -> s64 {
    print("Hello, world!\n");
    return 0;
}
```

Save it as `hello.joy`. These commands use it:

```text
joyc run hello.joy                             run it with no build
joyc build hello.joy                           write hello, or hello.exe on Windows
joyc build --target linux-x64 hello.joy        build it for another system
joyc help                                      show every command
```

The other targets are `windows-x64`, `linux-arm64`, `macos-arm64` and `wasm32-wasi`.

## Documentation

| Path | What it holds |
|---|---|
| [install.md](install.md) | How to install Joy, and how to build it from its source |
| [getting-started.md](getting-started.md) | From installing Joy to a tested program, with a short tour of the language |
| [../examples/README.md](../examples/README.md) | Every feature in a small program, with its output |
| [types.md](types.md) | Every type, with its size and examples |
| [language/spec.md](language/spec.md) | The rules of the language, as numbered clauses, each with the tests that check it |
| [../lib/std/README.md](../lib/std/README.md) | The standard library: every module and procedure, with examples |
| [packages.md](packages.md) | How to use packages |
| [compatibility.md](compatibility.md) | What stays the same in later versions |
| [c-headers.md](c-headers.md) | How to use a C library: Joy declarations from its header |
| [fast-programs.md](fast-programs.md) | How to make a program fast: `--optimize`, vectors, all processors at once and newer processors |
| [assembly.md](assembly.md) | How to write a procedure in assembly, with the list of instructions |
| [errors/](errors/) | One page per compile error, with a wrong and a fixed example |
| [../editors/vscode/README.md](../editors/vscode/README.md) | The VS Code extension |
| [licences.md](licences.md) | Files and tools from other projects, with their licences |

`tests/joy2/` and `tests/ports/` have several hundred more small programs.

## Tests

```text
build/joyc/joyc.exe run tests/run_all.joy
```
