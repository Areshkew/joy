#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct { uint64_t key, value; } Entry;
typedef struct { Entry *entries; uint64_t mask; int64_t shift, count; } Map;

// The place of key, or the free one where it belongs. A key of 0 is a free place.
static Entry *find(const Map *m, uint64_t key) {
    uint64_t i = key * 0x9E3779B97F4A7C15u >> m->shift;
    while (m->entries[i].key != key && m->entries[i].key != 0) i = (i + 1) & m->mask;
    return &m->entries[i];
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 1000;
    int64_t bits = 4;
    while ((int64_t)1 << bits < 2 * n) bits++;
    Map m = { calloc((size_t)1 << bits, sizeof(Entry)), ((uint64_t)1 << bits) - 1, 64 - bits, 0 };
    uint64_t seed = 1, limit = 2 * (uint64_t)n, sum = 0;
    int64_t found = 0;
    for (int64_t i = 0; i < n; i++) {
        seed = seed * 6364136223846793005u + 1442695040888963407u;
        Entry *e = find(&m, (seed >> 20) % limit + 1);
        if (e->key == 0) { e->key = (seed >> 20) % limit + 1; m.count++; }
        e->value += (uint64_t)i;
    }
    for (int64_t i = 0; i < 3 * n; i++) {
        seed = seed * 6364136223846793005u + 1442695040888963407u;
        const Entry *e = find(&m, (seed >> 20) % limit + 1);
        if (e->key != 0) { found++; sum += e->value; }
    }
    printf("%lld %lld %llu\n", (long long)m.count, (long long)found, (unsigned long long)sum);
    return 0;
}
