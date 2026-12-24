# DBG-2 for 004_align.joy on Linux (run_dbg.joy, --target linux-x64): variables with #align.
bp 004_align.joy:15
bp 004_align.joy:21
run    sum:15 main:20
see info locals => k = 2 | p = {x = 6, y = 6} | q = 0x?
see print w => $1 = {a = 10, b = 20}
continue main:21
see info locals => w = {a = 10, b = 20}
see print total => $2 = 41
