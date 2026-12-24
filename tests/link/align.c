// The structs and variables of align.joy, with C's _Alignas.
#include <stddef.h>
#include <stdint.h>

#ifdef _MSC_VER
#define ALIGN(n) __declspec(align(n))
#define ALIGN_OF(t) __alignof(t)
#else
#define ALIGN(n) _Alignas(n)
#define ALIGN_OF(t) _Alignof(t)
#endif

struct Vec { ALIGN(32) double x; double y; };
struct Part { uint8_t a; ALIGN(16) uint32_t b; uint8_t c; };
struct Whole { uint8_t a; struct Vec v; uint8_t b; struct Part p[2]; uint16_t d; };
struct Line { ALIGN(64) uint8_t a[65]; ALIGN(8) uint8_t b; ALIGN(2) uint8_t c; };
struct Page { uint8_t a; ALIGN(4096) uint8_t b; };
union Both { uint8_t a[17]; ALIGN(16) uint32_t b; };

#define LAYOUT(t) sizeof(struct t), ALIGN_OF(struct t)
#define PLACE(t, m) offsetof(struct t, m)

static const int64_t numbers[] = {
    LAYOUT(Vec), PLACE(Vec, y),
    LAYOUT(Part), PLACE(Part, b), PLACE(Part, c),
    LAYOUT(Whole), PLACE(Whole, v), PLACE(Whole, b), PLACE(Whole, p), PLACE(Whole, d),
    LAYOUT(Line), PLACE(Line, b), PLACE(Line, c),
    LAYOUT(Page), PLACE(Page, b),
    sizeof(union Both), ALIGN_OF(union Both),
};

int64_t number_count(void) { return sizeof(numbers) / sizeof(numbers[0]); }
int64_t number(int64_t i) { return numbers[i]; }

static uint8_t before = 1;
ALIGN(4096) static uint8_t data_page[3] = { 7, 8, 9 };
static uint8_t between;
ALIGN(256) static uint8_t zero_block[5];
static const ALIGN(128) uint8_t constant[2] = { 4, 5 };
struct Vec shared = { 1.5, 2.5 };

// How many variables of C are at a wrong address.
int32_t wrong_in_c(void) {
    between += before;
    zero_block[1] = between;
    return ((uintptr_t)data_page % 4096 != 0) + ((uintptr_t)zero_block % 256 != 0) + ((uintptr_t)constant % 128 != 0)
        + ((uintptr_t)&shared % 32 != 0) + (data_page[2] + constant[1] != 14);
}

struct Vec *shared_place(void) { return &shared; }

int32_t is_at(const uint8_t *p, int64_t n) { return (uintptr_t)p % (uintptr_t)n == 0; }

// Copies with the instructions that need an aligned address, and gives 0 for one that is not.
double sum(const struct Vec *v, int64_t n) {
    double all = 0;
    for (int64_t i = 0; i < n; i++) {
        struct Vec copy = v[i];
        if ((uintptr_t)&v[i] % ALIGN_OF(struct Vec) != 0) { return 0; }
        all += copy.x * 10 + copy.y;
    }
    return all;
}

void fill(struct Whole *w) {
    struct Whole made = { 1, { 2, 3 }, 4, { { 5, 6, 7 }, { 8, 9, 10 } }, 11 };
    *w = made;
}
