/* What the C files of tests/abi need of stdio.h, for WebAssembly (../libc.c). */
#define stdout 0
int printf(const char *, ...);
int fflush(void *);
