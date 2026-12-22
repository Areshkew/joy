/* What the C files of tests/abi need of Apple's dlfcn.h (README.md). */
#define RTLD_NOW 2
void *dlopen(const char *, int);
void *dlsym(void *, const char *);
char *dlerror(void);
