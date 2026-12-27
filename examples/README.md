# Examples

Every feature of Joy in a small program, with what goes in and what comes out. Each program is a file of the folder `examples` in the source code, so you can change it and run it on your computer: [Getting started](../docs/getting-started.md) shows how to install Joy. A line that starts with `>` is a command. On Linux and macOS a program that you built starts with `./` before its name.

On the website you can run some of them with your own input: [Reading input](input.joy), [Command line](arguments.joy), [Conditions](conditions.joy), [Labels](labels.joy), [Errors as values](errors_as_values.joy), [the calculator](enum_unions.joy), [A wrong index](checks.joy), [Count words](word_count.joy), [Random numbers](random_numbers.joy), [JSON](json.joy), [Hashes](hashes.joy), [Dates](dates.joy), [Notes](notes.joy) and the [Game of Life](game_of_life.joy).

## First steps

- [Hello, world](hello.joy): the smallest program.
- [Names and values](variables.joy): constants, variables and their types.
- [Numbers](numbers.joy): integers, floats, bits and `cast`.
- [Text](text.joy): strings, parts of them, UTF-8 and text of several lines.
- [Printing](printing.joy): `print` for every type, widths and bases.
- [Reading input](input.joy): lines from standard input.
- [Command line](arguments.joy): the words after the program's name.

## Control flow

- [Conditions](conditions.joy): `if`, `else` and `while`.
- [Loops](loops.joy): `for` over ranges and items, also backward.
- [Labels](labels.joy): leave an outer loop from an inner one.
- [Switch](switch.joy): choose by a number or an enum value, with no case forgotten.
- [Defer](defer.joy): clean up at the end of a block, whatever happens.

## Procedures

- [Results and arguments](procedures.joy): several results, default values and named arguments.
- [Any number of arguments](varargs.joy): `..s64` and `..Any`.
- [Overloading](overloading.joy): one name for several procedures.
- [Procedures as values](procedure_values.joy): `x => x * x` and callbacks.
- [Errors as values](errors_as_values.joy): how a procedure says that it failed.

## Data

- [Structs](structs.joy): values that belong together.
- [Using](using.joy): a struct inside another one, as if it was a part of it.
- [Enums and flags](enums.joy): named values, alone or several at once.
- [One of several kinds](enum_unions.joy): `enum union`, in a small calculator.
- [Unions](unions.joy): the same bytes as different types.
- [Arrays and slices](arrays.joy): fixed arrays, and parts of them.
- [Lists](lists.joy): arrays that grow.
- [Pointers](pointers.joy): addresses, `new` and `free`, in a linked list.
- [Operators](operators.joy): `+`, `==` and `[]` for your own types.
- [Loops over your own types](iterators.joy): `operator for`.
- [Places in memory](memory_layout.joy): sizes, `#align` and `---`.
- [Modules](modules): several files, private names and parameters of a module.

## One program for many types

- [Procedures for many types](generic_procedures.joy): `$T`, and limits with `where`.
- [Structs for many types](generic_structs.joy): a stack of any type and size.
- [Types at run time](type_info.joy): one procedure that writes every struct.

## At compile time

- [Run code in the compiler](compile_time.joy): `#run` makes a table before the program starts.
- [A file inside the program](embed_file): read once, when the program is compiled.
- [Code for one system](platform_code.joy): `#if`.
- [Code that writes code](generated_code.joy): `#insert`.
- [Notes](notes.joy): `@command` makes a procedure a command.

## Memory

- [Allocators](allocators.joy): choose where a part of the program gets its memory.
- [Temporary memory](temporary_memory.joy): give all of it back at once.
- [Your own context](context_members.joy): values that all procedures below can see.
- [Who called](call_places.joy): `#caller_location`, and a logger of your own.
- [One list for each member](data_layout.joy): a layout that makes loops faster.

## Mistakes that Joy finds

- [Compile errors](compile_errors.joy): the place, the reason and a code with a page.
- [A wrong index](checks.joy): the program stops, and shows how it got there.
- [Numbers that are too large](overflow.joy): integer overflow, `#wrap` and `cast_checked`.
- [Memory that is not freed](leaks.joy): a list at the end of the program.
- [Data races](data_race.joy): two threads that use the same number.

## The library

- [Files and folders](files.joy): `std/os` and `std/io`.
- [Tools for text](text_tools.joy): split, search, replace and build text.
- [Count words](word_count.joy): `std/map` and `std/sort` together.
- [Sets](sets.joy): each item once.
- [Sort and search](sorting.joy): by your own rule.
- [Random numbers](random_numbers.joy): dice, cards and keys.
- [JSON](json.joy): read it and write it.
- [Hashes](hashes.joy): checksums, SHA-256 and Base64.
- [Secrets and signatures](cryptography.joy): `std/crypto`.
- [Shared keys and passwords](shared_keys.joy): one key for two computers.
- [Compression](compression.joy): gzip.
- [Dates and clocks](dates.joy): `std/time`.
- [Other programs](processes.joy): start one and read what it writes.

## Network

- [TCP](tcp.joy): a server and a client.
- [UDP](udp.joy): single packets.
- [Web server and client](http.joy): `std/http`, also with `https`.
- [WebSockets](websockets.joy): messages in both directions.

## Several things at once

- [Threads and locks](threads.joy): share a value.
- [A queue between threads](queue.joy): sleep until there is something to do.
- [Atomics and a pool](atomics.joy): many small jobs with no lock.
- [Parallel loops](parallel_for.joy): `#parallel for` draws the Mandelbrot set.

## Speed

- [Fast builds of a program](optimize.joy): `joyc build --optimize`.
- [Vectors](vectors.joy): one instruction for several numbers.
- [Memory that does not overlap](fast_loops.joy): `#no_alias`.
- [Newer processors](processor_levels.joy): `#cpu` and `std/cpu`.
- [Assembly](assembly.joy): your own instructions for a processor.

## C and other languages

- [Call a C library](c_library.joy): `#foreign`, and C that calls Joy.
- [Read a C header](c_header): `joyc bind`.
- [Make a library](shared_library): `#export` and `joyc build --dll`.
- [Programs for other systems](other_systems): `joyc build --target`.

## Tools

- [Tests](testing.joy): `@test` and `joyc test`.
- [One layout for all](messy.txt): `joyc fmt`.
- [Projects](project): `build.joy`.
- [Rules of a project](project_rules): `check_program`.

These have pages of their own: [packages](../docs/packages.md), [editors](../editors/vscode/README.md), and the debugger in [Getting started](../docs/getting-started.md).

## A larger program

- [Game of Life](game_of_life.joy): draw your own cells.
