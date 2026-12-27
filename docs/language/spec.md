# The Joy language

The rules of the Joy language, as numbered clauses. Each clause is one rule and names the tests that check it. Status: it holds the full language as `joyc` compiles it, and each milestone that changes the language changes it too.

## How to read this file

- A clause starts with its number in bold, such as **5.3**. It ends with `Tests:` and the paths of the tests that check it.
- A test is a `.joy` file in `tests/joy0/`, `tests/joy1/` or `tests/joy2/`. Its format is in `tests/joy0/README.md`. A test in `tests/joy2/` names its clauses on its second line, such as `// spec: 5.3, 5.4`.
- `tests/check_spec.joy` checks the links: every clause names a test, every named test exists, and every clause a `tests/joy2/` test names exists.
- "Joy-0 only" marks a rule of `joy0` that Joy-1 removes. `joy1` and `joyc` follow the Joy-1 rule.
- "Undefined" means the program may do anything. Tests never do these things.

## 1. Source text

**1.1** A source file is a sequence of bytes. Joy-0 and Joy-1 accept only tab (9), line feed (10), carriage return (13) and the printable ASCII bytes 32 to 126. Any other byte is a compile error, also inside a comment. Joy-2 also accepts UTF-8 characters inside comments and strings (30.9). Tests: `tests/joy0/130_err_bad_byte.joy`, `tests/joy2/reject/str_008_outside_text.joy`

**1.2** A line ends at a line feed. Outside a string, a carriage return counts as a space, so Windows line ends work. Tests: `tests/joy0/003_crlf_comments.joy`, `tests/joy0/052_cr_space.joy`

**1.3** A carriage return inside a string is a compile error. Tests: `tests/joy0/131_err_cr_in_string.joy`

**1.4** Lines are numbered from 1, and the error for a problem names the line where it is found. Tests: `tests/joy0/103_err_unknown_name.joy`, `tests/joy0/108_err_missing_return.joy`

## 2. Tokens

**2.1** Spaces, tabs, line ends and comments separate tokens. A `//` comment ends at the line end. Tests: `tests/joy0/003_crlf_comments.joy`

**2.2** A `/* */` comment can span lines and can nest: each `/*` needs its own `*/`. A comment that is not closed by the end of the file is a compile error. Tests: `tests/joy1/015_compound_comments.joy`, `tests/joy1/110_err_unclosed_comment.joy`

**2.3** A name is a letter or `_`, followed by letters, digits or `_`. Letters are `A` to `Z` and `a` to `z`. Tests: `tests/joy0/027_any_order.joy`, `tests/joy0/036_strings.joy`

**2.4** These keywords are not names: `if` `else` `while` `break` `continue` `return` `struct` `cast` `size_of` `true` `false` `null`, and in Joy-1 also `enum` `switch` `case` `defer` `for` `in`. Tests: `tests/joy0/150_err_keyword_name.joy`, `tests/joy1/010_enums_switch.joy`

**2.5** An integer literal is decimal digits, or `0x` and hex digits in either case. It has no `_` and no sign. A decimal literal does not start with `0`, unless it is `0`. Tests: `tests/joy0/004_int_literals.joy`, `tests/joy0/117_err_leading_zero.joy`

**2.6** An integer literal must fit in 64 bits, unsigned. Tests: `tests/joy0/004_int_literals.joy`, `tests/joy0/133_err_int_too_big.joy`

**2.7** A letter, digit or `_` right after a number is a compile error, as in `12ab` or `0X1F`. Tests: `tests/joy0/125_err_number_letter.joy`

**2.8** A float literal is digits, `.`, digits, and then an optional exponent: `e` or `E`, an optional sign, and digits. Digits are needed on both sides of the `.`, and an exponent needs the `.` part. Tests: `tests/joy1/003_float_literals.joy`, `tests/joy1/116_err_exponent_no_dot.joy`, `tests/joy1/126_err_float_no_digits.joy`

**2.9** A string literal is text between `"` and `"` on one line. Tests: `tests/joy0/036_strings.joy`, `tests/joy0/132_err_string_line_end.joy`

**2.10** The escapes in a string are `\n` (10), `\t` (9), `\r` (13), `\0` (0), `\\`, `\"`, and `\x` with exactly two hex digits. Any other `\` is a compile error. Tests: `tests/joy0/006_string_escapes.joy`, `tests/joy0/111_err_bad_escape.joy`

**2.11** A directive is `#` and a name, with no space between. Joy-0 has `#foreign`, `#library` and `#char`; Joy-1 adds `#load`, `#import` and `#all_cases`. Any other directive is a compile error. Tests: `tests/joy0/040_foreign_name_stderr.joy`, `tests/joy0/005_char_literals.joy`, `tests/joy1/016_modules.joy`, `tests/joy0/135_err_unknown_directive.joy`

**2.12** Punctuation is read as the longest match. The tokens of two or more characters are `::` `:=` `->` `==` `!=` `<=` `>=` `<<` `>>` `&&` `||` `.*`, and in Joy-1 also `..<` `..` `+=` `-=` `*=` `/=`, and `=>` (18.5). Tests: `tests/joy0/016_precedence.joy`, `tests/joy0/017_pointers.joy`, `tests/joy1/014_for.joy`, `tests/joy1/015_compound_comments.joy`

## 3. Declarations and names

The grammar, in EBNF: `{ x }` is zero or more, `[ x ]` is optional, `|` is or.

```ebnf
file        = { top_level } ;
top_level   = NAME "::" top_value
            | NAME ":" type [ "=" const_init ] ";"
            | NAME ":=" const_init ";"
            | "#load" STRING ";" ;
top_value   = procedure
            | "struct" "{" { NAME ":" type ";" } "}"
            | "enum" [ type ] "{" { NAME [ "::" const_expr ] ";" } "}"
            | "#library" STRING ";"
            | "#import" STRING ";"
            | const_expr ";" ;
procedure   = "(" [ param { "," param } ] ")" [ "->" type { "," type } ]
              ( block | "#foreign" NAME [ STRING ] ";" ) ;
param       = NAME ":" type ;
type        = NAME | NAME "." NAME | "*" type | "[" const_expr "]" type | "[" "]" type
            | "(" [ type { "," type } ] ")" [ "->" type ] ;
const_init  = const_expr | STRING | "null" | "true" | "false" ;
```

**3.1** A top-level name can be used before its declaration, in any file of the program. Tests: `tests/joy0/027_any_order.joy`, `tests/joy0/008_globals.joy`

**3.2** A local variable can be used from its declaration to the end of its block. Tests: `tests/joy0/026_else_if.joy`, `tests/joy0/147_err_block_scope.joy`

**3.3** A local may not have the name of any other visible name: a parameter, another local, a loop variable or a top-level name. Tests: `tests/joy0/101_err_shadow_param.joy`, `tests/joy0/102_err_shadow_global.joy`, `tests/joy1/117_err_shadow_loop_var.joy`

**3.4** Two parameters of one procedure may not have the same name. Tests: `tests/joy0/118_err_dup_param.joy`

**3.5** A name that is not declared is a compile error, for a variable and for a procedure. Tests: `tests/joy0/103_err_unknown_name.joy`, `tests/joy0/113_err_undeclared_proc.joy`

**3.6** The type names `s8` `s16` `s32` `s64` `u8` `u16` `u32` `u64` `f32` `f64` `bool` and `string` are reserved. No declaration may use them as its name. The name of a type that a later version of Joy adds is not reserved. As with `int` (30.7), a declaration of the name hides it. Tests: `tests/joy0/123_err_reserved_name.joy`, `tests/joy1/128_err_reserved_joy1_name.joy`, `tests/joy2/lang/024_int_float.joy`

**3.7** A program has exactly one `main`, declared as `main :: () -> s64`. Tests: `tests/joy0/114_err_two_mains.joy`, `tests/joy0/115_err_no_main.joy`, `tests/joy0/149_err_main_signature.joy`

**3.8** The value that `main` returns is the exit code of the process, modulo 2^32. Tests: `tests/joy0/002_exit_code.joy`, `tests/joy0/033_exit_code_large.joy`, `tests/joy0/034_exit_code_modulo.joy`

## 4. Modules

**4.1** `#load "file.joy";` adds that file to the current module. The path is relative to the file that has the `#load`. A file that cannot be read is a compile error. Tests: `tests/joy1/001_hello.joy`, `tests/joy1/118_err_missing_load.joy`

**4.2** Each file is loaded once, however many times it is named. Tests: `tests/joy1/016_modules.joy`

**4.3** `m :: #import "name";` makes the folder `name/` next to the current file a module, with every `.joy` file of that folder in name order. A module imported twice is one module. When that folder has no `.joy` file, joyc's library folder is used (27.1). A file whose name ends in `_windows.joy`, `_linux.joy`, `_macos.joy` or `_wasi.joy` is part of the module only in a build for that system (31.11); a file named by itself, in a `#load` or on the command line, is always read. Tests: `tests/joy1/016_modules.joy`, `tests/joyc/check_build.joy`

**4.4** The names of an imported module are written `m.name`. Every top-level name of a module is visible to importers. Two modules may use the same names. A name the module does not have is a compile error. Tests: `tests/joy1/016_modules.joy`, `tests/joy1/119_err_unknown_member.joy`

**4.5** Modules that import each other are a compile error. Tests: `tests/joy1/121_err_import_cycle.joy`

**4.6** The program is the module of the files given to the compiler, and all modules they import. Tests: `tests/joy1/016_modules.joy`

**4.7** `#param NAME :: value;` at top level declares a constant that is a parameter of its module: a program can give it another value (4.8). Without one it has the value written there. In the module and outside, it is used like every constant, also in an `#if`, an array size and other constants. Only a constant can have `#param` (E0208). Tests: `tests/joy2/lang/060_module_param.joy`, `tests/joy2/lang/061_module_param_default.joy`, `tests/joy2/reject/lang_077_param_no_constant.joy`

**4.8** `m :: #import "name" (NAME = value, ...);` imports the module and gives its parameters values. A value is a constant expression, or an expression that runs at compile time as with `#run` (22). It is checked where the import is, and it must have the type of the parameter's own value. An integer goes to a float, and `.NAME` to an enum; a parameter that is a type takes a type. The module stays one module (4.3), with these values for every module that imports it. So only an import in the module of the program's files (4.6) can give values, and each parameter gets at most one (E0561). A name that is not a parameter is an error (E0560), and so is one that the module does not have (E0407). Tests: `tests/joy2/lang/060_module_param.joy`, `tests/joy2/reject/lang_070_param_not_one.joy`, `tests/joy2/reject/lang_071_param_unknown.joy`, `tests/joy2/reject/lang_072_param_type.joy`, `tests/joy2/reject/lang_073_param_twice.joy`, `tests/joy2/reject/lang_074_param_in_module.joy`, `tests/joy2/reject/lang_075_param_cycle.joy`, `tests/joy2/reject/lang_076_param_not_type.joy`

## 5. Types

**5.1** The integer types and their sizes in bytes are `s8` and `u8` (1), `s16` and `u16` (2), `s32` and `u32` (4), `s64` and `u64` (8). Signed types hold -2^(n-1) to 2^(n-1)-1 and unsigned types 0 to 2^n-1, for n bits. The alignment of each is its size. Tests: `tests/joy0/041_size_of.joy`, `tests/joy1/002_int_widths.joy`

**5.2** `bool` is 1 byte and holds `false` (0) or `true` (1). It can be stored in variables, members, array elements, parameters and return values. Tests: `tests/joy0/039_bool_storage.joy`

**5.3** `f32` and `f64` are IEEE 754 binary floats of 4 and 8 bytes. Tests: `tests/joy1/003_float_literals.joy`, `tests/joy1/004_float_arith.joy`

**5.4** `*T` is a pointer to a `T`: 8 bytes, an address or `null` (0). Tests: `tests/joy0/017_pointers.joy`

**5.5** `[N]T` is a fixed array of N elements, with N a constant from 1 to 2^31-1. Its size is N times the size of `T`, and its alignment is that of `T`. Tests: `tests/joy0/020_arrays.joy`, `tests/joy0/041_size_of.joy`, `tests/joy0/151_err_array_count_big.joy`

**5.6** A struct has at least one member. Members are placed in order, each at the next offset that is a multiple of its alignment, and the size is rounded up to the largest member alignment. This is the C layout. `#align` gives more alignment (29.17). Tests: `tests/joy0/021_struct_layout.joy`, `tests/joy0/124_err_empty_struct.joy`

**5.7** Memory is little endian: the lowest byte of a value is at its lowest address. Tests: `tests/joy0/018_byte_order.joy`

**5.8** `size_of(T)` is the size of type `T` in bytes, as a constant. It can be used in a constant and in a type. Tests: `tests/joy0/041_size_of.joy`, `tests/joy0/007_constants.joy`

**5.9** A type has at most 2^31-1 bytes (2,147,483,647); a bigger one is a compile error. It is reported at an array type that is too big, at the struct member that ends past the limit, or at the struct when rounding its size passes the limit. Tests: `tests/joy0/152_err_array_too_big.joy`, `tests/joy0/153_err_member_too_big.joy`, `tests/joy0/154_err_struct_too_big.joy`

## 6. Constants

**6.1** `N :: const_expr;` declares an integer constant. It has no address, and its type comes from where it is used, as for a literal. Tests: `tests/joy0/007_constants.joy`, `tests/joy0/045_typed_literals.joy`

**6.2** A constant expression is made only of integer literals, `#char`, names of integer constants, `size_of`, parentheses, and the operators `|` `^` `&` `<<` `>>` `+` `-` `*` `/` `%`, prefix `-` and `~`. Tests: `tests/joy0/007_constants.joy`, `tests/joy0/047_const_exact.joy`

**6.3** The compiler computes a constant with exact integers, with no wrapping. `/` truncates toward zero, `%` has the sign of the left side, and `>>` is arithmetic. Tests: `tests/joy0/047_const_exact.joy`

**6.4** A negative shift count in a constant, or a result outside -2^63 to 2^64-1, is a compile error. Tests: `tests/joy0/128_err_const_neg_shift.joy`

**6.5** The value of a constant must fit the type it gets, or it is a compile error. This holds for locals, globals and every other place. Tests: `tests/joy0/105_err_literal_too_big.joy`, `tests/joy0/119_err_u32_neg_local.joy`, `tests/joy0/120_err_u32_neg_global.joy`, `tests/joy0/129_err_const_other_operand.joy`

**6.6** `#char "a"` is an integer constant with the value of that byte. Its string holds exactly one character or one escape. Tests: `tests/joy0/005_char_literals.joy`, `tests/joy0/049_char_int.joy`, `tests/joy0/134_err_char_two.joy`

**6.7** `NAME :: "text";` declares a string constant: it is `NAME :: #run "text";` (22.1, 22.5), a value of type `string`. A value that starts with `true`, `false`, a float literal, or `-` and a float literal is a `#run` in the same way: `NAME :: true;` has type `bool`, and `NAME :: -1.5;` has type `f64`. Tests: `tests/joy2/lang/036_string_const.joy`, `tests/joy2/lang/060_module_param.joy`, `tests/joy2/lang/061_module_param_default.joy`

## 7. Typing rules

**7.1** A constant and `null` take the type that the context expects. With no expected type, an integer constant is an `s64`. Tests: `tests/joy0/045_typed_literals.joy`, `tests/joy0/055_infer_s64.joy`

**7.2** In a binary operator with a typed side and a constant side, the constant takes the type of the other side. Tests: `tests/joy0/048_const_left.joy`, `tests/joy0/129_err_const_other_operand.joy`

**7.3** The shift count never gives its type to the other side. In `1 << n`, the `1` takes the expected type, or `s64`. Tests: `tests/joy0/010_shifts.joy`

**7.4** There are no implicit conversions between types: `s64 + u8` is a compile error. Tests: `tests/joy0/104_err_type_mismatch.joy`, `tests/joy1/109_err_float_to_int.joy`

**7.5** `x := e;` declares `x` with the type of `e`. `e` must have a type of its own, so `x := null;` is a compile error. Tests: `tests/joy0/055_infer_s64.joy`, `tests/joy0/121_err_infer_null.joy`

**7.6** Joy-0 only: `x := "text";` is a compile error. In Joy-1 it declares a `string` (clause 13.3). Tests: `tests/joy0/122_err_infer_string.joy`, `tests/joy1/005_slices.joy`

**7.7** `cast(T) x` converts integer to integer: to a wider type it sign-extends a signed source and zero-extends an unsigned one; to a narrower type it keeps the low bytes. Tests: `tests/joy0/012_casts.joy`, `tests/joy1/002_int_widths.joy`

**7.8** `cast` also converts pointer to pointer, pointer to `s64`, `s64` to pointer, `bool` to an integer (0 or 1), and an enum to and from an integer. Any other cast is a compile error. Tests: `tests/joy0/012_casts.joy`, `tests/joy0/017_pointers.joy`, `tests/joy1/010_enums_switch.joy`, `tests/joy0/146_err_cast_kind.joy`

**7.9** In `cast(T) x`, a constant `x` is an `s64`. `null` is not allowed inside a cast. Tests: `tests/joy0/057_cast_const.joy`, `tests/joy0/127_err_cast_null.joy`

**7.10** A string literal may appear where a `*u8` is expected; it is the address of its bytes, followed by a 0 byte. The bytes are read-only. In Joy-1 it may also appear where a `string` is expected (clause 13.3); anywhere else it is a compile error. Tests: `tests/joy0/036_strings.joy`, `tests/joy0/110_err_string_not_ptr.joy`

**7.11** The condition of `if` and `while` must be a `bool`. Tests: `tests/joy0/106_err_if_not_bool.joy`

## 8. Expressions

Binding powers, lowest first. All binary operators group to the left.

| Level | Operators |
|---|---|
| 1 | `\|\|` |
| 2 | `&&` |
| 3 | `==` `!=` `<` `<=` `>` `>=` |
| 5 | `\|` `^` |
| 6 | `&` |
| 7 | `<<` `>>` |
| 8 | `+` `-` |
| 9 | `*` `/` `%` |
| 10 (prefix) | `-` `~` `!` `*` (address of), `cast(T)` |
| 11 (postfix) | call `f(a)`, index `a[i]`, slice `a[lo..<hi]`, member `a.b`, dereference `p.*` |

**8.1** Operators bind and group as the table shows. Tests: `tests/joy0/016_precedence.joy`, `tests/joy0/013_bool_ops.joy`

**8.2** `||` and `&&` take `bool` values and give a `bool`. The right side runs only when the left side does not decide the result. Tests: `tests/joy0/013_bool_ops.joy`, `tests/joy0/014_short_circuit.joy`

**8.3** `==` and `!=` compare two values of the same integer, float, `bool`, enum, pointer or procedure type. `<` `<=` `>` `>=` compare two integers or two floats of the same type. Tests: `tests/joy0/015_comparisons.joy`, `tests/joy0/136_err_pointer_order.joy`, `tests/joy1/013_proc_pointers.joy`

**8.4** Comparisons do not chain: `a < b < c` is a compile error. Tests: `tests/joy0/107_err_chained_compare.joy`

**8.5** `|` `^` `&` take two values of the same integer type and give that type. Prefix `~` flips the bits of an integer. Tests: `tests/joy0/042_bitwise.joy`

**8.6** `<<` and `>>` take an integer on the left and a count of any integer type, and give the left type. Tests: `tests/joy0/010_shifts.joy`

**8.7** `+` `-` `*` `/` take two values of the same integer or float type and give that type. `%` takes integers only. Prefix `-` negates an integer or a float. A struct can have operators of its own (28.15). Tests: `tests/joy0/009_int_wrap.joy`, `tests/joy1/004_float_arith.joy`, `tests/joy2/lang/070_divide_const.joy`, `tests/joy0/138_err_bool_arith.joy`, `tests/joy1/101_err_float_rem.joy`

**8.8** Prefix `!` takes a `bool` and gives a `bool`. Tests: `tests/joy0/013_bool_ops.joy`, `tests/joy0/137_err_not_on_int.joy`

**8.9** `*x` gives the address of a variable, parameter, member, array element, pointer element `p[i]` or dereference `p.*`. Its type is `*T`. The address of a local variable or a parameter may be used only until its procedure returns. So some returns are errors (E0554) when `x` is a local, a parameter, a member or element of one, or a value that is not a place. These are a `return` of `*x`, of a slice `x[a..<b]` of a fixed array `x`, or of a fixed array `x` where the result is a slice. 31.9 checks the other ways at run time. Tests: `tests/joy0/017_pointers.joy`, `tests/joy0/050_addr_of_elem_deref.joy`, `tests/joy0/143_err_addr_of_value.joy`, `tests/joy2/reject/lang_042_return_address.joy`, `tests/joy2/reject/lang_043_return_array_slice.joy`, `tests/joy2/reject/lang_044_return_slicing.joy`, `tests/joy2/reject/lang_045_return_member_address.joy`, `tests/joy2/lang/069_dead_code.joy`

**8.10** `p.*` is the `T` that the pointer `p` points to. It needs a pointer. Tests: `tests/joy0/017_pointers.joy`, `tests/joy0/144_err_deref_value.joy`

**8.11** `a.b` names member `b` of a struct, or of the struct a pointer points to: one level of pointer is followed. Tests: `tests/joy0/022_struct_fields.joy`

**8.12** `a[i]` indexes a fixed array, a slice or a pointer, with an index of any integer type. On a pointer, `p[i]` is the `T` at address `p + i * size_of(T)`. There is no other pointer arithmetic. Tests: `tests/joy0/019_pointer_index.joy`, `tests/joy0/020_arrays.joy`, `tests/joy1/005_slices.joy`

**8.13** A call evaluates its arguments left to right, and the number of arguments must match the procedure. Tests: `tests/joy0/024_many_args.joy`, `tests/joy0/142_err_arg_count.joy`

**8.14** The two sides of a binary operator run left to right. Tests: `tests/joy0/056_operand_order.joy`

## 9. Values and arithmetic

**9.1** An integer overflow is a result of `+`, `-`, `*`, prefix `-`, `+=`, `-=` or `*=` that does not fit the type, signed or unsigned. In a debug build and in `joy run`, the program then writes `<file>:<line>:<column>: integer overflow` to standard error and ends with exit code 124. In a `#run` it is E0805. Where this is not checked, the result wraps, in two's complement, in the width of the type. It is not checked with `--no-debug`, with `--no-check overflow` (31.10) and in the code of `#wrap` (9.7). Casts, shifts and floats are never checked for it. Tests: `tests/joyc/check_overflow.joy`, `tests/mem/027_overflow.joy`, `tests/joy2/lang/053_wrap.joy`, `tests/joy2/reject/meta_022_overflow_run.joy`, `tests/joy0/009_int_wrap.joy`, `tests/joy1/002_int_widths.joy`

**9.2** `/` truncates toward zero and `%` has the sign of the left side. Unsigned types divide as unsigned. A division or `%` by zero ends the program in every build, also where nothing uses the result (31.2, 34.2, 35.3, 36.2). Tests: `tests/joy0/011_div_mod.joy`, `tests/joy1/002_int_widths.joy`, `tests/joy2/trace/006_divide_by_zero.joy`

**9.3** Signed division of the minimum value by -1 is an integer overflow (9.1); where that is not checked, it gives the minimum value. The minimum value `%` -1 is 0. Tests: `tests/joyc/check_overflow.joy`, `tests/joy0/051_min_mod.joy`

**9.4** `>>` is arithmetic on signed types and logical on unsigned types. Only the low 6 bits of a shift count matter. With a count that is not less than the bits of the type, `<<` gives 0, and `>>` gives 0, or -1 for a negative number. Tests: `tests/joy0/010_shifts.joy`, `tests/joy1/002_int_widths.joy`, `tests/joy2/lang/083_shift_counts.joy`

**9.5** Every variable starts as zero: locals, globals, struct members and array elements. Tests: `tests/joy0/038_zero_init.joy`, `tests/joy1/017_big_temps.joy`

**9.6** A local is set again, to zero or to its initial value, each time its declaration runs, for example on each pass of a loop. Tests: `tests/joy0/046_loop_local_reset.joy`

**9.7** `#wrap { ... }` is a block whose integer arithmetic wraps in every build, also in its defers. Before the body of a procedure, `#wrap` does this for the whole body: `hash :: (s: string) -> u32 #wrap { ... }`. Procedures that the code calls are not changed. Use it for code that counts on wrapping, such as a hash. Tests: `tests/joy2/lang/053_wrap.joy`, `tests/mem/027_overflow.joy`

Undefined, so not tested: an index of a pointer outside its memory, a `null` or invalid dereference, and writing to string bytes.

## 10. Statements and procedures

```ebnf
block       = "{" { statement } "}" ;
statement   = NAME ":" type [ "=" expr ] ";"
            | NAME ":=" expr ";"
            | NAME { "," NAME } ":=" call ";"
            | lvalue { "," lvalue } "=" call ";"
            | lvalue "=" expr ";"
            | lvalue ( "+=" | "-=" | "*=" | "/=" ) expr ";"
            | expr ";"
            | "if" expr block [ "else" ( block | if_stmt ) ]
            | "while" expr block
            | "for" NAME [ "," NAME ] "in" expr block
            | "switch" expr "{" { case } "}" [ "#all_cases" ]
            | "defer" statement
            | "break" ";" | "continue" ";"
            | "return" [ expr { "," expr } ] ";"
            | block ;
case        = "case" [ expr { "," expr } ] ":" { statement } ;
```

**10.1** In `a = b`, the address of `a` is computed first, then `b`. `a` is a variable, member, array element or dereference, and `b` has the same type. Tests: `tests/joy0/053_assign_order.joy`, `tests/joy0/043_assign_targets.joy`

**10.2** Joy-0 only: only integers, `bool` and pointers can be assigned; structs and arrays cannot be copied as a whole. Joy-1 copies them (clause 14.1). Tests: `tests/joy0/109_err_struct_assign.joy`

**10.3** An expression statement must be a call. A call to a procedure with a return value may drop the value. Tests: `tests/joy0/116_err_expr_stmt.joy`, `tests/joy0/001_hello.joy`

**10.4** `if` runs its block when the condition is `true`, and the `else` part otherwise. `else if` chains are allowed, and a plain block may stand as a statement. Tests: `tests/joy0/026_else_if.joy`

**10.5** `while` runs its block while the condition is `true`. `break` leaves the innermost loop and `continue` starts its next pass. `break` and `continue` outside a loop are compile errors. Tests: `tests/joy0/025_loops.joy`, `tests/joy0/044_sort_search.joy`, `tests/joy0/139_err_break_outside.joy`

**10.6** A procedure with `-> T` must end its body with a `return` statement. An `if` and `else` that both return are not enough. Tests: `tests/joy0/028_returns.joy`, `tests/joy0/108_err_missing_return.joy`, `tests/joy0/126_err_if_else_no_return.joy`

**10.7** In a procedure with a return type, every `return` has a value of that type. In a procedure with none, `return` has no value, and the procedure also returns at its end. Tests: `tests/joy0/028_returns.joy`, `tests/joy0/140_err_return_no_value.joy`, `tests/joy0/141_err_return_value_void.joy`

**10.8** Procedures can call themselves and each other. Tests: `tests/joy0/023_recursion.joy`

**10.9** Joy-0 only: parameters and return values are integers, `bool` or pointers. Joy-1 also allows structs, slices and floats (clause 14.2). Tests: `tests/joy0/148_err_struct_param.joy`

**10.10** The locals of one procedure use at most 4,096 bytes, counted over all its blocks with each local aligned. Parameters and temporary values do not count. Tests: `tests/joy0/037_big_buffers.joy`, `tests/joy0/112_err_frame_too_big.joy`, `tests/joy1/017_big_temps.joy`

**10.11** Calls follow the Windows x64 calling convention, with any number of arguments; in a program for Linux, that of Linux for the processor (34.4), and in one for macOS, Apple's (36.4). Tests: `tests/joy2/lang/068_unused_result.joy`, `tests/joy0/024_many_args.joy`, `tests/joy1/013_proc_pointers.joy`

## 11. Globals, libraries and foreign procedures

**11.1** A global starts as zero, or as its initial value: a constant expression, `true`, `false`, `null`, or a string literal for a `*u8` or `string` global. Any other initial value is a compile error. Tests: `tests/joy0/008_globals.joy`, `tests/joy1/005_slices.joy`, `tests/joy0/145_err_global_not_const.joy`

**11.2** `k :: #library "kernel32.dll";` names a DLL. `f :: (...) -> T #foreign k;` declares a procedure of that DLL; an optional string after the library gives its name in the DLL when it differs. Tests: `tests/joy0/001_hello.joy`, `tests/joy0/040_foreign_name_stderr.joy`, `tests/joy0/029_virtual_alloc.joy`

**11.3** The parameter names of a foreign procedure are only for the reader. They may repeat other names. Tests: `tests/joy0/054_foreign_param_names.joy`

**11.4** A program can read standard input, write files and end itself through foreign procedures, such as `ReadFile`, `CreateFileA` and `ExitProcess`. Tests: `tests/joy0/030_stdin.joy`, `tests/joy0/031_file_io.joy`, `tests/joy0/032_exit_process.joy`, `tests/joy0/035_command_line.joy`

**11.5** A `#library` name that ends in `.lib`, `.a`, `.obj` or `.o` is a file with object code for the target, from a C compiler. Its path counts from the folder of the Joy file. A build puts the code that the program can reach into the program, so it needs no DLL of that library. What the C code itself needs is looked for in every such library, then in the `#export` procedures of the program, then in the system. The last place is the program's other `#foreign` procedures. What is wrong with a library is an error (E1001 to E1005). With `--obj` these libraries are not read: the C program's linker needs them too. Tests: `tests/link/run_link.joy`

**11.6** C code that wants to run before `main`, such as an `__attribute__((constructor))`, runs just before it, or when a `.dll` or `.so` is loaded. C code for the end of the program, such as a `destructor`, does not run. A thread-local variable of C code is another one in each thread, those of `std/thread` too; `joy run` has 16 KB for all of them (E1005). `joyc` does not link Objective-C, C++ code that fills in the thread-local variables of a thread, or code that is compiled for optimization at link time (`-flto`, `/GL`). For Linux the code must run at any address, as `gcc` makes it by default (`-fPIE` or `-fPIC`); in a `.so`, code with thread-local variables needs `-fPIC`. A program for `wasm32-wasi` can have no static library. `joy run` can call one too, but a `#run` cannot (E0801). Tests: `tests/link/run_link.joy`

**11.7** `count: s32 #foreign k;` declares a variable of the library `k`: the program and the C code use the same memory. An optional string after the library gives its name there when it differs. The program must declare it with the type that it has in C; a procedure type is `#c_abi`, as in 20.7. It has no initial value and no `#align`, and only one declared at the top level can be `#foreign`. A variable of the C code that each thread has for itself cannot be used so: for a static library that is an error (E1005). A variable in a DLL needs the name of the DLL in its `#library`, not that of an import library (E1005). The libraries that are part of Joy, and those of a program for `wasm32-wasi`, have no variables (E0572). A `#run` can use one where it can call a C procedure (22.13). Tests: `tests/joy2/lang/086_foreign_variables.joy`, `tests/joy2/reject/lang_130_foreign_variable.joy`, `tests/link/run_link.joy`, `tests/joyc/check_ct_c.joy`

## 12. Floats

**12.1** A float literal takes `f32` or `f64` from the context, and is an `f64` with no context. Its value is the nearest one, with ties to even. Tests: `tests/joy1/003_float_literals.joy`

**12.2** An integer literal or integer constant may be used where a float is expected. Tests: `tests/joy1/018_int_as_float.joy`

**12.3** A float literal that does not fit its type is a compile error. Tests: `tests/joy1/120_err_float_too_big.joy`

**12.4** Float arithmetic follows IEEE 754 with round to nearest, ties to even, with no fast-math changes. Tests: `tests/joy1/004_float_arith.joy`

**12.5** Any comparison with NaN is `false`, except `!=`, which is `true`. Tests: `tests/joy1/004_float_arith.joy`

**12.6** `cast` converts an integer to a float, and `f32` and `f64` to each other: each gives the nearest value. A float becomes an integer without its fraction. One that does not fit gives the nearest number of the integer type, and NaN gives 0. So `cast(u8) 300.0` is 255 and `cast(u8) -1.0` is 0. Tests: `tests/joy1/004_float_arith.joy`, `tests/joy2/lang/084_float_to_integer.joy`

**12.7** A float is never converted to an integer without a cast. Tests: `tests/joy1/109_err_float_to_int.joy`

## 13. Slices and strings

**13.1** `[]T` is a slice: a struct with `data: *T` and `count: s64`, in that order, 16 bytes. It has no other members. Tests: `tests/joy1/005_slices.joy`, `tests/joy1/111_err_slice_field.joy`

**13.2** `string` is the same type as `[]u8`. Tests: `tests/joy1/005_slices.joy`

**13.3** A string literal is a `string` where a `string` is expected or no type is expected, and a `*u8` with a 0 byte after it where a `*u8` is expected. Tests: `tests/joy1/005_slices.joy`, `tests/joy1/001_hello.joy`

**13.4** A fixed array converts to a slice of its elements where a slice is expected. A fixed array has no `.count`. Tests: `tests/joy1/005_slices.joy`, `tests/joy1/122_err_array_count.joy`

**13.5** `[]T{p, n}` makes a slice from a pointer and a count. Tests: `tests/joy1/005_slices.joy`

**13.6** `a[lo..<hi]` is the slice of elements from `lo` up to, not including, `hi`, of a slice or a fixed array. Tests: `tests/joy1/005_slices.joy`

**13.7** Indexing a slice or a fixed array checks `0 <= i < count`, and slicing checks `0 <= lo <= hi <= count`. A failed check writes `<file>:<line>:<column>: bounds check failed` to standard error and ends the program with exit code 124. Indexing a pointer is not checked. Tests: `tests/joy1/006_bounds_index.joy`, `tests/joy1/007_bounds_array.joy`, `tests/joy1/008_bounds_slicing.joy`

## 14. Structs and arrays as values

**14.1** Structs and fixed arrays can be assigned as a whole. A copy copies all bytes, as if through a temporary: when the source and the destination overlap (through pointers), the destination gets the bytes the source had before the copy. Tests: `tests/joy1/009_struct_values.joy`, `tests/joy1/017_big_temps.joy`, `tests/joy2/meta/021_overlap_copy.joy`

**14.2** Structs can be parameters and return values. Fixed arrays cannot. Tests: `tests/joy1/009_struct_values.joy`, `tests/joy1/115_err_array_param.joy`, `tests/joy1/123_err_array_return.joy`

**14.3** `P{1, 2}` gives values to members in order, and `P{x = 1, y = 2}` by name. Members left out are zero. With an expected type, `.{1, 2}` leaves the type out. Tests: `tests/joy1/009_struct_values.joy`

**14.4** `==` and `!=` are not allowed on structs. Tests: `tests/joy1/107_err_struct_eq.joy`

## 15. Enums and switch

**15.1** `E :: enum u8 { A; B :: 10; C; }` declares an enum with an integer base type, `s64` when none is given. A value with no `::` is the previous value plus 1, and the first is 0. Tests: `tests/joy1/010_enums_switch.joy`

**15.2** An enum value is written `E.A`, or `.A` where the enum type is known. Tests: `tests/joy1/010_enums_switch.joy`

**15.3** An enum is a distinct type: it mixes with integers only through `cast`. Tests: `tests/joy1/010_enums_switch.joy`, `tests/joy1/106_err_enum_int.joy`

**15.4** `switch` works on an integer or an enum. Each `case` lists constant values, and a value may appear in one case only. Tests: `tests/joy1/010_enums_switch.joy`, `tests/joy1/103_err_dup_case.joy`, `tests/joy1/124_err_switch_float.joy`

**15.5** `case:` with no values matches every other value and must be the last case. Tests: `tests/joy1/010_enums_switch.joy`, `tests/joy1/108_err_default_not_last.joy`

**15.6** There is no fall-through: after a case runs, the switch ends. `break` and `continue` in a case refer to the loop around the switch. Tests: `tests/joy1/010_enums_switch.joy`

**15.7** With `#all_cases` after the closing brace, every value of the enum must have a case. Tests: `tests/joy1/010_enums_switch.joy`, `tests/joy1/102_err_all_cases_missing.joy`

## 16. Multiple return values

**16.1** A procedure can return several values: `-> s64, bool` and `return v, true;`. Tests: `tests/joy1/011_multi_return.joy`

**16.2** The values are received only with `a, b := f();` or `a, b = f();`, or returned with `return f();` (16.3), and the count must match. A call on its own as a statement drops them. Tests: `tests/joy1/011_multi_return.joy`, `tests/joy1/105_err_multi_count.joy`

**16.3** In a procedure with several return values, `return f();` returns all the values of the call when its return types are the procedure's return types, in the same order (E0501 otherwise). Tests: `tests/joy2/lang/037_return_call.joy`, `tests/joy2/reject/lang_041_return_call_types.joy`

## 17. defer

**17.1** `defer statement;` runs the statement when the current block ends: at its closing brace, or at a `return`, `break` or `continue` that leaves the block. Tests: `tests/joy1/012_defer.joy`

**17.2** Several defers of a block run in reverse order. Tests: `tests/joy1/012_defer.joy`

**17.3** On `return x`, the value of `x` is computed before the deferred statements run. Tests: `tests/joy1/012_defer.joy`

**17.4** A deferred statement may not contain `return`, `break` or `continue`, and may not declare a variable. Tests: `tests/joy1/104_err_return_in_defer.joy`, `tests/joy1/112_err_break_in_defer.joy`, `tests/joy1/125_err_defer_decl.joy`

## 18. Procedure values

**18.1** The type `(s64, string) -> bool` is a pointer to a procedure with those parameters and that return type: 8 bytes, which can be `null`. Tests: `tests/joy1/013_proc_pointers.joy`

**18.2** The name of a procedure, also a foreign one, is a value of its procedure type. A value of a procedure type can be called. Tests: `tests/joy1/013_proc_pointers.joy`

**18.3** A procedure type has one return type or none, so a procedure with several return values is not a value. Tests: `tests/joy1/114_err_multi_proc_value.joy`

**18.4** A procedure literal, `(x: s64) -> s64 { return x * x; }`, can stand where an expression can, and is a value of its procedure type. It has no name and captures nothing: its body sees its parameters, its own locals and top-level names, but not the locals or parameters of the procedure around it (E0401). Tests: `tests/joy2/lang/038_proc_literal.joy`, `tests/joy2/lang/039_insert_literal.joy`, `tests/joy2/reject/lang_040_proc_literal_local.joy`

**18.5** A short procedure literal is `x => expr`, `(x, y) => expr` or `() => expr`. It is a procedure that returns the value of the expression, which goes as far as it can: in `x => x > 3 && x < 9` it is all of it. The parameters and the result get their types from the procedure type that the context expects: that of a parameter, a variable, a member or a result. For a `#c_abi` procedure type it becomes a C entry, as the name of a procedure does. Tests: `tests/joy2/lang/058_short_literal.joy`, `tests/joy2/reject/lang_069_short_comma.joy`

**18.6** A short procedure literal where the context expects no procedure type, as in `f := x => x;`, is an error, and so is one with another number of parameters (E0559). When the procedure type has no result, the expression must be a call (E0602). Like the long form (18.4), a short literal captures nothing (E0401). As an argument of a polymorph it is checked after the other arguments have decided the compile-time names. In a polymorph it gets the types of each instance, and it sees the compile-time names. Tests: `tests/joy2/lang/058_short_literal.joy`, `tests/joy2/lang/059_short_literal_fail.joy`, `tests/joy2/reject/lang_062_short_no_context.joy`, `tests/joy2/reject/lang_063_short_count.joy`, `tests/joy2/reject/lang_064_short_local.joy`, `tests/joy2/reject/lang_065_short_result.joy`, `tests/joy2/reject/lang_066_short_no_result.joy`, `tests/joy2/reject/lang_067_short_poly.joy`, `tests/joy2/reject/lang_068_short_instance.joy`

## 19. for and compound assignment

**19.1** `for i in a..<b` runs `i` from `a` up to `b - 1`, and `for i in a..b` up to `b`. Both ends are computed once, before the loop, and `i` has their type. A range loop has one variable. Tests: `tests/joy1/014_for.joy`, `tests/joy1/113_err_range_two_vars.joy`

**19.2** `for x in s` runs over the elements of a slice or fixed array (over a struct: 28.20), and `for x, i in s` also gives the index as an `s64`. A fixed array must be a variable, a member or an element. Tests: `tests/joy1/014_for.joy`, `tests/joy1/127_err_for_array_value.joy`

**19.3** The loop variables are new names in the loop's block; changing them does not change the loop. `break` and `continue` work as in `while`. Tests: `tests/joy1/014_for.joy`, `tests/joy1/117_err_shadow_loop_var.joy`

**19.4** `a += b` means `a = a + b` with `a` computed once; `-=`, `*=` and `/=` are alike. Tests: `tests/joy1/015_compound_comments.joy`

## 20. The implicit context

**20.1** Every procedure not marked `#c_abi` gets a pointer to a `Context` as a hidden argument, and every call passes the caller's context on, also a call through a procedure value. `main` gets the default context. Tests: `tests/joy2/ctx/001_alloc.joy`, `tests/joy2/ctx/003_context_flow.joy`

**20.2** In a procedure body, `context` is the current context. Code reads it and its members; it cannot assign them or take their address. Tests: `tests/joy2/ctx/003_context_flow.joy`, `tests/joy2/reject/ctx_004_assign_member.joy`

**20.3** `with_context { name = value; ... } { ... }` runs the block with a copy of the current context in which the named members have the given values. Each name is a member of `Context`, or one that a module adds (20.9), given once, and each value has its member's type; the values are computed with the outer context. Calls inside the block get the copy, and after the block the outer context is current again. A deferred statement runs with the context of the place where it was deferred. Tests: `tests/joy2/ctx/002_swap_allocator.joy`, `tests/joy2/ctx/003_context_flow.joy`, `tests/joy2/reject/ctx_002_with_unknown.joy`, `tests/joy2/reject/ctx_003_with_twice.joy`, `tests/joy2/reject/ctx_006_with_type.joy`

**20.4** The runtime module, `lib/runtime/`, declares `Context` with the members `allocator`, `temp_allocator` (both `Allocator`), `logger` (`Logger`), `assert_handler` (`(string, string, s64)`: message, file, line), `thread_index` (`s64`) and `user_data` (`*u8`). An `Allocator` is a procedure `(AllocatorMode, s64, s64, *u8, *u8) -> *u8` (mode, size, old size, old memory, data) and its `data`; `AllocatorMode` is `ALLOCATE`, `RESIZE`, `FREE` or `FREE_ALL`. A `Logger` is a procedure `(string, *u8)` and its `data`. Tests: `tests/joy2/ctx/001_alloc.joy`, `tests/joy2/ctx/002_swap_allocator.joy`, `tests/joy2/ctx/004_temp.joy`, `tests/joy2/ctx/005_logger.joy`, `tests/joy2/ctx/006_assert.joy`

**20.5** The runtime module gives `alloc(size)`, `resize(p, old_size, new_size)` and `free(p)` through `context.allocator`, `temp_alloc(size)` and `reset_temp()` through `context.temp_allocator`, `log(message)` through `context.logger`, and `assert(ok, message)`, which calls `context.assert_handler` with the file and line of the call when `ok` is false (through `#caller_location`, 28.11). Allocated memory is zeroed; `resize` may move the block and keeps its bytes. A failed allocation calls the assert handler. The default context has the process heap as `allocator`, a bump allocator as `temp_allocator`, and a logger that writes the message and a line end to standard error. Its assert handler writes `<file>:<line>: assertion failed: <message>` to standard error and ends the program with exit code 125; `thread_index` is 0. Tests: `tests/joy2/ctx/001_alloc.joy`, `tests/joy2/ctx/004_temp.joy`, `tests/joy2/ctx/005_logger.joy`, `tests/joy2/ctx/006_assert.joy`

**20.6** The names of the runtime module come after a module's own names: a program may declare `alloc`, `context` or any other of them for itself, and then its own declaration is used. Tests: `tests/joy2/ctx/008_own_names.joy`

**20.7** `#c_abi` after the signature of a procedure or a procedure type means the C rules: no context argument. Inside a `#c_abi` procedure, `context` is the default context. `#foreign` procedures, and procedure types in the parameters and results of `#foreign` procedures, are `#c_abi`. A `#c_abi` procedure type differs from the same type without `#c_abi`. Tests: `tests/joy2/ctx/007_c_abi.joy`, `tests/joy2/reject/ctx_005_c_abi_to_joy.joy`

**20.8** Where a `#c_abi` procedure type is expected, the name of a procedure of the same type without `#c_abi` gives its C entry: a `#c_abi` procedure that calls it with the default context. Any other value of a procedure type without `#c_abi` is an error there. Tests: `tests/joy2/ctx/007_c_abi.joy`, `tests/joy2/reject/ctx_001_c_entry_value.joy`

**20.9** `#add_context NAME :: struct { ... }` at top level declares the struct `NAME` and adds its members to the context. In the module that declares it they are `context.member`. In a module that imports that one as `m` they are `context.m.member`, and `context.m` is the whole struct. In `with_context`, `member = value`, `m.member = value` and `m = value` set them. So two modules may add members of the same name. In the default context they have the default values of the struct, or are zero. Such a default value cannot need a `#run`, which gets a context too (E0417). A module has at most one `#add_context` (E0428), with a struct that has no parameters (E0209) and no member with the name of a member in 20.4 (E0410). After `#private` the members are for the code of that file only. It cannot stand in an `#if` or `#insert` (E0810). Tests: `tests/joy2/ctx/010_add_context.joy`, `tests/joy2/ctx/011_add_context_run.joy`, `tests/joy2/reject/ctx_007_add_taken.joy`, `tests/joy2/reject/ctx_008_add_twice.joy`, `tests/joy2/reject/ctx_009_add_no_struct.joy`, `tests/joy2/reject/ctx_010_add_in_if.joy`, `tests/joy2/reject/ctx_011_add_other.joy`, `tests/joy2/reject/ctx_012_add_private.joy`, `tests/joy2/reject/ctx_013_add_with.joy`, `tests/joy2/reject/ctx_014_add_run.joy`

## 21. Types as values

**21.1** `Type` is a built-in type whose values are types. A `Type` value is 4 bytes with 4-byte alignment. `Type` is a built-in name, not a reserved one: a program that declares its own `Type` hides the built-in one, as with `context`. Tests: `tests/joy2/type/001_type_values.joy`, `tests/joy2/type/002_module_types.joy`, `tests/joy2/type/004_type_name_hidden.joy`

**21.2** A type written where a value is expected is a constant value of type `Type`: a built-in type name, `Type`, a struct or enum name, `module.Name`, `*T`, `[]T` and `[N]T`. `[]T` followed by `{` starts a literal (13.5); in the head of `if`, `while`, `for` and `switch` a type before `{` is written in parentheses: `if t == ([]u8) {`. Tests: `tests/joy2/type/001_type_values.joy`

**21.3** A constant declaration whose value is a type is a constant of type `Type`: `Small :: u32;`. A procedure type is written as such a constant, with no body: `Handler :: (s64) -> bool;`. A constant of type `Type` can be used wherever a type is expected. It is not an integer constant (E0705), and one that names itself is an error (E0419). A variable or parameter of type `Type` cannot be used as a type, because its value is not known when the program is checked (E0534). Tests: `tests/joy2/type/001_type_values.joy`, `tests/joy2/type/002_module_types.joy`, `tests/joy2/reject/type_001_var_as_type.joy`, `tests/joy2/reject/type_002_param_as_type.joy`, `tests/joy2/reject/type_007_not_integer.joy`, `tests/joy2/reject/type_008_self.joy`

**21.4** `type_of(x)` is the type of expression `x`. `x` is checked but not run. `type_of(x)` can be used as a value of type `Type` and as a type. An integer constant has its default type `s64`. Tests: `tests/joy2/type/003_type_of.joy`

**21.5** `Type` values can be compared with `==` and `!=`, assigned, passed, returned, and kept in globals, struct members and arrays. Two `Type` values are equal when they are the same type; `string` and `[]u8` are the same type. Types have no order (E0516), no arithmetic (E0516) and no `switch` (E0622). A `Type` cannot be cast to or from any other type (E0524), and there is no conversion between `Type` and integers (E0501). Tests: `tests/joy2/type/001_type_values.joy`, `tests/joy2/reject/type_003_order.joy`, `tests/joy2/reject/type_004_arith.joy`, `tests/joy2/reject/type_005_cast_to_int.joy`, `tests/joy2/reject/type_006_cast_from_int.joy`, `tests/joy2/reject/type_009_type_to_int.joy`, `tests/joy2/reject/type_010_int_to_type.joy`, `tests/joy2/reject/type_011_switch.joy`

**21.6** Types are values across module boundaries: a module's constant of type `Type` is used as `m.Name`, as a type and as a value, and a `Type` value made in one module equals the same type named in another. Tests: `tests/joy2/type/002_module_types.joy`

**21.7** `size_of(T)` and `align_of(T)` take a type, or a constant of type `Type`, and are integer constants: its size and its alignment in bytes. Tests: `tests/joy2/type/001_type_values.joy`, `tests/joy2/type/003_type_of.joy`

## 22. Compile-time execution: #run

**22.1** `#run e` runs the expression `e` when the program is compiled, and its value is a constant. `#run` takes the whole expression after it: `#run f() + 1` runs `f() + 1`. It can stand wherever an expression can: in a constant declaration, an array size, a global's first value, and inside a procedure body. The expression cannot use the locals or parameters of the procedure around it (E0401). Tests: `tests/joy2/meta/001_ints.joy`, `tests/joy2/meta/010_run_places.joy`, `tests/joy2/reject/meta_009_local.joy`

**22.2** A top-level `#run e;` runs for its effects; its value is dropped. Top-level `#run`s run after the whole program is checked, in source order, and only when it has no errors. Tests: `tests/joy2/meta/011_top_level.joy`, `tests/joy2/reject/meta_010_top_level.joy`

**22.3** A `#run` runs when the checker needs its value. The procedures it calls are checked and built the first time they are called, so a `#run` can use declarations that come after it, and a procedure that no `#run` calls does not run. A `#run` that needs the value it is computing is a cycle (E0419). Tests: `tests/joy2/meta/012_on_demand.joy`, `tests/joy2/meta/010_run_places.joy`, `tests/joy2/reject/meta_008_cycle.joy`

**22.4** Each `#run` starts with every global at its first value. What a `#run` changes in globals does not reach the next `#run` or the program. Tests: `tests/joy2/meta/009_fresh_globals.joy`

**22.5** The value of a `#run` can be an integer, a float, `bool`, an enum, a `Type`, a fixed array or struct made of those, a string or slice of those, or a null pointer. Strings and slices are copied into the program. A procedure value, a non-null pointer, and a struct, array or slice with a pointer, procedure value, string or slice in it cannot be a result (E0806). A constant `K :: #run e;` whose value is an integer is an integer constant (6.1); otherwise it has the type of `e`, and a constant of type `Type` can be used as a type (21.3). A constant struct or array, and each part of it, has no address (E0518). Tests: `tests/joy2/meta/003_strings.joy`, `tests/joy2/meta/004_aggregates.joy`, `tests/joy2/type/005_run_type.joy`, `tests/joy2/reject/meta_001_proc_result.joy`, `tests/joy2/reject/meta_002_struct_pointer.joy`, `tests/joy2/reject/meta_003_pointer.joy`, `tests/joy2/reject/meta_011_struct_string.joy`, `tests/joy2/reject/meta_023_slice_order.joy`, `tests/joy2/reject/lang_120_run_address.joy`

**22.6** Code that uses no denied action (22.9) gives the same bits at compile time as in the program (META-1): integers, floats, layouts and the target's sizes. On x64, `size_of(*u8)` is 8 in a `#run` too (META-4). Tests: `tests/joy2/meta/001_ints.joy`, `tests/joy2/meta/002_floats.joy`, `tests/joy2/meta/003_strings.joy`, `tests/joy2/meta/004_aggregates.joy`, `tests/joy2/meta/005_pointer_size.joy`

**22.7** `#is_compile_time` is a `bool`: `true` in code that a `#run` runs, `false` in the program, also under `joy run`. Tests: `tests/joy2/meta/006_is_compile_time.joy`

**22.8** At compile time the context's allocator and temporary allocator take memory that the limit counts (22.10). Writes to standard output and standard error, the logger and the message of a failed `assert` go to the compile log, which is the standard output of `joyc`. `GetCommandLineA` and `GetCommandLineW` give only the program name, the main source file, with no arguments. `ReadFile` on standard input gives end of file at once. `CreateFileA` that opens an existing file for reading, `ReadFile`, `GetFileSizeEx` and `CloseHandle` work on files inside the folder of the file that holds the `#run`. The machine `joyc` runs on is known only through `build.host` (27.6). In a build for Linux the system calls that do the same (34.3) take the place of these procedures, and in one for macOS those of the C library (36.7). Tests: `tests/joy2/meta/013_context.joy`, `tests/joy2/meta/007_command_line.joy`, `tests/joy2/meta/008_stdin.joy`, `tests/joy2/meta/014_read_file.joy`, `tests/joy2/meta/029_build_host.joy`, `tests/joy2/meta/038_read_file_std.joy`

**22.9** Any other host action is denied at compile time with E0801, which names the procedure, its DLL and the `#run`. These include file writes (`CreateFileA` for writing, `WriteFile` to a file, `DeleteFileA`, `CreateDirectoryA`, `MoveFileA`) and reading outside the folder. They also include processes (`CreateProcessA`, `WinExec`, `ShellExecuteA`), the clock, the environment, random numbers and threads (`CreateThread`). And they include the network (every procedure of `ws2_32.dll`, `wininet.dll` and `winhttp.dll`), and every foreign procedure that is not in the host-call table, but for the C calls of 22.13. Tests: `tests/joy2/sec/001_file_write.joy`, `tests/joy2/sec/002_file_delete.joy`, `tests/joy2/sec/003_read_outside.joy`, `tests/joy2/sec/004_process.joy`, `tests/joy2/sec/005_clock.joy`, `tests/joy2/sec/006_environment.joy`, `tests/joy2/sec/007_random.joy`, `tests/joy2/sec/008_thread.joy`, `tests/joy2/sec/009_network.joy`, `tests/joy2/sec/010_other_foreign.joy`, `tests/joy2/sec/022_delete_on_close.joy`, `tests/joy2/sec/023_exec_memory.joy`

**22.10** A `#run` may run 100,000,000 interpreter steps (E0802), hold 256 MB of memory from the heap and `VirtualAlloc` (E0803), and nest calls 100,000 deep with 1 GB for their frames (E0804). The memory limit counts what Windows takes: whole 4,096-byte pages committed by `VirtualAlloc`, and heap blocks rounded up with their header; reserved address space has a limit of its own, 16 GB (E0803). A `#run` that starts while another runs (a body checked on demand) shares the limit of the outer one. These are the default limits: `build.set_run_limits` in `build.joy`, or `joy build --run-steps <n> --run-memory <bytes>`, sets the steps and the memory of every `#run` of the program (27.5). Tests: `tests/joy2/sec/011_steps.joy`, `tests/joy2/sec/012_memory.joy`, `tests/joy2/sec/013_depth.joy`, `tests/joy2/sec/016_pages.joy`, `tests/joy2/sec/017_nested_limit.joy`

**22.11** An error while a `#run` runs is a compile error at the `#run` (E0805). Such errors are a division by zero, an integer overflow, a failed bounds check and a failed check of `#no_alias`, each with the place in the running code. A failed `assert`, a call of `ExitProcess` and a call through a null procedure value are such errors too. Tests: `tests/joy2/reject/meta_004_division.joy`, `tests/joy2/reject/meta_005_bounds.joy`, `tests/joy2/reject/meta_006_assert.joy`, `tests/joy2/reject/meta_007_exit.joy`, `tests/joy2/reject/meta_010_top_level.joy`

**22.12** Compile-time code runs on real memory, and may use only memory that is its own. That memory is the frames of the interpreter, the globals of the `#run` and its result, the heap blocks it took and the pages it committed. It may read the bytes of the program's strings and its command line. A load, store or copy elsewhere, or such a pointer given to a host call, stops the `#run` with E0805; joyc does not crash. The allowed host calls are those of `kernel32.dll`, loaded from the Windows system folder, declared with the parameters Windows gives them (E0801 otherwise). Their pointers and lengths are checked. The heap calls take only the process heap and blocks of the `#run`. `VirtualAlloc` gives only read-write memory, and `ReadFile`, `GetFileSizeEx` and `CloseHandle` take only files the `#run` opened. A file that `CreateFileA` opens must be inside the folder also after links (junctions, symbolic links) are followed. Tests: `tests/joy2/sec/014_bad_read.joy`, `tests/joy2/sec/015_bad_write.joy`, `tests/joy2/sec/018_wrong_dll.joy`, `tests/joy2/sec/019_wrong_params.joy`, `tests/joy2/sec/020_host_pointer.joy`, `tests/joy2/sec/021_close_other.joy`, `tests/joyc/check_ct_links.joy`

**22.13** With `--allow-c`, an option of `joy build`, `joy run`, `joy check`, `joy test` and `joy lsp`, compile-time code can also call C. It can call each `#foreign` procedure that a file of the project declares and that 22.8 does not have. A procedure that a package declares needs the right `c <library>` too, where `<library>` is the name in its `#library` (27.7). Joy's own library gets no more than 22.8 gives it. C code can do anything that the user can do, so `build.joy` cannot turn this on. C can call the program's procedures (31.4), but not from another thread (E0805). From its first call of C on, a `#run` may use all memory (22.12); a bad pointer then ends it with E0805. What C code keeps stays from one `#run` to the next (22.4). A build for another system than that of `joyc` has no such calls (E0801). E0801 is also a call of a static library (11.5), of a procedure that starts a thread, or with a vector passed by value (39.10). Tests: `tests/joyc/check_ct_c.joy`, `tests/joyc/check_packages.joy`, `tests/abi/run_abi.joy`, `tests/editor/check_editor.joy`

## 23. #if and #insert

**23.1** `#if c { ... } else { ... }` decides at compile time which branch is part of the program. It stands at the top level of a file or as a statement in a body. `else` may be followed by another `#if`, and the `else` part may be left out. The condition `c` is a `bool` (E0501) and a constant (E0807): `true`, `false`, a constant, a `#run`, an enum value, and `!`, `&&`, `||`, `==`, `!=`, `<`, `<=`, `>` and `>=` on integers, enums, `bool` and `Type` made of those. As in 8.2, the right side of `&&` and `||` is checked, and its `#run` run, only when the left side does not decide the result. Tests: `tests/joy2/meta/015_if_top.joy`, `tests/joy2/meta/033_if_short_circuit.joy`, `tests/joy2/reject/meta_013_if_not_const.joy`, `tests/joy2/reject/meta_014_if_not_bool.joy`

**23.2** The branch not taken is parsed, so its syntax must be right, but it is not checked and no code is made for it: names in it need not exist and types in it need not match. The branch taken is checked like any other code. Tests: `tests/joy2/meta/015_if_top.joy`, `tests/joy2/meta/016_if_body.joy`, `tests/joy2/reject/meta_019_branch_checked.joy`

**23.3** At top level the branches hold declarations. Those of the branch taken become declarations of the file's module, seen by every file of the module and, through the module's name, by modules that import it. A branch may hold `#if`, `#insert` and `#run`, but not `#load` or `#import` (E0810): files and modules are loaded before any `#if` is decided. Tests: `tests/joy2/meta/015_if_top.joy`, `tests/joy2/meta/017_insert_top.joy`, `tests/joy2/meta/020_module.joy`, `tests/joy2/reject/meta_017_if_load.joy`

**23.4** In a body the branches hold statements. Those of the branch taken join the statements around the `#if` in its place. An `#if` makes no block, so a variable declared in it is seen after it, and a `defer` in it runs at the end of the block around it. `defer` cannot be followed by an `#if` or `#insert` alone, only by a block that holds it (E0811). Tests: `tests/joy2/meta/016_if_body.joy`, `tests/joy2/reject/meta_018_defer_if.joy`

**23.5** `#insert t;` at top level makes declarations from the text `t`, a constant `string`: a string literal, a `#run` that returns a string, or a constant made by such a `#run` (E0808). The text is parsed as a file of its own whose name is the name of the file of the `#insert`, `@` and the line of the `#insert`, as in `a.joy@12`; errors in the text are reported in that file. Its declarations join the module as in 23.3. A program may have at most 1,000 `#insert`s (E0808). Tests: `tests/joy2/meta/017_insert_top.joy`, `tests/joy2/reject/meta_015_insert_not_const.joy`, `tests/joy2/reject/meta_016_insert_parse.joy`, `tests/joy2/reject/meta_020_insert_dup.joy`

**23.6** `#insert t;` in a body makes statements from the text `t`, which join the statements around it as in 23.4: they see the locals declared before it, and the locals they declare are seen after it. An empty text adds nothing. Tests: `tests/joy2/meta/018_insert_body.joy`

**23.7** The runtime gives the target's facts as constants: `TARGET_OS` of the enum `TargetOS` (`WINDOWS`, `LINUX`, `MACOS`, `WASI`), `TARGET_ARCH` of the enum `TargetArch` (`X64`, `ARM64`, `WASM32`), and the integer constant `POINTER_SIZE`. `TARGET_OS` and `TARGET_ARCH` are those of the build's target: the machine `joyc` runs on, unless `--target` (31.11) or `build.set_target` (27.3) chooses another. `POINTER_SIZE` is 8, or 4 on `WASM32` (35.2). A constant may have an enum value: `TARGET_OS :: TargetOS.WINDOWS;`. Tests: `tests/joy2/meta/015_if_top.joy`, `tests/joy2/meta/016_if_body.joy`, `tests/cli/check_cli.joy`

**23.8** The top-level `#if`s and `#insert`s of a program are decided before its declarations are checked, in source order. The order of declarations does not change the result (TYPE-4): a name that is not found waits for the `#if`s and `#insert`s of its module that are not decided yet and may declare it, and is looked up again. If the condition of an `#if` needs a name that only that `#if` declares, that is one error (E0809); after an `#if` or `#insert` fails, unknown names of its module are not reported, since it may have declared them. Tests: `tests/joy2/meta/019_wait.joy`, `tests/joy2/meta/020_module.joy`, `tests/joy2/reject/meta_012_if_cycle.joy`

## 24. Polymorphic procedures

**24.1** A procedure is polymorphic (a polymorph) when the type of a parameter holds `$`, or a parameter is a compile-time parameter `$NAME: type`. A polymorph is called like any procedure, with one argument per parameter (E0520), but it is not a value (E0904). Tests: `tests/joy2/type/006_poly_procs.joy`, `tests/joy2/reject/poly_003_as_value.joy`, `tests/joy2/reject/poly_014_arg_count.joy`

**24.2** In a parameter's type, `$T` declares the compile-time name `T` and is the one place that decides it; a second `$T` is an error (E0901). The type is a pattern: `$T`, `*P`, `[]P`, `[N]P` and `[$N]P`, where `P` is a pattern. The type of an argument is matched against the pattern: `$T` takes the whole type, `[]P` also matches a fixed array and `string`, and `[$N]P` binds `N` to the array's length. An argument that does not match is an error at the argument (E0906). An untyped constant argument has its default type (`s64`, `f64`, `string`). `$` elsewhere, in a return type, in a procedure type or in a body, is an error (E0902). Tests: `tests/joy2/type/006_poly_procs.joy`, `tests/joy2/reject/poly_004_dollar_twice.joy`, `tests/joy2/reject/poly_005_dollar_return.joy`, `tests/joy2/reject/poly_006_dollar_body.joy`, `tests/joy2/reject/poly_009_no_match.joy`

**24.3** A compile-time parameter `$NAME: type` has the type `Type`, an integer type, `bool` or an enum (E0903). Its argument is a constant of that type (E0501): a literal, a constant, a `#run`, or a type for `Type` (E0905 when it is not a constant). It is not passed at run time. Tests: `tests/joy2/type/006_poly_procs.joy`, `tests/joy2/type/007_type_arg.joy`, `tests/joy2/reject/poly_007_ct_type.joy`, `tests/joy2/reject/poly_008_not_const.joy`, `tests/joy2/reject/poly_015_ct_arg_type.joy`

**24.4** A call makes an instance of the polymorph for the values of its compile-time names, or uses the one made before for the same values: one instance per polymorph and set of values in the whole program. Each instance is checked as a procedure of its own, so a polymorph that is never called is parsed but not checked. An error in an instance names the instance and the call that made it: `(in f(T = s64), called at a.joy:9:12)`. Tests: `tests/joy2/type/006_poly_procs.joy`, `tests/joy2/type/009_poly_module.joy`, `tests/joy2/reject/poly_006_dollar_body.joy`, `tests/joy2/reject/poly_013_in_instance.joy`

**24.5** In an instance the compile-time names are constants. A type name is a type, usable in types and as a value of type `Type`. An integer is an untyped integer constant, usable as an array size. A `bool` or enum value is a constant of its type. The other parameters, the return type and the body use them without `$`. Tests: `tests/joy2/type/006_poly_procs.joy`, `tests/joy2/type/007_type_arg.joy`, `tests/joy2/meta/022_poly_run.joy`

**24.6** Any constant type is an argument for `$T: Type`: a type name, a type constant, a type written in place such as `*T`, a `#run` that returns a type, and `type_of(x)`. Tests: `tests/joy2/type/007_type_arg.joy`

**24.7** `where c` after the return type is a condition over the compile-time names, worked out at compile time like a `#run` for each instance. When it is false, the call is an error that names the values (E0907). Only a polymorph may have a `where` condition, and a `#foreign` procedure may not (E0909). An instance that is needed to work out its own `where` condition or signature is an error (E0910). `where` is a keyword only in that place. Tests: `tests/joy2/type/008_where.joy`, `tests/joy2/reject/poly_001_where_false.joy`, `tests/joy2/reject/poly_010_where_plain.joy`, `tests/joy2/reject/poly_011_where_foreign.joy`, `tests/joy2/reject/poly_012_where_cycle.joy`

**24.8** The runtime declares `new :: ($T: Type) -> *T`: one zeroed `T` from the context's allocator. `T` must not need more alignment than 16 (29.18). Tests: `tests/joy2/type/006_poly_procs.joy`, `tests/joy2/meta/022_poly_run.joy`

**24.9** An instance sees the names of the polymorph's module, not those of the calling module, while its compile-time names may be types of any module. Tests: `tests/joy2/type/009_poly_module.joy`

**24.10** Instances are made the same way at compile time and at run time: an instance called in `#run` gives the same results as at run time (META-1). An instance whose code makes another instance, and so on, may be at most 100 levels deep (E0908). Tests: `tests/joy2/meta/022_poly_run.joy`, `tests/joy2/reject/poly_002_depth.joy`

## 25. Polymorphic structs

**25.1** `Name :: struct (P1: type1, P2: type2) where c { members }` declares a polymorphic struct. Its parameters are compile-time values written with no `$` (E0902 for `$` in a member); each has the type `Type`, an integer type, `bool` or an enum (E0903). Inside the struct the parameters are constants, as the compile-time names of a polymorph's instance are (24.5); a member may not have a parameter's name (E0410). Tests: `tests/joy2/type/010_poly_structs.joy`, `tests/joy2/reject/pstruct_006_member_param.joy`, `tests/joy2/reject/pstruct_009_dollar_member.joy`, `tests/joy2/reject/pstruct_013_param_type.joy`

**25.2** `Name(a1, a2)` is a type: the instance of the struct for these arguments, one constant per parameter (E0520, E0905), checked against the parameter's type. It may be written wherever a type may, and as a value of type `Type`. The struct's name alone is not a type and not a value (E0911); a type that is not a polymorphic struct takes no arguments (E0912). Tests: `tests/joy2/type/010_poly_structs.joy`, `tests/joy2/reject/pstruct_004_no_args.joy`, `tests/joy2/reject/pstruct_005_not_poly.joy`, `tests/joy2/reject/pstruct_007_arg_count.joy`, `tests/joy2/reject/pstruct_008_not_const.joy`, `tests/joy2/reject/pstruct_015_as_value.joy`

**25.3** The same arguments give the same type everywhere in the program: `Buffer(2 + 2, u8)` and `Buffer(4, u8)` are one type, and a constant that names an instance is that type. Instances are made in the order they are first needed. Tests: `tests/joy2/type/010_poly_structs.joy`

**25.4** `where c` after the parameters is a condition over them, worked out at compile time like a `#run` once per instance. When it is false, the use is an error that names the values (E0907). An instance needed to work out its own `where` condition is an error (E0910). Tests: `tests/joy2/type/010_poly_structs.joy`, `tests/joy2/reject/pstruct_003_where_false.joy`, `tests/joy2/reject/pstruct_014_where_cycle.joy`, `tests/joy2/reject/lang_129_map_key.joy`

**25.5** `X.P`, where `X` names an instance (written in place, or a constant of type `Type`) and `P` is a parameter, is the argument of that instance: a type, an integer constant, or a `bool` or enum constant. Tests: `tests/joy2/type/010_poly_structs.joy`, `tests/joy2/type/011_struct_patterns.joy`

**25.6** An instance's layout is worked out when its size is first needed, and at the latest at the end of checking, as every plain struct's is. So it may hold a pointer to an instance of the same struct, `next: *List(T)`. A struct that holds itself by value, directly or through other structs or instances, is one error, which names the chain of members (E0417). An instance that holds a new instance by value, and so on, may be at most 100 levels deep (E0908). Tests: `tests/joy2/type/010_poly_structs.joy`, `tests/joy2/reject/pstruct_001_cycle_two.joy`, `tests/joy2/reject/pstruct_002_self_inst.joy`, `tests/joy2/reject/pstruct_010_cycle_inst.joy`, `tests/joy2/reject/pstruct_011_depth.joy`, `tests/joy2/reject/pstruct_017_cycle_unused.joy`

**25.7** In the type of a polymorph's parameter, `Name(p1, p2)` is a pattern (24.2): it matches an instance of the struct `Name`, a `$NAME` argument takes the instance's argument, and an argument such as `*$T` is matched against the type argument. A polymorph's return type may be an instance of its compile-time names. The name `Name` is looked up in the module of the polymorph, so it names that module's struct even where another module has a struct with the same name. Tests: `tests/joy2/type/011_struct_patterns.joy`, `tests/joy2/reject/pstruct_012_no_match.joy`, `tests/joy2/type/012_same_name.joy`, `tests/joy2/reject/pstruct_016_other_module.joy`

**25.8** Instances are the same at compile time and at run time: an instance used in `#run` has the same layout and gives the same results (META-1). Tests: `tests/joy2/meta/023_struct_run.joy`

## 26. Type info and Any

**26.1** The runtime declares `TypeKind`, `TypeInfo`, `TypeField`, `EnumValueInfo`, `Any` and the procedure `type_info(t: Type) -> *TypeInfo`. `type_info` takes a constant or a run-time `Type` (E0501 for another type) and gives a pointer to the type's entry in a table that holds an entry for every type of the program; equal types give the same pointer. The entries are read-only. A program cannot cast a `Type` to an integer (E0524). Tests: `tests/joy2/meta/024_type_info.joy`, `tests/joy2/meta/034_type_values.joy`, `tests/joy2/meta/035_zero_type.joy`, `tests/joy2/reject/ti_005_type_info_arg.joy`, `tests/joy2/reject/ti_006_cast_to_u32.joy`

**26.2** An entry gives the type's kind, size and alignment, and for an integer or an enum whether it is signed. A pointer, slice or array gives its element type and an array its length. An enum gives its base type and its values, with names, in order. A struct gives its members in order, each with its name, type and offset. A procedure type gives its parameter types, with empty names, and its return types. A member's notes are written after its type, each `@` and a name (E0201 for `@` without a name or in any other place), and the entry lists them without the `@`. The context's type `Context` has a member `thread_index` of type `s64` (THREAD-1). Tests: `tests/joy2/meta/024_type_info.joy`, `tests/joy2/meta/026_thread_layout.joy`, `tests/joy2/reject/ti_001_note_name.joy`, `tests/joy2/reject/ti_002_note_place.joy`

**26.3** An entry's `name` is the type as Joy writes it: `s64`, `*Point`, `[4]*u8`, `(string, *Point) -> Color`, `Box(3, Point)` for an instance of a polymorphic struct. The type `[]u8` is named `string`, also inside other types. So a `Type` prints as its name through `type_info(t).name`. Tests: `tests/joy2/meta/027_type_names.joy`, `tests/joy2/meta/024_type_info.joy`

**26.4** A value of any other type, given where an `Any` is expected (a variable's initial value, an assignment, an argument, a returned value, a member of a literal), becomes an `Any`. Its `type` is the value's type, and `value` points at the value. An `Any` does not become a value of another type (E0501). A call that gives no value cannot become an `Any` (E0507). A returned value that becomes an `Any` must not be in the frame of the procedure that returns it. It must not be a local, a parameter, a member or element of one, or a value that is not a place, which is copied into the frame (E0549). A global, a value behind a pointer or an element of a slice may be returned. Tests: `tests/joy2/meta/025_any.joy`, `tests/joy2/lang/030_any_return.joy`, `tests/joy2/reject/ti_003_any_to_int.joy`, `tests/joy2/reject/ti_004_any_no_value.joy`, `tests/joy2/reject/ti_007_any_return_local.joy`, `tests/joy2/reject/ti_008_any_return_temporary.joy`

**26.5** When the value is a variable, a parameter, a global, a member, an element or a value behind a pointer, `value` is its address, so a change to the variable shows through the `Any`. Any other value is copied to a place of the procedure that makes the `Any`, and `value` points at the copy; that copy lives as long as the procedure's own variables. Tests: `tests/joy2/meta/025_any.joy`

**26.6** The table has the same contents at compile time and at run time: a struct used in `#run` has the same layout, members, notes and names, so `#run` and the program give the same results (META-3). This holds also for a struct or enum declared after the `#run` and reached only through other types, and for an instance of a polymorphic struct reached only through a pointer. Every instance is laid out, as every plain struct is. So a value cycle in an instance is E0417 even when the program uses the instance only through pointers. Tests: `tests/joy2/meta/024_type_info.joy`, `tests/joy2/meta/026_thread_layout.joy`, `tests/joy2/meta/028_late_types.joy`, `tests/joy2/meta/032_late_instances.joy`

## 27. build.joy and the build module

**27.1** `#import "name"` names the folder `name/` next to the current file when that folder has at least one `.joy` file. Otherwise it names `lib/name/` of `joyc`'s library, the first such folder with a `.joy` file found from the folder of `joyc` up, if there is one. Otherwise, when the `joy.lock` of the current folder has a package of that name, it names that package's folder (27.7); otherwise it is the folder next to the file, and the error for a folder that cannot be read (4.3). The library has `lib/runtime/` (20.4), `lib/build/`, the build module, `lib/notes/` (28.14), `lib/test/`, the test runner (32), and `lib/pkg/`, the package tool (27.7). Tests: `tests/joy2/meta/030_lib_import.joy`, `tests/joy2/meta/029_build_host.joy`

**27.2** `joy build` with no input files reads `build.joy` in the current folder as the program's module, which needs no `main`, and checks it. Then it runs `configure()`, a procedure `build.joy` must declare (E0401), at compile time like a `#run` (22.1), after the other top-level `#run`s. With no `build.joy` in the folder `joyc` stops with exit code 2. Tests: `tests/joyc/check_build.joy`

**27.3** The build module declares `add_file(path)`, which adds one source file; `add_folder(path)`, which adds every `.joy` file of a folder (not its subfolders) in name order, but not those for another system (4.3); `set_output(path)`, which names the `.exe`, `.dll` or `.obj`; `set_output_kind(kind)`, which makes the build write an `.exe` (`.EXE`, the default), a `.dll` (`.DLL`, 31.5) or an `.obj` (`.OBJ`, 31.6); `set_debug(on)`, where `false` leaves out the memory checks and the PDB as `--no-debug` does (31.7 to 31.9); `set_optimize(on)`, where `true` makes the program faster as `--optimize` does (31.17); `set_cpu(name)`, which sets the processor as `--cpu` does (39.12) and changes nothing for a target that is not x64; `set_trace(on)`, where `false` leaves out the stack traces as `--no-trace` does (31.2); `set_check(check, on)`, where `false` turns off a group of run-time checks (`Check`: `.BOUNDS`, `.CASTS`, `.MEMORY`, `.ESCAPES`, `.OVERFLOW`) as `--no-check` does (31.10); `set_target(os, arch)`, which sets the target as `--target` does (31.11), and is an error (E0801) for a target `joyc` does not know, and after an `add_folder`, whose files depend on the target; `set_window(on)`, `set_icon(path)` and `set_version_info(name, value)`, which do what `--window`, `--icon` and `--version-info` do (31.13); and `set_run_limits(steps, bytes)`. Each path is relative to the folder of `build.joy`, has no `..` part, and stays inside that folder; a file or folder that cannot be read is an error, and so is any other path (E0801). The procedures work only while `configure` runs; called anywhere else at compile time they are denied (E0801), and a program that calls one at run time stops with exit code 125 (28.14). Tests: `tests/joyc/check_build.joy`, `tests/joy2/sec/024_build_outside.joy`, `tests/joy2/lang/009_host_call_at_run_time.joy`

**27.4** Then `joyc` builds the program made of the files `configure` added, in that order and named as `configure` named them, as `joy build` with those input files would. The output is the path of `set_output`, or `-o` when the command line gives it, or the first file's name with `.exe`, `.dll` or `.obj` (34.1, 34.7, 34.8 and 35.1 for other targets). Other options of the command line, such as `--map`, apply too. `configure` that adds no file is an error (exit code 1). Tests: `tests/joyc/check_build.joy`

**27.5** `set_run_limits(steps, bytes)`, both above 0 (E0801), sets the step limit (E0802) and the memory limit (E0803) of every `#run` of the program in place of the defaults of 22.10. Tests: `tests/joyc/check_build.joy`

**27.6** `build.host` has the members `os` and `arch`, of the runtime's types `TargetOS` and `TargetArch`: the machine `joyc` runs on. It is a constant, so a program that imports the build module may use it at run time too, where it still describes the machine that built the program. `TARGET_OS` and `TARGET_ARCH` (23.7) describe the target. Tests: `tests/joy2/meta/029_build_host.joy`, `tests/joyc/check_build.joy`

**27.7** A package is a folder of Joy files with a `joy.pkg`, kept in a Git repository; a project lists the packages it uses in its own `joy.pkg` (`require <name> <version> <url>`, where the version is a tag `v<major>.<minor>.<patch>`). `joy get`, `joy update`, `joy audit` and `joy vendor` run `lib/pkg/`, a Joy program, in the interpreter, as `joy run` would. A package's name is 1 to 64 letters, digits, `_` and `-`, and not the name of a module of the library. `joy get` writes `joy.lock`: one line `package <name> <version> <commit> <sha256> <url>` per package, one version of each by minimal version selection. It puts each version's files, read-only, in the store (`JOY_STORE`, or `%LOCALAPPDATA%\joy\store`, or `~/.local/share/joy/store` on Linux) in a folder named by the SHA-256 of its content. It reads `joy.pkg` files and Git's objects as data, with no `.gitattributes` and no filters, and runs no code of a package. An import of a package (27.1) is `vendor/<name>/` when `joy vendor` made it and `vendor/<name>.sha` holds the SHA-256 of `joy.lock` (another one stops the build), else the store's folder when `<sha256>.ok` is there. A package that `joy.lock` names but the store lacks, and a line of `joy.lock` that `joyc` cannot read, stop the build. With a line `joy <version>` in the `joy.pkg` of the project or of a package it uses, a Joy that is older than that version stops. A package's `joy.pkg` may say `needs <action> <what>`, such as `needs c sqlite3` (22.13); the build stops unless `joy.lock` has `grant <name> <action> <what> <sha256>` for that content, which `joy get` writes for each `grant <name> <action> <what>` line of the project's `joy.pkg`. A line `bad <name> <sha256> <warn or stop> <id> <procedures> <text>` of `joy.lock` is a known problem of that content, which `joy audit` found. `joy build` and `joy test` report it when the program imports the package and has one of the procedures, or when `*` stands for them. It is a warning, or with `stop` an error (exit code 1) and no program is written. In stack traces, `#caller_location` and the PDB a package's file is `packages\<name>\<path>`, wherever the store or `vendor/` is (31.2). The rules of `joy.pkg`, `joy update`, minimum age, retractions, replacements, known problems, signatures and limits are in `../packages.md`. Tests: `tests/joyc/check_packages.joy`

**27.8** `build.joy` may declare `check_program()`, with the rules of the project. `joyc` runs it at compile time when the program has no errors, after its top-level `#run`s and before it writes anything. The target is that of the program. `build.declarations()` gives it a `[]Declaration` with the top-level declarations of the project's own files, by file and place: not those of the library, of packages and of `build.joy`, nor those in the branch of an `#if` that is not taken. A `Declaration` has its `kind` (`.PROCEDURE`, `.STRUCT`, `.UNION`, `.ENUM`, `.CONSTANT`, `.GLOBAL`, `.LIBRARY` or `.IMPORT`), its `name`, its `file` with `/` between folders, and its `line`. For a procedure with a body, `lines` counts from its name to its last `}`, and it is 1 for all others. `notes` has the names of a procedure's notes (28.13), and `target` the text after `#import` or `#library`. `build.error(d, message)` reports the error E0812 at declaration `d`, and then no program is written. Both work only in `check_program` (E0801). `joy build --rules build.joy` and `joy check --rules build.joy` run it for the files on the command line. Tests: `tests/joyc/check_build.joy`

## 28. Procedures: default values, named arguments, varargs, overloading, operators

**28.1** A parameter may have a default value, `name: T = value`, and a call may leave that parameter out: it then passes the value. The value is checked once, with the procedure's signature, in the procedure's module and with none of the caller's names. It may name the constants, globals and procedures of that module, but no parameter or local (E0401), and it must have the type `T` (E0501). It is computed again at each call that leaves it out, with the caller's context, in the order of the parameters. A parameter without a default value needs an argument (E0520). Tests: `tests/joy2/lang/001_defaults.joy`, `tests/joy2/reject/lang_016_default_type.joy`, `tests/joy2/reject/lang_018_missing_argument.joy`, `tests/joy2/reject/lang_019_default_local.joy`

**28.2** Default values work for `#c_abi` procedures and for the procedures of other modules. A polymorphic procedure cannot have default values in phase 2 (E0913). Tests: `tests/joy2/lang/001_defaults.joy`, `tests/joy2/reject/lang_015_poly_default.joy`

**28.3** A named argument, `name = value`, gives its value to the parameter of that name (E0535 if there is none). Arguments without a name come first and go to the parameters in order (E0537 after a named one); named arguments follow in any order. A parameter gets one argument (E0536). The arguments are computed in the order they are written in the call, left to right, not in the order of the parameters; the default values of the parameters the call leaves out are computed after them, in parameter order. Tests: `tests/joy2/lang/002_named.joy`, `tests/joy2/lang/028_arg_order.joy`, `tests/joy2/reject/lang_003_named_unknown.joy`, `tests/joy2/reject/lang_004_named_twice.joy`, `tests/joy2/reject/lang_005_positional_after_named.joy`, `tests/joy2/reject/lang_018_missing_argument.joy`

**28.4** Named arguments, default values and varargs need a procedure called by its name: a procedure of the module, of another module (`m.f`), a polymorph or an overloaded name. A procedure type has only the types of its parameters, so a call through a procedure value gives every argument in order, with no name and no `..` (E0538). Tests: `tests/joy2/lang/002_named.joy`, `tests/joy2/reject/lang_006_named_through_value.joy`

**28.5** The last parameter may be a varargs parameter, `args: ..T`. In the procedure it is a `[]T`. A call gives it all the arguments left after the other parameters, any number, also none, each converted to `T` as an argument is; with `..Any` each becomes an `Any` (26.4). The slice points at a copy of the values that lives as long as the caller's own variables. A varargs parameter must be the last one and has no default value, and the only varargs of a `#foreign` procedure are C varargs, `args: ..Any` (31.4; E0540); a polymorph has none in phase 2 (E0913). Tests: `tests/joy2/lang/003_varargs.joy`, `tests/joy2/reject/lang_007_varargs_not_last.joy`, `tests/joy2/reject/lang_017_varargs_foreign.joy`, `tests/joy2/reject/lang_015_poly_default.joy`

**28.6** `..x` as the last argument passes the slice or fixed array `x` as all the varargs, and so does naming the varargs parameter, `args = x`. Its elements are not converted: for `..T` they must be of type `T` (E0501), so an `[3]s64` cannot go to `..Any`. `..` needs a varargs parameter, and no other argument may go to it (E0541). Tests: `tests/joy2/lang/003_varargs.joy`, `tests/joy2/reject/lang_008_spread_without_varargs.joy`, `tests/joy2/reject/lang_020_spread_twice.joy`, `tests/joy2/reject/lang_031_spread_convert.joy`

**28.7** The runtime's `print(format: string, args: ..Any)` writes `format` to standard output, each `%` replaced by the next argument and `%%` by one `%`. A `%` with no argument left is written as it is, and arguments left over are not written. An integer is written in decimal, signed or not as its type is. A float is written with up to 6 digits after the point and at least one (from 10^15 up: one digit before the point and `e` with the power of ten). A `bool` is written as `true` or `false`. A pointer or procedure is written as `null` or `0x` and hex digits. A `string` is written as its bytes. A slice or fixed array is written as `[1, 2, 3]`. A struct is written as `{x = 1, y = 2}`. An enum is written as the name of its value, or the number if it has none. A `Type` is written as its name (26.3). An `Any` is written as the value in it. Tests: `tests/joy2/lang/004_print.joy`, `tests/joy2/lang/031_enum_print_unsigned.joy`

**28.8** Procedures of one name in one module, `#foreign` ones and polymorphs too, are overloads of that name. Two of them with the same parameter types are an error (E0402): the names of the parameters and the return types do not tell them apart. A call of the name, also as `m.f` from another module, takes one of them by its arguments (28.9); if none takes the arguments (their number, names or types) the call is an error (E0543). Tests: `tests/joy2/lang/005_overload.joy`, `tests/joy2/reject/lang_010_overload_none.joy`, `tests/joy2/reject/lang_012_overload_same_params.joy`

**28.9** Each procedure that takes the arguments gets a cost for each argument: 0 when the argument has the parameter's type, more for a conversion. An integer constant costs the size of the integer type it goes to, so the smallest type that holds it is best, and a float type more. A float literal prefers `f64` to `f32`. A string literal prefers `string` to `*u8`. An array going to a slice costs 1. A short procedure literal (18.5) goes to any procedure type with its number of parameters, at cost 0. Any argument going to an `Any` costs more than any other conversion. The call takes the procedure whose cost for every argument is at most the cost of every other procedure, and differs from it. If there is no such procedure, the call is an error (E0542). The choice does not depend on the order of the declarations. Tests: `tests/joy2/lang/005_overload.joy`, `tests/joy2/lang/058_short_literal.joy`, `tests/joy2/reject/lang_009_overload_ambiguous.joy`

**28.10** The polymorphs of an overloaded name are tried only when no other procedure of the name takes the arguments. If one of them takes their number and names, the call takes it. If several do, exactly one must also take the types of the arguments (E0542 for several, E0543 for none). An overloaded name is not a value (E0544). Tests: `tests/joy2/lang/005_overload.joy`, `tests/joy2/reject/lang_011_overload_value.joy`, `tests/joy2/lang/055_operators_poly.joy`, `tests/joy2/reject/lang_061_operator_poly_none.joy`

**28.11** `#caller_location` as the whole default value of a parameter of the runtime's type `SourceLocation :: struct { file: string; line: s64; column: s64; }` is the place of the call that leaves the parameter out. That place is the file as `joyc` names it, and the line and column of the call, also in `#run`. It is an error anywhere else, and for a parameter of another type (E0545). The runtime's `assert` takes `loc: SourceLocation = #caller_location` as its third parameter and gives the handler its file and line. Tests: `tests/joy2/lang/006_caller_location.joy`, `tests/joy2/reject/lang_013_location_type.joy`, `tests/joy2/reject/lang_014_location_place.joy`

**28.12** `#must_use` after the return types of a procedure means a call of it may not stand alone as a statement, which would drop its result (E0623); it may be kept, passed or returned. A procedure that returns nothing cannot be `#must_use` (E0206). `#must_use`, `#c_abi` and notes may come in any order. Tests: `tests/joy2/lang/007_must_use.joy`, `tests/joy2/reject/lang_001_must_use.joy`, `tests/joy2/reject/lang_002_must_use_no_result.joy`

**28.13** A procedure may have notes after its signature, each `@` and a name, any number, before `where`, `#foreign` or its body. Tests: `tests/joy2/lang/008_notes.joy`, `tests/joy2/lang/007_must_use.joy`

**28.14** The notes module, `lib/notes/` (`#import "notes"`), gives compile-time code the procedures with a note: `count(note)` and `name(note, i, buf, size)`, and `procedures_with(note)`, a `[]string` of the names, sorted by their bytes, each once (an overloaded name once). The note is written without or with its `@`. A procedure in an `#if` branch not taken is not there. `count` and `name` are host calls of the library `"joyc"`, like the build module's (27.3): a program that calls one at run time stops with exit code 125. Tests: `tests/joy2/lang/008_notes.joy`, `tests/joy2/lang/009_host_call_at_run_time.joy`

**28.15** `operator + :: (a: V, b: V) -> V { ... }` at top level declares an operator for structs: one of `+` `-` `*` `/` `==` `<`, or `[]` (28.18), or `for` (28.20). It is a procedure with two parameters and one result; `-` may also have one parameter, and is then the prefix `-`. At least one parameter must have a struct type that the same module declares; unions, enum unions and instances of polymorphic structs count too. `==` and `<` must return `bool`. An operator has no default values and no varargs, and it cannot be `#foreign` or `#export`. A declaration that breaks one of these rules is an error (E0558), for a polymorph when an instance is made. Two operators with the same parameter types are E0402. `operator` is not a keyword, and a stack trace names the procedure `operator +`. Tests: `tests/joy2/lang/054_operators.joy`, `tests/joy2/lang/055_operators_poly.joy`, `tests/joy2/lang/057_operator_fail.joy`, `tests/joy2/reject/lang_047_operator_no_struct.joy`, `tests/joy2/reject/lang_048_operator_bool.joy`, `tests/joy2/reject/lang_049_operator_params.joy`, `tests/joy2/reject/lang_050_operator_default.joy`, `tests/joy2/reject/lang_053_operator_other_struct.joy`, `tests/joy2/reject/lang_057_operator_twice.joy`, `tests/joy2/reject/lang_060_operator_percent.joy`

**28.16** `+` `-` `*` `/` `==` or `<` with a struct as an operand calls an operator. It is one of the module that declares the left operand's struct; when none of those takes the operands, it is one of the module of the right operand's struct. The operators need no import, but one after `#private` is for its file only (E0427). The operators of a module are overloads: the operands choose one as arguments do (28.9, 28.10), and a constant operand takes the type of the parameter. A struct without the operator is E0516, and operands that no operator takes are E0543. `u == .NAME` for an enum union `u` always compares its tag. Tests: `tests/joy2/lang/054_operators.joy`, `tests/joy2/lang/055_operators_poly.joy`, `tests/joy2/lang/056_operators_module.joy`, `tests/joy2/reject/lang_054_operator_private.joy`, `tests/joy2/reject/lang_055_operator_operands.joy`, `tests/joy2/reject/lang_056_operator_missing.joy`

**28.17** The other comparisons follow from these two: `a != b` is `!(a == b)`, `a > b` is `b < a`, `a <= b` is `!(b < a)` and `a >= b` is `!(a < b)`. The operands are still computed left to right. `a += b` is `a = a + b`, but the place of `a` is computed once; the operator must give the type of `a` (E0501). `-=`, `*=` and `/=` work the same way. Tests: `tests/joy2/lang/054_operators.joy`, `tests/joy2/reject/lang_059_operator_assign_type.joy`

**28.18** `operator [] :: (m: *M, i: I) -> *T { ... }` gives a struct `M` an index: `m[i]` is `operator [](*m, i).*`. So one operator serves to read an element, to assign to it and to take its address. The first parameter must be a pointer to a struct of the module, and the result must be a pointer (E0558). The struct in `m[i]` must be a place (E0518). The index may have any type. A pointer `p` to a struct is still indexed as a pointer: `p[i]` is the struct at place `i`. Tests: `tests/joy2/lang/054_operators.joy`, `tests/joy2/lang/055_operators_poly.joy`, `tests/joy2/reject/lang_051_operator_index_value.joy`, `tests/joy2/reject/lang_052_operator_index_result.joy`, `tests/joy2/reject/lang_058_operator_index_place.joy`

**28.19** An operator runs at compile time like any procedure. `a + b` with a struct is a call, so it is not a constant expression (6.2), and a constant with its value needs `#run`. Tests: `tests/joy2/lang/055_operators_poly.joy`

**28.20** `operator for` lets a `for` loop go over a struct. `operator for :: (s: *S) -> T, bool { ... }` gives the next value of the loop, or `false` at its end; then the value is not used. `for x in s` calls it with `*s` before each pass, so `s` is the state of the loop. A struct `L` that is not its own state has `operator for :: (l: *L) -> S { ... }`, which makes the state `S`. `for x in l` calls it once, before the loop. An operator may give two values and the `bool`, for `for key, value in m`; with one variable the second value is dropped. When it gives one value, a second variable counts the passes from 0, as an `s64`. Tests: `tests/joy2/lang/062_for_struct.joy`, `tests/joy2/lang/063_for_struct_fail.joy`

**28.21** The parameter of `operator for` must be a pointer to a struct of the module, and the result one of the forms of 28.20 (E0558). A struct whose module has no `operator for` is E0616 in a loop, and one that none of them takes is E0543. A state whose operator makes a state again is E0558 at the loop. The value of the loop need not be a place: a loop over `f()` or over a constant uses a copy. A pointer to a struct has no loop; `for x in p.*` goes over what it points at. `for *x` and `for <` are for slices and arrays (E0625). In all else the loop is one of section 19, with labels too (30.3). Tests: `tests/joy2/lang/062_for_struct.joy`, `tests/joy2/reject/lang_078_for_struct_none.joy`, `tests/joy2/reject/lang_079_for_struct_result.joy`, `tests/joy2/reject/lang_080_for_struct_values.joy`, `tests/joy2/reject/lang_081_for_struct_value.joy`, `tests/joy2/reject/lang_082_for_struct_params.joy`, `tests/joy2/reject/lang_083_for_struct_pointer.joy`, `tests/joy2/reject/lang_084_for_struct_back.joy`, `tests/joy2/reject/lang_085_for_struct_no_next.joy`, `tests/joy2/reject/lang_086_for_struct_state_state.joy`

## 29. Data: member defaults, using, union, enum_flags, [..]T, ---, enum union, #align

**29.1** A struct member may have a default value, `name: T = value`, after its type and before its notes. The value is checked with the struct's layout, in the struct's module, and must have type `T` (E0501). It must be a constant: a number, `true` or `false`, an enum value, a `Type`, or `null` (E0424); so a member of a struct, array, slice or string type has no default value of its own (E0424). `= ---` says the member has none. Tests: `tests/joy2/lang/010_member_defaults.joy`, `tests/joy2/reject/data_001_default_not_const.joy`, `tests/joy2/reject/data_002_default_aggregate.joy`

**29.2** A new value of a type starts with the default values of the type's members, also of members of its members and of the elements of its arrays. It starts with zero bytes everywhere else (a member with `= ---` or with no default value is zero). This holds for a variable declared with a type and no value, for the members a literal leaves out, for a global with no value, and for `new(T)` of the runtime, for a `T` of any size. A union starts as zero bytes. `#run` and the program give the same values. Tests: `tests/joy2/lang/010_member_defaults.joy`, `tests/joy2/lang/029_new_big.joy`

**29.3** `using name: T` declares a member whose own members are members of the struct too: `v.x` is `v.name.x`. `T` must be a struct or a pointer to a struct (E0426); through a pointer, `v.x` reads through it. A using member's members may come through its own using members. A member of the struct itself comes first; a name that two using members have is an error where it is used (E0546). Tests: `tests/joy2/lang/011_using.joy`, `tests/joy2/reject/data_004_using_member_type.joy`, `tests/joy2/reject/data_006_using_members_twice.joy`

**29.4** `using p: T` on a parameter makes the members of `p` (as 29.3) names of the procedure's body: `x` is `p.x`. `T` must be a struct or a pointer to a struct (E0426). The parameter's own name is the parameter. A name that a local, another parameter or a declaration of the module also has is an error where it is used (E0404), and so is a name that two using parameters have (E0546). The runtime's names give way to members. Tests: `tests/joy2/lang/011_using.joy`, `tests/joy2/reject/data_005_using_param_type.joy`, `tests/joy2/reject/data_007_using_params_twice.joy`, `tests/joy2/reject/data_008_using_shadow.joy`

**29.5** `Name :: union { members }` declares an untagged union: a struct whose members are all at offset 0, of the size of the largest member rounded up to the largest alignment. Reading a member reads the bytes of the union as that member's type. A member of a union has no default value (E0425), and a literal of a union gives at most one member (E0547). A union may be a using member. Tests: `tests/joy2/lang/012_union.joy`, `tests/joy2/reject/data_003_union_default.joy`, `tests/joy2/reject/data_009_union_literal.joy`

**29.6** `Name :: enum_flags [type] { values }` declares an enum whose value with no `::` is the previous value times 2, or 1 for the first value and after a value 0 (E0701 or E0706 past the base type). `|`, `&` and `^` take two values of the same enum_flags and give one of that type, and `~` takes one; with `.NAME` on both sides they take the expected type. On a plain enum they are errors (E0516). Two constant values give a constant, and so does `~` on a constant value, in the bytes of the base type; so a constant declaration, a global or a member default may be `.A | .B` or `~F.A`. Tests: `tests/joy2/lang/013_enum_flags.joy`, `tests/joy2/lang/032_flags_not_const.joy`, `tests/joy2/reject/data_010_flags_or_plain_enum.joy`

**29.7** `[..]T` is a resizable array of `T`: 40 bytes with the members `data: *T`, `count: s64`, `allocated: s64` and `allocator: Allocator`, in that order (E0513 for another name). It is indexed with a bounds check on `count`, sliced and looped over like a slice, and it is a `[]T` where one is expected (the slice of its `count` items; E0501 for another element type). It starts empty, with no memory. It cannot be the result of a `#run` (E0806). `T` need not be laid out yet, so a struct may hold a `[..]` of itself. Tests: `tests/joy2/lang/014_resizable.joy`, `tests/joy2/reject/data_011_resizable_member.joy`, `tests/joy2/reject/data_012_resizable_run.joy`, `tests/joy2/reject/data_014_resizable_to_slice.joy`

**29.8** The runtime's `array_add(a: *[..]$T, item: T)` adds an item at the end, `array_reserve(a, n)` makes room for `n` items. `array_remove(a, i)` takes item `i` out and moves the items after it one place down. `array_remove_unordered(a, i)` puts the last item in its place, which is faster. An `i` that is not the index of an item goes to the assert handler. `array_reset(a)` makes the array empty and keeps its memory, and `array_free(a)` gives the memory back and makes it empty. Growth asks for at least twice the room, and at least 8 items, with `RESIZE` of the array's allocator. At its first growth an array with no allocator takes the context's allocator and keeps it, also for later growth and `array_free` outside that context (MEM-1). Tests: `tests/joy2/lang/014_resizable.joy`, `tests/joy2/lang/064_array_remove.joy`, `tests/joy2/lang/065_array_remove_fail.joy`, `tests/joy2/ctx/009_resizable_allocator.joy`

**29.9** `---` as the value of a variable with a type, `x: T = ---;`, says it has no first value: a variable in memory keeps the bytes it had, so the program must store before it reads. A global with `---` and a member with `= ---` start as zero bytes, also when their type has default values. `---` needs the type (E0201 for `x := ---;`). Tests: `tests/joy2/lang/015_uninit.joy`, `tests/joy2/lang/040_uninit_loop.joy`, `tests/joy2/reject/data_013_uninit_no_type.joy`

**29.10** In a polymorphic procedure's parameter type, `[..]P` is a pattern that matches a `[..]T` (24.2), and `[]P` matches a `[..]T` too. Tests: `tests/joy2/lang/014_resizable.joy`

**29.11** A `[..]T` has the type info kind `RESIZABLE`, with its element type, and a union the kind `UNION`, with its members; `print` writes a `[..]T` as a slice and a union by its name. Tests: `tests/joy2/lang/012_union.joy`, `tests/joy2/lang/014_resizable.joy`

```ebnf
enum_union  = NAME "::" "enum" "union" [ "(" params ")" [ "where" expr ] ] "{" { NAME [ ":" type ] ";" } "}" ;
```

**29.12** `Name :: enum union { members }` declares a tagged union: a value of it holds one of the members, and knows which one. A member with a type has a value of that type; a member with only a name has none. A member has no default value (E0425) and no `using` (E0426), and two members have different names (E0410). With parameters it is polymorphic, as a struct is (section 25). In memory the number of the member comes first, from 0 in the order of the declaration, in a `u8`, or in a `u16` or `u32` when there are too many members. All values are at the same place after it. Tests: `tests/joy2/lang/050_enum_union.joy`, `tests/joy2/lang/051_enum_union_types.joy`, `tests/joy2/reject/data_020_enum_union_default.joy`, `tests/joy2/reject/data_021_enum_union_using.joy`

**29.13** `Name{MEMBER = value}` is one that holds this member (E0557 when the literal does not give one value by name). `Name.MEMBER`, or `.MEMBER` where the type is known, is one that holds a member with no value (E0555 for a member that has one). A new one with no initial value holds the first member, with the starting value of its type (29.2). Tests: `tests/joy2/lang/050_enum_union.joy`, `tests/joy2/reject/data_015_member_needs_value.joy`, `tests/joy2/reject/data_017_enum_union_literal.joy`

**29.14** `u.MEMBER` is the value of the member, a place like a struct member: it can be read, assigned, and have its address taken. When `u` holds another member, the program writes `<file>:<line>:<column>: the enum union holds another member` to standard error and ends with exit code 124, in every kind of build; in a `#run` it is E0805. `#no_bounds_check` turns this check off. Only an assignment to all of `u` makes it hold another member. A pointer to a value is not checked again when it is used. A member with no value cannot be used so (E0556). Tests: `tests/joy2/lang/050_enum_union.joy`, `tests/joy2/lang/052_enum_union_fail.joy`, `tests/joy2/reject/data_016_member_no_value.joy`

**29.15** `u == .MEMBER` and `u != .MEMBER` tell whether `u` holds the member. Two enum unions cannot be compared (E0516). `switch u` has cases of the form `.MEMBER`, and with `#all_cases` every member must have a case (E0621). Tests: `tests/joy2/lang/050_enum_union.joy`, `tests/joy2/reject/data_018_enum_union_compare.joy`, `tests/joy2/reject/data_019_enum_union_case.joy`

**29.16** An enum union has the type info kind `ENUM_UNION`. Its `values` are the names of all members with their numbers, its `fields` are the members that have a value, and its `elem` is an enum of the names. `print` writes the name of the member it holds, with the value in parentheses after it if there is one. Tests: `tests/joy2/lang/051_enum_union_types.joy`

**29.17** `#align N` puts a value at an address that is a multiple of N. It stands after the type of a variable, a global or a member, before its value and notes: `lanes: [16]f32 #align 64 = ---;`. Before the `{` of a struct, a union or an enum union, `Name :: struct #align N {`, it is for every value of that type. N is a constant, a power of two from 1 to 4096, and not less than the type needs without it (E0562). The size of a struct is rounded up to its alignment, so all elements of an array of it have that alignment. The layout is that of C's `_Alignas`. A copy of a value in another variable has the alignment of its type, not that of the first variable. Tests: `tests/joy2/lang/067_align.joy`, `tests/link/run_link.joy`, `tests/abi/check_so.joy`, `tests/dbg/run_dbg.joy`, `tests/joy2/reject/lang_088_align_not_power.joy`, `tests/joy2/reject/lang_089_align_too_big.joy`, `tests/joy2/reject/lang_090_align_member_less.joy`, `tests/joy2/reject/lang_091_align_struct_less.joy`, `tests/joy2/reject/lang_092_align_not_const.joy`, `tests/joy2/reject/lang_093_align_no_type.joy`

**29.18** An allocator gives memory at a multiple of 16. So `new`, `array_add` and `array_reserve` take only a `T` whose alignment is at most 16 (E0907). For more, allocate more bytes and choose the address in them. C compilers differ in how they pass a struct whose alignment `#align` raises. A `#c_abi` procedure can neither have such a parameter nor return such a value (E0563), but it can have a pointer to one. A slice of such a type cannot be the result of a `#run` (E0806). Tests: `tests/joy2/reject/lang_094_align_to_c.joy`, `tests/joy2/reject/lang_095_align_from_c.joy`, `tests/joy2/reject/lang_099_align_from_c_order.joy`, `tests/joy2/reject/lang_096_align_run_slice.joy`, `tests/joy2/reject/lang_097_align_new.joy`, `tests/joy2/reject/lang_098_align_array_add.joy`

## 30. Statements and text: for *, reverse loops, labels, #no_bounds_check, #string, #private, int and float, cast_checked, UTF-8, FLOAT-1

**30.1** `for *x in s` runs over the elements of a slice, a fixed array or a `[..]T` as 19.2 does, but `x` is a pointer to the element, so the body can change it; `for *x, i in s` also gives the index. A range loop has no `*` (E0625). Tests: `tests/joy2/lang/016_for_pointer.joy`, `tests/joy2/reject/lang_023_for_pointer_range.joy`

**30.2** `for < i in a..<b` runs `i` from `b - 1` down to `a`, and `for < i in a..b` from `b` down to `a`. Both ends are computed once, `a` first. An inclusive loop may end at the smallest value of its type. `for < x in s` and `for < x, i in s` run over the elements from the last to the first, and `for < *x in s` is 30.1 backward. Tests: `tests/joy2/lang/017_reverse.joy`

**30.3** `name: while` and `name: for` give a loop a label. `break name;` leaves the loop with that label, and `continue name;` goes on with its next step, from inside loops in it; the defers of the blocks left run, innermost first. The loop must be around the statement (E0624), and a loop inside another may not repeat its label (E0626). Labels are names of their own: a label may have the name of a variable. Tests: `tests/joy2/lang/018_labels.joy`, `tests/joy2/reject/lang_021_label_unknown.joy`, `tests/joy2/reject/lang_022_label_twice.joy`

**30.4** `#no_bounds_check { ... }` is a block whose indexing and slicing, also in its defers, are not checked (13.7); out of range, they are undefined. It may also stand before the body of a procedure, as `#wrap` does (9.7), and both may stand there. Procedures that the block calls check their own code, and the checks are on again after the block. `cast_checked` (30.8) is still checked. Tests: `tests/joy2/lang/019_no_bounds_check.joy`, `tests/joy2/lang/020_no_bounds_lexical.joy`, `tests/joy2/lang/026_cast_check_fail.joy`, `tests/joy2/lang/053_wrap.joy`

**30.5** `#string NAME`, then the line end, starts a string literal whose text is the lines after it up to the first line that starts with `NAME` (spaces and tabs before it allowed, and no name character right after it). The line end before that line is not part of the text; each CR LF in the text is LF. The text has no escapes and no comments, and it is zero-terminated like other literals (13.3). The source goes on right after the closing `NAME`. A `#string` with no name or with more on its line is E0113; one with no closing line is E0114. Tests: `tests/joy2/lang/021_here_string.joy`, `tests/joy2/lang/022_here_string_crlf.joy`, `tests/joy2/reject/lang_028_string_no_name.joy`, `tests/joy2/reject/lang_029_string_open.joy`

**30.6** `#private` at the top level of a file makes the declarations after it, to the end of that file, visible to code of that file only. The names stay in the module, so they may not be declared again in it, but code in another file, of the module or of another module, cannot use them (E0427). An overload after `#private` is left out of its name's overload set for calls from another file; when no other procedure takes the arguments, the call is E0427. Code that an `#insert` adds at the top level is not in a file and sees no private names. `#private` inside an `#if` is E0207. Tests: `tests/joy2/lang/023_private.joy`, `tests/joy2/reject/lang_025_private_load.joy`, `tests/joy2/reject/lang_026_private_import.joy`, `tests/joy2/reject/lang_027_private_in_if.joy`, `tests/joy2/lang/033_private_overload.joy`, `tests/joy2/reject/lang_030_private_overload.joy`

**30.7** `int` is another name for `s64`, and `float` for `f64`: the same types. Like `Type`, they are not reserved: a declaration of the name in a module hides the built-in one there. Tests: `tests/joy2/lang/024_int_float.joy`

**30.8** `cast_checked(T) x` converts an integer, an enum or a float `x` to integer type `T` as `cast` does, when the value fits in `T`. A float fits when it is not NaN and its value without the fraction is in `T`'s range. Otherwise the program writes `<file>:<line>:<column>: cast check failed` to standard error and ends with exit code 124, and a `#run` stops with E0805. Another `T` or another kind of `x` is E0548. `cast` itself is not checked: an integer keeps its low bytes. Tests: `tests/joy2/lang/025_cast_checked.joy`, `tests/joy2/lang/026_cast_check_fail.joy`, `tests/joy2/reject/lang_024_cast_checked_float.joy`, `tests/joy2/reject/meta_021_cast_checked_run.joy`

**30.9** (STR-1) A source file is UTF-8. Comments, strings and `#string` texts may hold any valid UTF-8 character; a string holds its bytes and `count` counts bytes. A byte that does not start a valid character there is E0101: a continuation byte with no start, an overlong form, a surrogate (U+D800 to U+DFFF), a value over U+10FFFF, or a character cut short. Outside comments and strings only the bytes of 1.1 are allowed, so a byte order mark at the start is E0101 too. Tests: `tests/joy2/lang/027_utf8.joy`, `tests/joy2/reject/str_001_bad_byte_in_string.joy`, `tests/joy2/reject/str_002_overlong.joy`, `tests/joy2/reject/str_003_surrogate.joy`, `tests/joy2/reject/str_004_cut_short.joy`, `tests/joy2/reject/str_005_bad_continuation.joy`, `tests/joy2/reject/str_006_above_max.joy`, `tests/joy2/reject/str_007_lone_continuation.joy`, `tests/joy2/reject/str_008_outside_text.joy`, `tests/joy2/reject/str_009_bom.joy`

**30.10** (FLOAT-1) Float arithmetic, conversions and comparisons give the same bits in `#run` as in the program, as 12.1 to 12.6 say. A NaN made from operands that are none is the default NaN of the target's processor: its sign bit is 1 on x64 and 0 on arm64. An integer converted to `f32` is rounded once. Tests: `tests/joy2/meta/031_float1.joy`

## 31. Programs on Windows

**31.1** A program that `joy build` writes is loaded at a random address (ASLR). Every procedure that pushes a register or takes stack space has unwind data (`.pdata` and `.xdata`), so Windows, debuggers and profilers walk the stack through Joy frames. Tests: `tests/joy2/trace/001_stack_walk.joy`

**31.2** Some failures write a stack trace. These are a failed bounds check, `cast_checked` or `assert`, an integer overflow, a failed check of `#no_alias` (41.3), and an exception that the program does not handle (an access violation, an integer division by zero, a stack overflow). The program then writes to standard error, after the message, a stack trace. The trace has one line `  <file>:<line>: <procedure>` per frame, innermost first. Here `<line>` is the line of the statement the frame is at (where it starts). For the frame of a failed bounds check or `cast_checked`, or of an integer overflow, it is the line of the check. Frames of the runtime are left out, and so are frames of other modules, such as a Joy `.dll` the program calls, which traces its own frames only. After 64 frames the trace ends with a line `  ...` when there are more. A call through a null procedure value is an access violation traced from the call. For an exception the message is `<what> (exception 0x<code>)` and the exit code is the exception code. `joy run` writes the same, except for a stack overflow: the interpreter stops first at its own depth limit, 100,000 calls as in 22.10, with exit code 3. In these traces, in the messages of 13.7 and 30.8 and in `#caller_location` (28.11), a file is named by its path relative to the folder `joyc` runs in. A relative path is written as it was given, and an absolute one is made relative, with `\` between folders. A file of `joyc`'s library is `lib\<path>` and a package's file `packages\<name>\<path>` (27.7), so the program does not depend on where the project, `joyc` or the package store is. With `joy build --no-trace` there is no trace, and the program does not hold the names of its files and procedures. A program for `wasm32-wasi` has none with `--no-debug` either. Tests: `tests/joy2/trace/002_bounds.joy`, `tests/joy2/trace/003_cast_checked.joy`, `tests/joy2/trace/004_assert.joy`, `tests/joy2/trace/005_access_violation.joy`, `tests/joy2/trace/006_divide_by_zero.joy`, `tests/joy2/trace/007_null_call.joy`, `tests/joy2/trace/008_deep_trace.joy`, `tests/joy2/trace/009_lines_after_run.joy`, `tests/joy2/trace/011_no_alias.joy`

**31.3** `#export` after the signature of a procedure, in any order with `#c_abi`, `#must_use` and notes, exports it under its name from a `.dll` or `.obj`, and makes it `#c_abi` (20.7). In an `.exe` it changes nothing else. A `#foreign` procedure, a procedure type and a polymorphic procedure cannot be `#export` (E0550), and two `#export` procedures of one program cannot have the same name, also as overloads (E0551). Tests: `tests/joy2/lang/035_export.joy`, `tests/joy2/reject/lang_032_export_foreign.joy`, `tests/joy2/reject/lang_033_export_type.joy`, `tests/joy2/reject/lang_034_export_poly.joy`, `tests/joy2/reject/lang_035_export_twice.joy`

**31.4** `args: ..Any` as the last parameter of a `#foreign` procedure means C varargs, as in C's `printf`. The arguments after the fixed ones keep their own types, and each is passed as C passes an argument of a variadic procedure. An integer or enum narrower than 32 bits is widened to 32 bits by its sign. A `bool` is passed as a 32-bit integer and an `f32` as an `f64`. A struct is passed by the rule for structs (1, 2, 4 or 8 bytes in a register, otherwise the address of a copy). A float among the first four arguments is in its integer register too. A string literal there is a C string, `*u8`. Integers, floats, bools, enums, pointers, procedures and structs other than `Any` can be passed. A string or slice value, an array, a vector, a struct with a vector, an `Any` or a `Type` cannot, and C varargs cannot be passed by name or with `..` (E0552). Such a procedure can only be called by its name, not used as a value (E0553). `joy run` makes these calls, and those of all other foreign procedures, as a built program does. There too a C procedure can call the program's procedures, by a procedure value or by the name of an `#export` one, and from a thread that it made itself. Only vectors cannot go from or to C in `joy run` (E0563). A `#run` calls only the procedures of 22.8 and 22.13. Tests: `tests/joy2/lang/034_c_varargs.joy`, `tests/abi/run_abi.joy`, `tests/link/run_link.joy`, `tests/joy2/reject/lang_017_varargs_foreign.joy`, `tests/joy2/reject/lang_036_c_varargs_string.joy`, `tests/joy2/reject/lang_037_c_varargs_any.joy`, `tests/joy2/reject/lang_038_c_varargs_spread.joy`, `tests/joy2/reject/lang_113_c_varargs_vector.joy`, `tests/joy2/reject/lang_039_c_varargs_value.joy`

**31.5** `joy build --dll` writes a `.dll` instead of an `.exe`: its name is that of `-o`, or the first file's name with `.dll`. The program needs no `main`, and a `main` it has is an ordinary procedure; `joy check --dll` checks it the same way. The `.dll` exports each `#export` procedure under its name, and nothing else. The runtime starts (`runtime_init`) when Windows loads the `.dll`, and each `#export` procedure starts it first if it has not started, so C code may call one at any time. The `.dll` leaves exceptions that nothing handles to the program that loaded it; a failed bounds check, `cast_checked` or `assert` still writes its message and stack trace and ends the process (28.14). Tests: `tests/abi/check_dll.joy`, `tests/joyc/check_build.joy`

**31.6** `joy build --obj` writes a COFF object file instead of an `.exe`, for a C program to link with `link.exe` or `lld-link`: its name is that of `-o`, or the first file's name with `.obj`. The program needs no `main`, also for `joy check --obj`. Its only external symbols are the `#export` procedures, under their names, and `__imp_<name>` for each `#foreign` procedure, which the C program's linker takes from the import library of the procedure's DLL. For the runtime that is `kernel32.lib`; the C program names the others. The runtime starts on the first call of an `#export` procedure. A failure in the Joy code behaves as in a `.dll` (31.5). Tests: `tests/abi/check_obj.joy`, `tests/joyc/check_build.joy`

**31.7** `joy build` of an `.exe` or a `.dll` also writes a PDB next to it, with its name and `.pdb`, and names that file in the image's debug directory. So a debugger such as cdb or WinDbg sets a breakpoint by file and line, steps by line, and shows the procedure, file and line of each Joy frame in the call stack. The start code is `joy_start` and the stack probe `joy_probe`. The paths in the PDB are those of 31.2, with `\` between folders; for a build from `build.joy` they are relative to its folder. The same input gives the same `.exe`, `.dll`, `.obj` and PDB bytes, also when the project is in another folder. The code that reports a failed check has no line in the PDB, so that a breakpoint finds one place for its line; the trace of 31.2 has the line. With `--no-debug`, and for an `.obj`, there is no PDB. Tests: `tests/dbg/run_dbg.joy`, `tests/joyc/check_repro.joy`

**31.8** An `.exe` of a debug build (not `--no-debug`) tracks the blocks of the default context's allocator. When `main` returns with blocks not freed, it writes `leak: <n> blocks, <bytes> bytes not freed` on standard error, then the first 10 of them in the order they were allocated. Each is written as `<size> bytes, allocated at` and the stack of its allocation as in 31.2. The exit code stays `main`'s. A free or resize of memory the allocator did not give writes `free of memory that is not allocated (not from this allocator)` and the stack trace, and exits with 125. A freed block is filled with `0xDD` and kept for a while before it goes back to the heap: fewer than 4,096 blocks and at most 1 MB are kept, and the oldest goes first. A free or resize of a kept block writes `double free`, the stack trace, `freed before at` and the stack of the first free, and exits with 125. Once the block has gone back, a second free writes the first message, or is not caught if the allocator has given the same address again (which `--guard` never does). The program checks a kept block when it goes back, and when `main` returns (before the leak report). If its bytes are then no longer all `0xDD`, it writes `write after free at byte <offset> of <size> bytes, allocated at`, the stack of its allocation, `freed at` and the stack of its free, and exits with 125. Each block has 16 bytes of `0xFD` just before it and 16 just after it. The program checks these bytes at the block's free or resize. It also checks them for each block not freed when `main` returns (before the leak report). A changed byte among them writes `write before block at byte -<distance> of <size> bytes, allocated at` or `write after block at byte <offset> of <size> bytes, allocated at` for the changed byte nearest the block, and the stack of its allocation, and exits with 125. In such an `.exe`, `reset_temp` first fills with `0xDD` the temporary memory it keeps for reuse. With `--guard` each block of temporary memory lies on pages of its own, which `reset_temp` makes unusable, so a read or write of it after the reset is an access violation (31.2) at that line. The allocator may be used by several threads at once. A resize always moves the block. `os.exit`, a crash, `joy run`, `#run` and a `.dll` write no report. With `joy build --guard` (only a debug `.exe`), each block lies at the end of pages of its own, 16-byte aligned, with the 16 bytes of `0xFD` before it but none after it, before a page that cannot be used. A freed block's pages can no longer be used. So a read or write of a freed block, or a write past its end, is an access violation (31.2) at that line. Tests: `tests/mem/run_mem.joy`

**31.9** In an `.exe` of a debug build, each `return` of a procedure whose result is a pointer, a slice, a string or an `Any` checks the pointer it gives. Of a slice or string that is its data, of an `Any` its value. The check fails when the pointer points into the frame of the returning procedure, from its stack pointer to its caller's. It also fails when the pointer points into the copy that the caller made of a struct or array parameter that is not 1, 2, 4 or 8 bytes. Such a parameter is passed as a pointer to that copy. When the check fails, the program writes `<file>:<line>:<column>: return of a pointer into the frame` with the place of the `return` and the stack trace of 31.2. It then exits with code 124, as a failed bounds check. A pointer into the frame stored in a global or in other memory is not checked. `--no-debug`, `joy run` and `#run` have no such check. Tests: `tests/mem/run_mem.joy`

**31.10** `joy build --no-check <group>`, which may be given more than once, turns off a group of run-time checks for the whole build and leaves its code out: `bounds` (the bounds checks of 13.7; `#no_bounds_check` does it for one block), `casts` (`cast_checked`), `memory` (the tracking allocator of a debug `.exe` and all its checks, 31.8), `escapes` (the check of 31.9) and `overflow` (the checks of 9.1; `#wrap` does it for one block). The defaults do not change: every group is on, and `memory`, `escapes` and `overflow` are in debug builds only. `joy run` takes the option too. `--guard` with `--no-check memory` is an error. Any other group name is an error (exit code 2). `#run` code keeps every check (22.11), and `build.set_check` (27.3) runs after the command line is read, so it may turn a group on again. Tests: `tests/mem/run_mem.joy`, `tests/joyc/check_build.joy`, `tests/cli/check_cli.joy`

**31.11** `joy build --target <target>` and `joy check --target <target>` set the target of the build: `windows-x64`, `linux-x64`, `linux-arm64`, `macos-arm64` or `wasm32-wasi`. Without it the target is the machine `joyc` runs on. `joy run` has no `--target`: the program runs on that machine. The target gives `TARGET_OS` and `TARGET_ARCH` their values (23.7), so `#if` chooses the code of that target. A build for `linux-x64` or `linux-arm64` writes a Linux program (34), one for `macos-arm64` a macOS program (36), and one for `wasm32-wasi` a WebAssembly module (35). Another name stops with exit code 2. Tests: `tests/cli/check_cli.joy`, `tests/joyc/check_build.joy`

**31.12** The names of files, folders and outputs may have any Unicode character, and a path may have more than 260 characters. This holds for the commands of `joy`, for `#load`, `#import` and `build.joy`, and for `std/os`. Windows itself does not start a program whose path has more than 260 characters. Tests: `tests/cli/check_names.joy`

**31.13** Three options of `joy build` are for a Windows `.exe` or `.dll`; for another target, and for an `.obj`, they change nothing. `--window` makes an `.exe` that opens no console window, for a program with windows of its own. What it writes to standard output and standard error is lost, unless the program that starts it takes it. `--icon <file.ico>` puts the images of that file in the program, and Explorer shows them as its icon. A file that cannot be read or is not an `.ico` file with 1 to 64 images is an error (exit code 2). `--version-info <name>=<value>`, which may be given up to 16 times, adds a value to the version data that Explorer shows, such as `FileDescription`, `ProductName`, `CompanyName`, `LegalCopyright`, `FileVersion` or `ProductVersion`. The version numbers of the file are the first four numbers of `FileVersion`, and those of the product come from `ProductVersion`, or from `FileVersion` without it. Tests: `tests/joyc/check_build.joy`, `tests/cli/check_cli.joy`

**31.14** `joy build --debugger` makes a debug build in which a debugger also shows variables: the parameters and local variables of a procedure, and the global variables, each with its type. A variable is shown while the program is in its block; before the line that declares it, its value is not set. A slice, a string or a `[..]T` is a struct with the members of 13.1 or 29.7. The tag of an enum union is its member `tag`. The second type with the same name, from another module, has `#2` after its name. In such a build every local variable is in memory, so the program is larger and slower. The option cannot go with `--no-debug`, `--obj` or `--target wasm32-wasi` (exit code 2). Tests: `tests/dbg/run_dbg.joy`, `tests/cli/check_cli.joy`

**31.15** `joy build` reads the source files of a program, checks the bodies of its procedures and makes its machine code on more than one thread, when many files or procedures wait. `joy check` does so too. `joy build` uses at most one thread for each processor, or at most `<n>` with `--threads <n>`, from 1 to 64. The files that it writes, and its messages, do not depend on the number of threads. A build for `wasm32-wasi` and one with `--ir`, `--verify`, `--map` or `--race` makes the machine code on one thread. Tests: `tests/joyc/check_threads.joy`, `tests/cli/check_cli.joy`

**31.16** `joy build` leaves out a run-time check of an index, a slicing, an overflow or a cast that cannot fail, in every build. It knows the numbers that a type and an operation can give, the comparisons that hold at a place, and the locals that are never negative. So `x[i]` needs no check in `for i in 0..<x.count`, or behind `if i < 0 || i >= x.count { return; }`. A program does the same without these checks as with them. `joy build --no-opt checks` keeps them all, and `joy run`, `#run` and a build with `--debugger` always do. `joy build --time` also writes how many checks there were and how many it left out. Tests: `tests/joyc/check_opt.joy`, `tests/cli/check_cli.joy`

**31.17** `joy build --optimize` makes a program that runs faster, for other people to use. It is a build with `--no-debug` in which the compiler takes more steps, so the build takes longer. A program does the same as with `--no-debug`, but for the names in a stack trace. The step `inline` puts the body of a small procedure in place of its call, and a trace then has no line for that call. The step `registers` keeps a value in one register for as long as it is needed. The step `scalars` makes single variables of a small struct or slice whose address is not taken. The step `values` does not work out or read again what is there already. The step `loops` moves what is the same in every pass out of a loop. The step `instructions` takes cheaper instructions of the processor that do the same, such as a multiplication for a division by a constant. `--no-opt <step>`, which may be given more than once, turns one step off: `checks` (31.16), `inline`, `registers`, `scalars`, `values`, `loops`, `instructions` or `vectors` (31.19). Any other name is an error (exit code 2). `build.set_optimize` does what `--optimize` does (27.3). Tests: `tests/joyc/run_steps.joy`, `tests/joyc/check_steps.joy`, `tests/joyc/check_build.joy`, `tests/cli/check_cli.joy`

**31.18** `#inline` before the body of a procedure is an order for `--optimize`: the body goes in place of every call of the procedure by its name, whatever its size. A call inside of the procedure itself, or inside of six others in place, stays a call. `#no_inline` is the opposite order: every call stays a call. In other builds both change nothing. A procedure with both, a `#c_abi` or `#export` one with `#inline` and a `#foreign` one with either are errors (E0564). Tests: `tests/joy2/lang/071_inline.joy`, `tests/joy2/reject/lang_100_inline_both.joy`, `tests/joy2/reject/lang_101_inline_export.joy`, `tests/joy2/reject/lang_102_no_inline_foreign.joy`

**31.19** The step `vectors` of `--optimize` is for a loop that does the same with each element of some arrays. It does 16 bytes of them at a time, or 32 with `--cpu x86-64-v3`. It takes an innermost loop that counts up by 1 to a number that stays the same. The loop may read and write elements of 1, 2, 4 or 8 bytes, all of one size, with an index that goes up with the count. It may calculate with them, and add integers up. A loop with a call, an `if`, a conversion to another size, or a product of integers of 8 bytes stays as it is. So does one that adds floats up, because their order changes the result. Before the loop the program tests that no check in it can fail, and that no element it writes is one that a pass nearby reads or writes. If one of these does not hold, the loop runs one element after the other. The program does the same in both cases, and a check that fails stops it in the same pass. `joy build --optimize --time` also writes how many loops there are, and how many of them have vectors. Tests: `tests/joy2/lang/079_loops.joy`, `tests/joyc/check_loops.joy`

## 32. Tests

**32.1** `joy test <input.joy> ...` builds the program made of the files and of `lib/test/runner/runner.joy`, which joins the files' module. The program starts at `joy_test_main` instead of `main`; a `main` of the files is an ordinary procedure. `runner.joy` imports `lib/test/` as `joy_test` and inserts `joy_test_main` (23.5), made at compile time from `notes.procedures_with("test")` (28.14): it calls the procedures noted `@test` in that order. A test procedure must be declared in the files' own module and take no arguments; a result it returns is not used. Otherwise its call is an error, reported in the inserted text (`runner.joy@8`). The names `joy_test`, `joy_test_main` and `joy_test_which` are taken in the files' module. Tests: `tests/cli/check_cli.joy`

**32.2** The program is written as the first file's name with `.test.exe`, and its PDB, in the current folder (with `.test` and no PDB on Linux and macOS), always with stack traces (31.2). `joy test` runs it once per test, with the test's number (from 0) as its argument, so a test that fails or crashes does not stop the others. After the test's own output it prints `PASS <name>`, or `FAIL <name>, exit code <n>`, on standard output; a failed `assert` has already written its place and stack trace to standard error. The last line is `<n> tests, <p> passed, <f> failed`. The exit code is 0 when every test passes, 1 when a test fails or the program has an error, and 2 when a file cannot be read. Run with no number, the program runs every test in order and stops at the first failure. Tests: `tests/cli/check_cli.joy`

**32.3** A test that leaks (31.8) fails with exit code 1 when its exit code would be 0, after its leak report; a test procedure also noted `@leaks` may leak and pass, and its report is still written. Tests: `tests/mem/run_mem.joy`

## 33. joy run, joy check, joy fmt and joy lsp

**33.1** `joy run [--allow-c] [--no-check <group>] <input.joy> ... [-- <word> ...]` checks the program made of the files before `--`, as `joy build` does, and runs its `#run` code. It then runs `main` in the interpreter and writes no `.exe`. `os.args()` gives the first input file, as it was given, and then the words after `--`. The program may call foreign procedures, so it may read and write files; only vectors cannot go from or to C (31.4). The exit code is the result of `main`. Tests: `tests/cli/check_cli.joy`

**33.2** `joy run` has no limit on steps or memory, as a built program has none. A failure writes the message and stack trace of 31.2 and exits with the same code, except for a stack overflow (31.2). There is no leak report (31.8) and no check of 31.9. A compile error gives exit code 1, and a file that cannot be read gives exit code 2. Tests: `tests/cli/check_cli.joy`, `tests/joy2/trace/002_bounds.joy`

**33.3** `joy check <input.joy> ...` checks the program as `joy build` does and runs its `#run` code. It writes no file, and nothing when there is no error. The program needs a `main` (E0414), except with `--dll` or `--obj` (31.5, 31.6). The exit code is 0 when there is no error, 1 when there is one, and 2 when a file cannot be read. With `--json` each error is one line on standard error: a JSON object with the keys `code`, `file`, `line`, `column` and `message`. With no input files `joy check` checks the program of the `build.joy` in the current folder, with what it says about the target, the kind of the output, the run-time checks, the limits of `#run` and its rules (27.2 to 27.8). Tests: `tests/cli/check_cli.joy`, `tests/joyc/check_build.joy`

**33.4** `joy fmt <file or folder> ...` lays out source files in one way and writes the name of each file that it changes. A folder stands for the `.joy` files in it. It sets the indentation, with 4 spaces for each open block, the spaces between the tokens of a line, and at most one empty line between two others. It keeps the line ends of the writer and all comments. A new file has the same tokens as the old one, and a second run changes nothing. A file with a syntax error stays as it is, with exit code 1. `--check` changes no file, and gives exit code 1 when one would change. `--print` writes the new text to standard output. Tests: `tests/joyc/check_format.joy`

**33.5** `joy lsp` is a language server for editors. It speaks the Language Server Protocol 3.17 over standard input and output: the errors of the open files while they change, definition, hover, references, completion after a `.` and at a name, document symbols and formatting. It runs `lib/lsp/`, a Joy program, in the interpreter, as `joy run` would. Each answer comes from a new `joy check` of the program that the file is in, so the `#run` code of the program runs when the server looks for errors. `joy lsp --allow-c` lets that code call C (22.13). Tests: `tests/editor/check_editor.joy`

**33.6** `joy check --ask <what> <file> <line> <column> <input.joy> ...` answers a question of an editor about a place in a file of the program: `name` says what the name there is and where its declaration stands, `uses` gives all places of that name, `members` the names that can stand there, and `outline` the declarations of the file. Each answer is one line on standard output, a JSON object. Lines and columns count from 1, columns in UTF-16 units. It reports no errors and runs no `#run` statement. The exit code is 1 when the program does not have the file. `--text <file> <copy>` makes `joy check` read the text of `file` from the file `copy`. Tests: `tests/editor/check_editor.joy`

## 34. Programs on Linux

**34.1** `joy build --target linux-x64` writes an ELF program for Linux on x64, and `--target linux-arm64` one for Linux on arm64. Linux loads it at a random address in each run, and its constants are read only. It is static: it starts with no dynamic linker and no libc, unless it calls a C library (34.6). Its name is that of `-o`, or the first file's name with no extension. It has the same run-time checks and options as an `.exe` (31.2, 31.8 to 31.10). The low 8 bits of the result of `main` are its exit code, as Linux keeps no more. Tests: `tests/abi/check_so.joy`, `tests/cli/check_cli.joy`, `tests/mem/run_mem.joy`

**34.2** A signal that the program does not handle (`SIGSEGV`, `SIGBUS`, `SIGILL` or `SIGFPE`) writes a message and the stack trace of 31.2. The message is `<what> (signal <number>)`, such as `integer division by zero (signal 8)`. Then the signal ends the program. On arm64 the program itself checks for an integer division by zero, as on macOS (36.2), with the signal `SIGTRAP`, 5. In the traces and messages of a Linux program, `/` stands between the folders of a path. Tests: `tests/joy2/trace/002_bounds.joy`, `tests/joy2/trace/005_access_violation.joy`, `tests/joy2/trace/006_divide_by_zero.joy`

**34.3** A `#foreign` procedure of the library `"linux"` is the system call of its name, called with the processor's instruction for it (`syscall` or `svc`). The program declares it with the kernel's parameters, at most six. Its result is that of the kernel, where a value from -4095 to -1 is an error. A name that `joyc` does not know is an error (exit code 1). Linux on arm64 has no old calls such as `open`, `unlink` and `fork`, only the newer ones that do the same. At compile time these system calls are allowed, by the rules and limits of 22.8 to 22.12: `write` to standard output and standard error, `read`, `openat` to read a file of the folder, `fstat`, `close`, `mmap` of new memory to read and write, `munmap`, `exit` and `exit_group`. Of what `fstat` writes only the size is set. Any other system call is denied (E0801). Tests: `tests/joy2/sec/025_linux_file_write.joy`, `tests/joy2/sec/026_linux_process.joy`

**34.4** On x64 calls follow the System V calling convention: six integer and eight float arguments in registers, counted apart, and the others on the stack. Between Joy procedures a struct is passed as on Windows (31.4). A `#c_abi` procedure, which `#foreign` and `#export` ones are too, passes and returns an array, slice or struct as C on Linux does. One of at most 16 bytes takes a register for each 8 bytes: a float register when those hold only floats, else an integer register. It is copied to the stack when it is larger, or when too few registers are left for all of it. A result over 16 bytes goes where a hidden pointer says. C varargs follow the same rules (31.4 for the widening). On arm64 calls follow Arm's convention, which is that of 36.4 with two differences. A value on the stack takes a multiple of 8 bytes, and C varargs are passed as other arguments are. Tests: `tests/abi/run_abi.joy`, `tests/joy2/lang/041_mixed_args.joy`, `tests/joy2/lang/042_linux_c_library.joy`, `tests/joy2/ctx/007_c_abi.joy`

**34.5** A debug build has its debug information in the program itself (DWARF). So `gdb` sets a breakpoint by file and line, steps by line, and shows the procedure, file and line of each Joy frame. With `--no-debug` the program has no debug information and no symbols of its procedures. Tests: `tests/dbg/run_dbg.joy`

**34.6** A `#foreign` procedure of any other library than `"linux"` is one of a C library. The program then starts through the system's dynamic linker, `/lib64/ld-linux-x86-64.so.2` or on arm64 `/lib/ld-linux-aarch64.so.1`, and uses `libc.so.6`. The name in `#library` is that of the library's file when it has `.so` in it, such as `"libm.so.6"`; else `"name"` stands for `libname.so`. `"c"` and `"m"` are `libc.so.6` and `libm.so.6`. glibc keeps the old version of a procedure that it changed, for old programs; the program gets the version that the headers of today describe. The dynamic linker looks in the folders of `LD_LIBRARY_PATH`, in the folder of the program, and in those of the system. When it does not find a library or a procedure, it writes a message, and the program does not start. When `main` returns, the C library writes the output that it still holds. `os.exit` and a failed check end the program at once, so call C's `fflush` first. A stack trace leaves out the frames of C code; in another thread than the first it ends there. A call that ended before the C code was called may be in it too. Tests: `tests/joy2/lang/042_linux_c_library.joy`, `tests/joy2/lang/085_linux_versions.joy`, `tests/joy2/lang/034_c_varargs.joy`, `tests/link/run_link.joy`

**34.7** With `--dll`, a build for Linux writes a shared library, loaded at any address. Its name is that of `-o`, or `lib<name>.so` for the first file's name. It exports each `#export` procedure under its name, and nothing else. The runtime starts at the first call of an `#export` procedure, and handles no signals. The rest is as in 31.5. Tests: `tests/abi/check_so.joy`, `tests/joyc/check_build.joy`

**34.8** With `--obj`, a build for Linux writes an ELF object file, for a C program to link with `gcc` or `ld`. Its name is that of `-o`, or the first file's name with `.o`. Its only global symbols are the `#export` procedures and, undefined, the `#foreign` procedures of C libraries, which the C program's linker finds. It has no debug information. The rest is as in 31.6. Tests: `tests/abi/check_so.joy`

**34.9** `joyc` itself runs on Linux, on x64 and on arm64, with the same commands, messages and exit codes as on Windows. All of them make the same bytes for the same target. There `joy run`, `#run` and `build.joy` run code made for Linux. `joy run` makes the program's system calls, and finds its C procedures (34.6) with `dlopen` and `dlsym`. Tests: `tests/cli/check_cli.joy`, `tests/joy2/lang/042_linux_c_library.joy`, `tests/joy2/meta/029_build_host.joy`

## 35. Programs for WebAssembly

**35.1** `joy build --target wasm32-wasi` writes one WebAssembly module. It runs under a host of WASI preview1, such as `wasmtime`, and in a browser (35.7). Its name is that of `-o`, or the first file's name with `.wasm`. It exports its memory as `memory` and its start code as `_start`. A result of `main` that is not 0 is the exit code; a host may refuse some codes, as `wasmtime` does from 126 on. The run-time checks and traces of 31.2 and 31.8 to 31.10 are the same. `--dll`, `--obj`, `--guard` and `--race` cannot go with this target (exit code 2). Tests: `tests/wasm/run_wasm.joy`

**35.2** A pointer and a procedure value have 4 bytes there, so `size_of(*u8)` and `POINTER_SIZE` are 4. A slice or string has 16 bytes, with its count at offset 8. A `[..]T` has 32 bytes, and an `Any` has 8, with its value at offset 4. Compile-time code of a build for this target sees the same sizes. An integer cast to a pointer keeps its low 4 bytes. Tests: `tests/joy2/meta/005_pointer_size.joy`, `tests/joy2/meta/037_pointer_from_int.joy`, `tests/joy2/lang/047_wasm_addresses.joy`

**35.3** An integer division by zero, a call of a null procedure value, a use of memory outside the program's memory and a stack overflow are traps. The host ends the program and reports the trap; the program writes no message and no stack trace. Address 0 is part of the stack, so a read or write through a null pointer is not found. A failed bounds check, `cast_checked` or `assert` and an integer overflow write their message and trace as on the other targets. Tests: `tests/joy2/trace/002_bounds.joy`, `tests/joy2/trace/006_divide_by_zero.joy`, `tests/joy2/trace/007_null_call.joy`

**35.4** The stack has 1 MB. The memory grows as the program asks for more, up to the 4 GB of a 4-byte pointer, and does not shrink; memory that is freed is used again. Tests: `tests/wasm/run_wasm.joy`

**35.5** A `#foreign` procedure is a function that the host gives: the library is the name of the module it is imported from. So the functions of WASI are those of the library `"wasi_snapshot_preview1"`. An integer or `bool` of at most 32 bits, a pointer and a procedure value are an `i32`, a 64-bit integer is an `i64`, a float is an `f32` or `f64`, and a vector of 16 bytes is a `v128`. A struct is passed by the rule for structs (31.4). There are no C varargs (E0552). An `#export` procedure is exported under its name, which cannot be `memory` or `_start`. The names of imports are UTF-8. Tests: `tests/wasm/run_wasm.joy`, `tests/std/run_std.joy`, `tests/joy2/reject/lang_046_c_varargs_wasm.joy`

**35.6** The modules of `lib/std` are the same as on the other targets. A program reaches only the files in the folders that the host opened for it (`wasmtime --dir`), and it cannot start processes. The table of `lib/std/README.md` has the other limits. Tests: `tests/std/run_std.joy`

**35.7** `lib/wasm/joy.js` runs a module in a browser or in Node, with nothing else to install: `import { run } from "./joy.js"; const code = await run("hello.wasm");`. Its second argument may give `args`, `env`, `stdin`, the procedures `stdout` and `stderr` that get the bytes written, and `imports`, the functions of other libraries. Without them the lines go to the console. There are no files. Tests: `tests/wasm/run_wasm.joy`

**35.8** At compile time these functions of WASI are allowed, by the rules and limits of 22.8 to 22.12. They are `fd_write` to standard output and standard error, `fd_read`, `path_open` to read a file, `fd_filestat_get`, `fd_close`, `args_get`, `args_sizes_get`, `environ_get`, `environ_sizes_get`, `fd_prestat_get`, `fd_prestat_dir_name` and `proc_exit`. The environment is empty, and the only open folder is `.`, the one `joyc` runs in. Of what `fd_filestat_get` writes only the size is set. Any other function is denied (E0801), and so is `VirtualAlloc` of `kernel32`, whose addresses do not fit a 4-byte pointer. Tests: `tests/joy2/sec/027_wasi_file_write.joy`, `tests/joy2/sec/028_wasi_clock.joy`, `tests/joy2/meta/036_run_args.joy`

## 36. Programs on macOS

**36.1** `joy build --target macos-arm64` writes a Mach-O program for macOS 11 or later on arm64. It is signed as Apple's own linker does it, with no certificate, so it runs on the Mac it is copied to. Its name is that of `-o`, or the first file's name with no extension. It has the same run-time checks and options as an `.exe` (31.2, 31.8 to 31.10). The low 8 bits of the result of `main` are its exit code. Tests: `tests/cli/check_cli.joy`, `tests/mem/run_mem.joy`

**36.2** A signal that the program does not handle (`SIGSEGV`, `SIGBUS`, `SIGILL` or `SIGTRAP`) writes a message and the stack trace of 31.2, as on Linux (34.2). The processor has no fault for an integer division by zero, so the program checks for it and stops with `integer division by zero (signal 5)`. A use of a freed block with `--guard` is signal 10. Tests: `tests/joy2/trace/005_access_violation.joy`, `tests/joy2/trace/006_divide_by_zero.joy`, `tests/mem/run_mem.joy`

**36.3** Apple does not keep the numbers of its system calls, so a program calls the C library, and there is no library `"linux"`. The names `"System"`, `"c"` and `"m"` in `#library` stand for that library, `libSystem`. A name with a `/` in it is the path of a library. Any other `"name"` stands for `libname.dylib`, which is looked for in the folders of `DYLD_LIBRARY_PATH` and in the folder of the program. When a library or a procedure is not found, the system writes a message, and the program does not start. A stack trace shows only the frames of Joy procedures. Tests: `tests/joy2/lang/048_macos_c_library.joy`, `tests/joy2/lang/034_c_varargs.joy`

**36.4** Calls follow Apple's convention for arm64: eight integer and eight float arguments in registers, and the others on the stack. Between Joy procedures a struct is passed as on Windows (31.4). A `#c_abi` procedure, which `#foreign` and `#export` ones are too, passes and returns an array, slice or struct as C on macOS does. One of up to four floats of the same type takes a float register for each. Any other of at most 16 bytes takes a register for each 8 bytes. A larger one is passed as the address of a copy, and returned where a hidden pointer says. On the stack a value takes its own size, not 8 bytes. C varargs are all on the stack, 8 bytes each (31.4 for the widening). Tests: `tests/abi/run_abi.joy`, `tests/joy2/lang/041_mixed_args.joy`, `tests/joy2/lang/048_macos_c_library.joy`, `tests/joy2/ctx/007_c_abi.joy`

**36.5** A debug build has its debug information in the program itself (DWARF), as on Linux (34.5), for `lldb`. Tests: `tests/dbg/run_dbg.joy`

**36.6** With `--dll`, a build for macOS writes a shared library. Its name is that of `-o`, or `lib<name>.dylib` for the first file's name. With `--obj` it writes a Mach-O object file, for a C program to link with `cc`. Its name is that of `-o`, or the first file's name with `.o`. The rest is as in 34.7 and 34.8. Tests: `tests/abi/check_so.joy`

**36.7** At compile time these procedures of `libSystem` are allowed, by the rules and limits of 22.8 to 22.12. They are `write` to standard output and standard error, `read`, `open` to read a file of the folder, `fstat`, `close`, `mmap` of new memory to read and write, `munmap`, `__error` and `_exit`. Of what `fstat` writes only the size is set. Any other procedure is denied (E0801). Tests: `tests/joy2/sec/029_macos_file_write.joy`, `tests/joy2/sec/030_macos_process.joy`

**36.8** `joyc` itself runs on macOS arm64, with the same commands, messages and exit codes as on Windows, and makes the same bytes for the same target. There `joy run`, `#run` and `build.joy` run code made for macOS. Such a program has no memory below 4 GB, so in a build for `wasm32-wasi` on a Mac a `#run` is an error (E0801), and so is a `check_program()` (27.8). Tests: `tests/cli/check_cli.joy`, `tests/joy2/meta/029_build_host.joy`

## 37. Atomic operations and threads

**37.1** The library `"atomic"` in `#library` is no file: its procedures are code of `joyc` itself, on every target. `load`, `store`, `swap`, `add` and `compare_swap`, each with the size `1`, `2`, `4` or `8` at the end of its name, work on that many bytes at an address. The address must be a multiple of the size. Each is one step for every other thread, and all threads see these steps in one order. A `load` or `store` with `_relaxed` at the end of its name is one step too, but it says nothing about the order of other uses of memory. A `store` with `_release` comes after all that its thread did before it, for a thread that loads the value, but a later load of the same thread can come before it. `swap`, `add` and `compare_swap` give the value from before the step, and `compare_swap` stores its third argument only if that value is the second one. They work at compile time too. `std/atomic` has them for a value of any type of these sizes. Tests: `tests/std/run_std.joy`, `tests/joy2/reject/lang_121_load_release.joy`

**37.2** `std/thread` starts a thread with a procedure and the pointer that it gets. The thread runs with the default context (20.5), not that of its creator, and has a stack of 8 MB, or of the size that the program gives the parameter `THREAD_STACK` (4.8). Its `context.temp_allocator` has memory of its own, which is freed when the thread ends. Its `context.thread_index` is a number above 0 that no other thread of the program gets, and `main` has 0. The program ends when `main` returns, also when threads still run. Tests: `tests/std/run_std.joy`

**37.3** A failed check or a fault in a thread stops the whole program, with the message and the trace of 31.2, 34.2 or 36.2. The trace is that of the thread. A full stack of a thread is `stack overflow`, as in `main`. Tests: `tests/std/run_std.joy`

**37.4** A program for Linux that uses a C library, and every `.so` and `.o`, makes its threads with `pthread_create`, with the stack size that the C library chooses. Any other program for Linux makes them itself. Tests: `tests/std/run_std.joy`

**37.5** A `Mutex` and a `Condition` of `std/thread` are ready when all their bytes are 0, so a new variable needs no call before its first use, and nothing is freed. All that a thread wrote before an `unlock` is seen by the next one that gets the lock. A `wait` can return with no signal. A `Pool` of `std/thread` has threads, as many as there are processors if the program names no number. They begin the jobs of `pool_add` in the order in which they came. `pool_wait` returns when all jobs are done, and `pool_stop` also ends the threads. Tests: `tests/std/run_std.joy`

**37.6** A program for `wasm32-wasi` cannot start a thread: `thread.start` gives `false` as its second result. At compile time a start is denied (E0801). In both, a lock is free and a `wait` returns at once. `pool_wait` then does the jobs of a pool itself. Tests: `tests/joy2/lang/049_wasi_no_threads.joy`, `tests/joy2/sec/008_thread.joy`, `tests/joy2/sec/031_linux_thread.joy`, `tests/joy2/sec/032_macos_thread.joy`

**37.7** `joy build --race` makes a debug `.exe` that finds data races. A data race is a use of memory by two threads, one of them a write, where nothing says which comes first. These say it: the start and the join of a thread, a lock, and a value of `std/atomic` that one thread changes and the other then reads. At a race the program writes `data race: `, both uses with their sizes and threads, the stack of the later one and the line of the earlier one. It exits with 125. A free of a block counts as a write of it. The program finds only races of code that it runs. It does not see the uses of memory by C code, and it can miss a race when many threads use the same memory. Memory that C code frees in one thread and gives to another can look like a race. It runs 20 to 100 times slower and uses about 100 MB more. `RACE_CHECKS` is 1 in such a build, else 0. `--race` needs the memory checks (31.8), and cannot go with `--no-debug`, `--dll`, `--obj` or `--target wasm32-wasi` (exit code 2). `joy run` does not look for races. Tests: `tests/std/run_std.joy`, `tests/cli/check_cli.joy`

**37.8** A plain read or write of memory is not such an operation. `joyc` may leave out a read whose value it knows or that nothing uses, and a write that its own thread does not see. It may also change their order, as long as the thread itself cannot tell. So a loop that waits for another thread, or for a device, needs `std/atomic`. Tests: `tests/joyc/check_opt.joy`, `tests/std/run_std.joy`

## 38. Instructions of the processor

**38.1** The library `"instruction"` in `#library` is no file: a call of one of its procedures is one or a few instructions, in place of a call. `sqrt`, from `f64` to `f64`, is the square root, rounded to nearest. `leading_zeros` and `trailing_zeros`, from `u64` to `s64`, count the 0 bits above the highest and below the lowest 1 bit, and give 64 for 0. `multiply_high`, from two `u64` to `u64`, gives the upper 64 bits of their product of 128 bits. They give the same result on every target and at compile time; only the sign of a NaN can differ. They can only be called by their names, not used as values (E0553). `std/math` has a procedure for each. Tests: `tests/joy2/lang/066_instructions.joy`, `tests/joy2/reject/lang_087_instruction_value.joy`, `tests/std/run_std.joy`

**38.2** `multiply_add(a, b, c)` of `std/math`, for `f32` and `f64`, gives `a * b + c` rounded once, and that of `std/simd` does it for each element (39.11). It gives the same bits on every target, in `joy run` and at compile time, but for the sign of a NaN. A program for arm64 or x86-64-v3 (39.12) and a procedure with `#cpu "x86-64-v3"` (39.13) have an instruction in place of the call. Elsewhere it is worked out in many steps. The compiler never makes a `multiply_add` of `a * b + c`, whose result is another one. Tests: `tests/joy2/lang/080_multiply_add.joy`, `tests/std/run_std.joy`

## 39. Vectors

**39.1** `#vector [N]T` is a vector type: `N` elements of the integer or float type `T`, together 16 or 32 bytes. Any other size or type of elements is an error (E0565). It is a type of its own, neither `[N]T` nor a struct. It works the same on every target. A program uses the vector registers of the processor, and on WebAssembly the 128-bit vector instructions, which its host must know; a program without vectors has none of these. `joy run` and `#run` do the same with single numbers. In a polymorphic procedure, `#vector [$N]$T` takes both from an argument. Tests: `tests/joy2/lang/072_vector_operators.joy`, `tests/joy2/lang/073_vector_values.joy`, `tests/wasm/run_wasm.joy`, `tests/joy2/reject/lang_103_vector_size.joy`, `tests/joy2/reject/lang_104_vector_of_bool.joy`

**39.2** A vector is a value like a number: a variable, a parameter, a result, a member or an element of an array can be one, and a copy is a new value. In memory it has the layout of `[N]T`, at a multiple of 16. A read or write through a pointer takes any address, so `(cast(*V) p).*` has the 16 or 32 bytes at `p`. `v[i]` is element `i`, which can be changed when `v` is a variable, and `*v` and `*v[i]` are addresses. The index is checked like that of an array (13.7). `for` does not go over a vector (E0616). Tests: `tests/joy2/lang/073_vector_values.joy`, `tests/joy2/lang/074_vector_bounds.joy`, `tests/joy2/reject/lang_111_vector_loop.joy`

**39.3** `+` `-` `*` work on two vectors of the same type, element by element, and give that type. So do `/` for floats, and `&` `|` `^` for integers. `+=` `-=` `*=` `/=` do so too. A result that does not fit an element wraps in every build: 9.1 is not for vectors. There is no `/` or `%` for vectors of integers (E0516). A number and a vector do not mix (E0501): `cast(V) x` makes a vector of the number (39.7). Tests: `tests/joy2/lang/072_vector_operators.joy`, `tests/joy2/reject/lang_105_vector_divide.joy`, `tests/joy2/reject/lang_106_vector_and_number.joy`

**39.4** `==` `!=` `<` `<=` `>` `>=` compare two vectors of the same type element by element. The result is not a `bool` but a vector of unsigned integers, with elements of the same size. An element of it has all bits set where the comparison is true, else it is 0. A comparison with a NaN is false, but `!=` is true. With `m := a < b`, `(x & m) | (y & ~m)` takes `x` where `a < b`, and else `y`. Tests: `tests/joy2/lang/072_vector_operators.joy`

**39.5** `<<` and `>>` shift each element of a vector of integers by one count, a number of any integer type. `>>` keeps the sign of signed elements. Only the low 6 bits of the count matter. With a count that is not less than the bits of an element, `<<` gives 0, and `>>` gives 0, or -1 for a negative element. Tests: `tests/joy2/lang/072_vector_operators.joy`, `tests/joy2/reject/lang_110_vector_shift.joy`

**39.6** Prefix `-` negates each element, and prefix `~` flips the bits of a vector of integers. `-` of the least integer is that integer again, and `-` of a float changes only its sign. Tests: `tests/joy2/lang/072_vector_operators.joy`

**39.7** A literal `V{a, b, ...}` of a vector type has one value for each element, in order, and `V{}` has 0 in every element. Another number of values, and a value with a name, are errors (E0566). `cast(V) x`, where `x` is a number, gives each element the value `cast(T) x`. A constant `x` gets the type `T`. When `x` is a vector with `N` elements, it casts each of them, so `cast(#vector [4]f32) v` makes floats of four integers. Tests: `tests/joy2/lang/073_vector_values.joy`, `tests/joy2/lang/075_simd.joy`, `tests/joy2/reject/lang_107_vector_literal.joy`, `tests/joy2/reject/lang_108_vector_names.joy`

**39.8** `print` writes a vector as it writes an array. Its type info has the kind `VECTOR`, with `elem` and `count` (26.1). A `#run` can give a vector, or an array or struct with vectors, and such a constant can be used like any other. A global or a member of a vector type starts as 0 and cannot have a starting value (E0422, E0424). Tests: `tests/joy2/lang/073_vector_values.joy`

**39.9** Between Joy procedures a vector of 16 bytes is passed and returned in a register, as a number is. One of 32 bytes is passed as a struct of its size. The code of a program cannot tell the difference. Tests: `tests/joy2/lang/073_vector_values.joy`

**39.10** A vector of 16 bytes, alone or in a struct, can be passed by value to a C procedure, a `#c_abi` or an `#export` one, and returned from it. It is passed as the C compilers of the target pass their own vector types: `__m128`, `__m128d` and `__m128i` on x64, `float32x4_t` and the like on arm64. A vector of 32 bytes cannot be passed by value, nor can a union with a vector in it (E0563). A pointer to one can. In `joy run` no vector goes by value to C or from it, also not to a procedure of the program that C calls: `joy run` reports E0563 and does not start the program. Tests: `tests/abi/run_abi.joy`, `tests/joy2/reject/lang_109_vector_to_c.joy`, `tests/joy2/reject/lang_112_union_vector_to_c.joy`

**39.11** The procedures of `std/simd` do what no operator does. Each is a Joy procedure whose body says what the result is, on every target. The compiler may put instructions of the processor in place of a call, when these give the same result. Tests: `tests/joy2/lang/075_simd.joy`

**39.12** `joy build --cpu x86-64-v3` makes a program for the x64 processors of that level, which have AVX2, BMI1, BMI2, FMA, F16C, LZCNT and MOVBE. A vector of 32 bytes then takes one register. `--cpu x86-64`, the default, is every x64 processor. The option needs a target with x64 code. The program does the same with both, but for its speed. An `.exe` for `x86-64-v3` looks at the processor before anything else: on one without these instructions it writes `this program needs a processor with AVX2 (x86-64-v3)` to standard error and gives exit code 1. A `.dll` and an `.obj` do not look. Tests: `tests/cli/check_cli.joy`, `tests/joyc/check_build.joy`, `tests/joyc/check_encoder.joy`, `tests/joyc/check_vectors.joy`

**39.13** `#cpu "x86-64-v3"` before the body of a procedure makes that procedure for these processors in a build for every x64 processor. The program must call it only where the processor has the instructions, which `cpu.has(.X86_64_V3)` of `std/cpu` says; what the call does elsewhere is undefined. All procedures, with the mark or without, can call each other. A call in a procedure without the mark never has the body of one with it in its place, even with `#inline` (31.18). On other targets, in `joy run` and in `#run` the mark changes nothing. Another name, and the mark on a `#foreign` procedure, are errors (E0567). Tests: `tests/joy2/lang/076_cpu.joy`, `tests/joy2/reject/lang_114_cpu_unknown.joy`, `tests/joy2/reject/lang_115_cpu_foreign.joy`

## 40. Assembly

**40.1** `#asm x64 { ... }` or `#asm arm64 { ... }` before the body of a procedure gives its instructions for one processor. It comes after the result types and `#c_abi`, and a procedure can have both blocks. The body still has to be there. It says what the procedure does, and it is what runs where no block is used: on another processor, on WebAssembly, in `joy run`, in `#run`. The assembly has to do the same as the body; `joyc` cannot check that. Another processor, two blocks for one processor, and `#inline` with `#asm` are errors (E0568). Tests: `tests/joy2/lang/078_asm.joy`, `tests/joy2/reject/lang_116_asm_processor.joy`, `tests/joy2/reject/lang_119_asm_inline.joy`, `tests/joyc/check_asm.joy`

**40.2** Each parameter of such a procedure is a number, a `bool`, an enum, a pointer or a vector of 16 bytes, and so is the result (E0568). There is at most one result. A parameter is a register, of the size of its type, and the assembly can change it. The result goes to `rax` on x64 and to `x0` on arm64. A float or a vector goes to `xmm0` or `v0`. An assembly that never names that register is an error (E0570). In the register of a parameter or a result, the bits above those of its type can have any value. Tests: `tests/joy2/lang/078_asm.joy`, `tests/joy2/reject/lang_118_asm_result.joy`, `tests/joyc/check_asm.joy`

**40.3** A line `name: type;` in the block makes a register with a name. `type` is one that a parameter can have, or on x64 also a vector of 32 bytes. The register has no value at first. `joyc` picks the registers of these names and of the parameters. It never picks one that the block names itself, such as `rcx` or `v5`, or that one of its instructions uses, such as `rdx` for `div`. More names than registers is an error (E0570), as is a name that is already that of a parameter, a label or a register of the processor. Tests: `tests/joy2/lang/078_asm.joy`, `tests/joyc/check_asm.joy`

**40.4** The registers of x64 have the names `rax` to `r15`, `eax` to `r15d`, `ax` to `r15w`, `al` to `r15b`, `xmm0` to `xmm15` and `ymm0` to `ymm15`. Those of arm64 are `x0` to `x30`, `w0` to `w30`, `xzr`, `wzr` and `v0` to `v31`, and `q`, `d`, `s`, `h` or `b` with a number is a part of a `v`. The block can use all of them but the stack pointer and, on arm64, `x18`, `x29`, `x30` and `v8` to `v15` (E0570). `joyc` keeps what the caller of the procedure needs. Tests: `tests/joy2/lang/078_asm.joy`, `tests/joyc/check_asm.joy`

**40.5** An instruction is its name, its operands with a `,` between them, and a `;`. Names and the order of the operands are those of the manuals of Intel and of ARM. An operand is a register, a constant expression, a label, or memory. `[p + i*4 + 8]` is the memory at that address: one register, a second one that can have a constant factor, and constants. A type before a register or memory says how to see it: `u32 n`, `u8 [p]`. It is needed where no other operand says the size. An instruction that `joyc` does not know, and operands that it does not have, are errors (E0569). Tests: `tests/joyc/check_asm.joy`, `tests/joy2/reject/lang_117_asm_operands.joy`, `tests/joy2/lang/078_asm.joy`

**40.6** `name:` is a label of the block, and a jump goes to it from anywhere in the block. `ret` ends the procedure, as does the end of the block. The assembly cannot call a procedure, jump out of the block or change the stack pointer. On x64, `lock`, `rep` and `repne` can come before the instructions that have them. After an instruction with a `ymm` register, `joyc` puts a `vzeroupper` at the end of the block. Tests: `tests/joy2/lang/078_asm.joy`, `tests/joyc/check_asm.joy`

**40.7** On arm64 the type of a vector says what the manual says after a point: `fadd F32x4 v0, a, b` is `fadd v0.4s, ...`. `v[2]` is element 2, and `{a, b}` is a list of registers. An instruction that uses half of a vector takes the lower half, and the one with a `2` after its name the upper half. `lsl 3` can be the last operand where the manual has it, `b.eq` is a jump with a condition, and the number that is added to an address afterwards is the last operand: `ldr x, [p], 8`. Tests: `tests/joyc/check_asm.joy`, `tests/joy2/lang/078_asm.joy`

**40.8** A block is checked in every build, also in one for another processor; a build for WebAssembly checks only its names. `joyc` never moves, removes or changes an instruction. Only a jump, and a `mov` of a number to a register, get the shortest code that does the same. A procedure with `#asm` can be polymorphic, `#c_abi` or `#export`, and it can be called through a pointer. Its body never goes in place of a call. A fault in the assembly gives the line of the instruction in the stack trace (31.2). `docs/assembly.md` lists all instructions. Tests: `tests/joy2/lang/078_asm.joy`, `tests/joy2/trace/010_asm.joy`, `tests/joyc/check_asm.joy`

## 41. Memory that does not overlap

**41.1** `#no_alias` after the type of a parameter, as in `out: []f64 #no_alias`, says that the memory it leads to is apart. While the procedure runs, that memory is used only through this parameter, and through the pointers and slices that the procedure makes of it. This also holds for the procedures that it calls. The parameter is a pointer or a slice, and its procedure has a body; anything else is an error (E0571). The mark is not part of the type of the procedure. Tests: `tests/joy2/lang/081_no_alias.joy`, `tests/joy2/reject/lang_122_no_alias.joy`, `tests/joy2/reject/lang_123_no_alias_foreign.joy`

**41.2** `joyc` can then keep values in registers and use vectors in a loop without a test at run time whether the memory overlaps. Memory that is only read may be reached in more than one way: `multiply(out, a, a)` is right when only `out` has the mark. When a program breaks the promise and no check finds it, what it reads from that memory, and what is in it later, is undefined. Tests: `tests/joy2/lang/081_no_alias.joy`, `tests/joyc/check_loops.joy`

**41.3** In a debug build, in `joy run` and in a `#run`, each call checks the promise at its start, as far as the parameters show it. The memory of a parameter with the mark has to be apart from the memory of each other pointer, slice and `[..]T` parameter. A pointer leads to one value of its type, a slice or array to its elements, and null and an empty slice to nothing. A failed check writes `<file>:<line>:<column>: a #no_alias parameter overlaps another`, with the place of the parameter, and ends the program with exit code 124. It is not checked with `--no-debug` and `--optimize`. Tests: `tests/joy2/trace/011_no_alias.joy`, `tests/joy2/reject/meta_024_no_alias_run.joy`, `tests/joy2/lang/081_no_alias.joy`

## 42. #parallel for

**42.1** `#parallel for i in a..<b { ... }`, or with `a..b`, does the passes of the loop at the same time on several threads, in any order. Each value of the range gets one pass, and the program goes on when all are done. `continue` ends a pass, and the loop can have a label for it. The loop has no `<`, no `*` and no second variable, and it goes over a range only (E0627). A `break` or `return` that would leave the loop is an error too (E0627). Tests: `tests/joy2/lang/082_parallel_for.joy`, `tests/joy2/reject/lang_124_parallel_range.joy`, `tests/joy2/reject/lang_125_parallel_break.joy`, `tests/joy2/reject/lang_126_parallel_return.joy`

**42.2** The body sees the variables around the loop. It cannot assign one, nor a member of one (E0628), but it can write the elements of arrays and slices, and memory that a pointer leads to. A variable that the body declares is of its pass alone. Two passes that use the same memory, one of them to write it, need `std/atomic` or a lock. Without that it is a data race, which `--race` finds (37.6). Tests: `tests/joy2/lang/082_parallel_for.joy`, `tests/joy2/reject/lang_127_parallel_assign.joy`, `tests/std/run_std.joy`

**42.3** In the body, a number, pointer, slice or `[..]T` from around the loop has the value that it had when the loop began. If the body takes its address with `*`, it is the variable itself, as for all other types. Tests: `tests/joy2/lang/082_parallel_for.joy`

**42.4** The threads are in `std/thread`, which the program need not import, unless only the text of an `#insert` has such a loop (E0627). They start at the first loop, one less than there are processors, and the thread of the loop does passes too. A thread takes a piece of the passes at a time. There are at most 256 pieces, and their size does not depend on the number of threads. A loop does its passes in order, on its own thread, while another one runs, such as a loop around it. So do all loops in `joy run`, in a `#run` and in a program for WebAssembly. Tests: `tests/joy2/lang/082_parallel_for.joy`, `tests/joy2/reject/lang_128_parallel_insert.joy`, `tests/std/run_std.joy`

**42.5** The body has the context of the loop, but with the temporary memory and the `thread_index` of the thread that runs the pass. Temporary memory that a pass takes is of use only in that pass. Tests: `tests/joy2/lang/082_parallel_for.joy`, `tests/std/run_std.joy`
