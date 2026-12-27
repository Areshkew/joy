// The second file of the library: it needs parts.c, and parts.c needs it.
int shared;
int other_number = 1000;
const char *const other_words[] = {"left", "right"};

int add(int a, int b);
const char *word(int i);
int other_side(int n) { return n ? word(2)[0] : add(1, 1); }

// Counts the atomic operations that are right: on arm64 gcc calls procedures of
// its own library for them, which joyc has to make.
#if defined __GNUC__ || defined __clang__
#define ATOMIC(T) { \
    volatile T v = 100; \
    T old = 77; \
    good += __atomic_fetch_add(&v, 5, 5) == 100 && v == 105; \
    good += __atomic_fetch_and(&v, 0x61, 3) == 105 && v == 97; \
    good += __atomic_fetch_or(&v, 14, 2) == 97 && v == 111; \
    good += __atomic_fetch_xor(&v, 63, 0) == 111 && v == 80; \
    good += __atomic_exchange_n(&v, 9, 4) == 80 && v == 9; \
    good += !__atomic_compare_exchange_n(&v, &old, 1, 0, 4, 4) && old == 9 && v == 9; \
    good += __sync_fetch_and_sub(&v, 12) == 9 && v == (T) -3; \
    old = (T) -3; \
    good += __atomic_compare_exchange_n(&v, &old, 120, 0, 5, 5) && v == 120; \
}
int atomics(void) {
    int good = 0;
    ATOMIC(signed char)
    ATOMIC(unsigned short)
    ATOMIC(int)
    ATOMIC(long long)
#if defined __aarch64__ && defined __linux__
    __int128 w = (__int128) 7 << 64 | 5;
    __int128 other = (__int128) 8 << 64 | 5;
    if (__sync_val_compare_and_swap(&w, other, 1) == w && w >> 64 == 7) good += 1;
    if (__sync_bool_compare_and_swap(&w, w, other) && w == other) good += 1;
    return good;
#endif
    return good + 2;
}
#else
int atomics(void) { return 34; }
#endif

// The one in weak.c gives way to it.
int choice(void) { return 40000; }

// Variables that main.joy uses.
struct Place { double x, y; } place = {2.5, 4.0};
static int negative(int n) { return -n; }
int (*hook)(int) = negative;
int call_hook(int n) { return hook(n); }
