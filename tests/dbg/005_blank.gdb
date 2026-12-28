# DBG-2 for 005_blank.joy on Linux (run_dbg.joy, --target linux-x64): no variable '_'.
bp 005_blank.joy:8
bp 005_blank.joy:16
run    third:8 main:15
see info args => c = 3
see info locals => d = 4
continue main:16
see info locals => a = 2 | b = 4
