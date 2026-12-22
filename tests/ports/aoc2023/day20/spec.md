# aoc2023 day 20: Pulse Propagation
Source: Advent of Code 2023, day 20 (puzzle by Eric Wastl; text not copied). Behavior written from the puzzle; input.txt made by gen.py; expected.txt made by ref.py.
Tests: 2

## Input
50 module-definition lines in `input.txt`. Each line is `source -> dest1, dest2, ...` (comma followed by a space). A source has one of these forms:
- `broadcaster` (no prefix): sends its received pulse unchanged to every destination.
- `%name`: a flip-flop, initially off.
- `&name`: a conjunction; its remembered pulse for each input module initially defaults to low.
Modules with no definition line (such as `output` or `rx`) are untyped destinations: they receive pulses and do nothing.
The input also has a button module (not listed) that sends one low pulse to `broadcaster` each time it is pushed.
Module names in `input.txt` use lowercase letters and digits except `broadcaster`, `fin`, `rx`. `rx` appears only as a destination of the conjunction `fin`.

## Part 1
When a module sends a pulse, it sends it to each destination in its list, in list order. Pulses are handled in FIFO order (all pulses sent earlier are handled before later ones; sending a pulse to several destinations appends all of them in order). Behavior when a module handles a pulse:
- Flip-flop `%`: a high pulse is ignored (sends nothing). A low pulse toggles it: if it was off it turns on and sends a high pulse to all destinations; if it was on it turns off and sends a low pulse to all destinations.
- Conjunction `&`: first update its memory for the source module to the received pulse type. If all its remembered inputs are high, it sends a low pulse to all destinations; otherwise it sends a high pulse.
- Broadcaster: sends the received pulse type to all destinations.
- Untyped: does nothing (but the pulse into it still counts as a sent pulse).
Each pulse sent counts, including the button's low pulse into `broadcaster` and pulses into untyped modules. Push the button 1000 times, waiting until all pulses from one push are handled before the next. Multiply the total number of low pulses sent by the total number of high pulses sent.

## Part 2
Part 2 was written from memory of the puzzle (its text is not public). Starting over from the initial module state, find the fewest number of button pushes needed for the untyped module `rx` to receive a single low pulse (wait for all pulses after each push). In `input.txt`, `rx` has the single input `fin`, a conjunction with four inputs. `broadcaster` drives four independent branches. Branch `a` is a chain of 7 flip-flops, branch `b` of 9, branch `c` of 11, branch `d` of 13: in each branch, each flip-flop feeds the branch conjunction and the next flip-flop, the branch conjunction feeds a single-input conjunction (inverter), and that inverter feeds `fin`. A chain of `k` flip-flops acts as a binary counter and its inverter sends a high pulse to `fin` exactly on button pushes congruent to `2^k - 1` modulo `2^k` (first high at push `2^k - 1`, then every `2^k` pushes), and sends low pulses on all other pushes. `fin` sends a low pulse to `rx` only when all four of its remembered inputs are high at the same time. Because the periods are powers of two, the first simultaneous high is at push `2^13 - 1 = 8191` (all four phases are the same, `-1` modulo each period). The answer fits in 64-bit integers.

## Examples

`example.txt` (Part 1 first example):
```
broadcaster -> p, q, r
%p -> q
%q -> mix
%r -> mix
&mix -> p
```
After 1000 pushes: 7500 low pulses and 4500 high pulses; Part 1 answer 33750000.

`example2.txt` (Part 1 second example):
```
broadcaster -> m
%m -> n, hub
%n -> o, hub
%o -> hub
&hub -> neg
&neg -> sink
```
After 1000 pushes: 5375 low pulses and 3375 high pulses; Part 1 answer 18140625. Neither example has an `rx` module, so Part 2 is only checked on `input.txt`.

## Output
Print exactly two lines, each ending in a newline:
```
day 20 part 1: <answer>
day 20 part 2: <answer>
```