# DBG-2 for 001_steps.joy on Linux (run_dbg.joy, --target linux-x64): a
# breakpoint in add, steps over its lines back to main, round the loop, and
# into add again through the breakpoint; then finish to the caller, twice,
# and step into a call. On x64 gdb stops in twice before its first statement.
bp 001_steps.joy:5
run      add:5 twice:11 main:18
next     add:6 twice:11 main:18
next     add:7 twice:11 main:18
next     twice:12 main:18
next     main:17
next     main:18
next     add:5 twice:11 main:18
next     add:6 twice:11 main:18
finish   twice:12 main:18
finish   main:18
next     main:17
next     main:18
delete   main:18
x64 step twice:10 main:18
step     twice:11 main:18
