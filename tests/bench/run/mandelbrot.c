#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static int64_t steps(double cr, double ci) {
    double zr = 0, zi = 0;
    int64_t i = 0;
    while (i < 100) {
        double r2 = zr * zr, i2 = zi * zi;
        if (r2 + i2 > 4.0) break;
        zi = 2.0 * zr * zi + ci;
        zr = r2 - i2 + cr;
        i++;
    }
    return i;
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 100;
    int64_t inside = 0, all = 0;
    for (int64_t y = 0; y < n; y++) {
        for (int64_t x = 0; x < n; x++) {
            int64_t s = steps(3.0 * (double)x / (double)n - 2.0, 3.0 * (double)y / (double)n - 1.5);
            if (s == 100) inside++;
            all += s;
        }
    }
    printf("%lld %lld\n", (long long)inside, (long long)all);
    return 0;
}
