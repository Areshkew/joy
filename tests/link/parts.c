// The C side of tests/link: what C code can ask of a linker. No header of the
// system is used, so clang on Windows makes it for each system.
#include <stdarg.h>
#include <stddef.h>

#ifdef _MSC_VER
#define ALIGNED(n) __declspec(align(n))
#else
#define ALIGNED(n) __attribute__((aligned(n)))
#endif

void *malloc(size_t);
void free(void *);
size_t strlen(const char *);
void *memcpy(void *, const void *, size_t);
double pow(double, double);
void qsort(void *, size_t, size_t, int (*)(const void *, const void *));

typedef struct { int a; float b; } Small;
typedef struct { double x, y; } Pair;
typedef struct { long long v[5]; } Large;

int shared;                                     // also in other.c
static int counter = 7;
static const char *words[] = {"zero", "one", "two", "three"};
static int zeros[20000];
ALIGNED(64) char lanes[64];
extern const char *const other_words[];         // of other.c
extern int other_number;
int other_side(int);
int choice(void);

int add(int a, int b) { return a + b + counter++; }
const char *word(int i) { return words[i & 3]; }
const char *other_word(int i) { return other_words[i & 1]; }
double power(double x) { return pow(x, 3.0) + 0.5; }
float mix(float a, double b, int c) { return a * 2.0f + (float)b + c; }
Small small(int a) { Small s; s.a = a + 1; s.b = a * 0.5f; return s; }
Pair pair(Pair p, double k) { Pair r; r.x = p.y * k; r.y = p.x * k; return r; }
Large large(Large a, int n) { for (int i = 0; i < 5; i++) a.v[i] += n * i; return a; }

int sum(int n, ...) {
    va_list a;
    int s = 0;
    va_start(a, n);
    while (n--) s += va_arg(a, int);
    va_end(a);
    return s;
}

// A switch whose compiler makes a table of addresses.
const char *kind(int c) {
    switch (c) {
    case 0: return "a";
    case 1: return word(1);
    case 2: counter += 10; return "c";
    case 3: return other_word(0);
    case 4: return words[3];
    case 5: zeros[4] = c; return "f";
    case 6: return other_words[1];
    case 7: return "h";
    }
    return "none";
}

static int down(const void *a, const void *b) { return *(const int *)b - *(const int *)a; }
int sorted(int *v, int n) { qsort(v, n, sizeof *v, down); return v[0]; }
int apply(int (*f)(int, void *), int x, void *p) { return f(x, p) + f(x + 1, p); }

char *copy(const char *s) {
    char *p = malloc(strlen(s) + 1);
    memcpy(p, s, strlen(s) + 1);
    return p;
}
void give_back(char *p) { free(p); }

// More of the stack than a page.
int deep(int n) {
    volatile char b[70000];
    for (int i = 0; i < 70000; i += 1000) b[i] = (char)(i / 1000 + n);
    return b[69000] + b[1000];
}

int rest(void) {
    shared += 5;
    zeros[19999] += 3;
    return shared + zeros[19999] + zeros[0] + choice() + other_side(1) + other_number;
}
int lanes_place(void) { return (int)((size_t)lanes & 63) + lanes[5]; }

typedef int (*Procedure)(int, int);
Procedure give_add(void) { return add; }

#ifndef _MSC_VER
extern int nowhere(void) __attribute__((weak));
int has_nowhere(void) { return nowhere ? nowhere() : -1; }
#else
int has_nowhere(void) { return -1; }
#endif

#ifdef __linux__
// A variable of the C library, by the address that the compiler gives it.
extern char **environ;
char **__environ;
int has_environ(void) { return environ != 0; }
#elif defined(__APPLE__)
extern char *__stdoutp;
int has_environ(void) { return __stdoutp != 0; }
#else
int has_environ(void) { return 1; }
#endif
