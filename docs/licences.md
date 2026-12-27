# Third-party licences

This file lists every file in the repository that was copied from another project, and every tool from another project that the build needs. Joy itself is under the MIT licence (`../LICENSE`, LIC-1). Each licence below allows the copy, and none of them puts a condition on Joy's own code.

`tests/docs/check_docs.joy` checks this list in `run_all`. Each path of the table must exist, each licence must be one of those in "Licences that fit MIT", each folder of `tests/ports/` must have a row, and so must each suite in `tests/std/assets/`.

## Copied or used

| Path | Source | Licence | Copyright | What is copied |
|---|---|---|---|---|
| `tests/ports/rematch` | Lunatoid/Rematch at `2e8bb2a` | MIT | Copyright (c) 2025 Tom Mol | The 8 test files `tests/*.json`, unchanged. The program is written from the README and the tests, not from the code. |
| `tests/ports/markut` | tsoding/markut at `6a3e725` | MIT | Copyright 2021 Alexey Kutepov | `chat-test.ytt` and `twitch-2846972015.csv` from its `tests/` folder, unchanged, and the texts of its messages, because the tests compare the output. The program is written from the behavior, not from the code. |
| `tests/ports/fuzzy-match` | isomorphic-tech/fuzzy-match-jai, branch `prod` | MIT | Copyright (c) 2026 Overlord Systems | The data file `ue4_filenames.txt` and the test values. |
| `tests/ports/fuzzy-match` | philj56/fuzzy-match at `247fdd0` | MIT | Copyright (C) 2022 Philip Jones | Nothing. The program is written from the behavior of the C program; `ref/driver.c` links the original from a folder outside the repository, and `expected.txt` is its output. |
| `tests/ports/qoa` | phoboslab/qoa at `e01e065` | MIT | Copyright (c) 2023 Dominic Szablewski | Nothing. The program is written from the format and the behavior of `qoa.h`; `ref/driver.c` includes the original from a folder outside the repository, and the bytes in the tests are its output. |
| `tests/ports/exercism` | exercism/jai at `a5ceb4587d` | MIT | Copyright (c) 2021 Exercism | The test values of each exercise. The programs are written from the instructions, not from the Jai code. |
| `tests/ports/aoc2023` | Advent of Code 2023, puzzles by Eric Wastl | none needed | not copied | Nothing. The behavior is written in the project's own words, and the inputs and examples are the project's own (`gen.py`, and the examples written in 2.11.4). |
| `tests/std/assets/JSONTestSuite` | nst/JSONTestSuite at `1ef36fa` | MIT | Copyright (c) 2016 Nicolas Seriot | `LICENSE` and the 318 files of `test_parsing/`, unchanged, for the tests of `std/json` (STD-1). |
| `tests/std/assets/UTF-8-test.txt` | Markus Kuhn, "UTF-8 decoder capability and stress test", 2015-08-28, https://www.cl.cam.ac.uk/~mgk25/ucs/examples/UTF-8-test.txt | CC BY 4.0 | Markus Kuhn | The whole file, unchanged, for the tests of `std/str` (STD-1). |
| `tests/std/assets/web-platform-tests` | web-platform-tests/wpt at `db49fbe` | BSD-3-Clause | Copyright © web-platform-tests contributors | `LICENSE.md` and `url/resources/urltestdata.json`, unchanged, for the tests of `std/http`. |
| `tests/std/assets/wycheproof` | C2SP/wycheproof at `cb2308f` | Apache-2.0 | Copyright 2016-2026 The Wycheproof Authors | `LICENSE` and 7 files of `testvectors_v1/`, unchanged, for the tests of `std/crypto`. |
| `lib/runtime/c_macos.txt` | ziglang/zig 0.17.1, `lib/libc/darwin/libSystem.tbd` | MIT | Copyright (c) Zig contributors | The names of the procedures of macOS, and nothing else. The lists for Windows and Linux were read from the libraries of the systems. |
| (not in the repository) | fasm 1.73.35, `fasmw17335.zip` from https://flatassembler.net (`../bootstrap/fasm.sha256`) | fasm licence | Copyright (c) 1999-2026, Tomasz Grysztar | Nothing. The bootstrap downloads it and runs it to build the seed (TOOL-1); Joy does not ship it. |

## Licences that fit MIT

| Licence | Why it fits |
|---|---|
| MIT | The same licence as Joy. A copy keeps the copyright line, which is in the table above. |
| CC BY 4.0 | Copying is free if the author, the source and the licence are named, as the row above does. It covers a test file only, not Joy's code. |
| BSD-3-Clause | Use and copies are free if the copyright line and the text of the licence stay. The text is in the folder of the copy, in `LICENSE.md`. |
| Apache-2.0 | Use and copies are free if the text of the licence stays and changed files say so. The text is in the folder of the copy, in `LICENSE`, and no file is changed. It covers test files only. |
| fasm licence | A BSD-style licence: use and redistribution are free if the copyright notice stays. Joy only runs the assembler and does not ship it or its code. |
| none needed | Nothing was copied, so no licence applies. |

## The MIT licence text

Each MIT row above is under this text, with the copyright line of its row:

```text
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
