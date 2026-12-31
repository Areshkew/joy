# Joy standard library

Each module is imported with a name, then its names are used through that name:

```
str :: #import "std/str";
```

This page lists what a program can use: the names in the tables, and the members of a type that its row names. These stay as they are in later versions (`../../docs/compatibility.md`). A program can reach more names of a module. They are for the library itself and can change in any version.

`Maybe` and `some` are in the runtime and need no import. The `windows`, `linux`, `macos` and `wasi` modules hold internal bindings and are not listed here. The names below are the same on Windows, Linux, macOS and WASI, unless the table says otherwise. A file named `*_windows.joy`, `*_linux.joy`, `*_macos.joy` or `*_wasi.joy` has the part for that system. Examples assume the variables they use exist, as shown by the call itself.

A procedure that can fail gives an error, or a bool after its value. A call must use that result: a call alone as a statement does not compile (E0623). Where a failure does not matter, write `_ = net.send(s, text);`.

A procedure that gives new memory has `allocator` as its last parameter. Without it the memory comes from `context.allocator` and is yours to free: `free(text.data)` for a string, `free(cast(*u8) list.data)` for another slice. What is inside a result is new too, such as each name of `os.list_directory` or the `output` of `os.run_process`. But the parts that `str.split` gives lie in its text.

With `context.temp_allocator` the memory goes at the next `reset_temp()`. To use it for every call in a block, also for those without the parameter, such as `fmt.sprint`, write this:

```
with_context { allocator = context.temp_allocator; } { line = fmt.sprint("% of %", i, n); }
```

A few modules have parameters: constants that your program can give another value, at the import, for the whole program (`../../docs/language/spec.md`, 4.8):

```
json :: #import "std/json" (MAX_DEPTH = 500);
```

## atomic

Values that several threads use with no lock. Each operation is one step for every other thread. The value has 1, 2, 4 or 8 bytes.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `load` | Gives the value at an address. | `atomic.load(*n)` |
| `store` | Puts a value at an address. | `atomic.store(*n, 1)` |
| `Order` | What a `load` or `store` does for the rest of the memory: `SEQUENTIAL` (as with no order), `ACQUIRE` (only `load`), `RELEASE` (only `store`) or `RELAXED`. | `atomic.store(*ready, true, .RELEASE)` |
| `swap` | Puts a value at an address and gives the old one. | `atomic.swap(*n, 1)` |
| `add` | Adds to an integer and gives the old value. | `atomic.add(*n, 1)` |
| `compare_swap` | Puts a value at an address if another is there. | `atomic.compare_swap(*n, 0, 1)` |

## base64

Bytes as text of 64 characters, 4 for each 3 bytes (RFC 4648).

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `encode` | Gives bytes as text. | `base64.encode("hello")` |
| `decode` | Gives the bytes of such a text, and whether the text is right. | `data, ok := base64.decode("aGVsbG8=")` |

## compress

Makes bytes smaller, and gives them back, in the formats DEFLATE, zlib and gzip. All of the data is in memory at once.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `pack` | Gives bytes in a format, at a level from 0 (not smaller) over 1 (fastest) to 9 (smallest); 6 if left out. | `compress.pack("abc", .GZIP, 9)` |
| `unpack` | Gives the bytes back, and an error. It stops at a number of bytes, 1 GB if left out: a small file can hold a very long result. | `text, error := compress.unpack(data, .GZIP, 1000000)` |
| `Format` | `DEFLATE`, `ZLIB`, `GZIP`, or `MESSAGE` as in WebSockets. | `compress.Format.GZIP` |
| `Error` | Why `unpack` failed: `BROKEN` or `TOO_LONG`. | `if error == .BROKEN { }` |

## cpu

What the processor that runs the program has beyond what every one has. Ask before you call a procedure with `#cpu`, or one in assembly whose instructions not every processor has.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `has` | Says whether the processor has a feature and the system lets programs use it. Always false in `joyc run`, at compile time and in WebAssembly. | `if cpu.has(.AVX2) { }` |
| `Feature` | The features of x64, such as `AVX2`, `SHA` and `X86_64_V3` (all that `#cpu "x86-64-v3"` needs), and those of arm64, such as `ARM_AES` and `ARM_CRC32`. | `cpu.Feature.FMA` |
| `prefetch` | Tells the processor that an element will be read soon. Any index is allowed. It changes only the speed. | `cpu.prefetch(list, at[k + 16])` |

## crypto

Texts that nobody without the key can read or change, keys that two sides agree on in public, signatures, and codes that prove who wrote a text. For a connection to a server use `tls`, which does all of this. The time that these procedures take does not depend on the bytes of a secret. The hashes are in `hash`.

```joy
crypto :: #import "std/crypto";

main :: () -> s64 {
    key := crypto.make_key();
    nonce := crypto.make_nonce();
    box := crypto.seal(key, nonce, "the text");
    text, ok := crypto.open(key, nonce, box);
    print("% %\n", ok, text);
    free(text.data);
    free(box.data);
    return 0;
}
```

In the examples `key` and `secret` are values of the type `Key`, and `salt` and `out` are arrays of bytes.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `Key` | A key: 32 bytes in `bytes`. It is a secret, or the public part of one. | `key: crypto.Key;` |
| `make_key` | Gives a new secret key, from the random numbers of the system. | `crypto.make_key()` |
| `Nonce` | A number of 12 bytes that no two texts with the same key may have. It is no secret. | `n: crypto.Nonce;` |
| `make_nonce` | Gives a new nonce, from the random numbers of the system. | `crypto.make_nonce()` |
| `seal` | Makes a text unreadable, with a tag that shows each change (ChaCha20-Poly1305). A fourth argument stays readable but cannot be changed either. | `crypto.seal(key, nonce, "the text", "user 7")` |
| `open` | Gives the text of a box again, or false when the key, the nonce, the fourth argument or the box is not the one of `seal`. | `text, ok := crypto.open(key, nonce, box, "user 7")` |
| `SEAL_BYTES` | The bytes that a box has more than its text, 16. | `box.count - crypto.SEAL_BYTES` |
| `x25519_public` | Gives the public key of a secret key, for the other side. | `crypto.x25519_public(secret)` |
| `x25519` | Gives the secret that both sides can make, each with its secret key and the public key of the other. False for a public key that gives none. | `shared, ok := crypto.x25519(secret, public)` |
| `ed25519_public` | Gives the public key with which everybody can check signatures. | `crypto.ed25519_public(secret)` |
| `ed25519_sign` | Signs a text with a secret key. | `crypto.ed25519_sign(secret, "the text")` |
| `ed25519_verify` | Says whether a signature is that of a text and a public key. As RFC 8032 allows, it also takes the few public keys of low order, for which one signature can be right for many texts: use only keys that you trust. | `crypto.ed25519_verify(public, "the text", signature)` |
| `Signature` | A signature: 64 bytes in `bytes`. | `signature: crypto.Signature;` |
| `hmac_sha256` | Gives a code for a text that only who has the key can make. | `crypto.hmac_sha256("key", "the text")` |
| `hmac_sha512` | The same with SHA-512. | `crypto.hmac_sha512("key", "the text")` |
| `equal` | Says whether two texts are the same, in a time that does not tell where they differ. Use it to check such a code. | `crypto.equal(code.bytes, sent)` |
| `hkdf_sha256` | Fills a slice with key bytes made from a strong secret, such as that of `x25519`. | `crypto.hkdf_sha256(shared.bytes, salt, "file key", out)` |
| `pbkdf2_sha256` | Fills a slice with key bytes made from a password, slowly, so that trying many passwords takes long. | `crypto.pbkdf2_sha256("password", salt, 600000, out)` |

## fmt

Formats values as text, into a builder, a new string, or standard error.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `bprint` | Adds formatted text to a builder. | `fmt.bprint(*b, "%", 1)` |
| `sprint` | Gives formatted text as a new string. | `fmt.sprint("%", 1)` |
| `eprint` | Writes formatted text to standard error. | `fmt.eprint("%", 1)` |
| `format_int` | Formats an integer in a base with a width and fill. | `fmt.format_int(255, 16, 4, #char "0")` |
| `format_float` | Gives a float with a fixed count of decimals, with a width and fill. | `fmt.format_float(3.14159, 2)` |
| `pad_left` | Pads text on the left to a width. | `fmt.pad_left("ab", 4)` |
| `pad_right` | Pads text on the right to a width. | `fmt.pad_right("ab", 4, #char ".")` |
| `append_any` | Adds a value as print writes it, by its type. | `fmt.append_any(*b, 42)` |

## hash

Utilities for hashing with FNV-1a, CRC-32, Adler-32, SHA-256, SHA-512 and SHA-1. SHA-256, SHA-1 and CRC-32 use the instructions that the processor has for them, if it has them.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `fnv1a64` | Gives the 64-bit FNV-1a hash of bytes. | `hash.fnv1a64("abc")` |
| `fnv1a32` | Gives the 32-bit FNV-1a hash of bytes. | `hash.fnv1a32("abc")` |
| `crc32` | Gives the CRC-32 of bytes. | `hash.crc32("abc")` |
| `crc32_update` | Continues a CRC-32 with more bytes. | `hash.crc32_update(hash.crc32("ab"), "c")` |
| `adler32` | Gives the Adler-32 of bytes, as zlib has it. | `hash.adler32("abc")` |
| `Sha256Digest` | A SHA-256 hash: 32 bytes in `bytes`. | `dg: hash.Sha256Digest;` |
| `Sha256` | The state of a SHA-256 hash given in parts. | `h: hash.Sha256;` |
| `sha256_begin` | Starts a SHA-256 hash. | `hash.sha256_begin(*h)` |
| `sha256_add` | Adds data to a SHA-256 hash. | `hash.sha256_add(*h, "abc")` |
| `sha256_end` | Ends a SHA-256 hash and gives its digest. | `hash.sha256_end(*h)` |
| `sha256` | Gives the SHA-256 hash of data. | `hash.sha256("abc")` |
| `Sha512Digest` | A SHA-512 hash: 64 bytes in `bytes`. | `dl: hash.Sha512Digest;` |
| `Sha512` | The state of a SHA-512 hash given in parts. | `hl: hash.Sha512;` |
| `sha512_begin` | Starts a SHA-512 hash. | `hash.sha512_begin(*hl)` |
| `sha512_add` | Adds data to a SHA-512 hash. | `hash.sha512_add(*hl, "abc")` |
| `sha512_end` | Ends a SHA-512 hash and gives its digest. | `hash.sha512_end(*hl)` |
| `sha512` | Gives the SHA-512 hash of data. | `hash.sha512("abc")` |
| `Sha1Digest` | A SHA-1 hash: 20 bytes in `bytes`. | `sd: hash.Sha1Digest;` |
| `Sha1` | The state of a SHA-1 hash given in parts. | `sh: hash.Sha1;` |
| `sha1_begin` | Starts a SHA-1 hash. | `hash.sha1_begin(*sh)` |
| `sha1_add` | Adds data to a SHA-1 hash. | `hash.sha1_add(*sh, "abc")` |
| `sha1_end` | Ends a SHA-1 hash and gives its digest. | `hash.sha1_end(*sh)` |
| `sha1` | Gives the SHA-1 hash of data. | `hash.sha1("abc")` |
| `sha256_hex` | Gives a SHA-256 digest as 64 hex digits. | `hash.sha256_hex(hash.sha256("abc"))` |
| `sha512_hex` | Gives a SHA-512 digest as 128 hex digits. | `hash.sha512_hex(hash.sha512("abc"))` |
| `sha1_hex` | Gives a SHA-1 digest as 40 hex digits. | `hash.sha1_hex(hash.sha1("abc"))` |
| `hex_of` | Gives bytes as lowercase hex digits. | `hash.hex_of("ab")` |

## http

The web, as a client and as a server, with HTTP/1.1. The body of a request or an answer is in memory at once. A client can also use `https`, with the certificates that the system trusts (see `tls`), and a server after a call of `use_https`. WASI has no network, so there only the procedures for URLs, forms and headers are of use.

```
r, error := http.get("http://example.com/");
defer http.free_response(*r);
if error == .NONE && r.status == 200 { print("%\n", r.body); }
```

A server calls its handler for each request, in several threads at once. A few threads serve all connections, and one that has nothing to do costs only memory. A handler may wait, for a file or for another server: when it holds up a thread, another one starts. `connections` is also the most threads that there can be.

```
hello :: (q: *http.Request, r: *http.Response, data: *u8) {
    http.set_header(*r.headers, "Content-Type", "text/plain");
    r.body = "Hello!";
}

main :: () -> s64 {
    s: http.Server;
    s.handler = hello;
    error := http.serve(*s, net.Address{port = 8080});
    print("%\n", http.error_text(error));
    return 1;
}
```

The server sends `r.body` after the handler has returned, and does not free it. Take the memory for text that you make from `context.temp_allocator`: the server empties it after each request. The request, with all that is in it, is gone then too.

For `https` the server needs a certificate and its key, two files that for example Let's Encrypt makes. A certificate is good for some weeks. When there is a new one, call `use_https` again: the server does not have to stop for it.

```
error := http.use_https(*s, certificates, key);
if error == .NONE { error = http.serve(*s, net.Address{port = 443}); }
```

Parameters:

- `HEAD_MOST` (65,536): the bytes of the first line and the headers of a message. More is an error; a server answers it with 431.
- `HEADERS_MOST` (200): the number of headers, in the same way.
- `SPARE_THREADS` (8): a server has at least so many threads that no handler holds up, and at least one for each processor.
- `IDLE_MOST` (8) and `IDLE_MS` (60,000): how many connections a client keeps for the next request, and how long. With 0 it keeps none.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `get` | Gives the answer to a GET and an error. The time limit is 30 seconds if left out. | `r, error := http.get("http://example.com/", 5000)` |
| `send` | Sends a request with a client; gives the answer and an error. | `r, error := http.send(*c, q)` |
| `free_response` | Frees an answer that came to a client. | `http.free_response(*r)` |
| `Client` | Keeps connections open for more requests, and has the limits: `timeout_ms`, `body_most`, `redirects`. `roots` can have own certificates for `https`. | `c: http.Client;` |
| `close_client` | Closes the connections of a client. | `http.close_client(*c)` |
| `Request` | The `method`, `url`, `headers` and `body` of a request; in a server also `path`, `query` and `from`. | `q.method = "POST";` |
| `Response` | The `status`, `headers` and `body` of an answer; in a client also `url`, where it is from after all redirects. | `r.status = 404;` |
| `Header` | A `name` and a `value`. | `h: http.Header;` |
| `header` | Gives the value of the first header with a name, or `""`. | `http.header(r.headers, "Content-Type")` |
| `set_header` | Gives a header a value, in place of all with its name. | `http.set_header(*q.headers, "Accept", "text/plain")` |
| `add_header` | Adds one more header with a name. | `http.add_header(*r.headers, "Set-Cookie", "a=1")` |
| `Server` | Has the `handler`, the pointer `data` for it, and the limits: `timeout_ms`, `body_most`, `connections`. | `s.connections = 200;` |
| `serve` | Answers requests to an address until `ask_stop` is called; gives an error. | `error := http.serve(*s, net.Address{port = 8080})` |
| `use_https` | Makes a server speak `https` in place of `http`, with a certificate and its key as PEM text; gives an error. Call it before each `serve`, and again for a new certificate. | `error := http.use_https(*s, certificates, key)` |
| `ask_stop` | Ends `serve`. A handler can call it. When no `serve` runs, the next one ends at once. | `http.ask_stop(*s)` |
| `start_server` | Answers requests in other threads, and returns; gives an error. | `error := http.start_server(*s, a)` |
| `stop_server` | Ends a server that `start_server` started, after the requests it works on. It can start again. | `http.stop_server(*s)` |
| `form_value` | Gives a value of a query or a form, and whether it is there. | `name, ok := http.form_value(q.query, "name")` |
| `status_text` | Gives the usual text for a status. | `http.status_text(404)` |
| `Error` | Why a call failed: the errors of `tls`, and some more. | `if error == .TIMED_OUT { }` |
| `error_text` | Gives an error as text for people. | `http.error_text(error)` |
| `Url` | A URL in its parts: `scheme`, `user`, `password`, `host`, `port`, `path`, `query`, `fragment`. | `u.host` |
| `parse_url` | Reads a URL as browsers do; with a page, also a part of a URL as in a link. Gives a bool too. | `u, ok := http.parse_url("../a", *page)` |
| `free_url` | Frees a URL. | `http.free_url(*u)` |
| `escape` | Gives text as it can be a value in a URL. | `http.escape("a b")` |
| `unescape` | Gives the text back. | `http.unescape("a%20b")` |

## io

Reads and writes on a handle with buffering, through a Writer or a Reader.

Parameter: `BUFFER_SIZE` (65,536), the bytes that a writer keeps and that a reader asks for at a time.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `standard_input` | Gives the handle of standard input. | `io.standard_input()` |
| `standard_output` | Gives the handle of standard output. | `io.standard_output()` |
| `standard_error` | Gives the handle of standard error. | `io.standard_error()` |
| `Writer` | A buffered writer on a handle. `failed` says that some bytes could not be written. | `wr: io.Writer;` |
| `writer` | Makes a writer for a handle. | `io.writer(h_out)` |
| `write` | Adds a string to a writer. | `io.write(*w, "x")` |
| `write_byte` | Adds one byte to a writer. | `io.write_byte(*w, #char "x")` |
| `print` | Adds formatted text to a writer. | `io.print(*w, "%", 1)` |
| `flush` | Writes a writer's bytes out. | `io.flush(*w)` |
| `free_writer` | Flushes a writer and frees its memory. | `io.free_writer(*w)` |
| `Reader` | A buffered reader on a handle. A read that fails, as on a broken disk, looks like the end of the file; `rd.failed` then says so. | `rd: io.Reader;` |
| `reader` | Makes a reader for a handle. | `io.reader(h_in)` |
| `read_line` | Reads the next line and whether there was one. | `io.read_line(*r)` |
| `read` | Reads bytes into a buffer: how many, or 0 at the end. | `io.read(*r, buffer)` |
| `read_all` | Reads all remaining bytes as a string. | `io.read_all(*r)` |
| `free_reader` | Frees a reader's memory. | `io.free_reader(*r)` |

## json

Reads JSON text into a tree of values and writes a tree as text.

Parameter: `MAX_DEPTH` (256), how many arrays and objects can be inside each other. Reading takes about 1 KB of stack for each, and `main` has 1 MB on Windows. For more than 700, read in a thread with a larger `THREAD_STACK` (see `thread`).

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `Kind` | The kind of a JSON value: NULL, BOOL, NUMBER, STRING, ARRAY or OBJECT. | `k: json.Kind = .NULL;` |
| `Value` | A JSON value; a zero Value is null. Its `kind` says which of the others counts: `boolean`, `number`, `text` or `items`. An object has its names in `keys` and their values in `items`. A number is in `number`, as the nearest f64; one that was read or is from `from_int` has its digits in `text` too. | `v: json.Value;` |
| `parse` | Parses text into a value and a bool. | `json.parse("{\"a\":1}")` |
| `write` | Writes a value as JSON text, with optional indent. | `json.write(v)` |
| `append_string` | Adds text to a builder as a JSON string, for programs that write JSON themselves. | `json.append_string(*b, "x")` |
| `free_value` | Frees the memory of a tree of values. | `json.free_value(*v)` |
| `get` | Gives an object member's value, or null. | `json.get(v, "a")` |
| `has` | Says whether an object has a member. | `json.has(v, "a")` |
| `as_int` | Gives a number as an s64 and a bool. | `json.as_int(json.from_int(1))` |
| `from_bool` | Makes a JSON bool value. | `json.from_bool(true)` |
| `from_int` | Makes a JSON number from an s64. | `json.from_int(1)` |
| `from_f64` | Makes a JSON number from an f64. | `json.from_f64(1.5)` |
| `from_string` | Makes a JSON string value. | `json.from_string("x")` |
| `new_array` | Makes an empty JSON array. | `json.new_array()` |
| `new_object` | Makes an empty JSON object. | `json.new_object()` |
| `add` | Adds an item to a JSON array. | `json.add(*arr, json.from_int(1))` |
| `set` | Sets a member of a JSON object. | `json.set(*obj, "k", json.from_int(1))` |

## map

A hash table from keys to values that keeps the order keys were added.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `Map` | A hash table from keys of one type to values of another. Its entries are in `keys` and `values`, in the same order. | `m: map.Map(string, s64);` |
| `put` | Sets the value of a key. | `map.put(*m, "a", 1)` |
| `get` | Gives a key's value and whether it is there. | `map.get(*m, "a")` |
| `find` | Gives the index of a key's entry, or -1. | `map.find(*m, "a")` |
| `has` | Says whether a key is in the map. | `map.has(*m, "a")` |
| `remove` | Removes a key and says whether it was there. It keeps the order, which takes time for each entry. | `map.remove(*m, "a")` |
| `remove_unordered` | The same, but the last entry takes its place: fast in a map of any size. | `map.remove_unordered(*m, "a")` |
| `reset` | Makes a map empty, keeping its memory. | `map.reset(*m)` |
| `free_map` | Frees a map's memory. | `map.free_map(*m)` |
| `operator for` | Goes over the entries of a map. | `for key, value in m { print("% %\n", key, value); }` |

Keys are strings, integers, enums, bools, pointers, or structs of these with an `operator ==` and no unused bytes between the members. Another key type is a compile error (E0907).

A string key is not copied. Its bytes must stay as they are while it is in the map.

The hash of a key starts from a secret number that is another one in each run. So a person who chooses the keys, such as the names in a request to a server, cannot make a map slow.

## math

Integer helpers, bit operations, and float functions.

`trunc`, `floor`, `ceil`, `round` and `sqrt` are exact, or rounded to the nearest `f64`. `exp`, `log`, `pow`, `sin`, `cos`, `tan` and `atan2` give the same bits on every target and in `#run`. Their largest error is in the table, in ULP: 1 ULP is the distance between two neighboring `f64` at the exact result. The nearest `f64` is at most 0.5 ULP away. These limits are measured, not proven: 60 million results were compared with exact values.

`multiply_add` is one instruction on arm64, and with `--cpu x86-64-v3` or in a procedure with `#cpu "x86-64-v3"`. In other programs it takes about 20 ns.

Constants: `PI`, `E`, `INF`, `NAN`.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `min` | Gives the smaller of two values. | `math.min(3, 4)` |
| `max` | Gives the larger of two values. | `math.max(3, 4)` |
| `clamp` | Keeps a value between lo and hi. | `math.clamp(5, 0, 4)` |
| `abs` (s64) | Gives the absolute value of an s64. | `math.abs(-5)` |
| `abs` (f64) | Gives the absolute value of an f64. | `math.abs(-1.5)` |
| `count_ones` | Counts the 1 bits of a u64. | `math.count_ones(7)` |
| `leading_zeros` | Counts the 0 bits above the highest 1 bit. | `math.leading_zeros(1)` |
| `trailing_zeros` | Counts the 0 bits below the lowest 1 bit. | `math.trailing_zeros(8)` |
| `multiply_high` | Gives the upper 64 of the 128 bits of a product. | `math.multiply_high(1 << 63, 6)` |
| `is_power_of_two` | Says whether a u64 is a power of two. | `math.is_power_of_two(8)` |
| `to_bits` | Gives the bits of an f64. | `math.to_bits(1.5)` |
| `from_bits` | Gives the f64 with the given bits. | `math.from_bits(0x3FF0000000000000)` |
| `is_nan` | Says whether an f64 is NaN. | `math.is_nan(math.NAN)` |
| `is_inf` | Says whether an f64 is infinite. | `math.is_inf(math.INF)` |
| `trunc` | Drops the fraction of an f64. | `math.trunc(1.7)` |
| `floor` | Gives the largest whole number not above an f64. | `math.floor(1.7)` |
| `ceil` | Gives the smallest whole number not below an f64. | `math.ceil(1.2)` |
| `round` | Rounds an f64 to the nearest whole number. | `math.round(1.5)` |
| `sqrt` | Gives the square root of an f64, rounded to nearest. | `math.sqrt(2.0)` |
| `multiply_add` | Gives `a * b + c` of floats, rounded once. | `math.multiply_add(0.1, 3.0, 0.5)` |
| `exp` | Gives e to the power of an f64. Error: 0.52 ULP. | `math.exp(1.0)` |
| `log` | Gives the natural logarithm of an f64. Error: 0.51 ULP. | `math.log(10.0)` |
| `pow` | Gives x to the power of y. Error: 0.52 ULP. | `math.pow(2.0, 0.5)` |
| `sin` | Gives the sine of an angle in radians. Error: 0.54 ULP. | `math.sin(1.0)` |
| `cos` | Gives the cosine of an angle in radians. Error: 0.54 ULP. | `math.cos(1.0)` |
| `tan` | Gives the tangent of an angle in radians. Error: 0.55 ULP. | `math.tan(1.0)` |
| `atan2` | Gives the angle of the point (x, y), from -PI to PI. Error: 0.51 ULP. `math.atan2(v, 1.0)` is the arctangent of v. | `math.atan2(1.0, 2.0)` |

## net

Connections (TCP) and packets (UDP) of the network, names of computers, and addresses. Every call that waits can have a time limit. WASI has no network, so each open gives the error `NOT_SUPPORTED` there.

For some hundred connections, a thread for each one is the simplest way. For thousands, one thread or a few can wait for all of them with a poller. `watch` asks for one event, which comes when the socket has something to receive or has room to send:

```
p, error := net.open_poller();
defer net.close_poller(*p);
error = net.watch(*p, s, 7);        // 7 is the number that the event gives
room: [64]s64;
while error == .NONE {
    for data in net.wait_events(*p, room) {
        if data == 7 { receive_some(s); error = net.watch(*p, s, 7); }
    }
}
```

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `connect` | Connects to a computer by its name, with a time limit in milliseconds; gives a socket and an error. | `s, error := net.connect("example.com", 80, 5000)` |
| `resolve` | Gives the addresses of a name and an error. | `list, error := net.resolve("example.com")` |
| `connect_address` | Connects to an address, with a time limit in milliseconds; gives a socket and an error. | `s, error := net.connect_address(a, 5000)` |
| `listen` | Waits for connections to an address; gives a socket and an error. | `l, error := net.listen(net.Address{port = 8080})` |
| `accept` | Gives the next connection to a listener, its address and an error. | `s, from, error := net.accept(l)` |
| `receive` | Receives bytes; gives how many and an error. 0 and no error is the end. | `n, error := net.receive(s, buffer)` |
| `send` | Sends all of a string. | `error := net.send(s, "hello")` |
| `send_now` | Sends as much of a string as goes without a wait; gives how many bytes and an error. | `n, error := net.send_now(s, "hello")` |
| `end_send` | Tells the other end that nothing more is sent. | `net.end_send(s)` |
| `open_udp` | Opens a socket for packets; gives a socket and an error. | `s, error := net.open_udp(net.Address{port = 9000})` |
| `send_to` | Sends one packet to an address. | `error := net.send_to(s, "hello", a)` |
| `receive_from` | Receives one packet; gives its size, the sender and an error. | `n, from, error := net.receive_from(s, buffer)` |
| `close` | Closes a socket. | `net.close(s)` |
| `local_address` | Gives the address of this end. | `net.local_address(l).port` |
| `peer_address` | Gives the address of the other end. | `net.peer_address(s)` |
| `Socket` | One end of a connection, a listener, or a socket for packets. It has a time limit, `timeout_ms`, and says whether it is `open`. `handle` is the number that the system gave it. | `s.timeout_ms = 5000;` |
| `NO_WAIT` | A time limit that is always over: a call that has to wait gives `TIMED_OUT` at once. | `s.time_end = net.NO_WAIT;` |
| `open_poller` | Opens a poller, which waits for many sockets at once; gives an error too. | `p, error := net.open_poller()` |
| `watch` | Asks for one event when a socket has something to receive, or with `write` room to send. Ask for one of the two at a time. Closing the socket ends the watch, but an event from just before can still come. | `error := net.watch(*p, s, 7)` |
| `wait_events` | Waits for events, with a time limit in milliseconds; gives the numbers of the events that came. | `for data in net.wait_events(*p, room) { }` |
| `wake_poller` | Gives the event `WOKEN` to a thread that waits. | `net.wake_poller(*p)` |
| `close_poller` | Closes a poller, but not the sockets that it watches. | `net.close_poller(*p)` |
| `Error` | Why a call failed; the same on every system. | `if error == .REFUSED { }` |
| `error_text` | Gives an error as text for people. | `net.error_text(error)` |
| `Address` | An IPv4 or IPv6 address with a `port`. `v6` says which it is, and `bytes` has the first 4 or all 16 bytes. | `a: net.Address;` |
| `parse_ip` | Reads an address with no port in its text; gives the address and a bool. | `net.parse_ip("2001:db8::7", 80)` |
| `parse_address` | Reads an address and its port; gives the address and a bool. | `net.parse_address("192.0.2.7:80")` |
| `ip_text` | Writes an address with no port. | `net.ip_text(a)` |
| `address_text` | Writes an address with its port. | `net.address_text(a)` |
| `same_address` | Says whether two addresses are the same, with their ports. | `net.same_address(a, b)` |

## os

Operating system calls for files, directories, paths, arguments, environment, processes and exit.

A procedure that changes something gives a bool that says whether it worked. A call of `write_file`, `append_file`, `rename`, `copy_file` or `copy_tree` must use it, because without it a full disk loses data unseen. Those that make or remove files and folders, such as `remove_file`, can be called alone.

On WASI a program reaches files only through the folders that the host opened for it. A relative path starts at the folder `.`. An absolute path starts at the folder with the longest name that fits. In a browser there are no folders.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `exit` | Ends the program with an exit code; Linux keeps its low 8 bits, and a WASI host may refuse codes from 126 up. | `os.exit(0)` |
| `catch_stop` | Makes a request to stop (Ctrl+C, SIGTERM, a closed terminal) not end the program; gives false on WASI. A second request ends it. | `os.catch_stop()` |
| `stop_requested` | Says whether a request to stop came since `catch_stop`. | `os.stop_requested()` |
| `args` | Gives the words of the command line, the program's name first; do not free them. | `os.args()` |
| `command_line` | Joins words into a command line. | `os.command_line(w)` |
| `get_env` | Gives an environment variable's value and a bool. | `os.get_env("PATH")` |
| `set_env` | Sets an environment variable. Other threads can call `get_env` and `set_env` at the same time. | `os.set_env("JOY_README", "1")` |
| `read_file` | Reads a file's bytes and a bool. | `os.read_file("a.txt")` |
| `write_file` | Writes a string to a file. | `ok := os.write_file("a.txt", "x")` |
| `append_file` | Adds a string at the end of a file, or makes the file. | `ok := os.append_file("a.txt", "x")` |
| `write_handle` | Writes a string to a handle. | `os.write_handle(oh2, "x")` |
| `open_file` | Opens a file for reading. | `os.open_file("a.txt")` |
| `create_file` | Creates or empties a file for writing. | `os.create_file("a.txt")` |
| `open_append` | Opens or makes a file for writing at its end. | `os.open_append("a.txt")` |
| `open_read_write` | Opens or makes a file for reading and writing; its bytes stay. | `os.open_read_write("a.txt")` |
| `read_handle` | Reads bytes from a handle into a buffer: how many, 0 at the end, -1 for an error. | `os.read_handle(oh1, buffer)` |
| `SeekFrom` | Where `seek` counts from: `START`, `CURRENT` or `END`. | `from: os.SeekFrom = .END;` |
| `seek` | Moves the place in a file for the next read or write; gives the place and a bool. | `os.seek(oh1, 0)` |
| `flush_to_disk` | Waits until the bytes written to a file are on the disk. | `os.flush_to_disk(oh2)` |
| `copy_handle` | Writes what is left in one file to another. | `os.copy_handle(oh1, oh2)` |
| `close_file` | Closes a file handle. | `os.close_file(oh1)` |
| `FileInfo` | A file's `size`, the time of its last change `modified_ns`, and whether it `is_directory` or `read_only` (never on WASI). | `fi: os.FileInfo;` |
| `file_info` | Gives a file's FileInfo and a bool. | `os.file_info("a.txt")` |
| `make_writable` | Clears a file's read-only mark; always false on WASI. | `os.make_writable("a.txt")` |
| `make_read_only` | Sets a file's read-only mark; always false on WASI. | `os.make_read_only("a.txt")` |
| `exists` | Says whether a path exists. | `os.exists("a.txt")` |
| `is_directory` | Says whether a path is a directory. | `os.is_directory("a.txt")` |
| `remove_file` | Removes a file. | `os.remove_file("a.txt")` |
| `rename` | Gives a file or folder a new path on the same disk, and replaces a file there. | `ok := os.rename("a.txt", "b.txt")` |
| `copy_file` | Copies a file, and replaces a file at the new path. | `ok := os.copy_file("a.txt", "b.txt")` |
| `make_directory` | Makes a directory. | `os.make_directory("d")` |
| `remove_directory` | Removes an empty directory. | `os.remove_directory("d")` |
| `list_directory` | Lists a directory's names and a bool. | `os.list_directory("d")` |
| `make_directories` | Makes a folder and the missing ones above it. | `os.make_directories("d/e")` |
| `copy_tree` | Copies a folder with everything in it. Links to folders inside it are left out, but a link given as the folder itself is followed. A named pipe is left out, and the bool is then false. | `ok := os.copy_tree("d", "f")` |
| `remove_tree` | Deletes a file or a folder with everything in it. Of a link only the link goes. | `os.remove_tree("f")` |
| `list_tree` | Lists the paths of all files in a folder and those below it, sorted, and a bool. It goes through links as `copy_tree` does. | `os.list_tree("d")` |
| `needs_rebuild` | Says whether a file is missing, or older than one of the files that it is made from. | `os.needs_rebuild("a.txt", words)` |
| `current_directory` | Gives the current directory; always empty on WASI. | `os.current_directory()` |
| `is_separator` | Says whether a byte is a path separator: `\` or `/` on Windows, `/` on Linux and WASI. | `os.is_separator(#char "\\")` |
| `base_name` | Gives the last name of a path. | `os.base_name("C:\\a\\b.txt")` |
| `dir_name` | Gives a path without its last name. | `os.dir_name("C:\\a\\b.txt")` |
| `extension` | Gives a path's extension with its dot. | `os.extension("a.txt")` |
| `join` | Joins two path parts. | `os.join("a", "b")` |
| `ProcessResult` | What a process did: `started`, `exit_code` (-1 when it could not start), `timed_out`, `output`, `errors`, `wall_ns`, `cpu_ns` and `peak_memory`. | `pr: os.ProcessResult;` |
| `Command` | One process for `run_processes`: `words`, `input`, `directory`, `timeout_ms` and `show`. After `timeout_ms` milliseconds the process is killed, and so are those that it started. With 0 there is no limit. | `cmd: os.Command;` |
| `run_process` | Runs a program and gives its result and a bool. It also takes the other members of a `Command`, such as `timeout_ms = 5000`. On Linux a program that signal n ends has the exit code 128 + n. On WASI no program starts: the bool is false. With `show = true` it writes the command and lets the program use the terminal. On Windows a batch file (`.bat`, `.cmd`) gets each argument as plain text, in quotes if it needs them; it does not start when a word has a `"`, a `%` or a control character other than a tab, because `cmd.exe` cannot get them safely. No program starts when a word has a zero byte. | `os.run_process(words2)` |
| `run_processes` | Runs several programs and gives their results in order: some at a time, or as many as there are processors. On WASI none starts. | `os.run_processes(cmds, 4)` |
| `to_wide` | Converts UTF-8 to zero-terminated UTF-16. | `os.to_wide("a")` |
| `from_wide` | Converts UTF-16 to UTF-8. | `os.from_wide(wide, 1)` |
| `wide_count` | Counts UTF-16 units before the zero. | `os.wide_count(wide)` |

## random

Pseudo-random numbers: Mersenne Twister, seeded as Python's `random.Random(seed)` and giving the same numbers. For keys and passwords use `secure_bytes` and `secure_u64`, which nobody can guess.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `Random` | A generator's state. | `rg: random.Random;` |
| `make` | Gives a generator seeded with a number. | `random.make(7)` |
| `set_seed` | Seeds a generator again. | `random.set_seed(*rg, 7)` |
| `next_u32` | Gives the next 32 random bits. | `random.next_u32(*rg)` |
| `bits` | Gives 0 to 64 random bits, as Python's `getrandbits`. | `random.bits(*rg, 40)` |
| `below` | Gives a number from 0 to n - 1. | `random.below(*rg, 10)` |
| `range` | Gives a number from start to stop - 1, as `randrange`. | `random.range(*rg, 5, 10)` |
| `int_between` | Gives a number from a to b, both included, as `randint`. | `random.int_between(*rg, 1, 6)` |
| `next_f64` | Gives a float from 0 to 1, as `random()`. | `random.next_f64(*rg)` |
| `choice` | Gives one item of a slice. | `random.choice(*rg, words2)` |
| `shuffle` | Puts a slice's items in a random order. | `random.shuffle(*rg, words2)` |
| `secure_bytes` | Fills bytes with random numbers from the system, for keys and passwords. | `random.secure_bytes(key)` |
| `secure_u64` | Gives 64 random bits from the system. | `random.secure_u64()` |
| `free_random` | Gives a generator's state memory back. | `random.free_random(*rg)` |

## set

A set of items that keeps the order they were added.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `Set` | A set of items of one type. They are in `items`. | `s: set.Set(string);` |
| `add` | Adds an item and says whether it was new. | `set.add(*s, "x")` |
| `has` | Says whether an item is in the set. | `set.has(*s, "x")` |
| `find` | Gives an item's index, or -1. | `set.find(*s, "x")` |
| `remove` | Removes an item and says whether it was there. It keeps the order, which takes time for each item. | `set.remove(*s, "x")` |
| `remove_unordered` | The same, but the last item takes its place: fast in a set of any size. | `set.remove_unordered(*s, "x")` |
| `reset` | Makes a set empty, keeping its memory. | `set.reset(*s)` |
| `free_set` | Frees a set's memory. | `set.free_set(*s)` |
| `operator for` | Goes over the items of a set. | `for x in s { print("%\n", x); }` |

The items can be of the same types as the keys of a map. A string is not copied here either.

## simd

Vectors: many numbers in one operation. `#vector [4]f32` and the operators on it are part of the language (`../../docs/language/spec.md`, section 39). This module has what no operator does. The same program works on every system, with the vector instructions of its processor.

A comparison of two vectors gives a mask: a vector of unsigned integers, in which all bits of an element are set or none. In the examples `a` and `b` are `F32x4`, `s` and `t` are `S16x8`, and `u` is a `U8x16`.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `F32x4`, `F64x2` | Vectors of floats with 16 bytes. | `simd.F32x4{1, 2, 3, 4}` |
| `S8x16`, `S16x8`, `S32x4`, `S64x2` | Vectors of signed integers with 16 bytes. | `cast(simd.S32x4) 7` |
| `U8x16`, `U16x8`, `U32x4`, `U64x2` | Vectors of unsigned integers with 16 bytes. | `simd.U8x16{}` |
| `F32x8`, `F64x4` | Vectors of floats with 32 bytes. | `cast(simd.F32x8) 0.5` |
| `S8x32`, `S16x16`, `S32x8`, `S64x4` | Vectors of signed integers with 32 bytes. | `simd.S64x4{1, 2, 3, 4}` |
| `U8x32`, `U16x16`, `U32x8`, `U64x4` | Vectors of unsigned integers with 32 bytes. | `simd.U16x16{}` |
| `load` | Reads a vector from a slice, from an element up. | `simd.load(simd.F32x4, list, 8)` |
| `store` | Writes a vector to a slice, from an element up. | `simd.store(list, 8, a)` |
| `bits_as` | Gives the same bytes as another vector type. | `simd.bits_as(simd.U32x4, a)` |
| `min` | Takes the smaller number for each element. | `simd.min(a, b)` |
| `max` | Takes the larger number for each element. | `simd.max(a, b)` |
| `abs` | Takes away the sign of each element. | `simd.abs(a)` |
| `sqrt` | Gives the square root of each element, for floats. | `simd.sqrt(a)` |
| `multiply_add` | Gives `a * b + c` for each element of floats, rounded once. | `simd.multiply_add(a, a, b)` |
| `add_saturated` | Adds, and stops at the limits of the type, for 8 and 16 bits. | `simd.add_saturated(s, t)` |
| `sub_saturated` | Subtracts, and stops at the limits of the type. | `simd.sub_saturated(s, t)` |
| `select` | Takes the bits of `a` where the mask is set, else those of `b`. | `simd.select(a < b, a, b)` |
| `mask_bits` | Gives the top bit of each element as one integer. | `simd.mask_bits(a < b)` |
| `any` | Says whether the mask is set in an element. | `simd.any(a < b)` |
| `all` | Says whether the mask is set in all elements. | `simd.all(a < b)` |
| `sum` | Adds all elements: the upper half to the lower one until one is left. | `simd.sum(a)` |
| `shuffle` | Takes elements of two vectors by their places; fast when these are constant. | `simd.shuffle(a, b, simd.U32x4{0, 4, 1, 5})` |
| `lookup` | Takes a byte of a table of 16 for each element. | `simd.lookup(u, u)` |

## soa

A list of structs that keeps each member in an array of its own ("structure of arrays"). A loop that needs only one or two members of many items then loads nothing else, and can use vectors. Adding, reading and removing whole items takes longer than with `[..]T`, so use `[..]T` when a program mostly works with whole items.

A list needs a struct with one slice for each member. `columns` writes it, and `#insert` makes it part of the program:

```joy
soa :: #import "std/soa";

Particle :: struct { x: f32; speed: f32; alive: bool; }
#insert #run soa.columns("ParticleColumns", type_info(Particle));

main :: () -> s64 {
    all: soa.List(Particle, ParticleColumns);
    soa.add(*all, Particle{0, 1.5, true});
    for *x, i in all.x { x.* += all.speed[i]; }
    print("%\n", all.x[0]);
    soa.free_list(*all);
    return 0;
}
```

The member `x` of the items is the slice `all.x`, with one value for each item. A member with a name that the list itself has, such as `count`, is in `all.columns.count`.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `columns` | Gives the text of the struct with the slices. A third argument is the type as the program writes it, for one of another module. | `soa.columns("DateColumns", type_info(time.Date), "time.Date")` |
| `List` | A list of items of one type, with the struct that `columns` made. | `all: soa.List(Particle, ParticleColumns);` |
| `add` | Adds an item at the end. | `soa.add(*all, p)` |
| `get` | Gives an item. | `soa.get(*all, 3)` |
| `put` | Puts an item in the place of another one. | `soa.put(*all, 3, p)` |
| `remove` | Removes an item and keeps the order. | `soa.remove(*all, 3)` |
| `remove_unordered` | Removes an item and puts the last one in its place. | `soa.remove_unordered(*all, 3)` |
| `reserve` | Makes room for a number of items. | `soa.reserve(*all, 1000)` |
| `reset` | Makes a list empty, keeping its memory. | `soa.reset(*all)` |
| `free_list` | Frees a list's memory. | `soa.free_list(*all)` |
| `operator for` | Goes over the items; each is a copy. | `for p in all { print("%\n", p.x); }` |
| `each` | Gives a text once for each member of a struct, with its name for each `@`. It is there for `#insert`. | `soa.each(type_info(Particle), "sum += p.@;\n")` |
| `LINE` | The bytes of a line of the cache, 64. Each slice starts at such a line. | `cast(s64) all.x.data % soa.LINE` |

## sort

A stable sort for slices and arrays, and binary search. A sort of more than 16 items takes memory from `context.allocator` while it runs.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `sort` | Sorts in the default order. | `sort.sort(arr)` |
| `sort` (with less) | Sorts in the order of a less procedure. | `sort.sort(arr, greater)` |
| `search` | Binary search in the default order; gives index and bool. | `sort.search(arr, 2)` |
| `search` (with less) | Binary search in the order of less. | `sort.search(arr, 2, greater)` |

## str

Works on text as UTF-8 bytes: searching, splitting, builders, numbers and UTF-8.

Constants: `RUNE_ERROR`, `RUNE_MAX`.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `equal` | Says whether two strings have the same bytes. | `str.equal("a", "a")` |
| `compare` | Compares two strings by bytes: -1, 0 or 1. | `str.compare("a", "b")` |
| `starts_with` | Says whether a string starts with a prefix. | `str.starts_with("abc", "a")` |
| `ends_with` | Says whether a string ends with a suffix. | `str.ends_with("abc", "c")` |
| `find` | Gives the first index of sub, or -1. | `str.find("abc", "b")` |
| `find_from` | Gives the first index of sub at or after start. | `str.find_from("abab", "a", 1)` |
| `find_last` | Gives the last index of sub, or -1. | `str.find_last("abc", "c")` |
| `find_byte` | Gives the first index of a byte, or -1. | `str.find_byte("abc", #char "b")` |
| `contains` | Says whether sub is in a string. | `str.contains("abc", "b")` |
| `split` | Splits a string between places of a separator. | `str.split("a,b", ",")` |
| `is_space` | Says whether a byte is a space character. | `str.is_space(#char " ")` |
| `trim` | Removes spaces from both ends. | `str.trim(" a ")` |
| `trim_left` | Removes spaces from the start. | `str.trim_left(" a ")` |
| `trim_right` | Removes spaces from the end. | `str.trim_right(" a ")` |
| `join` | Puts strings together with a separator between them. | `str.join(parts, ", ")` |
| `replace` | Gives a string with every place of one text changed to another. | `str.replace("a-b", "-", "+")` |
| `to_upper` | Gives a string with its ASCII letters as capital letters. | `str.to_upper("abc")` |
| `to_lower` | Gives a string with its ASCII letters as small letters. | `str.to_lower("ABC")` |
| `copy` | Copies a string into new memory. | `str.copy("a")` |
| `from_c` | Gives the text at a pointer from C, up to its 0, with no copy. | `str.from_c(p)` |
| `to_c` | Copies a string into new memory, with a 0 after it for C. | `str.to_c("a")` |
| `Builder` | A string made in parts. What it has so far is in `bytes`. | `b: str.Builder;` |
| `append` | Adds a string to a builder. | `str.append(*b, "x")` |
| `append_byte` | Adds a byte to a builder. | `str.append_byte(*b, #char "x")` |
| `append_rune` | Adds a rune as UTF-8 to a builder. | `str.append_rune(*b, 0x41)` |
| `append_int` | Adds an s64 in a base to a builder. | `str.append_int(*b, -5)` |
| `append_u64` | Adds a u64 in a base to a builder. | `str.append_u64(*b, 5)` |
| `to_string` | Gives a builder's bytes as a string, with no copy: it is right until the builder changes. `str.copy` makes one that stays. | `str.to_string(*b)` |
| `reset` | Makes a builder empty, keeping its memory. | `str.reset(*b)` |
| `free_builder` | Frees a builder's memory. | `str.free_builder(*b)` |
| `to_f64` | Parses decimal text as an f64 and a bool. | `str.to_f64("1.5")` |
| `from_f64` | Writes an f64 as Python's repr writes it. | `str.from_f64(1.5)` |
| `append_f64` | Adds an f64 to a builder as from_f64 writes it. | `str.append_f64(*b, 1.5)` |
| `append_fixed` | Adds an f64 with a fixed count of decimals to a builder. | `str.append_fixed(*b, 2.5, 2)` |
| `to_u64` | Parses unsigned text in a base and a bool. | `str.to_u64("10")` |
| `to_int` | Parses signed text in a base and a bool. | `str.to_int("-10")` |
| `from_int` | Writes an s64 in a base as a string. | `str.from_int(42)` |
| `from_u64` | Writes a u64 in a base as a string. | `str.from_u64(42)` |
| `decode` | Decodes a rune at a byte index and its size. | `str.decode("a", 0)` |
| `decode_checked` | Decodes a rune and says whether it was valid. | `str.decode_checked("a", 0)` |
| `rune_size` | Gives a rune's size in UTF-8 bytes. | `str.rune_size(65)` |
| `encode` | Writes a rune as UTF-8 at a pointer. | `str.encode(65, p)` |
| `valid` | Says whether a string is valid UTF-8. | `str.valid("a")` |
| `rune_count` | Counts the runes in a string. | `str.rune_count("a")` |

## thread

Work that runs at the same time as the rest of the program. WASI has no threads.

Parameter: `THREAD_STACK` (8 MB), the bytes of the stack of each thread, in whole pages. The interpreter of `joyc run` has its own size.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `start` | Starts a thread that runs a procedure on some data. | `t, ok := thread.start(add_up, *job)` |
| `join` | Waits for the end of a thread and frees it. | `thread.join(t)` |
| `finished` | Tells whether the work of a thread has ended. | `thread.finished(t)` |
| `processors` | Gives how many threads can run at the same time. | `thread.processors()` |
| `Thread` | A thread that `start` gave. | `t: *thread.Thread;` |
| `Mutex` | A lock that one thread at a time has. A new one is free. | `m: thread.Mutex;` |
| `lock` | Waits until the lock is free and takes it. | `thread.lock(*m)` |
| `try_lock` | Takes the lock if it is free. | `thread.try_lock(*m)` |
| `unlock` | Gives the lock back. | `thread.unlock(*m)` |
| `Condition` | What threads wait on until another one signals. | `more: thread.Condition;` |
| `wait` | Unlocks, waits for a signal and locks again. | `thread.wait(*more, *m)` |
| `wait_for` | As `wait`, with a limit in milliseconds. | `thread.wait_for(*more, *m, 100)` |
| `signal` | Wakes one thread that waits. | `thread.signal(*more)` |
| `broadcast` | Wakes all threads that wait. | `thread.broadcast(*more)` |
| `Pool` | Threads that do many small jobs. | `p: thread.Pool;` |
| `pool_start` | Starts the threads of a pool, one for each processor. | `thread.pool_start(*p)` |
| `pool_add` | Adds a job: a procedure and its data. | `thread.pool_add(*p, shrink, *image)` |
| `pool_wait` | Waits until all jobs are done. | `thread.pool_wait(*p)` |
| `pool_stop` | Waits for the jobs, ends the threads and frees the pool. | `thread.pool_stop(*p)` |

## time

A monotonic clock, the wall clock, and UTC dates.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `monotonic_ns` | Gives nanoseconds on a clock that never goes back. | `time.monotonic_ns()` |
| `now_ns` | Gives nanoseconds since the Unix epoch by the wall clock. | `time.now_ns()` |
| `sleep_ms` | Waits a number of milliseconds. | `time.sleep_ms(1)` |
| `Date` | A date and time: `year`, `month`, `day`, `hour`, `minute`, `second`, `nanosecond`, and `offset`, the seconds that it is ahead of UTC. | `d: time.Date;` |
| `date_utc` | Gives the UTC date of nanoseconds since the epoch. | `time.date_utc(0)` |
| `date_local` | Gives the date in the time zone of the user; UTC on WASI. | `time.date_local(0)` |
| `date_ns` | Gives the nanoseconds since the epoch of a date and a bool. | `time.date_ns(d)` |
| `date_text` | Writes a date as RFC 3339 text. An offset with seconds, which that text cannot have, becomes one of whole minutes with the time of the same moment. | `time.date_text(d)` |
| `parse_date` | Reads a date from RFC 3339 text; gives the date and a bool. | `time.parse_date("2026-12-22T09:30:00Z")` |

## tls

Connections that nobody on the way can read or change, with TLS 1.2 or 1.3. `http` and `websocket` use this module for `https` and `wss`. The server must have a certificate for its name from somebody that the system trusts.

```
c, error := tls.connect("example.com", 443, 5000);
if error == .NONE {
    if tls.send(c, "GET / HTTP/1.0\r\nHost: example.com\r\n\r\n") == .NONE {
        n, problem := tls.receive(c, buffer);
    }
    tls.close(c);
}
```

A server loads its certificate and key once, and makes a TLS connection of each one that comes:

```
identity, error := tls.load_identity(certificates, key);
socket, from, problem := net.accept(listener);
c, failed := tls.accept(identity, socket, 5000);
if failed == .NONE {
    if tls.send(c, "Hello!") == .NONE { _ = tls.finish(c, 1000); }
    tls.close(c);
}
```

`accept` waits for the client, so call it in the thread that has the connection, not in the one that takes them all.

The system does the work: SChannel on Windows, OpenSSL 3 on Linux, and on macOS Network.framework for a client and LibreSSL for a server. TLS 1.3 needs Windows 11 or Windows Server 2022. The LibreSSL of macOS refuses a client that names more than 32 signature algorithms, as programs with OpenSSL 4.1 do. Browsers and the programs of macOS name fewer. A server has one certificate for all names, and does not ask clients for theirs.

- On Linux, a program with a client of `tls`, `http` or `websocket`, or with a server that has TLS, uses the C library. It looks for `libssl.so.3` at the first use, and gives the error `NOT_SUPPORTED` when it is not there.
- On WASI every call gives this error, and on macOS a client with `joyc run`: build the program there.
- On Windows the system keeps the key of a server in a file of the user until `free_identity`. When a program ends without it, the next `load_identity` of the same user deletes the file. The certificates between the own one and the root go to the store "Intermediate Certification Authorities" of the user, and stay there.
- A client does not find out that a certificate was revoked before its end.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `connect` | Connects to a server by its name, with a time limit in milliseconds; gives a connection and an error. The last argument can have own certificates to trust, as PEM text, in place of those of the system. | `c, error := tls.connect("localhost", 8443, 5000, roots)` |
| `load_identity` | Reads what a server shows its clients, as PEM text: its certificate, then those between it and the root, and the key, which has no password. Gives an identity and an error. | `i, error := tls.load_identity(certificates, key)` |
| `free_identity` | Frees an identity. Connections that have it can go on. | `tls.free_identity(i)` |
| `accept` | Makes a TLS connection of one that `net.accept` gave, with a time limit in milliseconds; gives a connection and an error. The socket belongs to it then, and is closed after an error. | `c, error := tls.accept(i, socket, 5000)` |
| `receive` | Receives bytes; gives how many and an error. 0 and no error is the end. An end that the other end did not announce is `RESET`. | `n, error := tls.receive(c, buffer)` |
| `send` | Sends all of a string. | `error := tls.send(c, "hello")` |
| `wait` | Waits until there is something to receive, at most some milliseconds; gives a bool. | `if tls.wait(c, 100) { }` |
| `finish` | Tells the other end that nothing more is sent, and waits until it has all bytes, at most some milliseconds; gives an error. | `error := tls.finish(c, 1000)` |
| `close` | Closes a connection and frees it. The other end can miss the last bytes without a `finish` before. | `tls.close(c)` |
| `Connection` | A connection. `socket` has its time limits, as in `net`. | `c.socket.timeout_ms = 5000;` |
| `Error` | Why a call failed: the errors of `net`, and `UNTRUSTED`, `EXPIRED`, `WRONG_NAME`, `BAD_TLS` and `BAD_CERTIFICATE`. | `if error == .EXPIRED { }` |
| `Identity` | The certificates and the key of a server. | `i: *tls.Identity;` |
| `error_text` | Gives an error as text for people. | `tls.error_text(error)` |

## websocket

Messages both ways over a connection that starts as HTTP: WebSockets (RFC 6455). Pings are sent and answered in `receive`. Messages go packed when both ends can do that. A URL with `wss` goes over TLS, as `https` does. On WASI every URL gives the error `NOT_SUPPORTED`.

```
ws, error := websocket.connect("ws://example.com/chat");
if error == .NONE {
    if websocket.send(ws, "Hello!") == .NONE {
        text, problem := websocket.receive(ws);
    }
    websocket.close(ws);
}
```

In a server the handler of `http` takes the connection, and has it until it returns:

```
echo :: (q: *http.Request, r: *http.Response, data: *u8) {
    ws, ok := websocket.accept(q, r);
    if !ok { return; }
    while true {
        text, error := websocket.receive(ws);
        if error != .NONE { break; }
        if websocket.send(ws, text, ws.binary) != .NONE { break; }
    }
    websocket.close(ws);
}
```

Each open WebSocket of a server has a thread, so `connections` of `http.Server` is the limit for them.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `connect` | Connects to a URL, with more headers, a time limit and own certificates to trust if given; gives a WebSocket and an error. | `ws, error := websocket.connect("ws://example.com/", *headers, 5000)` |
| `accept` | Takes the connection of a request, and gives a WebSocket and a bool. A page of another site gets the status 403, unless the last argument is true. | `ws, ok := websocket.accept(q, r)` |
| `receive` | Waits for a message, which is of use until the next call; gives an error too. `RESET` is the end. | `text, error := websocket.receive(ws)` |
| `send` | Sends a text, or bytes when the last argument is true. Several threads can send. | `error := websocket.send(ws, "hello")` |
| `close` | Ends a WebSocket, with a code and a reason if given, and frees it. | `websocket.close(ws, 4000, "too slow")` |
| `Socket` | One end of a WebSocket. It has the limits `timeout_ms`, `message_most` and `pack_from`. After a message it has `binary`, and at the end `close_code` and `close_reason`. | `ws.message_most = 1000;` |

## Runtime

Available to every program without an import.

| Procedure or type | What it does | Example |
| --- | --- | --- |
| `print` | Writes text to standard output, with a value in the place of each `%`. | `print("% of %\n", 1, 2)` |
| `assert` | Stops the program with a message when a condition is false. | `assert(n > 0, "n is positive")` |
| `log` | Writes a message through `context.logger`, to standard error if left as it is. | `log("started")` |
| `new` | Gives the address of a new value of a type, with the default values of its members, else zero. | `n := new(Node)` |
| `alloc` | Gives new memory with a size in bytes, all zero. An allocator that you write must give zeroed memory itself. | `p := alloc(100)` |
| `resize` | Gives a block another size, and its new address. | `p = resize(p, 100, 200)` |
| `free` | Gives memory back. | `free(p)` |
| `temp_alloc` | Gives temporary memory, which `reset_temp` takes back. | `p := temp_alloc(100)` |
| `reset_temp` | Takes back all temporary memory of this thread. The `#c_abi` procedures in a thread of `thread` have memory of their own, which only they take back. | `reset_temp()` |
| `array_add` | Adds an item at the end of a list, a `[..]T`. | `array_add(*list, 5)` |
| `array_reserve` | Makes room for a number of items. | `array_reserve(*list, 1000)` |
| `array_remove` | Takes an item out of a list, and keeps the order of the others. | `array_remove(*list, 0)` |
| `array_remove_unordered` | Takes an item out and puts the last one in its place, which is faster. | `array_remove_unordered(*list, 0)` |
| `array_reset` | Makes a list empty and keeps its memory. | `array_reset(*list)` |
| `array_free` | Makes a list empty and frees its memory. | `array_free(*list)` |
| `type_info` | Describes a type for a program that looks at types while it runs. | `type_info(Point)` |
| `Maybe` | A value that may be missing, with `value` and `ok`. | `m: Maybe(s64);` |
| `some` | Makes a Maybe that has a value. | `some(1)` |