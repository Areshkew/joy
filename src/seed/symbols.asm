; ======================================================================
; symbols.asm: the name table.
; Part of joy0, the Joy-0 seed compiler. See docs/language/joy0.md.
; ======================================================================
;
; Every name in the program is stored once in this table. The lexer
; looks each name up here, so two uses of the same name give the same
; entry. Keywords, directive words and the built-in type names are put
; in first; SYM_KIND tells them apart.
;
; The table is a hash table with open addressing: a name goes in the
; slot given by its hash; if that slot is taken, the next free slot is
; used. The hash is FNV-1a, 32 bits.
;
; One entry is SYM_SIZE bytes:
SYM_PTR   = 0                   ; address of the name's bytes (0 = free slot)
SYM_LEN   = 8                   ; length of the name, 4 bytes
SYM_HASH  = 12                  ; hash of the name, 4 bytes
SYM_KIND  = 16                  ; what the word is, see below
SYM_TOP   = 24                  ; the top-level declaration with this name, or 0
SYM_LOCAL = 32                  ; the visible local or parameter, or 0
SYM_SIZE  = 64
SYM_SHIFT = 6                   ; SYM_SIZE = 1 shl SYM_SHIFT

; SYM_KIND values. 0 is a plain name.
DIR_FOREIGN = 1                 ; words after '#'
DIR_LIBRARY = 2
DIR_CHAR    = 3
TYPE_S64    = 8                 ; built-in type names (reserved, section 5)
TYPE_S32    = 9
TYPE_U32    = 10
TYPE_U8     = 11
TYPE_BOOL   = 12
KW_FIRST    = 16                ; keywords, in the order of keyword_list
KW_IF       = 16
KW_ELSE     = 17
KW_WHILE    = 18
KW_BREAK    = 19
KW_CONTINUE = 20
KW_RETURN   = 21
KW_STRUCT   = 22
KW_CAST     = 23
KW_SIZE_OF  = 24
KW_TRUE     = 25
KW_FALSE    = 26
KW_NULL     = 27

SYM_CAP = 65536                 ; slots; must be a power of two
SYM_MAX = SYM_CAP / 4 * 3       ; at most three quarters full

; ----------------------------------------------------------------------
; sym_init: makes the empty table and puts in the fixed words.
; ----------------------------------------------------------------------
sym_init:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     ecx, SYM_CAP * SYM_SIZE
        call    mem_alloc
        mov     [sym_table], rax
        lea     rcx, [keyword_list]
        mov     edx, KW_FIRST
        call    sym_add_list
        lea     rcx, [directive_list]
        mov     edx, DIR_FOREIGN
        call    sym_add_list
        lea     rcx, [type_name_list]
        mov     edx, TYPE_S64
        call    sym_add_list
        lea     rcx, [main_name]
        mov     edx, 4
        call    sym_intern
        mov     [sym_main], rax
        leave
        ret

; ----------------------------------------------------------------------
; sym_add_list: puts each word of the list rcx in the table. The first
; word gets kind rdx, the next rdx+1, and so on. The list is
; zero-terminated words; an empty word ends it.
; ----------------------------------------------------------------------
sym_add_list:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rbx
        mov     [rbp-24], rdx                   ; the kind
        mov     rbx, rcx
.next:  cmp     byte [rbx], 0                   ; an empty word ends the list
        je      .done
        mov     rcx, rbx
        call    cstr_len
        mov     [rbp-16], rax                   ; length of this word
        mov     rcx, rbx
        mov     rdx, rax
        call    sym_intern
        mov     rdx, [rbp-24]
        mov     [rax+SYM_KIND], rdx
        inc     qword [rbp-24]
        add     rbx, [rbp-16]
        inc     rbx                             ; step over the 0 byte
        jmp     .next
.done:  mov     rbx, [rbp-8]
        leave
        ret

; ----------------------------------------------------------------------
; fnv1a: returns eax = the FNV-1a hash of the rdx bytes at rcx.
; ----------------------------------------------------------------------
fnv1a:
        mov     eax, 2166136261                 ; FNV offset basis
        xor     r8d, r8d
.next:  cmp     r8, rdx
        jae     .done
        movzx   r9d, byte [rcx+r8]
        xor     eax, r9d
        imul    eax, eax, 16777619              ; FNV prime
        inc     r8
        jmp     .next
.done:  ret

; ----------------------------------------------------------------------
; sym_intern: returns rax = the entry for the name of rdx bytes at rcx.
; If the name is new, a new entry is made. The table keeps the address
; rcx, so those bytes must stay in memory.
; ----------------------------------------------------------------------
sym_intern:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 80
        mov     [rbp-8], rbx
        mov     [rbp-16], rsi
        mov     [rbp-24], rdi
        mov     [rbp-32], r12
        mov     rsi, rcx                        ; the name
        mov     rdi, rdx                        ; its length
        call    fnv1a
        mov     r12d, eax                       ; the hash
        mov     ebx, eax
        and     ebx, SYM_CAP - 1                ; first slot to try
.probe: mov     rax, rbx
        shl     rax, SYM_SHIFT                  ; slot * SYM_SIZE
        add     rax, [sym_table]
        cmp     qword [rax+SYM_PTR], 0
        je      .new
        cmp     [rax+SYM_HASH], r12d
        jne     .next
        cmp     [rax+SYM_LEN], edi
        jne     .next
        mov     [rbp-40], rax                   ; same hash and length: compare bytes
        mov     rcx, [rax+SYM_PTR]
        mov     rdx, rsi
        mov     r8, rdi
        call    mem_eq
        test    eax, eax
        mov     rax, [rbp-40]
        jnz     .done
.next:  inc     ebx
        and     ebx, SYM_CAP - 1
        jmp     .probe
.new:   cmp     qword [sym_count], SYM_MAX
        jae     .full
        inc     qword [sym_count]
        mov     [rax+SYM_PTR], rsi
        mov     [rax+SYM_LEN], edi
        mov     [rax+SYM_HASH], r12d
.done:  mov     rbx, [rbp-8]
        mov     rsi, [rbp-16]
        mov     rdi, [rbp-24]
        mov     r12, [rbp-32]
        leave
        ret
.full:  lea     rcx, [msg_too_many_names]
        call    fatal
