; linux.asm: makes a Linux program of the text that joy0 or joy1 writes, or
; of joy0.asm itself (docs/plan/bootstrap.md, "The chain on Linux x64").
;
;     fasm -d "PROGRAM='<file.asm>'" src/seed/linux.asm <output>
;
; That text is a Windows program: a header, sections, and an import table
; that names procedures of kernel32.dll. It stays as it is. This file
; includes it, and
;   - the macros below turn its header and its sections into those of an
;     ELF file;
;   - joy_linux_start, where Linux starts the program, reads the import
;     table and puts in each slot the address of a procedure of this file
;     with that name;
;   - those procedures do with Linux system calls what the chain uses of
;     the ones in kernel32.dll. Nothing else of kernel32.dll is here.
;
; A library "linux" also works. Its procedures are system calls, by their
; Linux names, and joy_start (src/joyc/sys_linux.joy).
;
; The procedures follow the Windows x64 convention, as their callers do:
; arguments in rcx, rdx, r8, r9 and from [rsp+40] on; rbx, rbp, rsi, rdi
; and r12 to r15 keep their values. A system call takes its number in rax
; and arguments in rdi, rsi, rdx, r10, r8, r9; it changes only rax, rcx and
; r11; a result from -4095 to -1 is an error.

format ELF64 executable 3
entry joy_linux_start

; joy0 and joy1 write one format line, one entry line and these three
; sections. The .idata line, "import data", also matches the pattern with
; =data, which makes one more segment, an empty one.
macro format line& { }

macro entry name { lx_entry = name }

macro section line& {
  match name =code rest, line \{ segment readable executable \}
  match name =data rest, line \{ segment readable writeable \}
  match name =import rest, line \{
    segment readable writeable
    lx_imports:
  \}
}

match file, PROGRAM { include file }

; System call numbers
SYS_read           = 0
SYS_write          = 1
SYS_close          = 3
SYS_fstat          = 5
SYS_mmap           = 9
SYS_mprotect       = 10
SYS_munmap         = 11
SYS_access         = 21
SYS_madvise        = 28
SYS_fork           = 57
SYS_execve         = 59
SYS_wait4          = 61
SYS_getcwd         = 79
SYS_mkdir          = 83
SYS_readlink       = 89
SYS_chmod          = 90
SYS_getrlimit      = 97
SYS_setrlimit      = 160
SYS_getdents64     = 217
SYS_clock_gettime  = 228
SYS_exit_group     = 231
SYS_openat         = 257

EINTR              = 4
AT_FDCWD           = -100
O_CREATE           = 80241h     ; O_WRONLY, O_CREAT, O_TRUNC, O_CLOEXEC
O_READ             = 80000h     ; O_RDONLY, O_CLOEXEC
O_FOLDER           = 90000h     ; O_RDONLY, O_DIRECTORY, O_CLOEXEC
MAP_NEW            = 4022h      ; MAP_PRIVATE, MAP_ANONYMOUS, MAP_NORESERVE

LX_PAGE = 4096
LX_PATH = 8192                  ; the longest path, with its 0 byte
LX_PROCESS = 32                 ; bit of a handle that is a process, not a file

; A folder listing (FindFirstFileA): one block of memory.
LXD_FILE   = 0                  ; the open folder
LXD_POS    = 8                  ; the next entry in LXD_DATA
LXD_END    = 16                 ; bytes in LXD_DATA
LXD_ENDING = 24                 ; the address of the text after the '*'
LXD_NAME   = 32                 ; a copy of the pattern
LXD_DATA   = LXD_NAME + LX_PATH ; what getdents64 gives
LXD_ROOM   = 32768
LXD_SIZE   = LXD_DATA + LXD_ROOM

segment readable executable

; ----------------------------------------------------------------------
; joy_linux_start: Linux starts the program here. [rsp] is the number of
; words of the command line, then come their addresses and a 0, then those
; of the environment and a 0.
; ----------------------------------------------------------------------
joy_linux_start:
        mov     [lx_start], rsp
        and     rsp, -16
        call    lx_fill_imports
        call    lx_make_line
        push    0                               ; as after a call: rsp + 8 is
        jmp     lx_entry                        ; a multiple of 16

; ----------------------------------------------------------------------
; lx_fill_imports: puts addresses in the import table. The table has one
; entry of 20 bytes per library, with the slots at +16, and one of zeros at
; the end. A slot has the place of a 2-byte number and a name. The last
; slot of a library is 0. Places count from lx_base, as in the .exe.
; ----------------------------------------------------------------------
lx_base = lx_imports - rva lx_imports

lx_fill_imports:
        push    rbx
        push    rsi
        push    rdi
        lea     rbx, [lx_imports]
.library:
        mov     esi, [rbx+16]
        test    esi, esi
        jz      .done
        add     rsi, lx_base
.slot:  mov     rcx, [rsi]
        test    rcx, rcx
        jz      .next
        add     rcx, lx_base + 2
        call    lx_find
        mov     [rsi], rax
        add     rsi, 8
        jmp     .slot
.next:  add     rbx, 20
        jmp     .library
.done:  pop     rdi
        pop     rsi
        pop     rbx
        ret

; ----------------------------------------------------------------------
; lx_find: returns rax = the address of the procedure with the name at rcx,
; or lx_missing, which stops the program when it is called.
; ----------------------------------------------------------------------
lx_find:
        lea     r8, [lx_procedures]
.next:  mov     rdx, [r8]
        test    rdx, rdx
        jz      .none
        call    lx_same
        je      .found
        add     r8, 16
        jmp     .next
.found: mov     rax, [r8+8]
        ret
.none:  lea     rax, [lx_missing]
        ret

; lx_same: compares the texts at rcx and rdx. Returns the flag e (equal).
; Changes rax and r9.
lx_same:
        xor     r9d, r9d
.next:  mov     al, [rcx+r9]
        cmp     al, [rdx+r9]
        jne     .done
        inc     r9
        test    al, al
        jnz     .next
.done:  ret

lx_missing:
        lea     rsi, [lx_missing_text]
        mov     edx, lx_missing_size
        ; and on into lx_stop

; lx_stop: writes the edx bytes at rsi to standard error and ends the
; program with exit code 2.
lx_stop:
        mov     edi, 2
        mov     eax, SYS_write
        syscall
        mov     ecx, 2
        jmp     ExitProcess_

; ----------------------------------------------------------------------
; lx_make_line: makes the command line that GetCommandLineA gives: each
; word in quotes, with a space between two. The programs of the chain take
; a '"' as the start or end of a quoted part, so a word cannot have one:
; the program stops.
; ----------------------------------------------------------------------
lx_make_line:
        push    rsi
        push    rdi
        mov     rsi, [lx_start]
        xor     ecx, ecx                        ; the size: 4 for each word,
.word:  add     rsi, 8                          ; and its bytes
        mov     rdx, [rsi]
        test    rdx, rdx
        jz      .sized
        add     rcx, 4
.byte:  cmp     byte [rdx], 0
        je      .word
        cmp     byte [rdx], '"'
        je      .quote
        inc     rcx
        inc     rdx
        jmp     .byte
.quote: lea     rsi, [lx_quote_text]
        mov     edx, lx_quote_size
        jmp     lx_stop
.sized: inc     rcx
        call    lx_memory
        test    rax, rax
        jz      lx_no_memory
        mov     [lx_line], rax
        mov     rdi, rax
        mov     rsi, [lx_start]
.next:  add     rsi, 8
        mov     rdx, [rsi]
        test    rdx, rdx
        jz      .done
        cmp     rdi, [lx_line]
        je      .open
        mov     byte [rdi], ' '
        inc     rdi
.open:  mov     byte [rdi], '"'
        inc     rdi
.copy:  mov     al, [rdx]
        test    al, al
        jz      .close
        mov     [rdi], al
        inc     rdi
        inc     rdx
        jmp     .copy
.close: mov     byte [rdi], '"'
        inc     rdi
        jmp     .next
.done:  pop     rdi                             ; the memory has a 0 at the end
        pop     rsi
        ret

lx_no_memory:
        mov     ecx, 2
        jmp     ExitProcess_

; ----------------------------------------------------------------------
; lx_memory: returns rax = rcx bytes of new memory, zeros, or 0, also when
; rcx is 0 or negative. The page before them has the size, for VirtualFree.
; ----------------------------------------------------------------------
lx_memory:
        push    rbx
        push    rsi
        push    rdi
        test    rcx, rcx
        jle     .none
        lea     rbx, [rcx+LX_PAGE]
        xor     edi, edi                        ; any address
        mov     rsi, rbx
        mov     edx, 3                          ; PROT_READ, PROT_WRITE
        mov     r10d, MAP_NEW
        mov     r8, -1                          ; no file
        xor     r9d, r9d
        mov     eax, SYS_mmap
        syscall
        cmp     rax, -4095
        jae     .none
        mov     [rax], rbx
        add     rax, LX_PAGE
        jmp     .done
.none:  xor     eax, eax
.done:  pop     rdi
        pop     rsi
        pop     rbx
        ret

; ----------------------------------------------------------------------
; Memory and the end of the program
; ----------------------------------------------------------------------

; VirtualAlloc(address, size, kind, protect). The chain asks for new memory
; that it can use at once: address is 0, kind is commit and reserve.
VirtualAlloc_:
        test    rcx, rcx
        jnz     .none
        mov     rcx, rdx
        jmp     lx_memory
.none:  xor     eax, eax
        ret

; VirtualFree(address, size, kind). Gives back all of a VirtualAlloc.
VirtualFree_:
        push    rsi
        push    rdi
        lea     rdi, [rcx-LX_PAGE]
        mov     rsi, [rdi]
        mov     eax, SYS_munmap
        syscall
        test    rax, rax
        sete    al
        movzx   eax, al
        pop     rdi
        pop     rsi
        ret

; ExitProcess(code): Linux keeps the low 8 bits of code.
ExitProcess_:
        mov     edi, ecx
        mov     eax, SYS_exit_group
        syscall

; GetCommandLineA()
GetCommandLineA_:
        mov     rax, [lx_line]
        ret

; GetVersion(): 0, which no Windows gives. bootstrap/chain.joy asks it.
GetVersion_:
        xor     eax, eax
        ret

; ----------------------------------------------------------------------
; Files. A handle is a file number.
; ----------------------------------------------------------------------

; GetStdHandle(which): -10, -11, -12 are the files 0, 1, 2.
GetStdHandle_:
        mov     eax, -10
        sub     eax, ecx
        ret

; WriteFile(file, bytes, count, done, 0): writes all count bytes. Stores
; how many it wrote at done. Returns 0 on an error, but a write to a pipe
; that nobody reads ends the program (SIGPIPE).
WriteFile_:
        push    rbx
        push    rsi
        push    rdi
        mov     rdi, rcx
        mov     rsi, rdx
        mov     ebx, r8d                        ; how many are left
        mov     dword [r9], 0
.next:  test    ebx, ebx
        jz      .all
        mov     edx, ebx
        mov     eax, SYS_write
        syscall
        cmp     rax, -EINTR
        je      .next
        test    rax, rax
        jle     .error
        add     [r9], eax
        add     rsi, rax
        sub     ebx, eax
        jmp     .next
.all:   mov     eax, 1
        jmp     .done
.error: xor     eax, eax
.done:  pop     rdi
        pop     rsi
        pop     rbx
        ret

; ReadFile(file, bytes, count, done, 0): reads up to count bytes. Stores
; how many at done, 0 at the end of the file. Returns 0 on an error.
ReadFile_:
        push    rsi
        push    rdi
        mov     rdi, rcx
        mov     rsi, rdx
        mov     edx, r8d
        mov     dword [r9], 0
.again: mov     eax, SYS_read
        syscall
        cmp     rax, -EINTR
        je      .again
        test    rax, rax
        js      .error
        mov     [r9], eax
        mov     eax, 1
        jmp     .done
.error: xor     eax, eax
.done:  pop     rdi
        pop     rsi
        ret

; CreateFileA(path, access, share, 0, how, flags, 0): opens the file to
; read it, or with CREATE_ALWAYS (2) as how a new or emptied file to write
; it. Returns -1 on an error. A folder opens too, unlike on Windows;
; GetFileSizeEx gives the error for it.
CreateFileA_:
        mov     r8d, O_READ
        cmp     dword [rsp+40], 2
        jne     lx_open
        mov     r8d, O_CREATE
        ; and on into lx_open

; lx_open: opens the path rcx with the flags r8d. Returns rax = the file,
; or -1.
lx_open:
        push    rsi
        push    rdi
        mov     edi, AT_FDCWD
        mov     rsi, rcx
        mov     edx, r8d
        mov     r10d, 666o                      ; the rights of a new file
        mov     eax, SYS_openat
        syscall
        test    rax, rax
        jns     .done
        mov     rax, -1
.done:  pop     rdi
        pop     rsi
        ret

; CloseHandle(handle): a file, or a process, which needs nothing. -1 counts
; as a process.
CloseHandle_:
        bt      rcx, LX_PROCESS
        jc      .good
        push    rsi
        push    rdi
        mov     rdi, rcx
        mov     eax, SYS_close
        syscall
        pop     rdi
        pop     rsi
        test    rax, rax
        jz      .good
        xor     eax, eax
        ret
.good:  mov     eax, 1
        ret

; GetFileSizeEx(file, size): stores the size of the file, 8 bytes. Returns
; 0 on an error and for a folder.
GetFileSizeEx_:
        push    rsi
        push    rdi
        sub     rsp, 144                        ; struct stat
        mov     rdi, rcx
        mov     rsi, rsp
        mov     r8, rdx
        mov     eax, SYS_fstat
        syscall
        test    rax, rax
        jnz     .error
        mov     eax, [rsp+24]                   ; st_mode
        and     eax, 0F000h                     ; S_IFMT, the kind of file
        cmp     eax, 4000h                      ; S_IFDIR
        je      .error
        mov     rax, [rsp+48]                   ; st_size
        mov     [r8], rax
        mov     eax, 1
        jmp     .done
.error: xor     eax, eax
.done:  add     rsp, 144
        pop     rdi
        pop     rsi
        ret

; CreateDirectoryA(path, 0)
CreateDirectoryA_:
        push    rsi
        push    rdi
        mov     rdi, rcx
        mov     esi, 777o
        mov     eax, SYS_mkdir
        syscall
        test    rax, rax
        sete    al
        movzx   eax, al
        pop     rdi
        pop     rsi
        ret

; ----------------------------------------------------------------------
; GetFullPathNameA(path, size, full, 0): writes the full path to full: the
; current folder in front when it has no '/' there, with its "." and ".."
; parts worked out by their text. Returns its length, or 0 on an error. A
; '/' at the end stays. A path too long for full is an error here, and an
; empty path is the current folder.
; ----------------------------------------------------------------------
GetFullPathNameA_:
        push    rbx
        push    rsi
        push    rdi
        mov     ebx, edx
        mov     rdx, rcx
        lea     rdi, [lx_path]
        cmp     byte [rdx], '/'
        je      .copy
        push    rdx
        mov     esi, LX_PATH / 2
        mov     eax, SYS_getcwd
        syscall
        pop     rdx
        test    rax, rax
        jle     .error
        cmp     byte [lx_path], '/'             ; "(unreachable)" is possible
        jne     .error
        lea     rdi, [lx_path+rax]              ; just after its 0 byte
        mov     byte [rdi-1], '/'
.copy:  lea     rcx, [lx_path+LX_PATH]
.byte:  cmp     rdi, rcx
        je      .error
        mov     al, [rdx]
        mov     [rdi], al
        inc     rdx
        inc     rdi
        test    al, al
        jnz     .byte

        ; Works in place: rsi reads a part, rdi is the end of the result,
        ; which never passes rsi. The result so far has no '/' at its end.
        lea     rsi, [lx_path]
        mov     rdi, rsi
.part:  cmp     byte [rsi], '/'
        jne     .name
        inc     rsi
        jmp     .part
.name:  cmp     byte [rsi], 0
        je      .end
        cmp     byte [rsi], '.'
        jne     .keep
        cmp     byte [rsi+1], '/'               ; "."
        je      .skip1
        cmp     byte [rsi+1], 0
        je      .skip1
        cmp     byte [rsi+1], '.'
        jne     .keep
        cmp     byte [rsi+2], '/'               ; ".."
        je      .up
        cmp     byte [rsi+2], 0
        jne     .keep
.up:    add     rsi, 2
        lea     rax, [lx_path]
.back:  cmp     rdi, rax
        je      .part
        dec     rdi
        cmp     byte [rdi], '/'
        jne     .back
        jmp     .part
.skip1: inc     rsi
        jmp     .part
.keep:  mov     byte [rdi], '/'
        inc     rdi
.char:  mov     al, [rsi]
        test    al, al
        jz      .end
        cmp     al, '/'
        je      .part
        mov     [rdi], al
        inc     rsi
        inc     rdi
        jmp     .char

.end:   lea     rax, [lx_path]
        cmp     rdi, rax                        ; nothing left is "/"
        je      .slash
        cmp     byte [rsi-1], '/'
        jne     .give
.slash: mov     byte [rdi], '/'
        inc     rdi
.give:  mov     byte [rdi], 0
        sub     rdi, rax                        ; the length
        cmp     rdi, rbx
        jae     .error
        lea     rcx, [rdi+1]
        mov     rdx, rdi
        mov     rsi, rax
        mov     rdi, r8
        rep     movsb
        mov     rax, rdx
        jmp     .done
.error: xor     eax, eax
.done:  pop     rdi
        pop     rsi
        pop     rbx
        ret

; ----------------------------------------------------------------------
; Folders. The found data has what the chain reads of WIN32_FIND_DATAA: the
; attributes at +0 (10h a folder, 80h anything else, also a link) and the
; name at +44.
; ----------------------------------------------------------------------

; FindFirstFileA(pattern, found): pattern is "<folder>/*<ending>", cut at
; its last '*'. Finds the first name with that ending. Returns the listing,
; or -1.
FindFirstFileA_:
        push    rbx
        push    rsi
        push    rdi
        push    rdx
        mov     rsi, rcx
        mov     ecx, LXD_SIZE
        call    lx_memory
        mov     rbx, rax
        test    rax, rax
        jz      .none
        lea     rdi, [rbx+LXD_NAME]
        lea     rcx, [rdi+LX_PATH]
.byte:  cmp     rdi, rcx
        je      .free
        mov     al, [rsi]
        mov     [rdi], al
        inc     rsi
        inc     rdi
        cmp     al, '*'
        jne     .plain
        mov     [rbx+LXD_ENDING], rdi
.plain: test    al, al
        jnz     .byte
        mov     rax, [rbx+LXD_ENDING]
        test    rax, rax
        jz      .free
        mov     byte [rax-1], 0                 ; ends the name of the folder
        lea     rcx, [rbx+LXD_NAME]
        mov     r8d, O_FOLDER
        call    lx_open
        cmp     rax, -1
        je      .free
        mov     [rbx+LXD_FILE], rax
        mov     rcx, rbx
        mov     rdx, [rsp]
        call    FindNextFileA_
        test    eax, eax
        mov     rax, rbx
        jnz     .done
        mov     rcx, rbx
        call    FindClose_
        jmp     .none
.free:  mov     rcx, rbx
        call    VirtualFree_
.none:  mov     rax, -1
.done:  pop     rdx
        pop     rdi
        pop     rsi
        pop     rbx
        ret

; FindNextFileA(listing, found): returns 0 when there are no more names, or
; when the folder cannot be read further.
FindNextFileA_:
        push    rbx
        push    rsi
        push    rdi
        mov     rbx, rcx
        mov     r8, rdx
.entry: mov     rsi, [rbx+LXD_POS]
        cmp     rsi, [rbx+LXD_END]
        jb      .have
        mov     rdi, [rbx+LXD_FILE]
        lea     rsi, [rbx+LXD_DATA]
        mov     edx, LXD_ROOM
        mov     eax, SYS_getdents64
        syscall
        test    rax, rax
        jle     .none
        mov     [rbx+LXD_END], rax
        mov     qword [rbx+LXD_POS], 0
        xor     esi, esi
.have:  lea     rsi, [rbx+rsi+LXD_DATA]         ; a struct linux_dirent64
        movzx   eax, word [rsi+16]              ; its size
        add     [rbx+LXD_POS], rax
        mov     dword [r8], 80h
        cmp     byte [rsi+18], 4                ; DT_DIR
        jne     .file
        mov     dword [r8], 10h
.file:  add     rsi, 19                         ; its name

        ; Copy the name, 259 bytes at most, then compare its end.
        lea     rdi, [r8+44]
        xor     ecx, ecx
.copy:  cmp     ecx, 260
        je      .entry
        mov     al, [rsi+rcx]
        mov     [rdi+rcx], al
        inc     ecx
        test    al, al
        jnz     .copy
        mov     rdx, [rbx+LXD_ENDING]
        xor     eax, eax
.count: inc     eax                             ; the ending with its 0 byte
        cmp     byte [rdx+rax-1], 0
        jne     .count
        sub     ecx, eax
        jb      .entry
        add     rcx, rdi
        call    lx_same
        jne     .entry
        mov     eax, 1
        jmp     .done
.none:  xor     eax, eax
.done:  pop     rdi
        pop     rsi
        pop     rbx
        ret

; FindClose(listing)
FindClose_:
        push    rcx
        mov     rcx, [rcx+LXD_FILE]
        call    CloseHandle_
        pop     rcx
        jmp     VirtualFree_

; ----------------------------------------------------------------------
; Processes, one at a time. A handle is the process number with the bit
; LX_PROCESS.
; ----------------------------------------------------------------------

; CreateProcessA(program, line, 0, 0, 1, 0, 0, 0, start, info): starts
; program with the words of line. Stores the handle at info. Returns 0 on an
; error; if only execve fails, the exit code of the process is 127.
CreateProcessA_:
        push    rbx
        push    rsi
        push    rdi
        push    r12
        mov     rbx, rcx
        mov     r12, rdx
        mov     rdi, rcx
        mov     esi, 1                          ; X_OK
        mov     eax, SYS_access
        syscall
        test    rax, rax
        jnz     .error
        mov     rcx, r12
        call    lx_split
        test    rax, rax
        jz      .error
        mov     rsi, rax
        mov     eax, SYS_fork
        syscall
        test    rax, rax
        js      .error
        jz      .child
        bts     rax, LX_PROCESS
        mov     rdx, [rsp+32+80]                ; info
        mov     [rdx], rax
        mov     [rdx+8], rax
        mov     eax, 1
        jmp     .done
.child: mov     rdi, rbx
        mov     rdx, [lx_start]                 ; the environment
        mov     rax, [rdx]
        lea     rdx, [rdx+rax*8+16]
        mov     eax, SYS_execve
        syscall
        mov     ecx, 127
        jmp     ExitProcess_
.error: xor     eax, eax
.done:  pop     r12
        pop     rdi
        pop     rsi
        pop     rbx
        ret

; lx_split: splits the line rcx into words, as joy0 does
; (split_command_line). Returns rax = the list of their addresses with a 0
; at its end, or 0.
lx_split:
        push    rbx
        push    rsi
        push    rdi
        mov     rsi, rcx
        xor     ecx, ecx
.size:  inc     rcx                             ; the line with its 0 byte
        cmp     byte [rsi+rcx-1], 0
        jne     .size
        lea     rbx, [rcx*8+8]                  ; the list, then the words
        lea     rcx, [rcx*8+rcx+16]
        call    lx_memory
        test    rax, rax
        jz      .done
        lea     rdi, [rax+rbx]
        mov     rdx, rax                        ; where the next address goes
.space: mov     cl, [rsi]
        inc     rsi
        cmp     cl, ' '
        je      .space
        cmp     cl, 9
        je      .space
        test    cl, cl
        jz      .done
        mov     [rdx], rdi
        add     rdx, 8
        xor     ebx, ebx                        ; 1 in a quoted part
.byte:  cmp     cl, '"'
        jne     .plain
        xor     ebx, 1
        jmp     .next
.plain: mov     [rdi], cl
        inc     rdi
.next:  mov     cl, [rsi]
        test    cl, cl
        jz      .end
        inc     rsi
        test    ebx, ebx
        jnz     .byte
        cmp     cl, ' '
        je      .end
        cmp     cl, 9
        jne     .byte
.end:   mov     byte [rdi], 0
        inc     rdi
        jmp     .space
.done:  pop     rdi
        pop     rsi
        pop     rbx
        ret

; WaitForSingleObject(process, time): waits until the process ends, whatever
; time is, and keeps its exit code, 128 and the signal when a signal ended
; it. When Linux cannot tell how it ended, the exit code and the result are
; -1.
WaitForSingleObject_:
        push    rsi
        push    rdi
        mov     edi, ecx                        ; without the bit LX_PROCESS
        lea     rsi, [lx_status]
        xor     edx, edx
        xor     r10d, r10d
.again: mov     eax, SYS_wait4
        syscall
        cmp     rax, -EINTR
        je      .again
        test    rax, rax
        js      .unknown
        mov     eax, [lx_status]
        mov     ecx, eax
        and     ecx, 7Fh
        jnz     .signal
        shr     eax, 8
        and     eax, 0FFh
        jmp     .keep
.signal:
        lea     eax, [rcx+128]
.keep:  mov     [lx_exit_code], eax
        xor     eax, eax
        jmp     .done
.unknown:
        mov     eax, -1
        mov     [lx_exit_code], eax
.done:  pop     rdi
        pop     rsi
        ret

; GetExitCodeProcess(process, code): that of the last process waited for.
GetExitCodeProcess_:
        mov     eax, [lx_exit_code]
        mov     [rdx], eax
        mov     eax, 1
        ret

; ----------------------------------------------------------------------
; The library "linux"
; ----------------------------------------------------------------------

; joy_start(): what Linux put on the stack (joy_linux_start).
joy_start_:
        mov     rax, [lx_start]
        ret

; lx_call: does the system call eax with up to six arguments.
lx_call:
        push    rsi
        push    rdi
        mov     rdi, rcx
        mov     rsi, rdx
        mov     rdx, r8
        mov     r10, r9
        mov     r8, [rsp+16+40]
        mov     r9, [rsp+16+48]
        syscall
        pop     rdi
        pop     rsi
        ret

macro lx_system [name] {
name#_: mov     eax, SYS_#name
        jmp     lx_call
}
lx_system read, write, close, fstat, mmap, mprotect, munmap, access, madvise
lx_system fork, execve, wait4, getcwd, readlink, chmod, getrlimit, setrlimit
lx_system getdents64, clock_gettime, exit_group, openat

segment readable writeable

; Every procedure of this file that a program can name: the address of its
; name, and its address.
macro lx_names [name] {
  forward
    local text
        dq text, name#_
  common
        dq 0
  forward
    text db `name, 0
}
align 8
lx_procedures:
lx_names VirtualAlloc, VirtualFree, ExitProcess, GetCommandLineA, GetVersion,\
         GetStdHandle, WriteFile, ReadFile, CreateFileA, CloseHandle,\
         GetFileSizeEx, CreateDirectoryA, GetFullPathNameA, FindFirstFileA,\
         FindNextFileA, FindClose, CreateProcessA, WaitForSingleObject,\
         GetExitCodeProcess, joy_start,\
         read, write, close, fstat, mmap, mprotect, munmap, access, madvise,\
         fork, execve, wait4, getcwd, readlink, chmod, getrlimit, setrlimit,\
         getdents64, clock_gettime, exit_group, openat

lx_missing_text db 'error: the program calls a procedure that '
                db 'src/seed/linux.asm does not have', 10
lx_missing_size = $ - lx_missing_text
lx_quote_text   db 'error: a word of the command line has a "', 10
lx_quote_size   = $ - lx_quote_text

align 8
lx_start        dq 0            ; the stack as Linux made it
lx_line         dq 0            ; the command line
lx_status       dd 0            ; from wait4
lx_exit_code    dd -1
lx_path         rb LX_PATH      ; for GetFullPathNameA
