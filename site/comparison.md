# Comparison

Joy next to C with tcc and eight other languages. All of them build the same two programs on the same PC, on 22 December 2026. The rows are in order of the build time of the large program.

## Build a large program

The program has 6,700 small functions, about 100,000 lines. Each compiler makes a debug build of it.

| Compiler | Build time | Memory |
|---|---:|---:|
| [tcc](https://bellard.org/tcc/) (C) | 0.073 s | 14 MB |
| **Joy** | **0.143 s** | **60 MB** |
| [Vox](https://github.com/MrSmith33/vox) | 0.172 s | 109 MB |
| [Onyx](https://onyxlang.io) | 0.255 s | 254 MB |
| [D](https://dlang.org) | 0.824 s | 581 MB |
| [C3](https://c3-lang.org) | 0.862 s | 324 MB |
| [Go](https://go.dev) | 1.635 s | 389 MB |
| [Odin](https://odin-lang.org) | 2.031 s | 1,367 MB |
| [BL](https://github.com/biscuitlang/bl) | 3.229 s | 901 MB |
| [Zig](https://ziglang.org) | 5.444 s | 1,423 MB |

Memory is the most that all processes of the build had reserved at one time.

## Hello world and the install

| Compiler | Build time | Size of the program | Size of the compiler | What else it needs |
|---|---:|---:|---:|---|
| tcc (C) | 0.009 s | 3.5 KB | 1.6 MB | nothing |
| **Joy** | **0.009 s** | **17.5 KB** | **1.1 MB** | nothing |
| Vox | 0.011 s | 2.5 KB | 2.8 MB | nothing |
| Onyx | 0.090 s | 82 KB | 29 MB | nothing |
| D | 0.285 s | 1,707 KB | 314 MB | nothing |
| C3 | 0.352 s | 258 KB | 81 MB | Microsoft's SDK |
| Go | 0.387 s | 2,388 KB | 236 MB | nothing |
| Odin | 0.242 s | 555 KB | 482 MB | Microsoft's SDK |
| BL | 0.164 s | 53 KB | 254 MB | Microsoft's SDK |
| Zig | 1.956 s | 1,918 KB | 361 MB | nothing |

- The size of the compiler is the unpacked download, with its library. The parts from Microsoft are not counted.
- [Odin](https://github.com/odin-lang/Odin/blob/75bf49a8166bc194b5dece13fc43caf12ee111d7/src/linker.cpp), [BL](https://github.com/biscuitlang/bl/blob/0.14.0/src/setup.c) and [C3](https://github.com/c3lang/c3c/blob/v0.8.7/src/compiler/linker.c) link with the C++ libraries and the Windows SDK of Microsoft. C3 can download them by itself.
- D [brings its own libraries](https://dlang.org/blog/2018/03/03/dmd-2-079-0-released/) and uses Microsoft's when they are installed, as on this PC.
- Onyx [makes only WebAssembly](https://github.com/onyx-lang/onyx/blob/v2611-beta/README.md), so its program needs a WebAssembly runner. Onyx has one inside.

## How fast the programs run

Joy has no optimizing build yet, so this table has only C next to it: tcc, which also does not optimize, and clang with `-O2`, which does. The times include the start of the program, about 4 ms.

| Program | Joy | tcc | clang `-O2` |
|---|---:|---:|---:|
| `qoa`: packs and unpacks sound | 12.6 ms | 15.9 ms | 7.8 ms |
| `fuzzy-match`: searches 13,164 file names | 30.5 ms | 49.4 ms | 14.1 ms |
| `real`: many small texts, maps and lists | 16.9 ms | 5.6 ms | 5.8 ms |

A debug build of Joy looks for memory that is not freed, freed twice or used after it is freed. The C builds do not. That is why `real` is slow: with `--no-debug`, which leaves these checks out, it takes 5.0 ms.

## Where the others are better

- **tcc** builds twice as fast as Joy and uses less than a quarter of the memory.
- **tcc** and **Vox** make a smaller hello world. Without debug data Joy's is 11.5 KB, still larger than both.
- **C3, D, Go, Odin, BL and Zig** have an optimizing build. Joy has none, and clang's programs above show the difference.
- **Go and Zig** build programs for many more systems. Joy has [four](home.md), and macOS is still in testing.
- **Go, D and Zig** have years of releases, large libraries and many users. Joy has no release yet.

## Not in the tables

- **Jai**: its compiler is [in a closed beta](https://en.wikipedia.org/wiki/Jai_%28programming_language%29), so its numbers cannot be checked by others.
- **Capy** has [no download](https://github.com/capy-language/capy), so it was built from its source. It took 53 s and 61 GB of memory for the large program on 21 December 2026, and was not run again.

## How it was measured

- **The PC**: AMD Ryzen 7 5800X3D, 48 GB of memory, Windows 11 build 26300, with the virus scanner of Windows on.
- **The programs**: a script writes the same functions in each language. Each program must print the right result, or the measurement stops.
- **The runs**: three rounds in a different order. In each round a compiler builds a program 10 times, or 5 times if a build takes over 1 s. The numbers are the middle values of all these builds.
- **Between builds**: the output is deleted. The parts that a compiler keeps for all programs stay: the standard library of Go and the shared cache of Zig.
- **BL** needs the large program in four files, because it counts at most 65,535 lines in a file.
- **Vox** has no option for a debug build and writes no debug data. Its two optimizing steps were turned off.

| Compiler | Version | Command |
|---|---|---|
| tcc | 0.9.27 | `tcc -g big100k.c -o big100k.exe` |
| Joy | commit `00f50e1` | `joy build -o big100k.exe big100k.joy` |
| Vox | 0.2.0, from 2022 | `vox big100k.vx --no-dce --no-inline --of big100k.exe` |
| Onyx | 2611 beta | `onyx build --debug -o big100k.wasm big100k.onyx` |
| D | DMD 2.114.0 | `dmd -g big100k.d -ofbig100k.exe` |
| C3 | 0.8.7 | `c3c compile big100k.c3 -O0 -g -o big100k` |
| Go | 1.27.5 | `go build "-gcflags=all=-N -l" -o big100k.exe big100k.go` |
| Odin | dev-2026-12 | `odin build big100k.odin -file -debug -o:none -out:big100k.exe` |
| BL | 0.14.0 | `blc big100k.bl --output=big100k` |
| Zig | 0.17.1 | `zig build-exe big100k.zig -femit-bin=big100k.exe` |

The scripts are in the repository: [the comparison](../tests/bench/compare.py), [the programs](../tests/bench/gen_bench.py), [more programs](../tests/bench/gen_rivals.py) and [the run times](../tests/bench/run_speed3.joy). So is [every single measurement](../tests/bench/compare.json), with the SHA-256 of each compiler. A new release of Joy measures all of them again.

Is something wrong or unfair here? Please [open an issue](https://github.com/Areshkew/joy/issues).
