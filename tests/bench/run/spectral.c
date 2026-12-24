#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static double element(int64_t i, int64_t k) { return 1.0 / (double)((i + k) * (i + k + 1) / 2 + i + 1); }

static void times(const double *v, double *out, int64_t n) {
    for (int64_t i = 0; i < n; i++) {
        double sum = 0;
        for (int64_t k = 0; k < n; k++) sum += element(i, k) * v[k];
        out[i] = sum;
    }
}

static void times_turned(const double *v, double *out, int64_t n) {
    for (int64_t i = 0; i < n; i++) {
        double sum = 0;
        for (int64_t k = 0; k < n; k++) sum += element(k, i) * v[k];
        out[i] = sum;
    }
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 100;
    double *u = malloc(n * sizeof(double)), *v = malloc(n * sizeof(double)), *t = malloc(n * sizeof(double));
    for (int64_t i = 0; i < n; i++) u[i] = 1.0;
    for (int i = 0; i < 10; i++) {
        times(u, t, n);
        times_turned(t, v, n);
        times(v, t, n);
        times_turned(t, u, n);
    }
    double uv = 0, vv = 0;
    for (int64_t i = 0; i < n; i++) { uv += u[i] * v[i]; vv += v[i] * v[i]; }
    printf("%lld\n", (long long)(sqrt(uv / vv) * 1e12));
    return 0;
}
