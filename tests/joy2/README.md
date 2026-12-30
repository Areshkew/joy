# Joy-2 tests

Tests for the language features that `joyc` has and Joy-1 has not.

| Folder | What | Requirement |
|---|---|---|
| `ctx/` | the context, allocators, `#c_abi` | MEM-1 |
| `type/` | types as values, polymorphs | TYPE-2, TYPE-3 |
| `reject/` | programs that must fail with an error code | TYPE-1 |
| `meta/` | `#run`, `#if`, `#insert`, type info, `Any` | META-1, META-3, META-4 |
| `sec/` | one test per denied compile-time action, and the limits | SEC-1, SEC-2 |
| `build/` | projects for `joyc build` with `build.joy`, one folder each, run by `tests/joyc/check_build.joy` | META-2 |
| `lang/` | the rest of the language | |
| `trace/` | unwind data and stack traces (milestone 2.4) | |

Format: as `tests/joy0/README.md`, with two changes.

- The second line names the clauses of `docs/language/spec.md` that the test checks: `// spec: 5.3, 5.4`. `tests/check_spec.joy` checks that every clause it names exists.
- An error test names the error code too: `// error: 12 E0501`. The first error must be on that line, with that code.

Run:

```text
build/joyc/joyc.exe run tests/joyc/run_joy2.joy [-- --joyc build/joyc/joyc.exe] [tests/joy2/<folder>]
build/joyc/joyc.exe run tests/joyc/shuffle.joy -- --joyc build/joyc/joyc.exe tests/joy2
build/joyc/joyc.exe run tests/check_spec.joy
build/joyc/joyc.exe run tests/check_mem1.joy [-- --joyc build/joyc/joyc.exe]
build/joyc/joyc.exe run tests/joyc/check_build.joy [-- --joyc build/joyc/joyc.exe]
```

`run_joy2.joy` builds each run test with `joyc build` and runs the `.exe`, and runs it again with `joyc run` (the IR interpreter). Both must give the expected exit code and output. On Windows `joyc warm` does most of the `joyc run` part: it runs up to 16 tests in one process, and a test that does not pass there is run again by `joyc run`, whose result counts. With `--seed <n>` (each night) both run all tests, `joyc warm` in a random order, and must give the same. Work files go to `tests/work/joy2/`.
