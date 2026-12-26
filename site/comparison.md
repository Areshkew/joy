# Comparison

Joy next to C with tcc and nine other languages. All of them build the same two programs on the same PC, on 24 December 2026. The rows are in order of the build time of the large program. A second test, with Go, Rust and Blood, builds a million lines. Two more compare how fast programs run and how many requests a web server answers.

## Build a large program

The program has 6,700 small functions, about 100,000 lines. Each compiler makes a debug build of it.

| Compiler | Build time | Memory |
|---|---:|---:|
| [tcc](https://bellard.org/tcc/) (C) | 0.073 s | 14 MB |
| **Joy** | **0.076 s** | **62 MB** |
| [Vox](https://github.com/MrSmith33/vox) | 0.163 s | 109 MB |
| [Onyx](https://onyxlang.io) | 0.249 s | 254 MB |
| [D](https://dlang.org) | 0.818 s | 581 MB |
| [C3](https://c3-lang.org) | 0.886 s | 324 MB |
| [Go](https://go.dev) | 1.694 s | 398 MB |
| [Odin](https://odin-lang.org) | 2.011 s | 1,359 MB |
| [BL](https://github.com/biscuitlang/bl) | 3.150 s | 897 MB |
| [Blood](https://blood-lang.org) | 4.715 s | 1,237 MB |
| [Zig](https://ziglang.org) | 5.370 s | 1,423 MB |

Memory is the most that all processes of the build had reserved at one time.

Joy uses all 16 threads of the processor for this build, and tcc uses one. With `--threads 1` Joy needs 0.165 s and 45 MB.

A debug build of Joy also stops when a whole number gets too large for its type, and that code has to be made. tcc and Vox do not check this. Blood and Zig do, but the program turns it off for them, because its sums get too large on purpose.

## Build a million lines

This project has 50 packages in a chain, 4,500 files and 1.04 million lines. It is the one for which [Blood](https://blood-lang.org) publishes [its own numbers](https://github.com/anomalyco/blood-benchmarks/blob/0e90979cd3e180ba52350dc0aea21c9154237f90/benches/compile-scale/BUILD.md), with a Joy version added. Each compiler makes a debug build on Linux, on 24 December 2026.

| Compiler | From zero | After a change in the last package | After a change in the middle package | Memory |
|---|---:|---:|---:|---:|
| **Joy** | **0.51 s** | **0.53 s** | **0.52 s** | **624 MB** |
| Go | 12.26 s | 0.85 s | 1.06 s | 321 MB |
| Blood | 18.06 s | 5.39 s | 5.46 s | 3,075 MB |
| Rust | 30.78 s | 0.46 s | 3.95 s | 426 MB |

Each change is one number in one line. All four use the 16 threads of the processor. Joy keeps nothing between builds, so it always builds everything. The others keep the parts that did not change.

A compiler can also only look for errors. Go has no command for this.

| Compiler | Check after a change in the last package | Check after a change in the middle package |
|---|---:|---:|
| Blood | 0.08 s | 0.07 s |
| **Joy** | **0.22 s** | **0.23 s** |
| Rust | 0.30 s | 3.98 s |

Most projects are smaller. The same test with 35,600 lines takes Joy 0.04 s from zero. After a change of one line Rust needs 0.12 s to 0.26 s, Go 0.15 s to 0.19 s, and Blood 0.35 s to 0.36 s.

## Hello world and the install

| Compiler | Build time | Size of the program | Size of the compiler | What else it needs |
|---|---:|---:|---:|---|
| tcc (C) | 0.009 s | 3.5 KB | 1.6 MB | nothing |
| Vox | 0.011 s | 2.5 KB | 2.8 MB | nothing |
| **Joy** | **0.010 s** | **20 KB** | **2.2 MB** | nothing |
| Onyx | 0.091 s | 82 KB | 29 MB | nothing |
| D | 0.282 s | 1,707 KB | 314 MB | nothing |
| C3 | 0.378 s | 258 KB | 81 MB | Microsoft's SDK |
| Go | 0.424 s | 2,388 KB | 236 MB | nothing |
| Odin | 0.238 s | 555 KB | 482 MB | Microsoft's SDK |
| BL | 0.163 s | 53 KB | 254 MB | Microsoft's SDK |
| Blood | 0.599 s | 275 KB | 208 MB | LLVM and Microsoft's SDK |
| Zig | 1.998 s | 1,918 KB | 361 MB | nothing |

- The size of the compiler is the unpacked download, with its library. The parts from Microsoft and LLVM are not counted.
- [Odin](https://github.com/odin-lang/Odin/blob/75bf49a8166bc194b5dece13fc43caf12ee111d7/src/linker.cpp), [BL](https://github.com/biscuitlang/bl/blob/0.14.0/src/setup.c) and [C3](https://github.com/c3lang/c3c/blob/v0.8.7/src/compiler/linker.c) link with the C++ libraries and the Windows SDK of Microsoft. C3 can download them by itself.
- Blood [needs clang, lld-link and Microsoft's libraries](https://github.com/anomalyco/blood/blob/0d07ddcf89721ce27cff19f8a346029fc0f28937/docs/windows-bootstrap.md). It calls its version for Windows experimental.
- D [brings its own libraries](https://dlang.org/blog/2018/03/03/dmd-2-079-0-released/) and uses Microsoft's when they are installed, as on this PC.
- Onyx [makes only WebAssembly](https://github.com/onyx-lang/onyx/blob/v2611-beta/README.md), so its program needs a WebAssembly runner. Onyx has one inside.

## How fast the programs run

Ten small programs with the same algorithm in each language, on Linux on 25 December 2026. All five make an optimized program, Joy with `joy build --optimize`.

| Program | Joy | C | Rust | Go | Blood |
|---|---:|---:|---:|---:|---:|
| `nbody`: moves planets | **164 ms** | 153 ms | 125 ms | 186 ms | 153 ms |
| `spectral`: multiplies vectors by a large matrix | **94 ms** | 93 ms | 93 ms | 94 ms | 102 ms |
| `mandelbrot`: draws a fractal | **47 ms** | 49 ms | 46 ms | 48 ms | 47 ms |
| `matrix`: multiplies two matrices | **326 ms** | 120 ms | 112 ms | 382 ms | 114 ms |
| `fannkuch`: turns parts of a small array around | **139 ms** | 149 ms | 104 ms | 149 ms | 101 ms |
| `sort`: sorts 3 million numbers | **188 ms** | 167 ms | 173 ms | 179 ms | 174 ms |
| `map`: fills and reads a hash map | **148 ms** | 127 ms | 140 ms | 168 ms | 159 ms |
| `sha256`: computes a checksum | **484 ms** | 412 ms | 394 ms | 472 ms | 419 ms |
| `words`: counts the words of a text | **311 ms** | 261 ms | 261 ms | 292 ms | 291 ms |
| `trees`: makes and frees many small blocks of memory | **284 ms** | 211 ms | 215 ms | 263 ms | 201 ms |
| All ten, C = 1 | **1.21** | 1.00 | 0.94 | 1.24 | 0.99 |

The three programs below show Joy next to C on Windows, on the same day. Joy's debug build and tcc do not optimize. `joy build --optimize` and clang with `-O2` do. The times include the start of the program, about 4 ms.

| Program | Joy, debug | tcc | Joy `--optimize` | clang `-O2` |
|---|---:|---:|---:|---:|
| `qoa`: packs and unpacks sound | 13.0 ms | 15.1 ms | 8.0 ms | 7.4 ms |
| `fuzzy-match`: searches 13,164 file names | 28.5 ms | 46.5 ms | 22.3 ms | 13.5 ms |
| `real`: many small texts, maps and lists | 16.1 ms | 5.3 ms | 4.8 ms | 5.6 ms |

A debug build of Joy looks for memory that is not freed, freed twice or used after it is freed. The C builds do not. That is why `real` is slow in a debug build.

## A web server

Each server answers a text of 13 bytes, or two parts of the address as JSON. The numbers are the requests that it answers in one second, on Linux on 24 December 2026.

| Server | Text, 64 connections | JSON, 64 connections | Text, 512 connections | 99 of 100 answers within, 512 connections | Memory |
|---|---:|---:|---:|---:|---:|
| Blood, `http` | 600,243 | 624,690 | 660,219 | 2.2 ms | 4 MB |
| **Joy**, `std/http` | **390,542** | **311,715** | **386,466** | **30.1 ms** | **9 MB** |
| Rust, hyper | 311,526 | 306,879 | 563,912 | 2.2 ms | 10 MB |
| Go, `net/http` | 174,779 | 156,090 | 183,390 | 20.0 ms | 30 MB |

The server of Joy has a thread for each connection. The others share a few threads between all connections.

## Where the others are better

- **tcc** builds the large program a little faster than Joy with one thread, and uses a quarter of the memory. With one thread Joy needs more than twice its time.
- **Rust** builds a million lines faster than Joy after a change in the last package, and **Blood** checks them faster. **Go** and **Rust** use less memory for them.
- **tcc** and **Vox** make a smaller hello world. Without debug data Joy's is 13.5 KB, still larger than both.
- **C, Rust and Blood** make faster programs. Over the ten programs above Joy needs 1.21 times the time of C, and for `matrix` 2.7 times. For `matrix` they use the vector instructions of the processor, and Joy does not yet. C3, D, Odin, BL and Zig have an optimizing build too, which is not measured here.
- **Blood** has the fastest web server of the four. With 512 connections **Rust** is faster than Joy too, and the slowest answers of Joy take longest of all.
- **Go and Zig** build programs for many more systems. Joy has [four](home.md).
- **Go, D and Zig** have years of releases, large libraries and many users. Joy has no release yet.

## Not in the tables

- **Jai**: its compiler is [in a closed beta](https://en.wikipedia.org/wiki/Jai_%28programming_language%29), so its numbers cannot be checked by others.
- **Capy** has [no download](https://github.com/capy-language/capy), so it was built from its source. It took 53 s and 61 GB of memory for the large program on 21 December 2026, and was not run again.

## How it was measured

- **The PC**: AMD Ryzen 7 5800X3D, 48 GB of memory, Windows 11 build 26300, with the virus scanner of Windows on.
- **The programs**: a script writes the same functions in each language. Each program must print the right result, or the measurement stops.
- **Joy's overflow check**: the sums of the large program get too large on purpose, and a debug build of Joy stops there. So the build that is timed has the check, and a second one with `--no-check overflow` prints the result. The run times of `real` are without the check for the same reason.
- **The runs**: three rounds in a different order. In each round a compiler builds a program 10 times, or 5 times if a build takes over 1 s. The numbers are the middle values of all these builds. Joy, tcc and Vox ran again later that day, without the others, for a newer version of Joy.
- **Between builds**: the output is deleted. The parts that a compiler keeps for all programs stay: the standard library of Go and of Blood, and the shared cache of Zig.
- **BL** needs the large program in four files, because it counts at most 65,535 lines in a file.
- **Blood** has two ways to turn its overflow check off. The program uses the one that builds faster, `@overflow(wrap)`.
- **Vox** has no option for a debug build and writes no debug data. Its two optimizing steps were turned off.

| Compiler | Version | Command |
|---|---|---|
| tcc | 0.9.27 | `tcc -g big100k.c -o big100k.exe` |
| Joy | commit `c980d35` | `joy build -o big100k.exe big100k.joy` |
| Vox | 0.2.0, from 2022 | `vox big100k.vx --no-dce --no-inline --of big100k.exe` |
| Onyx | 2611 beta | `onyx build --debug -o big100k.wasm big100k.onyx` |
| D | DMD 2.114.0 | `dmd -g big100k.d -ofbig100k.exe` |
| C3 | 0.8.7 | `c3c compile big100k.c3 -O0 -g -o big100k` |
| Go | 1.27.5 | `go build "-gcflags=all=-N -l" -o big100k.exe big100k.go` |
| Odin | dev-2026-12 | `odin build big100k.odin -file -debug -o:none -out:big100k.exe` |
| BL | 0.14.0 | `blc big100k.bl --output=big100k` |
| Blood | 0.0.22, with clang 23.1.7 | `blood build --dev big100k.main -o big100k.exe` |
| Zig | 0.17.1 | `zig build-exe big100k.zig -femit-bin=big100k.exe` |

The test with a million lines ran on the same PC, with Linux in WSL 2:

- **The programs**: [a script of Blood](https://github.com/anomalyco/blood-benchmarks/blob/0e90979cd3e180ba52350dc0aea21c9154237f90/benches/compile-scale/gen_matrix.py) writes them for Blood, Go and Rust, and ours writes the same for Joy. The four must print the same number after every build.
- **The runs**: three sessions in a different order. The numbers are the middle values of 3 to 9 builds. Joy's sessions were run again later that day, by themselves, for a newer version of Joy.
- **From zero** means that nothing of the program is kept. The standard library of each language is already built.
- **Memory** is the most that one process of the build from zero used. Go and Rust start several at a time, so they need more than the table shows.
- **Debug data**: the programs of Go, Joy and Rust have it, and that of Blood has none.

| Compiler | Version | Command |
|---|---|---|
| Joy | commit `c980d35` | `joy build -o app app.joy` |
| Go | 1.27.5 | `go build "-gcflags=all=-N -l" -o app ./cmd/app` |
| Blood | 0.0.22, with clang 23.1.8 | `blood build --dev app.main -o app.out` |
| Rust | 1.100.1 | `cargo build --bin app` |

The ten programs and the web servers ran on the same Linux, with the same versions of Go, Blood and Rust, clang 23.1.8 for C, and Joy at commit `d1d012f` for the programs and `5897227` for the web server:

- **The processor level**: everything is made for each x86-64 processor, so with nothing newer than SSE2. The library that Blood adds to a program is made for newer ones (x86-64-v3), and there is no other.
- **The commands**: `joy build --optimize`, `clang -O2`, `rustc -C opt-level=3`, `go build` and `blood build --release`. The web server of Joy is made with `--no-debug`, and that of Blood also has `--lto=thin`.
- **The checks**: Joy, Rust, Go and Blood stop at an index out of range, and C does not. Blood also checks for overflow in this build.
- **The ten programs**: 11 rounds in a different order. The numbers are the middle values, with the start of the program in them. The programs of one row must print the same.
- **The web servers**: 7 rounds in a different order, each with 2 seconds for each column. The client is [wrk](https://github.com/wg/wrk) 4.1.0, which keeps its connections open. The server has 4 cores of the processor, and wrk the other 4.
- **The server of Blood** is [the one that Blood made](https://github.com/anomalyco/blood-benchmarks/tree/0e90979cd3e180ba52350dc0aea21c9154237f90/benches/http) for its own numbers.

The scripts are in the repository: [the comparison](../tests/bench/compare.py), [the programs](../tests/bench/gen_bench.py), [more programs](../tests/bench/gen_rivals.py), [the million lines](../tests/bench/compare_large.py), [the ten programs](../tests/bench/compare_run.py), [the web servers](../tests/bench/compare_http.py) and [the three programs](../tests/bench/run_speed3.joy). So is every single measurement of [the first test](../tests/bench/compare.json), with the SHA-256 of each compiler, of [the million lines](../tests/bench/compare_large.json), of [the ten programs](../tests/bench/compare_run.json) and of [the web servers](../tests/bench/compare_http.json). A new release of Joy measures all of them again.

Is something wrong or unfair here? Please [open an issue](https://github.com/Areshkew/joy/issues).
