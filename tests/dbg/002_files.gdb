# DBG-2 for 002_files.joy on Linux (run_dbg.joy, --target linux-x64): a
# breakpoint by line in a loaded file, three calls (the branch on line 6 is
# not taken in the first), frames from both files.
bp area.joy:4
run      area:area.joy:4 main:9
next     area:area.joy:5 main:9
next     area:area.joy:8 main:9
next     main:8
next     main:9
next     area:area.joy:4 main:9
next     area:area.joy:5 main:9
next     area:area.joy:6 main:9
next     area:area.joy:8 main:9
next     main:8
continue area:area.joy:4 main:9
next     area:area.joy:5 main:9
next     area:area.joy:6 main:9
next     area:area.joy:8 main:9
next     main:8
next     main:11
