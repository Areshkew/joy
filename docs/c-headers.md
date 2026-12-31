# C headers

`joyc bind` reads a C header and writes a Joy file with its declarations, so a Joy program can call the C library that the header belongs to. It needs no C compiler.

## An example

This makes `sqlite3.joy`, for the library `sqlite3.dll`:

```text
> joyc bind sqlite3.h -o sqlite3/sqlite3.joy
sqlite3/sqlite3.joy: 292 procedures, 2 variables, 45 types, 485 constants
1 declarations and 1 macros are not in it; they are listed at its end
```

The folder `sqlite3` is now a module, and its names are those of C:

```text
sqlite :: #import "sqlite3";

main :: () -> s64 {
    db: *sqlite.sqlite3;
    if sqlite.sqlite3_open(":memory:", *db) != sqlite.SQLITE_OK { return 1; }
    print("SQLite %\n", sqlite.SQLITE_VERSION);
    sqlite.sqlite3_close(db);
    return 0;
}
```

## The library in the program

With `sqlite3.dll` the program needs that file next to it. A static library goes into the program itself, so there is nothing else to ship. Give its name to `--lib`:

```text
> joyc bind sqlite3.h --lib sqlite3.lib -o sqlite3/sqlite3.joy
```

`joyc build` then reads `sqlite3/sqlite3.lib` and puts the C code that the program uses into the program. It needs no other linker. A static library is a `.lib` or `.a` file; one object file of a C compiler (`.obj` or `.o`) is right too. This makes one from the C file of SQLite:

| System | Command |
|---|---|
| Windows | `cl /O2 /c sqlite3.c` makes `sqlite3.obj` |
| Linux | `gcc -O2 -c sqlite3.c` makes `sqlite3.o` |
| macOS | `cc -O2 -c sqlite3.c` makes `sqlite3.o` |

On macOS, `--lib AppKit.framework` names a framework of the system.

### WebAssembly

For the target `wasm32-wasi`, `clang` makes the static library, with the headers of wasi-libc. The archives `wasi-sysroot` and `libclang_rt` of a [wasi-sdk release](https://github.com/WebAssembly/wasi-sdk/releases) have them, and the C library:

```text
> clang --target=wasm32-wasip1 --sysroot=wasi-sysroot -O2 -DSQLITE_THREADSAFE=0 -c sqlite3.c -o sqlite3/sqlite3.o
> joyc bind sqlite3.h --lib sqlite3.o -o sqlite3/sqlite3.joy --target wasm32-wasi
```

No system has a C library for this target. So the program names the files with a `#library` each, and they go into the program too:

```text
libc :: #library "wasi-sysroot/lib/wasm32-wasip1/libc.a";
builtins :: #library "libclang_rt.builtins.a";
```

- C code with `setjmp` needs the options `-mllvm -wasm-enable-sjlj -mllvm -wasm-use-legacy-eh=false` of `clang`, and `libsetjmp.a` in the program.
- C code with `signal`, `clock`, `mmap` or `getpid` needs the option that its error message names, and the library `libwasi-emulated-<name>.a`.
- What C writes with `printf` stays in a buffer until `fflush(NULL)`.

When something is wrong with the library, `joyc` says it with an error from E1001 to E1006.

## Options

| Option | What it does |
|---|---|
| `-o <file.joy>` | The file to write. Without it, that is the header's name with `.joy`, in the current folder. A file that `joyc bind` did not make is never replaced. |
| `--lib <name>` | The name of the library, as `#library` takes it: that of a DLL, or the file of a static library. Without it, that is the name of the header. |
| `-I <folder>` | A folder with files that the header includes. It may be given more than once. |
| `-D <name>[=<value>]` | Defines a macro, as a C compiler does with this option. |
| `--target <target>` | `windows-x64`, `linux-x64`, `linux-arm64`, `macos-arm64` or `wasm32-wasi`. Without it, that is this machine. |

Some C types have another size on another system, such as `long`. So make one file for each system that you build for, and name them `<name>_windows.joy`, `<name>_linux.joy`, `<name>_macos.joy` and `<name>_wasi.joy`: a build takes only the one for its target.

A library may have several headers. Give them all, and they become one module:

```text
> joyc bind lua.h lauxlib.h lualib.h --lib lua.lib -o lua/lua.joy
```

`joyc bind` knows the types of the C library's own headers, such as `stdint.h` and `stdio.h`. When a header needs others of the system, it reads those of this machine:

| System | Where it looks |
|---|---|
| Windows | The folders of `INCLUDE`, which the command prompt of Visual Studio sets |
| Linux | `/usr/local/include` and `/usr/include` |
| macOS | The SDK of Xcode or of its command line tools |

For another target than this machine, name the folders of its headers with `-I`. The headers of the Windows SDK then also need `-D _MSC_VER=1940 -D _MSC_EXTENSIONS`.

## What C becomes

| In C | In Joy |
|---|---|
| `int`, `unsigned char`, `size_t`, `double` | `s32`, `u8`, `u64`, `f64`. For `wasm32-wasi`, `size_t` is `u32`. |
| `char *`, `void *` | `*u8` |
| A pointer to a procedure | A procedure type with `#c_abi` |
| A variable of the library | `name: T #foreign c_lib;`, the same variable |
| `struct` and `union` | The same, with every member in the same place. One with no name gets a name made from its member. |
| A struct whose members the header does not give | A struct with the member `opaque`, for use through a pointer |
| Bit fields | Integers `bits1`, `bits2` and so on, with a comment that says which bits are which. Their struct can have a smaller alignment than in C; its size and the places are the same |
| A member of a packed struct that Joy cannot put there | An array of its bytes |
| A struct with `_Alignas`, `__declspec(align(n))` or `aligned` | A struct with `#align n`, for use through a pointer |
| `enum` | A name for its integer type, and a constant for each value |
| `#define` with a constant value | A constant |
| `#define` with another name of a procedure, variable or type | The same thing under that name |
| `...` at the end of the parameters | `args: ..Any`. A number must have the size that C reads: `%d` of `printf` takes an `s32`, so write `cast(s32) n` for an `s64`. |
| A name that is a word of Joy, such as `in` | The name with `_` after it |

- A text constant is a Joy string. To give one to a C procedure, write its `data`: `SDL_SetHint(sdl.SDL_HINT_APP_NAME.data, "My game")`. A text written in the call needs no `.data`.
- `str.from_c(p)` of `std/str` gives the string at a `char *`, and `str.to_c(s)` a copy of a string with the zero byte that C needs at the end.
- The locals of one procedure may use 4,096 bytes. Make a bigger struct with `new`: `device := new(ma.ma_device);`.
- The header's own files are the header and what it includes from its folder. From other files, the output has only the types that are used.

## What is left out

The end of the file lists what is not in it, with the reason:

- procedures whose code is in the header;
- variables that each thread has for itself (`_Thread_local`), and arrays whose size the header does not give;
- macros that are not constants, such as those with parameters;
- procedures that take or give a value that Joy cannot pass as C does, such as a packed struct or a `long double` on Linux;
- what needs a type that no file declares.
