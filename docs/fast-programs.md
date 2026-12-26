# Fast programs

`joy build --optimize` makes the fastest program that the compiler can. This page says what it does by itself, and what you can do when that is not enough.

```text
joy build --optimize sums.joy
```

The program does the same as the debug build, but it does not look for memory that is not freed, freed twice or used after it is freed. It also does not check that a sum or a product fits its type. An index out of range still stops it.

Measure before you change something, and measure this build: a debug build is slow in other places.

```joy
time :: #import "std/time";

main :: () -> s64 {
    start := time.monotonic_ns();
    n := 0;
    for i in 0..<1000000 { n += i % 7; }
    print("% in % ns\n", n, time.monotonic_ns() - start);
    return 0;
}
```

## What the compiler does itself

- It puts small procedures in place of their calls. `#inline` before the body of a procedure orders that for one of any size, and `#no_inline` forbids it.
- It moves what is the same in every pass out of a loop.
- It leaves out the check of an index that cannot be out of range, as in `for i in 0..<list.count { list[i] = 0; }`.
- It does loops over arrays with the vector instructions of the processor: 16 bytes at a time in place of one element.

A loop gets vector instructions when it does the same with each element, like these:

```joy
add_scaled :: (to: []f32, from: []f32, k: f32) {
    for i in 0..<to.count { to[i] += from[i] * k; }
}

total :: (list: []s32) -> s32 {
    sum: s32 = 0;
    for x in list { sum += x; }
    return sum;
}
```

`joy build --optimize --time` writes how many loops the program has, with those of the library, and how many got vectors. A loop stays as it is when one of these is in it:

- a call that is still a call, or an `if`
- elements of different sizes, or a conversion to another size
- a sum of floats, because another order gives another result
- a product of integers of 8 bytes

The rules in full are in the [language reference](language/spec.md), 31.16 to 31.19.

## Vectors

For other loops you can write the vectors yourself. `#vector [4]f32` is a type of the language, with `+`, `*`, `<` and so on for all elements at once. `std/simd` has short names for these types and what no operator does. It works on every target.

This adds up the products of two lists, four at a time:

```joy run
simd :: #import "std/simd";

dot :: (a: []f32, b: []f32) -> f32 {
    sums := simd.F32x4{};
    i := 0;
    while i + 4 <= a.count {
        sums += simd.load(simd.F32x4, a, i) * simd.load(simd.F32x4, b, i);
        i += 4;
    }
    sum := simd.sum(sums);
    while i < a.count {             // the last ones, when the count is not a multiple of 4
        sum += a[i] * b[i];
        i += 1;
    }
    return sum;
}

main :: () -> s64 {
    a: [10]f32;
    b: [10]f32;
    for i in 0..<10 {
        a[i] = cast(f32) i;
        b[i] = 2;
    }
    print("%\n", dot(a, b));        // 90.0
    return 0;
}
```

An `if` becomes a comparison and a choice: `simd.select(a < b, a, b)` takes the smaller element of each pair.

## Newer processors

A program for x64 runs on every x64 processor, and so uses no instruction that some do not have. There are two ways to use the newer ones, which work on 32 bytes at a time:

- `joy build --optimize --cpu x86-64-v3` makes the whole program for processors with AVX2. Intel has made them since 2013 and AMD since 2015, but some cheap ones are without. There the program stops at once with a message.
- `#cpu "x86-64-v3"` before a body does it for one procedure. The program asks the processor which one to call:

```joy run
cpu :: #import "std/cpu";

add_plain :: (to: []f32, from: []f32) {
    for i in 0..<to.count { to[i] += from[i]; }
}

add_wide :: (to: []f32, from: []f32) #cpu "x86-64-v3" {
    for i in 0..<to.count { to[i] += from[i]; }
}

add :: (to: []f32, from: []f32) {
    if cpu.has(.X86_64_V3) { add_wide(to, from); }
    else { add_plain(to, from); }
}

main :: () -> s64 {
    a: [100]f32;
    b: [100]f32;
    for i in 0..<100 { b[i] = cast(f32) i; }
    add(a, b);
    add(a, b);
    print("%\n", a[99]);            // 198.0
    return 0;
}
```

The library does this too: SHA-256 and CRC-32 of `std/hash` use the instructions for them where the processor has any.

## Assembly

When an instruction has no name in Joy, a procedure can have its body in [assembly](assembly.md).
