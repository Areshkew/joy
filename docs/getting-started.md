# Getting started

This page takes you from an empty folder to a tested Joy program. `language/spec.md` has the exact rules of everything shown here, and the [examples](../examples/README.md) show each feature in a program of its own.

## Install

There is no download yet: you build Joy from its source. You need Git and Python 3. On Windows, use Git Bash for these commands.

```text
git clone https://github.com/Areshkew/joy
cd joy
bash .github/setup.sh
```

This makes the compiler, `build/joyc/joyc.exe` on Windows and `build/joyc/joyc` on Linux. The command is called `joy` on this page, so give the compiler that name and put its folder on the `PATH` of your terminal:

```text
cp build/joyc/joyc.exe build/joyc/joy.exe          Windows
cp build/joyc/joyc build/joyc/joy                  Linux
export PATH="$PWD/build/joyc:$PATH"
```

Keep `joy` inside the `joy` folder. It looks for its library, `lib/`, from its own folder upwards.

## The first program

Save this as `hello.joy`:

```joy
main :: () -> s64 {
    print("Hello, world!\n");
    return 0;
}
```

| Command | What it does |
|---|---|
| `joy run hello.joy` | Runs the program at once and writes no file. |
| `joy build hello.joy` | Writes `hello.exe`, or `hello` on Linux. |
| `joy check hello.joy` | Only looks for errors. In a folder with a `build.joy` it needs no file name. |

The program starts at `main`. The number it returns is the exit code, and 0 means that all went well.

## Errors

A compile error names the file, the line, the column and a code:

```text
wrong.joy:3:18: error E0401: unknown name 'count'
```

`errors/E0401.md` explains this error, with a wrong and a fixed example. Every code has such a page.

## Names, values and procedures

`::` declares something that does not change: a constant, a procedure or a type. `:=` declares a variable.

```joy
LIMIT :: 3;                        // a constant

double :: (x: s64) -> s64 { return x * 2; }

// Two results.
divide :: (a: s64, b: s64) -> s64, s64 { return a / b, a % b; }

main :: () -> s64 {
    count := 0;                    // s64, from its first value
    ratio: f32 = 0.5;              // with its type
    name := "Joy";

    while count < LIMIT { count += 1; }
    if count == LIMIT { print("% counted to %\n", name, count); }

    for i in 0..<3 { print("% ", double(i)); }
    print("\n");

    whole, rest := divide(17, 5);
    print("17 / 5 is %, rest %, ratio %\n", whole, rest, ratio);
    return 0;
}
```

```text
Joy counted to 3
0 2 4 
17 / 5 is 3, rest 2, ratio 0.5
```

- `s64` is a signed integer of 64 bits. The others are `s8`, `s16`, `s32`, and `u8` to `u64` without a sign. `f32` and `f64` are floats. [Types](types.md) has all types.
- Joy does not mix number types by itself. Write `cast(f64) count` to convert.
- `0..<3` counts 0, 1, 2. `0..3` also counts 3.
- `print` writes each value in the place of a `%`, and `%%` as one `%`. Give it one value for each `%`: values that are left over are not written.
- `fmt.format_float(ratio, 2)` of `std/fmt` gives a number as text with 2 decimals.
- A variable with no value starts as zero.
- `count += 1` is short for `count = count + 1`. There are also `-=`, `*=` and `/=`, but no others.
- A name has one meaning at each place. A variable cannot have the name of a parameter, of a variable around it, or of something at the top level of the file.

## Structs, enums and pointers

```joy
Color :: enum u8 { RED; GREEN; BLUE; }

Point :: struct {
    x: f64;
    y: f64 = 1.0;                  // a default value
    color: Color = .GREEN;
}

// A pointer is *T. Its members are reached with a dot too.
move_right :: (p: *Point, by: f64) { p.x += by; }

main :: () -> s64 {
    p := Point{x = 2.0};
    move_right(*p, 3.0);           // *p is the address of p
    print("%\n", p);

    switch p.color {
    case .RED: print("red\n");
    case .GREEN: print("green\n");
    case: print("another color\n");
    }
    return 0;
}
```

```text
{x = 5.0, y = 1.0, color = GREEN}
green
```

`*p` is the address of `p`, and `q.*` is the value that pointer `q` points at. A `case` never runs on into the next one.

An `enum union` holds one of several kinds of value, and knows which one:

```joy
Shape :: enum union {
    EMPTY;                         // has no value
    CIRCLE: f64;                   // the radius
    SQUARE: f64;                   // the side
}

area :: (s: Shape) -> f64 {
    switch s {
    case .EMPTY: return 0.0;
    case .CIRCLE: return 3.14 * s.CIRCLE * s.CIRCLE;
    case .SQUARE: return s.SQUARE * s.SQUARE;
    } #all_cases                   // a missing case is an error
    return 0.0;
}

main :: () -> s64 {
    a := Shape{SQUARE = 3.0};
    print("% has the area %\n", a, area(a));
    a = .EMPTY;
    if a == .EMPTY { print("now it is empty\n"); }
    return 0;
}
```

```text
SQUARE(3.0) has the area 9.0
now it is empty
```

When you read `a.CIRCLE` and `a` is a square, the program stops and shows the place.

A struct can have operators of its own:

```joy
Vec :: struct { x: f64; y: f64; }

operator + :: (a: Vec, b: Vec) -> Vec { return Vec{a.x + b.x, a.y + b.y}; }
operator * :: (k: f64, v: Vec) -> Vec { return Vec{k * v.x, k * v.y}; }

main :: () -> s64 {
    place := Vec{1.0, 2.0};
    speed := Vec{3.0, 0.5};
    place += 2.0 * speed;
    print("%\n", place);
    return 0;
}
```

```text
{x = 7.0, y = 3.0}
```

The operators you can declare are `+` `-` `*` `/` `==` `<` and `[]`. `!=`, `>`, `<=`, `>=`, `+=` and the like follow from them.

`operator for` tells a `for` loop how to go over a struct. It gives the next value, and `false` at the end:

```joy
Down :: struct { n: s64; }

operator for :: (d: *Down) -> s64, bool {
    if d.n == 0 { return 0, false; }
    d.n -= 1;
    return d.n + 1, true;
}

main :: () -> s64 {
    for x in (Down{3}) { print("%\n", x); }
    return 0;
}
```

```text
3
2
1
```

`std/map` and `std/set` have one too: `for key, value in m` and `for x in s`.

## Arrays and slices

```joy
// []s64 is a slice: a pointer and a count. It takes any of the arrays below.
sum :: (items: []s64) -> s64 {
    total := 0;
    for x in items { total += x; }
    return total;
}

main :: () -> s64 {
    fixed: [4]s64;                 // four items, all 0
    for *x, i in fixed { x.* = i * 10; }

    list: [..]s64;                 // grows when you add to it
    defer array_free(*list);       // runs when main ends
    for i in 1..5 { array_add(*list, i); }

    print("% has the sum %\n", fixed, sum(fixed));
    print("% has the sum %\n", list, sum(list));
    print("the middle is %\n", list[1..<4]);
    return 0;
}
```

```text
[0, 10, 20, 30] has the sum 60
[1, 2, 3, 4, 5] has the sum 15
the middle is [2, 3, 4]
```

There is no literal for an array: declare it, then give its items their values. The variables of one procedure can have 4,096 bytes together. A larger array goes outside of the procedures, as in `board: [100000]u8;`, or in a list.

`array_remove(*list, i)` takes item `i` out. To remove some items in a loop, go on to the next index only when nothing was removed:

```joy
main :: () -> s64 {
    list: [..]s64;
    defer array_free(*list);
    for i in 1..9 { array_add(*list, i); }
    i := 0;
    while i < list.count {
        if list[i] % 3 == 0 { array_remove(*list, i); } else { i += 1; }
    }
    print("%\n", list);
    return 0;
}
```

```text
[1, 2, 4, 5, 7, 8]
```

`defer` runs a statement at the end of its block, also when a `return` leaves it early. So you can write the clean-up next to what it cleans up.

Joy checks every index. A wrong one stops the program and shows where it happened:

```text
crash.joy:1:46: bounds check failed
  crash.joy:1: third
  crash.joy:6: main
```

It also checks that the result of `+`, `-` and `*` fits the type of the number. If not, the program stops with `integer overflow` in the same way. A program built with `--no-debug` does not check this: there the number wraps around. Some code needs numbers that wrap, such as a hash. Write `#wrap` before its block or before the body of the procedure:

```joy
hash :: (s: string) -> u32 #wrap {
    h: u32 = 2166136261;
    for i in 0..<s.count {
        h = (h ^ cast(u32) s[i]) * 16777619;
    }
    return h;
}

main :: () -> s64 {
    print("%\n", hash("hello"));
    return 0;
}
```

```text
1335831723
```

## Memory

You ask for memory and you give it back. There is no garbage collector.

```joy
Node :: struct {
    value: s64;
    next: *Node;
}

main :: () -> s64 {
    n := new(Node);                // zeroed, from the allocator of the context
    defer free(cast(*u8) n);
    n.value = 7;

    text := temp_alloc(100);       // temporary memory, all given back at once
    text[0] = #char "J";
    print("% %\n", n.value, text[0]);
    reset_temp();
    return 0;
}
```

```text
7 74
```

A normal build watches this for you. When the program ends, it lists the memory you did not give back, with the line that asked for it:

```text
leak: 1 blocks, 8 bytes not freed
8 bytes, allocated at
  leak.joy:2: main
```

It also stops when memory is freed twice. To find a use of memory that is already freed, build with `joy build --guard`: that program stops at the first such place, and at the first use outside of a block. It is slower and needs more memory. `joy run` looks for none of this.

`joy build --no-debug` makes a smaller and faster program without this report, for other people to use. When it fails it still says where. With `--no-trace` it does not. `joy build --optimize` does the same as `--no-debug` and works longer on making the program fast; [Fast programs](fast-programs.md) has more on that.

What a procedure of the library makes for you is yours to free: `free(text.data)` for a string, `free(cast(*u8) words.data)` for another slice. Where that is too much work, let it use temporary memory:

```joy
fmt :: #import "std/fmt";
str :: #import "std/str";

main :: () -> s64 {
    name := str.to_upper("joy");                                 // yours to free
    defer free(name.data);

    words := str.split("a b c", " ", context.temp_allocator);    // only for this call

    line := "";
    with_context { allocator = context.temp_allocator; } {       // for all calls in the block
        line = fmt.sprint("% has % words", name, words.count);
    }
    print("%\n", line);
    reset_temp();                                                // words and line are gone
    return 0;
}
```

```text
JOY has 3 words
```

Temporary memory grows until `reset_temp()`. A program that runs for long calls it at the end of each round of its work.

Procedures get their allocator from the `context`, a value that every call passes on. Section 20 of `language/spec.md` shows how to use another allocator for a part of the program, and how a module adds members of its own to the context.

## Code that runs at compile time

`#run` runs a procedure while the program is compiled, and puts the result in the program. `#if` chooses which code is part of the program.

```joy
fibonacci :: (n: s64) -> s64 {
    if n < 2 { return n; }
    return fibonacci(n - 1) + fibonacci(n - 2);
}

ANSWER :: #run fibonacci(20);      // the program holds only the number

#if TARGET_OS == .WINDOWS {
    SYSTEM :: "Windows";
} else {
    SYSTEM :: "another system";
}

main :: () -> s64 {
    print("% on %\n", ANSWER, SYSTEM);
    return 0;
}
```

On Windows this prints:

```text
6765 on Windows
```

Compile-time code cannot write files, start programs, use the network or call C. So other people's code cannot change your files while you build it. `#run` can read a file with `os.read_file`, if it is in the folder of your source file or below. When a build needs more, write a program for that step and run it first with `joy run`.

For a program that you trust, `joy build --allow-c` lets `#run` call the C procedures that your own files declare, for example those of a library that packs pictures. A [package](packages.md) needs a right for that too.

## One procedure for many types

```joy
// $T is the type of the items: the compiler makes one version for each type.
largest :: (items: []$T) -> T {
    best := items[0];
    for x in items { if x > best { best = x; } }
    return best;
}

Pair :: struct (A: Type, B: Type) { first: A; second: B; }

main :: () -> s64 {
    a: [3]s64;
    a[0] = 4; a[1] = 9; a[2] = 2;
    b: [2]f64;
    b[0] = 1.5; b[1] = 0.5;
    p: Pair(string, bool);
    p.first = "yes";
    print("% % %\n", largest(a), largest(b), p.first);
    return 0;
}
```

```text
9 1.5 yes
```

When no argument shows the type, the procedure takes the type itself: `$T: Type`. `new(Node)` above works this way.

```joy
// Memory for count items of type T, all zero.
make :: ($T: Type, count: s64) -> []T {
    return []T{cast(*T) alloc(count * size_of(T)), count};
}

main :: () -> s64 {
    numbers := make(f64, 1000);
    defer free(cast(*u8) numbers.data);
    print("% %\n", numbers.count, numbers[999]);
    return 0;
}
```

```text
1000 0.0
```

## Procedures as values

A procedure can be an argument. `x => ...` is a short way to write one: the types come from the procedure that takes it.

```joy
sort :: #import "std/sort";

Person :: struct { name: string; age: s64; }

// f is a procedure from a T to a bool.
count_if :: (items: []$T, f: (T) -> bool) -> s64 {
    n := 0;
    for x in items { if f(x) { n += 1; } }
    return n;
}

main :: () -> s64 {
    people: [3]Person;
    people[0] = .{"Ann", 40};
    people[1] = .{"Bob", 7};
    people[2] = .{"Cy", 21};

    sort.sort(people, (a, b) => a.age < b.age);
    for p in people { print("% ", p.name); }
    print("\n% are 18 or older\n", count_if(people, p => p.age >= 18));

    // The long form has types and a body.
    double := (x: s64) -> s64 { return x * 2; };
    print("%\n", double(21));
    return 0;
}
```

```text
Bob Cy Ann 
2 are 18 or older
42
```

Such a procedure sees its own parameters and the names of the file, but not the variables of the procedure around it.

## The standard library

`#import` gives a module a name in your file. `../lib/std/README.md` lists every module.

```joy
io :: #import "std/io";
str :: #import "std/str";

main :: () -> s64 {
    input := io.reader(io.standard_input());
    defer io.free_reader(*input);
    count := 0;
    while true {
        line, ok := io.read_line(*input);
        if !ok { break; }
        words := str.split(line, " ");
        defer free(cast(*u8) words.data);
        for w in words { if w.count > 0 { count += 1; } }
    }
    print("% words\n", count);
    return 0;
}
```

Give it some text:

```text
echo "one two three" | joy run words.joy
3 words
```

## Threads

A thread runs a procedure at the same time as the rest of the program. Two threads that use the same value need a lock.

```joy
thread :: #import "std/thread";

Total :: struct { sum: s64; m: thread.Mutex; }

add_up :: (t: *Total) {
    for i in 0..<1000 {
        thread.lock(*t.m);
        t.sum += i;
        thread.unlock(*t.m);
    }
}

main :: () -> s64 {
    total: Total;
    a, a_ok := thread.start(add_up, *total);
    b, b_ok := thread.start(add_up, *total);
    if !a_ok || !b_ok { return 1; }
    thread.join(a);                // waits for its end
    thread.join(b);
    print("%\n", total.sum);
    return 0;
}
```

```text
999000
```

Without the lock the sum is wrong now and then. `joy build --race` finds that. It makes a slower program that stops at the first such place and names both lines:

```text
data race: read of 8 bytes by thread 2 at
  sum.joy:7: add_up
  lib/std/thread/thread.joy:58: run_thread
  lib/std/thread/thread_linux.joy:67: enter
and write of 8 bytes by thread 1 at
  sum.joy:7: add_up
```

To run the passes of a loop on all processors, write [`#parallel for`](fast-programs.md). For many small jobs, `std/thread` has a pool of threads. For one number or flag, `std/atomic` needs no lock.

## The network

`std/http` gets pages from the web. An `https` address works too: the system checks the certificate of the server.

```joy
http :: #import "std/http";

main :: () -> s64 {
    r, error := http.get("https://example.com/");
    defer http.free_response(*r);
    if error != .NONE {
        print("%\n", http.error_text(error));
        return 1;
    }
    print("status %, % bytes\n", r.status, r.body.count);
    return 0;
}
```

It also answers requests. This program is a web server for your own computer:

```joy
http :: #import "std/http";
net :: #import "std/net";
str :: #import "std/str";

hello :: (q: *http.Request, r: *http.Response, data: *u8) {
    if !str.equal(q.path, "/") {
        r.status = 404;
        return;
    }
    http.set_header(*r.headers, "Content-Type", "text/plain");
    r.body = "Hello from Joy!";
}

main :: () -> s64 {
    s: http.Server;
    s.handler = hello;
    a, ok := net.parse_ip("127.0.0.1", 8080);      // with 0.0.0.0 other computers can use it
    error := http.serve(*s, a);                    // works until ask_stop is called
    print("%\n", http.error_text(error));
    return 1;
}
```

Start it with `joy run server.joy` and open `http://localhost:8080/`. Several requests run at the same time in different threads, so values that all of them use need a lock. After `http.use_https` with a certificate and its key, the server speaks `https`.

`std/net` has TCP, UDP and names, `std/tls` has connections that nobody on the way can read, and `std/websocket` has WebSockets. `std/crypto` has keys, signatures and texts that only who has the key can read.

## Tests

A procedure with the note `@test` is a test. Save this as `area.joy`:

```joy
area :: (width: s64, height: s64) -> s64 { return width * height; }

area_of_a_square :: () @test { assert(area(3, 3) == 9, "3 by 3"); }
area_of_nothing :: () @test { assert(area(0, 5) == 0, "0 by 5"); }
```

```text
> joy test area.joy
PASS area_of_a_square
PASS area_of_nothing
2 tests, 2 passed, 0 failed
```

A test fails when an `assert` in it is false, when it crashes, or when it does not give its memory back.

## The layout of the source

`joy fmt` gives source files one layout, so nobody has to do it by hand or talk about it:

```text
> joy fmt area.joy src
area.joy
```

It writes the names of the files that it changed. A folder stands for the `.joy` files in it. `joy fmt` sets the indentation and the spaces inside a line, and leaves at most one empty line between two others. Where a line ends is up to you. A comment at the end of a line keeps its column when there is room.

`joy fmt --check src` changes nothing and gives exit code 1 when a file has another layout, which is of use in a script. An editor can use `joy fmt --print <file>`, which writes the new text to standard output.

## A debugger

`--debugger` makes a program that a debugger can show in full, with the values of its variables. Save this as `area.joy`:

```joy
Rect :: struct { width: s64; height: s64; }

area :: (r: Rect) -> s64 {
    result := r.width * r.height;
    return result;
}

main :: () -> s64 {
    small := Rect{3, 4};
    print("%\n", area(small));
    return 0;
}
```

On Linux, `gdb` stops at a line and prints the values there:

```text
> joy build --debugger area.joy
> gdb -q area
(gdb) break area.joy:5
(gdb) run
(gdb) info args
r = {width = 3, height = 4}
(gdb) info locals
result = 12
```

On macOS the debugger is `lldb`, where `breakpoint set -f area.joy -l 5` and `frame variable` do the same. On Windows it is WinDbg, which finds the variables in the `.pdb` file next to the program. Any other debug build works in a debugger too, with its procedures and lines but no variables.

## A project with several files

Put the source files in a folder, `src`, and add a `build.joy` next to it. This is Joy code too. `joy build` with no file name runs it:

```joy
build :: #import "build";

configure :: () {
    build.add_folder("src");
    build.set_output("app.exe");
}
```

A folder inside `src` is a module. Here `src/geometry/area.joy` has the procedure `area`, and `src/main.joy` uses it:

```joy
geometry :: #import "geometry";

main :: () -> s64 {
    print("%\n", geometry.area(3, 4));
    return 0;
}
```

`joy run` and `joy test` do not read `build.joy`. Name the file with `main` or with the tests: `joy run src/main.joy`. When the program has more files in the same folder, name them all, or let one file take in another:

```joy
#load "shapes.joy";                // its names are now names of this program too
```

A module can have parameters, constants that the program may change. This one is in `src/geometry/area.joy`:

```joy
// Prints each result.
#param TRACE :: false;

area :: (w: s64, h: s64) -> s64 {
    #if TRACE { print("area of % and %\n", w, h); }
    return w * h;
}
```

The program gives the value when it imports the module:

```joy
geometry :: #import "geometry" (TRACE = true);
```

`build.joy` can also check rules that you make for your project. `check_program` runs when the program has no errors, and sees its declarations. A place that breaks a rule is a compile error:

```joy
check_program :: () {
    for d in build.declarations() {
        if d.kind == .PROCEDURE && d.lines > 60 {
            build.error(d, "a procedure of more than 60 lines");
        }
    }
}
```

`build.joy` cannot start programs, write files or turn on `--allow-c`, so you can build a project that you do not trust. When a build needs more steps, write them as a normal program. This `make.joy` builds the program if its source is newer, and puts it in a folder with its other files:

```joy
os :: #import "std/os";

run :: (words: ..string) -> bool {
    result, started := os.run_process(words, show = true);     // you see the command and its output
    return started && result.exit_code == 0;
}

main :: () -> s64 {
    sources, ok := os.list_tree("src");
    if os.needs_rebuild("app.exe", sources) {
        if !run("joy", "build", "--no-debug", "-o", "app.exe", "src/main.joy") { return 1; }
    }
    os.remove_tree("dist");
    if !os.copy_tree("assets", "dist/assets") || !os.copy_file("app.exe", "dist/app.exe") { return 1; }
    return 0;
}
```

```text
> joy run make.joy
+ joy build --no-debug -o app.exe src/main.joy
```

`packages.md` shows how to use code from other repositories.

## Programs for other systems

`--target` builds for another system. You need nothing more for it:

```text
joy build --target linux-x64 hello.joy         writes hello, for Linux
joy build --target linux-arm64 hello.joy       writes hello, for Linux on arm64
joy build --target windows-x64 hello.joy       writes hello.exe, for Windows
joy build --target wasm32-wasi hello.joy       writes hello.wasm, for WebAssembly
```

## Next

- `../tests/ports/` has complete small programs to read, such as `../tests/ports/exercism/`.
- `language/spec.md` has all rules, with links to a test for each.
- `../editors/vscode/README.md` sets up VS Code, and tells how other editors use the language server.
