#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 7;
    int32_t order[16], work[16], left[16];
    int64_t checksum = 0, most = 0, round = 0;
    for (int64_t i = 0; i < n; i++) { order[i] = (int32_t)i; left[i] = (int32_t)i + 1; }
    for (;;) {
        for (int64_t i = 0; i < n; i++) work[i] = order[i];
        int64_t flips = 0;
        while (work[0] != 0) {
            int64_t lo = 0, hi = work[0];
            while (lo < hi) {
                int32_t x = work[lo];
                work[lo] = work[hi];
                work[hi] = x;
                lo++;
                hi--;
            }
            flips++;
        }
        if (flips > most) most = flips;
        checksum += round % 2 == 0 ? flips : -flips;
        // The next order: turn the first k + 1 numbers by one place.
        int64_t k = 1;
        while (k < n) {
            int32_t first = order[0];
            for (int64_t i = 0; i < k; i++) order[i] = order[i + 1];
            order[k] = first;
            left[k]--;
            if (left[k] > 0) break;
            left[k] = (int32_t)k + 1;
            k++;
        }
        if (k >= n) break;
        round++;
    }
    printf("%lld %lld\n", (long long)checksum, (long long)most);
    return 0;
}
