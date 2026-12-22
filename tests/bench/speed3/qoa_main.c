// qoa_main.c: the C side of SPEED-3 for the qoa port (docs/plan/joyc-std.md,
// step 2.6.8). It does the work of qoa.joy's main with the original qoa.h:
// the same four signals (the generators of tests/ports/qoa/ref/driver.c),
// each encoded, decoded and hashed with SHA-256, and prints the same lines.
// qoa.joy also runs its 8 small tests first (about 600 samples beside the
// 37,000 of main); this program only prints their line.

#define QOA_IMPLEMENTATION
#include "F:/01 Development/joy-ref/c-ref/phoboslab__qoa/qoa.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// --- SHA-256 (FIPS 180-4) ---

static const uint32_t K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
};

static uint32_t ror(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }

static void sha256_block(uint32_t h[8], const unsigned char *p) {
    uint32_t w[64];
    for (int i = 0; i < 16; i++) {
        w[i] = ((uint32_t)p[4 * i] << 24) | ((uint32_t)p[4 * i + 1] << 16) |
               ((uint32_t)p[4 * i + 2] << 8) | (uint32_t)p[4 * i + 3];
    }
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = ror(w[i - 15], 7) ^ ror(w[i - 15], 18) ^ (w[i - 15] >> 3);
        uint32_t s1 = ror(w[i - 2], 17) ^ ror(w[i - 2], 19) ^ (w[i - 2] >> 10);
        w[i] = w[i - 16] + s0 + w[i - 7] + s1;
    }
    uint32_t a = h[0], b = h[1], c = h[2], d = h[3], e = h[4], f = h[5], g = h[6], k = h[7];
    for (int i = 0; i < 64; i++) {
        uint32_t t1 = k + (ror(e, 6) ^ ror(e, 11) ^ ror(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i];
        uint32_t t2 = (ror(a, 2) ^ ror(a, 13) ^ ror(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
        k = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += k;
}

// Writes the lowercase hex digest of p[0..n) into out (65 bytes).
static void sha256_hex(const unsigned char *p, size_t n, char *out) {
    uint32_t h[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                     0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    size_t i = 0;
    for (; i + 64 <= n; i += 64) { sha256_block(h, p + i); }
    unsigned char last[128];
    size_t rest = n - i;
    memset(last, 0, sizeof(last));
    memcpy(last, p + i, rest);
    last[rest] = 0x80;
    size_t len = rest + 9 <= 64 ? 64 : 128;
    uint64_t bits = (uint64_t)n * 8;
    for (int j = 0; j < 8; j++) { last[len - 1 - j] = (unsigned char)(bits >> (8 * j)); }
    sha256_block(h, last);
    if (len == 128) { sha256_block(h, last + 64); }
    for (int j = 0; j < 8; j++) { sprintf(out + 8 * j, "%08x", h[j]); }
}

// --- The four signals, as in tests/ports/qoa/ref/driver.c ---

static short *make_mono_triangle_lcg(int *out_n) {
    int n = 5000;
    short *s = (short *)malloc((size_t)n * 2);
    uint32_t state = 12345u;
    for (int i = 0; i < n; i++) {
        state = state * 1664525u + 1013904223u;
        int noise = (int)((state >> 16) & 0xFFFFu) - 32768;
        int ph = i % 64;
        int tri;
        if (ph < 32) { tri = -16000 + ph * 1000; }
        else { tri = 16000 - (ph - 32) * 1000; }
        s[i] = (short)((tri * 3) / 4 + noise / 2);
    }
    *out_n = n;
    return s;
}

static short *make_stereo_loud_quiet_peaks(int *out_n) {
    int n = 3 * 5120 + 777;
    short *s = (short *)malloc((size_t)n * 2 * 2);
    uint32_t sl = 0x13579BDFu;
    uint32_t sr = 0x2468ACE1u;
    for (int i = 0; i < n; i++) {
        sl = sl * 1664525u + 1013904223u;
        sr = sr * 1664525u + 1013904223u;
        int nl = (int)((sl >> 12) & 0xFFFFu) - 32768;
        int nr = (int)((sr >> 12) & 0xFFFFu) - 32768;

        int phl = i % 160;
        int tril;
        if (phl < 80) { tril = -16000 + phl * 400; }
        else { tril = 16000 - (phl - 80) * 400; }

        int segl = (i / 1024) % 4;
        int left;
        if ((segl & 1) == 0) { left = tril / 8 + nl / 16; }
        else { left = (tril * 7) / 8 + nl / 2; }

        int phr = i % 250;
        int sqr = (phr < 125) ? -18000 : 18000;
        int segr = ((i + 512) / 1024) % 4;
        int right;
        if ((segr & 1) == 0) { right = sqr / 10 + nr / 20; }
        else { right = (sqr * 4) / 5 + nr / 3; }

        if (i % 4096 == 100) { left = 32767; }
        if (i % 4096 == 200) { left = -32768; }
        if (i % 4096 == 300) { right = -32768; }
        if (i % 4096 == 400) { right = 32767; }

        s[2 * i] = (short)left;
        s[2 * i + 1] = (short)right;
    }
    *out_n = n;
    return s;
}

static short *make_silence(int *out_n) {
    int n = 300;
    short *s = (short *)calloc((size_t)n, 2);
    *out_n = n;
    return s;
}

static short *make_one_sample(int *out_n) {
    short *s = (short *)malloc(2);
    s[0] = 12345;
    *out_n = 1;
    return s;
}

static void print_signal(const char *name, short *samples, int n, int channels, int samplerate) {
    qoa_desc enc_desc;
    memset(&enc_desc, 0, sizeof(enc_desc));
    enc_desc.channels = (unsigned int)channels;
    enc_desc.samplerate = (unsigned int)samplerate;
    enc_desc.samples = (unsigned int)n;
    unsigned int enc_len = 0;
    unsigned char *enc = (unsigned char *)qoa_encode(samples, &enc_desc, &enc_len);
    if (!enc) { fprintf(stderr, "encode failed for %s\n", name); exit(1); }

    qoa_desc dec_desc;
    memset(&dec_desc, 0, sizeof(dec_desc));
    short *dec = qoa_decode(enc, (int)enc_len, &dec_desc);
    if (!dec) { fprintf(stderr, "decode failed for %s\n", name); exit(1); }
    size_t count = (size_t)dec_desc.samples * dec_desc.channels;
    unsigned char *raw = (unsigned char *)malloc(count * 2 + 1);
    for (size_t i = 0; i < count; i++) {
        unsigned int v = (unsigned short)dec[i];
        raw[2 * i] = (unsigned char)(v & 0xFFu);
        raw[2 * i + 1] = (unsigned char)(v >> 8);
    }
    char enc_hex[65], dec_hex[65];
    sha256_hex(enc, enc_len, enc_hex);
    sha256_hex(raw, count * 2, dec_hex);
    printf("%s channels=%d samplerate=%d samples=%d encoded_size=%u sha256=%s decoded_samples=%u decoded_sha256=%s\n",
           name, channels, samplerate, n, enc_len, enc_hex, dec_desc.samples, dec_hex);
    free(raw);
    free(dec);
    free(enc);
    free(samples);
}

int main(void) {
    int n;
    short *s;
    s = make_mono_triangle_lcg(&n);
    print_signal("mono_triangle_lcg", s, n, 1, 8000);
    s = make_stereo_loud_quiet_peaks(&n);
    print_signal("stereo_loud_quiet_peaks", s, n, 2, 44100);
    s = make_silence(&n);
    print_signal("silence_300", s, n, 1, 8000);
    s = make_one_sample(&n);
    print_signal("one_sample", s, n, 1, 8000);
    printf("qoa: 8 tests passed\n");
    return 0;
}
