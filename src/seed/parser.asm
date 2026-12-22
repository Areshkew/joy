; ======================================================================
; parser.asm: builds the syntax tree (joy0.md section 3).
; Part of joy0, the Joy-0 seed compiler.
; ======================================================================
;
; The parser follows the grammar of joy0.md section 3 and the parser of
; joy0i.py, procedure by procedure, so both report the same first error.
;
; Tokens are read from the lexer only when the parser looks at them, so
; a lexical error is reported when the parser reaches that token, as in
; joy0i.py.

; ----------------------------------------------------------------------
; Syntax tree nodes. Every node is NODE_SIZE bytes. The meaning of the
; fields N_A to N_H depends on the kind; the list below gives it.
; ----------------------------------------------------------------------
N_KIND = 0                      ; 4 bytes: one of the N_ kinds below
N_OP   = 4                      ; 4 bytes: operator, as its PUNCT value
N_POS  = 8                      ; position: file shl 48 + line shl 24 + column
N_A    = 16
N_B    = 24
N_C    = 32
N_D    = 40
N_E    = 48
N_F    = 56
N_G    = 64
N_H    = 72
N_TY   = 80                     ; the type, set by the checker
N_NEXT = 88                     ; the next node in a list
NODE_SIZE = 96

; Expressions.
N_INT     = 1                   ; A = value
N_CHAR    = 2                   ; A = value
N_STRING  = 3                   ; A = decoded bytes, B = count, C = label number
N_BOOL    = 4                   ; A = 0 or 1
N_NULL    = 5
N_NAME    = 6                   ; A = name; checker: B = the local, parameter or global
N_UNARY   = 7                   ; OP, A = operand
N_BINARY  = 8                   ; OP, A = left, B = right
N_CALL    = 9                   ; A = callee (N_NAME), B = first argument, C = count;
                                ; checker: D = the procedure
N_INDEX   = 10                  ; A = base, B = index; checker: C = element size, D = 1 on an array
N_FIELD   = 11                  ; A = base, B = member name; checker: C = offset, D = 1 via a pointer
N_DEREF   = 12                  ; A = base
N_CAST    = 13                  ; A = type, B = operand
N_SIZEOF  = 14                  ; A = type
N_CONST   = 15                  ; a folded constant (made by the checker): A = low, B = high 64 bits

; Statements.
N_LOCAL    = 20                 ; A = name, B = type or 0, C = initial value or 0; checker: D = offset
N_ASSIGN   = 21                 ; A = target, B = value
N_EXPR     = 22                 ; A = the call
N_IF       = 23                 ; A = condition, B = block, C = else part (N_BLOCK, N_IF) or 0
N_WHILE    = 24                 ; A = condition, B = block
N_BREAK    = 25
N_CONTINUE = 26
N_RETURN   = 27                 ; A = value or 0
N_BLOCK    = 28                 ; A = first statement, B = position of the '}'

; Top-level declarations and their parts.
N_PROC     = 40                 ; A = name, B = first parameter, C = return type or 0,
                                ; D = block, or 0 for #foreign; foreign: E = library name,
                                ; F = its position, G and H = the name in the DLL (bytes, count)
                                ; checker: TY = return type or 0; with a block: F = locals size
N_PARAM    = 41                 ; A = name, B = type; checker: C = index
N_STRUCT   = 42                 ; A = name, B = first member; checker: C = the struct type
N_MEMBER   = 43                 ; A = name, B = type; checker: C = offset
N_LIBRARY  = 44                 ; A = name, B and C = the file name (bytes, count)
N_CONSTDEF = 45                 ; A = name, B = value; checker: C = state, D and E = value
N_GLOBAL   = 46                 ; A = name, B = type or 0, C = initial value or 0;
                                ; checker: D = value, E = string node

; Type syntax.
N_TNAME    = 50                 ; A = name
N_TPTR     = 51                 ; A = target
N_TARRAY   = 52                 ; A = size expression, B = element

; Fields of a token in the token buffer: the tok_ variables, in order.
T_KIND = 0
T_START = 8
T_LEN = 16
T_LINE = 24
T_COL = 32
T_VALUE = 40
T_SYM = 48
T_STR = 56
T_STR_LEN = 64
TOKEN_SIZE = 72

; ----------------------------------------------------------------------
; arena_alloc: returns rax = rcx bytes of zeroed memory, 8-aligned.
; The memory is never freed.
; ----------------------------------------------------------------------
ARENA_CHUNK = 1048576

arena_alloc:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        add     rcx, 7
        and     rcx, -8
        mov     rax, [arena_next]
        lea     rdx, [rax+rcx]
        cmp     rdx, [arena_end]
        jbe     .fits
        mov     [rbp-8], rcx                    ; a new chunk
        mov     ecx, ARENA_CHUNK
        cmp     qword [rbp-8], rcx
        jbe     .chunk
        mov     rcx, [rbp-8]
.chunk: mov     [rbp-16], rcx
        call    mem_alloc
        mov     rdx, [rbp-16]
        add     rdx, rax
        mov     [arena_end], rdx
        mov     rcx, [rbp-8]
        lea     rdx, [rax+rcx]
.fits:  mov     [arena_next], rdx
        leave
        ret

; ----------------------------------------------------------------------
; new_node: returns rax = a new node of kind ecx, at the position of the
; token rdx.
; ----------------------------------------------------------------------
new_node:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        mov     ecx, NODE_SIZE
        call    arena_alloc
        mov     rcx, [rbp-8]
        mov     [rax+N_KIND], ecx
        mov     [rbp-8], rax
        mov     rcx, [rbp-16]
        call    tok_pos
        mov     rcx, rax
        mov     rax, [rbp-8]
        mov     [rax+N_POS], rcx
        leave
        ret

; ----------------------------------------------------------------------
; tok_pos: returns rax = the position of the token rcx, as in N_POS.
; ----------------------------------------------------------------------
tok_pos:
        mov     rax, [cur_file]
        shl     rax, 24
        or      rax, [rcx+T_LINE]
        shl     rax, 24
        or      rax, [rcx+T_COL]
        ret

; ----------------------------------------------------------------------
; parse_start: gets ready to parse a file whose lexer was started.
; ----------------------------------------------------------------------
parse_start:
        mov     qword [tok_count], 0
        mov     qword [tok_index], 0
        ret

; ----------------------------------------------------------------------
; Tokens read so far are kept in tok_ring, a ring of TOK_RING slots:
; token number k is in slot k mod TOK_RING. The parser looks at most 2
; tokens ahead, and keeps a token it has used only while it reads the
; next few. So a token must not be used after the parser has read more
; than TOK_RING - 3 tokens past it; copy what is needed before.
; ----------------------------------------------------------------------
TOK_RING = 8                    ; a power of two

; tok_slot: returns rax = the address of the slot of token number rax.
tok_slot:
        and     eax, TOK_RING - 1
        imul    eax, eax, TOKEN_SIZE
        lea     rdx, [tok_ring]
        add     rax, rdx
        ret

; ----------------------------------------------------------------------
; p_peek: returns rax = the token ecx places ahead, without using it.
; Past the end it returns the EOF token.
; ----------------------------------------------------------------------
p_peek:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rsi
        mov     [rbp-16], rdi
        mov     edx, ecx
        add     rdx, [tok_index]
        mov     [rbp-24], rdx                   ; the index wanted
.again: mov     rax, [tok_count]
        cmp     [rbp-24], rax
        jb      .have
        test    rax, rax                        ; already at EOF?
        jz      .lex
        dec     rax
        call    tok_slot
        cmp     qword [rax+T_KIND], TK_EOF
        je      .done
.lex:   call    lex_next
        mov     rax, [tok_count]
        call    tok_slot
        mov     rdi, rax
        lea     rsi, [tok_kind]
        mov     ecx, TOKEN_SIZE / 8
        rep movsq
        inc     qword [tok_count]
        jmp     .again
.have:  mov     rax, [rbp-24]
        call    tok_slot
.done:  mov     rsi, [rbp-8]
        mov     rdi, [rbp-16]
        leave
        ret

; ----------------------------------------------------------------------
; p_next: uses the next token and returns rax = it. EOF is never used up.
; ----------------------------------------------------------------------
p_next:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        xor     ecx, ecx
        call    p_peek
        cmp     qword [rax+T_KIND], TK_EOF
        je      .done
        inc     qword [tok_index]
.done:  leave
        ret

; ----------------------------------------------------------------------
; p_at: returns eax = 1 if the next token has kind ecx and value rdx
; (a PUNCT, KEYWORD or DIRECTIVE value), else 0. rcx is kept.
; ----------------------------------------------------------------------
p_at:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        xor     ecx, ecx
        call    p_peek
        mov     rcx, [rbp-8]
        mov     rdx, [rbp-16]
        cmp     [rax+T_KIND], rcx
        jne     .no
        cmp     [rax+T_VALUE], rdx
        jne     .no
        mov     eax, 1
        leave
        ret
.no:    xor     eax, eax
        leave
        ret

; p_at_punct: p_at for a PUNCT with value edx. p_at_keyword: for a KEYWORD.
p_at_punct:
        mov     ecx, TK_PUNCT
        jmp     p_at
p_at_keyword:
        mov     ecx, TK_KEYWORD
        jmp     p_at

; ----------------------------------------------------------------------
; p_fail_found: stops with "<text> found <token>" at the token rdx.
; rcx = the text before "found", such as "expected ';', ".
; ----------------------------------------------------------------------
p_fail_found:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        mov     rcx, [rdx+T_LINE]
        mov     rdx, [rdx+T_COL]
        call    fail_begin
        mov     rcx, [rbp-8]
        call    out_cstr
        lea     rcx, [msg_found]
        call    out_cstr
        mov     rdx, [rbp-16]                   ; describe(token)
        cmp     qword [rdx+T_KIND], TK_EOF
        jne     .text
        lea     rcx, [msg_end_of_file]
        call    out_cstr
        jmp     .end
.text:  mov     cl, "'"
        call    out_byte
        mov     rdx, [rbp-16]
        mov     rcx, [rdx+T_START]
        mov     rdx, [rdx+T_LEN]
        call    out_bytes
        mov     cl, "'"
        call    out_byte
.end:   mov     ecx, 1
        call    err_end

; ----------------------------------------------------------------------
; p_fail_at: stops with the text rcx at the token rdx.
; ----------------------------------------------------------------------
p_fail_at:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     rcx, [rdx+T_LINE]
        mov     rdx, [rdx+T_COL]
        call    fail_begin
        mov     rcx, [rbp-8]
        call    out_cstr
        mov     ecx, 1
        call    err_end

; ----------------------------------------------------------------------
; p_expect_punct: uses the next token if it is the PUNCT edx and returns
; rax = it. Otherwise stops with "expected 'X', found ...".
; ----------------------------------------------------------------------
p_expect_punct:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rdx
        call    p_at_punct
        test    eax, eax
        jz      .fail
        call    p_next
        leave
        ret
.fail:  lea     rcx, [msg_expected_q]           ; "expected '"
        lea     rdx, [text_buf]
        call    copy_cstr
        mov     rcx, [rbp-8]                    ; the PUNCT, one or two bytes
        mov     [rax], cl
        inc     rax
        test    ch, ch
        jz      .one
        mov     [rax], ch
        inc     rax
.one:   mov     dword [rax], "', " ; then a 0 byte
        xor     ecx, ecx
        call    p_peek
        mov     rdx, rax
        lea     rcx, [text_buf]
        call    p_fail_found

; ----------------------------------------------------------------------
; copy_cstr: copies the zero-terminated text rcx to rdx. Returns rax =
; the address of the 0 byte written at the end.
; ----------------------------------------------------------------------
copy_cstr:
        mov     al, [rcx]
        mov     [rdx], al
        test    al, al
        jz      .done
        inc     rcx
        inc     rdx
        jmp     copy_cstr
.done:  mov     rax, rdx
        ret

; ----------------------------------------------------------------------
; p_expect_kind: uses the next token if it has kind ecx and returns
; rax = it. Otherwise stops with "expected <rdx>, found ...", where rdx
; is a text such as "expected a parameter name, ".
; ----------------------------------------------------------------------
p_expect_kind:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        xor     ecx, ecx
        call    p_peek
        mov     rcx, [rbp-8]
        cmp     [rax+T_KIND], rcx
        jne     .fail
        call    p_next
        leave
        ret
.fail:  mov     rdx, rax
        mov     rcx, [rbp-16]
        call    p_fail_found

; ----------------------------------------------------------------------
; parse_file: parses the whole file and adds its declarations to the
; program list (decl_first, decl_last).
; file = { top_level } ;
; ----------------------------------------------------------------------
parse_file:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
.next:  xor     ecx, ecx
        call    p_peek
        cmp     qword [rax+T_KIND], TK_EOF
        je      .done
        call    parse_top_level
        mov     rcx, [decl_last]
        test    rcx, rcx
        jnz     .link
        mov     [decl_first], rax
        jmp     .linked
.link:  mov     [rcx+N_NEXT], rax
.linked:
        mov     [decl_last], rax
        jmp     .next
.done:  leave
        ret

; ----------------------------------------------------------------------
; parse_top_level: returns rax = one top-level declaration.
; top_level = NAME "::" top_value
;           | NAME ":" type [ "=" const_init ] ";"
;           | NAME ":=" const_init ";" ;
; ----------------------------------------------------------------------
parse_top_level:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     ecx, TK_NAME
        lea     rdx, [msg_exp_declaration]
        call    p_expect_kind
        mov     rbx, rax                        ; the name token
        mov     edx, '::'
        call    p_at_punct
        test    eax, eax
        jz      .not_value
        call    p_next
        mov     rcx, rbx
        call    parse_top_value
        jmp     .done
.not_value:
        mov     edx, ':'
        call    p_at_punct
        test    eax, eax
        jz      .not_typed
        call    p_next
        mov     ecx, N_GLOBAL
        mov     rdx, rbx
        call    new_node
        mov     [rbp-16], rax
        mov     rcx, [rbx+T_SYM]
        mov     [rax+N_A], rcx
        call    parse_type
        mov     rcx, [rbp-16]
        mov     [rcx+N_B], rax
        mov     edx, '='
        call    p_at_punct
        test    eax, eax
        jz      .global_end
        call    p_next
        mov     ecx, 1
        call    parse_expression
        mov     rcx, [rbp-16]
        mov     [rcx+N_C], rax
        jmp     .global_end
.not_typed:
        mov     edx, ':='
        call    p_at_punct
        test    eax, eax
        jz      .fail
        call    p_next
        mov     ecx, N_GLOBAL
        mov     rdx, rbx
        call    new_node
        mov     [rbp-16], rax
        mov     rcx, [rbx+T_SYM]
        mov     [rax+N_A], rcx
        mov     ecx, 1
        call    parse_expression
        mov     rcx, [rbp-16]
        mov     [rcx+N_C], rax
.global_end:
        mov     edx, ';'
        call    p_expect_punct
        mov     rax, [rbp-16]
.done:  mov     rbx, [rbp-8]
        leave
        ret
.fail:  xor     ecx, ecx
        call    p_peek
        mov     rdx, rax
        lea     rcx, [msg_exp_top]
        call    p_fail_found

; ----------------------------------------------------------------------
; parse_top_value: returns rax = the declaration after "NAME ::".
; rcx = the name token.
; top_value = procedure | "struct" ... | "#library" STRING ";" | const_expr ";" ;
; ----------------------------------------------------------------------
parse_top_value:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, rcx
        mov     edx, '('
        call    p_at_punct
        test    eax, eax
        jz      .not_proc
        call    starts_procedure
        test    eax, eax
        jz      .not_proc
        mov     rcx, rbx
        call    parse_procedure
        jmp     .done
.not_proc:
        mov     edx, KW_STRUCT
        call    p_at_keyword
        test    eax, eax
        jz      .not_struct
        mov     rcx, rbx
        call    parse_struct
        jmp     .done
.not_struct:
        mov     ecx, TK_DIRECTIVE
        mov     edx, DIR_LIBRARY
        call    p_at
        test    eax, eax
        jz      .constant
        call    p_next
        mov     ecx, N_LIBRARY
        mov     rdx, rbx
        call    new_node
        mov     [rbp-16], rax
        mov     rcx, [rbx+T_SYM]
        mov     [rax+N_A], rcx
        mov     ecx, TK_STRING
        lea     rdx, [msg_exp_library_file]
        call    p_expect_kind
        mov     rcx, [rbp-16]
        mov     rdx, [rax+T_STR]
        mov     [rcx+N_B], rdx
        mov     rdx, [rax+T_STR_LEN]
        mov     [rcx+N_C], rdx
        jmp     .semicolon
.constant:
        mov     ecx, N_CONSTDEF
        mov     rdx, rbx
        call    new_node
        mov     [rbp-16], rax
        mov     rcx, [rbx+T_SYM]
        mov     [rax+N_A], rcx
        mov     ecx, 1
        call    parse_expression
        mov     rcx, [rbp-16]
        mov     [rcx+N_B], rax
.semicolon:
        mov     edx, ';'
        call    p_expect_punct
        mov     rax, [rbp-16]
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; starts_procedure: returns eax = 1 if the "(" ahead starts a parameter
; list, not a constant in parentheses: "()" or "( NAME :".
; ----------------------------------------------------------------------
starts_procedure:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     ecx, 1
        call    p_peek
        cmp     qword [rax+T_KIND], TK_PUNCT
        jne     .name
        cmp     qword [rax+T_VALUE], ')'
        je      .yes
.name:  cmp     qword [rax+T_KIND], TK_NAME
        jne     .no
        mov     ecx, 2
        call    p_peek
        cmp     qword [rax+T_KIND], TK_PUNCT
        jne     .no
        cmp     qword [rax+T_VALUE], ':'
        jne     .no
.yes:   mov     eax, 1
        leave
        ret
.no:    xor     eax, eax
        leave
        ret

; ----------------------------------------------------------------------
; parse_procedure: returns rax = a procedure. rcx = the name token.
; procedure = "(" [ param { "," param } ] ")" [ "->" type ]
;             ( block | "#foreign" NAME [ STRING ] ";" ) ;
; ----------------------------------------------------------------------
parse_procedure:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     r13, rcx                        ; the name token
        mov     rdx, rcx
        mov     ecx, N_PROC
        call    new_node
        mov     rbx, rax                        ; the procedure
        mov     rcx, [r13+T_SYM]
        mov     [rbx+N_A], rcx
        mov     edx, '('
        call    p_expect_punct
        xor     r12d, r12d                      ; the last parameter
        mov     edx, ')'
        call    p_at_punct
        test    eax, eax
        jnz     .params_done
.param: mov     ecx, TK_NAME
        lea     rdx, [msg_exp_param_name]
        call    p_expect_kind
        mov     rdx, rax
        mov     r13, rax
        mov     ecx, N_PARAM
        call    new_node
        mov     rcx, [r13+T_SYM]
        mov     [rax+N_A], rcx
        test    r12, r12
        jnz     .link
        mov     [rbx+N_B], rax
        jmp     .linked
.link:  mov     [r12+N_NEXT], rax
.linked:
        mov     r12, rax
        mov     edx, ':'
        call    p_expect_punct
        call    parse_type
        mov     [r12+N_B], rax
        mov     edx, ','
        call    p_at_punct
        test    eax, eax
        jz      .params_done
        call    p_next
        jmp     .param
.params_done:
        mov     edx, ')'
        call    p_expect_punct
        mov     edx, '->'
        call    p_at_punct
        test    eax, eax
        jz      .no_return_type
        call    p_next
        call    parse_type
        mov     [rbx+N_C], rax
.no_return_type:
        mov     ecx, TK_DIRECTIVE
        mov     edx, DIR_FOREIGN
        call    p_at
        test    eax, eax
        jz      .body
        call    p_next
        mov     ecx, TK_NAME
        lea     rdx, [msg_exp_library_name]
        call    p_expect_kind
        mov     rcx, [rax+T_SYM]
        mov     [rbx+N_E], rcx
        mov     rcx, rax                        ; position of the library name
        call    tok_pos
        mov     [rbx+N_F], rax
        mov     rcx, [rbx+N_A]                  ; the DLL name is the Joy name ...
        mov     rdx, [rcx+SYM_PTR]
        mov     [rbx+N_G], rdx
        mov     edx, [rcx+SYM_LEN]
        mov     [rbx+N_H], rdx
        xor     ecx, ecx
        call    p_peek
        cmp     qword [rax+T_KIND], TK_STRING
        jne     .foreign_end
        call    p_next                          ; ... unless a STRING gives it
        mov     rdx, [rax+T_STR]
        mov     [rbx+N_G], rdx
        mov     rdx, [rax+T_STR_LEN]
        mov     [rbx+N_H], rdx
.foreign_end:
        mov     edx, ';'
        call    p_expect_punct
        jmp     .done
.body:  call    parse_block
        mov     [rbx+N_D], rax
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; ----------------------------------------------------------------------
; parse_struct: returns rax = a struct. rcx = the name token.
; "struct" "{" { NAME ":" type ";" } "}"
; ----------------------------------------------------------------------
parse_struct:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     rdx, rcx
        mov     r13, rcx
        mov     ecx, N_STRUCT
        call    new_node
        mov     rbx, rax
        mov     rcx, [r13+T_SYM]
        mov     [rbx+N_A], rcx
        call    p_next                          ; "struct"
        mov     edx, '{'
        call    p_expect_punct
        xor     r12d, r12d                      ; the last member
.member:
        mov     edx, '}'
        call    p_at_punct
        test    eax, eax
        jnz     .end
        mov     ecx, TK_NAME
        lea     rdx, [msg_exp_member]
        call    p_expect_kind
        mov     r13, rax
        mov     ecx, N_MEMBER
        mov     rdx, rax
        call    new_node
        mov     rcx, [r13+T_SYM]
        mov     [rax+N_A], rcx
        test    r12, r12
        jnz     .link
        mov     [rbx+N_B], rax
        jmp     .linked
.link:  mov     [r12+N_NEXT], rax
.linked:
        mov     r12, rax
        mov     edx, ':'
        call    p_expect_punct
        call    parse_type
        mov     [r12+N_B], rax
        mov     edx, ';'
        call    p_expect_punct
        jmp     .member
.end:   call    p_next
        mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; ----------------------------------------------------------------------
; parse_type: returns rax = a type.
; type = NAME | "*" type | "[" const_expr "]" type ;
; ----------------------------------------------------------------------
parse_type:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        xor     ecx, ecx
        call    p_peek
        mov     rdx, rax
        cmp     qword [rax+T_KIND], TK_PUNCT
        jne     .name
        cmp     qword [rax+T_VALUE], '*'
        jne     .array
        call    p_next
        mov     rdx, rax
        mov     ecx, N_TPTR
        call    new_node
        mov     rbx, rax
        call    parse_type
        mov     [rbx+N_A], rax
        jmp     .done
.array: cmp     qword [rax+T_VALUE], '['
        jne     .fail
        call    p_next
        mov     rdx, rax
        mov     ecx, N_TARRAY
        call    new_node
        mov     rbx, rax
        mov     ecx, 1
        call    parse_expression
        mov     [rbx+N_A], rax
        mov     edx, ']'
        call    p_expect_punct
        call    parse_type
        mov     [rbx+N_B], rax
        jmp     .done
.name:  cmp     qword [rax+T_KIND], TK_NAME
        jne     .fail
        call    p_next
        mov     [rbp-16], rax
        mov     rdx, rax
        mov     ecx, N_TNAME
        call    new_node
        mov     rbx, rax
        mov     rdx, [rbp-16]
        mov     rcx, [rdx+T_SYM]
        mov     [rbx+N_A], rcx
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        leave
        ret
.fail:  lea     rcx, [msg_exp_type]
        call    p_fail_found

; ----------------------------------------------------------------------
; parse_block: returns rax = a block.
; block = "{" { statement } "}" ;
; ----------------------------------------------------------------------
parse_block:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     edx, '{'
        call    p_expect_punct
        mov     rdx, rax
        mov     ecx, N_BLOCK
        call    new_node
        mov     rbx, rax
        xor     r12d, r12d                      ; the last statement
.stmt:  mov     edx, '}'
        call    p_at_punct
        test    eax, eax
        jnz     .end
        xor     ecx, ecx
        call    p_peek
        cmp     qword [rax+T_KIND], TK_EOF
        je      .eof
        call    parse_statement
        test    r12, r12
        jnz     .link
        mov     [rbx+N_A], rax
        jmp     .linked
.link:  mov     [r12+N_NEXT], rax
.linked:
        mov     r12, rax
        jmp     .stmt
.end:   call    p_next                          ; the '}'
        mov     rcx, rax
        call    tok_pos
        mov     [rbx+N_B], rax
        mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret
.eof:   mov     rdx, rax
        lea     rcx, [msg_exp_close_brace]
        call    p_fail_found

; ----------------------------------------------------------------------
; parse_statement: returns rax = one statement (joy0.md section 3).
; ----------------------------------------------------------------------
parse_statement:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        xor     ecx, ecx
        call    p_peek
        mov     rbx, rax                        ; the first token
        mov     rcx, rax
        call    tok_pos
        mov     [rbp-32], rax                   ; its position, kept for N_EXPR
        cmp     qword [rbx+T_KIND], TK_NAME
        jne     .not_local
        mov     ecx, 1
        call    p_peek
        cmp     qword [rax+T_KIND], TK_PUNCT
        jne     .not_local
        cmp     qword [rax+T_VALUE], ':'
        je      .local_typed
        cmp     qword [rax+T_VALUE], ':='
        je      .local_untyped
.not_local:
        cmp     qword [rbx+T_KIND], TK_KEYWORD
        jne     .other
        mov     rax, [rbx+T_VALUE]
        cmp     rax, KW_IF
        je      .if
        cmp     rax, KW_WHILE
        je      .while
        cmp     rax, KW_BREAK
        je      .break
        cmp     rax, KW_CONTINUE
        je      .continue
        cmp     rax, KW_RETURN
        je      .return
.other: cmp     qword [rbx+T_KIND], TK_PUNCT
        jne     .expr
        cmp     qword [rbx+T_VALUE], '{'
        jne     .expr
        call    parse_block
        jmp     .done

        ; NAME ":" type [ "=" expr ] ";"
.local_typed:
        call    .new_local
        call    parse_type
        mov     [r12+N_B], rax
        mov     edx, '='
        call    p_at_punct
        test    eax, eax
        jz      .end_r12
        call    p_next
        mov     ecx, 1
        call    parse_expression
        mov     [r12+N_C], rax
        jmp     .end_r12
        ; NAME ":=" expr ";"
.local_untyped:
        call    .new_local
        mov     ecx, 1
        call    parse_expression
        mov     [r12+N_C], rax
        jmp     .end_r12

.if:    call    parse_if
        jmp     .done
.while: call    p_next
        mov     ecx, N_WHILE
        mov     rdx, rbx
        call    new_node
        mov     r12, rax
        mov     ecx, 1
        call    parse_expression
        mov     [r12+N_A], rax
        call    parse_block
        mov     [r12+N_B], rax
        mov     rax, r12
        jmp     .done
.break: mov     ecx, N_BREAK
        jmp     .simple
.continue:
        mov     ecx, N_CONTINUE
.simple:
        mov     rdx, rbx
        call    new_node
        mov     r12, rax
        call    p_next
        jmp     .end_r12
.return:
        mov     ecx, N_RETURN
        mov     rdx, rbx
        call    new_node
        mov     r12, rax
        call    p_next
        mov     edx, ';'
        call    p_at_punct
        test    eax, eax
        jnz     .end_r12
        mov     ecx, 1
        call    parse_expression
        mov     [r12+N_A], rax
        jmp     .end_r12

        ; expr "=" expr ";"  or  expr ";"
.expr:  mov     ecx, 1
        call    parse_expression
        mov     [rbp-24], rax
        mov     edx, '='
        call    p_at_punct
        test    eax, eax
        jz      .expr_stmt
        call    p_next
        mov     rdx, rax
        mov     ecx, N_ASSIGN
        call    new_node
        mov     r12, rax
        mov     rcx, [rbp-24]
        mov     [r12+N_A], rcx
        mov     ecx, 1
        call    parse_expression
        mov     [r12+N_B], rax
        jmp     .end_r12
.expr_stmt:                                     ; rbx may be gone from the ring
        mov     ecx, NODE_SIZE
        call    arena_alloc
        mov     dword [rax+N_KIND], N_EXPR
        mov     rcx, [rbp-32]
        mov     [rax+N_POS], rcx
        mov     r12, rax
        mov     rcx, [rbp-24]
        mov     [r12+N_A], rcx

        ; The statement is r12; a ';' must follow.
.end_r12:
        mov     edx, ';'
        call    p_expect_punct
        mov     rax, r12
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

        ; .new_local: r12 = a new local for the name token rbx; uses the
        ; name and the ':' or ':='. A helper of parse_statement only.
.new_local:
        sub     rsp, 8                          ; keep the stack aligned
        mov     ecx, N_LOCAL
        mov     rdx, rbx
        call    new_node
        mov     r12, rax
        mov     rcx, [rbx+T_SYM]
        mov     [r12+N_A], rcx
        call    p_next
        call    p_next
        add     rsp, 8
        ret

; ----------------------------------------------------------------------
; parse_if: returns rax = an if statement.
; if_stmt = "if" expr block [ "else" ( block | if_stmt ) ] ;
; ----------------------------------------------------------------------
parse_if:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        call    p_next
        mov     rdx, rax
        mov     ecx, N_IF
        call    new_node
        mov     rbx, rax
        mov     ecx, 1
        call    parse_expression
        mov     [rbx+N_A], rax
        call    parse_block
        mov     [rbx+N_B], rax
        mov     edx, KW_ELSE
        call    p_at_keyword
        test    eax, eax
        jz      .done
        call    p_next
        mov     edx, KW_IF
        call    p_at_keyword
        test    eax, eax
        jz      .else_block
        call    parse_if
        jmp     .else_done
.else_block:
        call    parse_block
.else_done:
        mov     [rbx+N_C], rax
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; binary_level: returns eax = the binding power of the PUNCT value rcx
; as a binary operator (joy0.md section 3), or 0 if it is not one.
; ----------------------------------------------------------------------
binary_level:
        lea     rdx, [binary_levels]
.next:  movzx   eax, word [rdx]
        test    eax, eax
        jz      .none
        cmp     rax, rcx
        je      .found
        add     rdx, 4
        jmp     .next
.found: movzx   eax, word [rdx+2]
        ret
.none:  xor     eax, eax
        ret

; is_comparison: returns eax = 1 if the PUNCT value rcx is == != < <= > >=.
is_comparison:
        call    binary_level
        cmp     eax, 3
        sete    al
        movzx   eax, al
        ret

; ----------------------------------------------------------------------
; parse_expression: returns rax = an expression with binary operators of
; level ecx and higher (Pratt parsing). All of them group to the left.
; ----------------------------------------------------------------------
parse_expression:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 80
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     [rbp-32], r14
        mov     r13d, ecx                       ; the lowest level to take
        xor     r14d, r14d                      ; 1 if left is a comparison
        call    parse_unary
        mov     rbx, rax                        ; left
.loop:  xor     ecx, ecx
        call    p_peek
        mov     r12, rax                        ; the operator token
        cmp     qword [r12+T_KIND], TK_PUNCT
        jne     .done
        mov     rcx, [r12+T_VALUE]
        call    binary_level
        test    eax, eax
        jz      .done
        cmp     eax, r13d
        jb      .done
        mov     [rbp-40], rax                   ; its level
        test    r14d, r14d
        jz      .take
        mov     rcx, [r12+T_VALUE]
        call    is_comparison
        test    eax, eax
        jz      .take
        lea     rcx, [msg_chain]
        mov     rdx, r12
        call    p_fail_at
.take:  call    p_next
        mov     ecx, N_BINARY
        mov     rdx, r12
        call    new_node
        mov     rcx, [r12+T_VALUE]
        mov     [rax+N_OP], ecx
        mov     [rax+N_A], rbx
        mov     rbx, rax
        mov     rcx, [r12+T_VALUE]
        mov     [rbp-48], rcx                   ; the operator: r12 may be gone
        mov     rcx, [rbp-40]                   ; from the ring after the right side
        inc     ecx
        call    parse_expression
        mov     [rbx+N_B], rax
        mov     rcx, [rbp-48]
        call    is_comparison
        mov     r14d, eax
        jmp     .loop
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        mov     r14, [rbp-32]
        leave
        ret

; ----------------------------------------------------------------------
; parse_unary: returns rax = an expression with prefix operators
; (level 10), cast, and then postfix operators.
; ----------------------------------------------------------------------
parse_unary:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        xor     ecx, ecx
        call    p_peek
        mov     r12, rax
        cmp     qword [r12+T_KIND], TK_PUNCT
        jne     .not_prefix
        mov     rax, [r12+T_VALUE]
        cmp     rax, '-'
        je      .prefix
        cmp     rax, '~'
        je      .prefix
        cmp     rax, '!'
        je      .prefix
        cmp     rax, '*'
        jne     .postfix
.prefix:
        call    p_next
        mov     ecx, N_UNARY
        mov     rdx, r12
        call    new_node
        mov     rbx, rax
        mov     rcx, [r12+T_VALUE]
        mov     [rbx+N_OP], ecx
        call    parse_unary
        mov     [rbx+N_A], rax
        jmp     .done
.not_prefix:
        cmp     qword [r12+T_KIND], TK_KEYWORD
        jne     .postfix
        cmp     qword [r12+T_VALUE], KW_CAST
        jne     .postfix
        call    p_next
        mov     ecx, N_CAST
        mov     rdx, r12
        call    new_node
        mov     rbx, rax
        mov     edx, '('
        call    p_expect_punct
        call    parse_type
        mov     [rbx+N_A], rax
        mov     edx, ')'
        call    p_expect_punct
        call    parse_unary
        mov     [rbx+N_B], rax
        jmp     .done
.postfix:
        call    parse_primary
        mov     rcx, rax
        call    parse_postfix
        mov     rbx, rax
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; ----------------------------------------------------------------------
; parse_postfix: returns rax = the expression rcx with the postfix
; operators after it (level 11): call, index, field, dereference.
; ----------------------------------------------------------------------
parse_postfix:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     rbx, rcx                        ; the expression so far
.loop:  xor     ecx, ecx
        call    p_peek
        mov     r12, rax
        cmp     qword [r12+T_KIND], TK_PUNCT
        jne     .done
        mov     rax, [r12+T_VALUE]
        cmp     rax, '('
        je      .call
        cmp     rax, '['
        je      .index
        cmp     rax, '.'
        je      .field
        cmp     rax, '.*'
        je      .deref
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

.call:  call    p_next
        mov     ecx, NODE_SIZE                  ; the call has the callee's position
        call    arena_alloc
        mov     dword [rax+N_KIND], N_CALL
        mov     rcx, [rbx+N_POS]
        mov     [rax+N_POS], rcx
        mov     [rax+N_A], rbx
        mov     rbx, rax
        xor     r13d, r13d                      ; the last argument
        mov     edx, ')'
        call    p_at_punct
        test    eax, eax
        jnz     .args_done
.arg:   mov     ecx, 1
        call    parse_expression
        inc     qword [rbx+N_C]
        test    r13, r13
        jnz     .link
        mov     [rbx+N_B], rax
        jmp     .linked
.link:  mov     [r13+N_NEXT], rax
.linked:
        mov     r13, rax
        mov     edx, ','
        call    p_at_punct
        test    eax, eax
        jz      .args_done
        call    p_next
        jmp     .arg
.args_done:
        mov     edx, ')'
        call    p_expect_punct
        jmp     .loop

.index: call    p_next
        mov     ecx, N_INDEX
        mov     rdx, r12
        call    new_node
        mov     [rax+N_A], rbx
        mov     rbx, rax
        mov     ecx, 1
        call    parse_expression
        mov     [rbx+N_B], rax
        mov     edx, ']'
        call    p_expect_punct
        jmp     .loop

.field: call    p_next
        mov     ecx, TK_NAME
        lea     rdx, [msg_exp_field_name]
        call    p_expect_kind
        mov     r13, rax
        mov     ecx, N_FIELD
        mov     rdx, rax
        call    new_node
        mov     [rax+N_A], rbx
        mov     rcx, [r13+T_SYM]
        mov     [rax+N_B], rcx
        mov     rbx, rax
        jmp     .loop

.deref: call    p_next
        mov     ecx, N_DEREF
        mov     rdx, r12
        call    new_node
        mov     [rax+N_A], rbx
        mov     rbx, rax
        jmp     .loop

; ----------------------------------------------------------------------
; parse_primary: returns rax = a primary expression: NAME, INT, STRING,
; #char STRING, true, false, null, size_of(type) or ( expr ).
; ----------------------------------------------------------------------
parse_primary:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        xor     ecx, ecx
        call    p_peek
        mov     r12, rax                        ; the first token
        mov     rax, [r12+T_KIND]
        mov     rdx, [r12+T_VALUE]
        cmp     rax, TK_NAME
        je      .name
        cmp     rax, TK_INT
        je      .int
        cmp     rax, TK_STRING
        je      .string
        cmp     rax, TK_DIRECTIVE
        je      .directive
        cmp     rax, TK_KEYWORD
        je      .keyword
        cmp     rax, TK_PUNCT
        jne     .fail
        cmp     rdx, '('
        jne     .fail
        call    p_next                          ; ( expr )
        mov     ecx, 1
        call    parse_expression
        mov     rbx, rax
        mov     edx, ')'
        call    p_expect_punct
        jmp     .done

.name:  mov     ecx, N_NAME
        mov     rdx, [r12+T_SYM]
        jmp     .leaf
.int:   mov     ecx, N_INT
        jmp     .leaf
.leaf:  mov     [rbp-24], rdx                   ; A
        mov     rdx, r12
        call    new_node
        mov     rcx, [rbp-24]
        mov     [rax+N_A], rcx
        mov     rbx, rax
        call    p_next
        jmp     .done
.string:
        mov     ecx, N_STRING
        mov     rdx, r12
        call    new_node
        mov     rbx, rax
        mov     rcx, [r12+T_STR]
        mov     [rbx+N_A], rcx
        mov     rcx, [r12+T_STR_LEN]
        mov     [rbx+N_B], rcx
        call    p_next
        jmp     .done
.directive:
        cmp     rdx, DIR_CHAR
        jne     .fail
        call    p_next
        mov     ecx, TK_STRING
        lea     rdx, [msg_exp_char_string]
        call    p_expect_kind
        cmp     qword [rax+T_STR_LEN], 1
        je      .char_ok
        mov     rdx, rax
        lea     rcx, [msg_char_one]
        call    p_fail_at
.char_ok:
        mov     rcx, [rax+T_STR]
        movzx   ecx, byte [rcx]
        mov     [rbp-24], rcx
        mov     ecx, N_CHAR
        mov     rdx, r12
        call    new_node
        mov     rcx, [rbp-24]
        mov     [rax+N_A], rcx
        mov     rbx, rax
        jmp     .done
.keyword:
        cmp     rdx, KW_TRUE
        je      .true
        cmp     rdx, KW_FALSE
        je      .false
        cmp     rdx, KW_NULL
        je      .null
        cmp     rdx, KW_SIZE_OF
        jne     .fail
        call    p_next                          ; size_of ( type )
        mov     ecx, N_SIZEOF
        mov     rdx, r12
        call    new_node
        mov     rbx, rax
        mov     edx, '('
        call    p_expect_punct
        call    parse_type
        mov     [rbx+N_A], rax
        mov     edx, ')'
        call    p_expect_punct
        jmp     .done
.true:  mov     ecx, N_BOOL
        mov     edx, 1
        jmp     .leaf
.false: mov     ecx, N_BOOL
        xor     edx, edx
        jmp     .leaf
.null:  mov     ecx, N_NULL
        jmp     .leaf
.done:  mov     rax, rbx
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret
.fail:  mov     rdx, r12
        lea     rcx, [msg_exp_expression]
        call    p_fail_found
