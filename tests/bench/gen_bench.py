"""Generate the compile-time benchmark programs for C, Zig, Odin, C3, Go, D and Joy-1.

Every language gets the same program: N small functions on 64-bit unsigned integers.
All arithmetic wraps modulo 2^64. Each function calls one earlier function at most once per
call, so the call depth stays small (about ln N). main calls every function and prints a
checksum. A Python model of the same program computes the expected checksum.

Output: joy-tools/bench-src/<name>/<name>.{c,zig,odin,c3,go,d,joy}, joy-tools/bench-src/<name>/expected.json,
        joy-tools/bench-src/hello/hello.*. For the default name "big" also joy-tools/bench-src/expected.json.

What the checksum check proves: the seven programs and the Python model compute the same function of the plan.
It does not prove that the plan or the model is what the prose in baseline.md says. All eight are generated
from the same plan by the same author, so a misreading of the plan that all eight share would not show.

The Joy-1 program has no standard library, so it declares WriteFile from kernel32 and
prints the checksum with its own procedure, a few lines at the top of the file.

Token count (count_tokens): one simple rule for every language. A token is a name ([A-Za-z_][A-Za-z0-9_]*),
a number ([0-9][0-9A-Za-z_]*), a string or char literal in double or single quotes, or any other single
non-space character. So "+=" is two tokens and "->" is two tokens. Whitespace and newlines are not tokens.
The generated programs have no comments.

Run:  py tests/bench/gen_bench.py [--functions N] [--name NAME]
"""

import argparse
import json
import pathlib
import random
import re
import sys

sys.setrecursionlimit(10000)

ROOT = pathlib.Path(__file__).resolve().parents[3]  # F:/01 Development
OUT = ROOT / "joy-tools" / "bench-src"
MASK = (1 << 64) - 1
STRUCTS = 4
LANGS = ["c", "zig", "odin", "c3", "go", "d", "joy"]
TOKEN = re.compile(r'[A-Za-z_][A-Za-z0-9_]*|[0-9][0-9A-Za-z_]*|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|\S')


def count_tokens(text):
    """Number of tokens by the rule in the file header."""
    return sum(1 for _ in TOKEN.finditer(text))


def file_stats(text):
    """Lines, bytes (UTF-8, LF line ends) and tokens of one source file."""
    return {"lines": text.count("\n"), "bytes": len(text.encode("utf-8")), "tokens": count_tokens(text)}


def make_plan(n, seed=12345):
    """Pick the shape and constants of every function. Same plan for every language."""
    rng = random.Random(seed)
    plan = []
    for i in range(n):
        kind = "struct" if i % 4 == 3 else "plain"
        f = {
            "kind": kind,
            "mul": rng.randrange(3, 1 << 20) | 1,
            "add": rng.randrange(1, 1 << 20),
            "mask": rng.choice([3, 7, 15]),
            "lim": rng.randrange(1, 8),
            "loop": rng.randrange(2, 7),
            "sh": rng.randrange(1, 13),
            "c1": rng.randrange(1, 1 << 16),
            "c2": rng.randrange(1, 1 << 16),
            "st": i % STRUCTS,
            # Up to two earlier functions to call. Leaves (i < 2) call nothing.
            "j1": rng.randrange(0, i) if i >= 2 else None,
            "j2": rng.randrange(0, i) if i >= 2 else None,
        }
        plan.append(f)
    return plan


# ---------- Python model (the reference result) ----------

def model_checksum(plan):
    def call(i, x):
        f = plan[i]
        if f["kind"] == "plain":
            a = (x * f["mul"] + f["add"]) & MASK
            b = a ^ (a >> f["sh"])
            if (b & f["mask"]) < f["lim"]:
                a = (a + (call(f["j1"], b) if f["j1"] is not None else f["c1"])) & MASK
            else:
                a = a ^ (call(f["j2"], a >> 3) if f["j2"] is not None else f["c2"])
            for k in range(f["loop"]):
                b = (b * 3 + k) & MASK
            return (a + b) & MASK
        sa = (x + f["c1"]) & MASK
        sb = x ^ f["c2"]
        for _ in range(f["loop"]):
            sa = (sa * f["mul"] + sb) & MASK
            sb = sb ^ (sa >> f["sh"])
        if sa > sb:
            sb = (sb + (call(f["j1"], sa) if f["j1"] is not None else f["add"])) & MASK
        return sa ^ sb

    total = 0
    for i in range(len(plan)):
        total = (total * 31 + call(i, i)) & MASK
    return total


# ---------- C (for tcc) ----------

def gen_c(plan):
    o = ["#include <stdio.h>", "", "typedef unsigned long long u64;", ""]
    for k in range(STRUCTS):
        o += [f"typedef struct Pair{k} {{", "    u64 a;", "    u64 b;", f"}} Pair{k};", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}ULL"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}ULL"
            o += [
                f"static u64 fun{i}(u64 x) {{",
                f"    u64 a = x * {f['mul']}ULL + {f['add']}ULL;",
                f"    u64 b = a ^ (a >> {f['sh']});",
                f"    if ((b & {f['mask']}ULL) < {f['lim']}ULL) {{",
                f"        a = a + {t};",
                "    } else {",
                f"        a = a ^ {e};",
                "    }",
                f"    for (u64 i = 0; i < {f['loop']}ULL; i++) {{",
                "        b = b * 3ULL + i;",
                "    }",
                "    return a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}ULL"
            o += [
                f"static u64 fun{i}(u64 x) {{",
                f"    Pair{f['st']} s;",
                f"    s.a = x + {f['c1']}ULL;",
                f"    s.b = x ^ {f['c2']}ULL;",
                f"    for (u64 i = 0; i < {f['loop']}ULL; i++) {{",
                f"        s.a = s.a * {f['mul']}ULL + s.b;",
                f"        s.b = s.b ^ (s.a >> {f['sh']});",
                "    }",
                "    if (s.a > s.b) {",
                f"        s.b = s.b + {t};",
                "    }",
                "    return s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["int main(void) {", "    u64 sum = 0;"]
    o += [f"    sum = sum * 31ULL + fun{i}({i}ULL);" for i in range(len(plan))]
    o += ['    printf("%llu\\n", sum);', "    return 0;", "}", ""]
    return o


# ---------- Zig ----------

def gen_zig(plan):
    o = ['const std = @import("std");', ""]
    for k in range(STRUCTS):
        o += [f"const Pair{k} = struct {{", "    a: u64,", "    b: u64,", "};", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fn fun{i}(x: u64) u64 {{",
                f"    var a: u64 = x *% {f['mul']} +% {f['add']};",
                f"    var b: u64 = a ^ (a >> {f['sh']});",
                f"    if ((b & {f['mask']}) < {f['lim']}) {{",
                f"        a = a +% {t};",
                "    } else {",
                f"        a = a ^ {e};",
                "    }",
                "    var i: u64 = 0;",
                f"    while (i < {f['loop']}) : (i += 1) {{",
                "        b = b *% 3 +% i;",
                "    }",
                "    return a +% b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fn fun{i}(x: u64) u64 {{",
                f"    var s = Pair{f['st']}{{ .a = x +% {f['c1']}, .b = x ^ {f['c2']} }};",
                "    var i: u64 = 0;",
                f"    while (i < {f['loop']}) : (i += 1) {{",
                f"        s.a = s.a *% {f['mul']} +% s.b;",
                f"        s.b = s.b ^ (s.a >> {f['sh']});",
                "    }",
                "    if (s.a > s.b) {",
                f"        s.b = s.b +% {t};",
                "    }",
                "    return s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["pub fn main() void {", "    var sum: u64 = 0;"]
    o += [f"    sum = sum *% 31 +% fun{i}({i});" for i in range(len(plan))]
    o += ['    std.debug.print("{d}\\n", .{sum});', "}", ""]
    return o


# ---------- Odin ----------

def gen_odin(plan):
    o = ["package main", "", 'import "core:fmt"', ""]
    for k in range(STRUCTS):
        o += [f"Pair{k} :: struct {{", "\ta: u64,", "\tb: u64,", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fun{i} :: proc(x: u64) -> u64 {{",
                f"\ta: u64 = x * {f['mul']} + {f['add']}",
                f"\tb: u64 = a ~ (a >> {f['sh']})",
                f"\tif (b & {f['mask']}) < {f['lim']} {{",
                f"\t\ta = a + {t}",
                "\t} else {",
                f"\t\ta = a ~ {e}",
                "\t}",
                f"\tfor i: u64 = 0; i < {f['loop']}; i += 1 {{",
                "\t\tb = b * 3 + i",
                "\t}",
                "\treturn a + b",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fun{i} :: proc(x: u64) -> u64 {{",
                f"\ts := Pair{f['st']}{{a = x + {f['c1']}, b = x ~ {f['c2']}}}",
                f"\tfor i: u64 = 0; i < {f['loop']}; i += 1 {{",
                f"\t\ts.a = s.a * {f['mul']} + s.b",
                f"\t\ts.b = s.b ~ (s.a >> {f['sh']})",
                "\t}",
                "\tif s.a > s.b {",
                f"\t\ts.b = s.b + {t}",
                "\t}",
                "\treturn s.a ~ s.b",
                "}",
                "",
            ]
    o += ["main :: proc() {", "\tsum: u64 = 0"]
    o += [f"\tsum = sum * 31 + fun{i}({i})" for i in range(len(plan))]
    o += ["\tfmt.println(sum)", "}", ""]
    return o


# ---------- C3 ----------

def gen_c3(plan):
    o = ["import std::io;", ""]
    for k in range(STRUCTS):
        o += [f"struct Pair{k}", "{", "\tulong a;", "\tulong b;", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fn ulong fun{i}(ulong x) {{",
                f"\tulong a = x * {f['mul']} + {f['add']};",
                f"\tulong b = a ^ (a >> {f['sh']});",
                f"\tif ((b & {f['mask']}) < {f['lim']}) {{",
                f"\t\ta = a + {t};",
                "\t} else {",
                f"\t\ta = a ^ {e};",
                "\t}",
                f"\tfor (ulong i = 0; i < {f['loop']}; i++) {{",
                "\t\tb = b * 3 + i;",
                "\t}",
                "\treturn a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fn ulong fun{i}(ulong x) {{",
                f"\tPair{f['st']} s = {{ x + {f['c1']}, x ^ {f['c2']} }};",
                f"\tfor (ulong i = 0; i < {f['loop']}; i++) {{",
                f"\t\ts.a = s.a * {f['mul']} + s.b;",
                f"\t\ts.b = s.b ^ (s.a >> {f['sh']});",
                "\t}",
                "\tif (s.a > s.b) {",
                f"\t\ts.b = s.b + {t};",
                "\t}",
                "\treturn s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["fn void main()", "{", "\tulong sum = 0;"]
    o += [f"\tsum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ["\tio::printn(sum);", "}", ""]
    return o


# ---------- Go ----------

def gen_go(plan):
    o = ["package main", "", 'import "fmt"', ""]
    for k in range(STRUCTS):
        o += [f"type Pair{k} struct {{", "\ta uint64", "\tb uint64", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"func fun{i}(x uint64) uint64 {{",
                f"\ta := x*{f['mul']} + {f['add']}",
                f"\tb := a ^ (a >> {f['sh']})",
                f"\tif (b & {f['mask']}) < {f['lim']} {{",
                f"\t\ta = a + {t}",
                "\t} else {",
                f"\t\ta = a ^ {e}",
                "\t}",
                f"\tfor i := uint64(0); i < {f['loop']}; i++ {{",
                "\t\tb = b*3 + i",
                "\t}",
                "\treturn a + b",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"func fun{i}(x uint64) uint64 {{",
                f"\ts := Pair{f['st']}{{a: x + {f['c1']}, b: x ^ {f['c2']}}}",
                f"\tfor i := uint64(0); i < {f['loop']}; i++ {{",
                f"\t\ts.a = s.a*{f['mul']} + s.b",
                f"\t\ts.b = s.b ^ (s.a >> {f['sh']})",
                "\t}",
                "\tif s.a > s.b {",
                f"\t\ts.b = s.b + {t}",
                "\t}",
                "\treturn s.a ^ s.b",
                "}",
                "",
            ]
    o += ["func main() {", "\tvar sum uint64 = 0"]
    o += [f"\tsum = sum*31 + fun{i}({i})" for i in range(len(plan))]
    o += ["\tfmt.Println(sum)", "}", ""]
    return o


# ---------- D ----------

def gen_d(plan):
    o = ["import std.stdio;", ""]
    for k in range(STRUCTS):
        o += [f"struct Pair{k}", "{", "    ulong a;", "    ulong b;", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"ulong fun{i}(ulong x) {{",
                f"    ulong a = x * {f['mul']} + {f['add']};",
                f"    ulong b = a ^ (a >> {f['sh']});",
                f"    if ((b & {f['mask']}) < {f['lim']}) {{",
                f"        a = a + {t};",
                "    } else {",
                f"        a = a ^ {e};",
                "    }",
                f"    for (ulong i = 0; i < {f['loop']}; i++) {{",
                "        b = b * 3 + i;",
                "    }",
                "    return a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"ulong fun{i}(ulong x) {{",
                f"    Pair{f['st']} s = Pair{f['st']}(x + {f['c1']}, x ^ {f['c2']});",
                f"    for (ulong i = 0; i < {f['loop']}; i++) {{",
                f"        s.a = s.a * {f['mul']} + s.b;",
                f"        s.b = s.b ^ (s.a >> {f['sh']});",
                "    }",
                "    if (s.a > s.b) {",
                f"        s.b = s.b + {t};",
                "    }",
                "    return s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["void main()", "{", "    ulong sum = 0;"]
    o += [f"    sum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ["    writeln(sum);", "}", ""]
    return o


# ---------- Joy-1 ----------

JOY_PRINT = [
    'kernel32 :: #library "kernel32.dll";',
    "GetStdHandle :: (which: s32) -> *u8 #foreign kernel32;",
    "WriteFile :: (h: *u8, bytes: *u8, n: u32, done: *u32, ov: *u8) -> s32 #foreign kernel32;",
    "",
    "print :: (s: string) {",
    "    done: u32;",
    "    WriteFile(GetStdHandle(-11), s.data, cast(u32) s.count, *done, null);",
    "}",
    "",
    "print_u64 :: (v: u64) {",
    "    digits: [24]u8;",
    "    i := 23;",
    "    digits[23] = 10;",
    "    x := v;",
    "    while true {",
    "        i -= 1;",
    '        digits[i] = cast(u8) (x % 10) + #char "0";',
    "        x /= 10;",
    "        if x == 0 { break; }",
    "    }",
    "    print(digits[i..<24]);",
    "}",
    "",
]


def gen_joy(plan):
    o = list(JOY_PRINT)
    for k in range(STRUCTS):
        o += [f"Pair{k} :: struct {{", "    a: u64;", "    b: u64;", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fun{i} :: (x: u64) -> u64 {{",
                f"    a := x * {f['mul']} + {f['add']};",
                f"    b := a ^ (a >> {f['sh']});",
                f"    if (b & {f['mask']}) < {f['lim']} {{",
                f"        a = a + {t};",
                "    } else {",
                f"        a = a ^ {e};",
                "    }",
                f"    for i in 0..<{f['loop']} {{",
                "        b = b * 3 + cast(u64) i;",
                "    }",
                "    return a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fun{i} :: (x: u64) -> u64 {{",
                f"    s := Pair{f['st']}{{x + {f['c1']}, x ^ {f['c2']}}};",
                f"    for i in 0..<{f['loop']} {{",
                f"        s.a = s.a * {f['mul']} + s.b;",
                f"        s.b = s.b ^ (s.a >> {f['sh']});",
                "    }",
                "    if s.a > s.b {",
                f"        s.b = s.b + {t};",
                "    }",
                "    return s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["main :: () -> s64 {", "    sum: u64 = 0;"]
    o += [f"    sum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ["    print_u64(sum);", "    return 0;", "}", ""]
    return o


HELLO = {
    "c": '#include <stdio.h>\nint main(void) { printf("Hello, world!\\n"); return 0; }\n',
    "zig": 'const std = @import("std");\npub fn main() void {\n    std.debug.print("Hello, world!\\n", .{});\n}\n',
    "odin": 'package main\nimport "core:fmt"\nmain :: proc() {\n\tfmt.println("Hello, world!")\n}\n',
    "c3": 'import std::io;\nfn void main()\n{\n\tio::printn("Hello, world!");\n}\n',
    "go": 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println("Hello, world!")\n}\n',
    "d": 'import std.stdio;\nvoid main()\n{\n    writeln("Hello, world!");\n}\n',
}
HELLO["joy"] = "\n".join(JOY_PRINT[:8] + ["", "main :: () -> s64 {", '    print("Hello, world!\\n");', "    return 0;", "}", ""])
GENS = {"c": gen_c, "zig": gen_zig, "odin": gen_odin, "c3": gen_c3, "go": gen_go, "d": gen_d, "joy": gen_joy}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--functions", type=int, default=6700)
    ap.add_argument("--name", default="big", help="output folder and file stem under bench-src")
    args = ap.parse_args()

    plan = make_plan(args.functions)
    (OUT / args.name).mkdir(parents=True, exist_ok=True)
    (OUT / "hello").mkdir(parents=True, exist_ok=True)

    lines, stats, hello = {}, {}, {}
    for ext in LANGS:
        text = "\n".join(GENS[ext](plan))
        (OUT / args.name / f"{args.name}.{ext}").write_text(text, encoding="utf-8", newline="\n")
        stats[ext] = file_stats(text)
        lines[ext] = stats[ext]["lines"]
        (OUT / "hello" / f"hello.{ext}").write_text(HELLO[ext], encoding="utf-8", newline="\n")
        hello[ext] = file_stats(HELLO[ext])

    checksum = model_checksum(plan)
    info = {"functions": args.functions, "checksum": str(checksum), "lines": lines, "stats": stats}
    (OUT / args.name / "expected.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    (OUT / "hello" / "expected.json").write_text(
        json.dumps({"output": "Hello, world!", "stats": hello}, indent=2), encoding="utf-8")
    if args.name == "big":
        (OUT / "expected.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
