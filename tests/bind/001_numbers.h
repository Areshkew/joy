// Numbers, constants, typedefs and enums. Some sizes differ by target.
#ifndef NUMBERS_H
#define NUMBERS_H
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

typedef int Whole;
typedef unsigned Count;
typedef long Long;
typedef unsigned long int UnsignedLong;
typedef long long int Wide;
typedef int long unsigned long Words;
typedef short Small;
typedef signed char Tiny;
typedef float Single;
typedef double Real;
typedef wchar_t Letter;
typedef size_t Size;
typedef Whole Alias, *WholePointer;
typedef void *Handle;
typedef const char *Text;
typedef float Matrix[4][4];

struct Numbers {
    char c; signed char sc; unsigned char uc;
    short s; unsigned short us;
    int i; unsigned int ui;
    long l; unsigned long ul;
    long long ll; unsigned long long ull;
    float f; double d; bool b; _Bool bb;
    int8_t i8; uint64_t u64; intptr_t ip; size_t size; wchar_t w;
    Matrix m;
};

#define DECIMAL 1000
#define OCTAL 0755
#define HEX 0xFFu
#define NEGATIVE (-5)
#define SHIFTED (1u << 31)
#define ALL_BITS (~0u)
#define MOST 0xFFFFFFFFFFFFFFFFull
#define LEAST_64 INT64_MIN
#define SUM (DECIMAL + HEX * 2)
#define CHOICE (sizeof(void *) == 8 ? 64 : 32)
#define WRAPS (2147483647 + 1u)
#define LETTER 'a'
#define NEWLINE '\n'
#define ONE_BYTE ((unsigned char)300)
#define AS_BYTE ((signed char)200)
#define LOGIC (1 && !0 || 5 / 0)
#define NAME "bind"
#define JOINED "a \"b\"\t" "\x41\101" NAME
#define HALF 0.5
#define TENTH 0.1f
#define NO_ZERO .25
#define LARGE 1e30
#define FLOAT_SUM (HALF + 1)
#define SIZE_OF_NUMBERS sizeof(Matrix)
#define NOTHING NULL
#define BAD_HANDLE ((Handle)-1)

enum { FIRST, SECOND, FIFTH = 5, SIXTH };
enum Color { RED, GREEN = RED + 10, BLUE = GREEN << 1, };
typedef enum { NORTH = -1, SOUTH = 1 } Side;
typedef enum Mask { MASK_LOW = 1, MASK_HIGH = 0x80000000 } Mask;
struct Uses { enum Color color; Side side; Mask mask; enum { YES, NO } answer; };
#define FAVORITE BLUE
#endif
