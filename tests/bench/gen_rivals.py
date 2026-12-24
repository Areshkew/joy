"""The comparison program of gen_bench.py in five more languages: Onyx, Vox, BL, Capy and Blood.

compare.py calls write_all, which writes next to the sources of gen_bench.py:
  joy-tools/bench-src/big100k/big100k.{onyx,vx,bl,capy,blood}  and  joy-tools/bench-src/hello/hello.{onyx,vx,bl,capy,blood}
"""

from gen_bench import OUT, STRUCTS, make_plan

# ---------- Onyx ----------
# xor is ^. println of a u64 prints a signed number, so the sum goes through printf.

HELLO_ONYX = 'use core {*}\n\nmain :: () {\n\tprintln("Hello, world!");\n}\n'


def gen_onyx(plan):
    o = ["use core {*}", ""]
    for k in range(STRUCTS):
        o += [f"Pair{k} :: struct {{", "\ta: u64;", "\tb: u64;", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fun{i} :: (x: u64) -> u64 {{",
                f"\ta: u64 = x * {f['mul']} + {f['add']};",
                f"\tb: u64 = a ^ (a >> {f['sh']});",
                f"\tif (b & {f['mask']}) < {f['lim']} {{",
                f"\t\ta = a + {t};",
                "\t} else {",
                f"\t\ta = a ^ {e};",
                "\t}",
                "\ti: u64 = 0;",
                f"\twhile i < {f['loop']} {{",
                "\t\tb = b * 3 + i;",
                "\t\ti += 1;",
                "\t}",
                "\treturn a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fun{i} :: (x: u64) -> u64 {{",
                f"\ts := Pair{f['st']}.{{a = x + {f['c1']}, b = x ^ {f['c2']}}};",
                "\ti: u64 = 0;",
                f"\twhile i < {f['loop']} {{",
                f"\t\ts.a = s.a * {f['mul']} + s.b;",
                f"\t\ts.b = s.b ^ (s.a >> {f['sh']});",
                "\t\ti += 1;",
                "\t}",
                "\tif s.a > s.b {",
                f"\t\ts.b = s.b + {t};",
                "\t}",
                "\treturn s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["main :: () {", "\tsum: u64 = 0;"]
    o += [f"\tsum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ['\tprintf("{}\\n", sum);', "}", ""]
    return o


# ---------- Vox ----------
# Vox has no standard library, so the program calls WriteFile from kernel32. >> keeps the sign, >>> does not.

PRINT_VOX = [
    '@extern(module, "kernel32") void* GetStdHandle(u32 nStdHandle);',
    '@extern(module, "kernel32") u32 WriteFile(void* h, u8* buf, u32 n, u32* written, void* overlapped);',
    '@extern(module, "kernel32") noreturn ExitProcess(u32 code);',
    "",
    "void print(u8[] s) {",
    "    u32 done;",
    "    WriteFile(GetStdHandle(0xFFFFFFF5), s.ptr, cast(u32)s.length, &done, null);",
    "}",
    "",
    "void print_u64(u64 v) {",
    "    u8[24] digits;",
    "    u32 i = 23;",
    "    digits[23] = 10;",
    "    u64 x = v;",
    "    while (true) {",
    "        i -= 1;",
    "        digits[i] = cast(u8)(x % 10) + 48;",
    "        x /= 10;",
    "        if (x == 0) break;",
    "    }",
    "    u32 done;",
    "    WriteFile(GetStdHandle(0xFFFFFFF5), &digits[i], 24 - i, &done, null);",
    "}",
    "",
]

HELLO_VOX = "\n".join(
    PRINT_VOX[:9] + [
        "",
        "void main(void* hInstance, void* hPrevInstance, u8* lpCmdLine, i32 nShowCmd) {",
        '    print("Hello, world!\\n");',
        "    ExitProcess(0);",
        "}",
        "",
    ]
)


def gen_vox(plan):
    o = list(PRINT_VOX)
    for k in range(STRUCTS):
        o += [f"struct Pair{k} {{", "    u64 a;", "    u64 b;", "}", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >>> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"u64 fun{i}(u64 x) {{",
                f"    u64 a = x * {f['mul']} + {f['add']};",
                f"    u64 b = a ^ (a >>> {f['sh']});",
                f"    if ((b & {f['mask']}) < {f['lim']}) {{",
                f"        a = a + {t};",
                "    } else {",
                f"        a = a ^ {e};",
                "    }",
                f"    for (u64 i = 0; i < {f['loop']}; i += 1) {{",
                "        b = b * 3 + i;",
                "    }",
                "    return a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"u64 fun{i}(u64 x) {{",
                f"    Pair{f['st']} s = Pair{f['st']}(x + {f['c1']}, x ^ {f['c2']});",
                f"    for (u64 i = 0; i < {f['loop']}; i += 1) {{",
                f"        s.a = s.a * {f['mul']} + s.b;",
                f"        s.b = s.b ^ (s.a >>> {f['sh']});",
                "    }",
                "    if (s.a > s.b) {",
                f"        s.b = s.b + {t};",
                "    }",
                "    return s.a ^ s.b;",
                "}",
                "",
            ]
    o += ["void main(void* hInstance, void* hPrevInstance, u8* lpCmdLine, i32 nShowCmd) {", "    u64 sum = 0;"]
    o += [f"    sum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ["    print_u64(sum);", "    ExitProcess(0);", "}", ""]
    return o


# ---------- BL ----------

HELLO_BL = '#import "std/print"\n\nmain :: fn () s32 {\n    print("Hello, world!\\n");\n    return 0;\n}\n'


def gen_bl(plan):
    o = ['#import "std/print"', ""]
    for k in range(STRUCTS):
        o += [f"Pair{k} :: struct {{", "    a: u64;", "    b: u64;", "};", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fun{i} :: fn (x: u64) u64 {{",
                f"    a : u64 = x * {f['mul']} + {f['add']};",
                f"    b : u64 = a ^ (a >> {f['sh']});",
                f"    if (b & {f['mask']}) < {f['lim']} {{",
                f"        a = a + {t};",
                "    } else {",
                f"        a = a ^ {e};",
                "    }",
                f"    loop j : u64 = 0; j < {f['loop']}; j += 1 {{",
                "        b = b * 3 + j;",
                "    }",
                "    return a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fun{i} :: fn (x: u64) u64 {{",
                f"    s := Pair{f['st']}.{{ a = x + {f['c1']}, b = x ^ {f['c2']} }};",
                f"    loop j : u64 = 0; j < {f['loop']}; j += 1 {{",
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
    o += ["main :: fn () s32 {", "    sum : u64 = 0;"]
    o += [f"    sum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ['    print("%\\n", sum);', "    return 0;", "}", ""]
    return o


PART_LINES = 40000  # BL stores a line number in 16 bits, so one file must stay under 65536 lines.


def split_parts(lines):
    """Split the one-file program into a main file and part files, each far below 65536 lines.

    The main file keeps the import and main(). The structs and functions go to part files that
    the main file loads with #load. Code from loaded files shares the scope, so nothing else changes.
    """
    start = lines.index("main :: fn () s32 {")
    body, main = lines[1:start], lines[start:]  # body starts after the #import line
    parts, cur = [], []
    for line in body:
        cur.append(line)
        if line == "" and len(cur) >= PART_LINES:
            parts.append(cur)
            cur = []
    if cur:
        parts.append(cur)
    names = [f"big100k_part{k + 1}.bl" for k in range(len(parts))]
    head = [lines[0], ""] + [f'#load "{n}"' for n in names] + [""]
    return head + main, dict(zip(names, parts))


# ---------- Capy ----------

HELLO_CAPY = (
    'core :: #mod("core");\n'
    "\n"
    "main :: () {\n"
    '    core.println("Hello, world!");\n'
    "}\n"
)


def gen_capy(plan):
    # In Capy a binary "~" is xor and "core.println" prints a u64 in decimal.
    o = ['core :: #mod("core");', ""]
    for k in range(STRUCTS):
        o += [f"Pair{k} :: struct {{", "    a: u64,", "    b: u64,", "};", ""]
    for i, f in enumerate(plan):
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}"
            e = f"fun{f['j2']}(a >> 3)" if f["j2"] is not None else f"{f['c2']}"
            o += [
                f"fun{i} :: (x: u64) -> u64 {{",
                f"    a : u64 = x * {f['mul']} + {f['add']};",
                f"    b : u64 = a ~ (a >> {f['sh']});",
                f"    if (b & {f['mask']}) < {f['lim']} {{",
                f"        a = a + {t};",
                "    } else {",
                f"        a = a ~ {e};",
                "    }",
                "    i : u64 = 0;",
                f"    while i < {f['loop']} {{",
                "        b = b * 3 + i;",
                "        i += 1;",
                "    }",
                "    return a + b;",
                "}",
                "",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}"
            o += [
                f"fun{i} :: (x: u64) -> u64 {{",
                f"    s := Pair{f['st']}.{{ a = x + {f['c1']}, b = x ~ {f['c2']} }};",
                "    i : u64 = 0;",
                f"    while i < {f['loop']} {{",
                f"        s.a = s.a * {f['mul']} + s.b;",
                f"        s.b = s.b ~ (s.a >> {f['sh']});",
                "        i += 1;",
                "    }",
                "    if s.a > s.b {",
                f"        s.b = s.b + {t};",
                "    }",
                "    return s.a ~ s.b;",
                "}",
                "",
            ]
    o += ["main :: () {", "    sum : u64 = 0;"]
    o += [f"    sum = sum * 31 + fun{i}({i});" for i in range(len(plan))]
    o += ["    core.println(sum);", "}", ""]
    return o


# ---------- Blood ----------
# + and * stop the program on overflow. With @overflow(wrap) they do not, as +% and *% of Zig. It builds faster than
# with wrapping_add and wrapping_mul.

BLOOD_MAIN = """@overflow(wrap)
priv fn run() needs {{ std.sys.Stdio }} fails {{ std.sys.IoError }} {{
{body}
}}

pub fn main() -> u8 {{
    provide {{ std.sys.SystemStdio }} {{
        try {{
            run()?
            0u8
        }} catch {{
            std.sys.IoError {{ .. }} => 1u8
        }}
    }}
}}
"""

HELLO_BLOOD = "namespace hello\n\n" + BLOOD_MAIN.format(body='    std.sys.Stdio.write_out("Hello, world!\\n")?')


def gen_blood(plan):
    o = ["namespace big100k", ""]
    for k in range(STRUCTS):
        o += [f"priv struct Pair{k} {{", "    a: u64,", "    b: u64,", "}", ""]
    for i, f in enumerate(plan):
        o += ["@overflow(wrap)", f"priv fn fun{i}(x: u64) -> u64 {{"]
        if f["kind"] == "plain":
            t = f"fun{f['j1']}(b)" if f["j1"] is not None else f"{f['c1']}u64"
            e = f"fun{f['j2']}(a >> 3u64)" if f["j2"] is not None else f"{f['c2']}u64"
            o += [
                f"    let a: u64 = x * {f['mul']}u64 + {f['add']}u64",
                f"    let b: u64 = a ^ (a >> {f['sh']}u64)",
                f"    if (b & {f['mask']}u64) < {f['lim']}u64 {{",
                f"        a = a + {t}",
                "    } else {",
                f"        a = a ^ {e}",
                "    }",
                f"    for i in 0u64..{f['loop']}u64 {{",
                "        b = b * 3u64 + i",
                "    }",
                "    a + b",
            ]
        else:
            t = f"fun{f['j1']}(s.a)" if f["j1"] is not None else f"{f['add']}u64"
            o += [
                f"    let s = Pair{f['st']} {{ a: x + {f['c1']}u64, b: x ^ {f['c2']}u64 }}",
                f"    for i in 0u64..{f['loop']}u64 {{",
                f"        s.a = s.a * {f['mul']}u64 + s.b",
                f"        s.b = s.b ^ (s.a >> {f['sh']}u64)",
                "    }",
                "    if s.a > s.b {",
                f"        s.b = s.b + {t}",
                "    }",
                "    s.a ^ s.b",
            ]
        o += ["}", ""]
    body = ["    let sum: u64 = 0u64"]
    body += [f"    sum = sum * 31u64 + fun{i}({i}u64)" for i in range(len(plan))]
    body += ['    std.sys.Stdio.write_out("$sum\\n")?']
    return o + BLOOD_MAIN.format(body="\n".join(body)).split("\n")


def write_all():
    plan = make_plan(6700)
    bl_main, bl_parts = split_parts(gen_bl(plan))
    files = {"big100k/big100k.onyx": gen_onyx(plan), "big100k/big100k.vx": gen_vox(plan),
             "big100k/big100k.bl": bl_main, "big100k/big100k.capy": gen_capy(plan),
             "big100k/big100k.blood": gen_blood(plan), "hello/hello.blood": [HELLO_BLOOD],
             "hello/hello.onyx": [HELLO_ONYX], "hello/hello.vx": [HELLO_VOX],
             "hello/hello.bl": [HELLO_BL], "hello/hello.capy": [HELLO_CAPY]}
    for name, lines in bl_parts.items():
        files[f"big100k/{name}"] = lines
    for name, lines in files.items():
        (OUT / name).write_text("\n".join(lines), encoding="utf-8", newline="\n")
