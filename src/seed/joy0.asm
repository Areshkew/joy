; ======================================================================
; joy0.asm: the Joy-0 seed compiler. Main file.
; ======================================================================
;
; joy0 is the first compiler of the Joy bootstrap chain
; (docs/plan/bootstrap.md). It is written by hand so that a person can
; read and check all of it. The language it reads is Joy-0
; (docs/language/joy0.md).
;
; Build:   FASM.EXE joy0.asm joy0.exe     (fasm 1.73.35, docs/decisions.md D23)
;
; Command line:
;   joy0 --tokens <input.joy> [<input.joy> ...]
;       Prints the tokens of each file (joy0.md section 2 format).
;       Exit code 0, or 1 on a lexical error.
;   joy0 <output.asm> <input.joy> [<input.joy> ...]
;       Compiles the program to fasm text (joy0.md section 8).
;
; Files, in the order the compiler uses them:
;   io.asm       memory, files, output buffer, error exits
;   symbols.asm  the name table
;   lexer.asm    tokens
;   parser.asm   the syntax tree
;   checker.asm  names, types, constants, layout
;   codegen.asm  fasm text
;
; The seed uses no macro library: the import table is written out at
; the end of this file. This keeps every byte of the program visible.
; codegen.asm has two small macros of its own.

format PE64 console
entry start

; ----------------------------------------------------------------------
; Windows constants
; ----------------------------------------------------------------------
STD_OUTPUT            = -11
STD_ERROR             = -12
MEM_COMMIT_RESERVE    = 3000h
PAGE_READWRITE        = 4
GENERIC_READ          = 80000000h
GENERIC_WRITE         = 40000000h
FILE_SHARE_READ       = 1
OPEN_EXISTING         = 3
CREATE_ALWAYS         = 2
FILE_ATTRIBUTE_NORMAL = 80h
INVALID_HANDLE        = -1

OUT_SIZE = 65536                ; size of the output buffer
MAX_TYPE = 7FFFFFFFh            ; bytes of one type, elements of one array
MAX_FILES = 256                 ; input files in one program

section '.text' code readable executable

; ----------------------------------------------------------------------
; start: the program starts here.
; r12 = the list of argument addresses, r13 = how many are left.
; ----------------------------------------------------------------------
start:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        call    out_init
        call    sym_init
        call    split_command_line
        mov     r12, rax
        mov     r13, rdx
        add     r12, 8                          ; skip the program name
        dec     r13
        jz      usage
        mov     rcx, [r12]
        lea     rdx, [arg_tokens]
        call    cstr_eq
        test    eax, eax
        jz      .compile
        add     r12, 8                          ; skip --tokens
        dec     r13
        jz      usage
        mov     rcx, r12
        mov     rdx, r13
        call    read_files
        call    print_tokens
        jmp     .exit
.compile:                                       ; joy0 <output.asm> <input.joy> ...
        mov     rbx, [r12]                      ; the output file
        add     r12, 8
        dec     r13
        jz      usage
        mov     rcx, r12
        mov     rdx, r13
        call    read_files
        call    parse_files
        call    check_program
        mov     rcx, rbx
        call    gen_program
.exit:  call    out_flush
        xor     ecx, ecx
        call    [ExitProcess]

; ----------------------------------------------------------------------
; usage: prints how to use joy0 and stops with exit code 2.
; ----------------------------------------------------------------------
usage:
        lea     rcx, [msg_usage]
        call    fatal

; ----------------------------------------------------------------------
; split_command_line: splits the command line into words.
; Returns rax = the address of a list of word addresses, rdx = the
; number of words. Each word ends with a 0 byte. The first word is the
; program name.
; Words are separated by spaces or tabs. A '"' starts or ends a quoted
; part, in which spaces and tabs belong to the word; the '"' itself is
; not part of the word. A backslash is an ordinary byte.
; ----------------------------------------------------------------------
split_command_line:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], rsi
        mov     [rbp-24], rdi
        mov     [rbp-32], r12
        call    [GetCommandLineA]
        mov     rsi, rax                        ; the command line
        mov     rcx, rax
        call    cstr_len
        mov     rbx, rax                        ; its length
        lea     rcx, [rbx+2]                    ; words and their 0 bytes
        call    mem_alloc
        mov     rdi, rax
        lea     rcx, [rbx*8+8]                  ; at most one word per byte
        call    mem_alloc
        mov     r12, rax                        ; the list
        xor     ebx, ebx                        ; number of words
.space: mov     al, [rsi]
        test    al, al
        jz      .done
        cmp     al, ' '
        je      .skip
        cmp     al, 9
        jne     .word
.skip:  inc     rsi
        jmp     .space
.word:  mov     [r12+rbx*8], rdi
        inc     rbx
        xor     edx, edx                        ; 1 inside quotes
.byte:  mov     al, [rsi]
        test    al, al
        jz      .word_end
        inc     rsi
        cmp     al, '"'
        jne     .not_quote
        xor     edx, 1
        jmp     .byte
.not_quote:
        test    edx, edx
        jnz     .keep
        cmp     al, ' '
        je      .word_end
        cmp     al, 9
        je      .word_end
.keep:  mov     [rdi], al
        inc     rdi
        jmp     .byte
.word_end:
        mov     byte [rdi], 0
        inc     rdi
        jmp     .space
.done:  mov     rax, r12
        mov     rdx, rbx
        mov     rbx, [rbp-8]
        mov     rsi, [rbp-16]
        mov     rdi, [rbp-24]
        mov     r12, [rbp-32]
        leave
        ret

; ----------------------------------------------------------------------
; read_files: reads the rdx files named in the list rcx. Their names go
; in file_paths, their bytes and sizes in file_data. All files are read
; first, so a missing file stops the program before any other output,
; as in joy0i.py.
; ----------------------------------------------------------------------
read_files:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], rsi
        mov     rsi, rcx
        mov     [file_count], rdx
        cmp     rdx, MAX_FILES
        jbe     .count_ok
        lea     rcx, [msg_too_many_files]
        call    fatal
.count_ok:
        xor     ebx, ebx
.next:  cmp     rbx, [file_count]
        jae     .done
        mov     rcx, [rsi+rbx*8]
        mov     [file_paths+rbx*8], rcx
        call    read_file
        mov     rcx, rbx
        shl     rcx, 4
        mov     [file_data+rcx], rax
        mov     [file_data+rcx+8], rdx
        inc     rbx
        jmp     .next
.done:  mov     rbx, [rbp-8]
        mov     rsi, [rbp-16]
        leave
        ret

; ----------------------------------------------------------------------
; start_file: starts the lexer on file number rcx.
; ----------------------------------------------------------------------
start_file:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     [cur_file], rcx
        mov     rax, rcx
        shl     rax, 4
        mov     rdx, [file_data+rax]
        mov     r8, [file_data+rax+8]
        mov     rcx, [file_paths+rcx*8]
        call    lex_start
        leave
        ret

; ----------------------------------------------------------------------
; print_tokens: prints the tokens of every file, one per line:
; "<line>:<column> <KIND> <text>".
; ----------------------------------------------------------------------
print_tokens:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        xor     ebx, ebx
.file:  cmp     rbx, [file_count]
        jae     .done
        mov     rcx, rbx
        call    start_file
.token: call    lex_next
        call    print_token
        cmp     qword [tok_kind], TK_EOF
        jne     .token
        inc     rbx
        jmp     .file
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; parse_files: parses every file, in order, into one program.
; ----------------------------------------------------------------------
parse_files:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        xor     ebx, ebx
.file:  cmp     rbx, [file_count]
        jae     .done
        mov     rcx, rbx
        call    start_file
        call    parse_start
        call    parse_file
        inc     rbx
        jmp     .file
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; print_token: prints the current token as one line.
; ----------------------------------------------------------------------
print_token:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rcx, [tok_line]
        call    out_dec
        mov     cl, ':'
        call    out_byte
        mov     rcx, [tok_col]
        call    out_dec
        mov     cl, ' '
        call    out_byte
        mov     rax, [tok_kind]
        mov     rcx, [kind_names+rax*8]
        call    out_cstr
        cmp     qword [tok_kind], TK_EOF
        je      .end
        mov     cl, ' '
        call    out_byte
        mov     rcx, [tok_start]
        mov     rdx, [tok_len]
        call    out_bytes
.end:   mov     cl, 10
        call    out_byte
        leave
        ret

include 'io.asm'
include 'symbols.asm'
include 'lexer.asm'
include 'parser.asm'
include 'checker.asm'
include 'codegen.asm'

section '.data' data readable writeable

; ----------------------------------------------------------------------
; Texts
; ----------------------------------------------------------------------
arg_tokens        db '--tokens', 0
msg_usage         db 'usage: joy0 <output.asm> <input.joy> [<input.joy> ...]', 10
                  db '       joy0 --tokens <input.joy> [<input.joy> ...]', 0
msg_too_many_files db 'too many input files', 0
msg_cannot_write  db ': error: cannot write file', 0
msg_joy0          db 'joy0: ', 0
msg_no_memory     db 'out of memory', 0
msg_too_many_names db 'too many names', 0
msg_cannot_read   db ': error: cannot read file', 0
msg_error         db ': error: ', 0

; Lexical errors. The texts are the same as in joy0i.py.
msg_byte          db 'byte ', 0
msg_not_allowed   db ' is not allowed in Joy-0 source', 0
msg_0x            db '0x must be followed by hex digits', 0
msg_leading_0     db 'a decimal number may not start with 0', 0
msg_number_follow db 'a number must not be followed directly by a letter, digit or _', 0
msg_too_big       db 'the number does not fit in 64 bits', 0
msg_not_closed    db 'the string is not closed before the line end', 0
msg_bad_escape    db 'unknown escape in string', 0
msg_bad_x_escape  db '\x must be followed by exactly two hex digits', 0
msg_bad_directive db 'unknown directive; expected #foreign, #library or #char', 0
msg_unexpected    db "unexpected character '", 0

; Words for the name table: zero-terminated, an empty word ends a list.
keyword_list      db 'if', 0, 'else', 0, 'while', 0, 'break', 0, 'continue', 0
                  db 'return', 0, 'struct', 0, 'cast', 0, 'size_of', 0
                  db 'true', 0, 'false', 0, 'null', 0, 0
directive_list    db 'foreign', 0, 'library', 0, 'char', 0, 0
type_name_list    db 's64', 0, 's32', 0, 'u32', 0, 'u8', 0, 'bool', 0, 0
main_name         db 'main'

; Two-character PUNCT tokens, then a 0 word.
punct2            db '::', ':=', '->', '==', '!=', '<=', '>=', '<<', '>>', '&&', '||', '.*'
                  dw 0

; Parser errors. The texts are the same as in joy0i.py.
msg_found         db 'found ', 0
msg_end_of_file   db 'end of file', 0
msg_expected_q    db "expected '", 0
msg_exp_declaration db 'expected a declaration, ', 0
msg_exp_top       db "expected '::', ':' or ':=', ", 0
msg_exp_library_file db 'expected a library file name, ', 0
msg_exp_param_name db 'expected a parameter name, ', 0
msg_exp_library_name db 'expected a library name after #foreign, ', 0
msg_exp_member    db "expected a member name or '}', ", 0
msg_exp_type      db 'expected a type, ', 0
msg_exp_close_brace db "expected '}', ", 0
msg_exp_field_name db "expected a field name after '.', ", 0
msg_exp_char_string db 'expected a string after #char, ', 0
msg_exp_expression db 'expected an expression, ', 0
msg_chain         db 'comparisons do not chain; use && or parentheses', 0
msg_char_one      db '#char needs exactly one character or one escape', 0

; Binding powers of the binary operators: PUNCT value, level.
binary_levels     dw '||', 1, '&&', 2
                  dw '==', 3, '!=', 3, '<', 3, '<=', 3, '>', 3, '>=', 3
                  dw '|', 5, '^', 5, '&', 6, '<<', 7, '>>', 7
                  dw '+', 8, '-', 8, '*', 9, '/', 9, '%', 9, 0, 0

; Checker errors (c_fail formats). The texts are the same as in joy0i.py.
m_reserved        db "'%s' is a reserved type name", 0
m_already_at      db "'%s' is already declared at %p", 0
m_no_main         db "the program has no 'main :: () -> s64'", 0
m_bad_main        db "main must be declared as 'main :: () -> s64'", 0
m_contains_itself db "struct '%s' contains itself", 0
m_no_members      db "struct '%s' needs at least one member", 0
m_dup_member      db "struct '%s' already has a member '%s'", 0
m_unknown_type    db "unknown type '%s'", 0
m_not_a_type      db "'%s' is not a type", 0
m_array_size      db 'an array size must be a positive constant', 0
m_too_big         db 'the type is too big: more than 2147483647 bytes', 0
m_const_cycle     db "constant '%s' depends on itself", 0
m_not_int_const   db "'%s' is not an integer constant", 0
m_not_constant    db 'not a constant expression', 0
m_div_zero        db 'division by zero in a constant', 0
m_neg_shift       db 'negative shift count in a constant', 0
m_outside         db 'the constant is outside -2^63 to 2^64-1', 0
m_does_not_fit    db '%v does not fit in %t', 0
m_global_init     db 'a struct or array global cannot have an initial value', 0
m_global_string   db 'a string can only initialize a global declared as *u8', 0
m_global_null     db 'null needs a global declared with a pointer type', 0
m_expected_got_bool db 'expected %t, got bool', 0
m_expected_int_const db 'expected %t, got an integer constant', 0
m_dup_param       db "two parameters are named '%s'", 0
m_param_type      db 'a parameter must be an integer, bool or pointer', 0
m_return_type     db 'a return type must be an integer, bool or pointer', 0
m_not_library     db "'%s' is not a #library", 0
m_shadow          db "'%s' is already declared; Joy-0 has no shadowing", 0
m_no_return       db "'%s' must end with a return statement", 0
m_frame           db "the locals of '%s' use more than 4096 bytes", 0
m_expr_stmt       db 'an expression statement must be a call', 0
m_break           db "'break' is not inside a while loop", 0
m_continue        db "'continue' is not inside a while loop", 0
m_local_init      db 'a struct or array variable cannot have an initial value in Joy-0', 0
m_copy            db 'a whole struct or array cannot be copied in Joy-0', 0
m_assign_target   db "the left side of '=' must be a variable, field, array element or dereference", 0
m_assign_const    db "'%s' is a constant; it cannot be assigned", 0
m_assign_whole    db 'a whole struct or array cannot be assigned in Joy-0', 0
m_return_no_type  db "'%s' has no return type, so return takes no value", 0
m_return_needs    db 'return needs a value of type %t', 0
m_no_value        db "'%s' returns no value", 0
m_expected_got    db 'expected %t, got %t', 0
m_string          db 'a string can only be used where *u8 is expected', 0
m_null            db 'null needs a pointer type from the context', 0
m_unknown_name    db "unknown name '%s'", 0
m_proc_value      db "procedure '%s' can only be called", 0
m_type_value      db "'%s' is a type, not a value", 0
m_library_value   db "'%s' is a library, not a value", 0
m_needs_int_got   db "'%o' needs an integer, got %t", 0
m_address         db "'*' can only take the address of a variable, field, element or dereference", 0
m_const_address   db "'%s' is a constant; it has no address", 0
m_cannot_compare  db "'%o' cannot compare %t", 0
m_needs_ints      db "'%o' needs integers", 0
m_needs_ints_got  db "'%o' needs integers, got %t", 0
m_call_name       db 'only a procedure name can be called', 0
m_not_proc        db "'%s' is not a procedure", 0
m_arg_count       db "'%s' takes %d arguments, got %d", 0
m_index_int       db 'an index must be an integer, got %t', 0
m_cannot_index    db 'cannot index a value of type %t', 0
m_field_base      db "'.%s' needs a struct or a pointer to a struct, got %t", 0
m_no_member       db "struct '%s' has no member '%s'", 0
m_deref           db "'.*' needs a pointer, got %t", 0
m_cast            db 'cannot cast %t to %t', 0

; Code generator texts.
hex_digits        db '0123456789ABCDEF'
reg_rax           db 'rax', 0
reg_rcx           db 'rcx', 0
reg_rdx           db 'rdx', 0
reg_r8            db 'r8', 0
reg_r9            db 'r9', 0
ins_jmp           db 'jmp ', 0
ins_jz            db 'jz ', 0
ins_jnz           db 'jnz ', 0
ins_jne           db 'jne ', 0
data_db           db ' db ', 0
data_dd           db ' dd ', 0
data_dq           db ' dq ', 0
; Comparisons: the operator (2 bytes), then the setcc ending (6 bytes).
compare_signed    dw '=='
                  db 'e', 0, 0, 0, 0, 0
                  dw '!='
                  db 'ne', 0, 0, 0, 0
                  dw '<'
                  db 'l', 0, 0, 0, 0, 0
                  dw '<='
                  db 'le', 0, 0, 0, 0
                  dw '>'
                  db 'g', 0, 0, 0, 0, 0
                  dw '>='
                  db 'ge', 0, 0, 0, 0
compare_unsigned  dw '=='
                  db 'e', 0, 0, 0, 0, 0
                  dw '!='
                  db 'ne', 0, 0, 0, 0
                  dw '<'
                  db 'b', 0, 0, 0, 0, 0
                  dw '<='
                  db 'be', 0, 0, 0, 0
                  dw '>'
                  db 'a', 0, 0, 0, 0, 0
                  dw '>='
                  db 'ae', 0, 0, 0, 0
program_head      db 'format PE64 console', 10
                  db 'entry __start', 10
                  db "section '.text' code readable executable", 10
                  db '__start:', 10
                  db 9, 'sub rsp, 40', 10
                  db 9, 'call P_main', 10
                  db 9, 'mov ecx, eax', 10
                  db 9, 'call [__ExitProcess]', 10, 0
data_head         db 10, "section '.data' data readable writeable", 10
                  db 9, 'dq 0', 10, 0
idata_head        db 10, "section '.idata' import data readable writeable", 10, 0
idata_exit        db 9, 'dd 0, 0, 0, rva __k32_name, rva __k32_table', 10
                  db 9, 'dd 0, 0, 0, 0, 0', 10
                  db '__k32_table:', 10
                  db '__ExitProcess dq rva __exit_hint', 10
                  db 9, 'dq 0', 10
                  db "__k32_name db 'KERNEL32.DLL', 0", 10
                  db 'align 2', 10
                  db '__exit_hint dw 0', 10
                  db 9, "db 'ExitProcess', 0", 10, 0

; Names of the token kinds, in the order of the TK_ values.
name_eof          db 'EOF', 0
name_name         db 'NAME', 0
name_keyword      db 'KEYWORD', 0
name_int          db 'INT', 0
name_string       db 'STRING', 0
name_directive    db 'DIRECTIVE', 0
name_punct        db 'PUNCT', 0
align 8
kind_names        dq name_eof, name_name, name_keyword, name_int
                  dq name_string, name_directive, name_punct

; char_class: one byte of CH_ bits (lexer.asm) for each byte value.
char_class:
repeat 256
        c = % - 1
        v = 0
        if (c >= 'A' & c <= 'Z') | (c >= 'a' & c <= 'z') | c = '_'
                v = v or CH_NAME
        end if
        if c >= '0' & c <= '9'
                v = v or CH_DIGIT or CH_HEX
        end if
        if (c >= 'A' & c <= 'F') | (c >= 'a' & c <= 'f')
                v = v or CH_HEX
        end if
        if c = 9 | c = 10 | c = 13 | (c >= 32 & c <= 126)
                v = v or CH_OK
        end if
        if c = ':' | c = ';' | c = ',' | c = '.' | c = '(' | c = ')' | c = '{' | c = '}' | c = '[' | c = ']' | c = '=' | c = '<' | c = '>' | c = '+' | c = '-' | c = '*' | c = '/' | c = '%' | c = '&' | c = '|' | c = '^' | c = '~' | c = '!'
                v = v or CH_PUNCT
        end if
        db v
end repeat

; ----------------------------------------------------------------------
; The built-in types (checker.asm, TY_ fields). builtin_types lists them
; in the order of the TYPE_ kinds of symbols.asm.
; ----------------------------------------------------------------------
align 8
builtin_types     dq ty_s64, ty_s32, ty_u32, ty_u8, ty_bool
;                    kind    size align signed max                 min                  ptr arrays next name
ty_s64            dq T_INT,  8,   8,    1,     7FFFFFFFFFFFFFFFh,  8000000000000000h,   0,  0,     0,   name_s64
ty_s32            dq T_INT,  4,   4,    1,     7FFFFFFFh,          0FFFFFFFF80000000h,  0,  0,     0,   name_s32
ty_u32            dq T_INT,  4,   4,    0,     0FFFFFFFFh,         0,                   0,  0,     0,   name_u32
ty_u8             dq T_INT,  1,   1,    0,     0FFh,               0,                   0,  0,     0,   name_u8
ty_bool           dq T_BOOL, 1,   1,    0,     0,                  0,                   0,  0,     0,   name_bool
name_s64          db 's64', 0
name_s32          db 's32', 0
name_u32          db 'u32', 0
name_u8           db 'u8', 0
name_bool         db 'bool', 0

; ----------------------------------------------------------------------
; Variables
; ----------------------------------------------------------------------
align 8
; io.asm
stdout_handle     dq 0
out_handle        dq 0          ; where out_flush writes
out_path          dq 0          ; the output file name
stderr_handle     dq 0
out_buf           dq 0          ; the output buffer
out_len           dq 0          ; bytes in it
io_count          dq 0          ; byte count from ReadFile and WriteFile
file_size         dq 0
cur_path          dq 0          ; name of the file being read, for errors
dec_buf           rb 24         ; digits for out_dec
one_byte          rb 8          ; the byte for out_byte

; symbols.asm
sym_table         dq 0
sym_count         dq 0

; lexer.asm: where the lexer is
lex_pos           dq 0          ; the next byte
lex_end           dq 0          ; just after the last byte
lex_line          dq 0          ; the current line, from 1
line_start        dq 0          ; the first byte of the current line
str_pool          dq 0          ; where the next decoded string goes

; lexer.asm: the current token
tok_kind          dq 0
tok_start         dq 0          ; its first byte
tok_len           dq 0          ; its length in bytes
tok_line          dq 0
tok_col           dq 0
tok_value         dq 0          ; INT: the value
tok_sym           dq 0          ; NAME, KEYWORD, DIRECTIVE: the name table entry
tok_str           dq 0          ; STRING: the decoded bytes
tok_str_len       dq 0          ; STRING: how many

; joy0.asm: the input files
file_count        dq 0
file_paths        rq MAX_FILES  ; their names
file_data         rq MAX_FILES * 2 ; per file: bytes, count
cur_file          dq 0          ; the number of the file being read

; symbols.asm
sym_main          dq 0          ; the entry of the name main

; parser.asm
arena_next        dq 0          ; free memory for nodes and types
arena_end         dq 0
tok_ring          rb TOK_RING * TOKEN_SIZE ; the last tokens read
tok_count         dq 0          ; how many tokens of this file were read
tok_index         dq 0          ; the next token to use
decl_first        dq 0          ; the declarations of the program
decl_last         dq 0
text_buf          rb 64         ; for building an error text

; checker.asm
ty_ptr_u8         dq 0          ; the type *u8
fail_arg3         dq 0          ; the third value of a c_fail message
fit_value         rq 2          ; the constant in a "does not fit" message
local_stack       dq 0          ; names of the visible locals
local_count       dq 0
cur_proc          dq 0          ; the procedure being checked
loop_depth        dq 0          ; how many while loops are around
locals_end        dq 0          ; bytes of locals so far
string_first      dq 0          ; all STRING nodes, linked by N_D
string_count      dq 0

; codegen.asm
label_count       dq 0
return_label      dq 0
loop_top          dq 0          ; labels of the innermost while loop
loop_end          dq 0
frame_locals      dq 0          ; L: bytes of locals of this procedure
temp_depth        dq 0          ; temporary slots in use
temp_max          dq 0          ; the most used at once
call_args_max     dq 0          ; the most arguments of one call
arg_registers     dq reg_rcx, reg_rdx, reg_r8, reg_r9

; ----------------------------------------------------------------------
; Imports from kernel32.dll, written out by hand (PE format).
; The import directory has one entry for kernel32.dll and an empty
; entry at the end. Each name below is a slot that Windows fills with
; the procedure's address when the program loads.
; ----------------------------------------------------------------------
section '.idata' import data readable writeable

        dd 0, 0, 0, rva kernel32_name, rva kernel32_table
        dd 0, 0, 0, 0, 0

kernel32_table:
GetStdHandle    dq rva _GetStdHandle
WriteFile       dq rva _WriteFile
ReadFile        dq rva _ReadFile
CreateFileA     dq rva _CreateFileA
CloseHandle     dq rva _CloseHandle
GetFileSizeEx   dq rva _GetFileSizeEx
VirtualAlloc    dq rva _VirtualAlloc
GetCommandLineA dq rva _GetCommandLineA
ExitProcess     dq rva _ExitProcess
                dq 0

kernel32_name   db 'KERNEL32.DLL', 0

; Each name is a 2-byte hint (0) and the zero-terminated name.
align 2
_GetStdHandle    dw 0
                 db 'GetStdHandle', 0
align 2
_WriteFile       dw 0
                 db 'WriteFile', 0
align 2
_ReadFile        dw 0
                 db 'ReadFile', 0
align 2
_CreateFileA     dw 0
                 db 'CreateFileA', 0
align 2
_CloseHandle     dw 0
                 db 'CloseHandle', 0
align 2
_GetFileSizeEx   dw 0
                 db 'GetFileSizeEx', 0
align 2
_VirtualAlloc    dw 0
                 db 'VirtualAlloc', 0
align 2
_GetCommandLineA dw 0
                 db 'GetCommandLineA', 0
align 2
_ExitProcess     dw 0
                 db 'ExitProcess', 0
