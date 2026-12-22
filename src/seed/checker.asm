; ======================================================================
; checker.asm: names, types, constants and layout (joy0.md sections 4-7).
; Part of joy0, the Joy-0 seed compiler.
; ======================================================================
;
; The checker follows the Checker class of joy0i.py, procedure by
; procedure and in the same order, so both report the same first error.
; It adds its results to the syntax tree: the type of each expression
; (N_TY), struct layouts, local offsets and folded constants.

; ----------------------------------------------------------------------
; Types. Every type is TYPE_SIZE bytes. Pointer and array types are made
; once for each target, so two types are equal when their addresses are.
; ----------------------------------------------------------------------
TY_KIND   = 0                   ; T_INT, T_BOOL, T_PTR, T_ARRAY or T_STRUCT
TY_SIZE   = 8
TY_ALIGN  = 16
TY_X      = 24                  ; int: 1 if signed; pointer: target;
                                ; array: element; struct: its N_STRUCT
TY_Y      = 32                  ; int: largest value; array: count;
                                ; struct: 0 new, 1 being laid out, 2 done
TY_Z      = 40                  ; int: smallest value (0 if unsigned)
TY_PTR    = 48                  ; the pointer type to this type, once made
TY_ARRAYS = 56                  ; the first array type of this element
TY_NEXT   = 64                  ; the next array type of the same element
TY_NAME   = 72                  ; built-in types: the name
TYPE_SIZE = 80

T_INT    = 1                    ; integers, bool and pointers are "value
T_BOOL   = 2                    ; types": kinds 1 to 3
T_PTR    = 3
T_ARRAY  = 4
T_STRUCT = 5

MAX_FRAME = 4096                ; bytes of locals in one procedure (section 6)

; ----------------------------------------------------------------------
; Error messages with values. c_fail prints "<pos>: error: " and then
; the format rcx, where %s is a name, %t a type, %d a number, %v a
; constant (the address of its two halves), %p a position and %o an
; operator. The values come from r8, r9 and [fail_arg3], in order.
; ----------------------------------------------------------------------

; fail_pos_begin: starts a compile error at the position rcx.
fail_pos_begin:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     rax, rcx
        shr     rax, 48
        mov     rax, [file_paths+rax*8]
        mov     [cur_path], rax
        mov     rcx, [rbp-8]
        shr     rcx, 24
        and     ecx, 0FFFFFFh
        mov     rdx, [rbp-8]
        and     edx, 0FFFFFFh
        call    fail_begin
        leave
        ret

; c_fail: stops with the error at position rcx, format rdx.
c_fail:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 80
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r8                    ; the values, in the order used
        mov     [rbp-32], r9
        mov     rax, [fail_arg3]
        mov     [rbp-40], rax
        mov     rbx, rdx
        lea     r12, [rbp-24]
        call    fail_pos_begin
.next:  mov     cl, [rbx]
        inc     rbx
        test    cl, cl
        jz      .end
        cmp     cl, '%'
        je      .value
        call    out_byte
        jmp     .next
.value: mov     al, [rbx]
        inc     rbx
        mov     rcx, [r12]
        sub     r12, 8
        cmp     al, 's'
        je      .sym
        cmp     al, 't'
        je      .type
        cmp     al, 'd'
        je      .dec
        cmp     al, 'v'
        je      .const
        cmp     al, 'p'
        je      .pos
        call    out_op                          ; 'o'
        jmp     .next
.sym:   call    out_sym
        jmp     .next
.type:  call    out_type
        jmp     .next
.dec:   call    out_dec
        jmp     .next
.const: call    out_value
        jmp     .next
.pos:   call    out_pos
        jmp     .next
.end:   mov     ecx, 1
        call    err_end

; out_sym: adds the name of the symbol rcx to the output.
out_sym:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     edx, [rcx+SYM_LEN]
        mov     rcx, [rcx+SYM_PTR]
        call    out_bytes
        leave
        ret

; out_op: adds the operator rcx (a PUNCT value: one or two bytes).
out_op:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        call    out_byte
        mov     rcx, [rbp-8]
        shr     ecx, 8
        jz      .done
        call    out_byte
.done:  leave
        ret

; out_value: adds the constant whose low and high halves are at rcx.
out_value:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     rax, [rcx]
        mov     [rbp-8], rax
        cmp     qword [rcx+8], 0
        je      .plus
        mov     cl, '-'
        call    out_byte
        neg     qword [rbp-8]
.plus:  mov     rcx, [rbp-8]
        call    out_dec
        leave
        ret

; out_pos: adds the position rcx as "file:line:column".
out_pos:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        shr     rcx, 48
        mov     rcx, [file_paths+rcx*8]
        call    out_cstr
        mov     cl, ':'
        call    out_byte
        mov     rcx, [rbp-8]
        shr     rcx, 24
        and     ecx, 0FFFFFFh
        call    out_dec
        mov     cl, ':'
        call    out_byte
        mov     rcx, [rbp-8]
        and     ecx, 0FFFFFFh
        call    out_dec
        leave
        ret

; out_type: adds the type rcx as Joy writes it: s64, *u8, [4]Point.
out_type:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     rax, [rcx+TY_KIND]
        cmp     rax, T_PTR
        je      .ptr
        cmp     rax, T_ARRAY
        je      .array
        cmp     rax, T_STRUCT
        je      .struct
        mov     rcx, [rcx+TY_NAME]
        call    out_cstr
        jmp     .done
.ptr:   mov     cl, '*'
        call    out_byte
        jmp     .inner
.array: mov     cl, '['
        call    out_byte
        mov     rcx, [rbp-8]
        mov     rcx, [rcx+TY_Y]
        call    out_dec
        mov     cl, ']'
        call    out_byte
.inner: mov     rcx, [rbp-8]
        mov     rcx, [rcx+TY_X]
        call    out_type
        jmp     .done
.struct:
        mov     rcx, [rcx+TY_X]
        mov     rcx, [rcx+N_A]
        call    out_sym
.done:  leave
        ret

; ----------------------------------------------------------------------
; Small helpers.
; ----------------------------------------------------------------------

; lookup: returns rax = what the name rcx means here: the visible local
; or parameter, else the top-level declaration, else 0.
lookup:
        mov     rax, [rcx+SYM_LOCAL]
        test    rax, rax
        jnz     .done
        mov     rax, [rcx+SYM_TOP]
.done:  ret

; is_value_type: returns eax = 1 if the type rcx is an integer, bool or
; pointer: a type that can be assigned, passed and returned.
is_value_type:
        xor     eax, eax
        cmp     qword [rcx+TY_KIND], T_PTR
        setbe   al
        ret

; is_place: returns eax = 1 if the node rcx is a name, field, element or
; dereference: something with an address.
is_place:
        mov     eax, [rcx+N_KIND]
        cmp     eax, N_NAME
        je      .yes
        cmp     eax, N_FIELD
        je      .yes
        cmp     eax, N_INDEX
        je      .yes
        cmp     eax, N_DEREF
        je      .yes
        xor     eax, eax
        ret
.yes:   mov     eax, 1
        ret

; round_up: returns rax = rcx rounded up to a multiple of rdx (a power of 2).
round_up:
        lea     rax, [rcx+rdx-1]
        neg     rdx
        and     rax, rdx
        ret

; check_not_reserved: stops if the name rcx is a built-in type name.
; rdx = the position for the error.
check_not_reserved:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rax, [rcx+SYM_KIND]
        cmp     rax, TYPE_S64
        jb      .ok
        cmp     rax, TYPE_BOOL
        ja      .ok
        mov     r8, rcx
        mov     rcx, rdx
        lea     rdx, [m_reserved]
        call    c_fail
.ok:    leave
        ret

; ptr_to: returns rax = the type *T for the type rcx.
ptr_to:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     rax, [rcx+TY_PTR]
        test    rax, rax
        jnz     .done
        mov     [rbp-8], rcx
        mov     ecx, TYPE_SIZE
        call    arena_alloc
        mov     rcx, [rbp-8]
        mov     qword [rax+TY_KIND], T_PTR
        mov     qword [rax+TY_SIZE], 8
        mov     qword [rax+TY_ALIGN], 8
        mov     [rax+TY_X], rcx
        mov     [rcx+TY_PTR], rax
.done:  leave
        ret

; array_of: returns rax = the type [rdx]T for the element type rcx, with
; size r8 and alignment r9.
array_of:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     rax, [rcx+TY_ARRAYS]
.find:  test    rax, rax
        jz      .new
        cmp     [rax+TY_Y], rdx
        je      .done
        mov     rax, [rax+TY_NEXT]
        jmp     .find
.new:   mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        mov     [rbp-24], r8
        mov     [rbp-32], r9
        mov     ecx, TYPE_SIZE
        call    arena_alloc
        mov     qword [rax+TY_KIND], T_ARRAY
        mov     rcx, [rbp-8]
        mov     [rax+TY_X], rcx
        mov     rdx, [rbp-16]
        mov     [rax+TY_Y], rdx
        mov     rdx, [rbp-24]
        mov     [rax+TY_SIZE], rdx
        mov     rdx, [rbp-32]
        mov     [rax+TY_ALIGN], rdx
        mov     rdx, [rcx+TY_ARRAYS]
        mov     [rax+TY_NEXT], rdx
        mov     [rcx+TY_ARRAYS], rax
.done:  leave
        ret

; ----------------------------------------------------------------------
; check_program: checks the whole program (the list decl_first).
; ----------------------------------------------------------------------
check_program:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     ecx, MAX_LOCALS * 8             ; the stack of visible locals
        call    mem_alloc
        mov     [local_stack], rax
        lea     rcx, [ty_u8]
        call    ptr_to
        mov     [ty_ptr_u8], rax
        call    collect_names
        mov     rbx, [decl_first]               ; all declarations
.decl:  test    rbx, rbx
        jz      .bodies
        mov     rcx, rbx
        call    check_declaration
        mov     rbx, [rbx+N_NEXT]
        jmp     .decl
.bodies:
        mov     rbx, [decl_first]               ; then the procedure bodies
.body:  test    rbx, rbx
        jz      .main
        cmp     dword [rbx+N_KIND], N_PROC
        jne     .skip
        cmp     qword [rbx+N_D], 0
        je      .skip
        mov     rcx, rbx
        call    check_procedure_body
.skip:  mov     rbx, [rbx+N_NEXT]
        jmp     .body
.main:  call    check_main
        mov     rbx, [rbp-8]
        leave
        ret

; collect_names: puts every top-level name in the table (SYM_TOP).
collect_names:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, [decl_first]
.next:  test    rbx, rbx
        jz      .done
        mov     rcx, [rbx+N_A]
        mov     rdx, [rbx+N_POS]
        call    check_not_reserved
        mov     rcx, [rbx+N_A]
        mov     rax, [rcx+SYM_TOP]
        test    rax, rax
        jz      .new
        mov     r8, rcx
        mov     r9, [rax+N_POS]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_already_at]
        call    c_fail
.new:   mov     [rcx+SYM_TOP], rbx
        cmp     dword [rbx+N_KIND], N_STRUCT
        jne     .skip
        mov     ecx, TYPE_SIZE
        call    arena_alloc
        mov     qword [rax+TY_KIND], T_STRUCT
        mov     [rax+TY_X], rbx
        mov     [rbx+N_C], rax
.skip:  mov     rbx, [rbx+N_NEXT]
        jmp     .next
.done:  mov     rbx, [rbp-8]
        leave
        ret

; check_declaration: checks the declaration rcx, but not a procedure body.
check_declaration:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     eax, [rcx+N_KIND]
        mov     rdx, [rcx+N_POS]
        cmp     eax, N_STRUCT
        je      .struct
        cmp     eax, N_CONSTDEF
        je      .const
        cmp     eax, N_GLOBAL
        je      .global
        cmp     eax, N_PROC
        jne     .done
        call    check_signature
        jmp     .done
.struct:
        mov     rcx, [rcx+N_C]
        call    complete_struct
        jmp     .done
.const: call    const_value
        jmp     .done
.global:
        call    check_global
.done:  leave
        ret

; check_main: checks that main exists and is "main :: () -> s64".
; A missing main is reported at line 1, column 1 of the first file.
check_main:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rax, [sym_main]
        mov     rax, [rax+SYM_TOP]
        test    rax, rax
        jnz     .found
        mov     rcx, (1 shl 24) + 1             ; file 0, line 1, column 1
        lea     rdx, [m_no_main]
        call    c_fail
.found: cmp     dword [rax+N_KIND], N_PROC
        jne     .bad
        cmp     qword [rax+N_D], 0
        je      .bad
        cmp     qword [rax+N_B], 0
        jne     .bad
        lea     rcx, [ty_s64]
        cmp     [rax+N_TY], rcx
        jne     .bad
        leave
        ret
.bad:   mov     rcx, [rax+N_POS]
        lea     rdx, [m_bad_main]
        call    c_fail

; ----------------------------------------------------------------------
; complete_struct: lays out the struct type rcx in C layout (section 5).
; rdx = where the struct is needed, for the error on a cycle.
; ----------------------------------------------------------------------
complete_struct:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 96
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     [rbp-32], r14
        mov     [rbp-40], r15
        mov     r14, rcx                        ; the type
        cmp     qword [r14+TY_Y], 1
        jb      .start
        ja      .done
        mov     rax, [r14+TY_X]                 ; busy: it contains itself
        mov     r8, [rax+N_A]
        mov     rcx, rdx
        lea     rdx, [m_contains_itself]
        call    c_fail
.start: mov     qword [r14+TY_Y], 1
        mov     r15, [r14+TY_X]                 ; the declaration
        xor     r12d, r12d                      ; offset
        mov     r13d, 1                         ; alignment
        mov     rbx, [r15+N_B]                  ; the first member
        test    rbx, rbx
        jnz     .member
        mov     r8, [r15+N_A]
        mov     rcx, [r15+N_POS]
        lea     rdx, [m_no_members]
        call    c_fail
.member:
        mov     rcx, [rbx+N_A]
        mov     rdx, [rbx+N_POS]
        call    check_not_reserved
        mov     rax, [r15+N_B]                  ; an earlier member with this name?
.dup:   cmp     rax, rbx
        je      .unique
        mov     rcx, [rax+N_A]
        cmp     rcx, [rbx+N_A]
        je      .dup_fail
        mov     rax, [rax+N_NEXT]
        jmp     .dup
.dup_fail:
        mov     r8, [r15+N_A]
        mov     r9, rcx
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_dup_member]
        call    c_fail
.unique:
        mov     rcx, [rbx+N_B]
        call    resolve_type
        mov     [rbx+N_TY], rax
        mov     rcx, rax
        mov     rdx, [rbx+N_POS]
        call    align_of
        mov     [rbp-48], rax                   ; its alignment
        mov     rcx, [rbx+N_TY]
        mov     rdx, [rbx+N_POS]
        call    size_of
        mov     [rbp-56], rax                   ; its size
        mov     rcx, r12
        mov     rdx, [rbp-48]
        call    round_up
        mov     [rbx+N_C], rax
        add     rax, [rbp-56]                   ; both are at most MAX_TYPE
        mov     r12, rax
        mov     rcx, [rbx+N_POS]
        cmp     rax, MAX_TYPE
        ja      .too_big
        cmp     r13, [rbp-48]
        jae     .align_ok
        mov     r13, [rbp-48]
.align_ok:
        mov     rbx, [rbx+N_NEXT]
        test    rbx, rbx
        jnz     .member
        mov     rcx, r12
        mov     rdx, r13
        call    round_up
        mov     rcx, [r15+N_POS]
        cmp     rax, MAX_TYPE
        ja      .too_big
        mov     [r14+TY_SIZE], rax
        mov     [r14+TY_ALIGN], r13
        mov     qword [r14+TY_Y], 2
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        mov     r14, [rbp-32]
        mov     r15, [rbp-40]
        leave
        ret
.too_big:                                       ; rcx = the position
        lea     rdx, [m_too_big]
        call    c_fail

; size_of: returns rax = the size of the type rcx. Lays out a struct if
; needed; rdx = the position for errors. align_of: the same for the
; alignment.
size_of:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        cmp     qword [rcx+TY_KIND], T_STRUCT
        jne     .done
        call    complete_struct
.done:  mov     rax, [rbp-8]
        mov     rax, [rax+TY_SIZE]
        leave
        ret

align_of:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        cmp     qword [rcx+TY_KIND], T_STRUCT
        jne     .done
        call    complete_struct
.done:  mov     rax, [rbp-8]
        mov     rax, [rax+TY_ALIGN]
        leave
        ret

; ----------------------------------------------------------------------
; resolve_type: returns rax = the type for the type syntax rcx.
; ----------------------------------------------------------------------
resolve_type:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     rbx, rcx
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_TPTR
        je      .ptr
        cmp     eax, N_TARRAY
        je      .array
        mov     rcx, [rbx+N_A]                  ; a name
        mov     rax, [rcx+SYM_KIND]
        sub     rax, TYPE_S64
        cmp     rax, TYPE_BOOL - TYPE_S64
        ja      .not_builtin
        mov     rax, [builtin_types+rax*8]
        jmp     .done
.not_builtin:
        mov     rax, [rcx+SYM_TOP]
        mov     r8, rcx
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_unknown_type]
        test    rax, rax
        jz      .fail
        lea     rdx, [m_not_a_type]
        cmp     dword [rax+N_KIND], N_STRUCT
        jne     .fail
        mov     rax, [rax+N_C]
        jmp     .done
.fail:  call    c_fail
.ptr:   mov     rcx, [rbx+N_A]
        call    resolve_type
        mov     rcx, rax
        call    ptr_to
        jmp     .done
.array: mov     rcx, [rbx+N_A]                  ; the count: a positive constant
        call    fold_constant
        mov     [rbp-16], rax
        test    rdx, rdx
        jnz     .bad_count
        test    rax, rax
        jz      .bad_count
        cmp     rax, MAX_TYPE
        jbe     .count_ok
.bad_count:
        mov     rcx, [rbx+N_A]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_array_size]
        call    c_fail
.count_ok:
        mov     rcx, [rbx+N_B]
        call    resolve_type
        mov     [rbp-24], rax                   ; the element type
        mov     rcx, rax
        mov     rdx, [rbx+N_POS]
        call    size_of
        imul    rax, [rbp-16]                   ; both are at most MAX_TYPE
        mov     [rbp-32], rax                   ; the size
        cmp     rax, MAX_TYPE
        jbe     .size_ok
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_too_big]
        call    c_fail
.size_ok:
        mov     rcx, [rbp-24]
        mov     rdx, [rbx+N_POS]
        call    align_of
        mov     r9, rax
        mov     r8, [rbp-32]
        mov     rdx, [rbp-16]
        mov     rcx, [rbp-24]
        call    array_of
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; Constants (section 5, "Constants"). A constant is computed exactly, as
; a 128-bit two's complement number: rax = low half, rdx = high half.
; Every allowed value (-2^63 to 2^64-1) has a high half of 0 or -1.
; ----------------------------------------------------------------------

; const_value: returns the value of the constant declaration rcx,
; computing it once. rdx = where it is used, for the error on a cycle.
const_value:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, rcx
        cmp     qword [rbx+N_C], 1
        jb      .start
        ja      .done
        mov     r8, [rbx+N_A]
        mov     rcx, rdx
        lea     rdx, [m_const_cycle]
        call    c_fail
.start: mov     qword [rbx+N_C], 1
        mov     rcx, [rbx+N_B]
        call    fold_constant
        mov     [rbx+N_D], rax
        mov     [rbx+N_E], rdx
        mov     qword [rbx+N_C], 2
.done:  mov     rax, [rbx+N_D]
        mov     rdx, [rbx+N_E]
        mov     rbx, [rbp-8]
        leave
        ret

; is_constant: returns eax = 1 if the expression rcx is an integer
; constant: INT, #char, a constant name, size_of, or the operators of
; const_expr (levels 5 to 9, unary - and ~) on constants only.
is_constant:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, rcx
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_INT
        je      .yes
        cmp     eax, N_CHAR
        je      .yes
        cmp     eax, N_SIZEOF
        je      .yes
        cmp     eax, N_CONST
        je      .yes
        cmp     eax, N_NAME
        je      .name
        cmp     eax, N_UNARY
        je      .unary
        cmp     eax, N_BINARY
        jne     .no
        mov     ecx, [rbx+N_OP]                 ; binary: levels 5 to 9
        call    binary_level
        cmp     eax, 5
        jb      .no
        mov     rcx, [rbx+N_A]
        call    is_constant
        test    eax, eax
        jz      .no
        mov     rcx, [rbx+N_B]
        call    is_constant
        jmp     .done
.unary: mov     eax, [rbx+N_OP]
        cmp     eax, '-'
        je      .operand
        cmp     eax, '~'
        jne     .no
.operand:
        mov     rcx, [rbx+N_A]
        call    is_constant
        jmp     .done
.name:  mov     rcx, [rbx+N_A]
        call    lookup
        test    rax, rax
        jz      .no
        cmp     dword [rax+N_KIND], N_CONSTDEF
        jne     .no
.yes:   mov     eax, 1
        jmp     .done
.no:    xor     eax, eax
.done:  mov     rbx, [rbp-8]
        leave
        ret

; c128_mag: for the value rax:rdx, returns rax = its magnitude and
; edx = 1 if it is negative. The value must be allowed (see above).
c128_mag:
        test    rdx, rdx
        jz      .plus
        neg     rax
        mov     edx, 1
        ret
.plus:  xor     edx, edx
        ret

; c128_signed: the opposite of c128_mag: from magnitude rax and sign
; edx, returns the value rax:rdx.
c128_signed:
        test    edx, edx
        jz      .plus
        neg     rax
        mov     rdx, -1
        jnz     .done                           ; -0 is 0
.plus:  xor     edx, edx
.done:  ret

; fold_constant: returns rax:rdx = the exact value of the constant rcx.
; / truncates toward zero, % has the sign of the left operand, >> is
; arithmetic. A result outside -2^63 to 2^64-1 is an error.
fold_constant:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 80
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     [rbp-32], r14
        mov     [rbp-40], r15
        mov     rbx, rcx
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_INT
        je      .literal
        cmp     eax, N_CHAR
        je      .literal
        cmp     eax, N_CONST
        je      .folded
        cmp     eax, N_NAME
        je      .name
        cmp     eax, N_SIZEOF
        je      .sizeof
        cmp     eax, N_UNARY
        je      .unary
        cmp     eax, N_BINARY
        jne     .not_constant
        mov     ecx, [rbx+N_OP]
        call    binary_level
        cmp     eax, 5
        jae     .binary
.not_constant:
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_not_constant]
        call    c_fail
.literal:
        mov     rax, [rbx+N_A]
        xor     edx, edx
        jmp     .done
.folded:
        mov     rax, [rbx+N_A]
        mov     rdx, [rbx+N_B]
        jmp     .done
.name:  mov     rcx, [rbx+N_A]
        call    lookup
        test    rax, rax
        jz      .not_int_const
        cmp     dword [rax+N_KIND], N_CONSTDEF
        jne     .not_int_const
        mov     rcx, rax
        mov     rdx, [rbx+N_POS]
        call    const_value
        jmp     .done
.not_int_const:
        mov     r8, [rbx+N_A]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_not_int_const]
        call    c_fail
.sizeof:
        mov     rcx, [rbx+N_A]
        call    resolve_type
        mov     rcx, rax
        mov     rdx, [rbx+N_POS]
        call    size_of
        xor     edx, edx
        jmp     .done
.unary: mov     eax, [rbx+N_OP]
        cmp     eax, '-'
        je      .negate
        cmp     eax, '~'
        jne     .not_constant
        mov     rcx, [rbx+N_A]
        call    fold_constant
        not     rax
        not     rdx
        jmp     .range
.negate:
        mov     rcx, [rbx+N_A]
        call    fold_constant
        neg     rax
        adc     rdx, 0
        neg     rdx
        jmp     .range

.binary:
        mov     rcx, [rbx+N_A]
        call    fold_constant
        mov     r12, rax                        ; a = r12:r13
        mov     r13, rdx
        mov     rcx, [rbx+N_B]
        call    fold_constant
        mov     r14, rax                        ; b = r14:r15
        mov     r15, rdx
        mov     eax, [rbx+N_OP]
        cmp     eax, '+'
        je      .add
        cmp     eax, '-'
        je      .sub
        cmp     eax, '&'
        je      .and
        cmp     eax, '|'
        je      .or
        cmp     eax, '^'
        je      .xor
        cmp     eax, '*'
        je      .mul
        cmp     eax, '/'
        je      .div
        cmp     eax, '%'
        je      .div
        cmp     eax, '<<'
        je      .shift
        cmp     eax, '>>'
        je      .shift
        jmp     .not_constant
.add:   add     r12, r14
        adc     r13, r15
        jmp     .result
.sub:   sub     r12, r14
        sbb     r13, r15
        jmp     .result
.and:   and     r12, r14
        and     r13, r15
        jmp     .result
.or:    or      r12, r14
        or      r13, r15
        jmp     .result
.xor:   xor     r12, r14
        xor     r13, r15
        jmp     .result
.mul:   mov     rax, r14
        mov     rdx, r15
        call    c128_mag
        mov     r14, rax                        ; |b|
        mov     r15d, edx
        mov     rax, r12
        mov     rdx, r13
        call    c128_mag
        xor     r15d, edx                       ; the sign of the product
        mul     r14
        test    rdx, rdx
        jnz     .outside
        mov     edx, r15d
        call    c128_signed
        jmp     .range
.div:   mov     rax, r14
        or      rax, r15
        jnz     .div_ok
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_div_zero]
        call    c_fail
.div_ok:
        mov     rax, r14
        mov     rdx, r15
        call    c128_mag
        mov     r14, rax                        ; |b|
        mov     r15d, edx                       ; the sign of b
        mov     rax, r12
        mov     rdx, r13
        call    c128_mag
        mov     r13d, edx                       ; the sign of a
        xor     edx, edx
        div     r14                             ; rax = |a| / |b|, rdx = |a| % |b|
        cmp     dword [rbx+N_OP], '%'
        je      .rem
        xor     r15d, r13d
        mov     edx, r15d
        call    c128_signed
        jmp     .range
.rem:   mov     rax, rdx
        mov     edx, r13d
        call    c128_signed
        jmp     .range
.shift: test    r15, r15
        jz      .count_ok
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_neg_shift]
        call    c_fail
.count_ok:
        cmp     dword [rbx+N_OP], '<<'
        je      .left
        cmp     r14, 64                         ; >>: arithmetic
        jb      .right_small
        mov     r12, r13                        ; all bits become the sign
        jmp     .result
.right_small:
        mov     ecx, r14d
        shrd    r12, r13, cl
        jmp     .result
.left:  mov     rax, r12
        or      rax, r13
        jz      .result                         ; 0 << n is 0
        cmp     r14, 64                         ; |a| >= 1, so 2^64 and more
        jae     .outside
        mov     rax, r12
        mov     rdx, r13
        call    c128_mag
        mov     r15d, edx
        mov     ecx, r14d
        test    ecx, ecx
        jz      .left_done
        mov     rdx, rax                        ; bits shifted out must be 0
        neg     cl
        shr     rdx, cl
        neg     cl
        test    rdx, rdx
        jnz     .outside
        shl     rax, cl
.left_done:
        mov     edx, r15d
        call    c128_signed
        jmp     .range
.result:
        mov     rax, r12
        mov     rdx, r13
        ; Fall through: the value rax:rdx must be -2^63 to 2^64-1.
.range: test    rdx, rdx
        jz      .done
        cmp     rdx, -1
        jne     .outside
        test    rax, rax
        js      .done
.outside:
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_outside]
        call    c_fail
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        mov     r14, [rbp-32]
        mov     r15, [rbp-40]
        leave
        ret

; check_fit: stops if the constant rcx:rdx does not fit the integer
; type r8. r9 = the position for the error.
check_fit:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        test    rdx, rdx
        jnz     .negative
        cmp     rcx, [r8+TY_Y]
        ja      .fail
        leave
        ret
.negative:
        cmp     qword [r8+TY_Z], 0
        je      .fail
        cmp     rcx, [r8+TY_Z]
        jl      .fail
        leave
        ret
.fail:  mov     [fit_value], rcx
        mov     [fit_value+8], rdx
        mov     rcx, r9
        mov     r9, r8
        lea     r8, [fit_value]
        lea     rdx, [m_does_not_fit]
        call    c_fail

; ----------------------------------------------------------------------
; check_global: checks the global variable rcx and its initial value.
; ----------------------------------------------------------------------
check_global:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        xor     r12d, r12d                      ; the type, if written
        mov     rcx, [rbx+N_B]
        test    rcx, rcx
        jz      .typed
        call    resolve_type
        mov     r12, rax
.typed: mov     rcx, [rbx+N_C]                  ; the initial value
        test    rcx, rcx
        jnz     .init
        mov     rcx, r12
        mov     rdx, [rbx+N_POS]
        call    size_of
        jmp     .done
.init:  test    r12, r12
        jz      .kind
        mov     rcx, r12
        call    is_value_type
        test    eax, eax
        jnz     .kind
        lea     rdx, [m_global_init]
        jmp     .fail_init
.kind:  mov     rcx, [rbx+N_C]
        mov     eax, [rcx+N_KIND]
        cmp     eax, N_STRING
        je      .string
        cmp     eax, N_NULL
        je      .null
        cmp     eax, N_BOOL
        je      .bool
        call    fold_constant                   ; an integer constant
        mov     [rbp-24], rax
        mov     [rbp-32], rdx
        test    r12, r12
        jnz     .int_typed
        lea     r12, [ty_s64]
.int_typed:
        cmp     qword [r12+TY_KIND], T_INT
        je      .int_ok
        mov     r8, r12
        lea     rdx, [m_expected_int_const]
        jmp     .fail_init
.int_ok:
        mov     rcx, [rbp-24]
        mov     rdx, [rbp-32]
        mov     r8, r12
        mov     r9, [rbx+N_C]
        mov     r9, [r9+N_POS]
        call    check_fit
        mov     rax, [rbp-24]
        mov     [rbx+N_D], rax
        jmp     .done
.string:
        cmp     r12, [ty_ptr_u8]
        je      .string_ok
        lea     rdx, [m_global_string]
        jmp     .fail_init
.string_ok:
        call    add_string
        mov     rcx, [rbx+N_C]
        mov     [rbx+N_E], rcx
        jmp     .done
.null:  test    r12, r12
        jz      .null_fail
        cmp     qword [r12+TY_KIND], T_PTR
        je      .done
.null_fail:
        lea     rdx, [m_global_null]
        jmp     .fail_init
.bool:  test    r12, r12
        jnz     .bool_typed
        lea     r12, [ty_bool]
.bool_typed:
        lea     rax, [ty_bool]
        cmp     r12, rax
        je      .bool_ok
        mov     r8, r12
        lea     rdx, [m_expected_got_bool]
        jmp     .fail_init
.bool_ok:
        mov     rax, [rcx+N_A]
        mov     [rbx+N_D], rax
.done:  mov     [rbx+N_TY], r12
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret
.fail_init:                                     ; error rdx at the initial value
        mov     rcx, [rbx+N_C]
        mov     rcx, [rcx+N_POS]
        call    c_fail

; add_string: gives the STRING node rcx a label number for the code.
add_string:
        inc     qword [string_count]
        mov     rax, [string_count]
        mov     [rcx+N_C], rax
        mov     rax, [string_first]
        mov     [rcx+N_D], rax
        mov     [string_first], rcx
        ret

; ----------------------------------------------------------------------
; check_signature: checks the parameter and return types of the
; procedure rcx (sections 5 and 6).
; ----------------------------------------------------------------------
check_signature:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     rbx, rcx
        mov     r12, [rbx+N_B]                  ; parameters
        xor     r13d, r13d                      ; their index
.param: test    r12, r12
        jz      .params_done
        mov     rcx, [r12+N_A]
        mov     rdx, [r12+N_POS]
        call    check_not_reserved
        mov     rax, [rbx+N_B]                  ; an earlier one with this name?
.dup:   cmp     rax, r12
        je      .unique
        mov     rcx, [rax+N_A]
        cmp     rcx, [r12+N_A]
        je      .dup_fail
        mov     rax, [rax+N_NEXT]
        jmp     .dup
.dup_fail:
        mov     r8, rcx
        mov     rcx, [r12+N_POS]
        lea     rdx, [m_dup_param]
        call    c_fail
.unique:
        mov     rcx, [r12+N_B]
        call    resolve_type
        mov     [r12+N_TY], rax
        mov     [r12+N_C], r13
        mov     rcx, rax
        call    is_value_type
        test    eax, eax
        jnz     .param_ok
        mov     rcx, [r12+N_B]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_param_type]
        call    c_fail
.param_ok:
        inc     r13
        mov     r12, [r12+N_NEXT]
        jmp     .param
.params_done:
        mov     rcx, [rbx+N_C]                  ; the return type
        test    rcx, rcx
        jz      .foreign
        call    resolve_type
        mov     [rbx+N_TY], rax
        mov     rcx, rax
        call    is_value_type
        test    eax, eax
        jnz     .foreign
        mov     rcx, [rbx+N_C]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_return_type]
        call    c_fail
.foreign:
        cmp     qword [rbx+N_D], 0
        jne     .done
        mov     rcx, [rbx+N_E]                  ; #foreign: the library
        mov     rax, [rcx+SYM_TOP]
        test    rax, rax
        jz      .not_library
        cmp     dword [rax+N_KIND], N_LIBRARY
        je      .done
.not_library:
        mov     r8, rcx
        mov     rcx, [rbx+N_F]
        lea     rdx, [m_not_library]
        call    c_fail
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; ----------------------------------------------------------------------
; Procedure bodies. Visible locals and parameters are marked in the
; name table (SYM_LOCAL). local_stack lists them, so a block can unmark
; its own at its end.
; ----------------------------------------------------------------------
MAX_LOCALS = 65536

; push_local: makes the local or parameter rcx visible by its name.
push_local:
        mov     rax, [rcx+N_A]
        mov     [rax+SYM_LOCAL], rcx
        mov     rdx, [local_count]
        cmp     rdx, MAX_LOCALS
        jae     .full
        mov     r8, [local_stack]
        mov     [r8+rdx*8], rax
        inc     qword [local_count]
        ret
.full:  push    rax                             ; align the stack for fatal
        lea     rcx, [msg_too_many_names]
        call    fatal

; pop_locals: hides the locals pushed after the first rcx.
pop_locals:
        mov     r8, [local_stack]
.next:  mov     rdx, [local_count]
        cmp     rdx, rcx
        jbe     .done
        dec     rdx
        mov     [local_count], rdx
        mov     rax, [r8+rdx*8]
        mov     qword [rax+SYM_LOCAL], 0
        jmp     .next
.done:  ret

; check_procedure_body: checks the body of the procedure rcx and computes
; the size of its locals (N_F). Only locals count toward the 4096 limit.
check_procedure_body:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     [cur_proc], rbx
        mov     qword [loop_depth], 0
        mov     qword [locals_end], 0
        mov     r12, [rbx+N_B]
.param: test    r12, r12
        jz      .body
        mov     rcx, [r12+N_A]
        cmp     qword [rcx+SYM_TOP], 0
        je      .param_ok
        mov     r8, rcx
        mov     rcx, [r12+N_POS]
        lea     rdx, [m_shadow]
        call    c_fail
.param_ok:
        mov     rcx, r12
        call    push_local
        mov     r12, [r12+N_NEXT]
        jmp     .param
.body:  mov     rcx, [rbx+N_D]
        call    check_block
        cmp     qword [rbx+N_TY], 0
        je      .frame
        mov     rcx, [rbx+N_D]                  ; must end with return
        mov     rax, [rcx+N_A]
        test    rax, rax
        jz      .no_return
.last:  cmp     qword [rax+N_NEXT], 0
        je      .is_last
        mov     rax, [rax+N_NEXT]
        jmp     .last
.is_last:
        cmp     dword [rax+N_KIND], N_RETURN
        je      .frame
.no_return:
        mov     r8, [rbx+N_A]
        mov     rcx, [rcx+N_B]
        lea     rdx, [m_no_return]
        call    c_fail
.frame: mov     rcx, [locals_end]
        mov     edx, 16
        call    round_up
        mov     [rbx+N_F], rax
        xor     ecx, ecx
        call    pop_locals
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; declare_local: makes the local rcx of type rdx visible and gives it its
; place: it is at rbp minus N_D.
declare_local:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     [rbx+N_TY], rdx
        mov     rcx, [rbx+N_A]
        mov     rdx, [rbx+N_POS]
        call    check_not_reserved
        mov     rcx, [rbx+N_A]
        call    lookup
        test    rax, rax
        jz      .new
        mov     r8, [rbx+N_A]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_shadow]
        call    c_fail
.new:   mov     rcx, [rbx+N_TY]
        mov     rdx, [rbx+N_POS]
        call    size_of
        mov     r12, rax                        ; size
        mov     rcx, [rbx+N_TY]
        mov     rdx, [rbx+N_POS]
        call    align_of
        mov     rcx, [locals_end]
        mov     rdx, rax
        call    round_up
        add     rax, r12                        ; the end of this local
        cmp     rax, MAX_FRAME
        jbe     .fits
        mov     rcx, [cur_proc]
        mov     r8, [rcx+N_A]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_frame]
        call    c_fail
.fits:  mov     [locals_end], rax
        mov     [rbx+N_D], rax
        mov     rcx, rbx
        call    push_local
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; check_block: checks the statements of the block rcx in a new scope.
check_block:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rax, [local_count]
        mov     [rbp-16], rax
        mov     rbx, [rcx+N_A]
.next:  test    rbx, rbx
        jz      .done
        mov     rcx, rbx
        call    check_statement
        mov     rbx, [rbx+N_NEXT]
        jmp     .next
.done:  mov     rcx, [rbp-16]
        call    pop_locals
        mov     rbx, [rbp-8]
        leave
        ret

; check_statement: checks the statement rcx.
check_statement:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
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
        je      .jump
        cmp     eax, N_CONTINUE
        je      .jump
        cmp     eax, N_RETURN
        je      .return
        call    check_block                     ; N_BLOCK
        jmp     .done

.local: mov     rcx, [rbx+N_B]
        test    rcx, rcx
        jz      .local_untyped
        call    resolve_type
        mov     r12, rax
        mov     rcx, [rbx+N_C]
        test    rcx, rcx
        jz      .declare
        mov     rcx, r12
        call    is_value_type
        test    eax, eax
        jnz     .local_init
        mov     rcx, [rbx+N_C]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_local_init]
        call    c_fail
.local_init:
        mov     rcx, [rbx+N_C]
        mov     rdx, r12
        call    expect
        jmp     .declare
.local_untyped:
        mov     rcx, [rbx+N_C]
        xor     edx, edx
        call    check_expr
        mov     r12, rax
        mov     rcx, rax
        call    is_value_type
        test    eax, eax
        jnz     .declare
        mov     rcx, [rbx+N_C]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_copy]
        call    c_fail
.declare:
        mov     rcx, rbx
        mov     rdx, r12
        call    declare_local
        jmp     .done

.assign:
        mov     r12, [rbx+N_A]                  ; the target
        mov     rcx, r12
        call    is_place
        test    eax, eax
        jnz     .place
        mov     rcx, [r12+N_POS]
        lea     rdx, [m_assign_target]
        call    c_fail
.place: mov     rcx, r12
        call    is_constant
        test    eax, eax
        jz      .assign_type
        mov     r8, [r12+N_A]
        mov     rcx, [r12+N_POS]
        lea     rdx, [m_assign_const]
        call    c_fail
.assign_type:
        mov     rcx, r12
        xor     edx, edx
        call    check_expr
        mov     r12, rax
        mov     rcx, rax
        call    is_value_type
        test    eax, eax
        jnz     .assign_value
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_assign_whole]
        call    c_fail
.assign_value:
        mov     rcx, [rbx+N_B]
        mov     rdx, r12
        call    expect
        jmp     .done

.expr:  mov     rcx, [rbx+N_A]
        cmp     dword [rcx+N_KIND], N_CALL
        je      .call
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_expr_stmt]
        call    c_fail
.call:  mov     r12, rcx
        xor     edx, edx
        call    check_call
        mov     [r12+N_TY], rax
        jmp     .done

.if:    mov     rcx, [rbx+N_A]
        lea     rdx, [ty_bool]
        call    expect
        mov     rcx, [rbx+N_B]
        call    check_block
        mov     rcx, [rbx+N_C]
        test    rcx, rcx
        jz      .done
        call    check_statement                 ; a block or another if
        jmp     .done

.while: mov     rcx, [rbx+N_A]
        lea     rdx, [ty_bool]
        call    expect
        inc     qword [loop_depth]
        mov     rcx, [rbx+N_B]
        call    check_block
        dec     qword [loop_depth]
        jmp     .done

.jump:  cmp     qword [loop_depth], 0
        jne     .done
        lea     rdx, [m_break]
        cmp     dword [rbx+N_KIND], N_BREAK
        je      .jump_fail
        lea     rdx, [m_continue]
.jump_fail:
        mov     rcx, [rbx+N_POS]
        call    c_fail

.return:
        mov     rax, [cur_proc]
        mov     rdx, [rax+N_TY]                 ; the return type
        mov     rcx, [rbx+N_A]                  ; the value
        test    rdx, rdx
        jnz     .return_value
        test    rcx, rcx
        jz      .done
        mov     r8, [rax+N_A]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_return_no_type]
        call    c_fail
.return_value:
        test    rcx, rcx
        jnz     .return_check
        mov     r8, rdx
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_return_needs]
        call    c_fail
.return_check:
        call    expect

.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; ----------------------------------------------------------------------
; Expressions.
; ----------------------------------------------------------------------

; check_expr: checks the expression rcx; rdx = the type the context
; wants, or 0. Returns rax = its type, also stored in N_TY.
check_expr:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], rdx
        mov     rbx, rcx
        call    is_constant
        test    eax, eax
        jz      .kind
        mov     rcx, rbx
        mov     rdx, [rbp-16]
        call    check_constant
        jmp     .done
.kind:  mov     rcx, rbx
        mov     rdx, [rbp-16]
        mov     eax, [rbx+N_KIND]
        cmp     eax, N_STRING
        je      .string
        cmp     eax, N_BOOL
        je      .bool
        cmp     eax, N_NULL
        je      .null
        cmp     eax, N_NAME
        je      .name
        cmp     eax, N_UNARY
        je      .unary
        cmp     eax, N_BINARY
        je      .binary
        cmp     eax, N_CALL
        je      .call
        cmp     eax, N_INDEX
        je      .index
        cmp     eax, N_FIELD
        je      .field
        cmp     eax, N_DEREF
        je      .deref
        call    check_cast
        jmp     .done
.string:
        cmp     rdx, [ty_ptr_u8]
        je      .string_ok
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_string]
        call    c_fail
.string_ok:
        call    add_string
        mov     rax, [ty_ptr_u8]
        jmp     .done
.bool:  lea     rax, [ty_bool]
        jmp     .done
.null:  mov     rax, rdx
        test    rdx, rdx
        jz      .null_fail
        cmp     qword [rdx+TY_KIND], T_PTR
        je      .done
.null_fail:
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_null]
        call    c_fail
.name:  call    check_name_ref
        jmp     .done
.unary: call    check_unary
        jmp     .done
.binary:
        call    check_binary
        jmp     .done
.call:  call    check_call
        test    rax, rax
        jnz     .done
        mov     r8, [rbx+N_A]
        mov     r8, [r8+N_A]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_no_value]
        call    c_fail
.index: call    check_index
        jmp     .done
.field: call    check_field
        jmp     .done
.deref: call    check_deref
.done:  mov     [rbx+N_TY], rax
        mov     rbx, [rbp-8]
        leave
        ret

; expect: checks the expression rcx against the type rdx and stops if
; the types differ.
expect:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        call    check_expr
        cmp     rax, [rbp-16]
        je      .done
        mov     r9, rax
        mov     r8, [rbp-16]
        mov     rcx, [rbp-8]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_expected_got]
        call    c_fail
.done:  leave
        ret

; check_constant: the constant rcx takes the expected integer type rdx,
; or s64. It is folded into one N_CONST node, which must fit that type.
check_constant:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     rbx, rcx
        lea     rax, [ty_s64]
        test    rdx, rdx
        jz      .s64
        cmp     qword [rdx+TY_KIND], T_INT
        jne     .s64
        mov     rax, rdx
.s64:   mov     [rbp-16], rax
        call    fold_constant
        mov     [rbx+N_A], rax
        mov     [rbx+N_B], rdx
        mov     dword [rbx+N_KIND], N_CONST
        mov     rcx, rax
        mov     r8, [rbp-16]
        mov     r9, [rbx+N_POS]
        call    check_fit
        mov     rax, [rbp-16]
        mov     rbx, [rbp-8]
        leave
        ret

; takes_type: returns eax = 1 if the expression rcx takes its type from
; the other side of a binary operator: a constant or null.
takes_type:
        cmp     dword [rcx+N_KIND], N_NULL
        je      .yes
        jmp     is_constant
.yes:   mov     eax, 1
        ret

; check_name_ref: a name used as a value: a local, parameter or global.
check_name_ref:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     r8, [rcx+N_A]
        mov     r9, rcx
        mov     rcx, r8
        call    lookup
        mov     rcx, [r9+N_POS]
        lea     rdx, [m_unknown_name]
        test    rax, rax
        jz      .fail
        mov     [r9+N_B], rax
        mov     edx, [rax+N_KIND]
        cmp     edx, N_LOCAL
        je      .value
        cmp     edx, N_PARAM
        je      .value
        cmp     edx, N_GLOBAL
        je      .value
        lea     rdx, [m_proc_value]
        cmp     dword [rax+N_KIND], N_PROC
        je      .fail
        lea     rdx, [m_type_value]
        cmp     dword [rax+N_KIND], N_STRUCT
        je      .fail
        lea     rdx, [m_library_value]
.fail:  call    c_fail
.value: mov     rax, [rax+N_TY]
        leave
        ret

; check_unary: - and ~ on integers, ! on bool, * (address of).
check_unary:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, rcx
        mov     eax, [rbx+N_OP]
        cmp     eax, '!'
        je      .not
        cmp     eax, '*'
        je      .address
        mov     rcx, [rbx+N_A]                  ; - or ~
        call    check_expr
        cmp     qword [rax+TY_KIND], T_INT
        je      .done
        mov     r9, rax
        mov     r8d, [rbx+N_OP]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_needs_int_got]
        call    c_fail
.not:   mov     rcx, [rbx+N_A]
        lea     rdx, [ty_bool]
        call    expect
        lea     rax, [ty_bool]
        jmp     .done
.address:
        mov     rcx, [rbx+N_A]
        call    is_place
        test    eax, eax
        jnz     .place
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_address]
        call    c_fail
.place: mov     rcx, [rbx+N_A]
        call    is_constant
        test    eax, eax
        jz      .typed
        mov     r8, [rbx+N_A]
        mov     r8, [r8+N_A]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_const_address]
        call    c_fail
.typed: mov     rcx, [rbx+N_A]
        xor     edx, edx
        call    check_expr
        mov     rcx, rax
        call    ptr_to
.done:  mov     rbx, [rbp-8]
        leave
        ret

; check_binary: the binary operators of section 3.
check_binary:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     r12, rdx                        ; expected
        mov     ecx, [rbx+N_OP]
        call    binary_level
        cmp     eax, 2
        jbe     .logic
        cmp     eax, 3
        je      .compare
        cmp     eax, 7
        je      .shift
        mov     rcx, [rbx+N_A]                  ; arithmetic
        mov     rdx, [rbx+N_B]
        mov     r8, r12
        call    check_pair
        cmp     qword [rax+TY_KIND], T_INT
        je      .done
        mov     r9, rax
        lea     rdx, [m_needs_ints_got]
        jmp     .fail
.logic: mov     rcx, [rbx+N_A]
        lea     rdx, [ty_bool]
        call    expect
        mov     rcx, [rbx+N_B]
        lea     rdx, [ty_bool]
        call    expect
        lea     rax, [ty_bool]
        jmp     .done
.compare:
        mov     rcx, [rbx+N_A]
        mov     rdx, [rbx+N_B]
        xor     r8d, r8d
        call    check_pair
        mov     r9, rax
        mov     rax, [rax+TY_KIND]
        cmp     rax, T_INT
        je      .bool
        cmp     rax, T_ARRAY                    ; bool and pointers: only == !=
        jae     .cannot_compare
        mov     eax, [rbx+N_OP]
        cmp     eax, '=='
        je      .bool
        cmp     eax, '!='
        je      .bool
.cannot_compare:
        lea     rdx, [m_cannot_compare]
        jmp     .fail
.bool:  lea     rax, [ty_bool]
        jmp     .done
.shift: mov     rcx, [rbx+N_A]
        mov     rdx, r12
        call    check_expr
        mov     r12, rax                        ; the left type is the result
        mov     rcx, [rbx+N_B]
        xor     edx, edx
        call    check_expr
        cmp     qword [rax+TY_KIND], T_INT
        jne     .shift_fail
        cmp     qword [r12+TY_KIND], T_INT
        jne     .shift_fail
        mov     rax, r12
        jmp     .done
.shift_fail:
        lea     rdx, [m_needs_ints]
.fail:  mov     r8d, [rbx+N_OP]
        mov     rcx, [rbx+N_POS]
        call    c_fail
.done:  mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; check_pair: checks two operands rcx and rdx that must have the same
; type, and returns rax = it. A constant or null side takes its type from
; the other side. If both do, they take the expected integer type r8,
; else s64.
check_pair:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     rbx, rcx                        ; left
        mov     r12, rdx                        ; right
        mov     r13, r8                         ; expected
        call    takes_type
        test    eax, eax
        jz      .left_typed
        mov     rcx, r12
        call    takes_type
        test    eax, eax
        jnz     .both
        mov     rcx, r12                        ; the right side gives the type
        xor     edx, edx
        call    check_expr
        mov     r13, rax
        mov     rcx, rbx
        jmp     .expect
.left_typed:
        mov     rcx, rbx
        xor     edx, edx
        call    check_expr
        mov     r13, rax
        mov     rcx, r12
        jmp     .expect
.both:  test    r13, r13
        jz      .s64
        cmp     qword [r13+TY_KIND], T_INT
        je      .typed
.s64:   lea     r13, [ty_s64]
.typed: mov     rcx, rbx
        mov     rdx, r13
        call    expect
        mov     rcx, r12
.expect:
        mov     rdx, r13
        call    expect
        mov     rax, r13
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; check_call: checks the call rcx. Returns rax = the return type, or 0
; for a procedure without one.
check_call:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     [rbp-24], r13
        mov     rbx, rcx
        mov     rcx, [rbx+N_A]                  ; the callee
        cmp     dword [rcx+N_KIND], N_NAME
        je      .name
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_call_name]
        call    c_fail
.name:  mov     r8, [rcx+N_A]
        mov     r9, [rcx+N_POS]
        mov     rcx, r8
        call    lookup
        mov     rcx, r9
        lea     rdx, [m_unknown_name]
        test    rax, rax
        jz      .fail
        lea     rdx, [m_not_proc]
        cmp     dword [rax+N_KIND], N_PROC
        jne     .fail
        mov     [rbx+N_D], rax
        mov     r12, [rax+N_B]                  ; count the parameters
        xor     ecx, ecx
.count: test    r12, r12
        jz      .counted
        inc     ecx
        mov     r12, [r12+N_NEXT]
        jmp     .count
.counted:
        cmp     rcx, [rbx+N_C]
        je      .args
        mov     r8, [rax+N_A]
        mov     r9, rcx
        mov     rax, [rbx+N_C]
        mov     [fail_arg3], rax
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_arg_count]
.fail:  call    c_fail
.args:  mov     r12, [rax+N_B]                  ; each argument and parameter
        mov     r13, [rbx+N_B]
.arg:   test    r13, r13
        jz      .done
        mov     rcx, r13
        mov     rdx, [r12+N_TY]
        call    expect
        mov     r12, [r12+N_NEXT]
        mov     r13, [r13+N_NEXT]
        jmp     .arg
.done:  mov     rax, [rbx+N_D]
        mov     rax, [rax+N_TY]
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        mov     r13, [rbp-24]
        leave
        ret

; check_index: a[i] on a fixed array or a pointer.
check_index:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     rcx, [rbx+N_A]
        xor     edx, edx
        call    check_expr
        mov     r12, rax                        ; the base type
        mov     rcx, [rbx+N_B]
        xor     edx, edx
        call    check_expr
        cmp     qword [rax+TY_KIND], T_INT
        je      .int
        mov     r8, rax
        mov     rcx, [rbx+N_B]
        mov     rcx, [rcx+N_POS]
        lea     rdx, [m_index_int]
        call    c_fail
.int:   mov     rax, [r12+TY_KIND]
        cmp     rax, T_ARRAY
        je      .array
        cmp     rax, T_PTR
        je      .element
        mov     r8, r12
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_cannot_index]
        call    c_fail
.array: mov     qword [rbx+N_D], 1
.element:
        mov     r12, [r12+TY_X]                 ; the element type
        mov     rcx, r12
        mov     rdx, [rbx+N_POS]
        call    size_of
        mov     [rbx+N_C], rax
        mov     rax, r12
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret

; check_field: a.b on a struct, or on a pointer to a struct (one level).
check_field:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     rcx, [rbx+N_A]
        xor     edx, edx
        call    check_expr
        mov     r12, rax
        cmp     qword [rax+TY_KIND], T_STRUCT
        je      .struct
        cmp     qword [rax+TY_KIND], T_PTR
        jne     .fail
        mov     r12, [rax+TY_X]
        cmp     qword [r12+TY_KIND], T_STRUCT
        jne     .fail
        mov     qword [rbx+N_D], 1
.struct:
        mov     rcx, r12
        mov     rdx, [rbx+N_POS]
        call    complete_struct
        mov     rax, [r12+TY_X]                 ; find the member
        mov     rax, [rax+N_B]
.find:  test    rax, rax
        jz      .no_member
        mov     rcx, [rax+N_A]
        cmp     rcx, [rbx+N_B]
        je      .found
        mov     rax, [rax+N_NEXT]
        jmp     .find
.found: mov     rcx, [rax+N_C]
        mov     [rbx+N_C], rcx
        mov     rax, [rax+N_TY]
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret
.fail:  mov     r9, rax
        mov     r8, [rbx+N_B]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_field_base]
        call    c_fail
.no_member:
        mov     r8, [r12+TY_X]
        mov     r8, [r8+N_A]
        mov     r9, [rbx+N_B]
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_no_member]
        call    c_fail

; check_deref: p.* on a pointer.
check_deref:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     rbx, rcx
        mov     rcx, [rbx+N_A]
        xor     edx, edx
        call    check_expr
        cmp     qword [rax+TY_KIND], T_PTR
        je      .ptr
        mov     r8, rax
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_deref]
        call    c_fail
.ptr:   mov     rax, [rax+TY_X]
        mov     [rbp-16], rax
        mov     rcx, rax
        mov     rdx, [rbx+N_POS]
        call    size_of
        mov     rax, [rbp-16]
        mov     rbx, [rbp-8]
        leave
        ret

; check_cast: cast(T) x with the conversions of section 5.
check_cast:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rbx
        mov     [rbp-16], r12
        mov     rbx, rcx
        mov     rcx, [rbx+N_A]
        call    resolve_type
        mov     r12, rax                        ; target
        mov     rcx, [rbx+N_B]
        xor     edx, edx
        call    check_expr                      ; rax = source
        lea     rcx, [ty_s64]
        mov     rdx, [rax+TY_KIND]
        mov     r8, [r12+TY_KIND]
        cmp     r8, T_INT
        jne     .to_ptr
        cmp     rdx, T_INT                      ; integer or bool to integer
        je      .ok
        cmp     rdx, T_BOOL
        je      .ok
        cmp     rdx, T_PTR                      ; pointer to s64
        jne     .fail
        cmp     r12, rcx
        je      .ok
        jmp     .fail
.to_ptr:
        cmp     r8, T_PTR
        jne     .fail
        cmp     rdx, T_PTR                      ; pointer to pointer
        je      .ok
        cmp     rax, rcx                        ; s64 to pointer
        je      .ok
.fail:  mov     r8, rax
        mov     r9, r12
        mov     rcx, [rbx+N_POS]
        lea     rdx, [m_cast]
        call    c_fail
.ok:    mov     rax, r12
        mov     rbx, [rbp-8]
        mov     r12, [rbp-16]
        leave
        ret
