#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void multiply(const double *a, const double *b, double *c, int64_t n) {
    for (int64_t i = 0; i < n; i++) {
        for (int64_t k = 0; k < n; k++) c[i * n + k] = 0;
        for (int64_t m = 0; m < n; m++) {
            double x = a[i * n + m];
            for (int64_t k = 0; k < n; k++) c[i * n + k] += x * b[m * n + k];
        }
    }
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 50;
    double *a = malloc(n * n * sizeof(double)), *b = malloc(n * n * sizeof(double)), *c = malloc(n * n * sizeof(double));
    for (int64_t i = 0; i < n * n; i++) { a[i] = (double)(i % 17) * 0.5; b[i] = (double)(i % 13) - 6.0; }
    multiply(a, b, c, n);
    multiply(c, b, a, n);
    double sum = 0;
    for (int64_t i = 0; i < n; i++) sum += a[i * n + i];
    printf("%lld\n", (long long)(sum * 1000.0));
    return 0;
}
