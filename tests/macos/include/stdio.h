/* What the C files of tests/abi need of Apple's stdio.h, for the loader
   (README.md): it has no FILE. */
#define stdout 0
int printf(const char *, ...);
int fflush(void *);
