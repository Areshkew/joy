# Types

Every value in Joy has a type that is known before the program runs. This page shows all of them. The exact rules are in the [rules of the language](language/spec.md), sections 5 to 7, 12 to 15, 18, 21, 24 to 26, 29 and 39.

| Type | What it holds | Bytes |
|---|---|---:|
| `s8` `s16` `s32` `s64` | whole numbers with a sign | 1, 2, 4, 8 |
| `u8` `u16` `u32` `u64` | whole numbers from 0 up | 1, 2, 4, 8 |
| `f32` `f64` | numbers with a fraction | 4, 8 |
| `bool` | `true` or `false` | 1 |
| `string` | text: a pointer to its bytes, and how many there are | 16 |
| `*T` | the address of a `T`, or `null` | 8 |
| `[N]T` | an array of `N` values | N times those of `T` |
| `[]T` | a slice: a pointer to values, and how many there are | 16 |
| `[..]T` | a list that grows | 40 |
| `struct` | several values with names | those of its members |
| `enum`, `enum_flags` | one of some names, or several at once | 8, or those of its base type |
| `enum union` | one of several kinds of value, and which one | those of the largest kind, and the number |
| `union` | the same bytes as different types | those of the largest member |
| `(s64) -> bool` | a procedure with these parameters and this result | 8 |
| `#vector [N]T` | `N` numbers for one instruction | 16 or 32 |
| `Type` | a type | 4 |
| `Any` | a value of any type, and its type | 16 |

`int` is another name for `s64`, and `float` for `f64`. A variable with no value starts as zero: `0`, `false`, `null`, `""` or an empty list. The members of a struct can have other default values.

## Numbers

| Type | From | To |
|---|---:|---:|
| `s8` | -128 | 127 |
| `s16` | -32,768 | 32,767 |
| `s32` | -2,147,483,648 | 2,147,483,647 |
| `s64` | -9,223,372,036,854,775,808 | 9,223,372,036,854,775,807 |
| `u8` | 0 | 255 |
| `u16` | 0 | 65,535 |
| `u32` | 0 | 4,294,967,295 |
| `u64` | 0 | 18,446,744,073,709,551,615 |

`f32` has about 7 exact digits, and `f64` about 15.

A number that you write takes the type that its place needs. With no such type it is an `s64`, or an `f64` when it has a fraction. A constant that does not fit is an error when you build.

```joy
main :: () -> s64 {
    count := 3;                    // s64
    ratio := 0.5;                  // f64
    level: u8 = 200;               // the 200 is a u8
    half: f32 = 0.5;
    print("% % % %\n", count, ratio, level, half);
    print("% %\n", 0xFF, #char "A");    // hexadecimal, and the byte of a letter
    return 0;
}
```

```text
3 0.5 200 0.5
255 65
```

When a result does not fit its type, a debug build stops the program with `integer overflow`. With `--no-debug` and `--optimize` the number wraps around. `#wrap` is for code that needs that, such as a hash.

## Converting

Joy never changes a type by itself: `s64 + u8` is an error. `cast(T) x` converts.

```joy
main :: () -> s64 {
    level: u8 = 200;
    wide := cast(s64) level + 100;
    print("%\n", wide);
    print("% %\n", cast(u8) wide, cast(f64) wide / 8.0);
    print("% %\n", cast(s64) -2.7, cast(u8) 300.0);
    return 0;
}
```

```text
300
44 37.5
-2 255
```

| From | To | What `cast` does |
|---|---|---|
| whole number | a larger type | keeps the value |
| whole number | a smaller type, or the other sign | keeps the low bits, so `300` as a `u8` is 44 |
| whole number | `f32`, `f64` | gives the nearest value |
| `f32`, `f64` | whole number | drops the fraction; the nearest number of the type if it does not fit, and 0 for NaN |
| `bool` | whole number | 0 or 1 |
| `enum` | whole number, and back | its number |
| pointer | another pointer, or `s64`, and back | the same address |

`cast_checked(T) x` makes a whole number too, and stops the program when the value does not fit. Four things need no `cast`:

- a number that you write, for every number type that it fits;
- an array or a list, where a slice is expected;
- text that you write, where a `*u8` is expected: it ends with a zero byte, as C wants it;
- every value, where an `Any` is expected.

## Text

A `string` is the same type as `[]u8`. Its bytes are UTF-8, and `count` counts bytes, not letters.

```joy
str :: #import "std/str";

main :: () -> s64 {
    word := "Grüße";
    print("% bytes, % letters\n", word.count, str.rune_count(word));
    print("% %\n", word[0..<2], word[0]);
    print("%\n", str.equal(word, "Grüße"));
    return 0;
}
```

```text
7 bytes, 5 letters
Gr 71
true
```

`==` between two texts is an error: use `str.equal`. The bytes of a text that you write in the source cannot be changed. `std/str` has more, such as `split`, `find` and a `Builder` that puts text together.

## Pointers

`*x` is the address of `x`, and `p.*` is the value at the address `p`. A member is reached with a dot, also through a pointer.

```joy
Node :: struct { value: s64; next: *Node; }

main :: () -> s64 {
    first := new(Node);            // on the heap, all zero
    defer free(cast(*u8) first);
    first.value = 5;
    p := *first.value;
    p.* += 1;
    print("% %\n", first.value, first.next == null);
    return 0;
}
```

```text
6 true
```

`p[i]` is the value `i` places further. Nothing checks that such a place is there, so use a slice where you can.

## Arrays, slices and lists

```joy
total :: (items: []s64) -> s64 {
    sum := 0;
    for x in items { sum += x; }
    return sum;
}

main :: () -> s64 {
    fixed: [4]s64;                 // its size is part of the type
    fixed[2] = 7;
    list: [..]s64;
    defer array_free(*list);
    array_add(*list, 10);
    array_add(*list, 20);
    part := list[1..<2];           // a slice: no copy
    part[0] = 21;
    print("% % % %\n", fixed, list, total(fixed), total(list));
    return 0;
}
```

```text
[0, 0, 7, 0] [10, 21] 7 31
```

- Every index is checked. A wrong one stops the program and shows the place.
- An array is a value: `b = a` copies all of it. A slice and a list only point at their items.
- `list.count` and `slice.count` are the number of items. A fixed array has no `count`, because its type has the size.
- A procedure cannot take or give a fixed array. It takes a slice, or a pointer.

## Structs

```joy
Size :: struct {
    width: s64 = 80;               // a default value
    height: s64 = 25;
}

Window :: struct {
    using size: Size;              // window.width is window.size.width
    title: string;
}

main :: () -> s64 {
    a: Size;
    b := Size{100, 50};
    c := Size{height = 30};
    w: Window;
    w.title = "Joy";
    w.width = 640;
    print("% % %\n%\n", a, b, c, w);
    return 0;
}
```

```text
{width = 80, height = 25} {width = 100, height = 50} {width = 80, height = 30}
{size = {width = 640, height = 25}, title = Joy}
```

A struct is a value: `b = a` copies it. The members lie in memory in their order, as in C. `==` works on a struct only when you declare `operator ==` for it.

## Enums and flags

```joy
Color :: enum u8 { RED; GREEN; BLUE; }
Rights :: enum_flags { READ; WRITE; RUN; }

main :: () -> s64 {
    c := Color.GREEN;
    if c != .RED { print("% is %\n", c, cast(s64) c); }
    mine := Rights.READ | .RUN;
    print("%\n", mine & .WRITE == cast(Rights) 0);
    return 0;
}
```

```text
GREEN is 1
true
```

The base type after `enum` is `s64` if you leave it out. The values of `enum_flags` are 1, 2, 4 and so on. A `switch` with `#all_cases` after it must have a case for every value.

## One of several kinds

An `enum union` holds one of its members, and knows which one. A member may have no value.

```joy
Answer :: enum union { NOTHING; NUMBER: f64; WORD: string; }

show :: (a: Answer) {
    switch a {
    case .NOTHING: print("nothing\n");
    case .NUMBER: print("the number %\n", a.NUMBER);
    case .WORD: print("the word %\n", a.WORD);
    } #all_cases
}

main :: () -> s64 {
    a: Answer;                     // holds the first member
    show(a);
    a = Answer{NUMBER = 1.5};
    show(a);
    show(Answer{WORD = "Joy"});
    return 0;
}
```

```text
nothing
the number 1.5
the word Joy
```

Reading a member that it does not hold stops the program. A plain `union` has no such check: its members share their bytes, as in C. The runtime has `Maybe(T)`, a value that may be missing, with the members `ok` and `value`.

## Procedures as values

The type of a procedure is written like its head, with no names: `(s64, s64) -> s64`. `x => x * 2` is a short procedure that gets its types from the place where it stands.

```joy
apply :: (x: s64, change: (s64) -> s64) -> s64 { return change(x); }

half :: (x: s64) -> s64 { return x / 2; }

main :: () -> s64 {
    change := half;
    print("% %\n", apply(10, change), apply(10, x => x * 2));
    return 0;
}
```

```text
5 20
```

It does not see the variables around it. A procedure with several results is not a value.

## Vectors

`#vector [4]f32` holds four numbers, and one instruction works on all of them. All number types are possible, with 16 or 32 bytes together.

```joy
Four :: #vector [4]f32;

main :: () -> s64 {
    a := Four{1.0, 2.0, 3.0, 4.0};
    print("% %\n", a * a, a + cast(Four) 0.5);
    return 0;
}
```

```text
[1.0, 4.0, 9.0, 16.0] [1.5, 2.5, 3.5, 4.5]
```

[Fast programs](fast-programs.md) says when they are worth it.

## Types with parameters

`$T` in a parameter stands for any type. A struct can take types and numbers too.

```joy
Pair :: struct (A: Type, B: Type) { a: A; b: B; }

largest :: (items: []$T) -> T {
    best := items[0];
    for x in items { if x > best { best = x; } }
    return best;
}

main :: () -> s64 {
    numbers: [3]f64;
    numbers[1] = 2.5;
    p: Pair(string, s64) = .{"ten", 10};
    print("% %\n", largest(numbers), p);
    return 0;
}
```

```text
2.5 {a = ten, b = 10}
```

The compiler makes a version for each type that you use, so it is as fast as one written by hand.

## Types as values, and Any

A new name for a type is a constant. `type_of(x)` is the type of a value, `size_of(T)` its bytes, and `type_info(T)` tells everything about it, also while the program runs. An `Any` takes every value and remembers its type. That is how `print` works.

```joy
Meters :: f64;
Point :: struct { x: s64; y: s64; }

describe :: (value: Any) {
    info := type_info(value.type);
    print("% has % bytes\n", info.name, info.size);
}

main :: () -> s64 {
    long: Meters = 2.5;
    print("% %\n", type_of(long) == f64, size_of(Point));
    describe(long);
    describe(Point{1, 2});
    describe("text");
    return 0;
}
```

```text
true 16
f64 has 8 bytes
Point has 16 bytes
string has 16 bytes
```

`Meters` is the same type as `f64`, not a new one. For a type that does not mix with others, use a struct with one member.

## See also

- [Examples](../examples/README.md): a small program for each of these types.
- [C headers](c-headers.md): the Joy types for those of a C library.
- [Standard library](../lib/std/README.md): maps, sets and other types.
