; ======================================================================
; io.asm: memory, files, the output buffer and error exits.
; Part of joy0, the Joy-0 seed compiler. See docs/language/joy0.md.
; ======================================================================
;
; Calling rule for every procedure in the seed (the Windows x64 rule):
; - Arguments go in rcx, rdx, r8, r9. The result comes back in rax.
; - rbx, rsi, rdi, rbp and r12 to r15 keep their values.
;   All other registers may change.
; - A procedure that calls another one starts with
;       push rbp / mov rbp, rsp / sub rsp, N
;   N is a multiple of 16 and at least 32 (the shadow space the callee
;   may use), plus 8 for each stack argument it passes, plus 8 for each
;   register it saves. Saved registers go in [rbp-8], [rbp-16], ...

; ----------------------------------------------------------------------
; mem_alloc: returns rax = new memory of rcx bytes, filled with zeros.
; Stops the program (exit code 2) when Windows has no memory left.
; ----------------------------------------------------------------------
mem_alloc:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     rdx, rcx                        ; size
        xor     ecx, ecx                        ; any address
        mov     r8d, MEM_COMMIT_RESERVE
        mov     r9d, PAGE_READWRITE
        call    [VirtualAlloc]
        test    rax, rax
        jnz     .done
        lea     rcx, [msg_no_memory]
        call    fatal
.done:  leave
        ret

; ----------------------------------------------------------------------
; out_init: finds the standard output and error handles and makes the
; output buffer. Call it first.
; ----------------------------------------------------------------------
out_init:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     ecx, STD_OUTPUT
        call    [GetStdHandle]
        mov     [stdout_handle], rax
        mov     [out_handle], rax
        mov     ecx, STD_ERROR
        call    [GetStdHandle]
        mov     [stderr_handle], rax
        mov     ecx, OUT_SIZE
        call    mem_alloc
        mov     [out_buf], rax
        mov     qword [out_len], 0
        leave
        ret

; ----------------------------------------------------------------------
; write_handle: writes r8 bytes from rdx to the file or console rcx.
; ----------------------------------------------------------------------
write_handle:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        lea     r9, [io_count]                  ; where Windows puts the count
        mov     qword [rsp+32], 0               ; no overlapped I/O
        call    [WriteFile]
        leave
        ret

; ----------------------------------------------------------------------
; out_flush: writes the output buffer to out_handle (standard output,
; the output file, or standard error in an error message) and empties it.
; ----------------------------------------------------------------------
out_flush:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     r8, [out_len]
        test    r8, r8
        jz      .done
        mov     rcx, [out_handle]
        mov     rdx, [out_buf]
        call    write_handle
        mov     qword [out_len], 0
        test    eax, eax
        jnz     .done
        mov     rax, [out_handle]               ; standard error: go on, as
        cmp     rax, [stderr_handle]            ; err_end does
        je      .done
        mov     rcx, [out_path]                 ; the file or standard output failed
        lea     rdx, [msg_cannot_write]
        call    fail_file
.done:  leave
        ret

; ----------------------------------------------------------------------
; open_output: creates the file named rcx (or empties it) and sends the
; output there. Stops with exit code 2 if it cannot.
; ----------------------------------------------------------------------
open_output:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [out_path], rcx
        ; CreateFileA(name, GENERIC_WRITE, 0, null, CREATE_ALWAYS,
        ;             FILE_ATTRIBUTE_NORMAL, null)
        mov     edx, GENERIC_WRITE
        xor     r8d, r8d
        xor     r9d, r9d
        mov     qword [rsp+32], CREATE_ALWAYS
        mov     qword [rsp+40], FILE_ATTRIBUTE_NORMAL
        mov     qword [rsp+48], 0
        call    [CreateFileA]
        cmp     rax, INVALID_HANDLE
        jne     .open
        mov     rcx, [out_path]
        lea     rdx, [msg_cannot_write]
        call    fail_file
.open:  mov     [out_handle], rax
        leave
        ret

; close_output: writes what is left and closes the output file.
close_output:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        call    out_flush
        mov     rcx, [out_handle]
        call    [CloseHandle]
        mov     rax, [stdout_handle]
        mov     [out_handle], rax
        leave
        ret

; ----------------------------------------------------------------------
; out_bytes: adds rdx bytes from address rcx to the output buffer.
; When they do not fit, it fills the buffer, writes it out and goes on.
; ----------------------------------------------------------------------
out_bytes:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 64
        mov     [rbp-8], rsi
        mov     [rbp-16], rdi
        mov     [rbp-24], rbx
        mov     rsi, rcx                        ; bytes to copy
        mov     rbx, rdx                        ; how many
.again: mov     rax, [out_len]
        add     rax, rbx
        cmp     rax, OUT_SIZE
        jbe     .room
        mov     rdi, [out_buf]                  ; fill the buffer
        add     rdi, [out_len]
        mov     ecx, OUT_SIZE
        sub     rcx, [out_len]
        sub     rbx, rcx
        rep movsb
        mov     qword [out_len], OUT_SIZE
        call    out_flush
        jmp     .again
.room:  mov     rdi, [out_buf]
        add     rdi, [out_len]
        mov     rcx, rbx
        rep movsb
        add     [out_len], rbx
        mov     rsi, [rbp-8]
        mov     rdi, [rbp-16]
        mov     rbx, [rbp-24]
        leave
        ret

; ----------------------------------------------------------------------
; out_byte: adds the one byte in cl to the output buffer.
; ----------------------------------------------------------------------
out_byte:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        mov     [one_byte], cl
        lea     rcx, [one_byte]
        mov     edx, 1
        call    out_bytes
        leave
        ret

; ----------------------------------------------------------------------
; cstr_len: returns rax = the length of the zero-terminated text at rcx.
; ----------------------------------------------------------------------
cstr_len:
        xor     eax, eax
.next:  cmp     byte [rcx+rax], 0
        je      .done
        inc     rax
        jmp     .next
.done:  ret

; ----------------------------------------------------------------------
; cstr_eq: returns eax = 1 if the zero-terminated texts at rcx and rdx
; are equal, else 0.
; ----------------------------------------------------------------------
cstr_eq:
        xor     r8d, r8d
.next:  mov     al, [rcx+r8]
        cmp     al, [rdx+r8]
        jne     .diff
        test    al, al
        jz      .same
        inc     r8
        jmp     .next
.same:  mov     eax, 1
        ret
.diff:  xor     eax, eax
        ret

; ----------------------------------------------------------------------
; mem_eq: returns eax = 1 if the r8 bytes at rcx and rdx are equal,
; else 0.
; ----------------------------------------------------------------------
mem_eq:
        xor     r9d, r9d
.next:  cmp     r9, r8
        jae     .same
        mov     al, [rcx+r9]
        cmp     al, [rdx+r9]
        jne     .diff
        inc     r9
        jmp     .next
.same:  mov     eax, 1
        ret
.diff:  xor     eax, eax
        ret

; ----------------------------------------------------------------------
; out_cstr: adds the zero-terminated text at rcx to the output buffer.
; ----------------------------------------------------------------------
out_cstr:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        call    cstr_len                        ; keeps rcx
        mov     rdx, rax
        call    out_bytes
        leave
        ret

; ----------------------------------------------------------------------
; out_dec: adds the unsigned number rcx in decimal to the output buffer.
; ----------------------------------------------------------------------
out_dec:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        lea     r8, [dec_buf+24]                ; digits are made from the end
        mov     r9, r8
        mov     rax, rcx
        mov     ecx, 10
.next:  xor     edx, edx
        div     rcx                             ; rax = rax / 10, rdx = digit
        add     dl, '0'
        dec     r9
        mov     [r9], dl
        test    rax, rax
        jnz     .next
        mov     rcx, r9
        mov     rdx, r8
        sub     rdx, r9
        call    out_bytes
        leave
        ret

; ----------------------------------------------------------------------
; read_file: reads the whole file named by the zero-terminated text rcx.
; Returns rax = address of the bytes, rdx = number of bytes.
; Stops the program (exit code 2) if the file cannot be read.
; ----------------------------------------------------------------------
read_file:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 80
        mov     [rbp-8], rbx
        mov     [rbp-16], rsi
        mov     [rbp-24], rdi
        mov     rbx, rcx                        ; file name
        ; CreateFileA(name, GENERIC_READ, FILE_SHARE_READ, null,
        ;             OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, null)
        mov     edx, GENERIC_READ
        mov     r8d, FILE_SHARE_READ
        xor     r9d, r9d
        mov     qword [rsp+32], OPEN_EXISTING
        mov     qword [rsp+40], FILE_ATTRIBUTE_NORMAL
        mov     qword [rsp+48], 0
        call    [CreateFileA]
        cmp     rax, INVALID_HANDLE
        je      .fail
        mov     rsi, rax                        ; file handle
        mov     rcx, rsi
        lea     rdx, [file_size]
        call    [GetFileSizeEx]
        test    eax, eax
        jz      .fail
        mov     rcx, [file_size]
        inc     rcx                             ; at least one byte
        call    mem_alloc
        mov     rdi, rax                        ; the buffer
        ; ReadFile(handle, buffer, size, &count, null)
        mov     rcx, rsi
        mov     rdx, rdi
        mov     r8, [file_size]
        lea     r9, [io_count]
        mov     qword [rsp+32], 0
        call    [ReadFile]
        test    eax, eax
        jz      .fail
        mov     eax, dword [io_count]
        cmp     rax, [file_size]
        jne     .fail
        mov     rcx, rsi
        call    [CloseHandle]
        mov     rax, rdi
        mov     rdx, [file_size]
        mov     rbx, [rbp-8]
        mov     rsi, [rbp-16]
        mov     rdi, [rbp-24]
        leave
        ret
.fail:  mov     rcx, rbx
        lea     rdx, [msg_cannot_read]
        call    fail_file

; ----------------------------------------------------------------------
; err_begin: starts an error message. It writes out the normal output
; first, so the error comes after it, then reuses the buffer, and sends
; what does not fit in it to standard error.
; ----------------------------------------------------------------------
err_begin:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 32
        call    out_flush
        mov     rax, [stderr_handle]
        mov     [out_handle], rax
        leave
        ret

; ----------------------------------------------------------------------
; err_end: ends the error message with a line feed, writes it to
; standard error and stops the program with exit code ecx.
; ----------------------------------------------------------------------
err_end:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx                    ; exit code
        mov     cl, 10
        call    out_byte
        mov     rcx, [stderr_handle]
        mov     rdx, [out_buf]
        mov     r8, [out_len]
        call    write_handle
        mov     rcx, [rbp-8]
        call    [ExitProcess]

; ----------------------------------------------------------------------
; fatal: prints "joy0: " and the text rcx to standard error and stops
; with exit code 2. Used for problems that are not in the source.
; ----------------------------------------------------------------------
fatal:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        cmp     qword [out_buf], 0              ; no buffer yet: just stop
        je      .stop
        call    err_begin
        lea     rcx, [msg_joy0]
        call    out_cstr
        mov     rcx, [rbp-8]
        call    out_cstr
        mov     ecx, 2
        call    err_end
.stop:  mov     ecx, 2
        call    [ExitProcess]

; ----------------------------------------------------------------------
; fail_file: prints "<file>: error: <rdx>" to standard error and stops
; with exit code 2. rcx is the file name, rdx a text such as
; msg_cannot_read.
; ----------------------------------------------------------------------
fail_file:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        call    err_begin
        mov     rcx, [rbp-8]
        call    out_cstr
        mov     rcx, [rbp-16]
        call    out_cstr
        mov     ecx, 2
        call    err_end

; ----------------------------------------------------------------------
; fail_begin: starts a compile error message (joy0.md section 8):
; "<file>:<line>:<column>: error: ". rcx = line, rdx = column.
; The file is [cur_path]. The caller adds the text, then calls err_end
; with exit code 1.
; ----------------------------------------------------------------------
fail_begin:
        push    rbp
        mov     rbp, rsp
        sub     rsp, 48
        mov     [rbp-8], rcx
        mov     [rbp-16], rdx
        call    err_begin
        mov     rcx, [cur_path]
        call    out_cstr
        mov     cl, ':'
        call    out_byte
        mov     rcx, [rbp-8]
        call    out_dec
        mov     cl, ':'
        call    out_byte
        mov     rcx, [rbp-16]
        call    out_dec
        lea     rcx, [msg_error]
        call    out_cstr
        leave
        ret
