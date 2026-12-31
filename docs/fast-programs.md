# Fast programs

`joyc build --optimize` makes the fastest program that the compiler can. This page says what it does by itself, and what you can do when that is not enough.

```text
joyc build --optimize sums.joy
```

The program does the same as the debug build, but it does not look for memory that is not freed or freed twice. It also does not check that a sum or a product fits its type. An index out of range still stops it.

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

- It puts small procedures in place of their calls, but not those with large locals, such as a buffer of 1000 bytes. `#inline` before the body of a procedure orders that for one of any size, and `#no_inline` forbids it.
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

`joyc build --optimize --time` writes how many loops the program has, with those of the library, and how many got vectors. A loop stays as it is when one of these is in it:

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

## All processors

A loop whose passes do not need each other can run on all processors at once. Write `#parallel` before it:

```joy run
SIZE :: 200;

// How many steps the point (x, y) of the Mandelbrot set takes to get away.
steps :: (x: f64, y: f64) -> s64 {
    a := 0.0;
    b := 0.0;
    for n in 0..<1000 {
        if a * a + b * b > 4.0 { return n; }
        next := a * a - b * b + x;
        b = 2.0 * a * b + y;
        a = next;
    }
    return 1000;
}

main :: () -> s64 {
    rows: [SIZE]s64;                // a sum for each row
    #parallel for y in 0..<SIZE {
        for x in 0..<SIZE {
            rows[y] += steps(cast(f64) x * 3.0 / SIZE - 2.0, cast(f64) y * 3.0 / SIZE - 1.5);
        }
    }
    sum := 0;
    for r in rows { sum += r; }
    print("%\n", sum);              // 6941185
    return 0;
}
```

- The body reads the variables around it, but it cannot assign them. Let each pass write its own element of an array, and put these together after the loop. The result is then the same with any number of threads, also for floats.
- Several passes can take memory at the same time. The usual allocator is made for that. An allocator of your own must be too, or give the body another one: `with_context { allocator = context.temp_allocator; }`. Some procedures of the library, such as `sort.sort`, also take memory only while they run.
- Temporary memory that a pass takes is of use only in that pass. This is also true for `new` and the like in `with_context { allocator = context.temp_allocator; }`. What the program needs after the loop comes from another allocator.
- To count something in all passes, use `atomic.add(*count, 1)` of `std/atomic`.
- Two passes that write the same memory are a mistake that the compiler does not see. `joyc build --race` makes a program that finds it.
- The threads need about 5 microseconds to begin and end a loop. Make the outer loop parallel, not the inner one, and leave a loop alone that takes less than 20 microseconds.

On a processor with 8 cores and 16 threads, a picture of the Mandelbrot set takes a thirteenth of the time of one thread, and the product of two matrices a seventh. A loop that does little with much memory gains less, because all cores share the way to it: adding two lists of 4 million numbers takes half to a fifth of the time.

`joyc run` and a program for WebAssembly do the passes in order, on one thread.

## Memory

Three things help where the compiler cannot know enough about the memory:

- **`#no_alias`** after the type of a parameter says that nothing else in the procedure uses its memory. Without it, a loop with vectors first compares the addresses of its lists, and a value from another list may have to be read again after each write. A debug build stops a call where two parameters overlap.

  ```joy
  mix :: (out: []f32 #no_alias, a: []f32, b: []f32, part: *f32) {
      for i in 0..<out.count { out[i] = a[i] * part.* + b[i]; }
  }
  ```

- **`cpu.prefetch(list, i)`** of `std/cpu` tells the processor that element `i` will be read soon. It helps in a loop that jumps around in much memory, when the program knows the next places before it needs them. In one test, a walk over 256 MB took 307 ms in place of 1863. Where the processor sees the pattern itself, as in a loop from start to end, it does nothing.
- **The order of an atomic load or store.** `atomic.store(*ready, true, .RELEASE)` and `atomic.load(*ready, .ACQUIRE)` pass on what a thread wrote before, and cost about as much as a plain store and load. Without an order, a store takes several times as long, because all threads then see all such stores in one order.

## An array for each member

A list of structs has all members of an item next to each other. A loop that needs two of ten members still loads all ten, and cannot use vectors. `std/soa` has a list that keeps each member in an array of its own:

```joy run
soa :: #import "std/soa";

Particle :: struct { x: f32; speed: f32; mass: f32; name: string; }
#insert #run soa.columns("ParticleColumns", type_info(Particle));

main :: () -> s64 {
    all: soa.List(Particle, ParticleColumns);
    for i in 0..<1000 { soa.add(*all, Particle{speed = cast(f32) i, mass = 1, name = "dust"}); }

    x := all.x;                     // the member x of all items
    speed := all.speed;
    for i in 0..<x.count { x[i] += speed[i] * 0.5; }

    p := soa.get(*all, 10);
    print("% %\n", p.name, p.x);    // dust 5.0
    soa.free_list(*all);
    return 0;
}
```

With a million items of 64 bytes, such a loop over two members takes a ninth of the time that it takes with `[..]Particle`. A whole item at a random place takes eight times as long, because its members are far apart. So use `[..]T` for a list whose items are mostly read and written as a whole.

## Newer processors

A program for x64 runs on every x64 processor, and so uses no instruction that some do not have. There are two ways to use the newer ones, which work on 32 bytes at a time:

- `joyc build --optimize --cpu x86-64-v3` makes the whole program for processors with AVX2. Intel has made them since 2013 and AMD since 2015, but some cheap ones are without. There the program stops at once with a message.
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

The library does this too: SHA-256, SHA-1 and CRC-32 of `std/hash` use the instructions for them where the processor has any.

## Assembly

When an instruction has no name in Joy, a procedure can have its body in [assembly](assembly.md).
