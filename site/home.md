# The Joy Programming Language

![The Joy runner: a laughing figure running in front of the sun](joy.svg)

Joy is a systems language in the style of Jai. It compiles straight to machine code, runs your own code at compile time, and gives you full control of memory. The compiler is written in Joy and builds itself from a small assembly program.

Joy needs nothing else to build a program: no linker, no C compiler and no SDK. New here? [Install](../docs/install.md) it, read [Getting started](../docs/getting-started.md), or look at the [examples](../examples/README.md): every feature in a small program, with its output.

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

Measured on one PC on 27 December 2026, the million lines with Linux and the rest with Windows. The [comparison](comparison.md) has the same numbers for other compilers, and says how they were measured.

## Where it runs

| System | Builds programs for it | The compiler runs on it |
|---|---|---|
| Windows x64 | yes | yes |
| Linux x64 | yes | yes |
| Linux arm64 | yes | yes |
| WebAssembly | yes | no |
| macOS arm64 | yes | yes |

Windows, Linux and macOS each build programs for every system in this table.

[Install](../docs/install.md) Joy with one download of about 1 MB. [New versions keep your programs working](../docs/compatibility.md).

## News

- **31 December 2026**: Joy 0.2.0 fixes about 100 bugs, a few of them security problems. `joyc run` runs a program as machine code, and [`joyc lint`](../docs/lint.md) finds probable mistakes. A few programs need a [small change](../docs/compatibility.md).
- **27 December 2026**: Joy 0.1.1 names the command `joyc`. In 0.1.0 it was `joy`, and Windows has a program with that name.
- **27 December 2026**: Joy 0.1.0, the first release, [is here](../docs/install.md), with an extension for VS Code. From now on, [new versions keep your programs working](../docs/compatibility.md).
- **27 December 2026**: on Linux and macOS each thread keeps small free blocks of memory for itself, so `alloc` and `free` are faster. Ten test programs need [1.04 times the time of C](comparison.md), before 1.09.
- **27 December 2026**: the [examples](../examples/README.md) show every feature of Joy in a small program, with what goes in and what comes out. Some of them run in the page with your own input.
- **27 December 2026**: a program for WebAssembly can use [C libraries](../docs/c-headers.md) such as SQLite, and the web server of the [library](../lib/std/README.md) speaks `https`.
- **26 December 2026**: `std/soa` has lists that keep each member of a struct in [an array of its own](../docs/fast-programs.md), for loops that need only a few of the members.
- **26 December 2026**: `joyc lsp` helps [your editor](../editors/vscode/README.md): errors while you type, go to definition, completion, and more. `joyc fmt` lays out source files.
- **26 December 2026**: the web server of the [library](../lib/std/README.md) shares a few threads between all connections, and `std/net` can wait for thousands of sockets at once. The server answers 640,000 requests in a second on 4 cores, before 390,000.
- **26 December 2026**: `#parallel for` runs the passes of a loop [on all processors](../docs/fast-programs.md). On 8 cores, a picture of the Mandelbrot set takes a thirteenth of the time.
- **26 December 2026**: `joyc build --optimize` uses the vector instructions of the processor for loops over arrays. Ten test programs need 1.09 times the time of C, before 1.21. A new guide tells [how to make a program fast](../docs/fast-programs.md).
- **26 December 2026**: Joy has [vectors](../docs/fast-programs.md) as a type, and procedures can be written in [assembly](../docs/assembly.md).
- **25 December 2026**: `joyc build --optimize` makes faster programs. Ten test programs need 1.21 times the time of C, before 2.43.
- **25 December 2026**: a program of a million lines builds in 0.4 seconds, before in 0.5.
- **24 December 2026**: `joyc build` uses all threads of the processor. A program of a million lines builds in 0.5 seconds, before in 1.4.
- **24 December 2026**: the [library](../lib/std/README.md) has `exp`, `log`, `pow`, `sin`, `cos`, `tan` and `atan2`. They give the same bits on every system.
- **24 December 2026**: Joy builds programs for Linux on arm64, and the compiler runs there.
- **24 December 2026**: a `for` loop can go over [your own structs](../docs/getting-started.md), and over a map or a set.
- **24 December 2026**: the [comparison](comparison.md) has a program of a million lines. Joy builds it in 1.4 seconds.
- **22 December 2026**: the compiler runs on a Mac. It builds itself there and passes every test that runs there.
- **21 December 2026**: Joy builds programs for Linux and WebAssembly, and the compiler runs on Linux.
