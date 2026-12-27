/* What Lua needs of the C library that wasi-libc does not have: each fails. */
#include <stddef.h>
#include <stdio.h>
int system(const char *command) { (void)command; return 0; }
char *tmpnam(char *name) { (void)name; return NULL; }
FILE *tmpfile(void) { return NULL; }
