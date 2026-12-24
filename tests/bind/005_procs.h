// Procedures and pointers to them.
#include <stdarg.h>
#include <stdint.h>
#ifdef _WIN32
#define CALL __stdcall
#define EXPORT __declspec(dllimport)
#else
#define CALL
#define EXPORT __attribute__((visibility("default")))
#endif
typedef struct Pair { int a, b; } Pair;
typedef int (*Compare)(const void *a, const void *b);
typedef void Notify(int code);
typedef int (CALL *WindowProc)(void *window, unsigned message);
typedef Compare (*Chooser)(int which);

EXPORT int CALL plain(int a, const char *text, double);
extern void nothing(void);
int old_style();
Pair swap(Pair p, Pair *q, const Pair list[2]);
void sort(void *base, uint64_t count, uint64_t size, Compare compare);
void sort2(void *base, int (*compare)(const void *, const void *), void (*done)(void));
void notify(Notify *n, Notify direct);
int format(char *out, uint64_t size, const char *format, ...);
int format_list(char *out, const char *format, va_list args);
void (*signal_like(int number, void (*handler)(int)))(int);
void *lookup(const char *name), *lookup2(int);
char **names(char *const *in, int (*grid)[4], int n, int row[n]);
int (parenthesized)(int a);
Compare choose(Chooser c);
int plain(int a, const char *text, double);     // again
[[nodiscard]] int modern(int a) __attribute__((nonnull));
struct Table { Compare compare; void (*free)(void *, ...); int (*list[3])(int); Pair (*pair)(Pair); };
__extension__ typedef long long Extended;
extern __inline__ Extended extended(register int a) __asm__("extended_v2");
