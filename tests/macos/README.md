# Loader for macOS arm64 programs on Linux

The suites of `run_all` with "macos" in the name use it on Windows: it runs a macOS arm64 program in WSL under `qemu-aarch64`, without a Mac. It checks the file as macOS does, does the work of dyld, and gives the program its own version of libSystem. It does not replace a run on a Mac: the macOS job of `.github/workflows/tests.yml` does that.

It needs `qemu-user` and `gcc-aarch64-linux-gnu` in WSL.

## Use

In WSL:

    bash tests/macos/run.sh <mach-o> [args...]

The first run, and one after a change of `loader.c` or `apple.h`, builds the loader in `tests/work/macos/`. The exit code is that of the program. When it dies by a signal the loader dies by the same signal (the shell shows 128 + Linux's number: SIGSEGV 139, SIGBUS 135, SIGTRAP 133, SIGABRT 134). Exit code 125 with a line `macloader: ...` means that the loader did not start the program.

| Variable | Effect |
|---|---|
| `MACLOADER_TRACE=1` | each libSystem call, each signal, and the place of death, on standard error |
| `MACLOADER_MAP=1` | the base, slide and end of each image, on standard error |
| `MACLOADER_GDB=<port>` | qemu waits for gdb on this port |

## Files

- `loader.c`: the loader. To add a libSystem function, write `sh_<name>` and add `SH(name, "...")` to the table `shims[]`. For a function with `...` add a `VARIADIC` stub: Apple puts these arguments on the stack, 8 bytes each.
- `apple.h`: Apple's constants and structs. They were compared with Apple's headers.
- `run.sh`: builds and starts the loader.
- `libSystem.tbd` and `include/`: what the C files of `tests/abi` need to be compiled and linked on Windows with LLVM's clang and lld (`c_compiler` in `tests/kit/kit.joy`).

## gdb

The main program is always at 0x104b1c000: address in memory = address in the file (`llvm-nm`, `llvm-objdump`) + 0x4b1c000. gdb-multiarch cannot read Mach-O, so make a symbol file from `llvm-nm`:

    "/mnt/c/Program Files/LLVM/bin/llvm-nm.exe" prog | tr -d '\r' | awk 'BEGIN { print ".text\nstart: .space 0x1000000" }
      $2 ~ /^[tT]$/ { printf ".type \"%s\", %%function\n.globl \"%s\"\n.set \"%s\", start + (0x%s - 0x100000000)\n", $3, $3, $3, $1 }' |
      aarch64-linux-gnu-as - -o prog.sym
    MACLOADER_GDB=1234 run.sh ./prog &
    gdb-multiarch tests/work/macos/loader -ex 'target remote :1234' -ex 'add-symbol-file prog.sym 0x104b1c000' \
      -ex 'handle SIGSEGV SIGBUS nostop noprint pass' -ex 'break _main' -ex continue

Do not use `pass` for SIGTRAP: the program then gets a signal for each breakpoint. gdb shows Linux's signal numbers.

## What the loader refuses

The rules are from Apple's sources (xnu `mach_loader.c`, dyld `UnsafeHeader.cpp`, `Image.cpp`, `Policy.cpp`), for a program of a new SDK. Some of them are enforced by macOS only for programs with a new SDK version in LC_BUILD_VERSION; the loader always applies them.

- Not arm64, no MH_PIE, no LC_UUID, LC_BUILD_VERSION, LC_MAIN, LC_LOAD_DYLINKER or LC_DYLD_INFO_ONLY; duplicate commands.
- No 4 GB `__PAGEZERO`; segments out of order, overlapping, not aligned to 16 KB; `__TEXT` not r-x; `__DATA` not rw-; `__DATA_CONST` without SG_READ_ONLY; `__LINKEDIT` not last or not r--; its parts out of order or not aligned.
- No signature, or a wrong page hash (macOS kills such a program with SIGKILL).
- An import that is not in `shims[]` or in the named library. It may exist on a real Mac: then add a shim.

## What differs from a real Mac

- Only what is in `shims[]` exists of libSystem, and it is the only system library. No chained fixups, thread-local variables, `FILE` functions, Objective-C, or raw `svc #0x80`. A signature is only checked by its page hashes.
- `@rpath` needs an LC_RPATH, as with dyld (link with `-rpath @loader_path`). `/usr/lib/libSystem.B.dylib` is not a file.
- The slide is fixed. Memory of `mmap` and `malloc` is at other addresses, but never below 4 GB.
- Linux protects memory in 4 KB pages. The shims round to 16 KB, so a program sees 16 KB pages.
- The processor is not an M1 (`neoverse-v1` without SVE): instruction timing, memory order between threads and missing `sys_icache_invalidate` calls are not tested. qemu sees changed code by itself; a Mac does not.
- A bad access inside a libSystem call (for example `memcpy` with a wrong pointer) has a pc in the loader. The trace names the call.
- A bad access while its signal is blocked or ignored: the loader ends the program. A Mac repeats the fault for ever.
- `MAP_JIT` memory is writable and executable at the same time; there is no `pthread_jit_write_protect_np`.
- Order of `readdir`, names and case of files, permissions, `stat` device numbers and birth time are those of Linux. The last digit of `sin`, `cos`, `pow` can differ. Limits (`getrlimit`) are Linux's, but the stack limit is Apple's 8176 KB.
- A shell script or a Linux program cannot start a Mach-O file by itself, only through `run.sh`. `fork`, `exec*` and `posix_spawn` in the program can.
- qemu writes a line `qemu: uncaught target signal ...` when a program dies by a signal. No core file is made.
