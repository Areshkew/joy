#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct { double x, y, z, vx, vy, vz, mass; } Body;

static void step(Body *b, int n, double dt) {
    for (int i = 0; i < n; i++) {
        for (int k = i + 1; k < n; k++) {
            double dx = b[i].x - b[k].x, dy = b[i].y - b[k].y, dz = b[i].z - b[k].z;
            double d2 = dx * dx + dy * dy + dz * dz;
            double f = dt / (d2 * sqrt(d2));
            double fi = b[i].mass * f, fk = b[k].mass * f;
            b[i].vx -= dx * fk; b[i].vy -= dy * fk; b[i].vz -= dz * fk;
            b[k].vx += dx * fi; b[k].vy += dy * fi; b[k].vz += dz * fi;
        }
    }
    for (int i = 0; i < n; i++) {
        b[i].x += dt * b[i].vx; b[i].y += dt * b[i].vy; b[i].z += dt * b[i].vz;
    }
}

static double energy(const Body *b, int n) {
    double e = 0;
    for (int i = 0; i < n; i++) {
        e += 0.5 * b[i].mass * (b[i].vx * b[i].vx + b[i].vy * b[i].vy + b[i].vz * b[i].vz);
        for (int k = i + 1; k < n; k++) {
            double dx = b[i].x - b[k].x, dy = b[i].y - b[k].y, dz = b[i].z - b[k].z;
            e -= b[i].mass * b[k].mass / sqrt(dx * dx + dy * dy + dz * dz);
        }
    }
    return e;
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 1000;
    Body b[5];
    for (int i = 0; i < 5; i++) {
        double k = i;
        b[i] = (Body){ 5.0 * k, 3.0 * k - 4.0, 0.25 * k * k, 0.5 - 0.125 * k, 0.75 * k - 1.0, 0.0625 * k, 40.0 / (1.0 + 30.0 * k) };
    }
    printf("%lld\n", (long long)(energy(b, 5) * 1e9));
    for (int64_t i = 0; i < n; i++) step(b, 5, 0.001);
    printf("%lld\n", (long long)(energy(b, 5) * 1e9));
    return 0;
}
