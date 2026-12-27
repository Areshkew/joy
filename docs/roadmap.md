# Roadmap

Joy's aim is a fast, open-source language that does what Jai does, and more. This page lists what is missing and the order of the work. It is a plan, not a promise: the order can change, and a stage has no date.

## The rule: bugs first

Each stage starts only when the bugs found in the one before it are fixed. A stage is done when:

- every test passes on every system that the compiler runs on (`tests/run_all.joy` and the workflows of `.github/`),
- no open issue makes the compiler crash, or makes a program give a wrong result,
- each new feature has its clauses in the [language rules](language/spec.md), tests for each clause, an example, and an error page for each new error.

Found a bug? Open an [issue](https://github.com/Areshkew/joy/issues) with a small program that shows it.

## Where Joy is now

Joy 0.1 has most of Jai's core language. It has modules with parameters, polymorphic procedures and structs, `using`, `defer`, and the implicit `context` with allocators. It also has `#run`, `#if`, `#insert` of text, notes, type info and `Any`, operators, `operator for`, `#asm`, C libraries with `joyc bind`, and `build.joy`.

Joy also has much that Jai does not show in public: tagged unions, overflow and leak checks, a data race finder, `#parallel for`, tests, packages, a language server, a formatter, WebAssembly, and a library for the network, HTTPS, JSON and cryptography.

## Stage 1: stability

Fix bugs before new features.

- Fix the open issues, starting with crashes of the compiler and wrong results.
- Run the tests on every system on each change, not only on Windows.
- Write `docs/architecture.md`: the steps of the compiler, from the files to the program, and which file does each step. Many comments in `src/joyc` name design pages that are not in the repository, such as `docs/plan/architecture.md`. Restore them or change those comments.

## Stage 2: small parts of the language

Each of these is small, and makes Jai code easier to bring to Joy.

- `ifx a then b else c`, an `if` as an expression.
- `xx`, a cast to the type that the place expects.
- Array literals, such as `.[1, 2, 3]`.
- `switch` on strings and on any type with `==`, and `#through` to go on with the next case.
- `remove` of the current item in a `for` loop.
- Default values for the parameters of polymorphic procedures (now E0913).
- More than 4,096 bytes of locals in one procedure (now E0421).
- Distinct types: a new name for a type that does not mix with the old one.
- `#as` on a struct member, `using` with only some names, and anonymous unions in a struct.
- `#deprecated`, `#bytes`, `#this` and `#symmetric`.

## Stage 3: metaprogramming

This is the largest gap to Jai, and the most important one.

- Macros: a procedure whose body goes in place of the call and can use the names of the caller, as Jai's `#expand`.
- Code as data: a `Code` type, `#code`, and `#insert` of code, not only of text.
- A build program that gets a message for each declaration and each checked procedure, and can add code while the program compiles (Jai's compiler message loop and workspaces).
- `#bake_arguments`: a new procedure with some arguments fixed at compile time.
- A `where` condition that can change the types of a call, as Jai's `#modify`.

Compile-time code stays in its sandbox (spec 22.8 to 22.13). A build program may get more rights, but only when the person who builds asks for them.

## Stage 4: windows, graphics and sound

What games and tools need.

- A module that opens a window and reads the keyboard and the mouse, on Windows, Linux and macOS.
- 2D drawing and text, then a simple user interface.
- Bindings for OpenGL and Vulkan, and Direct3D on Windows. Calls of Objective-C on macOS, for Metal.
- Sound: play and mix audio.
- Math for games: vectors of 2, 3 and 4 numbers, matrices and quaternions.

## Stage 5: more systems and faster programs

- Windows on arm64 and macOS on x64.
- More steps for `--optimize`, so that programs come closer to C.
- A profiler, and allocators for pools and blocks.
