#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    int64_t n = (argc > 1 ? atoll(argv[1]) : 1) << 20;
    uint8_t *text = malloc(n);
    uint64_t seed = 1, hash = 0xCBF29CE484222325u;
    for (int64_t i = 0; i < n; i++) {
        seed = seed * 6364136223846793005u + 1442695040888963407u;
        uint64_t c = seed >> 59;
        text[i] = c < 26 ? (uint8_t)('a' + c) : c < 31 ? ' ' : '\n';
    }
    int64_t lines = 0, words = 0, found = 0, counts[256] = { 0 };
    int in_word = 0;
    for (int64_t i = 0; i < n; i++) {
        uint8_t c = text[i];
        counts[c]++;
        if (c == '\n') lines++;
        if (c == ' ' || c == '\n') in_word = 0;
        else if (!in_word) { in_word = 1; words++; }
    }
    for (int64_t i = 0; i + 3 <= n; i++) {
        if (text[i] == 'j' && text[i + 1] == 'o' && text[i + 2] == 'y') found++;
    }
    for (int64_t i = 0; i < n; i++) {
        if (text[i] >= 'a' && text[i] <= 'z') text[i] -= 32;
    }
    for (int64_t i = 0; i < n; i++) hash = (hash ^ text[i]) * 0x100000001B3u;
    printf("%lld %lld %lld %lld %llu\n", (long long)lines, (long long)words, (long long)found, (long long)counts['e'], (unsigned long long)hash);
    return 0;
}
