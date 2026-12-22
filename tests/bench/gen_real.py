"""Generate the "realistic" compile-time benchmark in C, Zig, Odin, C3, Go, D and Joy (Joy added in
milestone 2.6, docs/plan/joyc-std.md).

The program has U units. Each unit has its own struct type and its own function. A unit:
  - makes n items of its struct type (id, name string, score), with the name made by the standard
    library's string formatting ("u<i>_<j>"),
  - pushes them into a generic stack (a generic type in Zig, Odin, C3, Go, D and Joy; a macro template in C,
    which has no generics),
  - puts name -> score into a hash map (standard library map in Zig, Odin, C3, Go, D and Joy; a small
    hand-written open-addressing map in C, which has none),
  - walks the stack and hashes each name with FNV-1a 64 (Joy: std/hash's),
  - looks up n names again in the map, and one name that is not there,
  - fills a fixed-size array and sums it through a slice (C: pointer and length).
main calls every unit, folds the results into a checksum and prints it with the standard library print.
All math is on 64-bit unsigned integers and wraps on overflow. A Python model computes the expected checksum.

Output: joy-tools/bench-src/real/real.{c,zig,odin,c3,go,d,joy} and joy-tools/bench-src/real/expected.json

Run:  py tests/bench/gen_real.py [--units U]
"""

import argparse
import json
import pathlib
import random

from gen_bench import LANGS, MASK, OUT, file_stats

FNV_OFFSET = 14695981039346656037
FNV_PRIME = 1099511628211


def make_plan(units, seed=777):
    rng = random.Random(seed)
    plan = []
    for i in range(units):
        n = rng.randrange(4, 17)
        plan.append({
            "n": n,
            "mul": rng.randrange(3, 1 << 20) | 1,
            "add": rng.randrange(1, 1 << 20),
            "stride": rng.randrange(1, 8),
            "alen": rng.randrange(4, 9),
        })
    return plan


# ---------- Python model (the reference result) ----------

def fnv(s):
    h = FNV_OFFSET
    for ch in s.encode("ascii"):
        h = ((h ^ ch) * FNV_PRIME) & MASK
    return h


def model_unit(i, p):
    n = p["n"]
    items = [(j, f"u{i}_{j}", (j * p["mul"] + p["add"] + i) & MASK) for j in range(n)]
    m = {name: score for _, name, score in items}
    total = 0
    for ident, name, score in items:
        total = (total * 31 + (fnv(name) ^ score ^ ident)) & MASK
    for j in range(n):
        total = (total + m[f"u{i}_{(j * p['stride']) % n}"]) & MASK
    if f"none{i}" not in m:
        total = (total + 1) & MASK
    arr = [(total >> k) & 255 for k in range(p["alen"])]
    return (total + sum(arr)) & MASK


def model_checksum(plan):
    total = 0
    for i, p in enumerate(plan):
        total = (total * 31 + model_unit(i, p)) & MASK
    return total


# ---------- C ----------

C_PRELUDE = r'''#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef unsigned long long u64;

static u64 fnv(const char *s) {
    u64 h = 14695981039346656037ULL;
    while (*s) {
        h ^= (unsigned char)*s++;
        h *= 1099511628211ULL;
    }
    return h;
}

static char *copy_str(const char *s) {
    size_t n = strlen(s) + 1;
    char *r = (char *)malloc(n);
    memcpy(r, s, n);
    return r;
}

typedef struct Slot {
    const char *key;
    u64 val;
} Slot;

typedef struct Map {
    Slot *slots;
    size_t cap;
    size_t len;
} Map;

static void map_init(Map *m) {
    m->cap = 8;
    m->len = 0;
    m->slots = (Slot *)calloc(m->cap, sizeof(Slot));
}

static void map_put(Map *m, const char *key, u64 val);

static void map_grow(Map *m) {
    Slot *old = m->slots;
    size_t old_cap = m->cap;
    m->cap = old_cap * 2;
    m->len = 0;
    m->slots = (Slot *)calloc(m->cap, sizeof(Slot));
    for (size_t k = 0; k < old_cap; k++) {
        if (old[k].key) {
            map_put(m, old[k].key, old[k].val);
        }
    }
    free(old);
}

static void map_put(Map *m, const char *key, u64 val) {
    if ((m->len + 1) * 2 > m->cap) {
        map_grow(m);
    }
    size_t k = (size_t)(fnv(key) & (m->cap - 1));
    while (m->slots[k].key && strcmp(m->slots[k].key, key) != 0) {
        k = (k + 1) & (m->cap - 1);
    }
    if (!m->slots[k].key) {
        m->len++;
    }
    m->slots[k].key = key;
    m->slots[k].val = val;
}

static int map_get(const Map *m, const char *key, u64 *out) {
    size_t k = (size_t)(fnv(key) & (m->cap - 1));
    while (m->slots[k].key) {
        if (strcmp(m->slots[k].key, key) == 0) {
            *out = m->slots[k].val;
            return 1;
        }
        k = (k + 1) & (m->cap - 1);
    }
    return 0;
}

static void map_free(Map *m) {
    free(m->slots);
}

#define DEFINE_STACK(T) \
    typedef struct Stack_##T { \
        T *items; \
        size_t len; \
        size_t cap; \
    } Stack_##T; \
    static void push_##T(Stack_##T *s, T v) { \
        if (s->len == s->cap) { \
            s->cap = s->cap ? s->cap * 2 : 4; \
            s->items = (T *)realloc(s->items, s->cap * sizeof(T)); \
        } \
        s->items[s->len++] = v; \
    }

static u64 sum_slice(const u64 *a, size_t n) {
    u64 s = 0;
    for (size_t k = 0; k < n; k++) {
        s += a[k];
    }
    return s;
}
'''


def gen_c(plan):
    o = [C_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"typedef struct Item{i} {{",
            "    u64 id;",
            "    char *name;",
            "    u64 score;",
            f"}} Item{i};",
            f"DEFINE_STACK(Item{i})",
            "",
            f"static u64 unit{i}(void) {{",
            f"    Stack_Item{i} st = {{0}};",
            "    Map m;",
            "    char buf[64];",
            "    u64 total = 0;",
            "    u64 v = 0;",
            "    map_init(&m);",
            f"    for (u64 j = 0; j < {p['n']}; j++) {{",
            f"        Item{i} it;",
            "        it.id = j;",
            f'        snprintf(buf, sizeof buf, "u%d_%llu", {i}, j);',
            "        it.name = copy_str(buf);",
            f"        it.score = j * {p['mul']}ULL + {p['add']}ULL + {i}ULL;",
            f"        push_Item{i}(&st, it);",
            "        map_put(&m, it.name, it.score);",
            "    }",
            "    for (size_t j = 0; j < st.len; j++) {",
            f"        Item{i} *it = &st.items[j];",
            "        total = total * 31 + (fnv(it->name) ^ it->score ^ it->id);",
            "    }",
            f"    for (u64 j = 0; j < {p['n']}; j++) {{",
            f'        snprintf(buf, sizeof buf, "u%d_%llu", {i}, (j * {p["stride"]}) % {p["n"]});',
            "        if (map_get(&m, buf, &v)) {",
            "            total += v;",
            "        }",
            "    }",
            f'    snprintf(buf, sizeof buf, "none%d", {i});',
            "    if (!map_get(&m, buf, &v)) {",
            "        total += 1;",
            "    }",
            f"    u64 arr[{p['alen']}];",
            f"    for (int k = 0; k < {p['alen']}; k++) {{",
            "        arr[k] = (total >> k) & 255;",
            "    }",
            f"    total += sum_slice(arr, {p['alen']});",
            "    for (size_t j = 0; j < st.len; j++) {",
            "        free(st.items[j].name);",
            "    }",
            "    free(st.items);",
            "    map_free(&m);",
            "    return total;",
            "}",
            "",
        ]
    o += ["int main(void) {", "    u64 sum = 0;"]
    o += [f"    sum = sum * 31 + unit{i}();" for i in range(len(plan))]
    o += ['    printf("%llu\\n", sum);', "    return 0;", "}", ""]
    return o


# ---------- Zig ----------

ZIG_PRELUDE = '''const std = @import("std");

fn fnv(s: []const u8) u64 {
    var h: u64 = 14695981039346656037;
    for (s) |c| {
        h ^= c;
        h *%= 1099511628211;
    }
    return h;
}

fn Stack(comptime T: type) type {
    return struct {
        items: []T = &.{},
        len: usize = 0,

        const Self = @This();

        fn push(self: *Self, a: std.mem.Allocator, v: T) !void {
            if (self.len == self.items.len) {
                const cap = if (self.items.len == 0) 4 else self.items.len * 2;
                self.items = try a.realloc(self.items, cap);
            }
            self.items[self.len] = v;
            self.len += 1;
        }

        fn slice(self: *const Self) []const T {
            return self.items[0..self.len];
        }
    };
}

fn sumSlice(a: []const u64) u64 {
    var s: u64 = 0;
    for (a) |x| {
        s +%= x;
    }
    return s;
}
'''


def gen_zig(plan):
    o = [ZIG_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"const Item{i} = struct {{",
            "    id: u64,",
            "    name: []const u8,",
            "    score: u64,",
            "};",
            "",
            f"fn unit{i}(a: std.mem.Allocator) !u64 {{",
            f"    var st: Stack(Item{i}) = .{{}};",
            "    var m: std.StringHashMapUnmanaged(u64) = .empty;",
            "    var buf: [64]u8 = undefined;",
            "    var total: u64 = 0;",
            "    var j: u64 = 0;",
            f"    while (j < {p['n']}) : (j += 1) {{",
            f'        const name = try std.fmt.allocPrint(a, "u{{d}}_{{d}}", .{{ {i}, j }});',
            f"        const it = Item{i}{{ .id = j, .name = name, .score = j *% {p['mul']} +% {p['add']} +% {i} }};",
            "        try st.push(a, it);",
            "        try m.put(a, it.name, it.score);",
            "    }",
            "    for (st.slice()) |it| {",
            "        total = total *% 31 +% (fnv(it.name) ^ it.score ^ it.id);",
            "    }",
            "    j = 0;",
            f"    while (j < {p['n']}) : (j += 1) {{",
            f'        const key = try std.fmt.bufPrint(&buf, "u{{d}}_{{d}}", .{{ {i}, (j * {p["stride"]}) % {p["n"]} }});',
            "        if (m.get(key)) |v| {",
            "            total +%= v;",
            "        }",
            "    }",
            f'    const none = try std.fmt.bufPrint(&buf, "none{{d}}", .{{{i}}});',
            "    if (m.get(none) == null) {",
            "        total +%= 1;",
            "    }",
            f"    var arr: [{p['alen']}]u64 = undefined;",
            "    for (&arr, 0..) |*x, k| {",
            "        x.* = (total >> @intCast(k)) & 255;",
            "    }",
            "    total +%= sumSlice(arr[0..]);",
            "    return total;",
            "}",
            "",
        ]
    o += [
        "pub fn main() !void {",
        "    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);",
        "    defer arena.deinit();",
        "    const a = arena.allocator();",
        "    var sum: u64 = 0;",
    ]
    o += [f"    sum = sum *% 31 +% try unit{i}(a);" for i in range(len(plan))]
    o += ['    std.debug.print("{d}\\n", .{sum});', "}", ""]
    return o


# ---------- Odin ----------

ODIN_PRELUDE = '''package main

import "core:fmt"

fnv :: proc(s: string) -> u64 {
\th: u64 = 14695981039346656037
\tfor k in 0 ..< len(s) {
\t\th ~= u64(s[k])
\t\th *= 1099511628211
\t}
\treturn h
}

Stack :: struct($T: typeid) {
\titems: [dynamic]T,
}

stack_push :: proc(s: ^Stack($T), v: T) {
\tappend(&s.items, v)
}

sum_slice :: proc(a: []u64) -> u64 {
\ts: u64 = 0
\tfor x in a {
\t\ts += x
\t}
\treturn s
}
'''


def gen_odin(plan):
    o = [ODIN_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"Item{i} :: struct {{",
            "\tid:    u64,",
            "\tname:  string,",
            "\tscore: u64,",
            "}",
            "",
            f"unit{i} :: proc() -> u64 {{",
            f"\tst: Stack(Item{i})",
            "\tm := make(map[string]u64)",
            "\ttotal: u64 = 0",
            f"\tfor j: u64 = 0; j < {p['n']}; j += 1 {{",
            f'\t\tname := fmt.aprintf("u%d_%d", {i}, j)',
            f"\t\tit := Item{i}{{id = j, name = name, score = j * {p['mul']} + {p['add']} + {i}}}",
            "\t\tstack_push(&st, it)",
            "\t\tm[it.name] = it.score",
            "\t}",
            "\tfor it in st.items {",
            "\t\ttotal = total * 31 + (fnv(it.name) ~ it.score ~ it.id)",
            "\t}",
            f"\tfor j: u64 = 0; j < {p['n']}; j += 1 {{",
            f'\t\tkey := fmt.tprintf("u%d_%d", {i}, (j * {p["stride"]}) % {p["n"]})',
            "\t\tif v, ok := m[key]; ok {",
            "\t\t\ttotal += v",
            "\t\t}",
            "\t}",
            f'\tif _, ok := m[fmt.tprintf("none%d", {i})]; !ok {{',
            "\t\ttotal += 1",
            "\t}",
            f"\tarr: [{p['alen']}]u64",
            "\tfor k in 0 ..< len(arr) {",
            "\t\tarr[k] = (total >> uint(k)) & 255",
            "\t}",
            "\ttotal += sum_slice(arr[:])",
            "\tfor it in st.items {",
            "\t\tdelete(it.name)",
            "\t}",
            "\tdelete(st.items)",
            "\tdelete(m)",
            "\tfree_all(context.temp_allocator)",
            "\treturn total",
            "}",
            "",
        ]
    o += ["main :: proc() {", "\tsum: u64 = 0"]
    o += [f"\tsum = sum * 31 + unit{i}()" for i in range(len(plan))]
    o += ["\tfmt.println(sum)", "}", ""]
    return o


# ---------- C3 ----------

C3_PRELUDE = '''module real;
import std::io;
import std::collections::map;
import stack;

fn ulong fnv(String s)
{
\tulong h = 14695981039346656037;
\tforeach (c : s)
\t{
\t\th ^= (ulong)c;
\t\th *= 1099511628211;
\t}
\treturn h;
}

fn ulong sum_slice(ulong[] a)
{
\tulong s = 0;
\tforeach (x : a) s += x;
\treturn s;
}
'''

C3_STACK = '''
module stack <Type>;

struct Stack
{
\tType* items;
\tsz len;
\tsz cap;
}

fn void Stack.push(&self, Type v)
{
\tif (self.len == self.cap)
\t{
\t\tself.cap = self.cap ? self.cap * 2 : 4;
\t\tself.items = mem::realloc(self.items, self.cap * Type::size);
\t}
\tself.items[self.len++] = v;
}

fn Type[] Stack.slice(&self)
{
\treturn self.items[:self.len];
}

fn void Stack.free(&self)
{
\tmem::free(self.items);
}
'''


def gen_c3(plan):
    o = [C3_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"struct Item{i}",
            "{",
            "\tulong id;",
            "\tString name;",
            "\tulong score;",
            "}",
            "",
            f"fn ulong unit{i}()",
            "{",
            f"\tStack{{Item{i}}} st;",
            "\tHashMap{String, ulong} m;",
            "\tm.init(mem);",
            "\tulong total = 0;",
            f"\tfor (ulong j = 0; j < {p['n']}; j++)",
            "\t{",
            f'\t\tString name = string::format(mem, "u%d_%d", {i}, j);',
            f"\t\tItem{i} it = {{ j, name, j * {p['mul']} + {p['add']} + {i} }};",
            "\t\tst.push(it);",
            "\t\tm.set(it.name, it.score);",
            "\t}",
            "\tforeach (it : st.slice())",
            "\t{",
            "\t\ttotal = total * 31 + (fnv(it.name) ^ it.score ^ it.id);",
            "\t}",
            "\t@pool()",
            "\t{",
            f"\t\tfor (ulong j = 0; j < {p['n']}; j++)",
            "\t\t{",
            f'\t\t\tString key = string::tformat("u%d_%d", {i}, (j * {p["stride"]}) % {p["n"]});',
            "\t\t\tif (try v = m.get(key)) total += v;",
            "\t\t}",
            f'\t\tif (!m.has_key(string::tformat("none%d", {i}))) total += 1;',
            "\t};",
            f"\tulong[{p['alen']}] arr;",
            "\tfor (int k = 0; k < arr.len; k++)",
            "\t{",
            "\t\tarr[k] = (total >> k) & 255;",
            "\t}",
            "\ttotal += sum_slice(arr[..]);",
            "\tforeach (it : st.slice()) it.name.free(mem);",
            "\tst.free();",
            "\tm.free();",
            "\treturn total;",
            "}",
            "",
        ]
    o += ["fn void main()", "{", "\tulong sum = 0;"]
    o += [f"\tsum = sum * 31 + unit{i}();" for i in range(len(plan))]
    o += ["\tio::printn(sum);", "}", C3_STACK]
    return o


# ---------- Go ----------

GO_PRELUDE = '''package main

import "fmt"

func fnv(s string) uint64 {
\th := uint64(14695981039346656037)
\tfor k := 0; k < len(s); k++ {
\t\th ^= uint64(s[k])
\t\th *= 1099511628211
\t}
\treturn h
}

type Stack[T any] struct {
\titems []T
}

func (s *Stack[T]) Push(v T) {
\ts.items = append(s.items, v)
}

func sumSlice(a []uint64) uint64 {
\tvar s uint64
\tfor _, x := range a {
\t\ts += x
\t}
\treturn s
}
'''


def gen_go(plan):
    o = [GO_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"type Item{i} struct {{",
            "\tid    uint64",
            "\tname  string",
            "\tscore uint64",
            "}",
            "",
            f"func unit{i}() uint64 {{",
            f"\tvar st Stack[Item{i}]",
            "\tm := make(map[string]uint64)",
            "\tvar total uint64",
            f"\tfor j := uint64(0); j < {p['n']}; j++ {{",
            f'\t\tname := fmt.Sprintf("u%d_%d", {i}, j)',
            f"\t\tit := Item{i}{{id: j, name: name, score: j*{p['mul']} + {p['add']} + {i}}}",
            "\t\tst.Push(it)",
            "\t\tm[it.name] = it.score",
            "\t}",
            "\tfor _, it := range st.items {",
            "\t\ttotal = total*31 + (fnv(it.name) ^ it.score ^ it.id)",
            "\t}",
            f"\tfor j := uint64(0); j < {p['n']}; j++ {{",
            f'\t\tif v, ok := m[fmt.Sprintf("u%d_%d", {i}, (j*{p["stride"]})%{p["n"]})]; ok {{',
            "\t\t\ttotal += v",
            "\t\t}",
            "\t}",
            f'\tif _, ok := m[fmt.Sprintf("none%d", {i})]; !ok {{',
            "\t\ttotal++",
            "\t}",
            f"\tvar arr [{p['alen']}]uint64",
            "\tfor k := range arr {",
            "\t\tarr[k] = (total >> uint(k)) & 255",
            "\t}",
            "\ttotal += sumSlice(arr[:])",
            "\treturn total",
            "}",
            "",
        ]
    o += ["func main() {", "\tvar sum uint64"]
    o += [f"\tsum = sum*31 + unit{i}()" for i in range(len(plan))]
    o += ["\tfmt.Println(sum)", "}", ""]
    return o


# ---------- D ----------

D_PRELUDE = '''import std.stdio;
import std.format : format;

ulong fnv(string s)
{
    ulong h = 14695981039346656037UL;
    foreach (c; s)
    {
        h ^= c;
        h *= 1099511628211UL;
    }
    return h;
}

struct Stack(T)
{
    T[] items;

    void push(T v)
    {
        items ~= v;
    }
}

ulong sumSlice(const(ulong)[] a)
{
    ulong s = 0;
    foreach (x; a)
        s += x;
    return s;
}
'''


def gen_d(plan):
    o = [D_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"struct Item{i}",
            "{",
            "    ulong id;",
            "    string name;",
            "    ulong score;",
            "}",
            "",
            f"ulong unit{i}()",
            "{",
            f"    Stack!Item{i} st;",
            "    ulong[string] m;",
            "    ulong total = 0;",
            f"    for (ulong j = 0; j < {p['n']}; j++)",
            "    {",
            f'        string name = format("u%d_%d", {i}, j);',
            f"        auto it = Item{i}(j, name, j * {p['mul']} + {p['add']} + {i});",
            "        st.push(it);",
            "        m[it.name] = it.score;",
            "    }",
            "    foreach (ref it; st.items)",
            "    {",
            "        total = total * 31 + (fnv(it.name) ^ it.score ^ it.id);",
            "    }",
            f"    for (ulong j = 0; j < {p['n']}; j++)",
            "    {",
            f'        if (auto v = format("u%d_%d", {i}, (j * {p["stride"]}) % {p["n"]}) in m)',
            "            total += *v;",
            "    }",
            f'    if ((format("none%d", {i}) in m) is null)',
            "        total += 1;",
            f"    ulong[{p['alen']}] arr;",
            "    foreach (k, ref x; arr)",
            "    {",
            "        x = (total >> k) & 255;",
            "    }",
            "    total += sumSlice(arr[]);",
            "    return total;",
            "}",
            "",
        ]
    o += ["void main()", "{", "    ulong sum = 0;"]
    o += [f"    sum = sum * 31 + unit{i}();" for i in range(len(plan))]
    o += ["    writeln(sum);", "}", ""]
    return o


# ---------- Joy (milestone 2.6, docs/plan/joyc-std.md) ----------

JOY_PRELUDE = '''fmt :: #import "std/fmt";
map :: #import "std/map";
hash :: #import "std/hash";

Stack :: struct (T: Type) {
    items: [..]T;
}

push :: (s: *Stack($T), v: T) {
    array_add(*s.items, v);
}

sum_slice :: (a: []u64) -> u64 {
    s: u64 = 0;
    for x in a {
        s += x;
    }
    return s;
}
'''


def gen_joy(plan):
    o = [JOY_PRELUDE]
    for i, p in enumerate(plan):
        o += [
            f"Item{i} :: struct {{",
            "    id: u64;",
            "    name: string;",
            "    score: u64;",
            "}",
            "",
            f"unit{i} :: () -> u64 {{",
            f"    st: Stack(Item{i});",
            "    m: map.Map(string, u64);",
            "    total: u64 = 0;",
            "    j: u64 = 0;",
            f"    while j < {p['n']} {{",
            f'        name := fmt.sprint("u%_%", {i}, j);',
            f"        it := Item{i}{{j, name, j * {p['mul']} + {p['add']} + {i}}};",
            "        push(*st, it);",
            "        map.put(*m, it.name, it.score);",
            "        j += 1;",
            "    }",
            "    for it in st.items {",
            "        total = total * 31 + (hash.fnv1a64(it.name) ^ it.score ^ it.id);",
            "    }",
            "    j = 0;",
            f"    while j < {p['n']} {{",
            f'        key := fmt.sprint("u%_%", {i}, (j * {p["stride"]}) % {p["n"]});',
            "        v, ok := map.get(*m, key);",
            "        if ok {",
            "            total += v;",
            "        }",
            "        free(key.data);",
            "        j += 1;",
            "    }",
            f'    none := fmt.sprint("none%", {i});',
            "    if !map.has(*m, none) {",
            "        total += 1;",
            "    }",
            "    free(none.data);",
            f"    arr: [{p['alen']}]u64;",
            f"    for k in 0..<{p['alen']} {{",
            "        arr[k] = (total >> cast(u64) k) & 255;",
            "    }",
            "    total += sum_slice(arr);",
            "    for it in st.items {",
            "        free(it.name.data);",
            "    }",
            "    array_free(*st.items);",
            "    map.free_map(*m);",
            "    return total;",
            "}",
            "",
        ]
    o += ["main :: () -> s64 {", "    sum: u64 = 0;"]
    o += [f"    sum = sum * 31 + unit{i}();" for i in range(len(plan))]
    o += ['    print("%\\n", sum);', "    return 0;", "}", ""]
    return o


GENS = {"c": gen_c, "zig": gen_zig, "odin": gen_odin, "c3": gen_c3, "go": gen_go, "d": gen_d, "joy": gen_joy}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", type=int, default=300)
    ap.add_argument("--name", default="real")
    args = ap.parse_args()

    plan = make_plan(args.units)
    d = OUT / args.name
    d.mkdir(parents=True, exist_ok=True)
    stats = {}
    for ext in LANGS:
        text = "\n".join(GENS[ext](plan))
        (d / f"{args.name}.{ext}").write_text(text, encoding="utf-8", newline="\n")
        stats[ext] = file_stats(text)
    info = {"units": args.units, "checksum": str(model_checksum(plan)),
            "lines": {k: v["lines"] for k, v in stats.items()}, "stats": stats}
    (d / "expected.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
