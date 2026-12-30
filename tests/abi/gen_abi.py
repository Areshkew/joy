"""Generates the ABI-1 call tests (milestone 2.4.7, docs/plan/joyc-abi-debug.md).

For each case n there is a signature: parameters of integer, bool, float,
pointer, struct and struct-pointer types, and a return type (or none). One
case in five has vectors of 16 bytes too, alone and in structs. The
generator writes

  abi.h      the structs, the procedure types and the C prototypes
  abi_c.c    a C DLL (abi_c.dll): c_f<n>, which checks every value it gets
             and returns a known value; c_call<n>(f), which calls f with
             known values and checks the result; c_v<n>, C varargs
             procedures that read every value with va_arg; c_check and
             c_report, the C side's count of checks
  abi.joy    the Joy side: j_f<n> #export and j_call<n>(f) #export, the
             same as the C ones; main, which calls c_f<n>, c_call<n>(j_f<n>),
             j_call<n>(c_f<n>) and each c_v<n>; j_report
  abi_run.joy  the same without the cases with vectors, for joyc run, which
             passes no vector to C
  driver.c   a C program that calls j_f<n>, j_call<n>(c_f<n>) and
             c_call<n>(j_f<n>), then both reports
  abi_joy.def  the exports of the Joy .dll, for its import library

Every value is checked where it arrives: a parameter by the callee, a
result by the caller. Each check counts; expected_counts gives the counts
each run must report.

Usage: py tests/abi/gen_abi.py [--count 1000] [--varargs 250] [--seed 1] OUT_DIR
"""

import argparse
import pathlib
import random

# name in Joy, name in C, size, kind
PRIMS = [
    ("s8", "int8_t", 1, "int"), ("s16", "int16_t", 2, "int"), ("s32", "int32_t", 4, "int"),
    ("s64", "int64_t", 8, "int"), ("u8", "uint8_t", 1, "uint"), ("u16", "uint16_t", 2, "uint"),
    ("u32", "uint32_t", 4, "uint"), ("u64", "uint64_t", 8, "uint"), ("bool", "bool", 1, "bool"),
    ("f32", "float", 4, "float"), ("f64", "double", 8, "float"), ("*u8", "uint8_t *", 8, "ptr"),
]


class Prim:
    def __init__(self, joy, c, size, kind):
        self.joy, self.c, self.size, self.align, self.kind = joy, c, size, size, kind


class Vec:
    """A vector of 16 bytes. In C, <name>_of makes one and <name>_at reads an element."""
    size = align = 16
    kind = "vec"

    def __init__(self, name, elem, msvc):
        self.joy = self.c = self.name = name
        self.elem, self.n, self.msvc = elem, 16 // elem.size, msvc


class Struct:
    def __init__(self, name, fields):
        self.name, self.fields = name, fields
        self.joy = self.c = name
        self.kind = "struct"
        off = 0
        self.align = max(f.align for f in fields)
        for f in fields:
            off = (off + f.align - 1) // f.align * f.align + f.size
        self.size = (off + self.align - 1) // self.align * self.align


class Ptr:
    """A pointer to a struct: the value is the struct, passed by address."""
    def __init__(self, s):
        self.s = s
        self.joy = "*" + s.joy
        self.c = s.c + " *"
        self.kind = "sptr"


PRIM_TYPES = [Prim(*p) for p in PRIMS]
BY_NAME = {t.joy: t for t in PRIM_TYPES}
VECS = [Vec("F4", BY_NAME["f32"], "__m128"), Vec("D2", BY_NAME["f64"], "__m128d"),
        Vec("I4", BY_NAME["s32"], "__m128i"), Vec("B16", BY_NAME["u8"], "__m128i")]


def has_vec(t):
    if t.kind == "struct":
        return any(has_vec(f) for f in t.fields)
    return t.kind == "vec" or t.kind == "sptr" and has_vec(t.s)


def value(rng, t):
    if t.kind == "struct":
        return [value(rng, f) for f in t.fields]
    if t.kind == "vec":
        return [value(rng, t.elem) for _ in range(t.n)]
    if t.kind == "sptr":
        return value(rng, t.s)
    if t.kind == "bool":
        return rng.random() < 0.5
    if t.kind == "float":
        k = rng.randint(-(1 << 20), 1 << 20)
        return k / 8
    if t.kind == "ptr":
        return rng.randint(1, (1 << 47) - 1)
    bits = t.size * 8
    edges = [0, 1, -1, (1 << (bits - 1)) - 1, -(1 << (bits - 1)) + 1]
    if t.kind == "uint":
        edges = [0, 1, (1 << bits) - 1, 1 << (bits - 1)]
        v = rng.choice(edges) if rng.random() < 0.25 else rng.randint(0, (1 << bits) - 1)
        return v
    v = rng.choice(edges) if rng.random() < 0.25 else rng.randint(-(1 << (bits - 1)) + 1, (1 << (bits - 1)) - 1)
    if bits == 8 and rng.random() < 0.1:
        v = -128
    return v


def fmt_float(v):
    s = repr(float(v))
    return s if "." in s or "e" in s else s + ".0"


def joy_lit(t, v):
    """A Joy expression for value v of type t, where t is expected."""
    k = t.kind
    if k == "struct":
        return t.name + "{" + ", ".join(joy_lit(f, x) for f, x in zip(t.fields, v)) + "}"
    if k == "vec":
        return t.name + "{" + ", ".join(joy_lit(t.elem, x) for x in v) + "}"
    if k == "bool":
        return "true" if v else "false"
    if k == "ptr":
        return f"cast(*u8) cast(s64) {v}"
    return fmt_float(v) if k == "float" else str(v)


def c_lit(t, v, top=True):
    k = t.kind
    if k == "struct":
        inner = "{" + ", ".join(c_lit(f, x, False) for f, x in zip(t.fields, v)) + "}"
        return f"({t.name}){inner}" if top else inner
    if k == "vec":
        return f"{t.name}_of(" + ", ".join(c_lit(t.elem, x) for x in v) + ")"
    if k == "bool":
        return "true" if v else "false"
    if k == "ptr":
        return f"(uint8_t *)(uintptr_t){v}ULL"
    if k == "float":
        return fmt_float(v) + ("f" if t.size == 4 else "")
    if t.joy == "s64":
        return "(-9223372036854775807LL - 1)" if v == -(1 << 63) else f"{v}LL"
    if t.joy == "u64":
        return f"{v}ULL"
    if t.joy == "u32":
        return f"{v}U"
    if t.joy == "s32" and v == -(1 << 31):
        return "(-2147483647 - 1)"
    return str(v)


def leaves(t, v, joy_path, c_path):
    """(type, value, Joy access, C access) of each scalar in v."""
    if t.kind == "struct":
        out = []
        for i, (f, x) in enumerate(zip(t.fields, v)):
            out += leaves(f, x, f"{joy_path}.f{i}", f"{c_path}.f{i}")
        return out
    if t.kind == "vec":
        return [(t.elem, x, f"{joy_path}[{i}]", f"{t.name}_at(&{c_path}, {i})") for i, x in enumerate(v)]
    return [(t, v, joy_path, c_path)]


def nleaves(t, v):
    return len(leaves(t.s if t.kind == "sptr" else t, v, "", ""))


def joy_checks(n, t, v, joy_path, indent, start=0):
    lines = []
    for i, (lt, lv, jp, _) in enumerate(leaves(t, v, joy_path, "")):
        lines.append(f"{indent}check({n}, {start + i}, {jp} == {joy_lit(lt, lv)});")
    return lines


def c_checks(n, t, v, c_path, indent, start=0):
    lines = []
    for i, (lt, lv, _, cp) in enumerate(leaves(t, v, "", c_path)):
        lines.append(f"{indent}c_check({n}, {start + i}, {cp} == {c_lit(lt, lv)});")
    return lines


class Case:
    def __init__(self, n, params, ret, rng):
        self.n, self.params, self.ret = n, params, ret
        self.args = [value(rng, t) for t in params]
        self.result = None if ret is None else value(rng, ret)
        self.p = sum(nleaves(t, v) for t, v in zip(params, self.args))
        self.r = 0 if ret is None else nleaves(ret, self.result)
        self.vec = any(has_vec(t) for t in params + ([ret] if ret else []))


class VarCase:
    def __init__(self, n, fixed, var, rng):
        self.n, self.fixed, self.var = n, fixed, var
        self.fixed_args = [value(rng, t) for t in fixed]
        self.var_args = [value(rng, t) for t in var]
        self.v = sum(nleaves(t, v) for t, v in zip(fixed + var, self.fixed_args + self.var_args))


def make_structs(rng, count):
    structs = []
    for i in range(count):
        nf = rng.choice([1, 1, 2, 2, 2, 3, 3, 4, 5, 6])
        fields = []
        if rng.random() < 0.35:
            # Only 1- and 2-byte fields: sizes 1 to 12, odd ones too.
            narrow = [t for t in PRIM_TYPES if t.size <= 2]
            if rng.random() < 0.6:
                narrow = [t for t in narrow if t.size == 1]
            for _ in range(rng.randint(1, 7)):
                fields.append(rng.choice(narrow))
            structs.append(Struct(f"S{i}", fields))
            continue
        for _ in range(nf):
            if structs and rng.random() < 0.15:
                fields.append(rng.choice(structs))
            else:
                fields.append(rng.choice(PRIM_TYPES))
        structs.append(Struct(f"S{i}", fields))
    return structs


def make_vec_structs(rng, count):
    """Structs with vectors: some of vectors alone (up to 5), some with other fields."""
    structs = []
    for i in range(count):
        fields = [rng.choice(VECS) for _ in range(rng.randint(1, 5))]
        if rng.random() < 0.5:
            fields = [rng.choice(VECS)] + [rng.choice(PRIM_TYPES + VECS) for _ in range(rng.randint(1, 3))]
            rng.shuffle(fields)
        if structs and rng.random() < 0.2:
            fields[0] = rng.choice(structs)
        structs.append(Struct(f"V{i}", fields))
    return structs


def param_type(rng, structs, vecs=[]):
    if vecs and rng.random() < 0.5:
        return rng.choice(vecs)
    r = rng.random()
    if r < 0.6:
        return rng.choice(PRIM_TYPES)
    if r < 0.9:
        return rng.choice(structs)
    return Ptr(rng.choice(structs))


def make_cases(rng, count, nvar, structs, vec_structs):
    cases = []
    for n in range(count):
        vecs = VECS * 5 + vec_structs if n % 5 == 4 else []
        np_ = rng.choice([0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 7, 8, 10, 12, 16])
        params = [param_type(rng, structs, vecs) for _ in range(np_)]
        if n % 20 == 19:
            # More vectors and numbers than fit in registers: both are on the stack.
            params = [rng.choice(VECS if rng.random() < 0.6 else PRIM_TYPES) for _ in range(rng.randint(14, 24))]
        r = rng.random()
        ret = None if r < 0.15 else rng.choice(PRIM_TYPES) if r < 0.65 else rng.choice(structs)
        if vecs and rng.random() < 0.6:
            ret = rng.choice(vecs)
        cases.append(Case(n, params, ret, rng))
    var_cases = []
    for n in range(nvar):
        # The last fixed parameter is one va_start takes as it is: no promotion.
        fixed = [rng.choice(PRIM_TYPES) for _ in range(rng.randint(0, 2))]
        fixed.append(rng.choice([t for t in PRIM_TYPES if t.joy in ("s32", "u32", "s64", "u64", "*u8")]))
        var = [rng.choice(PRIM_TYPES) if rng.random() < 0.75 else rng.choice(structs)
               for _ in range(rng.randint(1, 12 - len(fixed)))]
        var_cases.append(VarCase(n, fixed, var, rng))
    return cases, var_cases


def c_sig(name, c):
    ps = ", ".join(f"{t.c} p{i}" for i, t in enumerate(c.params)) or "void"
    ret = c.ret.c if c.ret else "void"
    return f"{ret} {name}({ps})"


def c_type_list(c):
    return ", ".join(t.c for t in c.params) or "void"


def write_h(out, structs, cases, var_cases):
    h = ["/* Generated by tests/abi/gen_abi.py. */", "#include <stdbool.h>", "#include <stdint.h>",
         "#if !defined(_WIN32)", "#define ABI_C", "#elif defined(ABI_C_BUILD)",
         "#define ABI_C __declspec(dllexport)", "#else", "#define ABI_C __declspec(dllimport)", "#endif", "",
         "#include <string.h>", "#if defined(_MSC_VER)", "#include <emmintrin.h>",
         # Without it a C compiler puts all the calls into one procedure, and needs 3 times as long.
         "#define NOINLINE __declspec(noinline)", "#else", "#define NOINLINE __attribute__((noinline, unused))", "#endif"]
    for t in VECS:
        e = t.elem.c
        ps = ", ".join(f"{e} e{i}" for i in range(t.n))
        h += ["#if defined(_MSC_VER)", f"typedef {t.msvc} {t.name};", "#else",
              f"typedef {e} {t.name} __attribute__((vector_size(16)));", "#endif",
              f"static inline {t.name} {t.name}_of({ps}) {{ {e} a[] = {{" + ", ".join(f"e{i}" for i in range(t.n))
              + f"}}; {t.name} v; memcpy(&v, a, 16); return v; }}",
              f"static NOINLINE {e} {t.name}_at(const {t.name} *v, int i) {{ {e} a[{t.n}]; memcpy(a, v, 16); return a[i]; }}"]
    h.append("")
    for s in structs:
        h.append(f"typedef struct {s.name} {{ " + " ".join(f"{f.c} f{i};" for i, f in enumerate(s.fields)) + f" }} {s.name};")
    h.append("")
    for c in cases:
        ret = c.ret.c if c.ret else "void"
        h.append(f"typedef {ret} (*Cb{c.n})({c_type_list(c)});")
        h.append(f"ABI_C {c_sig(f'c_f{c.n}', c)};")
        h.append(f"ABI_C void c_call{c.n}(Cb{c.n} f);")
        h.append(f"{c_sig(f'j_f{c.n}', c)};")
        h.append(f"void j_call{c.n}(Cb{c.n} f);")
    for v in var_cases:
        fixed = ", ".join(f"{t.c} p{i}" for i, t in enumerate(v.fixed))
        h.append(f"ABI_C void c_v{v.n}({fixed}, ...);")
    h += ["ABI_C void c_check(int n, int k, bool ok);", "ABI_C void c_report(void);", "void j_report(void);", ""]
    (out / "abi.h").write_text("\n".join(h))


def c_call_args(c):
    return ", ".join(("&" if t.kind == "sptr" else "") + f"a{i}" for i, t in enumerate(c.params))


def c_arg_decls(c, indent):
    return [f"{indent}{(t.s if t.kind == 'sptr' else t).c} a{i} = {c_lit(t.s if t.kind == 'sptr' else t, v)};"
            for i, (t, v) in enumerate(zip(c.params, c.args))]


def c_param_checks(c, indent):
    lines = []
    k = 0
    for i, (t, v) in enumerate(zip(c.params, c.args)):
        base = t.s if t.kind == "sptr" else t
        path = f"(*p{i})" if t.kind == "sptr" else f"p{i}"
        lines += c_checks(c.n, base, v, path, indent, k)
        k += nleaves(base, v)
    return lines


def c_call_and_check(c, callee, indent):
    lines = c_arg_decls(c, indent)
    if c.ret:
        lines.append(f"{indent}{c.ret.c} r = {callee}({c_call_args(c)});")
        lines += c_checks(c.n, c.ret, c.result, "r", indent, 1000)
    else:
        lines.append(f"{indent}{callee}({c_call_args(c)});")
    return lines


def write_c(out, cases, var_cases):
    s = ["/* Generated by tests/abi/gen_abi.py: the C DLL. */", "#define ABI_C_BUILD", "#include <stdarg.h>",
         "#include <stdio.h>", '#include "abi.h"', "", "static long long checks, failed;", "",
         "ABI_C NOINLINE void c_check(int n, int k, bool ok) {", "    checks++;",
         '    if (!ok) { failed++; printf("FAIL c case %d value %d\\n", n, k); }', "}", "",
         "ABI_C void c_report(void) {", '    printf("c: %lld checks, %lld failed\\n", checks, failed);',
         "    fflush(stdout);", "}", ""]
    for c in cases:
        s.append(f"ABI_C {c_sig(f'c_f{c.n}', c)} {{")
        s += c_param_checks(c, "    ")
        if c.ret:
            s.append(f"    return {c_lit(c.ret, c.result)};")
        s.append("}")
        s.append(f"ABI_C void c_call{c.n}(Cb{c.n} f) {{")
        s += c_call_and_check(c, "f", "    ")
        s.append("}")
        s.append("")
    for v in var_cases:
        fixed = ", ".join(f"{t.c} p{i}" for i, t in enumerate(v.fixed))
        s.append(f"ABI_C void c_v{v.n}({fixed}, ...) {{")
        k = 0
        for i, (t, x) in enumerate(zip(v.fixed, v.fixed_args)):
            s += c_checks(v.n + 100000, t, x, f"p{i}", "    ", k)
            k += 1
        s.append("    va_list ap;")
        s.append(f"    va_start(ap, p{len(v.fixed) - 1});")
        for i, (t, x) in enumerate(zip(v.var, v.var_args)):
            if t.kind == "struct":
                s.append(f"    {{ {t.c} t = va_arg(ap, {t.c});")
                s += c_checks(v.n + 100000, t, x, "t", "      ", k)
                s.append("    }")
                k += nleaves(t, x)
                continue
            if t.kind == "float":
                read, lit = "double", fmt_float(x)
            elif t.kind == "bool":
                read, lit = "int", "1" if x else "0"
            elif t.kind == "ptr":
                read, lit = "uint8_t *", c_lit(t, x)
            elif t.size < 4:
                read, lit = "int", str(x)
            else:
                read, lit = t.c, c_lit(t, x)
            s.append(f"    c_check({v.n + 100000}, {k}, va_arg(ap, {read}) == {lit});")
            k += 1
        s.append("    va_end(ap);")
        s.append("}")
        s.append("")
    (out / "abi_c.c").write_text("\n".join(s))


def joy_type_list(c):
    ps = ", ".join(t.joy for t in c.params)
    return f"({ps})" + (f" -> {c.ret.joy}" if c.ret else "")


def joy_params(c):
    ps = ", ".join(f"p{i}: {t.joy}" for i, t in enumerate(c.params))
    return f"({ps})" + (f" -> {c.ret.joy}" if c.ret else "")


def joy_call_and_check(c, callee, indent):
    lines = []
    args = []
    for i, (t, v) in enumerate(zip(c.params, c.args)):
        if t.kind == "sptr":
            lines.append(f"{indent}a{i} := {joy_lit(t.s, v)};")
            args.append(f"*a{i}")
        else:
            args.append(joy_lit(t, v))
    call = f"{callee}({', '.join(args)})"
    if c.ret:
        lines.append(f"{indent}r := {call};")
        lines += joy_checks(c.n, c.ret, c.result, "r", indent, 1000)
    else:
        lines.append(f"{indent}{call};")
    return lines


def write_joy(path, structs, cases, var_cases):
    j = ["// Generated by tests/abi/gen_abi.py: the Joy side.", "", 'abi_c :: #library "abi_c";', "",
         "checks: s64;", "failed: s64;", "",
         "check :: (n: s64, k: s64, ok: bool) {", "    checks += 1;", "    if !ok {", "        failed += 1;",
         '        print("FAIL joy case % value %\\n", n, k);', "    }", "}", "",
         "j_report :: () #export {", '    print("joy: % checks, % failed\\n", checks, failed);', "}", "",
         "c_report :: () #foreign abi_c;", ""]
    for t in VECS:
        j.append(f"{t.name} :: #vector [{t.n}]{t.elem.joy};")
    for s in structs:
        j.append(f"{s.name} :: struct {{ " + " ".join(f"f{i}: {f.joy};" for i, f in enumerate(s.fields)) + " }")
    j.append("")
    for c in cases:
        j.append(f"Cb{c.n} :: {joy_type_list(c)} #c_abi;")
        j.append(f"c_f{c.n} :: {joy_params(c)} #foreign abi_c;")
        j.append(f"c_call{c.n} :: (f: Cb{c.n}) #foreign abi_c;")
        body = []
        k = 0
        for i, (t, v) in enumerate(zip(c.params, c.args)):
            base = t.s if t.kind == "sptr" else t
            body += joy_checks(c.n, base, v, f"p{i}", "    ", k)
            k += nleaves(base, v)
        if c.ret:
            body.append(f"    return {joy_lit(c.ret, c.result)};")
        # k_f has the rules of Joy: C calls it through its C entry. Every second j_f
        # passes on to it what it gets from C.
        j += [f"k_f{c.n} :: {joy_params(c)} {{"] + body + ["}", f"j_f{c.n} :: {joy_params(c)} #export {{"]
        if c.n % 2 == 1:
            call = f"k_f{c.n}({', '.join(f'p{i}' for i in range(len(c.params)))});"
            body = [f"    return {call}" if c.ret else f"    {call}"]
        j += body + ["}"]
        j.append(f"j_call{c.n} :: (f: Cb{c.n}) #export {{")
        j += joy_call_and_check(c, "f", "    ")
        j.append("}")
        j.append(f"t{c.n} :: () {{")
        j += joy_call_and_check(c, f"c_f{c.n}", "    ")
        j.append(f"    c_call{c.n}(j_f{c.n});")
        j.append(f"    c_call{c.n}(k_f{c.n});")
        j.append(f"    j_call{c.n}(c_f{c.n});")
        j.append("}")
        j.append("")
    for v in var_cases:
        fixed = ", ".join(f"p{i}: {t.joy}" for i, t in enumerate(v.fixed))
        j.append(f"c_v{v.n} :: ({fixed}, args: ..Any) #foreign abi_c;")
        # Each vararg is a variable of its type: a constant has none there.
        j.append(f"tv{v.n} :: () {{")
        args = [joy_lit(t, x) for t, x in zip(v.fixed, v.fixed_args)]
        for i, (t, x) in enumerate(zip(v.var, v.var_args)):
            j.append(f"    x{i}: {t.joy} = {joy_lit(t, x)};")
            args.append(f"x{i}")
        j.append(f"    c_v{v.n}({', '.join(args)});")
        j.append("}")
    j.append("")
    j.append("main :: () -> s64 {")
    for c in cases:
        j.append(f"    t{c.n}();")
    for v in var_cases:
        j.append(f"    tv{v.n}();")
    j += ["    j_report();", "    c_report();", "    if failed > 0 { return 1; }", "    return 0;", "}", ""]
    path.write_text("\n".join(j))


def write_driver(out, cases):
    d = ["/* Generated by tests/abi/gen_abi.py: C calls Joy. */", "#include <stdio.h>", '#include "abi.h"', ""]
    for c in cases:
        d.append(f"static NOINLINE void d{c.n}(void) {{")
        d += c_call_and_check(c, f"j_f{c.n}", "    ")
        d.append(f"    j_call{c.n}(c_f{c.n});")
        d.append(f"    c_call{c.n}(j_f{c.n});")
        d.append("}")
    d.append("")
    d.append("int main(void) {")
    for c in cases:
        d.append(f"    d{c.n}();")
    d += ["    fflush(stdout);", "    j_report();", "    c_report();", "    return 0;", "}", ""]
    (out / "driver.c").write_text("\n".join(d))
    names = ["j_report"] + [f"j_f{c.n}" for c in cases] + [f"j_call{c.n}" for c in cases]
    (out / "abi_joy.def").write_text("LIBRARY abi_joy\nEXPORTS\n" + "".join(f"    {x}\n" for x in names))


def expected_counts(cases, var_cases):
    """The checks each run reports: {"exe": (joy, c),
    "driver": (joy, c), "run": (joy, c)}."""
    p = sum(c.p for c in cases)
    r = sum(c.r for c in cases)
    v = sum(x.v for x in var_cases)
    rp = sum(c.p for c in cases if not c.vec)
    rr = sum(c.r for c in cases if not c.vec)
    return {"exe": (2 * p + 2 * r, 2 * p + 2 * r + v), "driver": (2 * p + r, p + 2 * r), "run": (2 * rp + 2 * rr, 2 * rp + 2 * rr + v)}


def generate(out, count, nvar, seed):
    rng = random.Random(seed)
    structs = make_structs(rng, 120)
    vec_structs = make_vec_structs(rng, 30)
    cases, var_cases = make_cases(rng, count, nvar, structs, vec_structs)
    plain = structs
    structs = structs + vec_structs
    out.mkdir(parents=True, exist_ok=True)
    write_h(out, structs, cases, var_cases)
    write_c(out, cases, var_cases)
    write_joy(out / "abi.joy", structs, cases, var_cases)
    write_joy(out / "abi_run.joy", plain, [c for c in cases if not c.vec], var_cases)
    write_driver(out, cases)
    return expected_counts(cases, var_cases)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("--varargs", type=int, default=250)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("out")
    a = ap.parse_args()
    print(generate(pathlib.Path(a.out), a.count, a.varargs, a.seed))


if __name__ == "__main__":
    main()
