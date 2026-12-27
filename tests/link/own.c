// Thread-local variables, and code that runs before main.
#include <stddef.h>

#ifdef _WIN32
#define THREAD __declspec(thread)
#define ALIGN(n) __declspec(align(n))
#else
#define THREAD __thread
#define ALIGN(n) __attribute__((aligned(n)))
#endif

extern THREAD int shared;               // in own2.c
extern THREAD const char *text;
int *shared_place(void);

static THREAD int counter = 40;
static THREAD char buffer[5000];
ALIGN(64) THREAD double wide[4] = {1.5, 2.5};
static THREAD int *self = NULL;

int count_up(int n) { counter += n; return counter; }

// All of the zeros and first values, in a thread that wrote nothing yet.
int fresh(void) {
    int sum = 0;
    for (size_t i = 0; i < sizeof buffer; i++) sum += buffer[i];
    return sum == 0 && self == NULL && counter == 40 && shared == 7 && wide[0] == 1.5 && wide[1] == 2.5 && wide[3] == 0
        && text[0] == 'o' && text[1] == 'k' && ((size_t)wide & 63) == 0 && shared_place() == &shared;
}

// Writes all of them and reads them again. False when another thread has changed them.
int use(int n) {
    self = &counter;
    for (size_t i = 0; i < sizeof buffer; i++) buffer[i] = (char)(n + i);
    for (int i = 0; i < 100; i++) { shared += n; wide[3] += n; }
    for (size_t i = 0; i < sizeof buffer; i++) if (buffer[i] != (char)(n + i)) return 0;
    return self == &counter && shared == 7 + 100 * n && wide[3] == 100.0 * n && *shared_place() == shared;
}

// --- Before main ---

int joy_twice(int);                     // an #export procedure of the program

static int order[8];
static int steps;
static void note(int n) { order[steps++] = n; }
int step_at(int i) { return i < steps ? order[i] : 0; }

#if defined _MSC_VER && !defined __clang__
#define FIRST(f) __pragma(section(".CRT$XIU", read)) __declspec(allocate(".CRT$XIU")) int (*f##_start)(void) = f
#define SECOND(f) __pragma(section(".CRT$XCM", read)) __declspec(allocate(".CRT$XCM")) int (*f##_start)(void) = f
#define THIRD(f) __pragma(section(".CRT$XCU", read)) __declspec(allocate(".CRT$XCU")) int (*f##_start)(void) = f
#else
#define FIRST(f) __attribute__((constructor(200))) static void f##_start(void) { f(); }
#define SECOND(f) __attribute__((constructor(1000))) static void f##_start(void) { f(); }
#define THIRD(f) __attribute__((constructor)) static void f##_start(void) { f(); }
#endif

static int third(void) { note(joy_twice(count_up(0)) == 80 ? 3 : -3); return 0; }
static int second(void) { note(fresh() ? 2 : -2); return 0; }
static int first(void) { note(1); return 0; }
THIRD(third);
SECOND(second);
FIRST(first);
