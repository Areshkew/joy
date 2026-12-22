# Markut Port Specification

Source: tsoding/markut at 6a3e725 (MIT). Written from the program's behavior, not from its code.

Tests: 16

Copied test data: `chat-test.ytt` and `twitch-2846972015.csv` are the files `tests/chat-test.ytt` and `tests/twitch-2846972015.csv` from tsoding/markut at 6a3e725 (MIT), copied unchanged.

Notation: `<loc>` means the location string `file:line:column` described under Lexer. Diagnostics are message texts; the port prints each as one line (see The port's program). Rules marked "(port)" are decisions made only for this port.

## Lexer

Input is a byte string plus a file name string used only for locations. The lexer works on bytes, not code points.

### Source locations

A location has a file name, a 0-based `row`, and a 0-based column. The column is `cur - bol`, where `cur` is the byte offset of the current byte and `bol` is the byte offset just after the most recent LF (0x0A). Reading an LF increments `row` and sets `bol` to the offset after that LF. CR (0x0D) and all other bytes do not change `row`. The printed location is:

```
<file>:<row+1>:<column+1>
```

Thus lines and columns are 1-based, columns count bytes, and a token's location is the location of its first byte, captured after skipping whitespace/comments. The file name is exactly the path string passed to the evaluator; this port uses the relative paths `inputs/<name>` with forward slashes for main input files, and the include path string as written for included files.

### Whitespace and comments

- Whitespace skipped between tokens is the ASCII whitespace set: space, tab, LF, CR (and vertical tab/form feed if present).
- Before each token the lexer repeatedly: skips whitespace; if the current bytes start with `//`, consumes through the next LF inclusive (or to EOF) and repeats; if they start with `/*`, consumes bytes until the first following `*/` (consuming that `*/` too), or to EOF if there is none, and repeats. Block comments do not nest and unterminated block comments are not an error. Comments are recognized only here, between tokens.

### Tokens

| Token kind | Printed kind name | Exact syntax / text |
|---|---|---|
| EOF | `end of file` | No byte left. Text is empty. Location is EOF. |
| SYMBOL | `symbol` | Starts with ASCII letter `A-Z`, `a-z`, or `_`; continues with ASCII letters, digits, or `_`. Text is the source lexeme. |
| STRING | `string literal` | Single- or double-quoted literal; text is the decoded bytes without quotes (see below). Location is the opening quote. |
| BRACKET_OPEN | `open bracket` | `[` |
| BRACKET_CLOSE | `close bracket` | `]` |
| CURLY_OPEN | `open curly` | `{` |
| CURLY_CLOSE | `close curly` | `}` |
| PAREN_OPEN | `open paren` | `(` |
| PAREN_CLOSE | `close paren` | `)` |
| ELLIPSIS | `ellipsis` | `...` |
| ASTERISK | `asterisk` | `*` |
| TIMESTAMP | `timestamp` | Starts with a digit; continues with digits, `:`, `.`. Text is the source lexeme; value is parsed milliseconds. |
| DASH | `dash` | `-` |
| PLUS | `plus` | `+` |

Classification order at the current byte: whitespace/comments first; then digit -> TIMESTAMP; then letter or `_` -> SYMBOL; then `"` or `'` -> STRING; then the literal tokens in this order: `[`, `]`, `{`, `}`, `(`, `)`, `...`, `*`, `-`, `+`. A byte matching none of these is an error. Hence `/` alone is invalid, `.` alone is invalid, `..` fails at its first `.`, and `-` is never part of a timestamp token. A UTF-8 multibyte non-ASCII byte is not a letter/digit and is invalid outside a string/comment.

### Timestamps

The value is a signed 64-bit count of milliseconds. Parsing a TIMESTAMP token with text `T` and token-start location `L`:

1. Split `T` on `:`, preserving empty fields (including a trailing empty field).
2. If there are 3 fields: hours = field 0, minutes = field 1, seconds/milliseconds = field 2. If 2 fields: minutes = field 0, seconds/milliseconds = field 1 (hours 0). If 1 field: seconds/milliseconds = field 0 (hours and minutes 0). Any other count is error E7.
3. Hours and minutes fields must each be a non-empty sequence of ASCII digits; otherwise error E5 (hours) or E6 (minutes), quoting the offending field text. There is no range check (e.g. `99` minutes is accepted).
4. Parse the seconds/milliseconds field `S` by splitting on `.`, preserving empty fields:
   - 2 fields: seconds part must be a non-empty digit sequence, else error E3 quoting that part. For milliseconds, consider positions 0, 1, 2 of the second part in order: if the position exists, it must be an ASCII digit (else error E4 quoting the whole second part), and its digit contributes at that decimal position; if the position is beyond the end of the second part, its digit is 0. Characters after the third position are ignored completely (as the original). Thus `.4` is 400 ms, `.42` is 420 ms, `.420` is 420 ms, an empty second part is 0 ms, and `.4x` is an error while `.420x` is accepted as 420 ms.
   - 1 field: seconds part must be a non-empty digit sequence, else error E3; milliseconds 0.
   - Other counts: error E8 quoting `S`.
5. Value in milliseconds = `hours*3600000 + minutes*60000 + seconds*1000 + milliseconds`. All fields are non-negative digits; there is no range restriction (`1:99:69.999` is valid).

Examples: `0` = 0; `5` = 5000; `1:30` = 90000; `1:02:03.4` = 3723400; `1.` = 1000 (empty ms part allowed); `1::2` errors E6 with field `""`.

Timestamp errors (all use the TIMESTAMP token's start location `L`; every message text is `<L>: ERROR: ` followed by the listed text):

- E3: `invalid seconds "<part>"`
- E4: `invalid milliseconds "<part>"`
- E5: `invalid hours "<part>"`
- E6: `invalid minutes "<part>"`
- E7: `Unexpected amount of components in the timestamp (<count>): "<T>"`
- E8: `Unexpected amount of components in the seconds (<count>): "<S>"`

A lexer error aborts lexing/evaluation immediately; the failing token is not returned.

### Strings and escapes

On `"` or `'`, the lexer records the quote byte, consumes it, and collects decoded bytes until the matching quote. A raw LF inside the literal is allowed: it is copied into the value, increments `row`, and resets `bol`; raw CR and all other bytes are copied unchanged. Backslash escapes:

- `\0` -> byte 0x00
- `\n` -> byte 0x0A
- `\r` -> byte 0x0D
- `\\` -> byte 0x5C
- `\xHH` -> one byte from exactly two hexadecimal digits (`0-9`, `a-f`, `A-F`)
- `\<quote>` where `<quote>` is the same byte that opened this string -> that quote byte
- anything else after `\` -> error E2 at the location of the byte after `\` (that byte is not consumed); the message includes that byte as text.

The decoded content is the token's text; the token location is the opening quote. If EOF is reached after a backslash, error E1 at EOF. For a backslash followed by `x`: if EOF is reached before two digits, error E10 with `<i>` = number of digits already read (0 or 1); if the next byte is not a hex digit, error E9 at that byte (not consumed) with the byte between backticks. If EOF is reached before the closing quote, error E11. The location printed for E11 is the original's quirk (as the original): printed line = (value of `row` at EOF) + 1, and printed column = (`begin` + 1), where `begin` is the 0-based absolute byte offset of the first byte after the opening quote (i.e. opening-quote offset + 1), not a column and not the string's start. The quote in the message is the opening quote character.

### Lexer error messages

Each message has the form `<printed location>: ERROR: <text>`. `<loc>` below is the printed location at the moment of the error; `<char>` is the raw byte as a character.

- E1: `<loc>: ERROR: Unfinished escape sequence` - after backslash, at EOF.
- E2: `<loc>: ERROR: Unknown escape sequence starting with <char>` - at the byte after backslash, not consumed.
- E3-E8: timestamp errors listed above, at the token start.
- E9: `<loc>: ERROR: Expected hex digit, but got`, then one space, then the offending byte placed between two backtick characters (U+0060), as in ``but got `G` `` - at the offending byte after backslash-x, not consumed.
- E10: `<loc>: ERROR: Unfinished hexadecimal value of a byte. Expected 2 hex digits, but got <i>.` - at EOF while reading the two hex digits.
- E11: `<loc>: ERROR: Expected '<quote>' at the end of this string literal` - at EOF for an unterminated string, with the odd location rule above.
- E12: `<loc>: ERROR: Invalid token` - at the first unrecognized byte.

## Values, Types, Stacks, and State

The two value types that can be on the argument stack:

- STRING: arbitrary bytes (decoded string literal or produced by `concat`/`home`), plus a source location. Its text never includes the quotes; escapes are resolved at lexing. Direct evaluation of a STRING token pushes that token.
- TIMESTAMP: signed 64-bit milliseconds, a text field, and a source location. Direct evaluation of a TIMESTAMP token pushes that token (text = source lexeme). Timestamps produced by `+`/`-` have text `""` and location of the operator token. Arithmetic values can be negative.

Every pushed token carries a location. Literal tokens keep their own start location. A token produced by an operator/function uses that operator/function symbol's location. `dup` and `over` copy the existing token unchanged (including its old location). `swap` exchanges the two tokens unchanged. Errors report token locations as described.

Interpreter state (fresh per main input file):

- Argument stack: list of tokens, bottom first, initially empty. Shared across included files.
- Pending chapter stack: list of pending chapters, initially empty. Each pending chapter has `loc` = location of its timestamp token, `timestamp`, `label`.
- `input_path`: string, initially `""`; `input_path_log`: list of STRING tokens passed to successful `input` calls, in call order.
- `output_path`: `"output.mp4"` (not used in this port's output).
- `chat_log`: sorted, compressed list of chat message groups (each has `time_offset` in ms and a list of messages with `nickname`, `color`, `text`); initially empty. `chat_offset`: ms, initially 0. `chats_loaded`: integer, initially 0.
- `chunks`: list of defined chunks, initially empty. Each chunk records: `loc` (location of the `chunk` symbol token), `start`, `end`, `input_path` (copied from current `input_path` at definition time, possibly `""`), `chat_log` (copied groups from slicing current `chat_log` with start/end inclusive), `blur` false, `unfinished` false, `extra_out_flags` empty.
- `chunks_defined_for_current_input`: initially 0; set to 0 on successful `input`; incremented by 1 on each successful `chunk`.
- `chapters`: list of emitted chapters, initially empty. Each emitted chapter has `loc` (pending timestamp token location), `timestamp` (output-timeline ms), `label`.
- `cuts`: list of cut records, initially empty. A cut has `start_loc`, `start_offset`, `start_chunk`, `end_loc`, `end_offset`, `end_chunk`, `closed`.
- `chap_offset`: ms, initially 0; cumulative duration of successfully defined chunks (including later dropped ones).
- Option values, each absent initially and stored as a token when set: `video_codec`, `video_bitrate`, `audio_codec`, `audio_bitrate`. Storing keeps the argument token's text and location.
- `extra_out_flags`, `extra_in_flags`: lists of STRING tokens in call order, initially empty.
- Function table: the 28 case-sensitive symbols below. Any SYMBOL token not in the table is an unknown command error.

## Language Functions

Functions are listed in the original's registration order. Syntax is postfix: operands are pushed before the function symbol. A signature `<top> <below> --` means the first listed argument is popped first (from the top) as `args[0]`, the next as `args[1]`, and so on.

### Common type-check behavior

For a function with expected argument kinds `K[0], K[1], ...` (top first):

1. If the stack has fewer tokens than the number of expected kinds: emit `<func_loc>: ERROR: Expected <N> arguments but got <M>`, where `func_loc` is the function/operator symbol's location, `N` expected count, `M` current stack count. Nothing is popped.
2. Otherwise, for each expected kind in order: pop the top token. If its kind differs, emit `<arg_loc>: ERROR: Expected <expected_kind_name> but got <actual_kind_name>`, where `arg_loc` is the popped token's location and the names are the printed kind names from the Lexer table. Stop immediately; the already-popped tokens are not restored and remaining tokens stay on the stack.

On a failed check the caller also emits the specific "type check failed" message listed for that function/operator (except the four stack functions `dup`, `over`, `swap`, `drop`, which only have their own arity message). No type check succeeds with a non-STRING/non-TIMESTAMP value because evaluation never pushes other token kinds.

### Functions, in order

1. **home** - stack: `-- <home:String>`. Pushes a STRING token whose text is the process home directory and whose location is the `home` symbol location. Error: `<func_loc>: ERROR: could not get home folder` if the home directory is unavailable. (Port: the text is the environment's home directory; the tests only `drop` it, so its exact value is unobserved.)

2. **concat** - stack: `<a:String> <b:String> -- <a++b:String>` (pop top `b` as args[0], then `a` as args[1]; push text = `a` bytes followed by `b` bytes, location = function symbol location). Type check STRING, STRING. Errors: type-check messages plus `<func_loc>: ERROR: type check failed for concat`.

3. **include_if_exists** - stack: `<path:String> --`. Type check STRING. Evaluates the file named by the string's text (same interpreter state), as if included. If the file cannot be read: emit `<path_token_loc>: WARNING: could not read file "<path>"` and continue successfully (returns true; the path was already popped). If the file exists and evaluation fails, the error propagates and evaluation fails. Errors: type-check messages plus `<func_loc>: ERROR: type check failed for include_if_exists`.

4. **video_bitrate** - stack: `<bitrate:String> --`. Type check STRING. Records the popped token as `video_bitrate`. Error: `<func_loc>: ERROR: type check failed for video_bitrate`.

5. **outf** - stack: `<flag:String> --`. Type check STRING. Appends the popped token to `extra_out_flags`. Error: `<func_loc>: ERROR: type check failed for outf`.

6. **input** - stack: `<filePath:String> --`. Type check STRING. If the popped string is empty: emit `<path_token_loc>: ERROR: cannot set empty input path` (location of the string token) and fail. Otherwise set `input_path` to its text, append the token to `input_path_log`, set `chunks_defined_for_current_input = 0`. Errors: type-check messages plus `<func_loc>: ERROR: type check failed for input`.

7. **dup** - stack: `<a:any> -- <a:any> <a:any>`. Needs at least 1 token. Appends an unchanged copy of the top token (same location). Error if stack count < 1: `<func_loc>: Expected 1 arguments but got <count>` (no ERROR prefix).

8. **chapter** - stack: `<timestamp:Timestamp> <title:String> --`. Type check top STRING, below TIMESTAMP. Pops title (args[0]) and timestamp (args[1]); appends pending chapter `{loc = timestamp token location, timestamp = timestamp value, label = title text}` to the pending chapter stack. It is not added to emitted chapters until a later successful `chunk` includes it. Errors: type-check messages plus `<func_loc>: ERROR: type check failed for chapter`.

9. **chunk** - stack: `<start:Timestamp> <end:Timestamp> --`. Type check top TIMESTAMP (`end` = args[0]) and below TIMESTAMP (`start` = args[1]). Checks in this order:
   - if `start < 0`: emit `<start_loc>: ERROR: the start of the chunk is negative <ts(start)>` and fail.
   - if `end < 0`: emit `<end_loc>: ERROR: the end of the chunk is negative <ts(end)>` and fail.
   - if `start > end`: emit `<end_loc>: ERROR: the end of the chunk <ts(end)> is earlier than its start <ts(start)>` then `<start_loc>: NOTE: the start is located here` and fail.
   On success: append a new Chunk with `loc` = `chunk` symbol location, start/end values, `input_path` = current `input_path`, `chat_log` = copy of `slice_chat_log(current chat_log, start, end)` (inclusive, rules under Chat), blur/unfinished false, no extra flags. Then for each pending chapter in pending-stack order: if `chapter.timestamp < start` or `end < chapter.timestamp`, emit `<chapter_loc>: ERROR: the timestamp <ts(chapter.timestamp)> of chapter "<label>" is outside of the the current chunk` then `<start_loc>: NOTE: which starts at <ts(start)>` then `<end_loc>: NOTE: and ends at <ts(end)>` and fail (the chunk remains appended, pending stack unchanged, `chap_offset` not advanced; evaluation aborts). Otherwise append to emitted chapters `{loc = pending.loc, timestamp = pending.timestamp - start + chap_offset (using chap_offset before this chunk), label}`. After all pending chapters succeed: `chap_offset += end - start`, clear the pending chapter stack, increment `chunks_defined_for_current_input` by 1, succeed.
   Errors: type-check messages plus `<func_loc>: ERROR: type check failed for chunk`, and the check messages above.

10. **chat** - stack: `<path:String> --`. Type check STRING. Loads the CSV at the path text using the rules in Chat. On loader failure: emit whatever the loader emitted (none if file unreadable; an invalid timestamp message if applicable) and fail, leaving existing `chat_log`/`chat_offset`/`chats_loaded` unchanged. On success: replace `chat_log` with the loaded groups, set `chat_offset = 0`, increment `chats_loaded` by 1. Errors: `<func_loc>: ERROR: type check failed for chat`.

11. **chat_pin** - stack: `<video:Timestamp> <chat:Timestamp> --`. Checks happen in this order:
    - Before any type check: if `chats_loaded == 0`, emit ``<func_loc>: ERROR: chat pins should be applied after a `chat` command. Otherwise they are applied to nothing.`` and fail.
    - if `chunks_defined_for_current_input > 0`, emit ``<func_loc>: ERROR: chat pins should be applied before any `chunk` commands within a single `input`. This is due to `chunk` commands making copies of the chat slices that are not affected by the consequent chat pins`` and fail.
    - Type check top TIMESTAMP (`chat` = args[0]) and below TIMESTAMP (`video` = args[1]). On failure emit type-check messages plus `<func_loc>: ERROR: type check failed for chat_pin`.
    - if `video < 0`: emit `<video_loc>: ERROR: the video timestamp of the chat pin is negative <ts(video)>` and fail.
    - if `chat < 0`: emit `<chat_loc>: ERROR: the chat timestamp of the chat pin is negative <ts(chat)>` and fail.
    - If `chat_log` is non-empty, let `last = chat_log[last].time_offset`, `chat_t = chat.timestamp - chat_offset`, `delta = chat_t - video.timestamp`. Let `before = slice_chat_log(chat_log, 0, video.timestamp)` and `after = slice_chat_log(chat_log, chat_t, last)`. Subtract `delta` from every group's `time_offset` in `after`. Set `chat_offset += delta`. Replace `chat_log` with the groups of `before` followed by the shifted groups of `after`, preserving message order. This can drop groups strictly between video and chat timestamps and can duplicate groups when video is later than chat and intervals overlap (as the original). (If `chat_log` is empty nothing changes.) Succeed.

12. **no_chat** - stack: `--`. Empties `chat_log` and sets `chat_offset = 0`. Does not change `chats_loaded`. Never fails.

13. **cut** - stack: `<offset:Timestamp> --`. Type check TIMESTAMP. Appends one closed cut record: `start_loc = end_loc = cut symbol location`, `start_offset = end_offset = offset`, `start_chunk = chunks.count - 1`, `end_chunk = chunks.count`, `closed = true`. Error: `<func_loc>: ERROR: type check failed for cut`.

14. **unfinished** - stack: `--`. Marks the last chunk in `chunks` as unfinished. Error if there are no chunks: `<func_loc>: ERROR: no chunks defined for marking as unfinished`.

15. **blur** - stack: `--`. Marks the last chunk in `chunks` as blurred. Error if there are no chunks: `<func_loc>: ERROR: no chunks defined for a blur`.

16. **drop_chapter** - stack: `--`. If the pending chapter stack is non-empty, pop and discard its last pending chapter. Else if emitted `chapters` is non-empty, pop and discard its last emitted chapter. Else emit `<func_loc>: ERROR: no chapters defined for removal` and fail.

17. **drop_chunk** - stack: `--`. Removes the last chunk from `chunks` (does not change `chapters`, `chap_offset`, `chunks_defined_for_current_input`, or cuts; as the original). Error if `chunks` is empty: `<func_loc>: ERROR: no chunks defined for removal`.

18. **video_codec** - stack: `<codec:String> --`. Type check STRING. Records popped token as `video_codec`. Error: `<func_loc>: ERROR: type check failed for video_codec`.

19. **audio_codec** - stack: `<codec:String> --`. Type check STRING. Records popped token as `audio_codec`. Error: `<func_loc>: ERROR: type check failed for audio_codec`.

20. **audio_bitrate** - stack: `<bitrate:String> --`. Type check STRING. Records popped token as `audio_bitrate`. Error: `<func_loc>: ERROR: type check failed for audio_bitrate`.

21. **chunk_outf** - stack: `<flag:String> --`. First, before any type check: if `chunks` is empty, emit `<func_loc>: ERROR: no chunks defined to add extra output flag to` and fail. Then type check STRING; on failure emit `<func_loc>: ERROR: type check failed for chunk_outf`. Append popped token to the last chunk's `extra_out_flags`.

22. **inf** - stack: `<flag:String> --`. Type check STRING. Appends popped token to `extra_in_flags`. Error: `<func_loc>: ERROR: type check failed for inf`.

23. **over** - stack: `<a:any> <b:any> -- <a:any> <b:any> <a:any>` (copy the second token from the top onto the top, unchanged). Needs at least 2 tokens. Error if count < 2: `<func_loc>: Expected 2 arguments but got <count>`.

24. **swap** - stack: `<b:any> <a:any> -- <a:any> <b:any>` (exchange the top two tokens). Needs at least 2 tokens. Error if count < 2: `<func_loc>: Expected 2 arguments but got <count>`.

25. **drop** - stack: `<a:any> --`. Removes the top token. Error if count < 1: `<func_loc>: Expected 1 arguments but got <count>`.

26. **cut_end** - stack: `<end:Timestamp> --`. Type check TIMESTAMP; failure emits `<func_loc>: ERROR: type check failed for cut_end`. If `cuts` is empty: emit `<func_loc>: ERROR: no cuts to close` and fail. Let `prev` be the last cut; if `prev.closed`: emit `<func_loc>: ERROR: no cuts to close` then `<prev.end_loc>: NOTE: previous cut was closed here` and fail. Otherwise set `prev.closed = true`, `prev.end_loc = cut_end symbol location`, `prev.end_chunk = chunks.count`, `prev.end_offset = end value`; succeed.

27. **cut_start** - stack: `<start:Timestamp> --`. Type check TIMESTAMP; failure emits `<func_loc>: ERROR: type check failed for cut_start`. If `cuts` is non-empty and its last cut is not closed: emit `<func_loc>: ERROR: you are starting a new cut before closing the previous one` then `<prev.start_loc>: NOTE: the previous cut is started here` and fail. Otherwise append a new open cut record: `start_loc = cut_start symbol location`, `start_chunk = chunks.count - 1`, `start_offset = start value`, `end_loc`/`end_offset` zero/default, `end_chunk` 0, `closed = false`; succeed.

28. **include** - stack: `<path:String> --`. Type check STRING; failure emits `<func_loc>: ERROR: type check failed for include`. Evaluates the file named by the string text with the same state. If the file cannot be read: emit `<path_token_loc>: ERROR: could not read file "<path>"` and fail. If evaluation of the file fails, the failure propagates. Otherwise succeed.

## Evaluation

A fresh context starts with the defaults in Values, Types, Stacks, and State. (Port: the original `ctx_default` also evaluates `$HOME/.markut` before the input if that file exists; the port leaves this out because it depends on the machine's filesystem outside the port folder. `output_path` remains `"output.mp4"`.)

To evaluate a file's content, create a lexer over the bytes with the path string as file name, then repeatedly get the next token. A lexer failure aborts evaluation with the lexer's diagnostic. On EOF, evaluation of that file finishes successfully. Otherwise process the token:

- `-` (DASH): run the common type check with expected kinds TIMESTAMP, TIMESTAMP (top is args[0], below is args[1]). On failure also emit `<op_loc>: ERROR: type check failed for subtraction` (op_loc = DASH token location) and fail. On success push a TIMESTAMP token with value `args[1] - args[0]`, location op_loc.
- `+` (PLUS): same type check; on failure also emit `<op_loc>: ERROR: type check failed for addition` and fail. On success push TIMESTAMP `args[1] + args[0]`, location op_loc.
- STRING or TIMESTAMP literal token: push the token unchanged on the argument stack.
- SYMBOL: look up its text in the function table (exact case-sensitive). If absent emit `<symbol_loc>: ERROR: Unknown command <name>` and fail. Otherwise run the function; if it returns failure, stop and fail.
- Any other token kind: emit `<token_loc>: ERROR: Unexpected token <printed kind name>` and fail.

Included files (via `include`/`include_if_exists`) are evaluated immediately with the same context and stack; evaluation of the including file continues after the include if the included file succeeds. File paths for include/chat are resolved relative to the process current working directory (the port folder), not relative to the including file. The file name used in locations for an included file is the include path string exactly as written.

If a main input file itself cannot be read (not used by the supplied inputs), the port emits `ERROR: could not read file "<path>"` (no location prefix); this matches the original calling the file evaluator with no location. Only existing files are in `inputs/`.

### Finish checks

After the main file and all includes finish without an evaluation failure, the interpreter runs these checks in this order, collecting every diagnostic (a failed check does not stop later checks):

1. For each consecutive pair of emitted chapters `chapters[i]`, `chapters[i+1]`, for i = 0 .. count-2: `duration = chapters[i+1].timestamp - chapters[i].timestamp`. If `duration < 10000` (ms), emit
   `<chapters[i].loc>: ERROR: the chapter "<label>" has duration <ts(duration)> which is shorter than the minimal allowed YouTube chapter duration which is <ts(10000)> (See https://support.google.com/youtube/answer/9884579)`
   then
   `<chapters[i+1].loc>: NOTE: the chapter ends here`.
2. If there is at least one emitted chapter and `chapters[0].timestamp > 0`, emit
   `<chapters[0].loc>: ERROR: first chapter must start at 0:00:00 of the output video. But this one starts at <ts(chapters[0].timestamp)> (See https://support.google.com/youtube/answer/9884579)`.
3. If the argument stack is non-empty or the pending chapter stack is non-empty: for each token in the argument stack from bottom to top emit `<token.loc>: ERROR: unused argument`; then for each pending chapter in stack order emit `<pending.loc>: ERROR: unused chapter`.
4. For each cut in `cuts` in order with `closed == false`: emit `<cut.start_loc>: ERROR: unclosed cut`.

If any finish check failed, evaluation fails and no summary is printed. `<ts(...)>` is the millisecond timestamp format below (`00:00:10.000` for 10000).

### Diagnostics and exit behavior (port)

During evaluation and finish checks the interpreter appends message texts to a per-file diagnostic list in emission order. A diagnostic may contain two messages from one failed operation (for example a type check message followed by "type check failed"), each appended separately. The port prints each diagnostic on its own line, appending one LF if its text does not end with LF. If evaluation and finish checks succeed, any diagnostics emitted during evaluation (for example an `include_if_exists` warning) are printed first, then the summary is printed. The port exits with code 0 regardless of how many input files fail.

### Left out of the port (file/system tools)

The original's ffmpeg/rendering/file-management paths are not ported: `ffmpeg_cut_chunk`, `ffmpeg_concat_chunks`, `ffmpeg_fixup_input`, `ffmpeg_generate_concat_list`, the cut/chunk/final/watch/prune/fixup subcommands, and the ffmpeg argument builder's side effects run no ffmpeg and write no files. Only the pure `ffmpeg_args_to_cut_chunk` list is specified because the summary's chunk hash depends on it. `chunk_rendered` checks whether `chunks/<hash>.mp4` exists; the port does no filesystem check and treats every chunk as not rendered (as it would be in a clean folder), so check marks are always `[ ]` and Rendered Length is always `00:00:00.000`. The only files the port reads are its own markut inputs/include-helper, the copied CSV, and the copied `chat-test.ytt`.

## Summary

Integer formatting: `formatInt(n, minimum_digits=w, padding=c)` writes the non-negative decimal digits of n, left-padded with `c` to at least w digits (no padding if already >= w). Default padding is `0`. Summary uses zero padding for time fields and space padding (` `) for chunk/cut indices: index 0 becomes ` 0`, index 9 ` 9`, index 10 `10`, index 123 `123`.

`padEnd(s, w)` returns s unchanged if its byte/character length is >= w, else s followed by `w - len(s)` spaces (left-aligned).

Timestamp formats (millis is signed 64-bit; for negative values strip the sign, format the absolute value, and prefix `-`; zero has no sign):

- `ts(m)` = `[-]HH:MM:SS.mmm`, where absolute m decomposes as hours = floor(abs/3600000), minutes = floor(abs/60000) mod 60, seconds = floor(abs/1000) mod 60, ms = abs mod 1000. Hours use minimum 2 digits (more digits if >=100), minutes and seconds exactly 2 digits (values 0..59), ms exactly 3 zero-padded digits. Examples: 0 -> `00:00:00.000`, 10000 -> `00:00:10.000`, -690 -> `-00:00:00.690`, 3723400 -> `01:02:03.400`.
- `youtube_ts(m)` = `[-]HH:MM:SS` with the same decomposition and minimum 2 digits for hours, 2 for minutes/seconds, no milliseconds.
- `subrip_ts(m)` = `[-]HH:MM:SS,mmm` (used only by the original's SubRip chat output; the port main does not print it).
- `ffmpeg_secs(m)` = integer seconds `trunc(m/1000)` (toward zero) then `.` then zero-padded 3-digit remainder (`m - trunc(m/1000)*1000` for non-negative m). Examples: 690 -> `0.690`, 69420 -> `69.420`. Chunk times are non-negative.

### Location widths in summary

For a non-empty list of items with locations, `width` = maximum over items of `len(loc_string(item.loc)) + 1` (the extra 1 accounts for the colon appended to each location). For an empty list width is 0. Define `padloc(loc, width) = padEnd(loc_string(loc) + ":", width)`: the location string with a colon appended, then spaces appended on the right to reach `width` (shorter locations get spaces after the colon). Below, a template's single space after `<padloc>` is a literal space; there is one literal space between the padded location column and the next field. Option lines and some sections use `loc_string(loc)` directly without padding, as shown below.

### Exact summary text

The original's summary output, with no leading blank line and ending in a final LF:

```
>>> Main Output Parameters:
Video Codec:   <video_codec or libx264> (<Defined at <loc> | Default>)
Video Bitrate: <video_bitrate or 4000k> (<Defined at <loc> | Default>)
Audio Codec:   <audio_codec or aac> (<Defined at <loc> | Default>)
Audio Bitrate: <audio_bitrate or 300k> (<Defined at <loc> | Default>)

[if extra_in_flags non-empty:]
>>> Extra Input Parameters:
<flag lines>

[if extra_out_flags non-empty:]
>>> Extra Output Parameters:
<flag lines>

>>> Twitch Chat Logs (Detected by regex `^([0-9]+)-[0-9a-f\-]+\.mp4$`)
<input path lines>

>>> Cuts (<max(chunks.count-1, 0)>):
<cut rows>

>>> Chunks (<chunks.count>):
<chunk rows>

>>> YouTube Chapters (<chapters.count>):
<chapter rows>

>>> Length:
Rendered Length: <ts(rendered_length)>
Finished Length: <ts(finished_length)>
Full Length:     <ts(full_length)>
```

The bracketed `[if ...]` blocks above are explanatory, not printed; each non-empty section is separated as shown by the blank lines. Details:

- For each of the four option lines, labels are exactly `Video Codec:   `, `Video Bitrate: `, `Audio Codec:   `, `Audio Bitrate: ` (aligned to the same column). If the option is set, print its stored token text and ` (Defined at <loc_string(token.loc)>)`; if not set, print the default constant and ` (Default)`.
- Flag lines for Extra Input Parameters / Extra Output Parameters: width = max over those flags of `len(loc_string(token.loc)) + 1`; for each flag in call order print `<padEnd(loc_string(token.loc) + ":", width)> <token.text>` followed by LF. If a flag list is empty, its header and trailing blank line are not printed.
- Twitch header includes the regex text exactly as shown (inside backticks). Width = max over `input_path_log` tokens of `len(loc_string(loc)) + 1` (0 if empty). For each input token in call order, compute its video id: consume the longest leading prefix of ASCII digits as `id`; if the next character is not `-`, result is empty; otherwise skip `-`, consume characters while they are ASCII digit, lowercase `a-f`, or `-`; if the remaining suffix is not exactly `.mp4`, result is empty; otherwise result is `id` (empty id counts as no match). If result is non-empty print `<padloc> https://www.twitchchatdownloader.com/video/<id>` else `<padloc> NO MATCH`, then LF. Then one blank line.
- Cuts: header count is `max(chunks.count - 1, 0)`; the actual `cuts` list is NOT printed (as the original). Width uses chunk locations. For each chunk index i from 0 while `i < chunks.count - 1`, print `<padloc> Cut <spacePadded(i,2)> - <ts(cumulative_length_after_chunk_i)>`; cumulative length includes chunk i's duration. (Then blank line.)
- Chunks: width uses chunk locations. For each chunk index i in order, check mark is `[ ]` for the port (never `[x]`), hash is the first 11 characters of the chunk hash described below, and the row is `<padloc> <check_mark> <hash11> Chunk <spacePadded(i,2)> - <ts(chunk.start)> -> <ts(chunk.end)> (Duration: <ts(chunk.end - chunk.start)>)`. (Then blank line.)
- Chapters: width uses emitted chapter locations (`chapter.loc` is the timestamp token location of its `chapter` call). For each chapter in order: `<padloc> - <youtube_ts(timestamp)> - <label>`. (Then blank line.)
- Lengths: `full_length` = sum of all chunk durations; `finished_length` = sum of durations of chunks whose `unfinished` is false; `rendered_length` = sum of durations of rendered chunks = 0 for the port. Printed in that order with the exact labels above.

### Chunk hash

`chunk_hash(chunk, ctx)` is the lowercase 40-character hexadecimal SHA-1 of the bytes of the string formed by joining the ffmpeg argument list with a single LF (`\n`) between arguments and no trailing LF. The argument list, in order, is:

1. `-ss`, `ffmpeg_secs(chunk.start)`
2. each token's text in `extra_in_flags`, in call order
3. `-i`, `chunk.input_path`
4. `-c:v`, `video_codec` text if set else `libx264`
5. `-vb`, `video_bitrate` text if set else `4000k`
6. `-c:a`, `audio_codec` text if set else `aac`
7. `-ab`, `audio_bitrate` text if set else `300k`
8. `-t`, `ffmpeg_secs(chunk.end - chunk.start)`
9. if `chunk.blur` is true: `-vf`, `boxblur=50:5`
10. each token's text in `extra_out_flags`, in call order
11. each token's text in `chunk.extra_out_flags`, in call order

Example check: with default options, empty input path, zero duration, no flags/blur, the joined string is `-ss\n0.000\n-i\n\n-c:v\nlibx264\n-vb\n4000k\n-c:a\naac\n-ab\n300k\n-t\n0.000` and its SHA-1 is `9833988157cc9f49367297054c2ef2085b57c6cc`. The summary prints only the first 11 hex characters of this digest.

## Subtitles (ytt)

### Colors

A color is four bytes `(r, g, b, a)`. `parse_hex_color(hex)`:

- Empty string -> `(0,0,0,0)`.
- Copy the string; if its first character is `#`, remove that one character. Convert ASCII letters to uppercase. Other characters stay.
- Depending on the resulting length: 3 -> each of the three digits is doubled into one byte (`d*17`), alpha = 254; 4 -> three RGB digits doubled and alpha digit doubled; 6 -> pairs `RR GG BB`, alpha = 254; 8 -> pairs `RR GG BB AA`. Any other length -> `(0,0,0,0)` (all components zero-initialized).
- Each hex digit maps as `0-9` -> 0..9, `A-F` -> 10..15; any other character maps to 0. Bytes are taken modulo 256.
- `to_hex_string(color)` = `#` + two uppercase hex digits each of r, g, b; if `a != 254`, also append two uppercase hex digits of a (so 6 digits when opaque, 8 when alpha differs from 254). Examples: `(254,254,254,254)` -> `#FEFEFE`; `(254,254,254,0)` -> `#FEFEFE00`; `(0,0,0,254)` -> `#000000`; `#0000FF` parsed -> alpha 254 -> `#0000FF`.

### Default subtitle parameters

Used by the port main and tests:

- bold `false`, italic `false`, underline `false`
- foreground color `(254,254,254,254)` (`#FEFEFE`), background `(254,254,254,0)` (`#FEFEFE00`), edge `(0,0,0,254)` (`#000000`)
- edge type = 4 (SOFT_SHADOW; enum values from 0: NONE=0, HARD_SHADOW=1, BEVEL=2, GLOW_OUTLINE=3, SOFT_SHADOW=4)
- font style = 3 (enum values: DEFAULT=0, MONOSPACED=1, PROPORTIONAL=2, MONOSPACED_SANS=3, PROPORTIONAL_SANS=4, CASUAL=5, CURSIVE=6, SMALL_CAPITALS=7)
- font size percent = 0
- text alignment = 0 (LEFT; RIGHT=1, CENTER=2)
- horizontal margin = 71, vertical spacing = -1
- username separator = `": "`, max chars per line = 25, total display lines = 13

All lengths/slicing in the wrapping algorithm count Unicode code points (decoded UTF-8 scalar values), not bytes.

### Message wrapping

`wrap_message(username, separator, message, max_width=25) -> (username, lines)`:

1. `lines = []`; `available = max_width`.
2. If `len(username) > max_width` (code points): set `username = first max_width code points of username`; append `""` to `lines`. Else `available -= len(username)`.
3. If `len(separator) > available`: set `separator = first available code points of separator` (possibly empty). Append `separator` to `lines`; `available -= len(separator)`.
4. Split `message` into words by runs of whitespace (leading/trailing whitespace ignored; no quote handling; words are non-empty). Let `first_word = true` (means no message word has been placed yet in the whole message; it is set to false after the first word and never reset to true).
5. For each `word`:
   - `big = false`.
   - While `len(word) > max_width`:
     - `big = true`.
     - If `available < 2`: `available = max_width`; append `first available code points of word` as a new line in `lines`; `first_word = false`.
     - Else: if `not first_word`, append a single space to `lines[last]` and `available -= 1`; then append `first available code points of word` to `lines[last]`; `first_word = false`.
     - Remove the first `available` code points from the front of `word`; set `available = 0`.
   - If `big`: append remaining `word` as a new line; `available = max_width - len(word)`; `first_word = false`; continue to next word.
   - If `len(word) < available` (strictly less): if `not first_word`, append a single space to `lines[last]` and `available -= 1`; append `word` to `lines[last]`; `available -= len(word)`.
   - Else (`len(word) >= available`, including equal or available 0): append `word` as a new line; `available = max_width - len(word)`.
   - Set `first_word = false`.
6. Return the possibly truncated `username` and `lines`.

Note the initial separator line is always present, so `lines` is always non-empty for default separator. The first line contains username (rendered separately) plus the separator; its available width already excludes username and separator.

### Batches

Input messages have `(time_ms, user_name, color, message)` in order. With default parameters, capacity = total_display_lines = 13:

- Keep a ring buffer of Chat_Line entries with capacity 13 (oldest dropped when a 14th is added). A Chat_Line is either `(user = Some(name, color), text)` or `(user = None, text)`.
- For each message in input order:
  - `(uname, wrapped) = wrap_message(user_name, ": ", message, 25)`.
  - If `len(wrapped) == 0` continue (never happens with the default separator).
  - Add `(Some(uname, color), wrapped[0])` to the ring.
  - For each `wrapped[i]` with i >= 1, add `(None, wrapped[i])` to the ring.
  - If there is already at least one batch and the last batch's time equals this message's time, do NOT create a new batch (continue; the ring has already been updated, but the existing batch keeps its earlier line snapshot).
  - Otherwise append a batch `{time: message time, lines: snapshot of the ring in oldest-to-newest order}`.
- Batches therefore have strictly increasing times; later messages at the same time update the ring for future batches but do not appear in the snapshot of that timestamp's batch (as the original).

### XML generation

XML serialization rules (used by the writer and by the parser digest below): an element prints as `<name attrs>` + children + `</name>`, or `<name attrs/>` if it has zero child nodes (a text child, even an empty string, counts as a child so the open/close form is used). Attributes are sorted ascending by attribute name (byte lexicographic); each is printed as a single space, name, `=`, `"`, escaped value, `"`. Text and attribute values are escaped by replacing each of these characters: `"` -> `&quot;`, `&` -> `&amp;`, `'` -> `&apos;`, `<` -> `&lt;`, `>` -> `&gt;`. Other characters (including UTF-8, LF, ZWSP) are written raw. No XML declaration, indentation, or extra whitespace is added.

`generate_xml(batches, params)` with defaults:

1. Collect unique colors: start with `params.text_foreground_color`; then scan every batch's lines in order and, for each line with a user, add the user's color if not already present (color equality is the four bytes). Sort unique colors ascending by the string `to_hex_string(color)` compared bytewise lexicographically.
2. Root element `timedtext` with attribute `format="3"`. Its children in order: `head`, `body`.
3. For each sorted color in order, with `pen_index` starting 0, add to `head` a `pen` element (no children) with attributes:
   - `id` = decimal pen_index
   - `b` = `"1"` if bold else `"0"`; `i` = `"1"` if italic else `"0"`; `u` = `"1"` if underline else `"0"`
   - `fc` = `to_hex_string(color)`
   - `fo` = decimal of foreground color's `a` (254)
   - `bc` = `to_hex_string(background)` (`#FEFEFE00`)
   - `bo` = decimal of background's `a` (0)
   - `ec` = `to_hex_string(edge)` (`#000000`)
   - `et` = decimal edge type (4)
   - `fs` = decimal font style (3)
   - `sz` = decimal font size percent (0)
   Record mapping color -> its `id` string.
4. Add to `head` element `ws` (`id="1"`, `ju` = decimal alignment = `0`).
5. Add to `head` 13 `wp` elements for i = 0..12 (inclusive): attributes `id` = decimal i, `ap="0"`, `ah` = decimal horizontal margin (`71`), `av` = decimal `i * vertical_spacing` (with default -1: `0`, `-1`, ..., `-12`).
6. `default_pen` = id string of the foreground color. Let ZWSP be the single Unicode character U+200B (UTF-8 bytes E2 80 8B).
7. For each batch index bi from 0 through `batches.count - 2` inclusive (the last batch produces no paragraph), let `batch = batches[bi]`, `next = batches[bi+1]`. Duration `d = next.time - batch.time` in ms.
   - If `vertical_spacing == -1` (default): add to `body` a `p` element with attributes `t` = decimal batch.time, `d` = decimal duration, `wp="0"`, `ws="1"`, `p` = default_pen. Its children in order: a text node `""`; then for each line in batch.lines: if the line has a user, add element `s` with attribute `p` = that user's color id and one text child = escaped user name, followed by a raw text node ZWSP; then add element `s` with attribute `p` = default_pen and one text child = the line text; then add a raw text node LF (`\n`).
   - If `vertical_spacing != -1`: for each line at index idx in batch.lines add a separate `p` with attributes `t` = batch.time, `d` = duration, `wp` = decimal idx, `ws="1"`, `p` = default_pen. Its children: text `""`; if user line: `s` user (same as above) then ZWSP text; then `s` default pen with line text; then a final empty text node `""` (no newline).
8. Serialize the tree with the rules above; return the string. The result has no trailing newline.

In the port's pipeline, the CSV's groups/messages are flattened in group order and message order into messages `(time = group.time_offset, user_name = nickname, color = parse_hex_color(color), message = text)`, then `generate_batches` and `generate_xml` are run with default parameters. With the copied CSV and normalized line endings this produces exactly the copied `chat-test.ytt` content (normalized to LF), byte for byte (249862 UTF-8 bytes, SHA-1 `b15947a306640f6a684fc9f4de6f35b1db7acab7`).

### XML parsing and the subtitle result

The original has no parser for `.ytt` input; `tests/chat-test.ytt` in the original is the golden XML output generated from the Twitch CSV. For this port main, "parsing chat-test.ytt" means reading the copied file into an XML tree and printing the digest below. (Port.)

Input text handling: read the file bytes as UTF-8 and replace every CRLF (`\r\n`) byte pair with LF (`\n`) before parsing. (This converts the copied Windows-checkout CRLF file to the original generated content.)

Accepted input subset (sufficient for generated ytt files and the copied file): exactly one root element; no XML declaration, comments, CDATA, processing instructions, or DOCTYPE; element names and attribute names are ASCII non-whitespace characters other than `/`, `>`, `=`, and quotes; attributes are separated by whitespace and written `name="value"` with double quotes; an element is either self-closing `<name .../>` or has matching `<name ...>` ... `</name>`; content between tags is text (possibly empty between adjacent tags is not a node), with no raw `<`; the five named entities `&quot;`, `&amp;`, `&apos;`, `&lt;`, `&gt;` are decoded in attribute values and text (single pass, no numeric entities); all other bytes are literal text, preserved exactly including LF and ZWSP. A text node is each non-empty run of characters between tags (entities decoded inside it). Parsing yields a tree of elements with ordered attributes and ordered children (elements or text nodes). Parse errors outside this subset are unspecified; the port only needs valid generated files.

Digest printed for the parsed file (exact lines; static values shown are what the copied file yields):

```
=== chat-test.ytt ===
root=timedtext format="3"
elements=8286 attributes=10254 text_nodes=15650 text_chars=109295
counts=timedtext:1,head:1,pen:22,ws:1,wp:13,body:1,p:422,s:7825
canonical_sha1=b15947a306640f6a684fc9f4de6f35b1db7acab7
```

Definitions:

- `root=`: root element name, then for each root attribute in document order one space, attribute name, `=`, `"`, decoded value printed raw, `"`. For the copied file this is `root=timedtext format="3"`.
- `elements`: total number of elements in the tree (including root). `attributes`: total number of attributes over all elements. `text_nodes`: total number of text nodes. `text_chars`: total number of Unicode code points across all decoded text node values (LF and ZWSP count as one each; an astral character counts as one code point; the `&quot;` entity counts as one character).
- `counts=`: element names in order of first appearance during pre-order traversal (root, then each element's children in order), each as `name:count`, joined with commas and no spaces.
- `canonical_sha1`: lowercase hex SHA-1 of the UTF-8 bytes of the canonical serialization of the parsed tree. Canonical serialization is the XML serialization rules above (attributes sorted ascending by name, five-entity escaping of text and attribute values, self-closing when an element has zero children, no declaration/indentation, raw UTF-8/LF/ZWSP), applied to the parsed tree. For the copied file this canonical serialization equals the normalized file content; its byte length is 249862.

The port main also prints the generation result from the CSV under `=== generated from CSV ===` using the same values (`xml_bytes`, `xml_sha1`, `matches_chat_test=yes`); see The port's program.

## Chat (Twitch CSV, slicing, compressing)

### CSV loading

Input is the copied `twitch-2846972015.csv`. Read bytes, decode as UTF-8, normalize CRLF -> LF (port rule for the copied CRLF file; the original on LF input splits on LF directly). Split the normalized content on LF, preserving empty lines/fields. Process lines with 0-based index `i` from 0 upward:

1. If `i == 0` and the whole line equals exactly `time,user_name,user_color,message`, skip it (continue to next line). If line 0 differs (for example header with extra characters), it is treated as a data line.
2. If the line is empty (length 0), stop processing all remaining lines (the usual trailing newline produces an empty final line and stops).
3. Split the line into fields at the first three commas: `time_field` = bytes before the first comma (or the whole line if no comma); `nickname` = next field; `color` = next field; `text` = the remainder of the line after the third comma (may itself contain commas; if fewer than three commas the missing fields/remainder are empty). No trimming or CSV quoting rules are applied to these fields.
4. Parse `time_field` as an integer: optional leading `+` or `-`, then one or more ASCII digits, reading the integer prefix; any characters after that digit prefix are ignored (original does not check the remainder). If the field does not start with an optional sign and at least one digit: emit diagnostic `<path_as_written>:<i>: invalid timestamp` (path string as passed to the loader, `i` is the 0-based line index) and return failure. Otherwise `time_offset = seconds * 1000` (signed 64-bit).
5. Message `text` unquoting: if `len(text) >= 2` and its first byte is `"` and its last byte is `"`, remove exactly the first and last byte (inner quotes and doubled quotes are left as-is). This applies only to `text`.
6. Append a group `{time_offset, messages: [{nickname, color, text}]}`.

After reading all lines (or stopping at an empty line): stable-sort groups ascending by `time_offset` (equal timestamps keep file order). Then compress: build a result list; for each group in sorted order, if result is non-empty and the last result group has the same `time_offset`, append all of this group's messages to the last group's messages (preserving order); otherwise append the group as a new result group. Return the compressed list and success. A missing/unreadable file returns failure with no diagnostic (as original; the caller `chat` emits nothing more). Header plus no data yields an empty successful list.

With the copied CSV this produces 423 groups and 450 messages, first time 8000 ms, last time 10434000 ms.

### Slicing

`slice_chat_log(chat_log, start, end)` assumes sorted groups and is inclusive on both ends:

- `lower` = first index with `time_offset >= start` (scan from 0 while `time_offset < start`).
- `upper` = starting at `lower`, advance while `upper < count` and `time_offset <= end`.
- If `lower < count`, return the view of groups from `lower` with length `upper - lower` (may be 0 if the next timestamp is greater than `end`); if `lower == count`, return empty. Thus groups with `start <= time_offset <= end` are kept; start and end are inclusive.

This slice is used by `chunk` (copy result into chunk.chat_log) and by `chat_pin`.

### Chat output in the port main

After loading the CSV (using the loader above), the port prints the statistics line and four fixed inclusive millisecond ranges in the stated order (see The port's program for surrounding lines):

```
csv_groups=<len(groups)> csv_messages=<total messages> first_time=<groups[0].time_offset> last_time=<groups[-1].time_offset>
slice <start> <end>
groups=<G> messages=<M>
  group time=<time_offset> messages=<N>
    message nick=<nickname> color=<color> text="<escaped text>"
...
```

For each range, `groups`/`messages` count the groups and messages in `slice_chat_log(groups, start, end)`; for each group in slice order print the two-space-indented group line and four-space-indented message lines for each message in group order. `<escaped text>` escaping rule: backslash -> `\\`, double quote -> `\"`, LF -> `\n`, CR -> `\r`, tab -> `\t`; every other byte/character is written as-is in UTF-8. Nickname and color are printed raw UTF-8. If a slice has 0 groups, only the `slice` and `groups=0 messages=0` lines are printed.

The four fixed ranges, in order:

1. `8000` to `75000` (4 groups, 4 messages; includes first group at exact start boundary and a message with Unicode emoji and inner double quotes)
2. `387000` to `403000` (2 groups, 5 messages; two compressed multi-message groups, end boundary exact)
3. `10433000` to `10434000` (1 group, 1 message; last group at exact end boundary)
4. `1000` to `7000` (0 groups, 0 messages; slice before first message)

## The port's program

`main` runs in the port folder (`tests/ports/markut`, which contains `inputs/`, `chat-test.ytt`, and `twitch-2846972015.csv`). All paths below are relative to that working directory with forward slashes. It always exits with code 0.

Exact output structure, in order:

1. Print `=== inputs ===` followed by LF.
2. Enumerate files matching `inputs/*.markut` in ascending bytewise file-name order (names: `01-basic.markut` through `15-error-chapter-outside.markut`). Do not include `inputs/include-helper.inc` (not `.markut`). For each file `<name>`:
   - Print `=== inputs/<name> ===` followed by LF.
   - Create a fresh context and evaluate file `inputs/<name>` (path string exactly `inputs/<name>`); if evaluation succeeds, run the finish checks. Collect all emitted diagnostics and, only if evaluation and all finish checks succeeded, append the summary text. Print that result; if the result does not end with LF, append LF. Then print one blank line (an extra LF) after the block.
3. Parse the copied `chat-test.ytt` (normalized CRLF->LF) per the XML parser rules and print:
   ```
   === chat-test.ytt ===
   root=<...>
   elements=<...> attributes=<...> text_nodes=<...> text_chars=<...>
   counts=<...>
   canonical_sha1=<...>
   ```
   (each line followed by LF).
4. Load `twitch-2846972015.csv` per the CSV loader (normalized CRLF->LF). Using its flattened messages (group order, message order), run `generate_batches` and `generate_xml` with default parameters on the flattened messages, encode the XML string as UTF-8, and print:
   ```
   === generated from CSV ===
   xml_bytes=<byte length of generated UTF-8 XML> xml_sha1=<lowercase SHA-1 hex of generated UTF-8 XML> matches_chat_test=<yes if generated bytes equal the canonical serialization bytes of the parsed chat-test.ytt tree, else no>
   ```
   followed by LF.
5. Print the chat section:
   ```
   === twitch CSV ===
   csv_groups=<423> csv_messages=<450> first_time=<8000> last_time=<10434000>
   ```
   followed by the four slices described under Chat (each `slice <start> <end>` line, `groups=... messages=...` line, and group/message lines), each line ending in LF. The values in angle brackets are the actual computed values (the constants shown are what the copied data yields).

For the supplied inputs, files 01-05 succeed and print their summaries (01 basic, 02 stack/time/includes/cuts, 03 chat, 04 chapters/drops, 05 empty/defaults); files 06-15 fail and print their diagnostics instead of summaries (invalid token, unknown escape, timestamp components, unknown command, unexpected token, unterminated string with odd location, type-mismatch pair, empty input path, missing include, chapter outside chunk with notes). `include-helper.inc` is empty (comments only), so `include` and `include_if_exists` in file 02 succeed silently.
