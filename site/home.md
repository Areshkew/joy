# The Joy Programming Language

![The Joy runner: a laughing figure running in front of the sun](joy.svg)

Joy is a systems language in the style of Jai. It compiles straight to machine code, runs your own code at compile time, and gives you full control of memory. The compiler is written in Joy and builds itself from a small assembly program.

Joy needs nothing else to build a program: no linker, no C compiler and no SDK. New here? Read [Getting started](../docs/getting-started.md).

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
> joy run squares.joy
The largest square is 81.
```

## Joy in numbers

| What | Joy |
|---|---:|
| Time to build a program of 100,000 lines | 0.14 s |
| Memory that this build uses | 60 MB |
| Size of the compiler with its library | 1.1 MB |
| Size of a hello world program on Windows, without debug data | 12 KB |

Measured on one Windows PC with Joy's [release check](../tests/release/check_release.joy). The [comparison](comparison.md) has the same numbers for nine other compilers.

## Where it runs

| System | Builds programs for it | The compiler runs on it |
|---|---|---|
| Windows x64 | yes | yes |
| Linux x64 | yes | yes |
| WebAssembly | yes | no |
| macOS arm64 | in testing | in testing |

Windows and Linux each build programs for every system in this table.

There is no release yet, and the language may still change.

## News

- **22 December 2026**: the compiler runs on a Mac for the first time. The last tests there are under way.
- **21 December 2026**: Joy builds programs for Linux and WebAssembly, and the compiler runs on Linux.
