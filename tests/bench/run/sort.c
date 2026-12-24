#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void sort(uint64_t *a, int64_t lo, int64_t hi) {
    while (hi - lo > 16) {
        uint64_t x = a[lo], y = a[lo + (hi - lo) / 2], z = a[hi - 1];
        uint64_t pivot = x < y ? (y < z ? y : (x < z ? z : x)) : (x < z ? x : (y < z ? z : y));
        int64_t i = lo, k = hi - 1;
        for (;;) {
            while (a[i] < pivot) i++;
            while (pivot < a[k]) k--;
            if (i >= k) break;
            uint64_t t = a[i];
            a[i] = a[k];
            a[k] = t;
            i++;
            k--;
        }
        sort(a, lo, i);
        lo = i;
    }
    for (int64_t i = lo + 1; i < hi; i++) {
        uint64_t x = a[i];
        int64_t k = i;
        while (k > lo && x < a[k - 1]) { a[k] = a[k - 1]; k--; }
        a[k] = x;
    }
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 1000;
    uint64_t *a = malloc(n * sizeof(uint64_t)), seed = 1, sum = 0;
    for (int64_t i = 0; i < n; i++) { seed = seed * 6364136223846793005u + 1442695040888963407u; a[i] = seed >> 20; }
    sort(a, 0, n);
    int64_t wrong = 0;
    for (int64_t i = 0; i < n; i++) {
        if (i > 0 && a[i] < a[i - 1]) wrong++;
        sum = sum * 31 + a[i];
    }
    printf("%lld %llu\n", (long long)wrong, (unsigned long long)sum);
    return 0;
}
