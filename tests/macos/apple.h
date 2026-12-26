// Apple's constants and struct layouts (macOS arm64) that loader.c needs.
// The values were compared with Apple's own headers.
#ifndef APPLE_H
#define APPLE_H
#include <stdint.h>

#define A_ERRNOS(X) \
  X(EPERM, 1) X(ENOENT, 2) X(ESRCH, 3) X(EINTR, 4) X(EIO, 5) X(ENXIO, 6) X(E2BIG, 7) \
  X(ENOEXEC, 8) X(EBADF, 9) X(ECHILD, 10) X(EDEADLK, 11) X(ENOMEM, 12) X(EACCES, 13) \
  X(EFAULT, 14) X(ENOTBLK, 15) X(EBUSY, 16) X(EEXIST, 17) X(EXDEV, 18) X(ENODEV, 19) \
  X(ENOTDIR, 20) X(EISDIR, 21) X(EINVAL, 22) X(ENFILE, 23) X(EMFILE, 24) X(ENOTTY, 25) \
  X(ETXTBSY, 26) X(EFBIG, 27) X(ENOSPC, 28) X(ESPIPE, 29) X(EROFS, 30) X(EMLINK, 31) \
  X(EPIPE, 32) X(EDOM, 33) X(ERANGE, 34) X(EAGAIN, 35) X(EINPROGRESS, 36) X(EALREADY, 37) \
  X(ENOTSOCK, 38) X(EDESTADDRREQ, 39) X(EMSGSIZE, 40) X(EPROTOTYPE, 41) X(ENOPROTOOPT, 42) \
  X(EPROTONOSUPPORT, 43) X(ESOCKTNOSUPPORT, 44) X(ENOTSUP, 45) X(EPFNOSUPPORT, 46) \
  X(EAFNOSUPPORT, 47) X(EADDRINUSE, 48) X(EADDRNOTAVAIL, 49) X(ENETDOWN, 50) \
  X(ENETUNREACH, 51) X(ENETRESET, 52) X(ECONNABORTED, 53) X(ECONNRESET, 54) X(ENOBUFS, 55) \
  X(EISCONN, 56) X(ENOTCONN, 57) X(ESHUTDOWN, 58) X(ETOOMANYREFS, 59) X(ETIMEDOUT, 60) \
  X(ECONNREFUSED, 61) X(ELOOP, 62) X(ENAMETOOLONG, 63) X(EHOSTDOWN, 64) X(EHOSTUNREACH, 65) \
  X(ENOTEMPTY, 66) X(EUSERS, 68) X(EDQUOT, 69) X(ESTALE, 70) X(EREMOTE, 71) X(ENOLCK, 77) \
  X(ENOSYS, 78) X(EOVERFLOW, 84) X(ECANCELED, 89) X(EIDRM, 90) X(ENOMSG, 91) X(EILSEQ, 92) \
  X(EBADMSG, 94) X(EMULTIHOP, 95) X(ENODATA, 96) X(ENOLINK, 97) X(ENOSR, 98) X(ENOSTR, 99) \
  X(EPROTO, 100) X(ETIME, 101) X(ENOTRECOVERABLE, 104) X(EOWNERDEAD, 105)

// Signals that Linux also has under the same name.
#define A_SIGNALS(X) \
  X(SIGHUP, 1) X(SIGINT, 2) X(SIGQUIT, 3) X(SIGILL, 4) X(SIGTRAP, 5) X(SIGABRT, 6) \
  X(SIGFPE, 8) X(SIGKILL, 9) X(SIGBUS, 10) X(SIGSEGV, 11) X(SIGSYS, 12) X(SIGPIPE, 13) \
  X(SIGALRM, 14) X(SIGTERM, 15) X(SIGURG, 16) X(SIGSTOP, 17) X(SIGTSTP, 18) X(SIGCONT, 19) \
  X(SIGCHLD, 20) X(SIGTTIN, 21) X(SIGTTOU, 22) X(SIGIO, 23) X(SIGXCPU, 24) X(SIGXFSZ, 25) \
  X(SIGVTALRM, 26) X(SIGPROF, 27) X(SIGWINCH, 28) X(SIGUSR1, 30) X(SIGUSR2, 31)

#define A_CONSTS(X) \
  X(SIGEMT, 7) X(SIGINFO, 29) \
  X(SA_ONSTACK, 1) X(SA_RESTART, 2) X(SA_RESETHAND, 4) X(SA_NOCLDSTOP, 8) X(SA_NODEFER, 0x10) \
  X(SA_NOCLDWAIT, 0x20) X(SA_SIGINFO, 0x40) X(SIG_BLOCK, 1) X(SIG_UNBLOCK, 2) X(SIG_SETMASK, 3) \
  X(SS_ONSTACK, 1) X(SS_DISABLE, 4) X(SI_USER, 0x10001) \
  X(ILL_ILLTRP, 2) X(FPE_NOOP, 0) X(SEGV_ACCERR, 2) X(BUS_ADRALN, 1) \
  X(CLD_EXITED, 1) X(CLD_KILLED, 2) X(CLD_DUMPED, 3) X(CLD_TRAPPED, 4) X(CLD_STOPPED, 5) X(CLD_CONTINUED, 6) \
  X(O_ACCMODE, 3) X(O_NONBLOCK, 4) X(O_APPEND, 8) X(O_SHLOCK, 0x10) X(O_EXLOCK, 0x20) X(O_ASYNC, 0x40) \
  X(O_SYNC, 0x80) X(O_NOFOLLOW, 0x100) X(O_CREAT, 0x200) X(O_TRUNC, 0x400) X(O_EXCL, 0x800) \
  X(O_EVTONLY, 0x8000) X(O_NOCTTY, 0x20000) X(O_DIRECTORY, 0x100000) X(O_SYMLINK, 0x200000) \
  X(O_DSYNC, 0x400000) X(O_CLOEXEC, 0x1000000) X(O_NOFOLLOW_ANY, 0x20000000) \
  X(AT_FDCWD, -2) X(AT_SYMLINK_NOFOLLOW, 0x20) \
  X(F_DUPFD, 0) X(F_GETFD, 1) X(F_SETFD, 2) X(F_GETFL, 3) X(F_SETFL, 4) X(F_GETOWN, 5) X(F_SETOWN, 6) \
  X(F_GETLK, 7) X(F_SETLK, 8) X(F_SETLKW, 9) X(F_PREALLOCATE, 42) X(F_RDADVISE, 44) X(F_RDAHEAD, 45) \
  X(F_NOCACHE, 48) X(F_GETPATH, 50) X(F_FULLFSYNC, 51) X(F_DUPFD_CLOEXEC, 67) X(F_BARRIERFSYNC, 85) \
  X(F_RDLCK, 1) X(F_UNLCK, 2) X(F_WRLCK, 3) X(SEEK_HOLE, 3) X(SEEK_DATA, 4) \
  X(PROT_READ, 1) X(PROT_WRITE, 2) X(PROT_EXEC, 4) \
  X(MAP_SHARED, 1) X(MAP_PRIVATE, 2) X(MAP_FIXED, 0x10) X(MAP_JIT, 0x800) X(MAP_ANON, 0x1000) \
  X(MAP_NORESERVE, 0x40) X(MAP_NOEXTEND, 0x100) X(MAP_HASSEMAPHORE, 0x200) X(MAP_NOCACHE, 0x400) \
  X(MADV_ZERO, 11) \
  X(WNOHANG, 1) X(WUNTRACED, 2) X(WEXITED, 4) X(WSTOPPED, 8) X(WCONTINUED, 0x10) X(WNOWAIT, 0x20) \
  X(P_ALL, 0) X(P_PID, 1) X(P_PGID, 2) \
  X(RLIMIT_CPU, 0) X(RLIMIT_FSIZE, 1) X(RLIMIT_DATA, 2) X(RLIMIT_STACK, 3) X(RLIMIT_CORE, 4) \
  X(RLIMIT_AS, 5) X(RLIMIT_MEMLOCK, 6) X(RLIMIT_NPROC, 7) X(RLIMIT_NOFILE, 8) \
  X(RLIM_INFINITY, 0x7fffffffffffffff) \
  X(POLLIN, 1) X(POLLPRI, 2) X(POLLOUT, 4) X(POLLERR, 8) X(POLLHUP, 0x10) X(POLLNVAL, 0x20) \
  X(POLLRDNORM, 0x40) X(POLLRDBAND, 0x80) X(POLLWRBAND, 0x100) \
  X(AF_INET6, 30) X(SOL_SOCKET, 0xffff) X(SO_REUSEADDR, 4) X(SO_KEEPALIVE, 8) X(SO_BROADCAST, 0x20) \
  X(SO_ERROR, 0x1007) X(SO_NOSIGPIPE, 0x1022) X(IPV6_V6ONLY, 27) X(EAI_AGAIN, 2) X(EAI_FAIL, 4) X(EAI_NODATA, 7) X(EAI_NONAME, 8) \
  X(_SC_ARG_MAX, 1) X(_SC_CLK_TCK, 3) X(_SC_OPEN_MAX, 5) X(_SC_PAGESIZE, 29) \
  X(_SC_NPROCESSORS_CONF, 57) X(_SC_NPROCESSORS_ONLN, 58) X(_SC_PHYS_PAGES, 200) \
  X(CLOCK_REALTIME, 0) X(CLOCK_MONOTONIC, 6) X(CLOCK_MONOTONIC_RAW, 4) X(CLOCK_MONOTONIC_RAW_APPROX, 5) \
  X(CLOCK_UPTIME_RAW, 8) X(CLOCK_UPTIME_RAW_APPROX, 9) X(CLOCK_PROCESS_CPUTIME_ID, 12) X(CLOCK_THREAD_CPUTIME_ID, 16) \
  X(POSIX_SPAWN_SETPGROUP, 2) X(POSIX_SPAWN_SETEXEC, 0x40) X(POSIX_SPAWN_SETSID, 0x400) \
  X(POSIX_SPAWN_CLOEXEC_DEFAULT, 0x4000) \
  X(RTLD_NOLOAD, 0x10) X(PTHREAD_STACK_MIN, 16384) \
  X(_PTHREAD_MUTEX_SIG_init, 0x32AAABA7) X(_PTHREAD_ERRORCHECK_MUTEX_SIG_init, 0x32AAABA1) \
  X(_PTHREAD_RECURSIVE_MUTEX_SIG_init, 0x32AAABA2) X(_PTHREAD_ONCE_SIG_init, 0x30B1BCBA) \
  X(MH_MAGIC_64, 0xfeedfacf) X(MH_EXECUTE, 2) X(MH_DYLIB, 6) X(MH_BUNDLE, 8) X(MH_DYLDLINK, 4) \
  X(MH_PIE, 0x200000) X(CPU_TYPE_ARM64, 0x100000c) \
  X(LC_SYMTAB, 2) X(LC_DYSYMTAB, 0xb) X(LC_LOAD_DYLIB, 0xc) X(LC_ID_DYLIB, 0xd) X(LC_LOAD_DYLINKER, 0xe) \
  X(LC_LOAD_WEAK_DYLIB, 0x80000018) X(LC_SEGMENT_64, 0x19) X(LC_UUID, 0x1b) X(LC_RPATH, 0x8000001c) \
  X(LC_CODE_SIGNATURE, 0x1d) X(LC_REEXPORT_DYLIB, 0x8000001f) X(LC_DYLD_INFO, 0x22) \
  X(LC_DYLD_INFO_ONLY, 0x80000022) X(LC_LOAD_UPWARD_DYLIB, 0x80000023) X(LC_FUNCTION_STARTS, 0x26) \
  X(LC_MAIN, 0x80000028) X(LC_DATA_IN_CODE, 0x29) X(LC_BUILD_VERSION, 0x32) \
  X(LC_DYLD_EXPORTS_TRIE, 0x80000033) X(LC_DYLD_CHAINED_FIXUPS, 0x80000034) X(LC_REQ_DYLD, 0x80000000) \
  X(SG_READ_ONLY, 0x10) X(PLATFORM_MACOS, 1) \
  X(SECTION_TYPE, 0xff) X(S_MOD_INIT_FUNC_POINTERS, 9) X(S_INIT_FUNC_OFFSETS, 0x16) \
  X(N_STAB, 0xe0) X(N_TYPE, 0x0e) X(N_SECT, 0xe) \
  X(REBASE_TYPE_POINTER, 1) X(REBASE_OPCODE_DONE, 0) X(REBASE_OPCODE_SET_TYPE_IMM, 0x10) \
  X(REBASE_OPCODE_SET_SEGMENT_AND_OFFSET_ULEB, 0x20) X(REBASE_OPCODE_ADD_ADDR_ULEB, 0x30) \
  X(REBASE_OPCODE_ADD_ADDR_IMM_SCALED, 0x40) X(REBASE_OPCODE_DO_REBASE_IMM_TIMES, 0x50) \
  X(REBASE_OPCODE_DO_REBASE_ULEB_TIMES, 0x60) X(REBASE_OPCODE_DO_REBASE_ADD_ADDR_ULEB, 0x70) \
  X(REBASE_OPCODE_DO_REBASE_ULEB_TIMES_SKIPPING_ULEB, 0x80) \
  X(BIND_TYPE_POINTER, 1) X(BIND_SYMBOL_FLAGS_WEAK_IMPORT, 1) X(BIND_OPCODE_DONE, 0) \
  X(BIND_OPCODE_SET_DYLIB_ORDINAL_IMM, 0x10) X(BIND_OPCODE_SET_DYLIB_ORDINAL_ULEB, 0x20) \
  X(BIND_OPCODE_SET_DYLIB_SPECIAL_IMM, 0x30) X(BIND_OPCODE_SET_SYMBOL_TRAILING_FLAGS_IMM, 0x40) \
  X(BIND_OPCODE_SET_TYPE_IMM, 0x50) X(BIND_OPCODE_SET_ADDEND_SLEB, 0x60) \
  X(BIND_OPCODE_SET_SEGMENT_AND_OFFSET_ULEB, 0x70) X(BIND_OPCODE_ADD_ADDR_ULEB, 0x80) \
  X(BIND_OPCODE_DO_BIND, 0x90) X(BIND_OPCODE_DO_BIND_ADD_ADDR_ULEB, 0xA0) \
  X(BIND_OPCODE_DO_BIND_ADD_ADDR_IMM_SCALED, 0xB0) X(BIND_OPCODE_DO_BIND_ULEB_TIMES_SKIPPING_ULEB, 0xC0) \
  X(EXPORT_SYMBOL_FLAGS_KIND_MASK, 3) X(EXPORT_SYMBOL_FLAGS_KIND_ABSOLUTE, 2) \
  X(EXPORT_SYMBOL_FLAGS_REEXPORT, 8)

#define A_ENUM(n, v) A_##n = v,
enum { A_ERRNOS(A_ENUM) A_SIGNALS(A_ENUM) };
enum { A_CONSTS(A_ENUM) };

// From <kern/cs_blobs.h> of xnu; the public SDK does not have it. Big endian in the file.
enum {
  CSMAGIC_CODEDIRECTORY = 0xfade0c02, CSMAGIC_EMBEDDED_SIGNATURE = 0xfade0cc0,
  CSSLOT_CODEDIRECTORY = 0, CSSLOT_ALTERNATE_CODEDIRECTORIES = 0x1000, CSSLOT_SIGNATURESLOT = 0x10000,
  CS_HASHTYPE_SHA256 = 2, CS_ADHOC = 2, CS_SUPPORTSCODELIMIT64 = 0x20300,
};
struct cs_blob_index { uint32_t type, offset; };
struct cs_super_blob { uint32_t magic, length, count; struct cs_blob_index index[]; };
struct cs_code_directory {
  uint32_t magic, length, version, flags, hashOffset, identOffset, nSpecialSlots, nCodeSlots, codeLimit;
  uint8_t hashSize, hashType, platform, pageSize;
  uint32_t spare2, scatterOffset, teamOffset, spare3;
  uint64_t codeLimit64, execSegBase, execSegLimit, execSegFlags;
};

// Mach-O file
struct a_mach_header { uint32_t magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags, reserved; };
struct a_load_command { uint32_t cmd, cmdsize; };
struct a_segment {
  uint32_t cmd, cmdsize; char segname[16];
  uint64_t vmaddr, vmsize, fileoff, filesize;
  int32_t maxprot, initprot; uint32_t nsects, flags;
};
struct a_section {
  char sectname[16], segname[16]; uint64_t addr, size;
  uint32_t offset, align, reloff, nreloc, flags, reserved1, reserved2, reserved3;
};
struct a_dylib { uint32_t cmd, cmdsize, name, timestamp, current_version, compatibility_version; };
struct a_symtab { uint32_t cmd, cmdsize, symoff, nsyms, stroff, strsize; };
struct a_dysymtab {
  uint32_t cmd, cmdsize, ilocalsym, nlocalsym, iextdefsym, nextdefsym, iundefsym, nundefsym,
    tocoff, ntoc, modtaboff, nmodtab, extrefsymoff, nextrefsyms, indirectsymoff, nindirectsyms,
    extreloff, nextrel, locreloff, nlocrel;
};
struct a_linkedit_data { uint32_t cmd, cmdsize, dataoff, datasize; };
struct a_dyld_info {
  uint32_t cmd, cmdsize, rebase_off, rebase_size, bind_off, bind_size, weak_bind_off, weak_bind_size,
    lazy_bind_off, lazy_bind_size, export_off, export_size;
};
struct a_entry_point { uint32_t cmd, cmdsize; uint64_t entryoff, stacksize; };
struct a_build_version { uint32_t cmd, cmdsize, platform, minos, sdk, ntools; };
struct a_nlist { uint32_t n_strx; uint8_t n_type, n_sect; uint16_t n_desc; uint64_t n_value; };

// System calls
struct a_timespec { int64_t tv_sec, tv_nsec; };
struct a_timeval { int64_t tv_sec; int32_t tv_usec, pad; };
struct a_stat {
  int32_t st_dev; uint16_t st_mode, st_nlink; uint64_t st_ino; uint32_t st_uid, st_gid; int32_t st_rdev;
  struct a_timespec st_atimespec, st_mtimespec, st_ctimespec, st_birthtimespec;
  int64_t st_size, st_blocks; int32_t st_blksize; uint32_t st_flags, st_gen; int32_t st_lspare; int64_t st_qspare[2];
};
struct a_dirent { uint64_t d_ino, d_seekoff; uint16_t d_reclen, d_namlen; uint8_t d_type; char d_name[1024]; };
struct a_flock { int64_t l_start, l_len; int32_t l_pid; int16_t l_type, l_whence; };
struct a_rusage { struct a_timeval ru_utime, ru_stime; int64_t ru_long[14]; };
struct a_rlimit { uint64_t rlim_cur, rlim_max; };
struct a_pollfd { int fd; int16_t events, revents; };
struct a_kevent { uint64_t ident; int16_t filter; uint16_t flags; uint32_t fflags; int64_t data; void *udata; };
#define A_EVFILT_READ -1
#define A_EVFILT_WRITE -2
#define A_EVFILT_USER -10
#define A_EV_ADD 0x1
#define A_EV_ONESHOT 0x10
#define A_EV_CLEAR 0x20
#define A_EV_EOF 0x8000
#define A_NOTE_TRIGGER 0x1000000
struct a_dl_info { const char *dli_fname; void *dli_fbase; const char *dli_sname; void *dli_saddr; };
struct a_mach_timebase { uint32_t numer, denom; };

// Signals
struct a_stack { uint64_t ss_sp, ss_size; int32_t ss_flags; };
struct a_sigaction { uint64_t handler; uint32_t sa_mask; int32_t sa_flags; };
struct a_siginfo {
  int32_t signo, err, code, pid; uint32_t uid; int32_t status; // without si_: Linux has macros of those names
  uint64_t addr, value; int64_t band; uint64_t pad[7];
};
struct a_mcontext {
  uint64_t far; uint32_t esr, exception;
  uint64_t x[29], fp, lr, sp, pc; uint32_t cpsr, pad;
  __uint128_t v[32]; uint32_t fpsr, fpcr;
};
struct a_ucontext {
  int32_t uc_onstack; uint32_t uc_sigmask; struct a_stack uc_stack;
  uint64_t uc_link, uc_mcsize; struct a_mcontext *uc_mcontext;
};

// pthread
struct a_pthread_attr { int64_t sig; uint64_t stacksize; int32_t detached; char opaque[44]; };
struct a_pthread_mutex { int64_t sig; char opaque[56]; };
struct a_pthread_once { int64_t sig; int32_t state, pad; };
#endif
