# run_seed_compare_tests.py: compares the seed compiler with the interpreter.
#
# Usage:
#     py tests/run_seed_compare_tests.py [--interp "py bootstrap/joy0i/joy0i.py"]
#
# Milestone 1.3 extra cases, beyond tests/joy0/. Each case is a small
# Joy-0 program, written to tests/work/compare/. The script runs it with
# the interpreter and with the seed (tests/joy0_build_run.py: joy0, then
# fasm, then the program) and compares the exit code and standard output.
# For a compile error (exit code 1) it also compares the error line, so
# every checker message is checked word for word.

import argparse
import concurrent.futures
import os
import pathlib
import shlex
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# put(x) prints a number and a line end.
PRELUDE = """\
kernel32 :: #library "kernel32.dll";
GetStdHandle :: (which: s32) -> *u8 #foreign kernel32;
WriteFile :: (h: *u8, buf: *u8, n: u32, done: *u32, ov: *u8) -> s32 #foreign kernel32;
put :: (x: s64) {
    buf: [24]u8;
    i := 23;
    buf[i] = 10;
    n := x;
    while true {
        d := n % 10;
        if d < 0 { d = -d; }
        i = i - 1;
        buf[i] = cast(u8) (d + 48);
        n = n / 10;
        if n == 0 { break; }
    }
    if x < 0 { i = i - 1; buf[i] = 45; }
    done: u32;
    WriteFile(GetStdHandle(-11), *buf[i], cast(u32) (24 - i), *done, null);
}
"""

# Programs that run. Each is added after PRELUDE.
RUN = {
    "many_args": """
mix :: (a: s64, b: u8, c: s32, d: u32, e: bool, f: *u8, g: s64, h: u8) -> s64 {
    r := a * 10 + cast(s64) b;
    r = r * 10 + cast(s64) c;
    r = r * 10 + cast(s64) d;
    if e { r = r + 1000000; }
    r = r + cast(s64) f[1];
    r = r * 100 + g + cast(s64) h;
    return r;
}
id :: (x: s64) -> s64 { return x; }
main :: () -> s64 {
    put(mix(1, 2, -3, 4, true, "AB", id(id(5)), 255));
    put(mix(id(7), cast(u8) id(300), cast(s32) id(-1), 0xFFFFFFFF, false, "xy", -9, 0));
    return 0;
}
""",
    "recursion": """
fib :: (n: s64) -> s64 { if n < 2 { return n; } return fib(n - 1) + fib(n - 2); }
ack :: (m: s64, n: s64) -> s64 {
    if m == 0 { return n + 1; }
    if n == 0 { return ack(m - 1, 1); }
    return ack(m - 1, ack(m, n - 1));
}
main :: () -> s64 { put(fib(20)); put(ack(2, 3)); return 0; }
""",
    "minimum_div": """
main :: () -> s64 {
    a: s64 = -9223372036854775807 - 1;
    m1: s64 = -1;
    put(a / m1); put(a % m1);
    b: s32 = -2147483648;
    n1: s32 = -1;
    put(cast(s64) (b / n1)); put(cast(s64) (b % n1));
    put(-7 / 2); x: s64 = -7; put(x / 2); put(x % 2); put(7 % x);
    u: u32 = 0xFFFFFFFF; put(cast(s64) (u / 2)); put(cast(s64) (u % 7));
    v: u8 = 250; put(cast(s64) (v / 3));
    return 0;
}
""",
    "wrapping": """
main :: () -> s64 {
    a: u8 = 255; a = a + 1; put(cast(s64) a);
    b: u32 = 0; b = b - 1; put(cast(s64) b);
    c: s32 = 2147483647; c = c + 1; put(cast(s64) c);
    d: s64 = 9223372036854775807; d = d + 1; put(d);
    e: u8 = 16; e = e * e; put(cast(s64) e);
    f: s32 = 65536; f = f * f; put(cast(s64) f);
    g: u8 = 0; g = ~g; put(cast(s64) g);
    h: s32 = 5; h = -h; put(cast(s64) h);
    return 0;
}
""",
    "shifts": """
main :: () -> s64 {
    a: s32 = -8; put(cast(s64) (a >> 1));
    b: u32 = 0x80000000; put(cast(s64) (b >> 31));
    c: u8 = 1; c = c << 7; put(cast(s64) c); c = c << 1; put(cast(s64) c);
    d: s64 = -1; put(d >> 63);
    n: u8 = 3; put(1 << n); put(cast(s64) (b >> n));
    e: s32 = 1; e = e << 31; put(cast(s64) e);
    f: u32 = 0xF0F0F0F0; put(cast(s64) (f & 0xFF | 0x100 ^ 0x1));
    return 0;
}
""",
    "compares": """
main :: () -> s64 {
    u: u32 = 0xFFFFFFFF; put(cast(s64) (u > 1));
    s: s32 = -1; put(cast(s64) (s < 1));
    b: u8 = 200; put(cast(s64) (b > 100)); put(cast(s64) (b <= 199));
    x: s64 = -5; put(cast(s64) (x >= -5)); put(cast(s64) (x != -5));
    p: *u8 = null; put(cast(s64) (p == null));
    t := true; put(cast(s64) (t != false));
    return 0;
}
""",
    "structs": """
Item :: struct { tag: u8; value: s64; small: u32; next: *Item; }
Pair :: struct { a: Item; b: [3]u8; }
main :: () -> s64 {
    items: [3]Item;
    i := 0;
    while i < 3 { items[i].tag = cast(u8) (i + 65); items[i].value = i * 100; items[i].small = cast(u32) i; i = i + 1; }
    items[0].next = *items[1]; items[1].next = *items[2];
    p := *items[0];
    total := 0;
    while p != null { total = total + p.value + cast(s64) p.tag + cast(s64) p.*.small; p = p.next; }
    put(total);
    put(size_of(Item)); put(size_of(Pair)); put(size_of([3]Item));
    pair: Pair; pair.b[2] = 9; pair.a.value = 7; q := *pair;
    put(cast(s64) q.b[2] + q.a.value);
    return 0;
}
""",
    "globals": """
Point :: struct { x: s32; y: s32; }
g8: u8 = 200;
g32: s32 = -5;
gu: u32 = 0xFFFFFFF0;
gp: *u8 = "hi";
gb := true;
gn := -12345678901;
garr: [4]s32;
gpt: Point;
gnull: *Point = null;
LIMIT :: 1 << 40;
main :: () -> s64 {
    put(cast(s64) g8); put(cast(s64) g32); put(cast(s64) gu); put(cast(s64) gp[1]);
    put(cast(s64) gb); put(gn); put(LIMIT); put(size_of(Point) * 3);
    garr[3] = -2; gpt.y = 6; put(cast(s64) (garr[3] * gpt.y));
    put(cast(s64) (gnull == null)); put(#char "A" + #char "\\n");
    g8 = g8 + 100; put(cast(s64) g8);
    return 0;
}
""",
    "big_frame": """
fill :: (depth: s64) -> s64 {
    buf: [4000]u8;
    more: [12]s64;
    buf[3999] = cast(u8) depth;
    more[11] = depth;
    if depth > 0 { return fill(depth - 1) + cast(s64) buf[3999] + more[11]; }
    return ((((1 + 2) * (3 + 4)) - ((5 + 6) * (7 - 8))) + (((9 + 10) * (11 + 12)) - ((13 + 14) * (15 - 16))));
}
main :: () -> s64 { put(fill(50)); return 0; }
""",
    "short_circuit": """
count: s64;
yes :: () -> bool { count = count + 1; return true; }
no :: () -> bool { count = count + 10; return false; }
main :: () -> s64 {
    if no() && yes() { put(1); }
    if yes() || no() { put(2); }
    if no() || yes() && yes() { put(3); }
    put(count);
    a := !(no() || no());
    put(cast(s64) a); put(count);
    return 0;
}
""",
    "loops": """
main :: () -> s64 {
    i := 0; total := 0;
    while i < 10 {
        i = i + 1;
        if i % 2 == 0 { continue; }
        j := 0;
        while true { j = j + 1; if j > i { break; } total = total + j; }
        if i == 7 { break; }
    }
    put(total); put(i);
    k: u8 = 0; n := 0;
    while k < 255 { k = k + 1; n = n + 1; }
    put(n);
    return 0;
}
""",
    "casts": """
main :: () -> s64 {
    a: s64 = 0x1234567890; put(cast(s64) cast(u8) a); put(cast(s64) cast(s32) a); put(cast(s64) cast(u32) a);
    b: s32 = -2; put(cast(s64) b); put(cast(s64) cast(u32) b); put(cast(s64) cast(u8) b);
    c: u32 = 0xFFFFFFFE; put(cast(s64) cast(s32) c);
    t := true; put(cast(s64) cast(s32) t);
    x: s64 = 5; p := *x; q := cast(s64) p; r := cast(*s64) q; r.* = 42; put(x);
    bytes := cast(*u8) p; put(cast(s64) bytes[0]);
    put(cast(s64) 300);
    return 0;
}
""",
    "narrow_returns": """
low :: (x: s64) -> u8 { return cast(u8) x; }
half :: (x: s64) -> s32 { return cast(s32) x; }
flag :: (x: s64) -> bool { return x > 0; }
main :: () -> s64 {
    put(cast(s64) low(511) + 1); put(cast(s64) half(-3) * 2); put(cast(s64) flag(5));
    if flag(-1) { put(99); } else if flag(1) { put(100); } else { put(101); }
    return 0;
}
""",
    "pointers": """
bump :: (p: *s64, by: s64) { p.* = p.* + by; }
swap :: (a: *s32, b: *s32) { t := a.*; a.* = b.*; b.* = t; }
twice :: (n: s64) -> s64 { bump(*n, n); return n; }
main :: () -> s64 {
    x := 10; bump(*x, 5); put(x);
    a: s32 = 1; b: s32 = 2; swap(*a, *b); put(cast(s64) a * 10 + cast(s64) b);
    put(twice(21));
    arr: [5]s64; pa := *arr[0]; pa[4] = 77; put(arr[4]);
    idx: s32 = -1; pb := *arr[2]; pb[idx] = 5; put(arr[1]);
    u: u8 = 3; put(arr[u] + 1);
    pp := *pa; pp.*[3] = 8; put(arr[3]);
    return 0;
}
""",
    "exit_code": """
main :: () -> s64 { return 4294967295 + 7; }
""",
}

# Programs with a compile error: one case for each checker message.
ERRORS = {
    "reserved": "s64 :: 5; main :: () -> s64 { return 0; }",
    "already_declared": "x :: 1;\nx :: 2;\nmain :: () -> s64 { return 0; }",
    "no_main": "f :: () { }",
    "bad_main": "main :: (a: s64) -> s64 { return a; }",
    "main_not_proc": "main :: 5;",
    "contains_itself": "A :: struct { b: B; } B :: struct { a: A; } main :: () -> s64 { return 0; }",
    "dup_member": "A :: struct { x: s64; x: u8; } main :: () -> s64 { return 0; }",
    "unknown_type": "g: Foo; main :: () -> s64 { return 0; }",
    "not_a_type": "N :: 3; g: N; main :: () -> s64 { return 0; }",
    "array_size_zero": "g: [0]u8; main :: () -> s64 { return 0; }",
    "array_size_negative": "g: [2 - 3]u8; main :: () -> s64 { return 0; }",
    "const_cycle": "A :: B + 1; B :: A; main :: () -> s64 { return 0; }",
    "not_int_const": "g: s64; N :: g + 1; main :: () -> s64 { return 0; }",
    "not_constant": "N :: 1 < 2; main :: () -> s64 { return 0; }",
    "div_zero": "N :: 5 / (2 - 2); main :: () -> s64 { return 0; }",
    "outside_high": "N :: 18446744073709551615 + 1; main :: () -> s64 { return 0; }",
    "outside_low": "N :: -9223372036854775807 - 2; main :: () -> s64 { return 0; }",
    "outside_mul": "N :: 4294967296 * 4294967296; main :: () -> s64 { return 0; }",
    "outside_shift": "N :: 1 << 64; main :: () -> s64 { return 0; }",
    "outside_complement": "N :: ~18446744073709551615; main :: () -> s64 { return 0; }",
    "fit_s64": "g := 9223372036854775808; main :: () -> s64 { return 0; }",
    "fit_s32": "g: s32 = 2147483648; main :: () -> s64 { return 0; }",
    "fit_s32_low": "main :: () -> s64 { x: s32 = -2147483649; return 0; }",
    "fit_u8": "main :: () -> s64 { x: u8 = 0; x = x + 256; return 0; }",
    "fit_u8_neg_const": "main :: () -> s64 { x: u8 = -1 * 1; return 0; }",
    "global_struct_init": "P :: struct { x: s64; } g: P = 0; main :: () -> s64 { return 0; }",
    "global_string": "g: *s64 = \"x\"; main :: () -> s64 { return 0; }",
    "global_null": "g: s64 = null; main :: () -> s64 { return 0; }",
    "global_bool": "g: s64 = true; main :: () -> s64 { return 0; }",
    "global_int": "g: bool = 5; main :: () -> s64 { return 0; }",
    "param_type": "P :: struct { x: s64; } f :: (p: P) { } main :: () -> s64 { return 0; }",
    "return_type": "f :: () -> [2]u8 { } main :: () -> s64 { return 0; }",
    "not_library": "k :: 5; F :: () #foreign k; main :: () -> s64 { return 0; }",
    "shadow_local": "main :: () -> s64 { x := 1; { x := 2; } return 0; }",
    "frame": "main :: () -> s64 { a: [4000]u8; b: [100]u8; return 0; }",
    "break_outside": "main :: () -> s64 { break; return 0; }",
    "continue_outside": "main :: () -> s64 { continue; return 0; }",
    "local_init_struct": "P :: struct { x: s64; } main :: () -> s64 { p: P = 1; return 0; }",
    "local_copy": "main :: () -> s64 { a: [2]u8; b := a; return 0; }",
    "assign_target": "main :: () -> s64 { 1 + 2 = 3; return 0; }",
    "assign_const": "N :: 4; main :: () -> s64 { N = 3; return 0; }",
    "assign_whole": "main :: () -> s64 { a: [2]u8; b: [2]u8; a = b; return 0; }",
    "return_no_type": "f :: () { return 1; } main :: () -> s64 { return 0; }",
    "return_needs": "main :: () -> s64 { return; }",
    "no_value": "f :: () { } main :: () -> s64 { x := f(); return 0; }",
    "expected_got": "main :: () -> s64 { x: u8 = 1; y: s64 = x; return 0; }",
    "string_place": "main :: () -> s64 { x: s64 = \"a\"; return 0; }",
    "null_place": "main :: () -> s64 { x: s64 = null; return 0; }",
    "unknown_name": "main :: () -> s64 { return y; }",
    "proc_value": "f :: () { } main :: () -> s64 { x := f; return 0; }",
    "type_value": "P :: struct { x: s64; } main :: () -> s64 { x := P; return 0; }",
    "library_value": "k :: #library \"k.dll\"; main :: () -> s64 { x := k; return 0; }",
    "negate_bool": "main :: () -> s64 { b := true; c := -b; return 0; }",
    "address_of_call": "f :: () -> s64 { return 1; } main :: () -> s64 { p := *f(); return 0; }",
    "address_of_const": "N :: 1; main :: () -> s64 { p := *N; return 0; }",
    "compare_bools": "main :: () -> s64 { a := true; if a < a { } return 0; }",
    "compare_arrays": "main :: () -> s64 { a: [2]u8; if a == a { } return 0; }",
    "shift_bool": "main :: () -> s64 { a := true; b := 1 << a; return 0; }",
    "add_pointers": "main :: () -> s64 { p: *u8 = null; q := p + p; return 0; }",
    "call_not_name": "main :: () -> s64 { a: [2]u8; a[0](); return 0; }",
    "not_proc": "x: s64; main :: () -> s64 { x(); return 0; }",
    "arg_count": "f :: (a: s64, b: s64) { } main :: () -> s64 { f(1); return 0; }",
    "index_bool": "main :: () -> s64 { a: [2]u8; b := a[true]; return 0; }",
    "cannot_index": "main :: () -> s64 { a: s64 = 1; b := a[0]; return 0; }",
    "field_base": "main :: () -> s64 { a: s64 = 1; b := a.x; return 0; }",
    "no_member": "P :: struct { x: s64; } main :: () -> s64 { p: P; b := p.y; return 0; }",
    "deref": "main :: () -> s64 { a: s64 = 1; b := a.*; return 0; }",
    "cast_bad": "main :: () -> s64 { b := cast(bool) 1; return 0; }",
    "cast_ptr_u8": "main :: () -> s64 { p: *u8 = null; x := cast(u8) p; return 0; }",
    "if_not_bool": "main :: () -> s64 { if 1 { } return 0; }",
    "expr_not_call": "main :: () -> s64 { 1 + 1; return 0; }",
    "dup_param": "f :: (a: s64, a: u8) { } main :: () -> s64 { return 0; }",
    "param_shadows_global": "g: s64; f :: (g: s64) { } main :: () -> s64 { return 0; }",
    "member_reserved": "P :: struct { u8: s64; } main :: () -> s64 { return 0; }",
    "empty_struct": "P :: struct { } main :: () -> s64 { return 0; }",
    "struct_cycle_pointer_ok_then_error": "P :: struct { next: *P; v: Q; } Q :: struct { p: P; } main :: () -> s64 { return 0; }",
    "parse_top": "x 5;",
    "parse_type": "g: 5; main :: () -> s64 { return 0; }",
    "parse_expression": "main :: () -> s64 { return ); }",
    "parse_eof_block": "main :: () -> s64 { return 0;",
    "parse_member": "P :: struct { 5 }",
    "parse_param": "f :: (5) { }",
    "parse_library": "k :: #library 5;",
    "parse_foreign": "F :: () #foreign 5;",
    "parse_field": "main :: () -> s64 { a.5; }",
    "parse_char": "N :: #char \"ab\";",
    "parse_char_string": "N :: #char 5;",
    "parse_chain": "main :: () -> s64 { b := 1 < 2 == true; return 0; }",
    "parse_expected_punct": "main :: () -> s64 { return 0 }",
    "lex_error_after_parse_error": "main :: () -> s64 { return 0 }\n@",
    "parse_error_after_lex_error": "main :: () -> s64 { @ return 0 }",
    "array_count_big": "main :: () -> s64 { p: *[0x80000000]u8; return 0; }",
    "array_count_u64max": "main :: () -> s64 { p: *[0xFFFFFFFFFFFFFFFF]u8; return 0; }",
    "array_too_big": "main :: () -> s64 { p: *[0x10000000]s64; return 0; }",
    "member_too_big": "S :: struct { a: [0x7FFFFFFF]u8; b: s64; } main :: () -> s64 { return 0; }",
    "struct_too_big": "S :: struct { a: s64; b: [0x7FFFFFF7]u8; } main :: () -> s64 { return 0; }",
    "nested_too_big": "S :: struct { a: [0x40000000]u8; } T :: struct { b: [2]S; } main :: () -> s64 { return 0; }",
}


def run(command, cwd):
    result = subprocess.run(command, capture_output=True, cwd=cwd)
    return result.returncode, result.stdout, result.stderr.replace(b"\r\n", b"\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interp", default="py bootstrap/joy0i/joy0i.py")
    args = parser.parse_args()
    interp = [str(ROOT / part) if (ROOT / part).exists() else part
              for part in shlex.split(args.interp, posix=False)]
    seed = [sys.executable, str(ROOT / "tests" / "joy0_build_run.py")]

    work = ROOT / "tests" / "work" / "compare"
    work.mkdir(parents=True, exist_ok=True)
    cases = [(name, PRELUDE + text, False) for name, text in RUN.items()]
    cases += [(name, text + "\n", True) for name, text in ERRORS.items()]

    # Returns the failure text of one case, or None if it passes.
    def check(case):
        name, text, is_error = case
        folder = work / name
        folder.mkdir(exist_ok=True)
        (folder / f"{name}.joy").write_bytes(text.encode("ascii"))
        a = run(seed + [f"{name}.joy"], folder)
        b = run(interp + [f"{name}.joy"], folder)
        if is_error and b[0] != 1:
            return f"BAD CASE {name}: the interpreter gives exit code {b[0]}, not 1"
        if a[0] == b[0] and a[1] == b[1] and (a[0] != 1 or a[2] == b[2]):
            return None
        return f"FAIL {name}\n  seed:   {a!r}\n  interp: {b!r}"

    # Each case has its own folder, so cases can run at the same time.
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        failures = [f for f in pool.map(check, cases) if f is not None]
    for failure in failures:
        print(failure)
    print(f"{len(cases) - len(failures)} passed, {len(failures)} failed ({len(RUN)} programs, {len(ERRORS)} errors)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
