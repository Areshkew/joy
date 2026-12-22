; ======================================================================
; codegen.asm: writes the program as fasm source text.
; Part of joy0, the Joy-0 seed compiler.
; ======================================================================
;
; The code is simple, not fast: every expression leaves its value in
; rax. A value that must wait while another one is computed goes in a
; temporary slot of the frame, not on the stack, so rsp does not move
; inside a procedure and every call sees an aligned stack.
;
; Values in rax are kept in their full 64-bit form: s32 sign-extended,
; u32, u8 and bool zero-extended. After an operation that can leave the
; low part of another width, "normalize" restores this form.
;
; Frame of a procedure, from rbp down:
;   [rbp+16+8*i]        parameter i (the caller's home space and stack
;                       arguments; the first four are stored there at entry)
;   [rbp-N_D]           a local (the checker gives N_D)
;   [rbp-L-8*(k+1)]     temporary slot k; L = size of all locals
;   [rsp] and up        arguments for the procedures this one calls
;
; The frame size is known only at the end of the procedure, so the code
; that makes the frame comes last, and the entry jumps to it:
;   P_name: push rbp / mov rbp, rsp / jmp .Ln     (.Ln makes the frame)
;
; Names in the output: P_<name> procedure, G_<name> global, S<n> string,
; F_<name> the import slot of a foreign procedure, .L<n> a jump target.

; line 'text': writes a tab, the text and a line end.
; part 'text': writes only the text.
; The text sits in the code, after a jump. Its labels start with '..',
; so they do not change the base of the '.' labels around them.
macro line text {
        local ..data, ..after
        lea     rcx, [..data]
        call    out_cstr
        jmp     ..after
..data  db 9, text, 10, 0
..after:
}
macro part text {
        local ..data, ..after
        lea     rcx, [..data]
        call    out_cstr
        jmp     ..after
..data  db text, 0
..after:
}

; ----------------------------------------------------------------------
; Small writers.
; ----------------------------------------------------------------------

; e_nl: writes a line end.
e_nl:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     cl, 10
        call    out_byte
        leave
        ret

; e_hex: writes the number rcx as fasm hex: 0...h.
e_hex:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     cl, '0'
        call    out_byte
        mov     ecx, 60                         ; skip leading zero digits
.skip:  test    ecx, ecx
        jz      .digits
        mov     rax, [rbp-8]
        shr     rax, cl
        test    rax, rax
        jnz     .digits
        sub     ecx, 4
        jmp     .skip
.digits:
        mov     [rbp-16], rcx
        mov     rax, [rbp-8]
        shr     rax, cl
        and     eax, 15
        mov     cl, [hex_digits+rax]
        call    out_byte
        mov     rcx, [rbp-16]
        sub     ecx, 4
        jns     .digits
        mov     cl, 'h'
        call    out_byte
        leave
        ret

; e_label_ref: writes ".L<n>" for the label number rcx.
e_label_ref:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        part    '.L'
        mov     rcx, [rbp-8]
        call    out_dec
        leave
        ret

; e_label: writes the line ".L<n>:" for the label number rcx.
e_label:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        call    e_label_ref
        mov     cl, ':'
        call    out_byte
        call    e_nl
        leave
        ret

; e_jump: writes "<tab><rcx text> .L<rdx>", such as "jmp .L5".
e_jump:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rdx
        mov     [rbp-16], rcx
        mov     cl, 9
        call    out_byte
        mov     rcx, [rbp-16]
        call    out_cstr
        mov     rcx, [rbp-8]
        call    e_label_ref
        call    e_nl
        leave
        ret

; new_label: returns rax = a new label number.
new_label:
        inc     qword [label_count]
        mov     rax, [label_count]
        ret

; e_bytes: writes the rdx bytes at rcx as "b1, b2, ..., 0" for db.
e_bytes:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        lea     r12, [rcx+rdx]
.next:  cmp     rbx, r12
        jae     .end
        movzx   ecx, byte [rbx]
        call    out_dec
        part    ', '
        inc     rbx
        jmp     .next
.end:   mov     cl, '0'
        call    out_byte
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; e_rbp: writes "[rbp-<rcx>]".
e_rbp:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        part    '[rbp-'
        mov     rcx, [rbp-8]
        call    out_dec
        mov     cl, ']'
        call    out_byte
        leave
        ret

; ----------------------------------------------------------------------
; Temporary slots.
; ----------------------------------------------------------------------

; temp_push: returns rax = the rbp offset of a new temporary slot.
temp_push:
        mov     rax, [temp_depth]
        inc     rax
        mov     [temp_depth], rax
        cmp     rax, [temp_max]
        jbe     .ok
        mov     [temp_max], rax
.ok:    shl     rax, 3
        add     rax, [frame_locals]
        ret

; temp_pop: frees the last temporary slot.
temp_pop:
        dec     qword [temp_depth]
        ret

; e_save_temp: writes "mov [rbp-T], rax" for a new slot. Returns rax = T.
e_save_temp:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        call    temp_push
        mov     [rbp-8], rax
        part    <9, 'mov '>
        mov     rcx, [rbp-8]
        call    e_rbp
        part    <', rax', 10>
        mov     rax, [rbp-8]
        leave
        ret

; e_load_temp: writes "mov <reg rcx>, [rbp-T]" for the last slot and frees it.
e_load_temp:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        part    <9, 'mov '>
        mov     rcx, [rbp-8]
        call    out_cstr
        part    ', '
        mov     rcx, [temp_depth]
        shl     rcx, 3
        add     rcx, [frame_locals]
        call    e_rbp
        call    e_nl
        call    temp_pop
        leave
        ret

; ----------------------------------------------------------------------
; Loads, stores and normal form.
; ----------------------------------------------------------------------

; e_normalize: writes the code that puts rax back in the normal form of
; the type rcx (see the top of this file).
e_normalize:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rax, [rcx+TY_KIND]
        cmp     rax, T_PTR
        je      .done
        mov     rax, [rcx+TY_SIZE]
        cmp     rax, 1
        je      .byte
        cmp     rax, 8
        je      .done
        cmp     qword [rcx+TY_X], 0
        je      .u32
        line    'movsxd rax, eax'
        jmp     .done
.u32:   line    'mov eax, eax'
        jmp     .done
.byte:  line    'movzx eax, al'
.done:  leave
        ret

; e_load: writes the code that loads the value of type rcx from the
; address in rax into rax.
e_load:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rax, [rcx+TY_SIZE]
        cmp     rax, 1
        je      .byte
        cmp     rax, 8
        je      .qword
        cmp     qword [rcx+TY_X], 0
        je      .u32
        line    'movsxd rax, dword [rax]'
        jmp     .done
.u32:   line    'mov eax, [rax]'
        jmp     .done
.byte:  line    'movzx eax, byte [rax]'
        jmp     .done
.qword: line    'mov rax, [rax]'
.done:  leave
        ret

; e_store: writes the code that stores rax, of type rcx, at the address
; in rcx.
e_store:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rax, [rcx+TY_SIZE]
        cmp     rax, 1
        je      .byte
        cmp     rax, 4
        je      .dword
        line    'mov [rcx], rax'
        jmp     .done
.dword: line    'mov [rcx], eax'
        jmp     .done
.byte:  line    'mov [rcx], al'
.done:  leave
        ret

; ----------------------------------------------------------------------
; gen_addr: writes the code that puts the address of the place rcx (a
; name, field, element or dereference) in rax.
; ----------------------------------------------------------------------
gen_addr:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, rcx
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_FIELD
        je      .field
        cmp     eax, N_INDEX
        je      .index
        cmp     eax, N_DEREF
        je      .deref
        mov     rbx, [rbx+N_B]                  ; a name: its declaration
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_LOCAL
        je      .local
        cmp     eax, N_PARAM
        je      .param
        part    <9, 'lea rax, [G_'>             ; a global
        mov     rcx, [rbx+N_A]
        call    out_sym
        part    <']', 10>
        jmp     .done
.local: part    <9, 'lea rax, '>
        mov     rcx, [rbx+N_D]
        call    e_rbp
        call    e_nl
        jmp     .done
.param: part    <9, 'lea rax, [rbp+'>
        mov     rcx, [rbx+N_C]
        lea     rcx, [rcx*8+16]
        call    out_dec
        part    <']', 10>
        jmp     .done
.field: mov     rcx, [rbx+N_A]
        cmp     qword [rbx+N_D], 0
        je      .field_struct
        call    gen_expr                        ; via a pointer: its value
        jmp     .field_offset
.field_struct:
        call    gen_addr
.field_offset:
        cmp     qword [rbx+N_C], 0
        je      .done
        part    <9, 'add rax, '>
        mov     rcx, [rbx+N_C]
        call    out_dec
        call    e_nl
        jmp     .done
.index: mov     rcx, [rbx+N_A]
        cmp     qword [rbx+N_D], 0
        je      .index_pointer
        call    gen_addr                        ; a fixed array
        jmp     .index_base
.index_pointer:
        call    gen_expr
.index_base:
        call    e_save_temp
        mov     rcx, [rbx+N_B]
        call    gen_expr
        part    <9, 'imul rax, rax, '>
        mov     rcx, [rbx+N_C]
        call    out_dec
        call    e_nl
        lea     rcx, [reg_rcx]
        call    e_load_temp
        line    'add rax, rcx'
        jmp     .done
.deref: mov     rcx, [rbx+N_A]
        call    gen_expr
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; gen_expr: writes the code that puts the value of the expression rcx
; in rax.
; ----------------------------------------------------------------------
gen_expr:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_CONST
        je      .const
        cmp     eax, N_STRING
        je      .string
        cmp     eax, N_BOOL
        je      .bool
        cmp     eax, N_NULL
        je      .null
        cmp     eax, N_UNARY
        je      .unary
        cmp     eax, N_BINARY
        je      .binary
        cmp     eax, N_CALL
        je      .call
        cmp     eax, N_CAST
        je      .cast
        call    gen_addr                        ; name, field, element, dereference
        mov     rcx, [rbx+N_TY]
        call    e_load
        jmp     .done

.const: part    <9, 'mov rax, '>
        mov     rcx, [rbx+N_A]
        call    e_hex
        call    e_nl
        jmp     .done
.string:
        part    <9, 'lea rax, [S'>
        mov     rcx, [rbx+N_C]
        call    out_dec
        part    <']', 10>
        jmp     .done
.bool:  cmp     qword [rbx+N_A], 0
        je      .null
        line    'mov eax, 1'
        jmp     .done
.null:  line    'xor eax, eax'
        jmp     .done

.unary: mov     eax, [rbx+N_OP]
        cmp     eax, '*'
        jne     .unary_value
        mov     rcx, [rbx+N_A]
        call    gen_addr
        jmp     .done
.unary_value:
        mov     rcx, [rbx+N_A]
        call    gen_expr
        mov     eax, [rbx+N_OP]
        cmp     eax, '!'
        je      .not
        cmp     eax, '~'
        je      .complement
        line    'neg rax'
        jmp     .normal
.complement:
        line    'not rax'
        jmp     .normal
.not:   line    'xor eax, 1'
        jmp     .done

.call:  mov     rcx, rbx
        call    gen_call
        jmp     .done

.cast:  mov     rcx, [rbx+N_B]
        call    gen_expr
        mov     rcx, [rbx+N_TY]
        cmp     qword [rcx+TY_KIND], T_INT
        jne     .done
        jmp     .normal_rcx

.binary:
        mov     eax, [rbx+N_OP]
        cmp     eax, '&&'
        je      .logic
        cmp     eax, '||'
        je      .logic
        mov     rcx, [rbx+N_A]                  ; left, then right in rcx
        call    gen_expr
        call    e_save_temp
        mov     rcx, [rbx+N_B]
        call    gen_expr
        line    'mov rcx, rax'
        lea     rcx, [reg_rax]
        call    e_load_temp
        mov     r12, [rbx+N_A]                  ; r12 = the operand type
        mov     r12, [r12+N_TY]
        mov     eax, [rbx+N_OP]
        cmp     eax, '+'
        je      .add
        cmp     eax, '-'
        je      .sub
        cmp     eax, '*'
        je      .mul
        cmp     eax, '&'
        je      .and
        cmp     eax, '|'
        je      .or
        cmp     eax, '^'
        je      .xor
        cmp     eax, '<<'
        je      .shl
        cmp     eax, '>>'
        je      .shr
        cmp     eax, '/'
        je      .div
        cmp     eax, '%'
        je      .div
        jmp     .compare
.add:   line    'add rax, rcx'
        jmp     .normal
.sub:   line    'sub rax, rcx'
        jmp     .normal
.mul:   line    'imul rax, rcx'
        jmp     .normal
.and:   line    'and rax, rcx'
        jmp     .done
.or:    line    'or rax, rcx'
        jmp     .done
.xor:   line    'xor rax, rcx'
        jmp     .done
.shl:   line    'shl rax, cl'
        jmp     .normal
.shr:   cmp     qword [r12+TY_X], 0
        je      .shr_logical
        line    'sar rax, cl'
        jmp     .done
.shr_logical:
        line    'shr rax, cl'
        jmp     .done
.div:   cmp     qword [r12+TY_X], 0
        je      .div_unsigned
        ; Signed. x / -1 is -x, x % -1 is 0, so the minimum value / -1
        ; wraps instead of faulting (section 5).
        call    new_label
        mov     [rbp-24], rax                   ; the normal case
        call    new_label
        mov     [rbp-32], rax                   ; the end
        line    'cmp rcx, -1'
        lea     rcx, [ins_jne]
        mov     rdx, [rbp-24]
        call    e_jump
        cmp     dword [rbx+N_OP], '%'
        je      .rem_minus_one
        line    'neg rax'
        jmp     .minus_one_done
.rem_minus_one:
        line    'xor eax, eax'
.minus_one_done:
        lea     rcx, [ins_jmp]
        mov     rdx, [rbp-32]
        call    e_jump
        mov     rcx, [rbp-24]
        call    e_label
        line    'cqo'
        line    'idiv rcx'
        cmp     dword [rbx+N_OP], '%'
        jne     .div_signed_end
        line    'mov rax, rdx'
.div_signed_end:
        mov     rcx, [rbp-32]
        call    e_label
        jmp     .normal
.div_unsigned:
        line    'xor edx, edx'
        line    'div rcx'
        cmp     dword [rbx+N_OP], '%'
        jne     .normal
        line    'mov rax, rdx'
        jmp     .normal

.compare:                                       ; signed only on s64 and s32
        line    'cmp rax, rcx'
        mov     ecx, [rbx+N_OP]
        lea     rdx, [compare_signed]
        cmp     qword [r12+TY_KIND], T_INT
        jne     .unsigned
        cmp     qword [r12+TY_X], 0
        jne     .find
.unsigned:
        lea     rdx, [compare_unsigned]
.find:  cmp     [rdx], cx                       ; table: operator, then text
        je      .found
        add     rdx, 8
        jmp     .find
.found: mov     [rbp-24], rdx
        part    <9, 'set'>
        mov     rcx, [rbp-24]
        add     rcx, 2
        call    out_cstr
        part    <' al', 10>
        line    'movzx eax, al'
        jmp     .done

.logic: call    new_label                       ; && and ||: the right side
        mov     r12, rax                        ; runs only when needed
        mov     rcx, [rbx+N_A]
        call    gen_expr
        line    'test eax, eax'
        lea     rcx, [ins_jz]
        cmp     dword [rbx+N_OP], '&&'
        je      .logic_jump
        lea     rcx, [ins_jnz]
.logic_jump:
        mov     rdx, r12
        call    e_jump
        mov     rcx, [rbx+N_B]
        call    gen_expr
        mov     rcx, r12
        call    e_label
        jmp     .done

.normal:
        mov     rcx, [rbx+N_TY]
.normal_rcx:
        call    e_normalize
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; ----------------------------------------------------------------------
; gen_call: writes the call rcx (Windows x64 convention). Each argument
; is computed, left to right, into a temporary slot; then they are moved
; to rcx, rdx, r8, r9 and [rsp+32], [rsp+40], ...
; ----------------------------------------------------------------------
gen_call:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     rbx, rcx
        mov     rax, [rbx+N_C]                  ; the number of arguments
        cmp     rax, [call_args_max]
        jbe     .count_ok
        mov     [call_args_max], rax
.count_ok:
        mov     rax, [temp_depth]
        mov     [rbp-32], rax                   ; the slot before the first
        mov     r12, [rbx+N_B]
.arg:   test    r12, r12
        jz      .move
        mov     rcx, r12
        call    gen_expr
        call    e_save_temp
        mov     r12, [r12+N_NEXT]
        jmp     .arg
.move:  xor     r12d, r12d                      ; argument index
.next:  cmp     r12, [rbx+N_C]
        jae     .call
        mov     r13, [rbp-32]                   ; its slot
        lea     r13, [r13+r12+1]
        shl     r13, 3
        add     r13, [frame_locals]
        cmp     r12, 4
        jb      .register
        part    <9, 'mov rax, '>
        mov     rcx, r13
        call    e_rbp
        part    <10, 9, 'mov [rsp+'>
        lea     rcx, [r12*8]
        call    out_dec
        part    <'], rax', 10>
        jmp     .moved
.register:
        part    <9, 'mov '>
        mov     rcx, [arg_registers+r12*8]
        call    out_cstr
        part    ', '
        mov     rcx, r13
        call    e_rbp
        call    e_nl
.moved: inc     r12
        jmp     .next
.call:  mov     rax, [rbp-32]
        mov     [temp_depth], rax               ; free the slots
        mov     r12, [rbx+N_D]                  ; the procedure
        cmp     qword [r12+N_D], 0
        je      .foreign
        part    <9, 'call P_'>
        mov     rcx, [r12+N_A]
        call    out_sym
        call    e_nl
        jmp     .result
.foreign:
        part    <9, 'call [F_'>
        mov     rcx, [r12+N_A]
        call    out_sym
        part    <']', 10>
.result:
        mov     rcx, [r12+N_TY]                 ; the upper bits of a narrow
        test    rcx, rcx                        ; result are undefined
        jz      .done
        call    e_normalize
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; ----------------------------------------------------------------------
; gen_stmt: writes the code of the statement rcx.
; ----------------------------------------------------------------------
gen_stmt:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_LOCAL
        je      .local
        cmp     eax, N_ASSIGN
        je      .assign
        cmp     eax, N_EXPR
        je      .expr
        cmp     eax, N_IF
        je      .if
        cmp     eax, N_WHILE
        je      .while
        cmp     eax, N_BREAK
        je      .break
        cmp     eax, N_CONTINUE
        je      .continue
        cmp     eax, N_RETURN
        je      .return
        call    gen_block                       ; N_BLOCK
        jmp     .done

.local: mov     rcx, [rbx+N_C]                  ; set again each time it runs
        test    rcx, rcx
        jz      .zero
        call    gen_expr
        part    <9, 'lea rcx, '>
        mov     rcx, [rbx+N_D]
        call    e_rbp
        call    e_nl
        mov     rcx, [rbx+N_TY]
        call    e_store
        jmp     .done
.zero:  ; rdi is a register that Windows expects a procedure to keep.
        ; Joy-0 code is only called by Joy-0 code and the start code, which
        ; keep nothing in rdi, so this is safe here. joyc must not copy it:
        ; Joy-1 has procedure pointers, so Windows may call Joy code.
        part    <9, 'lea rdi, '>
        mov     rcx, [rbx+N_D]
        call    e_rbp
        call    e_nl
        line    'xor eax, eax'
        part    <9, 'mov ecx, '>
        mov     rcx, [rbx+N_TY]
        mov     rcx, [rcx+TY_SIZE]
        call    out_dec
        call    e_nl
        line    'rep stosb'
        jmp     .done

.assign:                                        ; the address first, then the value
        mov     rcx, [rbx+N_A]
        call    gen_addr
        call    e_save_temp
        mov     rcx, [rbx+N_B]
        call    gen_expr
        lea     rcx, [reg_rcx]
        call    e_load_temp
        mov     rcx, [rbx+N_A]
        mov     rcx, [rcx+N_TY]
        call    e_store
        jmp     .done

.expr:  mov     rcx, [rbx+N_A]
        call    gen_call
        jmp     .done

.if:    call    new_label
        mov     r12, rax                        ; the else part
        mov     rcx, [rbx+N_A]
        call    gen_expr
        line    'test eax, eax'
        lea     rcx, [ins_jz]
        mov     rdx, r12
        call    e_jump
        mov     rcx, [rbx+N_B]
        call    gen_block
        cmp     qword [rbx+N_C], 0
        je      .if_end
        call    new_label
        mov     [rbp-24], rax                   ; the end
        lea     rcx, [ins_jmp]
        mov     rdx, rax
        call    e_jump
        mov     rcx, r12
        call    e_label
        mov     rcx, [rbx+N_C]
        call    gen_stmt
        mov     r12, [rbp-24]
.if_end:
        mov     rcx, r12
        call    e_label
        jmp     .done

.while: mov     rax, [loop_top]                 ; keep the outer loop's labels
        mov     [rbp-24], rax
        mov     rax, [loop_end]
        mov     [rbp-32], rax
        call    new_label
        mov     [loop_top], rax
        call    new_label
        mov     [loop_end], rax
        mov     rcx, [loop_top]
        call    e_label
        mov     rcx, [rbx+N_A]
        call    gen_expr
        line    'test eax, eax'
        lea     rcx, [ins_jz]
        mov     rdx, [loop_end]
        call    e_jump
        mov     rcx, [rbx+N_B]
        call    gen_block
        lea     rcx, [ins_jmp]
        mov     rdx, [loop_top]
        call    e_jump
        mov     rcx, [loop_end]
        call    e_label
        mov     rax, [rbp-24]
        mov     [loop_top], rax
        mov     rax, [rbp-32]
        mov     [loop_end], rax
        jmp     .done

.break: mov     rdx, [loop_end]
        jmp     .jump
.continue:
        mov     rdx, [loop_top]
        jmp     .jump
.return:
        mov     rcx, [rbx+N_A]
        test    rcx, rcx
        jz      .return_jump
        call    gen_expr
.return_jump:
        mov     rdx, [return_label]
.jump:  lea     rcx, [ins_jmp]
        call    e_jump
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; gen_block: writes the code of the statements of the block rcx.
gen_block:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, [rcx+N_A]
.next:  test    rbx, rbx
        jz      .done
        mov     rcx, rbx
        call    gen_stmt
        mov     rbx, [rbx+N_NEXT]
        jmp     .next
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; gen_proc: writes the procedure rcx (one with a body).
; ----------------------------------------------------------------------
gen_proc:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     rax, [rbx+N_F]
        mov     [frame_locals], rax
        xor     eax, eax
        mov     [temp_depth], rax
        mov     [temp_max], rax
        mov     [call_args_max], rax
        call    new_label
        mov     [rbp-24], rax                   ; makes the frame
        call    new_label
        mov     [rbp-32], rax                   ; the body
        call    new_label
        mov     [return_label], rax
        call    e_nl
        part    'P_'
        mov     rcx, [rbx+N_A]
        call    out_sym
        part    <':', 10>
        line    'push rbp'
        line    'mov rbp, rsp'
        lea     rcx, [ins_jmp]
        mov     rdx, [rbp-24]
        call    e_jump
        mov     rcx, [rbp-32]
        call    e_label
        mov     rcx, [rbx+N_D]
        call    gen_block
        mov     rcx, [return_label]
        call    e_label
        line    'leave'
        line    'ret'
        ; The frame: locals, temporary slots, outgoing arguments (at
        ; least 32 bytes of home space), rounded up to 16.
        mov     rcx, [rbp-24]
        call    e_label
        mov     rax, [call_args_max]
        cmp     rax, 4
        jae     .args
        mov     eax, 4
.args:  add     rax, [temp_max]
        shl     rax, 3
        add     rax, [frame_locals]
        add     rax, 15
        and     rax, -16
        mov     r12, rax                        ; the frame size
        ; Touch each 4096-byte page in order, so the stack can grow.
.page:  cmp     r12, 4096
        jbe     .rest
        line    'sub rsp, 4096'
        line    'or byte [rsp], 0'
        sub     r12, 4096
        jmp     .page
.rest:  part    <9, 'sub rsp, '>
        mov     rcx, r12
        call    out_dec
        call    e_nl
        mov     r12, [rbx+N_B]                  ; keep the first four
        xor     ecx, ecx                        ; parameters in their home slots
.param: test    r12, r12
        jz      .params_done
        cmp     qword [r12+N_C], 4
        jae     .params_done
        part    <9, 'mov [rbp+'>
        mov     rcx, [r12+N_C]
        lea     rcx, [rcx*8+16]
        call    out_dec
        part    '], '
        mov     rcx, [r12+N_C]
        mov     rcx, [arg_registers+rcx*8]
        call    out_cstr
        call    e_nl
        mov     r12, [r12+N_NEXT]
        jmp     .param
.params_done:
        lea     rcx, [ins_jmp]
        mov     rdx, [rbp-32]
        call    e_jump
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; ----------------------------------------------------------------------
; gen_program: writes the whole program to the file named rcx.
; ----------------------------------------------------------------------
gen_program:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        call    open_output
        lea     rcx, [program_head]
        call    out_cstr

        mov     rbx, [decl_first]               ; the procedures
.proc:  test    rbx, rbx
        jz      .data
        cmp     dword [rbx+N_KIND], N_PROC
        jne     .proc_next
        cmp     qword [rbx+N_D], 0
        je      .proc_next
        mov     rcx, rbx
        call    gen_proc
.proc_next:
        mov     rbx, [rbx+N_NEXT]
        jmp     .proc

.data:  lea     rcx, [data_head]
        call    out_cstr
        mov     rbx, [decl_first]               ; the globals
.global:
        test    rbx, rbx
        jz      .strings
        cmp     dword [rbx+N_KIND], N_GLOBAL
        jne     .global_next
        mov     r12, [rbx+N_TY]
        part    'align '
        mov     rcx, [r12+TY_ALIGN]
        call    out_dec
        part    <10, 'G_'>
        mov     rcx, [rbx+N_A]
        call    out_sym
        mov     rcx, r12
        call    is_value_type
        test    eax, eax
        jnz     .global_value
        part    ' rb '                          ; struct or array: zeros
        mov     rcx, [r12+TY_SIZE]
        call    out_dec
        call    e_nl
        jmp     .global_next
.global_value:
        mov     rax, [r12+TY_SIZE]
        lea     rcx, [data_db]
        cmp     rax, 1
        je      .global_kind
        lea     rcx, [data_dd]
        cmp     rax, 4
        je      .global_kind
        lea     rcx, [data_dq]
.global_kind:
        call    out_cstr
        mov     rcx, [rbx+N_E]                  ; a string: its address
        test    rcx, rcx
        jz      .global_number
        mov     cl, 'S'
        call    out_byte
        mov     rcx, [rbx+N_E]
        mov     rcx, [rcx+N_C]
        call    out_dec
        jmp     .global_end
.global_number:
        mov     rcx, [rbx+N_D]                  ; the low bytes of the value
        mov     rax, [r12+TY_SIZE]
        cmp     rax, 8
        je      .global_hex
        shl     eax, 3
        mov     rdx, rcx
        mov     ecx, eax
        mov     eax, 1
        shl     rax, cl
        dec     rax
        and     rax, rdx
        mov     rcx, rax
.global_hex:
        call    e_hex
.global_end:
        call    e_nl
.global_next:
        mov     rbx, [rbx+N_NEXT]
        jmp     .global

.strings:
        mov     rbx, [string_first]
.string:
        test    rbx, rbx
        jz      .imports
        mov     cl, 'S'
        call    out_byte
        mov     rcx, [rbx+N_C]
        call    out_dec
        lea     rcx, [data_db]
        call    out_cstr
        mov     rcx, [rbx+N_A]
        mov     rdx, [rbx+N_B]
        call    e_bytes
        call    e_nl
        mov     rbx, [rbx+N_D]
        jmp     .string

        ; The import table: one entry for each #library that has foreign
        ; procedures, then one for the ExitProcess that the start code uses.
.imports:
        lea     rcx, [idata_head]
        call    out_cstr
        mov     rbx, [decl_first]
.dir:   test    rbx, rbx
        jz      .dir_end
        mov     rcx, rbx
        call    library_used
        test    eax, eax
        jz      .dir_next
        part    <9, 'dd 0, 0, 0, rva L_'>
        mov     rcx, [rbx+N_A]
        call    out_sym
        part    '_name, rva L_'
        mov     rcx, [rbx+N_A]
        call    out_sym
        part    <'_table', 10>
.dir_next:
        mov     rbx, [rbx+N_NEXT]
        jmp     .dir
.dir_end:
        lea     rcx, [idata_exit]
        call    out_cstr
        mov     rbx, [decl_first]               ; the tables and names
.lib:   test    rbx, rbx
        jz      .done
        mov     rcx, rbx
        call    library_used
        test    eax, eax
        jz      .lib_next
        part    'L_'
        mov     rcx, [rbx+N_A]
        call    out_sym
        part    <'_table:', 10>
        mov     r12, [decl_first]               ; its slots
.slot:  test    r12, r12
        jz      .slots_end
        mov     rcx, r12
        mov     rdx, rbx
        call    foreign_of
        test    eax, eax
        jz      .slot_next
        part    'F_'
        mov     rcx, [r12+N_A]
        call    out_sym
        part    ' dq rva H_'
        mov     rcx, [r12+N_A]
        call    out_sym
        call    e_nl
.slot_next:
        mov     r12, [r12+N_NEXT]
        jmp     .slot
.slots_end:
        line    'dq 0'
        part    'L_'
        mov     rcx, [rbx+N_A]
        call    out_sym
        part    '_name db '
        mov     rcx, [rbx+N_B]
        mov     rdx, [rbx+N_C]
        call    e_bytes
        call    e_nl
        mov     r12, [decl_first]               ; the hint and name entries
.name:  test    r12, r12
        jz      .lib_next
        mov     rcx, r12
        mov     rdx, rbx
        call    foreign_of
        test    eax, eax
        jz      .name_next
        part    <'align 2', 10, 'H_'>
        mov     rcx, [r12+N_A]
        call    out_sym
        part    <' dw 0', 10, 9, 'db '>
        mov     rcx, [r12+N_G]
        mov     rdx, [r12+N_H]
        call    e_bytes
        call    e_nl
.name_next:
        mov     r12, [r12+N_NEXT]
        jmp     .name
.lib_next:
        mov     rbx, [rbx+N_NEXT]
        jmp     .lib
.done:  call    close_output
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; foreign_of: returns eax = 1 if the declaration rcx is a foreign
; procedure of the library declaration rdx.
foreign_of:
        xor     eax, eax
        cmp     dword [rcx+N_KIND], N_PROC
        jne     .done
        cmp     qword [rcx+N_D], 0
        jne     .done
        mov     rcx, [rcx+N_E]
        cmp     [rcx+SYM_TOP], rdx
        sete    al
.done:  ret

; library_used: returns eax = 1 if the declaration rcx is a #library
; with at least one foreign procedure.
library_used:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], rcx
        xor     eax, eax
        cmp     dword [rcx+N_KIND], N_LIBRARY
        jne     .done
        mov     rbx, [decl_first]
.next:  test    rbx, rbx
        jz      .done
        mov     rcx, rbx
        mov     rdx, [rbp-16]
        call    foreign_of
        test    eax, eax
        jnz     .done
        mov     rbx, [rbx+N_NEXT]
        jmp     .next
.done:  mov     rbx, [rbp-8]
        leave
        ret
