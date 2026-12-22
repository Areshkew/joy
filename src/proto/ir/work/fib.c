/* fib.joy in C, for tcc. */
#include <stdio.h>
static long long fib(long long n) {
    if (n < 2) return n;
    return fib(n - 1) + fib(n - 2);
}
int main(void) { printf("%llu\n", (unsigned long long) fib(32)); return 0; }
