/* The part of a C library that the C files of tests/abi and tests/link need, for WebAssembly:
   clang has none. tests/libraries takes the real one, wasi-libc. */
#include <stdarg.h>
#include <stddef.h>

typedef struct { const void *data; size_t size; } Piece;
__attribute__((import_module("wasi_snapshot_preview1"), import_name("fd_write")))
int host_write(int file, const Piece *pieces, size_t count, size_t *written);

void *memcpy(void *to, const void *from, size_t n) {
    for (size_t i = 0; i < n; i++) ((char *)to)[i] = ((const char *)from)[i];
    return to;
}
void *memset(void *to, int c, size_t n) {
    for (size_t i = 0; i < n; i++) ((char *)to)[i] = (char)c;
    return to;
}
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }

/* Memory is never given back. */
void *malloc(size_t n) {
    static size_t next, end;
    n = (n + 15) & ~(size_t)15;
    if (n > end - next) {
        size_t pages = n / 65536 + 1;
        next = __builtin_wasm_memory_grow(0, pages) * 65536;
        end = next + pages * 65536;
    }
    next += n;
    return (void *)(next - n);
}
void free(void *p) { (void)p; }

/* The whole powers that parts.c takes. */
double pow(double x, double n) { double r = 1; while (n-- > 0) r *= x; return r; }

void qsort(void *base, size_t n, size_t size, int (*order)(const void *, const void *)) {
    char *v = base, t;
    for (size_t i = 1; i < n; i++)
        for (size_t k = i * size; k > 0 && order(v + k - size, v + k) > 0; k -= size)
            for (size_t b = 0; b < size; b++) { t = v[k + b]; v[k + b] = v[k + b - size]; v[k + b - size] = t; }
}

/* With %d, %lld and %s. */
int printf(const char *text, ...) {
    char line[1000];
    int n = 0;
    va_list args;
    va_start(args, text);
    for (; *text; text++) {
        if (*text != '%') { line[n++] = *text; continue; }
        text++;
        if (*text == 's') {
            for (const char *s = va_arg(args, const char *); *s; s++) line[n++] = *s;
            continue;
        }
        long long v = *text == 'd' ? va_arg(args, int) : va_arg(args, long long);
        if (*text == 'l') text += 2;
        unsigned long long left = v < 0 ? -(unsigned long long)v : v;
        char digits[24];
        int k = 0;
        do { digits[k++] = '0' + left % 10; left /= 10; } while (left);
        if (v < 0) line[n++] = '-';
        while (k) line[n++] = digits[--k];
    }
    va_end(args);
    Piece piece = { line, n };
    size_t written;
    host_write(1, &piece, 1, &written);
    return n;
}
int fflush(void *file) { (void)file; return 0; }

/* What clang calls for setjmp and longjmp (tool-conventions, SetjmpLongjmp.md). */
typedef struct { void *call; unsigned label; struct { void *place; int value; } thrown; } Jump;
void __wasm_setjmp(Jump *j, unsigned label, void *call) { j->call = call; j->label = label; }
unsigned __wasm_setjmp_test(Jump *j, void *call) { return j->call == call ? j->label : 0; }
#if __clang_major__ >= 22      /* before, clang puts it in each object file itself */
__asm__(".globl __c_longjmp\n.tagtype __c_longjmp i32\n__c_longjmp:\n");
#endif
_Noreturn void __wasm_longjmp(Jump *j, int value) {
    j->thrown.place = j;
    j->thrown.value = value ? value : 1;
    __builtin_wasm_throw(1, &j->thrown);
}
