// lib: windows=msvcrt linux=libc.so.6 arm64=libc.so.6 macos=System
// Calls of the C library through what bind makes; the program is
// 010_c_library.use.joy.
#include <stddef.h>
typedef struct { int quot; int rem; } div_t;
typedef int (*Compare)(const void *a, const void *b);
div_t div(int a, int b);
void qsort(void *base, size_t count, size_t size, Compare compare);
int sprintf(char *out, const char *format, ...);
size_t strlen(const char *s);
double atof(const char *text);
#define PI 3.25
#define GREETING "hello"
