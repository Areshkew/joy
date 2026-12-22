/* loop.joy in C, for tcc. */
#include <stdio.h>
int main(void) {
    unsigned long long x = 88172645463325252ULL, sum = 0;
    long long i = 0;
    while (i < 30000000) {
        x = x ^ (x << 13);
        x = x ^ (x >> 7);
        x = x ^ (x << 17);
        sum += x & 0xFFFF;
        i += 1;
    }
    printf("%llu\n", sum);
    return 0;
}
