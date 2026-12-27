// loader: runs a macOS arm64 Mach-O program on Linux under qemu-aarch64 (user mode).
// Private test tool. Usage: loader <mach-o file> [args...]   See NOTES.md; start it with run.sh.
//
// The program's code runs unchanged. Its libSystem imports are bound to the sh_* functions below,
// which translate between Apple's ABI and constants (A_* and a_* in apple.h) and Linux's.
#define _GNU_SOURCE
#include <complex.h>
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/futex.h>
#include <math.h>
#include <netdb.h>
#include <poll.h>
#include <pthread.h>
#include <sched.h>
#include <setjmp.h>
#include <signal.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <sys/epoll.h>
#include <sys/eventfd.h>
#include <sys/file.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>
#include "apple.h"

#define PAGE 16384ul
#define ROUND(x) (((uint64_t)(x) + PAGE - 1) & ~(PAGE - 1))
#define FOUR_GB 0x100000000ul
#define REFUSED 125           // exit code when the loader stops a program
#define SLIDE 0x4b1c000ul     // fixed, so that addresses are the same in every run
#define STACK_TOP 0x16fe00000ul      // USRSTACK64 on arm64 (xnu, osfmk/mach/arm/vm_param.h)
#define MAXSSIZ (64ul << 20)         // xnu, bsd/arm/vmparam.h
#define DFLSSIZ ((8ul << 20) - PAGE) // xnu, bsd/arm/vmparam.h

// ---------------------------------------------------------------- state

struct lframe { siginfo_t info; ucontext_t uc; } __attribute__((aligned(16))); // Linux's rt_sigframe
struct call { const char *name; uint64_t lr, sp; char ret; char text[240]; };  // one traced call

enum { NFRAMES = 24, NCALLS = 64, LSTACK = 65536 };
struct thread {
  int err;                  // Apple's errno of this thread
  uint32_t vmask, vpend;    // SIGSEGV and SIGBUS are never blocked in Linux: their Apple mask bits are here
  struct a_stack alt;       // the program's sigaltstack
  int has_alt, depth, ncalls;
  struct lframe *frames;    // saved Linux signal frames, one per running handler
  struct call *calls;
};
static __thread struct thread T;

static int trace, showmap;
static char *qemu_cmd, *loader_path, *given_path, exe_path[PATH_MAX], real_exe[PATH_MAX];
static int g_argc;
static char **g_argv, **g_apple;
static uint64_t stack_top, stack_soft = DFLSSIZ, stack_hard = MAXSSIZ;
static jmp_buf *load_fail;  // set while dlopen loads: an error returns there
static char dl_msg[1024], *dl_err;

__attribute__((format(printf, 1, 2), noreturn)) static void die(const char *f, ...) {
  char b[2048];
  va_list a;
  va_start(a, f);
  int n = vsnprintf(b, sizeof b, f, a);
  va_end(a);
  if (load_fail) {
    snprintf(dl_msg, sizeof dl_msg, "%s", b);
    longjmp(*load_fail, 1);
  }
  dprintf(2, "macloader: %.*s\n", n, b);
  _exit(REFUSED);
}

static int a_errno(int e) {
  switch (e) {
#define E(n, v) case n: return v;
    A_ERRNOS(E)
#undef E
  }
  dprintf(2, "macloader: Linux errno %d (%s) has no Apple value, EINVAL is used\n", e, strerror(e));
  return A_EINVAL;
}
// Runs a Linux call; on -1 it sets Apple's errno.
#define RET(e) ({ __typeof__(e) r_ = (e); if (r_ == (__typeof__(r_))-1) T.err = a_errno(errno); r_; })
#define FAIL(code) ({ T.err = (code); -1; })

// ---------------------------------------------------------------- assembly

// call_on_stack(fn, a0..a4, sp): calls fn on another stack, with a frame record {0, 0} above it,
// so that a walk of the frame pointers ends there.
uint64_t call_on_stack(void *fn, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t sp);
asm(".text\n.globl call_on_stack\ncall_on_stack:\n"
    " stp x29, x30, [sp, #-32]!\n str x19, [sp, #16]\n mov x19, sp\n mov x9, x0\n"
    " mov x0, x1\n mov x1, x2\n mov x2, x3\n mov x3, x4\n mov x4, x5\n"
    " mov sp, x6\n stp xzr, xzr, [sp, #-16]!\n mov x29, sp\n blr x9\n"
    " mov sp, x19\n ldr x19, [sp, #16]\n ldp x29, x30, [sp], #32\n ret\n");

// A handler of the program starts here, as in Apple's _sigtramp:
// x0 handler, x1 style, x2 signal, x3 siginfo, x4 ucontext. x29 and x30 are still the interrupted ones.
void sig_tramp(void);
asm(".text\n.globl sig_tramp\nsig_tramp:\n"
    " stp x29, x30, [sp, #-16]!\n mov x29, sp\n mov x19, x4\n mov x9, x0\n"
    " mov w0, w2\n mov x1, x3\n mov x2, x4\n blr x9\n mov x0, x19\n b do_sigreturn\n");

// Variadic shims: in Apple's ABI every variadic argument is on the stack in 8-byte slots.
// At the entry sp points to the first one; the stub passes sp as the parameter after the named ones.
#define VARIADIC(name, reg) \
  asm(".text\nsh_" #name ":\n mov " reg ", sp\n b im_" #name "\n"); \
  void sh_##name(void);
VARIADIC(open, "x2")
VARIADIC(openat, "x3")
VARIADIC(fcntl, "x2")
VARIADIC(printf, "x1")
VARIADIC(snprintf, "x3")

// Trace: each import is bound to a 32-byte stub that puts the shim's index in x16 and comes here.
// It keeps all argument registers, asks trace_enter for the shim, and calls it with the same sp.
void trace_common(void);
void trace_ret(void);
asm(".text\n.globl trace_common\ntrace_common:\n"
    " stp x29, x30, [sp, #-224]!\n mov x29, sp\n"
    " stp x0, x1, [sp, #16]\n stp x2, x3, [sp, #32]\n stp x4, x5, [sp, #48]\n stp x6, x7, [sp, #64]\n"
    " str x8, [sp, #80]\n stp q0, q1, [sp, #96]\n stp q2, q3, [sp, #128]\n stp q4, q5, [sp, #160]\n stp q6, q7, [sp, #192]\n"
    " mov x0, x16\n mov x1, sp\n bl trace_enter\n mov x16, x0\n"
    " ldp x0, x1, [sp, #16]\n ldp x2, x3, [sp, #32]\n ldp x4, x5, [sp, #48]\n ldp x6, x7, [sp, #64]\n"
    " ldr x8, [sp, #80]\n ldp q0, q1, [sp, #96]\n ldp q2, q3, [sp, #128]\n ldp q4, q5, [sp, #160]\n ldp q6, q7, [sp, #192]\n"
    " ldp x29, x30, [sp], #224\n adr x30, trace_ret\n br x16\n"
    ".globl trace_ret\ntrace_ret:\n"
    " sub sp, sp, #32\n stp x0, x1, [sp]\n str q0, [sp, #16]\n mov x0, sp\n bl trace_exit\n mov x30, x0\n"
    " ldp x0, x1, [sp]\n ldr q0, [sp, #16]\n add sp, sp, #32\n ret\n");

// ---------------------------------------------------------------- Mach-O images

struct seg { char name[17]; uint64_t vmaddr, vmsize, fileoff, filesize; int init, max; uint32_t flags; };
struct dep { const char *name; int weak, reexport; struct image *im; };
struct image {
  struct image *next, *parent;
  char *path;
  uint8_t *file;
  uint64_t size, base, slide;
  struct a_mach_header *mh;
  struct seg seg[16];
  int nseg, ndep, nrpath, inited;
  struct dep dep[64];
  const char *rpath[32];
  struct a_dyld_info *info;
  struct a_linkedit_data *sig;
  struct a_symtab *symtab;
  struct a_dysymtab *dysymtab;
  struct a_entry_point *entry;
  uint32_t trie, trie_size;
};
static struct image libsystem = { .path = "/usr/lib/libSystem.B.dylib" };
static struct image *images, **images_end = &images;  // in load order, the program first

#define EACH_COMMAND(im, c) \
  (struct a_load_command *c = (void *)((im)->mh + 1), *end_ = (void *)((char *)c + (im)->mh->sizeofcmds); \
   c < end_; c = (void *)((char *)c + c->cmdsize))

static void refuse(struct image *im, const char *f, ...) __attribute__((format(printf, 2, 3), noreturn));
static void refuse(struct image *im, const char *f, ...) {
  char b[1024];
  va_list a;
  va_start(a, f);
  vsnprintf(b, sizeof b, f, a);
  va_end(a);
  die("%s: macOS refuses this file: %s", im->path, b);
}

static void sha256(const uint8_t *p, size_t n, uint8_t out[32]) {
  static const uint32_t k[64] = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,
    0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,
    0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,
    0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,
    0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,
    0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2 };
  uint32_t h[8] = { 0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19 };
  size_t total = (n + 9 + 63) / 64 * 64;
  for (size_t at = 0; at < total; at += 64) {
    uint8_t b[64] = { 0 };
    if (at < n) memcpy(b, p + at, n - at < 64 ? n - at : 64);
    if (at <= n && n < at + 64) b[n - at] = 0x80;
    if (at + 64 == total) for (int i = 0; i < 8; i++) b[63 - i] = (uint8_t)((uint64_t)n * 8 >> (8 * i));
    uint32_t w[64], s[8];
    for (int i = 0; i < 16; i++) w[i] = (uint32_t)b[4*i] << 24 | b[4*i+1] << 16 | b[4*i+2] << 8 | b[4*i+3];
#define ROR(x, r) ((x) >> (r) | (x) << (32 - (r)))
    for (int i = 16; i < 64; i++)
      w[i] = w[i-16] + w[i-7] + (ROR(w[i-15],7) ^ ROR(w[i-15],18) ^ w[i-15] >> 3) + (ROR(w[i-2],17) ^ ROR(w[i-2],19) ^ w[i-2] >> 10);
    memcpy(s, h, sizeof s);
    for (int i = 0; i < 64; i++) {
      uint32_t t1 = s[7] + (ROR(s[4],6) ^ ROR(s[4],11) ^ ROR(s[4],25)) + ((s[4] & s[5]) ^ (~s[4] & s[6])) + k[i] + w[i];
      uint32_t t2 = (ROR(s[0],2) ^ ROR(s[0],13) ^ ROR(s[0],22)) + ((s[0] & s[1]) ^ (s[0] & s[2]) ^ (s[1] & s[2]));
      memmove(s + 1, s, 28);
      s[4] += t1;
      s[0] = t1 + t2;
    }
    for (int i = 0; i < 8; i++) h[i] += s[i];
  }
  for (int i = 0; i < 32; i++) out[i] = (uint8_t)(h[i / 4] >> (24 - 8 * (i % 4)));
}

// The code signature: xnu, bsd/kern/ubc_subr.c (cs_validate_csblob, cs_validate_codedirectory).
static void check_signature(struct image *im) {
  if (!im->sig || !im->sig->datasize) refuse(im, "no code signature (LC_CODE_SIGNATURE is missing); arm64 needs one, the kernel kills the process");
  uint32_t off = im->sig->dataoff, len = im->sig->datasize;
  struct cs_super_blob *sb = (void *)(im->file + off);
  if (len < sizeof *sb || be32toh(sb->magic) != CSMAGIC_EMBEDDED_SIGNATURE) refuse(im, "code signature: no SuperBlob at file offset 0x%x", off);
  uint32_t total = be32toh(sb->length), count = be32toh(sb->count);
  if (total > len || total < sizeof *sb || (total - sizeof *sb) / 8 < count) refuse(im, "code signature: SuperBlob length %u or count %u is wrong (datasize %u)", total, count, len);
  struct cs_code_directory *cd = 0;
  int cms = 0;
  for (uint32_t i = 0; i < count; i++) {
    uint32_t type = be32toh(sb->index[i].type), o = be32toh(sb->index[i].offset);
    if (o > total - 8 || be32toh(((uint32_t *)((char *)sb + o))[1]) > total - o) refuse(im, "code signature: blob %u is outside the SuperBlob", i);
    if (type == CSSLOT_SIGNATURESLOT) cms = 1;
    struct cs_code_directory *c = (void *)((char *)sb + o);
    if ((type == CSSLOT_CODEDIRECTORY || type - CSSLOT_ALTERNATE_CODEDIRECTORIES < 5) && c->hashType == CS_HASHTYPE_SHA256) cd = c;
  }
  if (!cd) refuse(im, "code signature: no CodeDirectory with SHA-256 hashes");
  uint32_t clen = be32toh(cd->length), hoff = be32toh(cd->hashOffset), n = be32toh(cd->nCodeSlots), ident = be32toh(cd->identOffset);
  uint64_t limit = be32toh(cd->codeLimit);
  if (be32toh(cd->magic) != CSMAGIC_CODEDIRECTORY) refuse(im, "code signature: wrong CodeDirectory magic 0x%x", be32toh(cd->magic));
  if (be32toh(cd->version) >= CS_SUPPORTSCODELIMIT64 && cd->codeLimit64) limit = be64toh(cd->codeLimit64);
  if (cd->pageSize != 12 && cd->pageSize != 14) refuse(im, "code signature: page size 2^%d, the kernel takes 2^12 and 2^14", cd->pageSize);
  if (cd->hashSize != 32) refuse(im, "code signature: hash size %d, SHA-256 has 32", cd->hashSize);
  if (hoff > clen || hoff / 32 < be32toh(cd->nSpecialSlots) || (clen - hoff) / 32 < n) refuse(im, "code signature: the hash slots are outside the CodeDirectory");
  if (ident > clen || !memchr((char *)cd + ident, 0, clen - ident)) refuse(im, "code signature: the identifier is outside the CodeDirectory or has no end");
  if (!cms && !(be32toh(cd->flags) & CS_ADHOC)) refuse(im, "code signature: neither the ad hoc flag nor a CMS signature");
  uint64_t page = 1ul << cd->pageSize;
  if (limit != off) refuse(im, "code signature: codeLimit is 0x%lx, but the signature starts at 0x%x; every page before it must be signed", limit, off);
  if (n != (limit + page - 1) / page) refuse(im, "code signature: %u code slots, codeLimit 0x%lx needs %lu", n, limit, (limit + page - 1) / page);
  int wrong = 0;
  uint32_t first = 0;
  for (uint32_t i = 0; i < n; i++) {
    uint8_t h[32];
    uint64_t at = i * page;
    sha256(im->file + at, limit - at < page ? limit - at : page, h);
    if (memcmp(h, (char *)cd + hoff + 32 * i, 32) && !wrong++) first = i;
  }
  if (wrong) refuse(im, "code signature: the hash of %d of %u pages is wrong, the first is page %u (file offset 0x%lx); the kernel kills the process", wrong, n, first, first * page);
}

struct blob { const char *name; uint32_t off, align; uint64_t size; };
static int by_off(const void *a, const void *b) {
  const struct blob *x = a, *y = b;
  return x->off < y->off ? -1 : x->off > y->off;
}

// Everything that the kernel (xnu, bsd/kern/mach_loader.c) or dyld (mach_o/UnsafeHeader.cpp, mach_o/Image.cpp)
// refuses. Fills the fields of the image.
static void parse(struct image *im) {
  struct a_mach_header *mh = im->mh = (void *)im->file;
  int exec = !images;
  if (im->size < sizeof *mh || mh->magic != A_MH_MAGIC_64) die("%s: not a 64-bit Mach-O file (no MH_MAGIC_64)", im->path);
  if (mh->cputype != A_CPU_TYPE_ARM64 || mh->cpusubtype & 0xffffff) die("%s: not arm64 (cputype 0x%x, cpusubtype 0x%x)", im->path, mh->cputype, mh->cpusubtype);
  if (exec && mh->filetype != A_MH_EXECUTE) refuse(im, "filetype %u is not MH_EXECUTE", mh->filetype);
  if (!exec && mh->filetype != A_MH_DYLIB && mh->filetype != A_MH_BUNDLE) refuse(im, "filetype %u is not MH_DYLIB or MH_BUNDLE", mh->filetype);
  if (exec && !(mh->flags & A_MH_DYLDLINK)) refuse(im, "static program: the flag MH_DYLDLINK is missing");
  if (exec && !(mh->flags & A_MH_PIE)) refuse(im, "the flag MH_PIE is missing; arm64 programs must be PIE");
  if (sizeof *mh + (uint64_t)mh->sizeofcmds > im->size) refuse(im, "the load commands are longer than the file");

  struct blob blobs[32];
  int nb = 0, uuid = 0, build = 0, dylinker = 0, id = 0;
  uint32_t left = mh->sizeofcmds, i = 0;
  char *at = (char *)(mh + 1);
#define NEED(type) type *c = (void *)at; if (lc->cmdsize < sizeof *c) refuse(im, "load command %u (0x%x): size %u is too small", i, lc->cmd, lc->cmdsize)
#define BLOB(n, a, o, s) do { if ((s) != 0 && nb < 32) blobs[nb++] = (struct blob){ n, o, a, s }; } while (0)
  for (; i < mh->ncmds; i++) {
    struct a_load_command *lc = (void *)at;
    if (left < 8 || lc->cmdsize < 8 || lc->cmdsize > left) refuse(im, "load command %u goes beyond sizeofcmds", i);
    if (lc->cmdsize % 8) refuse(im, "load command %u (0x%x): size %u is not a multiple of 8", i, lc->cmd, lc->cmdsize);
    switch (lc->cmd) {
      case A_LC_SEGMENT_64: {
        NEED(struct a_segment);
        if (lc->cmdsize != sizeof *c + c->nsects * sizeof(struct a_section)) refuse(im, "segment %.16s: the command size does not match %u sections", c->segname, c->nsects);
        if (im->nseg == 16) die("%s: more than 16 segments", im->path);
        struct seg *s = &im->seg[im->nseg++];
        *s = (struct seg){ .vmaddr = c->vmaddr, .vmsize = c->vmsize, .fileoff = c->fileoff, .filesize = c->filesize, .init = c->initprot, .max = c->maxprot, .flags = c->flags };
        memcpy(s->name, c->segname, 16);
        struct a_section *sec = (void *)(c + 1);
        for (uint32_t k = 0; k < c->nsects; k++)
          if (sec[k].addr < c->vmaddr || sec[k].size > c->vmsize || sec[k].addr - c->vmaddr > c->vmsize - sec[k].size)
            refuse(im, "section %.16s is outside its segment %s", sec[k].sectname, s->name);
        break;
      }
      case A_LC_SYMTAB: {
        NEED(struct a_symtab);
        im->symtab = c;
        BLOB("symbol table", 8, c->symoff, c->nsyms * 16ul);
        BLOB("symbol table strings", 1, c->stroff, c->strsize);
        break;
      }
      case A_LC_DYSYMTAB: {
        NEED(struct a_dysymtab);
        im->dysymtab = c;
        if (c->ilocalsym) refuse(im, "LC_DYSYMTAB: ilocalsym is not 0");
        if (c->iextdefsym != c->nlocalsym) refuse(im, "LC_DYSYMTAB: iextdefsym is not nlocalsym");
        if (c->iundefsym != c->iextdefsym + c->nextdefsym) refuse(im, "LC_DYSYMTAB: iundefsym is not iextdefsym + nextdefsym");
        if (c->nlocrel || c->nextrel) refuse(im, "LC_DYSYMTAB: relocations together with LC_DYLD_INFO_ONLY");
        BLOB("indirect symbol table", 4, c->indirectsymoff, c->nindirectsyms * 4ul);
        break;
      }
      case A_LC_DYLD_INFO: case A_LC_DYLD_INFO_ONLY: {
        NEED(struct a_dyld_info);
        im->info = c;
        im->trie = c->export_off, im->trie_size = c->export_size;
        BLOB("rebase opcodes", 8, c->rebase_off, c->rebase_size);
        BLOB("bind opcodes", 8, c->bind_off, c->bind_size);
        BLOB("weak bind opcodes", 8, c->weak_bind_off, c->weak_bind_size);
        BLOB("lazy bind opcodes", 8, c->lazy_bind_off, c->lazy_bind_size);
        BLOB("exports trie", 8, c->export_off, c->export_size);
        break;
      }
      case A_LC_DYLD_CHAINED_FIXUPS: die("%s: it has chained fixups, the loader has only LC_DYLD_INFO_ONLY (ld64.lld: -no_fixup_chains, or macos 11.0)", im->path);
      case A_LC_DYLD_EXPORTS_TRIE: case A_LC_FUNCTION_STARTS: case A_LC_DATA_IN_CODE: case A_LC_CODE_SIGNATURE: {
        NEED(struct a_linkedit_data);
        const char *name = lc->cmd == A_LC_FUNCTION_STARTS ? "function starts" : lc->cmd == A_LC_DATA_IN_CODE ? "data in code" : lc->cmd == A_LC_CODE_SIGNATURE ? "code signature" : "exports trie";
        if (lc->cmd == A_LC_CODE_SIGNATURE) im->sig = c;
        if (lc->cmd == A_LC_DYLD_EXPORTS_TRIE) im->trie = c->dataoff, im->trie_size = c->datasize;
        BLOB(name, 8, c->dataoff, c->datasize);
        break;
      }
      case A_LC_LOAD_DYLIB: case A_LC_LOAD_WEAK_DYLIB: case A_LC_REEXPORT_DYLIB: case A_LC_LOAD_UPWARD_DYLIB: case A_LC_ID_DYLIB: {
        NEED(struct a_dylib);
        if (c->name >= lc->cmdsize || !memchr(at + c->name, 0, lc->cmdsize - c->name)) refuse(im, "load command %u: the library name has no end", i);
        if (lc->cmd == A_LC_ID_DYLIB) { id++; break; }
        for (int k = 0; k < im->ndep; k++) if (!strcmp(im->dep[k].name, at + c->name)) refuse(im, "duplicate linked dylib '%s'", at + c->name);
        if (im->ndep == 64) die("%s: more than 64 libraries", im->path);
        im->dep[im->ndep++] = (struct dep){ .name = at + c->name, .weak = lc->cmd == A_LC_LOAD_WEAK_DYLIB, .reexport = lc->cmd == A_LC_REEXPORT_DYLIB };
        break;
      }
      case A_LC_RPATH: {
        uint32_t o = ((uint32_t *)at)[2];
        if (lc->cmdsize < 12 || o >= lc->cmdsize || !memchr(at + o, 0, lc->cmdsize - o)) refuse(im, "LC_RPATH has no end");
        for (int k = 0; k < im->nrpath; k++) if (!strcmp(im->rpath[k], at + o)) refuse(im, "duplicate LC_RPATH '%s'", at + o);
        if (im->nrpath < 32) im->rpath[im->nrpath++] = at + o;
        break;
      }
      case A_LC_LOAD_DYLINKER: {
        uint32_t o = ((uint32_t *)at)[2];
        if (lc->cmdsize < 12 || o >= lc->cmdsize || strncmp(at + o, "/usr/lib/dyld", lc->cmdsize - o)) refuse(im, "LC_LOAD_DYLINKER is not /usr/lib/dyld");
        dylinker++;
        break;
      }
      case A_LC_UUID: uuid++; if (lc->cmdsize != 24) refuse(im, "LC_UUID size is not 24"); break;
      case A_LC_BUILD_VERSION: {
        NEED(struct a_build_version);
        if (c->platform != A_PLATFORM_MACOS) refuse(im, "LC_BUILD_VERSION: platform %u is not macOS", c->platform);
        build++;
        break;
      }
      case A_LC_MAIN: {
        NEED(struct a_entry_point);
        if (im->entry) refuse(im, "more than one LC_MAIN");
        im->entry = c;
        break;
      }
      default:
        if (lc->cmd & A_LC_REQ_DYLD) refuse(im, "unknown required load command 0x%x", lc->cmd);
    }
    at += lc->cmdsize, left -= lc->cmdsize;
  }
  if (uuid != 1) refuse(im, uuid ? "more than one LC_UUID" : "missing LC_UUID");
  if (build != 1) refuse(im, build ? "more than one LC_BUILD_VERSION" : "missing LC_BUILD_VERSION");
  if (exec && !im->entry) refuse(im, "missing LC_MAIN");
  if (exec && dylinker != 1) refuse(im, "missing LC_LOAD_DYLINKER");
  if (id != (mh->filetype == A_MH_DYLIB)) refuse(im, "LC_ID_DYLIB: found %d", id);
  if (!im->ndep) refuse(im, "missing LC_LOAD_DYLIB (must link with at least libSystem)");
  if (!im->info) die("%s: no LC_DYLD_INFO_ONLY", im->path);

  // Segments
  struct seg *text = 0, *link = 0;
  uint64_t vm = 0, fo = 0;
  for (int k = 0; k < im->nseg; k++) {
    struct seg *s = &im->seg[k];
    if (s->vmaddr % PAGE || s->fileoff % PAGE) refuse(im, "segment %s is not aligned to 16 KB pages (vmaddr 0x%lx, fileoff 0x%lx)", s->name, s->vmaddr, s->fileoff);
    if (s->fileoff > im->size || s->filesize > im->size - s->fileoff) refuse(im, "segment %s goes beyond the end of the file", s->name);
    if (s->filesize > s->vmsize) refuse(im, "segment %s: filesize 0x%lx is more than vmsize 0x%lx", s->name, s->filesize, s->vmsize);
    if (s->vmaddr + s->vmsize + PAGE < s->vmaddr) refuse(im, "segment %s: the address range wraps", s->name);
    s->vmsize = ROUND(s->vmsize); // the kernel does so too
    if (s->init & ~7) refuse(im, "segment %s: wrong protection bits 0x%x", s->name, s->init);
    if (s->init & ~s->max) refuse(im, "segment %s: initprot %d is more than maxprot %d", s->name, s->init, s->max);
    if (s->init & 2 && s->init & 4) refuse(im, "segment %s is writable and executable", s->name);
    if (k && s->vmaddr < vm) refuse(im, "segment %s: vm address out of order, or overlaps the segment before it", s->name);
    if (s->filesize && s->fileoff < fo) refuse(im, "segment %s: file offset out of order, or overlaps the segment before it", s->name);
    vm = s->vmaddr + s->vmsize;
    if (s->filesize) fo = s->fileoff + s->filesize;
    for (int j = 0; j < k; j++) if (!strcmp(im->seg[j].name, s->name)) refuse(im, "duplicate segment name %s", s->name);
    if (!strcmp(s->name, "__TEXT")) text = s;
    if (!strcmp(s->name, "__LINKEDIT")) link = s;
    if (!strcmp(s->name, "__DATA") && s->init != 3) refuse(im, "__DATA segment permissions is not rw-");
    if (!strcmp(s->name, "__DATA_CONST") && (s->init != 3 || !(s->flags & A_SG_READ_ONLY))) refuse(im, "__DATA_CONST must be rw- with the flag SG_READ_ONLY");
  }
  if (!text) refuse(im, "missing __TEXT segment");
  if (text->init & 2 || text->max & 2) refuse(im, "__TEXT is writable (initprot %d, maxprot %d); it must be r-x", text->init, text->max);
  if (text->init != 5) refuse(im, "__TEXT segment permissions is not r-x (initprot %d)", text->init);
  if (text->fileoff) refuse(im, "__TEXT does not start at file offset 0");
  if (text->filesize < sizeof *mh + mh->sizeofcmds) refuse(im, "the load commands do not fit in __TEXT");
  if (exec) {
    struct seg *z = &im->seg[0];
    if (z->vmaddr || z->init || z->max || z->filesize || z->vmsize < FOUR_GB) refuse(im, "the first segment is not a __PAGEZERO of 4 GB without protection; arm64 needs it");
  }
  if (!link) refuse(im, "missing __LINKEDIT segment");
  if (link != &im->seg[im->nseg - 1]) refuse(im, "__LINKEDIT is not the last segment");
  if (link->init != 1) refuse(im, "__LINKEDIT segment permissions is not r-- (%d)", link->init);
  if (exec && (im->entry->entryoff >= text->filesize || im->entry->entryoff % 4)) refuse(im, "LC_MAIN: entryoff 0x%lx is not an instruction in __TEXT", im->entry->entryoff);

  // The parts of __LINKEDIT: order, overlap, alignment
  if (im->symtab && im->dysymtab && im->symtab->nsyms != im->dysymtab->iundefsym + im->dysymtab->nundefsym) refuse(im, "symbol count from symbol table and dynamic symbol table differ");
  qsort(blobs, nb, sizeof *blobs, by_off);
  uint64_t prev = link->fileoff;
  const char *pname = "start of __LINKEDIT";
  for (int k = 0; k < nb; k++) {
    if (blobs[k].off < prev) refuse(im, "__LINKEDIT overlap of %s and %s", pname, blobs[k].name);
    if (blobs[k].off + blobs[k].size > link->fileoff + link->filesize) refuse(im, "__LINKEDIT content '%s' extends beyond the end of the segment", blobs[k].name);
    if (blobs[k].off % blobs[k].align) refuse(im, "mis-aligned __LINKEDIT content '%s' (offset 0x%x, needs %u)", blobs[k].name, blobs[k].off, blobs[k].align);
    prev = blobs[k].off + blobs[k].size, pname = blobs[k].name;
  }
  check_signature(im);
}

static uint8_t *read_file(const char *path, uint64_t *size) {
  int fd = open(path, O_RDONLY | O_CLOEXEC);
  struct stat st;
  if (fd < 0) return 0;
  if (fstat(fd, &st) || !S_ISREG(st.st_mode)) { close(fd); errno = EACCES; return 0; }
  uint8_t *p = malloc(st.st_size + 1);
  uint64_t n = 0;
  for (ssize_t r; p && (r = read(fd, p + n, st.st_size - n)) > 0;) n += r;
  close(fd);
  *size = n;
  return p;
}

// Reserves len bytes at a 16 KB aligned address, near the hint when that is free.
static void *reserve(uint64_t hint, uint64_t len) {
  int fl = MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE;
  if (hint) {
    void *p = mmap((void *)hint, len, PROT_NONE, fl | MAP_FIXED_NOREPLACE, -1, 0);
    if (p == (void *)hint) return p;
    if (p != MAP_FAILED) munmap(p, len);
  }
  char *p = mmap(0, len + PAGE, PROT_NONE, fl, -1, 0);
  if (p == MAP_FAILED) return p;
  char *q = (char *)ROUND(p);
  if (q > p) munmap(p, q - p);
  if (p + PAGE > q) munmap(q + len, p + PAGE - q);
  return q;
}

static void map_image(struct image *im, int exec) {
  uint64_t lo = im->seg[exec].vmaddr, hi = im->seg[im->nseg - 1].vmaddr + im->seg[im->nseg - 1].vmsize;
  char *at = reserve(exec ? lo + SLIDE : 0, hi - lo);
  if (at == MAP_FAILED || (exec && (uint64_t)at != lo + SLIDE)) die("%s: no memory at 0x%lx", im->path, lo + SLIDE);
  im->slide = (uint64_t)at - lo;
  im->base = (uint64_t)at;
  uint64_t free_at = lo;
  for (int k = exec; k < im->nseg; k++) {
    struct seg *s = &im->seg[k];
    char *p = (char *)(s->vmaddr + im->slide);
    if (s->vmaddr > free_at) munmap((char *)free_at + im->slide, s->vmaddr - free_at);
    free_at = s->vmaddr + s->vmsize;
    if (!s->vmsize) continue;
    if (mprotect(p, s->vmsize, PROT_READ | PROT_WRITE)) die("%s: segment %s: %s", im->path, s->name, strerror(errno));
    // The kernel maps whole pages: the bytes after filesize in the last page also come from the file.
    uint64_t n = ROUND(s->filesize);
    if (n > im->size - s->fileoff) n = im->size - s->fileoff;
    if (s->filesize) memcpy(p, im->file + s->fileoff, n);
  }
}

static void protect_image(struct image *im) {
  for (int k = 0; k < im->nseg; k++) {
    struct seg *s = &im->seg[k];
    int p = s->flags & A_SG_READ_ONLY ? 1 : s->init;
    char *at = (char *)(s->vmaddr + im->slide);
    if (!s->max || !s->vmsize) continue;
    if (p & 4) __builtin___clear_cache(at, at + s->vmsize);
    mprotect(at, s->vmsize, p);
  }
}

static uint64_t uleb(struct image *im, const uint8_t **p, const uint8_t *end) {
  uint64_t v = 0;
  for (int sh = 0;; sh += 7) {
    if (*p >= end || sh > 63) refuse(im, "malformed uleb128");
    uint8_t b = *(*p)++;
    v |= (uint64_t)(b & 0x7f) << sh;
    if (!(b & 0x80)) return v;
  }
}

static uint64_t shim_address(const char *symbol);

// Address of an exported symbol (with its leading _), 0 when there is none.
static uint64_t find_export(struct image *im, const char *name) {
  if (im == &libsystem) return shim_address(name);
  const uint8_t *start = im->file + im->trie, *end = start + im->trie_size, *p = start;
  const char *s = name;
  while (im->trie_size) {
    uint64_t term = uleb(im, &p, end);
    const uint8_t *kids = p + term;
    if (kids >= end) refuse(im, "exports trie: a node goes beyond its end");
    if (!*s) {
      if (!term) break;
      uint64_t flags = uleb(im, &p, end), v = uleb(im, &p, end);
      if (flags & A_EXPORT_SYMBOL_FLAGS_REEXPORT) {
        if (v < 1 || v > (uint64_t)im->ndep) refuse(im, "exports trie: %s is re-exported from library %lu", name, v);
        struct image *d = im->dep[v - 1].im;
        return d ? find_export(d, *p ? (const char *)p : name) : 0;
      }
      if ((flags & A_EXPORT_SYMBOL_FLAGS_KIND_MASK) == A_EXPORT_SYMBOL_FLAGS_KIND_ABSOLUTE) return v;
      if (flags & ~4ul) die("%s: export %s has flags 0x%lx, the loader does not have them", im->path, name, flags);
      return im->base + v;
    }
    p = kids;
    int n = *p++, found = 0;
    while (n-- && !found) {
      const char *edge = (const char *)p;
      size_t len = strnlen(edge, end - p);
      p += len + 1;
      if (p >= end) refuse(im, "exports trie: an edge goes beyond its end");
      uint64_t child = uleb(im, &p, end);
      if (strncmp(s, edge, len)) continue;
      if (child >= im->trie_size || !child || !len) refuse(im, "exports trie: wrong child offset 0x%lx", child);
      s += len, p = start + child, found = 1;
    }
    if (!found) break;
  }
  for (int i = 0; i < im->ndep; i++)
    if (im->dep[i].reexport && im->dep[i].im) {
      uint64_t a = find_export(im->dep[i].im, name);
      if (a) return a;
    }
  return 0;
}

static uint64_t *fixup_at(struct image *im, const char *what, int seg, uint64_t off) {
  if (seg < 0 || seg >= im->nseg) refuse(im, "%s: segment index %d", what, seg);
  struct seg *s = &im->seg[seg];
  if (off > s->vmsize - 8 || s->vmsize < 8) refuse(im, "%s: offset 0x%lx is beyond segment %s", what, off, s->name);
  if (!(s->init & 2) || s->init & 4) refuse(im, "%s in the segment %s, which is not writable", what, s->name);
  return (uint64_t *)(s->vmaddr + im->slide + off);
}

static void rebase(struct image *im) {
  const uint8_t *p = im->file + im->info->rebase_off, *end = p + im->info->rebase_size;
  int type = 0, seg = -1;
  uint64_t off = 0, n, skip;
  while (p < end) {
    int imm = *p & 15, op = *p++ & 0xf0;
    n = 0, skip = 0;
    switch (op) {
      case A_REBASE_OPCODE_DONE: if (end - p > 15) refuse(im, "rebase opcodes end early"); return;
      case A_REBASE_OPCODE_SET_TYPE_IMM: type = imm; break;
      case A_REBASE_OPCODE_SET_SEGMENT_AND_OFFSET_ULEB: seg = imm; off = uleb(im, &p, end); break;
      case A_REBASE_OPCODE_ADD_ADDR_ULEB: off += uleb(im, &p, end); break;
      case A_REBASE_OPCODE_ADD_ADDR_IMM_SCALED: off += imm * 8; break;
      case A_REBASE_OPCODE_DO_REBASE_IMM_TIMES: n = imm; break;
      case A_REBASE_OPCODE_DO_REBASE_ULEB_TIMES: n = uleb(im, &p, end); break;
      case A_REBASE_OPCODE_DO_REBASE_ADD_ADDR_ULEB: n = 1; skip = uleb(im, &p, end); break;
      case A_REBASE_OPCODE_DO_REBASE_ULEB_TIMES_SKIPPING_ULEB: n = uleb(im, &p, end); skip = uleb(im, &p, end); break;
      default: refuse(im, "unknown rebase opcode 0x%02x", op);
    }
    for (; n; n--, off += 8 + skip) {
      if (type != A_REBASE_TYPE_POINTER) refuse(im, "unknown rebase type %d", type);
      *fixup_at(im, "a rebase", seg, off) += im->slide;
    }
  }
}

static uint64_t find_flat(const char *name) {
  uint64_t a = 0;
  for (struct image *m = images; m && !a; m = m->next) a = find_export(m, name);
  return a ? a : find_export(&libsystem, name);
}

// kind: 0 bind, 1 lazy bind (done at once), 2 weak bind.
static void bind_opcodes(struct image *im, uint32_t start, uint32_t size, int kind) {
  const uint8_t *p = im->file + start, *end = p + size;
  int type = kind == 1 ? A_BIND_TYPE_POINTER : 0, seg = -1, weak = 0, unknown = 0, set = kind == 2;
  int64_t lib = 0, addend = 0;
  const char *name = 0;
  uint64_t off = 0, n, skip, value = 0;
  char missing[1024] = "";
  while (p < end) {
    int imm = *p & 15, op = *p++ & 0xf0, look = 0;
    n = 0, skip = 0;
    switch (op) {
      case A_BIND_OPCODE_DONE: if (kind != 1) p = end; break;
      case A_BIND_OPCODE_SET_DYLIB_ORDINAL_IMM: lib = imm; set = look = 1; break;
      case A_BIND_OPCODE_SET_DYLIB_ORDINAL_ULEB: lib = uleb(im, &p, end); set = look = 1; break;
      case A_BIND_OPCODE_SET_DYLIB_SPECIAL_IMM: lib = imm ? (int8_t)(0xf0 | imm) : 0; set = look = 1; break;
      case A_BIND_OPCODE_SET_SYMBOL_TRAILING_FLAGS_IMM:
        name = (const char *)p, weak = imm & A_BIND_SYMBOL_FLAGS_WEAK_IMPORT, look = 1;
        p += strnlen(name, end - p) + 1;
        break;
      case A_BIND_OPCODE_SET_TYPE_IMM: type = imm; break;
      case A_BIND_OPCODE_SET_ADDEND_SLEB: {
        int sh = 0;
        uint8_t b;
        addend = 0;
        do { b = *p++; addend |= (int64_t)(b & 0x7f) << sh; sh += 7; } while (b & 0x80 && p < end && sh < 64);
        if (b & 0x40 && sh < 64) addend |= -1l << sh;
        break;
      }
      case A_BIND_OPCODE_SET_SEGMENT_AND_OFFSET_ULEB: seg = imm; off = uleb(im, &p, end); break;
      case A_BIND_OPCODE_ADD_ADDR_ULEB: off += uleb(im, &p, end); break;
      case A_BIND_OPCODE_DO_BIND: n = 1; break;
      case A_BIND_OPCODE_DO_BIND_ADD_ADDR_ULEB: n = 1; skip = uleb(im, &p, end); break;
      case A_BIND_OPCODE_DO_BIND_ADD_ADDR_IMM_SCALED: n = 1; skip = imm * 8; break;
      case A_BIND_OPCODE_DO_BIND_ULEB_TIMES_SKIPPING_ULEB: n = uleb(im, &p, end); skip = uleb(im, &p, end); break;
      default: refuse(im, "unknown bind opcode 0x%02x", op);
    }
    if (look) value = 0, unknown = 1;
    if (!n) continue;
    if (!name) refuse(im, "a bind without a symbol name");
    if (!set) refuse(im, "a bind of %s without a library ordinal", name);
    if (type != A_BIND_TYPE_POINTER) refuse(im, "a bind of %s with type %d", name, type);
    if (unknown) {
      const char *from = "any library";
      if (kind == 2 || lib == -2 || lib == -3) value = find_flat(name);
      else {
        if (lib < -3 || lib > im->ndep) refuse(im, "a bind of %s from library ordinal %ld, there are %d", name, lib, im->ndep);
        struct image *d = lib == 0 ? im : lib == -1 ? images : im->dep[lib - 1].im;
        from = lib > 0 ? im->dep[lib - 1].name : d->path;
        value = d ? find_export(d, name) : 0;
      }
      if (!value && !weak && kind != 2) {
        size_t l = strlen(missing);
        snprintf(missing + l, sizeof missing - l, "\n  %s, expected in %s", name, from);
      }
      unknown = 0;
    }
    for (; n; n--, off += 8 + skip) {
      uint64_t *slot = fixup_at(im, "a bind", seg, off);
      if (value || kind != 2) *slot = value ? value + addend : 0;
    }
  }
  if (*missing) die("%s: unknown import:%s\n(for libSystem: the loader has no shim of that name; add it to the table in loader.c when macOS has it)", im->path, missing);
}

static void dir_of(const char *path, char *out) {
  const char *s = strrchr(path, '/');
  snprintf(out, PATH_MAX, "%.*s", s ? (int)(s - path) : 1, s ? path : ".");
}

// Replaces @executable_path/ and @loader_path/ at the start of a path.
static void expand(struct image *from, const char *in, char *out) {
  char dir[PATH_MAX];
  int exe = !strncmp(in, "@executable_path/", 17), ldr = !strncmp(in, "@loader_path/", 13) || !strcmp(in, "@loader_path");
  if (!exe && !ldr) { snprintf(out, PATH_MAX, "%s", in); return; }
  dir_of(exe ? images->path : from->path, dir);
  snprintf(out, PATH_MAX, "%s/%s", dir, exe ? in + 17 : in[12] ? in + 13 : "");
}

static struct image *load(struct image *parent, const char *path, uint8_t *file, uint64_t size);

static struct image *load_library(struct image *from, const char *name, int weak) {
  char path[PATH_MAX], tried[2048] = "";
  // The shims have the names of both.
  if (!strcmp(name, libsystem.path) || !strcmp(name, "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")) return &libsystem;
  if (!strncmp(name, "/usr/lib/", 9) || !strncmp(name, "/System/", 8)) {
    if (weak) return 0;
    die("%s needs %s; of the system's libraries the loader has only %s and CoreFoundation", from->path, name, libsystem.path);
  }
  int rp = !strncmp(name, "@rpath/", 7), any = 0;
  for (struct image *m = from; m; m = m->parent) {
    for (int i = 0; i < (rp ? m->nrpath : 1); i++, any = 1) {
      if (rp) {
        expand(m, m->rpath[i], path);
        size_t n = strlen(path);
        snprintf(path + n, sizeof path - n, "%s%s", n && path[n - 1] == '/' ? "" : "/", name + 7);
      } else expand(from, name, path);
      for (struct image *k = images; k; k = k->next) if (!strcmp(k->path, path)) return k;
      uint64_t size;
      uint8_t *file = read_file(path, &size);
      if (file) return load(from, path, file, size);
      size_t l = strlen(tried);
      snprintf(tried + l, sizeof tried - l, " '%s' (%s)", path, strerror(errno));
    }
    if (!rp) break;
  }
  if (weak) return 0;
  if (!any) {
    dir_of(images->path, path);
    die("%s: Library not loaded: %s\n  macOS finds @rpath only through LC_RPATH, and the program has none (use -rpath @loader_path)", from->path, name);
  }
  die("%s: Library not loaded: %s\n  tried:%s", from->path, name, tried);
}

// --- Thread-local variables ---

// As dyld does (libdyld/ThreadLocalVariables.cpp): every descriptor of an image gets the
// procedure that finds the variable and the number of the image; the program put the offset there.
struct thunk { void *fn; uint64_t key, offset; };
static struct { char *first; uint64_t size, align; } threads[64];
static uint64_t nthreads = 1;

__attribute__((used)) static void *thread_var(struct thunk *t) {
  static __thread char *blocks[64];
  if (!blocks[t->key]) {
    uint64_t align = threads[t->key].align;
    blocks[t->key] = aligned_alloc(align, (threads[t->key].size + align - 1) & -align);
    memcpy(blocks[t->key], threads[t->key].first, threads[t->key].size);
  }
  return blocks[t->key] + t->offset;
}

// Called with the descriptor in x0: gives the address there and keeps every other register but
// x16, x17 and x30.
void thread_thunk(void);
__asm__(".text\n.globl thread_thunk\nthread_thunk:\n sub sp, sp, 528\n stp x29, x30, [sp]\n mov x29, sp\n"
  " stp x1, x2, [sp, 16]\n stp x3, x4, [sp, 32]\n stp x5, x6, [sp, 48]\n stp x7, x8, [sp, 64]\n stp x9, x10, [sp, 80]\n"
  " stp x11, x12, [sp, 96]\n stp x13, x14, [sp, 112]\n stp x15, x18, [sp, 128]\n"
  " stp q0, q1, [sp, 144]\n stp q2, q3, [sp, 176]\n stp q4, q5, [sp, 208]\n stp q6, q7, [sp, 240]\n"
  " stp q16, q17, [sp, 272]\n stp q18, q19, [sp, 304]\n stp q20, q21, [sp, 336]\n stp q22, q23, [sp, 368]\n"
  " stp q24, q25, [sp, 400]\n stp q26, q27, [sp, 432]\n stp q28, q29, [sp, 464]\n stp q30, q31, [sp, 496]\n"
  " bl thread_var\n"
  " ldp x1, x2, [sp, 16]\n ldp x3, x4, [sp, 32]\n ldp x5, x6, [sp, 48]\n ldp x7, x8, [sp, 64]\n ldp x9, x10, [sp, 80]\n"
  " ldp x11, x12, [sp, 96]\n ldp x13, x14, [sp, 112]\n ldp x15, x18, [sp, 128]\n"
  " ldp q0, q1, [sp, 144]\n ldp q2, q3, [sp, 176]\n ldp q4, q5, [sp, 208]\n ldp q6, q7, [sp, 240]\n"
  " ldp q16, q17, [sp, 272]\n ldp q18, q19, [sp, 304]\n ldp q20, q21, [sp, 336]\n ldp q22, q23, [sp, 368]\n"
  " ldp q24, q25, [sp, 400]\n ldp q26, q27, [sp, 432]\n ldp q28, q29, [sp, 464]\n ldp q30, q31, [sp, 496]\n"
  " ldp x29, x30, [sp]\n add sp, sp, 528\n ret\n");

static void thread_vars(struct image *im) {
  struct a_section *vars = 0;
  uint64_t first = 0, end = 0, align = 16;
  for EACH_COMMAND(im, c) {
    if (c->cmd != A_LC_SEGMENT_64) continue;
    struct a_segment *g = (void *)c;
    struct a_section *s = (void *)(g + 1);
    for (uint32_t k = 0; k < g->nsects; k++) {
      int t = s[k].flags & A_SECTION_TYPE;
      if (t == 0x13) vars = &s[k];
      if (t != 0x11 && t != 0x12) continue;
      if (!first) first = s[k].addr;
      end = s[k].addr + s[k].size;
      if (1ull << s[k].align > align) align = 1ull << s[k].align;
    }
  }
  if (!vars) return;
  if (!(im->mh->flags & 0x800000)) refuse(im, "it has thread-local variables, but not the flag MH_HAS_TLV_DESCRIPTORS");
  if (vars->size % sizeof(struct thunk)) refuse(im, "the size of __thread_vars is not a multiple of 24");
  if (nthreads == 64) die("%s: too many images with thread-local variables", im->path);
  threads[nthreads].first = (char *)(first + im->slide), threads[nthreads].size = end - first, threads[nthreads].align = align;
  struct thunk *t = (void *)(vars->addr + im->slide);
  for (uint64_t i = 0; i < vars->size / sizeof *t; i++) {
    if (t[i].offset > end - first) refuse(im, "a thread-local variable has offset 0x%lx, but all have only 0x%lx bytes", t[i].offset, end - first);
    t[i].fn = thread_thunk, t[i].key = nthreads;
  }
  nthreads++;
}

static struct image *load(struct image *parent, const char *path, uint8_t *file, uint64_t size) {
  int exec = !images;
  struct image *im = calloc(1, sizeof *im);
  im->path = strdup(path), im->file = file, im->size = size, im->parent = parent;
  parse(im);
  map_image(im, exec);
  *images_end = im, images_end = &im->next;
  if (showmap) dprintf(2, "macloader: map %s base 0x%lx slide 0x%lx end 0x%lx\n", path, im->base, im->slide, im->seg[im->nseg - 1].vmaddr + im->seg[im->nseg - 1].vmsize + im->slide);
  for (int i = 0; i < im->ndep; i++) im->dep[i].im = load_library(im, im->dep[i].name, im->dep[i].weak);
  rebase(im);
  bind_opcodes(im, im->info->bind_off, im->info->bind_size, 0);
  bind_opcodes(im, im->info->lazy_bind_off, im->info->lazy_bind_size, 1);
  if (im->info->weak_bind_size) bind_opcodes(im, im->info->weak_bind_off, im->info->weak_bind_size, 2);
  thread_vars(im);
  protect_image(im);
  return im;
}

typedef void init_fn(int, char **, char **, char **);
static void run_inits(struct image *im) {
  if (im->inited++ || im == &libsystem) return;
  for (int i = 0; i < im->ndep; i++) if (im->dep[i].im) run_inits(im->dep[i].im);
  for EACH_COMMAND(im, c) {
    if (c->cmd != A_LC_SEGMENT_64) continue;
    struct a_segment *g = (void *)c;
    struct a_section *s = (void *)(g + 1);
    for (uint32_t k = 0; k < g->nsects; k++) {
      int t = s[k].flags & A_SECTION_TYPE, w = t == A_S_MOD_INIT_FUNC_POINTERS ? 8 : t == A_S_INIT_FUNC_OFFSETS ? 4 : 0;
      if (!w) continue;
      if (s[k].size % w || s[k].addr % w) refuse(im, "section %.16s has a bad size or alignment", s[k].sectname);
      for (uint64_t o = 0; o < s[k].size; o += w) {
        char *at = (char *)(s[k].addr + im->slide + o);
        uint64_t f = w == 8 ? *(uint64_t *)at : im->base + *(uint32_t *)at;
        int ok = 0;
        for (int j = 0; j < im->nseg; j++) ok |= im->seg[j].init & 4 && f - im->slide - im->seg[j].vmaddr < im->seg[j].vmsize;
        if (!ok) refuse(im, "initializer 0x%lx is not in an executable segment", f);
        ((init_fn *)f)(g_argc, g_argv, environ, g_apple);
      }
    }
  }
}

// Image and nearest symbol of an address.
static struct image *image_of(uint64_t a) {
  for (struct image *m = images; m; m = m->next)
    for (int k = 0; k < m->nseg; k++) if (m->seg[k].max && a - m->slide - m->seg[k].vmaddr < m->seg[k].vmsize) return m;
  return 0;
}
static const char *symbol_of(struct image *im, uint64_t a, uint64_t *start) {
  const char *best = 0;
  if (!im || !im->symtab) return 0;
  struct a_nlist *n = (void *)(im->file + im->symtab->symoff);
  for (uint32_t i = 0; i < im->symtab->nsyms; i++) {
    uint64_t v = n[i].n_value + im->slide;
    if (n[i].n_type & A_N_STAB || (n[i].n_type & A_N_TYPE) != A_N_SECT || v > a || (best && v < *start)) continue;
    best = (char *)im->file + im->symtab->stroff + n[i].n_strx, *start = v;
  }
  return best;
}
static char *where(uint64_t a, char *b, size_t n) {
  uint64_t s = 0;
  struct image *im = image_of(a);
  const char *name = symbol_of(im, a, &s), *f = im ? strrchr(im->path, '/') : 0;
  if (name) snprintf(b, n, "0x%lx (%s+0x%lx in %s)", a, name, a - s, f ? f + 1 : im->path);
  else snprintf(b, n, "0x%lx%s", a, im ? "" : " (not in the program)");
  return b;
}

// ---------------------------------------------------------------- signals

static const uint8_t A2L[32] = {
#define S(n, v) [v] = n,
  A_SIGNALS(S)
#undef S
  [A_SIGEMT] = SIGSTKFLT, [A_SIGINFO] = SIGPWR, // Linux does not have these two, and Apple not those
};
static uint8_t L2A[65];
static struct a_sigaction acts[32];
#define BIT(s) (1u << ((s) - 1))
#define FAULTS (BIT(A_SIGSEGV) | BIT(A_SIGBUS))
#define CANTMASK (BIT(A_SIGKILL) | BIT(A_SIGSTOP))
#define CORE (BIT(A_SIGQUIT) | BIT(A_SIGILL) | BIT(A_SIGTRAP) | BIT(A_SIGABRT) | BIT(A_SIGFPE) | BIT(A_SIGSYS)) // end the program with a core dump

static uint32_t set_l2a(const sigset_t *l) {
  uint32_t m = 0;
  for (int s = 1; s < 32; s++) if (sigismember(l, A2L[s])) m |= BIT(s);
  return m;
}
static void set_a2l(uint32_t m, sigset_t *l) {
  sigemptyset(l);
  for (int s = 1; s < 32; s++) if (m & BIT(s) & ~FAULTS & ~CANTMASK) sigaddset(l, A2L[s]);
}
static uint32_t get_mask(void) {
  sigset_t l;
  sigprocmask(SIG_BLOCK, 0, &l);
  return (set_l2a(&l) & ~FAULTS) | T.vmask;
}
static void set_mask(uint32_t m) {
  sigset_t l;
  T.vmask = m & FAULTS;
  set_a2l(m, &l);
  sigprocmask(SIG_SETMASK, &l, 0);
  uint32_t now = T.vpend & ~m;
  T.vpend &= m;
  if (now & BIT(A_SIGSEGV)) raise(SIGSEGV);
  if (now & BIT(A_SIGBUS)) raise(SIGBUS);
}

static void trace_death(int sig, ucontext_t *uc, uint64_t far) {
  char a[300], b[300];
  if (!trace) return;
  dprintf(2, "[%d] dies by signal %d (Linux %d) at pc %s, lr %s, sp 0x%llx, fault address 0x%lx\n", getpid(), sig, A2L[sig],
          where(uc->uc_mcontext.pc, a, sizeof a), where(uc->uc_mcontext.regs[30], b, sizeof b), uc->uc_mcontext.sp, far);
  if (T.ncalls > 0 && T.ncalls <= NCALLS) dprintf(2, "[%d]   inside the call %s\n", getpid(), T.calls[T.ncalls - 1].text);
}

static void die_by(int sig) {
  int l = A2L[sig];
  sigset_t s;
  prctl(PR_SET_DUMPABLE, 0); // no core dump: WSL ignores ulimit -c and writes 160 MB on C: for each
  signal(l, SIG_DFL);
  if (!trace) dup2(open("/dev/null", O_WRONLY), 2); // qemu writes a line about the signal, which a Mac does not
  sigemptyset(&s);
  sigaddset(&s, l);
  tgkill(getpid(), gettid(), l);
  sigprocmask(SIG_UNBLOCK, &s, 0);
  _exit(128 + l); // not reached
}

// The exception syndrome register: from Linux when it is in the frame, else built from the instruction.
static uint32_t syndrome(ucontext_t *uc, int lsig, uint64_t far, int mapped, int align) {
  uint64_t pc = uc->uc_mcontext.pc;
  if (lsig == SIGTRAP) return 0xf2000000 | (*(uint32_t *)pc >> 5 & 0xffff);
  if (lsig != SIGSEGV && lsig != SIGBUS) return 0x02000000;
  for (uint32_t *r = (void *)uc->uc_mcontext.__reserved; r[0]; r = (void *)((char *)r + r[1])) if (r[0] == 0x45535201) return (uint32_t)*(uint64_t *)(r + 2);
  uint32_t fsc = align ? 0x21 : mapped ? 0x0f : 0x07, i;
  if (far == pc) return 0x82000000 | fsc;
  i = *(uint32_t *)pc;
  int load = (i & 0x3b000000) == 0x18000000 || (i >> 22 & 1); // literal loads; bit 22 is L or opc<0>
  if ((i & 0x3b200c00) == 0x38200000) load = 0;               // atomic memory operations write
  return 0x92000000 | (load ? 0 : 0x40) | fsc;
}

struct aframe { struct a_siginfo si; struct a_ucontext uc; struct a_mcontext mc; };
_Static_assert(__builtin_offsetof(struct aframe, mc) % 16 == 0, "mcontext alignment");

static struct fpsimd_context *fp_of(ucontext_t *uc) {
  for (uint32_t *r = (void *)uc->uc_mcontext.__reserved; r[0]; r = (void *)((char *)r + r[1])) if (r[0] == FPSIMD_MAGIC) return (void *)r;
  return 0;
}
static int writable(uint64_t a) { return !syscall(SYS_clock_gettime, CLOCK_REALTIME, (a + 7) & ~7ul); }

// Every signal that the program handles comes here, and SIGSEGV and SIGBUS always. It runs on the
// loader's own stack, writes Apple's frame where xnu would (bsd/dev/arm/unix_signal.c, sendsig),
// and returns into sig_tramp; do_sigreturn goes back with the changed state.
static void on_signal(int lsig, siginfo_t *li, void *v) {
  ucontext_t *uc = v;
  mcontext_t *m = &uc->uc_mcontext;
  int e = errno, sig = L2A[lsig], mapped = 0, ready = 1;
  int fault = li->si_code > 0 && (lsig == SIGSEGV || lsig == SIGBUS || lsig == SIGILL || lsig == SIGTRAP || lsig == SIGFPE);
  uint64_t far = 0;
  uint32_t mask = (set_l2a(&uc->uc_sigmask) & ~FAULTS) | T.vmask;
  if (fault && (lsig == SIGSEGV || lsig == SIGBUS)) {
    far = (uint64_t)li->si_addr;
    mapped = lsig == SIGBUS || li->si_code != SEGV_MAPERR;
    sig = mapped ? A_SIGBUS : A_SIGSEGV;
    if (mapped && lsig == SIGSEGV && far < stack_top && far >= stack_top - MAXSSIZ) {
      // Overflow of the main stack: SIGSEGV, and without SA_ONSTACK the handler is not called (bsd/uxkern/ux_exception.c).
      sig = A_SIGSEGV;
      ready = acts[sig].sa_flags & A_SA_ONSTACK && acts[sig].handler > 1 && !(mask & BIT(sig));
    }
  }
  struct a_sigaction a = acts[sig];
  if (mask & BIT(sig) && !fault) { T.vpend |= BIT(sig); goto out; }
  if (a.handler == 1 && !fault) goto out;
  if (a.handler <= 1 || !ready || mask & BIT(sig)) {
    trace_death(sig, uc, far);
    die_by(sig);
  }

  int on = T.alt.ss_flags & A_SS_ONSTACK;
  uint64_t sp = m->sp, size = 0;
  if (T.has_alt && !on && a.sa_flags & A_SA_ONSTACK) {
    sp = T.alt.ss_sp + T.alt.ss_size, size = T.alt.ss_size;
    T.alt.ss_flags |= A_SS_ONSTACK;
  }
  sp = (sp - sizeof(struct aframe) - 128) & ~15ul; // 128: the red zone
  if (!writable(sp) || !writable(sp + sizeof(struct aframe) - 16) || T.depth == NFRAMES) {
    if (trace) dprintf(2, "[%d] no stack for the handler of signal %d: SIGILL, as xnu does\n", getpid(), sig);
    trace_death(A_SIGILL, uc, far);
    die_by(A_SIGILL);
  }
  struct lframe *lf = &T.frames[T.depth++];
  lf->info = *li;
  memcpy(&lf->uc, uc, sizeof lf->uc);

  struct aframe *f = (void *)sp;
  memset(f, 0, sizeof *f);
  f->si = (struct a_siginfo){ .signo = sig, .addr = m->pc, .pad = { m->sp } };
  if (sig == A_SIGSEGV || sig == A_SIGBUS) f->si.addr = far, f->si.code = sig == A_SIGBUS ? A_BUS_ADRALN : A_SEGV_ACCERR;
  else if (sig == A_SIGILL) f->si.code = A_ILL_ILLTRP;
  else if (sig != A_SIGFPE && !fault) {
    f->si.pid = li->si_pid, f->si.uid = li->si_uid;
    f->si.code = li->si_code <= 0 ? A_SI_USER : li->si_code;
    if (sig == A_SIGCHLD) f->si.status = li->si_code == CLD_EXITED ? li->si_status : L2A[li->si_status & 63];
  }
  f->uc = (struct a_ucontext){ .uc_onstack = on, .uc_sigmask = mask, .uc_stack = { sp, size, on ? A_SS_ONSTACK : 0 }, .uc_mcsize = sizeof f->mc, .uc_mcontext = &f->mc };
  f->mc.far = far, f->mc.esr = fault ? syndrome(uc, lsig, far, mapped, lsig == SIGBUS && li->si_code == BUS_ADRALN) : 0;
  memcpy(f->mc.x, m->regs, sizeof f->mc.x + 16); // x0-x28, fp, lr
  f->mc.sp = m->sp, f->mc.pc = m->pc, f->mc.cpsr = (uint32_t)m->pstate;
  struct fpsimd_context *fp = fp_of(uc);
  if (fp) memcpy(f->mc.v, fp->vregs, sizeof f->mc.v), f->mc.fpsr = fp->fpsr, f->mc.fpcr = fp->fpcr;

  if (a.sa_flags & A_SA_RESETHAND && sig != A_SIGILL && sig != A_SIGTRAP) {
    acts[sig].handler = 0;
    if (!(BIT(sig) & FAULTS)) signal(A2L[sig], SIG_DFL);
  }
  mask |= a.sa_mask | (a.sa_flags & A_SA_NODEFER ? 0 : BIT(sig));
  T.vmask = mask & FAULTS;
  set_a2l(mask, &uc->uc_sigmask);
  if (trace) {
    char b[300];
    dprintf(2, "[%d] signal %d at pc %s, fault address 0x%lx: handler 0x%lx\n", getpid(), sig, where(m->pc, b, sizeof b), far, a.handler);
  }
  m->regs[0] = a.handler, m->regs[1] = a.sa_flags & A_SA_SIGINFO ? 30 : 1; // UC_FLAVOR, UC_TRAD
  m->regs[2] = sig, m->regs[3] = (uint64_t)&f->si, m->regs[4] = (uint64_t)&f->uc, m->regs[5] = 0;
  m->sp = sp, m->pc = (uint64_t)sig_tramp, m->pstate = 0;
out:
  errno = e;
}

__attribute__((used, noreturn)) static void do_sigreturn(struct a_ucontext *u) {
  sigset_t all;
  sigfillset(&all);
  sigprocmask(SIG_SETMASK, &all, 0);
  struct lframe *f = &T.frames[--T.depth];
  mcontext_t *m = &f->uc.uc_mcontext;
  struct a_mcontext *c = u->uc_mcontext;
  memcpy(m->regs, c->x, sizeof c->x + 16);
  m->sp = c->sp, m->pc = c->pc;
  m->pstate = (m->pstate & ~0xf0000000ul) | (c->cpsr & 0xf0000000);
  struct fpsimd_context *fp = fp_of(&f->uc);
  if (fp) memcpy(fp->vregs, c->v, sizeof c->v), fp->fpsr = c->fpsr, fp->fpcr = c->fpcr;
  if (u->uc_onstack & 1) T.alt.ss_flags |= A_SS_ONSTACK; else T.alt.ss_flags &= ~A_SS_ONSTACK;
  T.vmask = u->uc_sigmask & FAULTS;
  set_a2l(u->uc_sigmask, &f->uc.uc_sigmask);
  register uint64_t x8 asm("x8") = SYS_rt_sigreturn;
  asm volatile("mov sp, %0\n svc #0" : : "r"(f), "r"(x8));
  __builtin_unreachable();
}

static void install(int sig) {
  struct a_sigaction *a = &acts[sig];
  struct sigaction l = { .sa_sigaction = on_signal, .sa_flags = SA_SIGINFO | SA_ONSTACK };
  sigfillset(&l.sa_mask);
  if (a->sa_flags & A_SA_RESTART) l.sa_flags |= SA_RESTART;
  if (a->sa_flags & A_SA_NOCLDSTOP) l.sa_flags |= SA_NOCLDSTOP;
  if (a->sa_flags & A_SA_NOCLDWAIT) l.sa_flags |= SA_NOCLDWAIT;
  int always = BIT(sig) & FAULTS || (BIT(sig) & CORE && (trace || a->handler == 0)); // on_signal calls die_by
  if (a->handler == 0 && !always) l.sa_handler = SIG_DFL, l.sa_flags &= ~SA_SIGINFO;
  if (a->handler == 1 && !always) l.sa_handler = SIG_IGN, l.sa_flags &= ~SA_SIGINFO;
  sigaction(A2L[sig], &l, 0);
}

// Every thread: the loader's own signal stack, the saved frames, the traced calls.
static void *thread_memory(void) {
  size_t n = LSTACK + NFRAMES * sizeof(struct lframe) + (trace ? NCALLS * sizeof(struct call) : 0);
  char *p = mmap(0, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  if (p == MAP_FAILED) die("no memory for a thread");
  stack_t s = { .ss_sp = p, .ss_size = LSTACK };
  T.frames = (void *)(p + LSTACK);
  T.calls = (void *)(T.frames + NFRAMES);
  sigaltstack(&s, 0);
  return p;
}
static void thread_free(void *p) {
  stack_t s = { .ss_flags = SS_DISABLE };
  sigset_t all;
  sigfillset(&all);
  sigprocmask(SIG_SETMASK, &all, 0);
  sigaltstack(&s, 0);
  munmap(p, LSTACK + NFRAMES * sizeof(struct lframe) + (trace ? NCALLS * sizeof(struct call) : 0));
}

static int sh_sigaction(int sig, const struct a_sigaction *a, struct a_sigaction *old) {
  if (sig < 1 || sig > 31 || (a && BIT(sig) & CANTMASK)) return FAIL(A_EINVAL);
  if (old) *old = acts[sig];
  if (a) { acts[sig] = *a; install(sig); }
  return 0;
}
static uint64_t sh_signal(int sig, uint64_t handler) {
  struct a_sigaction a = { handler, 0, A_SA_RESTART }, old;
  return sh_sigaction(sig, &a, &old) ? -1ul : old.handler;
}
static int sh_sigprocmask(int how, const uint32_t *set, uint32_t *old) {
  uint32_t m = get_mask();
  if (old) *old = m;
  if (!set) return 0;
  if (how == A_SIG_BLOCK) m |= *set;
  else if (how == A_SIG_UNBLOCK) m &= ~*set;
  else if (how == A_SIG_SETMASK) m = *set;
  else return FAIL(A_EINVAL);
  set_mask(m & ~CANTMASK);
  return 0;
}
static int sh_sigaltstack(const struct a_stack *n, struct a_stack *old) { // as xnu, bsd/kern/kern_sig.c
  if (!T.has_alt) T.alt.ss_flags |= A_SS_DISABLE;
  int on = T.alt.ss_flags & A_SS_ONSTACK;
  struct a_stack s;
  if (n) s = *n;
  if (old) *old = T.alt;
  if (!n) return 0;
  if (s.ss_flags & ~A_SS_DISABLE) return FAIL(A_EINVAL);
  if (s.ss_flags & A_SS_DISABLE) {
    if (on) return FAIL(A_EINVAL);
    T.has_alt = 0, T.alt.ss_flags = s.ss_flags;
    return 0;
  }
  if (on) return FAIL(A_EPERM);
  if (s.ss_size < 8192) return FAIL(A_ENOMEM);
  T.has_alt = 1, T.alt = s;
  return 0;
}
static void sh_abort(void) {
  set_mask(get_mask() & ~BIT(A_SIGABRT));
  raise(SIGABRT);
  die_by(A_SIGABRT); // the handler returned, or the signal is ignored
}
static int sh_kill(int pid, int sig) {
  if (sig < 0 || sig > 31) return FAIL(A_EINVAL);
  return RET(kill(pid, A2L[sig]));
}
static int sh_raise(int sig) {
  if (sig < 0 || sig > 31) return FAIL(A_EINVAL);
  return RET(raise(A2L[sig]));
}

// ---------------------------------------------------------------- files

// macOS refuses a length above INT_MAX.
#define IO(call) (n > INT_MAX ? FAIL(A_EINVAL) : RET(call))
static ssize_t sh_read(int fd, void *b, size_t n) { return IO(read(fd, b, n)); }
static ssize_t sh_write(int fd, const void *b, size_t n) { return IO(write(fd, b, n)); }
static ssize_t sh_pread(int fd, void *b, size_t n, off_t o) { return IO(pread(fd, b, n, o)); }
static int dirfd_a(int d) { return d == A_AT_FDCWD ? AT_FDCWD : d; }

static int flags_a2l(int f) {
  int l = f & A_O_ACCMODE;
#define F(n) if (f & A_##n) l |= n;
  F(O_NONBLOCK) F(O_APPEND) F(O_ASYNC) F(O_SYNC) F(O_NOFOLLOW) F(O_CREAT) F(O_TRUNC) F(O_EXCL) F(O_NOCTTY) F(O_DIRECTORY) F(O_DSYNC) F(O_CLOEXEC)
#undef F
  if (f & A_O_SYMLINK) l |= O_PATH | O_NOFOLLOW;
  if (f & A_O_NOFOLLOW_ANY) l |= O_NOFOLLOW;
  return l;
}
static int do_openat(int d, const char *path, int f, int mode) {
  int fd = openat(dirfd_a(d), path, flags_a2l(f), mode);
  if (fd >= 0 && f & (A_O_SHLOCK | A_O_EXLOCK) && flock(fd, (f & A_O_EXLOCK ? LOCK_EX : LOCK_SH) | (f & A_O_NONBLOCK ? LOCK_NB : 0))) {
    int e = errno;
    close(fd);
    errno = e;
    return -1;
  }
  return fd;
}
__attribute__((used)) static int im_open(const char *p, int f, const uint64_t *va) { return RET(do_openat(A_AT_FDCWD, p, f, f & A_O_CREAT ? (int)va[0] : 0)); }
__attribute__((used)) static int im_openat(int d, const char *p, int f, const uint64_t *va) { return RET(do_openat(d, p, f, f & A_O_CREAT ? (int)va[0] : 0)); }
static void notes_closed(int fd);
static int sh_close(int fd) { notes_closed(fd); return RET(close(fd)); }

static int stat_out(int r, const struct stat *s, struct a_stat *a) {
  if (r) return FAIL(a_errno(errno));
#define TS(t) { t.tv_sec, t.tv_nsec }
  struct timespec birth = s->st_ctim.tv_sec < s->st_mtim.tv_sec ? s->st_ctim : s->st_mtim; // Linux's stat has no birth time
  *a = (struct a_stat){ .st_dev = (int32_t)s->st_dev, .st_mode = s->st_mode, .st_nlink = s->st_nlink, .st_ino = s->st_ino, .st_uid = s->st_uid, .st_gid = s->st_gid,
    .st_rdev = (int32_t)s->st_rdev, .st_atimespec = TS(s->st_atim), .st_mtimespec = TS(s->st_mtim), .st_ctimespec = TS(s->st_ctim), .st_birthtimespec = TS(birth),
    .st_size = s->st_size, .st_blocks = s->st_blocks, .st_blksize = s->st_blksize };
  return 0;
}
static int sh_fstat(int fd, struct a_stat *a) { struct stat s; return stat_out(fstat(fd, &s), &s, a); }
static int sh_stat(const char *p, struct a_stat *a) { struct stat s; return stat_out(stat(p, &s), &s, a); }
static int sh_lstat(const char *p, struct a_stat *a) { struct stat s; return stat_out(lstat(p, &s), &s, a); }
static int sh_fstatat(int d, const char *p, struct a_stat *a, int f) {
  struct stat s;
  if (f & ~A_AT_SYMLINK_NOFOLLOW) return FAIL(A_EINVAL);
  return stat_out(fstatat(dirfd_a(d), p, &s, f ? AT_SYMLINK_NOFOLLOW : 0), &s, a);
}
static off_t sh_lseek(int fd, off_t o, int w) { return RET(lseek(fd, o, w == A_SEEK_HOLE ? SEEK_HOLE : w == A_SEEK_DATA ? SEEK_DATA : w)); }
static int sh_ftruncate(int fd, off_t n) { return RET(ftruncate(fd, n)); }
static int sh_chmod(const char *p, uint16_t m) { return RET(chmod(p, m)); }
static int sh_fchmod(int fd, uint16_t m) { return RET(fchmod(fd, m)); }
static int sh_access(const char *p, int m) { return RET(access(p, m)); }
static int sh_unlink(const char *p) {
  int r = unlink(p);
  return r && errno == EISDIR ? FAIL(A_EPERM) : r ? FAIL(a_errno(errno)) : 0; // a folder: EPERM on macOS
}
static int sh_rename(const char *a, const char *b) { return RET(rename(a, b)); }
static int sh_mkdir(const char *p, uint16_t m) { return RET(mkdir(p, m)); }
static int sh_mkstemp(char *p) { return RET(mkstemp(p)); }
static int sh_rmdir(const char *p) { return RET(rmdir(p)); }
static int sh_fsync(int fd) { return RET(fsync(fd)); }
static int sh_chdir(const char *p) { return RET(chdir(p)); }
static char *sh_getcwd(char *b, size_t n) { char *r = getcwd(b, n); if (!r) T.err = a_errno(errno); return r; }
static char *sh_realpath(const char *p, char *out) { char *r = realpath(p, out); if (!r) T.err = a_errno(errno); return r; }
static ssize_t sh_readlink(const char *p, char *b, size_t n) { return RET(readlink(p, b, n)); }
static int sh_isatty(int fd) { int r = isatty(fd); if (!r) T.err = a_errno(errno); return r; }
static int sh_dup2(int a, int b) { return RET(dup2(a, b)); }
static int sh_pipe(int fd[2]) { return RET(pipe(fd)); }

struct a_dir { DIR *d; struct a_dirent e; };
static struct a_dir *dir_new(DIR *d) {
  if (!d) { T.err = a_errno(errno); return 0; }
  struct a_dir *a = calloc(1, sizeof *a);
  a->d = d;
  return a;
}
static struct a_dir *sh_opendir(const char *p) { return dir_new(opendir(p)); }
static struct a_dir *sh_fdopendir(int fd) { return dir_new(fdopendir(fd)); }
static struct a_dirent *sh_readdir(struct a_dir *a) {
  errno = 0;
  struct dirent *l = readdir(a->d);
  if (!l) { if (errno) T.err = a_errno(errno); return 0; }
  size_t n = strlen(l->d_name);
  a->e.d_ino = l->d_ino, a->e.d_seekoff = l->d_off, a->e.d_type = l->d_type, a->e.d_namlen = n; // DT_* are the same
  a->e.d_reclen = sizeof a->e - sizeof a->e.d_name + ((n + 1 + 7) & ~7ul);
  memcpy(a->e.d_name, l->d_name, n + 1);
  return &a->e;
}
static int sh_closedir(struct a_dir *a) { DIR *d = a->d; free(a); return RET(closedir(d)); }

__attribute__((used)) static int im_fcntl(int fd, int cmd, const uint64_t *va) {
  int arg = (int)va[0];
  switch (cmd) {
    case A_F_DUPFD: return RET(fcntl(fd, F_DUPFD, arg));
    case A_F_DUPFD_CLOEXEC: return RET(fcntl(fd, F_DUPFD_CLOEXEC, arg));
    case A_F_GETFD: return RET(fcntl(fd, F_GETFD));
    case A_F_SETFD: return RET(fcntl(fd, F_SETFD, arg));
    case A_F_GETFL: {
      int l = RET(fcntl(fd, F_GETFL)), a = l & O_ACCMODE;
      if (l < 0) return -1;
      if (l & O_NONBLOCK) a |= A_O_NONBLOCK;
      if (l & O_APPEND) a |= A_O_APPEND;
      if (l & O_ASYNC) a |= A_O_ASYNC;
      return a;
    }
    case A_F_SETFL: return RET(fcntl(fd, F_SETFL, flags_a2l(arg)));
    case A_F_GETOWN: return RET(fcntl(fd, F_GETOWN));
    case A_F_SETOWN: return RET(fcntl(fd, F_SETOWN, arg));
    case A_F_GETLK: case A_F_SETLK: case A_F_SETLKW: {
      struct a_flock *a = (void *)va[0];
      struct flock l = { .l_type = a->l_type == A_F_RDLCK ? F_RDLCK : a->l_type == A_F_WRLCK ? F_WRLCK : F_UNLCK, .l_whence = a->l_whence, .l_start = a->l_start, .l_len = a->l_len };
      int r = RET(fcntl(fd, cmd == A_F_GETLK ? F_GETLK : cmd == A_F_SETLK ? F_SETLK : F_SETLKW, &l));
      if (!r && cmd == A_F_GETLK) *a = (struct a_flock){ l.l_start, l.l_len, l.l_pid, l.l_type == F_RDLCK ? A_F_RDLCK : l.l_type == F_WRLCK ? A_F_WRLCK : A_F_UNLCK, l.l_whence };
      return r;
    }
    case A_F_FULLFSYNC: case A_F_BARRIERFSYNC: return RET(fsync(fd));
    case A_F_GETPATH: { // the buffer has MAXPATHLEN = 1024 bytes
      char p[40];
      snprintf(p, sizeof p, "/proc/self/fd/%d", fd);
      ssize_t n = RET(readlink(p, (char *)va[0], 1023));
      if (n < 0) return FAIL(A_EBADF);
      ((char *)va[0])[n] = 0;
      return 0;
    }
    case A_F_NOCACHE: case A_F_RDAHEAD: case A_F_RDADVISE: case A_F_PREALLOCATE: return RET(fcntl(fd, F_GETFD)) < 0 ? -1 : 0; // hints
  }
  dprintf(2, "macloader: fcntl command %d is not in the loader, it fails with EINVAL\n", cmd);
  return FAIL(A_EINVAL);
}

static int sh_poll(struct a_pollfd *a, unsigned n, int ms) {
  static const short bits[][2] = { { A_POLLIN, POLLIN }, { A_POLLPRI, POLLPRI }, { A_POLLOUT, POLLOUT }, { A_POLLERR, POLLERR }, { A_POLLHUP, POLLHUP },
    { A_POLLNVAL, POLLNVAL }, { A_POLLRDNORM, POLLRDNORM }, { A_POLLRDBAND, POLLRDBAND }, { A_POLLWRBAND, POLLWRBAND } };
  if (n > 65536) return FAIL(A_EINVAL);
  struct pollfd *l = malloc((n + 1) * sizeof *l);
  for (unsigned i = 0; i < n; i++) {
    l[i] = (struct pollfd){ .fd = a[i].fd };
    for (unsigned k = 0; k < 9; k++) if (a[i].events & bits[k][0]) l[i].events |= bits[k][1];
  }
  int r = RET(poll(l, n, ms));
  for (unsigned i = 0; r >= 0 && i < n; i++) {
    a[i].revents = 0;
    for (unsigned k = 0; k < 9; k++) if (l[i].revents & bits[k][1]) a[i].revents |= bits[k][0];
  }
  free(l);
  return r;
}

// kqueue is an epoll here. A note is what one kevent asked for; epoll keeps its number. Only one
// filter for each descriptor, EV_ONESHOT for sockets, and an EVFILT_USER with EV_CLEAR: an eventfd.
static struct note { int kq, fd, user; int16_t filter; uint64_t ident; void *udata; } notes[4096];  // kq 0: free
static pthread_mutex_t notes_lock = PTHREAD_MUTEX_INITIALIZER;

static void notes_closed(int fd) {
  pthread_mutex_lock(&notes_lock);
  for (int i = 0; i < 4096; i++) if (notes[i].kq && (notes[i].kq == fd || notes[i].fd == fd)) {
    if (notes[i].user) close(notes[i].fd);
    notes[i].kq = 0;
  }
  pthread_mutex_unlock(&notes_lock);
}

static int sh_kqueue(void) { return RET(epoll_create1(0)); }

static int note_change(int kq, const struct a_kevent *a) {
  int user = a->filter == A_EVFILT_USER, at = -1, new = 0;
  if (!user && a->filter != A_EVFILT_READ && a->filter != A_EVFILT_WRITE) die("kevent: the filter %d is not in the loader", a->filter);
  if (a->flags != (user ? a->fflags ? 0 : A_EV_ADD | A_EV_CLEAR : A_EV_ADD | A_EV_ONESHOT)) die("kevent: the flags %#x of the filter %d are not in the loader", a->flags, a->filter);
  for (int i = 0; i < 4096 && at < 0; i++) if (notes[i].kq == kq && notes[i].user == user && notes[i].ident == a->ident) at = i;
  if (user && a->fflags) {
    if (a->fflags != A_NOTE_TRIGGER) die("kevent: fflags %#x are not in the loader", a->fflags);
    return at < 0 ? FAIL(A_ENOENT) : eventfd_write(notes[at].fd, 1);
  }
  for (int i = 0; i < 4096 && at < 0; i++) if (!notes[i].kq) { at = i; new = 1; }
  if (at < 0) die("kevent: more than 4096 notes");
  int fd = !user ? (int)a->ident : new ? eventfd(0, EFD_NONBLOCK) : notes[at].fd;
  struct epoll_event e = { .events = user ? EPOLLIN | EPOLLET : a->filter == A_EVFILT_READ ? EPOLLIN | EPOLLRDHUP | EPOLLONESHOT : EPOLLOUT | EPOLLONESHOT, .data.u32 = at };
  int r = epoll_ctl(kq, new ? EPOLL_CTL_ADD : EPOLL_CTL_MOD, fd, &e);
  if (r) return RET(r);
  notes[at] = (struct note){ kq, fd, user, a->filter, a->ident, a->udata };
  return 0;
}

static int sh_kevent(int kq, const struct a_kevent *in, int n, struct a_kevent *out, int most, const struct a_timespec *t) {
  struct epoll_event l[64];
  int r = 0, given = 0;
  pthread_mutex_lock(&notes_lock);
  for (int i = 0; i < n && !r; i++) r = note_change(kq, &in[i]);
  pthread_mutex_unlock(&notes_lock);
  if (r || most <= 0) return r;
  r = RET(epoll_wait(kq, l, most < 64 ? most : 64, t ? (int)(t->tv_sec * 1000 + (t->tv_nsec + 999999) / 1000000) : -1));
  pthread_mutex_lock(&notes_lock);
  for (int i = 0; i < r; i++) {
    struct note *o = &notes[l[i].data.u32];
    if (o->kq != kq) continue;  // closed since
    out[given++] = (struct a_kevent){ o->ident, o->filter, l[i].events & (EPOLLRDHUP | EPOLLHUP | EPOLLERR) ? A_EV_EOF : 0, 0, 0, o->udata };
  }
  pthread_mutex_unlock(&notes_lock);
  return r < 0 ? r : given;
}

// ---------------------------------------------------------------- processes

static void sh_exit(int c) { exit(c); }
static int sh_fork(void) { return RET(fork()); }
static int sh_getpid(void) { return getpid(); }
static int sh_getppid(void) { return getppid(); }
static int sh_setpgid(int p, int g) { return RET(setpgid(p, g)); }
static int sh_getpgid(int p) { return RET(getpgid(p)); }

// Replaces the process. Returns Apple's errno. A Mach-O file runs through qemu and this loader.
static int do_exec(const char *path, char **argv, char **envp) {
  int fd = open(path, O_RDONLY | O_CLOEXEC), n = 0, k = 0;
  uint32_t magic = 0;
  struct stat st;
  if (fd < 0) return a_errno(errno);
  if (fstat(fd, &st) || !S_ISREG(st.st_mode) || access(path, X_OK)) { close(fd); return A_EACCES; }
  if (read(fd, &magic, 4) != 4) magic = 0;
  close(fd);
  if (magic != A_MH_MAGIC_64) {
    execve(path, argv, envp);
    return a_errno(errno);
  }
  while (argv[n]) n++;
  char **v = calloc(n + 40, sizeof *v), *cmd = strdup(qemu_cmd), *save = 0;
  for (char *t = strtok_r(cmd, " ", &save); t && k < 32; t = strtok_r(0, " ", &save)) v[k++] = t;
  v[k++] = loader_path, v[k++] = (char *)path;
  for (int i = 1; i < n; i++) v[k++] = argv[i];
  for (n = 0; envp && envp[n];) n++;
  char **e = calloc(n + 8, sizeof *e);
  if (n) memcpy(e, envp, n * sizeof *e);
  if (asprintf(&e[n], "MACLOADER_QEMU=%s", qemu_cmd) < 0 || asprintf(&e[n + 1], "MACLOADER_BIN=%s", loader_path) < 0 ||
      asprintf(&e[n + 2], "MACLOADER_ARGV0=%s", argv[0] ? argv[0] : "") < 0) return A_ENOMEM;
  n += 3;
  if (trace) e[n++] = "MACLOADER_TRACE=1";
  if (showmap) e[n++] = "MACLOADER_MAP=1";
  execve(v[0], v, e);
  return a_errno(errno);
}
static int sh_execve(const char *p, char **argv, char **envp) { return FAIL(do_exec(p, argv, envp)); }
static int sh_execv(const char *p, char **argv) { return FAIL(do_exec(p, argv, environ)); }

struct action { enum { DUP2, CLOSE, OPEN, CHDIR } kind; int fd, to, flags, mode; char *path; };
struct actions { int n; struct action a[64]; };
struct spawn_attr { int flags, pgroup; };
static int sh_fa_init(struct actions **f) { return (*f = calloc(1, sizeof **f)) ? 0 : A_ENOMEM; }
static int sh_fa_destroy(struct actions **f) {
  for (int i = 0; i < (*f)->n; i++) free((*f)->a[i].path);
  free(*f);
  *f = 0;
  return 0;
}
static int fa_add(struct actions **f, struct action a) {
  if (a.fd < 0 || a.to < 0 || a.fd >= 10240 || a.to >= 10240) return A_EBADF; // OPEN_MAX
  if ((*f)->n == 64) return A_ENOMEM;
  (*f)->a[(*f)->n++] = a;
  return 0;
}
static int sh_fa_adddup2(struct actions **f, int fd, int to) { return fa_add(f, (struct action){ DUP2, fd, to }); }
static int sh_fa_addclose(struct actions **f, int fd) { return fa_add(f, (struct action){ CLOSE, fd }); }
static int sh_fa_addopen(struct actions **f, int fd, const char *p, int fl, uint16_t mode) { return fa_add(f, (struct action){ OPEN, fd, 0, fl, mode, strdup(p) }); }
static int sh_fa_addchdir_np(struct actions **f, const char *p) { return fa_add(f, (struct action){ CHDIR, .path = strdup(p) }); }
static int sh_at_init(struct spawn_attr **a) { return (*a = calloc(1, sizeof **a)) ? 0 : A_ENOMEM; }
static int sh_at_destroy(struct spawn_attr **a) { free(*a); *a = 0; return 0; }
static int sh_at_setflags(struct spawn_attr **a, int16_t f) {
  int known = A_POSIX_SPAWN_SETPGROUP | A_POSIX_SPAWN_SETEXEC | A_POSIX_SPAWN_SETSID | A_POSIX_SPAWN_CLOEXEC_DEFAULT;
  if (f & ~known) die("posix_spawnattr_setflags: flags 0x%x are not in the loader", f & ~known & 0xffff);
  (*a)->flags = f;
  return 0;
}
static int sh_at_setpgroup(struct spawn_attr **a, int g) { (*a)->pgroup = g; return 0; }

// The child's part of posix_spawn; returns only on an error, with Apple's errno. keep: a descriptor to leave open.
static int spawn_child(const char *path, struct actions *f, struct spawn_attr *at, char **argv, char **envp, uint32_t mask, int keep) {
  int flags = at ? at->flags : 0;
  static char used[10240];
  if (flags & A_POSIX_SPAWN_SETSID && setsid() < 0) return a_errno(errno);
  if (flags & A_POSIX_SPAWN_SETPGROUP && setpgid(0, at->pgroup)) return a_errno(errno);
  for (int i = 0; f && i < f->n; i++) {
    struct action *a = &f->a[i];
    if (a->kind == DUP2) {
      if (a->fd == a->to ? fcntl(a->fd, F_SETFD, 0) : dup2(a->fd, a->to) < 0) return a_errno(errno);
      used[a->to] = 1;
    } else if (a->kind == CLOSE) {
      if (close(a->fd)) return a_errno(errno);
      used[a->fd] = 0;
    } else if (a->kind == OPEN) {
      int fd = do_openat(A_AT_FDCWD, a->path, a->flags, a->mode);
      if (fd < 0) return a_errno(errno);
      if (fd != a->fd) { dup2(fd, a->fd); close(fd); }
      used[a->fd] = 1;
    } else if (chdir(a->path)) return a_errno(errno);
  }
  if (flags & A_POSIX_SPAWN_CLOEXEC_DEFAULT)
    for (int fd = 0; fd < 10240; fd++) if (!used[fd] && fd != keep) close(fd);
  for (int s = 1; s < 32; s++) if (acts[s].handler > 1) { acts[s].handler = 0; signal(A2L[s], SIG_DFL); }
  set_mask(mask);
  return do_exec(path, argv, envp);
}
static int sh_posix_spawn(int *pid, const char *path, struct actions **f, struct spawn_attr **at, char **argv, char **envp) {
  int p[2], e = 0;
  uint32_t mask = get_mask();
  if (at && *at && (*at)->flags & A_POSIX_SPAWN_SETEXEC) return spawn_child(path, f ? *f : 0, *at, argv, envp, mask, -1);
  if (pipe2(p, O_CLOEXEC)) return a_errno(errno);
  sigset_t all, old;
  sigfillset(&all);
  sigprocmask(SIG_SETMASK, &all, &old);
  int c = fork();
  if (!c) {
    int up = fcntl(p[1], F_DUPFD_CLOEXEC, 900); // away from the numbers that the actions use
    close(p[0]);
    close(p[1]);
    e = spawn_child(path, f ? *f : 0, at ? *at : 0, argv, envp ? envp : environ, mask, up);
    if (write(up, &e, sizeof e)) _exit(127);
    _exit(127);
  }
  sigprocmask(SIG_SETMASK, &old, 0);
  close(p[1]);
  if (c < 0) e = a_errno(errno);
  else if (read(p[0], &e, sizeof e) == sizeof e) waitpid(c, 0, 0);
  else { e = 0; if (pid) *pid = c; }
  close(p[0]);
  return e;
}

static int status_l2a(int s) {
  if (WIFEXITED(s)) return s & 0xff00;
  if (WIFSIGNALED(s)) return L2A[WTERMSIG(s) & 63] | (WCOREDUMP(s) ? 0x80 : 0);
  if (WIFSTOPPED(s)) return 0x7f | L2A[WSTOPSIG(s) & 63] << 8;
  return 0x7f | A_SIGCONT << 8;
}
static void rusage_out(const struct rusage *l, struct a_rusage *a) {
  *a = (struct a_rusage){ .ru_utime = { l->ru_utime.tv_sec, l->ru_utime.tv_usec }, .ru_stime = { l->ru_stime.tv_sec, l->ru_stime.tv_usec } };
  memcpy(a->ru_long, &l->ru_maxrss, sizeof a->ru_long); // the same 14 fields in the same order
  a->ru_long[0] *= 1024;                                // bytes on macOS, KB on Linux
}
static int sh_wait4(int pid, int *status, int opt, struct a_rusage *ru) {
  int s, l = 0;
  struct rusage r;
  if (opt & ~(A_WNOHANG | A_WUNTRACED | A_WCONTINUED)) return FAIL(A_EINVAL);
  if (opt & A_WNOHANG) l |= WNOHANG;
  if (opt & A_WUNTRACED) l |= WUNTRACED;
  if (opt & A_WCONTINUED) l |= WCONTINUED;
  int c = RET(wait4(pid, &s, l, &r));
  if (c > 0 && status) *status = status_l2a(s);
  if (c > 0 && ru) rusage_out(&r, ru);
  return c;
}
static int sh_waitpid(int pid, int *status, int opt) { return sh_wait4(pid, status, opt, 0); }
static int sh_waitid(int type, uint32_t id, struct a_siginfo *a, int opt) {
  siginfo_t s = { 0 };
  int l = 0;
#define F(n) if (opt & A_##n) l |= n;
  F(WNOHANG) F(WEXITED) F(WSTOPPED) F(WCONTINUED) F(WNOWAIT)
#undef F
  if (!l || opt & ~0x3f) return FAIL(A_EINVAL);
  int r = RET(waitid(type, id, &s, l)); // P_ALL, P_PID and P_PGID are the same
  if (r || !a) return r;
  memset(a, 0, sizeof *a);
  if (s.si_pid) *a = (struct a_siginfo){ .signo = A_SIGCHLD, .code = s.si_code, .pid = s.si_pid, .uid = s.si_uid,
    .status = s.si_code == CLD_EXITED ? s.si_status : L2A[s.si_status & 63] };
  return 0;
}

static int rlimit_l(int r) {
  static const int8_t t[] = { RLIMIT_CPU, RLIMIT_FSIZE, RLIMIT_DATA, RLIMIT_STACK, RLIMIT_CORE, RLIMIT_AS, RLIMIT_MEMLOCK, RLIMIT_NPROC, RLIMIT_NOFILE };
  r &= ~0x1000; // _RLIMIT_POSIX_FLAG
  return r < 0 || r > 8 ? -1 : t[r];
}
static int sh_getrlimit(int r, struct a_rlimit *a) {
  struct rlimit l;
  if ((r = rlimit_l(r)) < 0) return FAIL(A_EINVAL);
  if (r == RLIMIT_STACK) { *a = (struct a_rlimit){ stack_soft, stack_hard }; return 0; }
  if (RET(getrlimit(r, &l))) return -1;
  a->rlim_cur = l.rlim_cur == RLIM_INFINITY ? A_RLIM_INFINITY : l.rlim_cur;
  a->rlim_max = l.rlim_max == RLIM_INFINITY ? A_RLIM_INFINITY : l.rlim_max;
  return 0;
}
static int sh_setrlimit(int r, const struct a_rlimit *a) {
  if ((r = rlimit_l(r)) < 0 || a->rlim_cur > a->rlim_max) return FAIL(A_EINVAL);
  if (r == RLIMIT_STACK) { // the main stack grows or shrinks at once, as in xnu
    if (a->rlim_max > stack_hard) return FAIL(A_EPERM);
    uint64_t n = ROUND(a->rlim_cur);
    if (n > MAXSSIZ - PAGE) n = MAXSSIZ - PAGE;
    if (n > stack_soft) mprotect((void *)(stack_top - n), n - stack_soft, PROT_READ | PROT_WRITE);
    else mprotect((void *)(stack_top - stack_soft), stack_soft - n, PROT_NONE);
    stack_soft = n, stack_hard = a->rlim_max;
    return 0;
  }
  struct rlimit l = { a->rlim_cur == A_RLIM_INFINITY ? RLIM_INFINITY : a->rlim_cur, a->rlim_max == A_RLIM_INFINITY ? RLIM_INFINITY : a->rlim_max };
  return RET(setrlimit(r, &l));
}
static int sh_getrusage(int who, struct a_rusage *a) {
  struct rusage l;
  if (RET(getrusage(who, &l))) return -1; // RUSAGE_SELF 0 and RUSAGE_CHILDREN -1 are the same
  rusage_out(&l, a);
  return 0;
}

// ---------------------------------------------------------------- memory

static struct { uint64_t at, len; } jit[64];
static int njit;

static void *sh_mmap(void *addr, size_t len, int prot, int fl, int fd, off_t off) { // as xnu, bsd/kern/kern_mman.c
  uint64_t a = (uint64_t)addr;
  int fixed = fl & A_MAP_FIXED, anon = fl & A_MAP_ANON, known = A_MAP_SHARED | A_MAP_PRIVATE | A_MAP_FIXED | A_MAP_JIT | A_MAP_ANON | A_MAP_NORESERVE | A_MAP_NOEXTEND | A_MAP_HASSEMAPHORE | A_MAP_NOCACHE;
#define MFAIL(e) ({ T.err = (e); return MAP_FAILED; })
  if (!len || !(fl & (A_MAP_SHARED | A_MAP_PRIVATE)) || off % PAGE || fl & ~known || len > 1ul << 47) MFAIL(A_EINVAL);
  if (anon && fd != -1 && fd & 0x00ffffff) MFAIL(A_EINVAL); // only a VM tag in the high byte
  if (fl & A_MAP_JIT && (fixed || fl & A_MAP_SHARED || !anon)) MFAIL(A_EINVAL);
  if (fixed && a % PAGE) MFAIL(A_EINVAL);
  if (fixed && a < FOUR_GB) MFAIL(A_ENOMEM); // below the page zero
  prot &= 7;
  if (prot & 6) prot |= PROT_READ;
  if ((prot & 6) == 6 && !(fl & A_MAP_JIT)) MFAIL(A_EACCES); // write and execute at the same time
  len = ROUND(len), a = ROUND(a);
  int lf = (fl & A_MAP_SHARED ? MAP_SHARED : MAP_PRIVATE | MAP_NORESERVE) | MAP_FIXED;
  struct stat st = { 0 };
  if (!anon) {
    if (fstat(fd, &st)) MFAIL(a_errno(errno));
    if (S_ISCHR(st.st_mode)) MFAIL(A_ENODEV);
    void *t = mmap(0, len, prot, lf & ~MAP_FIXED, fd, off); // the checks of the access mode
    if (t == MAP_FAILED) MFAIL(a_errno(errno));
    munmap(t, len);
  }
  char *p = fixed ? (char *)a : reserve(a < FOUR_GB ? 0 : a, len);
  if (p == MAP_FAILED || mmap(p, len, prot, lf | MAP_ANONYMOUS, -1, 0) == MAP_FAILED) MFAIL(a_errno(errno));
  // Linux has 4 KB pages: after the last page of the file the rest of the 16 KB page stays zero memory.
  uint64_t have = st.st_size > off ? (st.st_size - off + 4095) & ~4095ul : 0;
  if (have > len) have = len;
  if (!anon && have && mmap(p, have, prot, lf, fd, off) == MAP_FAILED) MFAIL(a_errno(errno));
  if (fl & A_MAP_JIT && njit < 64) jit[njit].at = (uint64_t)p, jit[njit++].len = len;
  return p;
}
static int sh_munmap(void *p, size_t len) {
  if ((uint64_t)p % PAGE || !len) return FAIL(A_EINVAL);
  return RET(munmap(p, ROUND(len)));
}
static int sh_mprotect(void *p, size_t len, int prot) {
  uint64_t a = (uint64_t)p;
  if (a % PAGE) return FAIL(A_EINVAL);
  len = ROUND(len), prot &= 7;
  if (prot & 6) prot |= PROT_READ;
  if ((prot & 6) == 6) {
    int ok = 0;
    for (int i = 0; i < njit; i++) ok |= a - jit[i].at < jit[i].len;
    if (!ok) return FAIL(A_EACCES);
  }
  for (struct image *m = images; m; m = m->next) // not more than the maxprot of a segment
    for (int k = 0; k < m->nseg; k++) {
      uint64_t s = m->seg[k].vmaddr + m->slide;
      if (m->seg[k].max && a < s + m->seg[k].vmsize && s < a + len && prot & ~m->seg[k].max) return FAIL(A_EACCES);
    }
  return RET(mprotect(p, len, prot));
}
static int sh_madvise(void *p, size_t len, int advice) {
  if (advice < 0 || advice > A_MADV_ZERO) return FAIL(A_EINVAL);
  // On macOS the content stays after MADV_DONTNEED, on Linux it is zero: only MADV_ZERO does something here.
  return advice == A_MADV_ZERO ? RET(madvise(p, ROUND(len), MADV_DONTNEED)) : 0;
}
static int sh_getpagesize(void) { return PAGE; }
static long sh_sysconf(int n) {
  switch (n) {
    case A__SC_PAGESIZE: return PAGE;
    case A__SC_NPROCESSORS_CONF: return sysconf(_SC_NPROCESSORS_CONF);
    case A__SC_NPROCESSORS_ONLN: return sysconf(_SC_NPROCESSORS_ONLN);
    case A__SC_OPEN_MAX: return sysconf(_SC_OPEN_MAX);
    case A__SC_ARG_MAX: return 1048576;
    case A__SC_CLK_TCK: return 100;
    case A__SC_PHYS_PAGES: return sysconf(_SC_PHYS_PAGES) / (PAGE / sysconf(_SC_PAGESIZE));
  }
  dprintf(2, "macloader: sysconf(%d) is not in the loader, it fails with EINVAL\n", n);
  return FAIL(A_EINVAL);
}
// Only the features of the processor, which are those of the one that qemu imitates.
static int sh_sysctlbyname(const char *name, void *old, size_t *size, void *new, size_t new_size) {
  static const struct { const char *name; int type; unsigned long bit; } cpu[] = {
    { "hw.optional.arm.FEAT_AES", AT_HWCAP, HWCAP_AES }, { "hw.optional.arm.FEAT_PMULL", AT_HWCAP, HWCAP_PMULL },
    { "hw.optional.arm.FEAT_SHA1", AT_HWCAP, HWCAP_SHA1 }, { "hw.optional.arm.FEAT_SHA256", AT_HWCAP, HWCAP_SHA2 },
    { "hw.optional.armv8_crc32", AT_HWCAP, HWCAP_CRC32 }, { "hw.optional.arm.FEAT_LSE", AT_HWCAP, HWCAP_ATOMICS },
    { "hw.optional.arm.FEAT_DotProd", AT_HWCAP, HWCAP_ASIMDDP }, { "hw.optional.arm.FEAT_SHA512", AT_HWCAP, HWCAP_SHA512 },
    { "hw.optional.arm.FEAT_SHA3", AT_HWCAP, HWCAP_SHA3 }, { "hw.optional.arm.FEAT_I8MM", AT_HWCAP2, HWCAP2_I8MM },
  };
  if (new || new_size) return FAIL(A_EPERM);
  for (size_t i = 0; i < sizeof cpu / sizeof cpu[0]; i++) {
    if (strcmp(name, cpu[i].name)) continue;
    int value = (getauxval(cpu[i].type) & cpu[i].bit) != 0;
    if (size && old && *size < sizeof value) return FAIL(A_ENOMEM);
    if (old) memcpy(old, &value, sizeof value);
    if (size) *size = sizeof value;
    return 0;
  }
  dprintf(2, "macloader: sysctlbyname(%s) is not in the loader, it fails with ENOENT\n", name);
  return FAIL(A_ENOENT);
}
static void *check_alloc(void *p) { if (!p) T.err = A_ENOMEM; return p; }
static void *sh_malloc(size_t n) { return check_alloc(malloc(n)); }
static void *sh_calloc(size_t a, size_t b) { return check_alloc(calloc(a, b)); }
static void *sh_realloc(void *p, size_t n) { return check_alloc(realloc(p, n ? n : 1)); } // size 0 does not give null on macOS
static void sh_bzero(void *p, size_t n) { memset(p, 0, n); }
static int *sh_error(void) { return &T.err; }

// ---------------------------------------------------------------- time

static int clock_l(int c) {
  switch (c) {
    case A_CLOCK_REALTIME: return CLOCK_REALTIME;
    case A_CLOCK_MONOTONIC: case A_CLOCK_UPTIME_RAW: case A_CLOCK_UPTIME_RAW_APPROX: return CLOCK_MONOTONIC;
    case A_CLOCK_MONOTONIC_RAW: case A_CLOCK_MONOTONIC_RAW_APPROX: return CLOCK_MONOTONIC_RAW;
    case A_CLOCK_PROCESS_CPUTIME_ID: return CLOCK_PROCESS_CPUTIME_ID;
    case A_CLOCK_THREAD_CPUTIME_ID: return CLOCK_THREAD_CPUTIME_ID;
  }
  return -1;
}
static int sh_clock_gettime(int c, struct timespec *t) { return (c = clock_l(c)) < 0 ? FAIL(A_EINVAL) : RET(clock_gettime(c, t)); }
static uint64_t sh_clock_gettime_nsec_np(int c) {
  struct timespec t;
  if ((c = clock_l(c)) < 0) { T.err = A_EINVAL; return 0; }
  clock_gettime(c, &t);
  return t.tv_sec * 1000000000ul + t.tv_nsec;
}
static uint64_t sh_mach_absolute_time(void) { return (uint64_t)((__uint128_t)sh_clock_gettime_nsec_np(A_CLOCK_UPTIME_RAW) * 3 / 125); } // 24 MHz
static int sh_mach_timebase_info(struct a_mach_timebase *t) { *t = (struct a_mach_timebase){ 125, 3 }; return 0; }
static int sh_gettimeofday(struct a_timeval *a, void *tz) {
  struct timeval t;
  gettimeofday(&t, 0);
  if (a) a->tv_sec = t.tv_sec, a->tv_usec = (int32_t)t.tv_usec;
  return 0;
}
static int sh_nanosleep(const struct timespec *a, struct timespec *b) { return RET(nanosleep(a, b)); }
static int sh_usleep(unsigned us) { struct timespec t = { us / 1000000, us % 1000000 * 1000l }; return RET(nanosleep(&t, 0)); }

// ---------------------------------------------------------------- environment and paths

static char *sh_getenv(const char *n) { return getenv(n); }
static int sh_setenv(const char *n, const char *v, int o) { return RET(setenv(n, v, o)); }
static int *sh_NSGetArgc(void) { return &g_argc; }
static char ***sh_NSGetArgv(void) { return &g_argv; }
static char ***sh_NSGetEnviron(void) { return &environ; }
static int sh_NSGetExecutablePath(char *b, uint32_t *n) {
  uint32_t need = strlen(exe_path) + 1;
  if (*n < need) { *n = need; return -1; }
  memcpy(b, exe_path, need);
  return 0;
}
static int sh_proc_pidpath(int pid, char *b, uint32_t n) {
  char p[40], cmd[8192], out[PATH_MAX];
  if (pid == getpid()) snprintf(out, sizeof out, "%s", real_exe);
  else {
    snprintf(p, sizeof p, "/proc/%d/cmdline", pid);
    int fd = open(p, O_RDONLY | O_CLOEXEC);
    if (fd < 0) { T.err = A_ESRCH; return 0; }
    ssize_t len = read(fd, cmd, sizeof cmd - 1), at = 0;
    close(fd);
    cmd[len < 0 ? 0 : len] = 0;
    while (at < len && strcmp(cmd + at, loader_path)) at += strlen(cmd + at) + 1; // qemu ... loader file args
    at += strlen(loader_path) + 1;
    snprintf(p, sizeof p, "/proc/%d/%s", pid, at < len ? "cwd" : "exe");
    ssize_t l = readlink(p, out, sizeof out - 1);
    if (l < 0) { T.err = A_EPERM; return 0; }
    out[l] = 0;
    if (at < len) {
      char full[PATH_MAX + 8192];
      snprintf(full, sizeof full, "%s%s%s", cmd[at] == '/' ? "" : out, cmd[at] == '/' ? "" : "/", cmd + at);
      if (!realpath(full, out)) { T.err = A_ENOENT; return 0; }
    }
  }
  if (strlen(out) + 1 > n) { T.err = A_ENOMEM; return 0; }
  strcpy(b, out);
  return (int)strlen(out);
}

// ---------------------------------------------------------------- threads

enum { ATTR_SIG = 0x54484441, MUTEX_SIG = 0x4d555458 }; // libpthread's _PTHREAD_ATTR_SIG and _PTHREAD_MUTEX_SIG
static int sh_attr_init(struct a_pthread_attr *a) { *a = (struct a_pthread_attr){ ATTR_SIG, 512 << 10 }; return 0; } // macOS: 512 KB for a thread
static int sh_attr_setstacksize(struct a_pthread_attr *a, size_t n) {
  if (a->sig != ATTR_SIG || n % PAGE || n < A_PTHREAD_STACK_MIN) return A_EINVAL;
  a->stacksize = n;
  return 0;
}
static int sh_attr_destroy(struct a_pthread_attr *a) { if (a->sig != ATTR_SIG) return A_EINVAL; a->sig = 0; return 0; }

struct start { uint64_t fn, arg, stack; uint32_t vmask; };
static void *thread_main(void *v) {
  struct start s = *(struct start *)v;
  free(v);
  T.vmask = s.vmask;
  void *mem = thread_memory();
  char *st = reserve(0, s.stack + PAGE); // the first page is the guard
  if (st == MAP_FAILED || mprotect(st + PAGE, s.stack, PROT_READ | PROT_WRITE)) die("no memory for a thread's stack of %lu bytes", s.stack);
  uint64_t r = call_on_stack((void *)s.fn, s.arg, 0, 0, 0, 0, (uint64_t)st + PAGE + s.stack);
  thread_free(mem);
  munmap(st, s.stack + PAGE);
  return (void *)r;
}
static int sh_pthread_create(pthread_t *t, const struct a_pthread_attr *a, uint64_t fn, uint64_t arg) {
  if (a && a->sig != ATTR_SIG) return A_EINVAL;
  struct start *s = malloc(sizeof *s);
  *s = (struct start){ fn, arg, a ? a->stacksize : 512 << 10, T.vmask };
  int e = pthread_create(t, 0, thread_main, s);
  return e ? a_errno(e) : 0;
}
static int sh_pthread_detach(pthread_t t) { int e = pthread_detach(t); return e ? a_errno(e) : 0; }
static int sh_pthread_join(pthread_t t, void **r) { int e = pthread_join(t, r); return e ? a_errno(e) : 0; }
static pthread_t sh_pthread_self(void) { return pthread_self(); }

// glibc's 48-byte mutex is in the opaque part of Apple's; zero is a ready mutex for both.
_Static_assert(sizeof(pthread_mutex_t) <= 56, "mutex size");
static pthread_mutex_t *mutex_of(struct a_pthread_mutex *m) {
  pthread_mutex_t *l = (void *)m->opaque;
  if (m->sig == A__PTHREAD_RECURSIVE_MUTEX_SIG_init || m->sig == A__PTHREAD_ERRORCHECK_MUTEX_SIG_init) {
    static pthread_mutex_t once = PTHREAD_MUTEX_INITIALIZER;
    pthread_mutex_lock(&once);
    if (m->sig != MUTEX_SIG) {
      pthread_mutexattr_t a;
      pthread_mutexattr_init(&a);
      pthread_mutexattr_settype(&a, m->sig == A__PTHREAD_RECURSIVE_MUTEX_SIG_init ? PTHREAD_MUTEX_RECURSIVE : PTHREAD_MUTEX_ERRORCHECK);
      pthread_mutex_init(l, &a);
      m->sig = MUTEX_SIG;
    }
    pthread_mutex_unlock(&once);
  }
  return m->sig == A__PTHREAD_MUTEX_SIG_init || m->sig == MUTEX_SIG ? l : 0;
}
static int sh_mutex_init(struct a_pthread_mutex *m, const void *attr) {
  if (attr) die("pthread_mutex_init with attributes is not in the loader");
  memset(m, 0, sizeof *m);
  m->sig = MUTEX_SIG;
  return 0;
}
static int sh_mutex_lock(struct a_pthread_mutex *m) { pthread_mutex_t *l = mutex_of(m); int e = l ? pthread_mutex_lock(l) : EINVAL; return e ? a_errno(e) : 0; }
static int sh_mutex_unlock(struct a_pthread_mutex *m) { pthread_mutex_t *l = mutex_of(m); int e = l ? pthread_mutex_unlock(l) : EINVAL; return e ? a_errno(e) : 0; }
static int sh_mutex_trylock(struct a_pthread_mutex *m) { pthread_mutex_t *l = mutex_of(m); int e = l ? pthread_mutex_trylock(l) : EINVAL; return e ? a_errno(e) : 0; }

// Apple's condition has 40 bytes after its signature, too few for glibc's. The count of signals is what a thread waits on.
struct a_pthread_cond { int64_t sig; int32_t count; char opaque[36]; };
enum { COND_SIG_INIT = 0x3CB0B1BB }; // PTHREAD_COND_INITIALIZER
static int cond_wait(struct a_pthread_cond *c, struct a_pthread_mutex *m, const struct a_timespec *rel) {
  if (c->sig != COND_SIG_INIT) return A_EINVAL;
  int n = atomic_load((_Atomic int *)&c->count);
  int e = sh_mutex_unlock(m);
  if (e) return e;
  int late = syscall(SYS_futex, &c->count, FUTEX_WAIT_PRIVATE, n, rel, 0, 0) < 0 && errno == ETIMEDOUT;
  e = sh_mutex_lock(m);
  return e ? e : late ? a_errno(ETIMEDOUT) : 0;
}
static int cond_wake(struct a_pthread_cond *c, int n) {
  if (c->sig != COND_SIG_INIT) return A_EINVAL;
  atomic_fetch_add((_Atomic int *)&c->count, 1);
  syscall(SYS_futex, &c->count, FUTEX_WAKE_PRIVATE, n, 0, 0, 0);
  return 0;
}
static int sh_cond_wait(struct a_pthread_cond *c, struct a_pthread_mutex *m) { return cond_wait(c, m, 0); }
static int sh_cond_timedwait_rel(struct a_pthread_cond *c, struct a_pthread_mutex *m, const struct a_timespec *t) { return cond_wait(c, m, t); }
static int sh_cond_signal(struct a_pthread_cond *c) { return cond_wake(c, 1); }
static int sh_cond_broadcast(struct a_pthread_cond *c) { return cond_wake(c, INT_MAX); }
static int sh_pthread_once(struct a_pthread_once *o, void (*f)(void)) {
  if (o->sig != A__PTHREAD_ONCE_SIG_init) return A_EINVAL;
  int zero = 0;
  if (atomic_compare_exchange_strong((_Atomic int *)&o->state, &zero, 1)) {
    f();
    atomic_store((_Atomic int *)&o->state, 2);
  }
  while (atomic_load((_Atomic int *)&o->state) != 2) sched_yield();
  return 0;
}
static int sh_sched_yield(void) { return RET(sched_yield()); }

// ---------------------------------------------------------------- dl

static void dl_fail(const char *f, ...) {
  va_list a;
  va_start(a, f);
  vsnprintf(dl_msg, sizeof dl_msg, f, a);
  va_end(a);
  dl_err = dl_msg;
}
// The image that called a shim. With trace on, the return address is in the list of calls.
static struct image *caller(void *ra) {
  struct image *m = image_of(ra == (void *)trace_ret ? T.calls[T.ncalls - 1].lr : (uint64_t)ra);
  return m ? m : images;
}
#define CALLER caller(__builtin_return_address(0))

static void *sh_dlopen(const char *path, int mode) {
  jmp_buf jb;
  struct image *from = CALLER, *im = 0;
  if (!path) return (void *)-2l; // the same as RTLD_DEFAULT
  if (mode & A_RTLD_NOLOAD) {
    if (!strcmp(path, libsystem.path)) return &libsystem;
    for (struct image *m = images; m; m = m->next) if (!strcmp(m->path, path)) im = m;
    if (!im) dl_fail("dlopen(%s, 0x%04x): image not already loaded", path, mode);
    return im;
  }
  if (setjmp(jb)) {
    load_fail = 0;
    char m[900];
    snprintf(m, sizeof m, "%s", dl_msg);
    dl_fail("dlopen(%s, 0x%04x): %s", path, mode, m);
    return 0;
  }
  load_fail = &jb;
  if (strchr(path, '/')) im = load_library(from, path, 0);
  else { // a plain name: /usr/lib, then the current folder
    char p[PATH_MAX];
    snprintf(p, sizeof p, "/usr/lib/%s", path);
    im = !strcmp(p, libsystem.path) ? &libsystem : load_library(from, path, 0);
  }
  load_fail = 0;
  run_inits(im);
  return im;
}
static uint64_t find_deep(struct image *im, const char *name) {
  uint64_t a = find_export(im, name);
  for (int i = 0; !a && i < im->ndep; i++) if (im->dep[i].im) a = find_deep(im->dep[i].im, name);
  return a;
}
static void *sh_dlsym(void *h, const char *name) {
  char sym[1024];
  uint64_t a = 0;
  long k = (long)h;
  snprintf(sym, sizeof sym, "_%s", name);
  if (k == -2) a = find_flat(sym);
  else if (k == -5) a = find_export(images, sym);
  else if (k == -1 || k == -3) {
    struct image *m = CALLER;
    for (m = k == -1 ? m->next : m; m && !a; m = m->next) a = find_export(m, sym);
    if (!a) a = find_export(&libsystem, sym);
  } else if (h == &libsystem) a = find_export(&libsystem, sym);
  else {
    struct image *m = images;
    while (m && m != h) m = m->next;
    if (!m) { dl_fail("dlsym(%p, %s): invalid handle", h, name); return 0; }
    a = find_deep(m, sym);
  }
  if (!a) dl_fail("dlsym(%p, %s): symbol not found", h, name);
  return (void *)a;
}
static int sh_dlclose(void *h) { return 0; }
static char *sh_dlerror(void) { char *e = dl_err; dl_err = 0; return e; }
static const char *shim_name(uint64_t a);
static int sh_dladdr(void *p, struct a_dl_info *i) {
  struct image *im = image_of((uint64_t)p);
  uint64_t s = 0;
  const char *n = im ? symbol_of(im, (uint64_t)p, &s) : shim_name((uint64_t)p);
  if (!im && !n) return 0;
  if (!im) s = (uint64_t)p;
  *i = (struct a_dl_info){ im ? im->path : libsystem.path, im ? (void *)im->base : 0, n && *n == '_' ? n + 1 : n, n ? (void *)s : 0 };
  return 1;
}

// ---------------------------------------------------------------- stdio, text, random

// The output of a printf format with Apple's variadic arguments (8-byte slots). The caller frees it.
static char *format(const char *f, const uint64_t *va, size_t *len) {
  char *out = 0;
  FILE *o = open_memstream(&out, len);
  while (*f) {
    if (*f != '%') { fputc(*f++, o); continue; }
    char s[128] = "%";
    int k = 1, l = 0, h = 0, wide = 0;
    const char *start = f++;
    while (*f && strchr("-+ #0'", *f) && k < 20) s[k++] = *f++;
    if (*f == '*') k += sprintf(s + k, "%d", (int)*va++), f++;
    else while (isdigit((unsigned char)*f) && k < 40) s[k++] = *f++;
    if (*f == '$') die("printf: positional arguments (%%1$) are not in the loader");
    if (*f == '.') {
      f++;
      if (*f == '*') { int p = (int)*va++; f++; if (p >= 0) k += sprintf(s + k, ".%d", p); }
      else for (s[k++] = '.'; isdigit((unsigned char)*f) && k < 60;) s[k++] = *f++;
    }
    for (;; f++) {
      if (*f == 'l') wide = 1, l = 1;
      else if (*f == 'q' || *f == 'j' || *f == 'z' || *f == 't') l = 1;
      else if (*f == 'h') h++;
      else if (*f != 'L') break;
    }
    char c = *f ? *f++ : 0;
    if (c == 'D' || c == 'O' || c == 'U') l = 1, c = tolower(c);
    if (c == 'C' || c == 'S') wide = 1, c = tolower(c);
    double d;
    switch (c) {
      case 'd': case 'i': case 'o': case 'u': case 'x': case 'X':
        if (l) { strcpy(s + k, "ll?"); s[k + 2] = c; fprintf(o, s, (long long)*va++); }
        else { memcpy(s + k, "hh", 2); k += h > 2 ? 2 : h; s[k] = c, s[k + 1] = 0; fprintf(o, s, (int)*va++); }
        break;
      case 'e': case 'E': case 'f': case 'F': case 'g': case 'G': case 'a': case 'A': // long double is double
        memcpy(&d, va++, 8);
        s[k] = c, s[k + 1] = 0;
        fprintf(o, s, d);
        break;
      case 'c':
        strcpy(s + k, wide ? "lc" : "c");
        fprintf(o, s, (int)*va++);
        break;
      case 's':
        strcpy(s + k, wide ? "ls" : "s");
        fprintf(o, s, (void *)*va++);
        break;
      case 'p': { // null is 0x0 on macOS
        uint64_t v = *va++;
        strcpy(s + k, v ? "#llx" : "s");
        if (v) { memmove(s + 2, s + 1, k + 4); s[1] = '#'; s[k + 1] = 'l', s[k + 2] = 'l', s[k + 3] = 'x', s[k + 4] = 0; fprintf(o, s, v); }
        else fprintf(o, s, "0x0");
        break;
      }
      case 'n': fflush(o); if (l) *(long *)*va++ = *len; else *(int *)*va++ = (int)*len; break;
      case '%': fputc('%', o); break;
      default: die("printf: the conversion '%.*s' is not in the loader", (int)(f - start), start);
    }
  }
  fclose(o);
  return out;
}
__attribute__((used)) static int im_printf(const char *f, const uint64_t *va) {
  size_t n;
  char *s = format(f, va, &n);
  size_t w = fwrite(s, 1, n, stdout);
  free(s);
  return w == n ? (int)n : FAIL(a_errno(errno));
}
__attribute__((used)) static int im_snprintf(char *b, size_t size, const char *f, const uint64_t *va) {
  size_t n;
  char *s = format(f, va, &n);
  if (size) { size_t c = n < size ? n : size - 1; memcpy(b, s, c); b[c] = 0; }
  free(s);
  return (int)n;
}
static int sh_puts(const char *s) { return RET(puts(s)); }
static int sh_putchar(int c) { return RET(putchar(c)); }
static int sh_fflush(void *f) {
  if (f) die("fflush of a FILE is not in the loader (it has no FILE), only fflush(NULL)");
  return RET(fflush(stdout));
}
static double sh_strtod(const char *s, char **e) { errno = 0; double d = strtod(s, e); if (errno) T.err = a_errno(errno); return d; }
static void sh_arc4random_buf(void *p, size_t n) { for (ssize_t r; n; p = (char *)p + r, n -= r) if ((r = getrandom(p, n, 0)) < 0) die("getrandom: %s", strerror(errno)); }
static int sh_getentropy(void *p, size_t n) { if (n > 256) return FAIL(A_EINVAL); sh_arc4random_buf(p, n); return 0; }
static void sh_icache(char *p, size_t n) { __builtin___clear_cache(p, p + n); }
static void sh_stub_binder(void) { die("dyld_stub_binder was called; the loader binds lazy symbols at the start"); }

// ---------------------------------------------------------------- sockets

static uint8_t no_sigpipe[65536 / 8]; // the sockets with SO_NOSIGPIPE, one bit each
#define NO_SIGPIPE(fd) ((fd) >= 0 && (fd) < 65536 && no_sigpipe[(fd) / 8] >> ((fd) % 8) & 1)

// Apple's sockaddr has a length byte and then the family in one byte; the rest is the same.
static socklen_t addr_a2l(const uint8_t *a, unsigned n, struct sockaddr_storage *l) {
  memset(l, 0, sizeof *l);
  if (n > sizeof *l) n = sizeof *l;
  memcpy(l, a, n);
  l->ss_family = a[1] == A_AF_INET6 ? AF_INET6 : a[1];
  return n;
}
static void addr_l2a(const struct sockaddr_storage *l, socklen_t n, uint8_t *a, unsigned *size) {
  uint8_t b[sizeof *l];
  if (!a) return;
  memcpy(b, l, sizeof b);
  b[0] = n, b[1] = l->ss_family == AF_INET6 ? A_AF_INET6 : l->ss_family;
  memcpy(a, b, n < *size ? n : *size);
  *size = n;
}
static int sh_socket(int family, int kind, int protocol) {
  int fd = RET(socket(family == A_AF_INET6 ? AF_INET6 : family, kind, protocol));
  if (fd >= 0 && fd < 65536) no_sigpipe[fd / 8] &= ~(1 << fd % 8);
  return fd;
}
static int sh_connect(int fd, const uint8_t *a, unsigned n) { struct sockaddr_storage l; socklen_t k = addr_a2l(a, n, &l); return RET(connect(fd, (void *)&l, k)); }
static int sh_bind(int fd, const uint8_t *a, unsigned n) { struct sockaddr_storage l; socklen_t k = addr_a2l(a, n, &l); return RET(bind(fd, (void *)&l, k)); }
static int sh_listen(int fd, int n) { return RET(listen(fd, n)); }
static int sh_accept(int fd, uint8_t *a, unsigned *size) {
  struct sockaddr_storage l;
  socklen_t n = sizeof l;
  int r = RET(accept4(fd, (void *)&l, &n, fcntl(fd, F_GETFL) & O_NONBLOCK ? SOCK_NONBLOCK : 0)); // O_NONBLOCK is inherited on macOS
  if (r < 0) return r;
  if (r < 65536) no_sigpipe[r / 8] &= ~(1 << r % 8);
  addr_l2a(&l, n, a, size);
  return r;
}
static ssize_t sh_sendto(int fd, const void *p, size_t n, int flags, const uint8_t *a, unsigned size) {
  struct sockaddr_storage l;
  if (flags) die("sendto with flags %#x is not in the loader", flags);
  socklen_t k = a ? addr_a2l(a, size, &l) : 0;
  return RET(sendto(fd, p, n, NO_SIGPIPE(fd) ? MSG_NOSIGNAL : 0, a ? (void *)&l : 0, k));
}
static ssize_t sh_recvfrom(int fd, void *p, size_t n, int flags, uint8_t *a, unsigned *size) {
  struct sockaddr_storage l;
  socklen_t k = sizeof l;
  if (flags) die("recvfrom with flags %#x is not in the loader", flags);
  ssize_t r = RET(recvfrom(fd, p, n, 0, (void *)&l, &k));
  if (r >= 0 && a) addr_l2a(&l, k, a, size);
  return r;
}
static int sh_shutdown(int fd, int how) { return RET(shutdown(fd, how)); }
static int sh_getsockname(int fd, uint8_t *a, unsigned *size) {
  struct sockaddr_storage l;
  socklen_t n = sizeof l;
  int r = RET(getsockname(fd, (void *)&l, &n));
  if (!r) addr_l2a(&l, n, a, size);
  return r;
}
static int sh_getpeername(int fd, uint8_t *a, unsigned *size) {
  struct sockaddr_storage l;
  socklen_t n = sizeof l;
  int r = RET(getpeername(fd, (void *)&l, &n));
  if (!r) addr_l2a(&l, n, a, size);
  return r;
}
// Linux's level and name of an option; false for one that is not in the loader.
static int opt_a2l(int level, int name, int *l, int *n) {
  *l = level, *n = name;
  if (level == A_SOL_SOCKET) {
    *l = SOL_SOCKET;
    *n = name == A_SO_REUSEADDR ? SO_REUSEADDR : name == A_SO_KEEPALIVE ? SO_KEEPALIVE : name == A_SO_BROADCAST ? SO_BROADCAST : name == A_SO_ERROR ? SO_ERROR : -1;
  } else if (level == IPPROTO_IPV6 && name == A_IPV6_V6ONLY) *n = IPV6_V6ONLY;
  else if (level != IPPROTO_TCP || name != TCP_NODELAY) *n = -1;
  if (*n < 0) dprintf(2, "macloader: socket option %#x of level %#x is not in the loader, it fails with ENOPROTOOPT\n", name, level);
  return *n >= 0;
}
static int sh_setsockopt(int fd, int level, int name, const int *v, unsigned size) {
  int l, n;
  if (level == A_SOL_SOCKET && name == A_SO_NOSIGPIPE && fd >= 0 && fd < 65536) {
    if (*v) no_sigpipe[fd / 8] |= 1 << fd % 8; else no_sigpipe[fd / 8] &= ~(1 << fd % 8);
    return 0;
  }
  return opt_a2l(level, name, &l, &n) ? RET(setsockopt(fd, l, n, v, size)) : FAIL(A_ENOPROTOOPT);
}
static int sh_getsockopt(int fd, int level, int name, int *v, unsigned *size) {
  int l, n;
  if (!opt_a2l(level, name, &l, &n)) return FAIL(A_ENOPROTOOPT);
  int r = RET(getsockopt(fd, l, n, v, size));
  if (!r && l == SOL_SOCKET && n == SO_ERROR && *v) *v = a_errno(*v);
  return r;
}

struct a_addrinfo { int flags, family, kind, protocol; unsigned size; char *canonical; uint8_t *address; struct a_addrinfo *next; };
static int sh_getaddrinfo(const char *name, const char *service, const struct a_addrinfo *h, struct a_addrinfo **out) {
  struct addrinfo hints = { 0 }, *first;
  if (h) {
    if (h->flags) die("getaddrinfo with flags %#x is not in the loader", h->flags);
    hints.ai_family = h->family == A_AF_INET6 ? AF_INET6 : h->family, hints.ai_socktype = h->kind, hints.ai_protocol = h->protocol;
  }
  int e = getaddrinfo(name, service, &hints, &first);
  if (e) return e == EAI_NONAME ? A_EAI_NONAME : e == EAI_NODATA ? A_EAI_NODATA : e == EAI_AGAIN ? A_EAI_AGAIN : A_EAI_FAIL;
  struct a_addrinfo **place = out;
  for (struct addrinfo *l = first; l; l = l->ai_next) {
    struct a_addrinfo *a = calloc(1, sizeof *a + sizeof(struct sockaddr_storage));
    struct sockaddr_storage s = { 0 };
    memcpy(&s, l->ai_addr, l->ai_addrlen);
    *a = (struct a_addrinfo){ 0, l->ai_family == AF_INET6 ? A_AF_INET6 : l->ai_family, l->ai_socktype, l->ai_protocol, sizeof s, 0, (uint8_t *)(a + 1), 0 };
    addr_l2a(&s, l->ai_addrlen, a->address, &a->size);
    *place = a;
    place = &a->next;
  }
  *place = 0;
  freeaddrinfo(first);
  return 0;
}
static void sh_freeaddrinfo(struct a_addrinfo *a) { while (a) { struct a_addrinfo *next = a->next; free(a); a = next; } }

// ---------------------------------------------------------------- the table of shims

// args: result, ':', arguments. i int, x hex, n 64-bit number, p address, s text, f double, v nothing, N does not return,
// V the first variadic slot
// Of CoreFoundation.
static int64_t sh_CFStringGetTypeID(void) { return 7; }
static const double sh_cf_version[1] = { 1770.0 };
static uint64_t sh_optind[1] = { 1 }, sh_stdoutp[1] = { 1 }, sh_guard[1] = { 0x1122334455667700 };
static const struct shim { const char *name; void *fn; const char *args; } shims[] = {
#define SH(n, a) { "_" #n, sh_##n, a }
#define AS(n, f, a) { "_" #n, f, a }
  SH(read, "n:ipn"), SH(write, "n:ipn"), SH(pread, "n:ipnn"), SH(open, "i:sxV"), SH(openat, "i:isxV"), SH(close, "i:i"),
  SH(fstat, "i:ip"), SH(stat, "i:sp"), SH(lstat, "i:sp"), SH(fstatat, "i:ispx"), SH(lseek, "n:ini"), SH(ftruncate, "i:in"),
  SH(chmod, "i:sx"), SH(fchmod, "i:ix"), SH(access, "i:sx"), SH(unlink, "i:s"), SH(rename, "i:ss"), SH(mkdir, "i:sx"), SH(mkstemp, "i:s"), SH(rmdir, "i:s"),
  SH(opendir, "p:s"), SH(fdopendir, "p:i"), SH(readdir, "p:p"), SH(closedir, "i:p"), SH(getcwd, "p:pn"), SH(chdir, "i:s"),
  SH(realpath, "p:sp"), SH(readlink, "n:spn"), SH(isatty, "i:i"), SH(fcntl, "i:iiV"), SH(dup2, "i:ii"), SH(pipe, "i:p"), SH(poll, "i:pii"), SH(kqueue, "i:"), SH(kevent, "i:ipipip"),
  SH(fsync, "i:i"), SH(exit, "N:i"), AS(_exit, _exit, "N:i"), SH(abort, "N:"), AS(atexit, atexit, "i:p"),
  SH(fork, "i:"), SH(execve, "i:spp"), SH(execv, "i:sp"), SH(posix_spawn, "i:pspppp"),
  AS(posix_spawn_file_actions_init, sh_fa_init, "i:p"), AS(posix_spawn_file_actions_destroy, sh_fa_destroy, "i:p"),
  AS(posix_spawn_file_actions_adddup2, sh_fa_adddup2, "i:pii"), AS(posix_spawn_file_actions_addclose, sh_fa_addclose, "i:pi"),
  AS(posix_spawn_file_actions_addopen, sh_fa_addopen, "i:pisxx"), AS(posix_spawn_file_actions_addchdir_np, sh_fa_addchdir_np, "i:ps"),
  AS(posix_spawnattr_init, sh_at_init, "i:p"), AS(posix_spawnattr_destroy, sh_at_destroy, "i:p"),
  AS(posix_spawnattr_setflags, sh_at_setflags, "i:px"), AS(posix_spawnattr_setpgroup, sh_at_setpgroup, "i:pi"),
  SH(waitpid, "i:ipx"), SH(wait4, "i:ipxp"), SH(waitid, "i:iipx"), SH(kill, "i:ii"), SH(raise, "i:i"), SH(getpid, "i:"), SH(getppid, "i:"),
  SH(setpgid, "i:ii"), SH(getpgid, "i:i"), SH(mmap, "p:pnxxin"), SH(munmap, "i:pn"), SH(mprotect, "i:pnx"), SH(madvise, "i:pni"),
  SH(getpagesize, "i:"), SH(sysconf, "n:i"), SH(sysctlbyname, "i:spppn"), SH(malloc, "p:n"), SH(calloc, "p:nn"), SH(realloc, "p:pn"), AS(free, free, "v:p"),
  AS(memcpy, memmove, "p:ppn"), AS(memmove, memmove, "p:ppn"), AS(memset, memset, "p:pxn"), AS(memcmp, memcmp, "i:ppn"), SH(bzero, "v:pn"),
  AS(strlen, strlen, "n:s"), AS(strcmp, strcmp, "i:ss"), AS(__error, sh_error, "p:"),
  SH(clock_gettime, "i:ip"), SH(clock_gettime_nsec_np, "n:i"), SH(mach_absolute_time, "n:"), SH(mach_timebase_info, "i:p"),
  SH(gettimeofday, "i:pp"), AS(tzset, tzset, "v:"), AS(localtime_r, localtime_r, "p:pp"), SH(nanosleep, "i:pp"), SH(usleep, "i:i"),
  SH(sigaction, "i:ipp"), SH(sigaltstack, "i:pp"), SH(signal, "p:ip"), SH(sigprocmask, "i:ipp"),
  SH(getrlimit, "i:ip"), SH(setrlimit, "i:ip"), SH(getrusage, "i:ip"), SH(getenv, "p:s"), SH(setenv, "i:ssi"),
  AS(_NSGetArgc, sh_NSGetArgc, "p:"), AS(_NSGetArgv, sh_NSGetArgv, "p:"), AS(_NSGetEnviron, sh_NSGetEnviron, "p:"),
  AS(_NSGetExecutablePath, sh_NSGetExecutablePath, "i:pp"), SH(proc_pidpath, "i:ipi"),
  SH(pthread_create, "i:pppp"), SH(pthread_join, "i:pp"), SH(pthread_self, "p:"), AS(pthread_attr_init, sh_attr_init, "i:p"),
  AS(pthread_attr_setstacksize, sh_attr_setstacksize, "i:pn"), AS(pthread_attr_destroy, sh_attr_destroy, "i:p"),
  AS(pthread_mutex_init, sh_mutex_init, "i:pp"), AS(pthread_mutex_lock, sh_mutex_lock, "i:p"), AS(pthread_mutex_unlock, sh_mutex_unlock, "i:p"),
  AS(pthread_mutex_trylock, sh_mutex_trylock, "i:p"), AS(pthread_cond_wait, sh_cond_wait, "i:pp"),
  AS(pthread_cond_timedwait_relative_np, sh_cond_timedwait_rel, "i:ppp"),
  AS(pthread_cond_signal, sh_cond_signal, "i:p"), AS(pthread_cond_broadcast, sh_cond_broadcast, "i:p"),
  SH(pthread_once, "i:pp"), SH(sched_yield, "i:"), SH(dlopen, "p:sx"), SH(dlsym, "p:ps"), SH(dlclose, "i:p"), SH(dlerror, "p:"), SH(dladdr, "i:pp"),
  SH(printf, "i:s"), SH(snprintf, "i:pns"), SH(puts, "i:s"), SH(putchar, "i:i"), SH(fflush, "i:p"), SH(strtod, "f:sp"),
  AS(div, div, "n:ii"), AS(ldiv, ldiv, "n:nn"), AS(toupper, toupper, "i:i"), AS(conj, conj, "f:ff"), AS(cabs, cabs, "f:ff"), AS(conjf, conjf, "f:ff"),
  AS(sin, sin, "f:f"), AS(cos, cos, "f:f"), AS(sqrt, sqrt, "f:f"), AS(pow, pow, "f:ff"),
  AS(_setjmp, _setjmp, "i:p"), AS(_longjmp, longjmp, "N:pi"),
  AS(abs, abs, "i:i"), AS(qsort, qsort, "v:pnnp"), AS(bsearch, bsearch, "p:ppnnp"), SH(arc4random_buf, "v:pn"), SH(getentropy, "i:pn"),
  SH(socket, "i:iii"), SH(connect, "i:ipi"), SH(bind, "i:ipi"), SH(listen, "i:ii"), SH(accept, "i:ipp"), SH(sendto, "n:ipnxpi"), SH(recvfrom, "n:ipnxpp"),
  SH(getaddrinfo, "i:sspp"), SH(freeaddrinfo, "v:p"), SH(pthread_detach, "i:p"),
  SH(shutdown, "i:ii"), SH(getsockname, "i:ipp"), SH(getpeername, "i:ipp"), SH(setsockopt, "i:ixxpi"), SH(getsockopt, "i:ixxpp"),
  AS(sys_icache_invalidate, sh_icache, "v:pn"), { "dyld_stub_binder", sh_stub_binder, "v:" },
  AS(__stack_chk_fail, abort, "N:"), AS(_tlv_bootstrap, abort, "N:"),
  // variables
  SH(CFStringGetTypeID, "n:"), { "_kCFCoreFoundationVersionNumber", (void *)sh_cf_version, 0 },
  { "_optind", sh_optind, 0 }, { "___stdoutp", sh_stdoutp, 0 }, { "___stack_chk_guard", sh_guard, 0 },
};
enum { NSHIMS = sizeof shims / sizeof *shims };
static uint32_t *stubs; // trace stubs, 8 words for each shim

static uint64_t shim_address(const char *symbol) {
  for (int i = 0; i < NSHIMS; i++)
    if (!strcmp(shims[i].name, symbol)) return trace && shims[i].args ? (uint64_t)(stubs + 8 * i) : (uint64_t)shims[i].fn;
  return 0;
}
static const char *shim_name(uint64_t a) {
  for (int i = 0; i < NSHIMS; i++) if (a == (trace ? (uint64_t)(stubs + 8 * i) : (uint64_t)shims[i].fn)) return shims[i].name;
  return 0;
}
static void make_stubs(void) {
  size_t n = (NSHIMS * 32 + 4095) & ~4095ul;
  stubs = mmap(0, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
  for (uint64_t i = 0; i < NSHIMS; i++) {
    uint32_t *s = stubs + 8 * i;
    s[0] = 0x58000090, s[1] = 0x580000b1, s[2] = 0xd61f0220, s[3] = 0xd503201f; // ldr x16, +16; ldr x17, +20; br x17; nop
    memcpy(s + 4, &i, 8);
    memcpy(s + 6, &(void *){ trace_common }, 8);
  }
  __builtin___clear_cache((char *)stubs, (char *)stubs + n);
  mprotect(stubs, n, PROT_READ | PROT_EXEC);
}

static int put_value(char *b, size_t n, char kind, uint64_t v, double d) {
  switch (kind) {
    case 'i': return snprintf(b, n, "%d", (int)v);
    case 'n': return snprintf(b, n, "%ld", (long)v);
    case 'x': return snprintf(b, n, "0x%x", (unsigned)v);
    case 'f': return snprintf(b, n, "%.17g", d);
    case 's':
      if (!v || (faccessat(AT_FDCWD, (char *)v, F_OK, 0) && errno == EFAULT)) return snprintf(b, n, "bad text 0x%lx", v);
      int k = snprintf(b, n, "\"%.80s\"", (char *)v);
      for (; *b; b++) if (*b < ' ') *b = '.'; // line ends
      return k;
    default: return snprintf(b, n, "0x%lx", v);
  }
}

// r: the frame of trace_common: fp, lr, x0-x8, pad, q0-q7. Returns the shim.
__attribute__((used)) static void *trace_enter(uint64_t idx, uint64_t *r) {
  const struct shim *s = &shims[idx];
  int e = errno, g = 0, f = 0;
  uint64_t sp = (uint64_t)r + 224;
  while (T.ncalls > 0 && T.ncalls <= NCALLS && T.calls[T.ncalls - 1].sp < sp) T.ncalls--; // calls that never returned
  if (T.ncalls >= NCALLS) die("trace: more than %d nested calls", NCALLS);
  struct call *c = &T.calls[T.ncalls++];
  c->name = s->name, c->lr = r[1], c->sp = sp, c->ret = s->args[0];
  size_t k = snprintf(c->text, sizeof c->text, "%s(", s->name + (*s->name == '_'));
  for (const char *a = s->args + 2; *a && k < sizeof c->text - 1; a++) {
    if (a > s->args + 2) k += snprintf(c->text + k, sizeof c->text - k, ", ");
    if (k >= sizeof c->text - 1) break;
    double d = *a == 'f' ? *(double *)(r + 12 + 2 * f++) : 0;
    uint64_t v = *a == 'f' ? 0 : *a == 'V' ? *(uint64_t *)sp : r[2 + g++];
    k += put_value(c->text + k, sizeof c->text - k, *a, v, d);
  }
  if (k < sizeof c->text - 1) strcpy(c->text + k, ")");
  if (c->ret == 'N' || !strncmp(s->name, "_exec", 5)) dprintf(2, "[%d] %s\n", getpid(), c->text);
  errno = e;
  return s->fn;
}
__attribute__((used)) static uint64_t trace_exit(uint64_t *r) {
  int e = errno;
  char v[64] = "";
  while (T.ncalls > 1 && T.calls[T.ncalls - 1].sp < (uint64_t)r + 32) T.ncalls--;
  struct call *c = &T.calls[--T.ncalls];
  if (c->ret != 'v') put_value(v, sizeof v, c->ret, r[0], *(double *)(r + 2));
  int bad = (c->ret == 'i' && (int)r[0] == -1) || (c->ret == 'n' && (long)r[0] == -1) || (c->ret == 'p' && r[0] == -1ul);
  if (bad) dprintf(2, "[%d] %s = %s, errno %d\n", getpid(), c->text, v, T.err);
  else dprintf(2, "[%d] %s%s%s\n", getpid(), c->text, *v ? " = " : "", v);
  errno = e;
  return c->lr;
}

// ---------------------------------------------------------------- start

// The main stack: 64 MB, of which 8176 KB can be used (ulimit -s), or the stacksize of LC_MAIN. At its top, as xnu
// writes it: argc, argv, 0, envp, 0, apple, 0, then the strings. Returns the address of argc.
static uint64_t *make_stack(int argc, char **argv, char **envp) {
  uint64_t size = images->entry->stacksize;
  if (size) stack_soft = ROUND(size), stack_hard = stack_soft > stack_hard ? stack_soft : stack_hard;
  uint64_t all = stack_hard > MAXSSIZ ? stack_hard + PAGE : MAXSSIZ;
  char *low = reserve(STACK_TOP - SLIDE - all, all);
  stack_top = (uint64_t)low + all;
  if (low == MAP_FAILED || mprotect((char *)stack_top - stack_soft, stack_soft, PROT_READ | PROT_WRITE)) die("no memory for the stack");
  int ne = 0;
  while (envp[ne]) ne++;
  char *apple[3], buf[PATH_MAX + 32];
  uint64_t rnd;
  sh_arc4random_buf(&rnd, 8);
  snprintf(buf, sizeof buf, "executable_path=%s", given_path);
  apple[0] = strdup(buf);
  snprintf(buf, sizeof buf, "stack_guard=0x%lx", rnd & ~0xfful);
  apple[1] = strdup(buf);
  snprintf(buf, sizeof buf, "main_stack=0x%lx,0x%lx,0x%lx,0x%lx", stack_top, stack_soft, stack_top - all, all);
  apple[2] = strdup(buf);
  size_t text = 0;
  for (int i = 0; i < argc; i++) text += strlen(argv[i]) + 1;
  for (int i = 0; i < ne; i++) text += strlen(envp[i]) + 1;
  for (int i = 0; i < 3; i++) text += strlen(apple[i]) + 1;
  size_t words = 1 + argc + 1 + ne + 1 + 3 + 1;
  if (text + words * 8 > stack_soft / 2) die("the arguments and the environment are too long");
  char *s = (char *)stack_top - text;
  uint64_t *base = (uint64_t *)(((uint64_t)s - words * 8) & ~15ul), *w = base;
  *w++ = argc;
#define PUT(v, n) for (int i = 0; i < (n); i++) { *w++ = (uint64_t)s; s = stpcpy(s, (v)[i]) + 1; } *w++ = 0
  g_argc = argc, g_argv = (char **)w;
  PUT(argv, argc);
  environ = (char **)w;
  PUT(envp, ne);
  g_apple = (char **)w;
  PUT(apple, 3);
  return base;
}

static void program(void) {
  run_inits(images);
  int (*entry)(int, char **, char **, char **) = (void *)(images->base + images->entry->entryoff);
  exit(entry(g_argc, g_argv, environ, g_apple));
}

int main(int argc, char **argv) {
  char **envp = environ, *argv0 = 0;
  static char self[PATH_MAX];
  if (argc < 2) die("usage: loader <mach-o file> [args...]   (see NOTES.md)");
  // The loader's own variables do not reach the program.
  char **keep = calloc(1, 8);
  int n = 0;
  for (char **e = envp; *e; e++) {
    char *v = strchr(*e, '=');
    if (strncmp(*e, "MACLOADER_", 10) || !v++) { keep = realloc(keep, (n + 2) * 8); keep[n++] = *e, keep[n] = 0; continue; }
    if (!strncmp(*e, "MACLOADER_TRACE=", 16)) trace = !strcmp(v, "1");
    if (!strncmp(*e, "MACLOADER_MAP=", 14)) showmap = !strcmp(v, "1");
    if (!strncmp(*e, "MACLOADER_QEMU=", 15)) qemu_cmd = v;
    if (!strncmp(*e, "MACLOADER_BIN=", 14)) loader_path = v;
    if (!strncmp(*e, "MACLOADER_ARGV0=", 16)) argv0 = v;
  }
  if (!qemu_cmd) qemu_cmd = "/usr/bin/qemu-aarch64";
  if (!loader_path) loader_path = readlink("/proc/self/exe", self, sizeof self - 1) > 0 ? self : argv[0];
  for (int s = 1; s < 32; s++) L2A[A2L[s]] = s;

  given_path = argv[1];
  char cwd[PATH_MAX];
  if (given_path[0] == '/') snprintf(exe_path, sizeof exe_path, "%s", given_path);
  else if (!getcwd(cwd, sizeof cwd) || snprintf(exe_path, sizeof exe_path, "%s/%s", cwd, given_path) >= (int)sizeof exe_path) die("the path is too long");
  uint64_t size;
  uint8_t *file = read_file(exe_path, &size);
  if (!file) die("%s: %s", given_path, strerror(errno));
  if (!realpath(exe_path, real_exe)) strcpy(real_exe, exe_path);
  if (trace) make_stubs();
  load(0, real_exe, file, size);
  if (argv0) argv[1] = argv0;
  uint64_t *sp = make_stack(argc - 1, argv + 1, keep);

  // Signals: ignored ones and the mask come from the parent.
  sigset_t m;
  sigprocmask(SIG_BLOCK, 0, &m);
  T.vmask = set_l2a(&m) & FAULTS;
  thread_memory();
  for (int s = 1; s < 32; s++) {
    struct sigaction l;
    if (!sigaction(A2L[s], 0, &l) && l.sa_handler == SIG_IGN) acts[s].handler = 1;
    if (!(BIT(s) & CANTMASK) && !(acts[s].handler == 0 && l.sa_handler == SIG_DFL && !(BIT(s) & (FAULTS | CORE)))) install(s);
  }
  sigdelset(&m, SIGSEGV);
  sigdelset(&m, SIGBUS);
  sigprocmask(SIG_SETMASK, &m, 0);
  call_on_stack(program, 0, 0, 0, 0, 0, (uint64_t)sp);
}
