# rematch

Source: Lunatoid/Rematch at `2e8bb2a`, `tests/*.json` (MIT; 8 test files copied verbatim into this folder). Written from the repository's `README.md` (its syntax and flags tables), `create-test.js` (how the JSON tests were made), ECMAScript RegExp semantics and the test data itself, not from the Jai code.
Tests: 23

## Behavior

`compile(pattern: string) -> RxRegex` parses a pattern and compiles it to backtracking bytecode; `rx.ok` says whether it compiled and `rx.err` holds the message when it did not. `match_all(rx: *RxRegex, text: string) -> [..]RxMatch` gives every global match of the pattern in `text`. Flags are global and multiline (`gm`), as in the test files; a group can also switch `i`, `m` and `s` inline with `(?im-s:...)`.

The supported syntax is the README table: literals; `.` (any code point except a line terminator, unless `s`); classes `[abc]`, `[a-c]`, `[^...]`, `[^]`, class escapes and literals `\d \D \w \W \s \S \t \r \n \v \f \b \0 \cX \xHH \uHHHH \u{H...}`; `\u{...}` takes up to 6 hex digits and is a code point; capturing `(...)`, non-capturing `(?:...)`, named `(?<Name>...)`, inline flag groups `(?im-s:...)`; greedy and lazy quantifiers `* + ? {n} {n,} {n,m} {,m}` and their `?` forms; alternation `|`; backreferences `\N` and `\k<Name>` (a decimal escape larger than the number of capture groups falls back as in ECMAScript: legacy octal if it starts with 0-7, otherwise the digit literal, so `\2(a)` is not a reference and does not match "a"); assertions `^` and `$` (meaning start/end of input, or of a line under `m`), `\b`, `\B`, lookahead `(?=...)` `(?!...)`, lookbehind `(?<=...)` `(?<!...)`. Flags are baked into the compiled nodes: `i` folds ASCII letters (README behavior), `m` makes `^` and `$` line anchors, `s` makes `.` match line terminators. Lookbehind works by trying start positions from the current position back to 0 and requiring the body to end exactly at the current position: existence and captures are those of the matching body. Not implemented because the tests do not use them: Unicode property escapes, replace, named-group result APIs, streaming, limits, FOLD_GROUPS.

A capturing group records start and end positions in slots; unmatched groups stay `null` in the result. Captures inside a quantified atom are cleared at the start of each repetition, so only groups that took part in the last iteration keep captures (as ECMAScript does for `((a)|(b)|...)+`). Saves and clears are undone on backtracking.

**Global match loop.** For each pattern a single compiled regex runs over each input as the JSON tests were generated: starting from `lastIndex = 0`, find the leftmost match at or after `lastIndex` (unless the match is empty or anchored, it can end anywhere); record group 0 and all capture groups; if the match is non-empty set `lastIndex` to its end, and if it is empty set `lastIndex` to its end plus one unit. The next attempt happens only while `lastIndex` is less than the input length, so there is no extra empty match at the end of the input and no match loop on a zero-length input. The result is an array of matches, each an array of group strings or `null`.

**Text.** Test files are UTF-8 and JavaScript uses UTF-16 code units. This program decodes UTF-8 input and pattern bytes to Unicode code points and matches by code point; a match's capture text is sliced from the original UTF-8 bytes by code-point byte offsets and returned as UTF-8 bytes. This agrees with every test expectation, including the one astral input (`U+1FAE0`, matched by `\u{1FAE0}` as one code point as the test expects); the only other non-ASCII inputs are BMP characters. Character classes and case folding are ASCII-based as in the README; `\s` includes the ECMAScript whitespace set, `\w` is `[A-Za-z0-9_]`.

**JSON tests.** The program reads with std `json` (`json.parse`) the the 8 copied JSON files by relative name in this order: `1-simple-match.json`, `2-character-class.json`, `3-quantifiers.json`, `4-capture-groups.json`, `5-backreferences.json`, `6-assertions.json`, `7-disjunction.json`, `9-random.json`. Each file is an array of `{pattern, inputs: [{text, matches}]}` objects. For each input the engine's matches are compared with the expected value.

The copied JSON has one legacy inconsistency: six inputs, twelve capture cells, spell a capture group that did not take part as `""` instead of `null` (the README's old examples also use empty captures). ECMAScript and node give `null` there, and this engine produces `null`. The comparator accepts an expected `""` when the actual cell is `null` (a participating empty capture still compares as `""`); the six inputs are:
- `7-disjunction.json`, pattern `(foo)|(((bar)))`, inputs `"foo"` and `"bar"`;
- `9-random.json`, pattern `a(bc)?`, input `"ab ab"`;
- `9-random.json`, pattern `(?<=\$)\d+(\.\d{2})?`, input `"Price: $12.34 and $56"`;
- `9-random.json`, pattern `\d{1,3}(,\d{3})*`, inputs `"1,000 1000000 10,000,000"` and `"Numbers without commas 12345"`.

No input is skipped; all 528 inputs pass.

## Cases

23 `@test` procedures (run by `run_all` and `#run run_all();`) check small cases taken from the JSON files with the compact result text `matches` separated by `;`, captures by `|`, and `null` as `~`: simple literal; digit/space shorthands; `\uHHHH` escapes; class range, negated class, `[^]`, `[\W\w]`; greedy `{3}`, `{,3}`, lazy `+?`, lazy `*?`; capture and non-capturing groups; backreference and case-insensitive backreference; positive lookahead, negative lookahead with lookbehind; lookbehind with `\d+` and alternation `abc|def`; nested negative lookbehind; word boundaries; disjunction; and a multiline `^` anchor matching after a newline (pattern `^Hello`, input with two lines). The JSON files hold 528 inputs in total: 12, 32, 18, 8, 10, 21, 4 and 423 per file.

## Output

`main` runs `run_all`, then checks each JSON file in order and prints one line `<file>: <passed>/<total> inputs` (for example `9-random.json: 423/423 inputs`). For any failing input it prints the pattern, the input, both results and the expected-and-got JSON text. It prints `rematch: 528 tests passed` and returns 0 only when every input passed, otherwise returns 1. The exact all-pass output is in `expected.txt`.

## Reference

`ref/check_node.js` runs every pattern and input of the copied JSON files with node using the global match loop above and confirms 528/528 inputs agree with node. To compile for node it rewrites `{,m}` to `{0,m}` for the two patterns that use Rematch's open brace form, adds the `u` flag for the three patterns with `\u{...}` code point escapes, and counts the twelve legacy empty capture cells that correspond to node's `null`.
