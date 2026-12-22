# aoc2023 day 15: Lens Library

Source: Advent of Code 2023, day 15 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.

Tests: 2

## Input

One line: a comma-separated initialization sequence, followed by `\n`. No spaces, no empty steps, no trailing comma. Each step has the form `<label>-` or `<label>=<digit>`, where `<label>` is a non-empty string of lowercase ASCII letters `a`-`z` and `<digit>` is one character `1`-`9`. Ignore newline characters when parsing (`\r` and `\n` are not part of any step). Both parts use the same input.

## Part 1

Define `HASH(s)` for a string `s`: start `v = 0`. For each character of `s` in order, using its ASCII code `a`: set `v = (v + a) * 17 mod 256` (equivalently `v = ((v + a) * 17) % 256`). The result is in `0..255`. For example `HASH("HASH") = 52`.

Split the input into steps on `,` (after removing newline characters). Run `HASH` on each complete step string, including its `-`, `=`, and digit characters. Sum the hashes of all steps.

## Part 2

Part 2 was written from memory of the puzzle.

There are 256 boxes numbered `0` through `255`. Each box holds an ordered left-to-right list of lenses; each lens has a label and a focal length (a digit `1`-`9`). At most one lens with a given label exists in a box. Process the steps from left to right:

- `<label>-`: compute box `b = HASH(label)` from the label characters only. If that box contains a lens with this label, remove it; the lenses after it shift left, preserving their relative order. If it does not exist, the step does nothing.
- `<label>=<digit>`: compute box `b = HASH(label)` from the label characters only, and let `f` be the digit. If the box already contains a lens with this label, replace that lens's focal length with `f` without changing its position in the box. Otherwise append a new lens `(label, f)` at the right (end) of the box. Labels are distinct from each other after hashing into different boxes; within a box a lens is identified by its label.

After all steps, compute the focusing power: for each box `b` (`0..255`) and each lens at 1-based slot `s` from the left (`1..number of lenses in box`) with focal length `f`, add `(b + 1) * s * f`. Empty boxes and empty slots contribute 0. Results fit in signed 64-bit integers.

## Examples

`example.txt`:

```
asp=8,yak=3,jay=5,hen-,emu=9,asp=2,yak=7,owl=4,emu-,jay=6,fox=1,owl-,hen=5
```

Part 1 answer: 2394 (step hashes 233, 165, 182, 232, 173, 131, 233, 83, 148, 199, 139, 223, 253).

Part 2 answer: 4874.

## Output

Exactly two lines, each ending in `\n`:

```
day 15 part 1: <answer>
day 15 part 2: <answer>
```

`<answer>` is a decimal integer with no leading zeros or sign.
