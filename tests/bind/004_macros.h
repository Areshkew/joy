// The preprocessor: the examples of the C standard (6.10.3.5) and what
// headers do in practice.
#pragma once
#define x 3
#define f(a) f(x * (a))
#undef x
#define x 2
#define g f
#define z z[0]
#define h g(~
#define m(a) a(w)
#define w 0,1
#define t(a) a
#define p() int
#define q(x) x
#define r(x,y) x ## y
#define str(x) # x
enum { E1 = q(1) + r(2,3) + r(,5) + r(6,) };
p() i[q(1)+r(2,3)-20];
#undef x
#undef f
#undef g
#undef z
#undef h
#undef m
#undef w
#undef t
#undef p
#undef q
#undef r

#define xstr(s) str(s)
#define JOIN(a, b) a ## b
#define JOIN2(a, b) JOIN(a, b)
#define VERSION_MAJOR 3
#define VERSION_TEXT xstr(VERSION_MAJOR) "." xstr(JOIN2(VERSION_, MINOR))
#define VERSION_MINOR 14
#define QUOTED str("a\n" 'b' c   d)

#define DECLARE(name, ...) int name(__VA_ARGS__)
DECLARE(one, int a);
DECLARE(three, int a, char *b, double c);
DECLARE(none, void);
#define LOG(format, ...) int log_it(const char *f, ##__VA_ARGS__)
LOG("x");
#define GNU_REST(first, rest...) first(rest)
int GNU_REST(rest_of, int a, int b);

// A macro that is another name of a procedure or type.
#define WIDTH 8
#define SIZED(name) JOIN2(name, WIDTH)
int convert_8(int a, const char *text);
#define convert SIZED(convert_)
typedef struct Buffer { char *data; int count; } buffer_8;
#define buffer SIZED(buffer_)
int take(buffer *b);
#define in_buffer buffer
#if L'a' == 97 && u'\n' == 10
int wide_characters(void);
#endif

#define LIST(X) X(APPLE, 1) \
    X(PEAR, 2) \
    X(PLUM, 4)
#define AS_ENUM(name, value) FRUIT_##name = value,
enum Fruit { LIST(AS_ENUM) };
#define AS_MEMBER(name, value) int name##_count;
struct Fruits { LIST(AS_MEMBER) };

#if 0
int not_here(void);     // it's in a group that is not used
#elif defined(NOPE) || (VERSION_MAJOR >= 3 && !defined NOPE)
int here(void);
#else
#error not reached
#endif
#ifdef __cplusplus
extern "C" {
#endif
#if (-1 > 0u) && (0x7FFFFFFFFFFFFFFF + 0 > 0) && 'a' == 97 && UNKNOWN == 0
int signs_right(void);
#endif
#if 1
# if 0
#  include "not there.h"
# else
int nested(void);
# endif
#endif
// "defined" that comes from a macro, as in pthread.h of macOS.
#define HAS_WIDTH() (defined(WIDTH) && WIDTH == 8 && !defined(NOPE))
#define HAS_EMPTY defined EMPTY_ONE
#define EMPTY_ONE
#if HAS_WIDTH() && HAS_EMPTY
int defined_right(void);
#endif
#if defined(__has_feature) && __has_feature(modules)
#error not reached
#endif
#if __has_include("004_macros.h") && __has_include(<stddef.h>) && !__has_include(<not/there.h>)
int has_file(void);
#endif
#define SELF SELF
#define HAS_SELF (SELF + 1)
#define EMPTY
#define CALL() call_me
int CALL()(EMPTY void EMPTY);
int line_is(int a[__LINE__]);
/* a comment
   of two lines */ int after_comment(void); // the end
#define LAST 99
