/* Calls the exports of joylib.joy (tests/abi/check_dll.joy,
   tests/abi/check_obj.joy and tests/abi/check_so.joy). With JOY_DLL it loads
   joylib.dll and finds them with GetProcAddress, or on Linux libjoylib.so
   and on macOS libjoylib.dylib with dlsym; else they are linked in from joylib.obj or joylib.o. */
#include <stdio.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#else
#include <dlfcn.h>
#define HMODULE void *
#ifdef __APPLE__
#define LoadLibraryA(name) dlopen("./libjoylib.dylib", RTLD_NOW)
#else
#define LoadLibraryA(name) dlopen("./libjoylib.so", RTLD_NOW)
#endif
#define GetProcAddress dlsym
#define GetLastError() (unsigned long)printf("%s\n", dlerror())
#endif

typedef long long (*Callback)(long long);

#ifdef JOY_DLL
static long long (*add)(long long, long long);
static double (*scale)(double, float, int);
static long long (*apply_twice)(Callback, long long);
static char *(*hello)(long long);
static long long (*call_count)(void);
static void (*fail)(long long);
#else
long long add(long long, long long);
double scale(double, float, int);
long long apply_twice(Callback, long long);
char *hello(long long);
long long call_count(void);
void fail(long long);
#endif

static long long triple(long long x) { return x * 3; }

int main(int argc, char **argv) {
#ifdef JOY_DLL
    HMODULE m = LoadLibraryA("joylib.dll");
    if (!m) { printf("LoadLibrary failed: %lu\n", GetLastError()); return 2; }
    add = (void *)GetProcAddress(m, "add");
    scale = (void *)GetProcAddress(m, "scale");
    apply_twice = (void *)GetProcAddress(m, "apply_twice");
    hello = (void *)GetProcAddress(m, "hello");
    call_count = (void *)GetProcAddress(m, "call_count");
    fail = (void *)GetProcAddress(m, "fail");
    if (!add || !scale || !apply_twice || !hello || !call_count || !fail) { printf("missing export\n"); return 3; }
    if (GetProcAddress(m, "helper")) { printf("helper is exported\n"); return 4; }
#endif
    if (argc > 1 && strcmp(argv[1], "fail") == 0) { fail(5); return 5; }
    printf("add: %lld\n", add(40, 2));
    printf("scale: %.2f\n", scale(1.5, 2.0f, -1));
    printf("apply_twice: %lld\n", apply_twice(triple, 5));
    fflush(stdout);
    char *s = hello(5);
    printf("hello: %s\n", s);
    printf("calls: %lld\n", call_count());
    return 0;
}
