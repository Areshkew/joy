/* What the C files of tests/abi need of string.h, for WebAssembly (../libc.c). */
#include <stddef.h>
void *memcpy(void *, const void *, size_t);
