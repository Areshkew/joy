; ======================================================================
; lexer.asm: splits a source file into tokens (joy0.md sections 1, 2).
; Part of joy0, the Joy-0 seed compiler.
; ======================================================================
;
; Use: call lex_start for a file, then call lex_next again and again.
; Each call reads one token into the tok_ variables and returns its
; kind in rax. The last token is TK_EOF. On a lexical error the lexer
; prints the error and stops the program with exit code 1.
;
; The bytes of a file must be followed by one 0 byte (read_file does
; this). So the lexer may read one byte past the end without a check;
; 0 is never part of a token.
;
; The error texts and positions are the same as in joy0i.py, the Python
; interpreter, so the two can be compared token by token.

; Token kinds. kind_names, in joy0.asm, has their names in this order.
TK_EOF       = 0
TK_NAME      = 1
TK_KEYWORD   = 2
TK_INT       = 3
TK_STRING    = 4
TK_DIRECTIVE = 5
TK_PUNCT     = 6

; Bits of char_class, the table with one byte for each byte value.
CH_NAME  = 1                    ; a letter or _ (may start a NAME)
CH_DIGIT = 2                    ; 0 to 9
CH_HEX   = 4                    ; 0 to 9, a to f, A to F
CH_OK    = 8                    ; allowed in a source file (section 1)
CH_PUNCT = 16                   ; a one-character PUNCT

; ----------------------------------------------------------------------
; lex_start: gets ready to read a file. rcx = the file name (for error
; messages), rdx = its bytes, r8 = the number of bytes.
; ----------------------------------------------------------------------
lex_start:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     [cur_path], rcx
        mov     [lex_pos], rdx
        mov     [line_start], rdx
        add     rdx, r8
        mov     [lex_end], rdx
        mov     qword [lex_line], 1
        ; Decoded strings go in a pool. They are never longer than the file.
        lea     rcx, [r8+1]
        call    mem_alloc
        mov     [str_pool], rax
        leave
        ret

; ----------------------------------------------------------------------
; hex_value: al = the value 0 to 15 of the hex digit al. Changes only al.
; ----------------------------------------------------------------------
hex_value:
        cmp     al, '9'
        jbe     .digit
        or      al, 20h                         ; A-F to a-f
        sub     al, 'a' - 10
        ret
.digit: sub     al, '0'
        ret

; ----------------------------------------------------------------------
; lex_error_begin: starts a compile error at the byte rcx, which is on
; the current line.
; ----------------------------------------------------------------------
lex_error_begin:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rdx, rcx
        sub     rdx, [line_start]
        inc     rdx                             ; columns start at 1
        mov     rcx, [lex_line]
        call    fail_begin
        leave
        ret

; ----------------------------------------------------------------------
; lex_fail: stops with the error text rcx at the byte rdx, which is on
; the current line.
; ----------------------------------------------------------------------
lex_fail:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     rcx, rdx
        call    lex_error_begin
        mov     rcx, [rbp-8]
        call    out_cstr
        mov     ecx, 1
        call    err_end

; ----------------------------------------------------------------------
; lex_next: reads the next token. Returns rax = its kind.
; Sets tok_kind, tok_start, tok_len, tok_line, tok_col, and also
; tok_sym for NAME, KEYWORD and DIRECTIVE; tok_value for INT (the
; number), KEYWORD (KW_), DIRECTIVE (DIR_) and PUNCT (its bytes, so
; '->' compares equal to the fasm number '->'); and
; tok_str and tok_str_len (the decoded bytes) for STRING.
;
; Registers while it runs: rsi = the next byte, rdi = the end of the
; file, rbx = the first byte of the token.
; ----------------------------------------------------------------------
lex_next:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], rsi
        mov     [rbp-24], rdi
        mov     [rbp-32], r12
        mov     rsi, [lex_pos]
        mov     rdi, [lex_end]

        ; Skip spaces, tabs, line ends and // comments.
        ; A carriage return counts as a space (section 1).
.skip:  cmp     rsi, rdi
        jae     .eof
        movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_OK
        jz      .bad_byte
        cmp     al, 10
        je      .line_end
        cmp     al, ' '
        je      .space
        cmp     al, 9
        je      .space
        cmp     al, 13
        je      .space
        cmp     al, '/'
        jne     .token
        cmp     byte [rsi+1], '/'
        jne     .token
.comment:                                       ; up to the line end
        inc     rsi
        cmp     rsi, rdi
        jae     .eof
        movzx   eax, byte [rsi]
        cmp     al, 10
        je      .skip
        test    byte [char_class+rax], CH_OK
        jz      .bad_byte
        jmp     .comment
.line_end:
        inc     rsi
        inc     qword [lex_line]
        mov     [line_start], rsi
        jmp     .skip
.space: inc     rsi
        jmp     .skip

.eof:   mov     rbx, rsi                        ; EOF is just after the last byte
        mov     qword [tok_kind], TK_EOF
        jmp     .done

        ; A token starts at rsi. Its first byte decides its kind.
.token: mov     rbx, rsi
        movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_NAME
        jnz     .name
        test    byte [char_class+rax], CH_DIGIT
        jnz     .number
        cmp     al, '"'
        je      .string
        cmp     al, '#'
        je      .directive
        jmp     .punct

        ; NAME or KEYWORD: letters, digits and _.
.name:  inc     rsi
        movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_NAME or CH_DIGIT
        jnz     .name
        mov     rcx, rbx
        mov     rdx, rsi
        sub     rdx, rbx
        call    sym_intern
        mov     [tok_sym], rax
        mov     qword [tok_kind], TK_NAME
        mov     rdx, [rax+SYM_KIND]
        cmp     rdx, KW_FIRST
        jb      .done
        mov     [tok_value], rdx                ; KEYWORD: the KW_ value
        mov     qword [tok_kind], TK_KEYWORD
        jmp     .done

        ; INT: decimal digits, or 0x and hex digits. r8 = the value,
        ; r9 = 1 once the value no longer fits in 64 bits. That error is
        ; reported last, after the others (as joy0i.py does).
.number:
        xor     r8d, r8d
        xor     r9d, r9d
        cmp     byte [rbx], '0'
        jne     .decimal
        cmp     byte [rbx+1], 'x'
        jne     .decimal
        add     rsi, 2
.hex:   movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_HEX
        jz      .hex_end
        call    hex_value
        mov     rdx, r8
        shr     rdx, 60                         ; any of the top 4 bits set?
        jz      .hex_fits
        mov     r9d, 1
.hex_fits:
        shl     r8, 4
        or      r8, rax
        inc     rsi
        jmp     .hex
.hex_end:
        lea     rax, [rbx+2]
        cmp     rsi, rax
        jne     .number_end
        lea     rcx, [msg_0x]
        mov     rdx, rbx
        call    lex_fail
.decimal:
        movzx   ecx, byte [rsi]
        test    byte [char_class+rcx], CH_DIGIT
        jz      .decimal_end
        sub     ecx, '0'
        mov     rax, r8
        mov     edx, 10
        mul     rdx                             ; rdx:rax = r8 * 10
        jnc     .mul_fits
        mov     r9d, 1
.mul_fits:
        add     rax, rcx
        jnc     .add_fits
        mov     r9d, 1
.add_fits:
        mov     r8, rax
        inc     rsi
        jmp     .decimal
.decimal_end:
        mov     rax, rsi
        sub     rax, rbx
        cmp     rax, 1
        jbe     .number_end
        cmp     byte [rbx], '0'
        jne     .number_end
        lea     rcx, [msg_leading_0]
        mov     rdx, rbx
        call    lex_fail
.number_end:
        movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_NAME or CH_DIGIT
        jz      .number_alone
        lea     rcx, [msg_number_follow]
        mov     rdx, rbx
        call    lex_fail
.number_alone:
        test    r9d, r9d
        jz      .number_ok
        lea     rcx, [msg_too_big]
        mov     rdx, rbx
        call    lex_fail
.number_ok:
        mov     [tok_value], r8
        mov     qword [tok_kind], TK_INT
        jmp     .done

        ; STRING: up to the next '"' on the same line. The decoded bytes
        ; are written at r12, in the string pool.
.string:
        mov     r12, [str_pool]
        mov     [tok_str], r12
        inc     rsi
.str_byte:
        cmp     rsi, rdi
        jae     .not_closed
        movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_OK
        jz      .bad_byte
        cmp     al, 10
        je      .not_closed
        cmp     al, 13
        je      .not_closed
        cmp     al, '"'
        je      .str_end
        cmp     al, '\'
        je      .escape
.str_put:
        mov     [r12], al
        inc     r12
        inc     rsi
        jmp     .str_byte
.not_closed:
        lea     rcx, [msg_not_closed]
        mov     rdx, rbx
        call    lex_fail

        ; An escape: rsi is at the backslash.
.escape:
        movzx   eax, byte [rsi+1]
        mov     dl, 10
        cmp     al, 'n'
        je      .esc_put
        mov     dl, 9
        cmp     al, 't'
        je      .esc_put
        mov     dl, 13
        cmp     al, 'r'
        je      .esc_put
        mov     dl, 0
        cmp     al, '0'
        je      .esc_put
        mov     dl, al
        cmp     al, '\'
        je      .esc_put
        cmp     al, '"'
        je      .esc_put
        cmp     al, 'x'
        je      .esc_hex
        lea     rcx, [msg_bad_escape]
        mov     rdx, rsi
        call    lex_fail
.esc_put:
        mov     [r12], dl
        inc     r12
        add     rsi, 2
        jmp     .str_byte
.esc_hex:                                       ; \xHH: exactly two hex digits
        movzx   eax, byte [rsi+2]
        test    byte [char_class+rax], CH_HEX
        jz      .bad_hex_escape
        movzx   eax, byte [rsi+3]               ; read only if the first is hex
        test    byte [char_class+rax], CH_HEX
        jz      .bad_hex_escape
        mov     al, [rsi+2]
        call    hex_value
        mov     dl, al
        shl     dl, 4
        mov     al, [rsi+3]
        call    hex_value
        or      dl, al
        mov     [r12], dl
        inc     r12
        add     rsi, 4
        jmp     .str_byte
.bad_hex_escape:
        lea     rcx, [msg_bad_x_escape]
        mov     rdx, rsi
        call    lex_fail

.str_end:
        inc     rsi                             ; step over the closing '"'
        mov     rax, r12
        sub     rax, [tok_str]
        mov     [tok_str_len], rax
        mov     [str_pool], r12
        mov     qword [tok_kind], TK_STRING
        jmp     .done

        ; DIRECTIVE: '#' and a word that sym_init marked with a DIR_ kind.
.directive:
        inc     rsi
        movzx   eax, byte [rsi]
        test    byte [char_class+rax], CH_NAME or CH_DIGIT
        jnz     .directive
        lea     rcx, [rbx+1]
        mov     rdx, rsi
        sub     rdx, rcx
        call    sym_intern
        mov     [tok_sym], rax
        mov     rax, [rax+SYM_KIND]
        dec     rax                             ; DIR_ values are 1 to 3
        cmp     rax, DIR_CHAR - 1
        jbe     .directive_ok
        lea     rcx, [msg_bad_directive]
        mov     rdx, rbx
        call    lex_fail
.directive_ok:
        inc     rax
        mov     [tok_value], rax                ; DIRECTIVE: the DIR_ value
        mov     qword [tok_kind], TK_DIRECTIVE
        jmp     .done

        ; PUNCT: a two-character one first, then a one-character one.
.punct: mov     ax, [rbx]
        lea     rcx, [punct2]
.p2:    mov     dx, [rcx]
        test    dx, dx
        jz      .p1
        cmp     ax, dx
        je      .punct_two
        add     rcx, 2
        jmp     .p2
.punct_two:
        movzx   eax, ax
        mov     [tok_value], rax                ; PUNCT: its bytes, as in '->'
        add     rsi, 2
        mov     qword [tok_kind], TK_PUNCT
        jmp     .done
.p1:    movzx   eax, al
        test    byte [char_class+rax], CH_PUNCT
        jz      .unexpected
        mov     [tok_value], rax
        inc     rsi
        mov     qword [tok_kind], TK_PUNCT
        jmp     .done
.unexpected:                                    ; "unexpected character 'c'"
        mov     rcx, rbx
        call    lex_error_begin
        lea     rcx, [msg_unexpected]
        call    out_cstr
        mov     cl, [rbx]
        call    out_byte
        mov     cl, "'"
        call    out_byte
        mov     ecx, 1
        call    err_end

        ; "byte N is not allowed in Joy-0 source", at rsi.
.bad_byte:
        mov     rcx, rsi
        call    lex_error_begin
        lea     rcx, [msg_byte]
        call    out_cstr
        movzx   ecx, byte [rsi]
        call    out_dec
        lea     rcx, [msg_not_allowed]
        call    out_cstr
        mov     ecx, 1
        call    err_end

        ; The token is the bytes rbx up to rsi.
.done:  mov     [tok_start], rbx
        mov     rax, rsi
        sub     rax, rbx
        mov     [tok_len], rax
        mov     rax, [lex_line]
        mov     [tok_line], rax
        mov     rax, rbx
        sub     rax, [line_start]
        inc     rax
        mov     [tok_col], rax
        mov     [lex_pos], rsi
        mov     rax, [tok_kind]
        mov     rbx, [rbp-8]
        mov     rsi, [rbp-16]
        mov     rdi, [rbp-24]
        mov     r12, [rbp-32]
        leave
        ret
