# DBG-2 for 003_vars.joy on Linux (run_dbg.joy, --target linux-x64): the variables of big, whose parameter
# n is an address, of the two loops of loops, which both have an i, of loops
# after them and of main; the values of each type, and global variables.
bp 003_vars.joy:17
bp 003_vars.joy:26
bp 003_vars.joy:30
bp 003_vars.joy:33
run    big:17 main:51
see info locals => d = 9
see print n => $1 = {value = 5, next = 0x?, color = RED}
see print p => $2 = {x = 3, y = 4}
continue loops:26 main:52
see info locals => x = 0 | i = 0 | t = 0 | sum = 0
continue loops:26 main:52
see info locals => x = 1 | i = 1 | t = 1 | sum = 0
continue loops:26 main:52
continue loops:30 main:52
continue loops:30 main:52
see info locals => i = 1 | u = 41 | sum = 49
continue loops:33 main:52
see info locals => sum = 90
next   main:53
next   main:54
see print total => $3 = 90
see info locals => f = 1.5 | small = 65 'A' | flag = true | c = BLUE | pt = {x = 3, y = 4} | tail = {value = 9, next = 0x0, color = GREEN} | head = {value = 5, next = 0x?, color = RED} | copy = {x = 3, y = 4} | arr = {0, 1, 4} | shape = {tag = box, circle = 8.4879831653432862e-314, box = {x = 3, y = 4}} | number = {whole = 77, bits = {77, 0}} | call = 0x? <loops> | k = 102
see print number => $4 = {whole = 77, bits = {77, 0}}
see print head => $5 = {value = 5, next = 0x?, color = RED}
see print *head.next => $6 = {value = 9, next = 0x0, color = GREEN}
see print shape => $7 = {tag = box, circle = 8.4879831653432862e-314, box = {x = 3, y = 4}}
see print title => $8 = {data = 0x? "joy", count = 3}
see print call => $9 = (void (*)()) 0x? <loops>
