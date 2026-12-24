# Joy

Joy is an open-source (MIT) systems language like Jai. It compiles to small native programs, runs code at compile time, and its compiler is written in Joy.

It builds programs for Windows x64, Linux x64, macOS arm64 and WebAssembly (WASI and the browser). The compiler runs on Windows, Linux and macOS. There is no release yet, and the language may still change.

The website is https://joy.areshk.dev.

## Get the compiler

Clone the repository and run this in its folder, on Windows in Git Bash. It needs Python 3. It downloads the assembler fasm and builds the compiler from its assembly source, in under a minute.

```text
bash .github/setup.sh
```

The compiler is then `build/joyc/joyc.exe`, or `build/joyc/joyc` on Linux. A Mac gets its first compiler from one of these. Build it there with this command, and copy it to `build/joyc/joyc` in a clone on the Mac:

```text
build/joyc/joyc.exe build --target macos-arm64 -o joyc-mac
```

## First program

```joy
main :: () -> s64 {
    print("Hello, world!\n");
    return 0;
}
```

```text
build/joyc/joyc.exe run hello.joy                             run it with no build
build/joyc/joyc.exe build hello.joy                           write hello.exe
build/joyc/joyc.exe build --target linux-x64 hello.joy        build it for another system
build/joyc/joyc.exe help                                      show every command
```

The other targets are `windows-x64`, `wasm32-wasi` and `macos-arm64`.

## Documentation

| Path | What it holds |
|---|---|
| [getting-started.md](getting-started.md) | From installing Joy to a tested program, with a short tour of the language |
| [language/spec.md](language/spec.md) | The rules of the language, as numbered clauses, each with the tests that check it |
| [../lib/std/README.md](../lib/std/README.md) | The standard library: every module and procedure, with examples |
| [packages.md](packages.md) | How to use packages |
| [c-headers.md](c-headers.md) | How to use a C library: Joy declarations from its header |
| [errors/](errors/) | One page per compile error, with a wrong and a fixed example |
| [../editors/vscode/README.md](../editors/vscode/README.md) | The VS Code extension |
| [licences.md](licences.md) | Files and tools from other projects, with their licences |

`tests/joy2/` and `tests/ports/` have several hundred small programs to read as examples.

## Tests

```text
build/joyc/joyc.exe run tests/run_all.joy
```
