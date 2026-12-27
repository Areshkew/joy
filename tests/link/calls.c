// C code that calls procedures of the program through pointers.
#include <stddef.h>

#ifdef _WIN32
#include <setjmp.h>
__declspec(dllimport) void *__stdcall CreateThread(void *, size_t, unsigned long (__stdcall *)(void *), void *, unsigned long, unsigned long *);
__declspec(dllimport) unsigned long __stdcall WaitForSingleObject(void *, unsigned long);
#define JUMP longjmp
#elif defined __wasm__
typedef long long jmp_buf[64];
int setjmp(jmp_buf) __attribute__((returns_twice));
void longjmp(jmp_buf, int) __attribute__((noreturn));
#define _setjmp setjmp
#define JUMP longjmp
#else
typedef long long jmp_buf[64];
int _setjmp(jmp_buf) __attribute__((returns_twice));
void _longjmp(jmp_buf, int) __attribute__((noreturn));
int pthread_create(void **, void *, void *(*)(void *), void *);
int pthread_join(void *, void **);
#define JUMP _longjmp
#endif

typedef struct { int (*add)(int, int); double (*scale)(double, float); void (*missing)(void); void *data; } Table;

int use_table(const Table *t, void (*done)(void *, double)) {
    if (t->missing) return -1;
    done(t->data, t->scale(1.5, 4.0f));
    return t->add(40, 2);
}

// A C procedure that the program gives to C.
int minus(int a, int b) { return a - b; }

// down of the program calls this again.
int down_again(int n, int (*down)(int)) { return n == 0 ? 0 : down(n - 1) + 1; }

// Threads of C: each calls f with data. WebAssembly has none.
typedef struct { void (*f)(void *); void *data; } Work;
#ifdef _WIN32
static unsigned long __stdcall start(void *p) {
#else
static void *start(void *p) {
#endif
    Work *w = p;
    for (int i = 0; i < 1000; i++) w->f(w->data);
    return 0;
}

void run_threads(void (*f)(void *), void *data) {
    void *t[4];
    Work w = {f, data};
#ifdef _WIN32
    for (int i = 0; i < 4; i++) t[i] = CreateThread(0, 0, start, &w, 0, 0);
    for (int i = 0; i < 4; i++) WaitForSingleObject(t[i], 0xFFFFFFFF);
#elif defined __wasm__
    for (int i = 0; i < 4; i++) start(&w);
#else
    for (int i = 0; i < 4; i++) pthread_create(&t[i], 0, start, &w);
    for (int i = 0; i < 4; i++) pthread_join(t[i], 0);
#endif
}

// Leaves the procedures of the program that are on the stack.
static jmp_buf place;
void leave(int n) { JUMP(place, n); }
int stay(void (*f)(int), int n) {
    int r = _setjmp(place);
    if (r) return r;
    f(n);
    return -1;
}
