// driver.c: reference output generator for the Joy QOA port.
// Builds the same deterministic signals as qoa.joy, encodes and decodes
// them with the original qoa.h, and writes the .qoa and decoded .raw
// files so make_expected.py can hash them with Python's hashlib.
// "driver.exe vectors" prints small reference vectors (hex bytes and
// decoded samples) used by the Joy @test procedures.

#define QOA_IMPLEMENTATION
#include "F:/01 Development/joy-ref/c-ref/phoboslab__qoa/qoa.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *name;
    int channels;
    int samplerate;
    int samples;        // per channel
    short *data;        // interleaved
} Signal;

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
    int n = 1;
    short *s = (short *)malloc(2);
    s[0] = 12345;
    *out_n = n;
    return s;
}

static void write_bytes(const char *path, const unsigned char *p, size_t n) {
    FILE *f = fopen(path, "wb");
    if (!f) { fprintf(stderr, "cannot write %s\n", path); exit(1); }
    if (n > 0) { fwrite(p, 1, n, f); }
    fclose(f);
}

static void write_raw_s16(const char *path, const short *p, size_t n) {
    FILE *f = fopen(path, "wb");
    if (!f) { fprintf(stderr, "cannot write %s\n", path); exit(1); }
    for (size_t i = 0; i < n; i++) {
        unsigned int v = (unsigned short)p[i];
        unsigned char b[2];
        b[0] = (unsigned char)(v & 0xFFu);
        b[1] = (unsigned char)((v >> 8) & 0xFFu);
        fwrite(b, 1, 2, f);
    }
    fclose(f);
}

static void print_hex(const unsigned char *p, size_t n) {
    for (size_t i = 0; i < n; i++) { printf("%02x", p[i]); }
}

static void dump_vector(const char *name, const short *samples, unsigned int channels,
                        unsigned int samplerate, unsigned int n) {
    qoa_desc enc_desc;
    memset(&enc_desc, 0, sizeof(enc_desc));
    enc_desc.channels = channels;
    enc_desc.samplerate = samplerate;
    enc_desc.samples = n;
    unsigned int out_len = 0;
    unsigned char *encoded = (unsigned char *)qoa_encode(samples, &enc_desc, &out_len);
    if (!encoded) { fprintf(stderr, "encode failed for %s\n", name); exit(1); }
    printf("ENC %s %u ", name, out_len);
    print_hex(encoded, out_len);
    printf("\n");

    qoa_desc dec_desc;
    memset(&dec_desc, 0, sizeof(dec_desc));
    short *decoded = qoa_decode(encoded, (int)out_len, &dec_desc);
    if (!decoded) { fprintf(stderr, "decode failed for %s\n", name); exit(1); }
    printf("DEC %s %u %u %u", name, dec_desc.channels, dec_desc.samplerate, dec_desc.samples);
    unsigned int count = dec_desc.samples * dec_desc.channels;
    for (unsigned int i = 0; i < count; i++) { printf(" %d", (int)decoded[i]); }
    printf("\n");

    free(encoded);
    free(decoded);
}

static void run_vectors(void) {
    short t20[20] = {
        1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000,
        -12000, -10000, -8000, -6000, -4000, -2000, 0, 2000, 4000, 6000
    };
    dump_vector("t20", t20, 1, 8000, 20);

    short t1[1] = { 12345 };
    dump_vector("t1", t1, 1, 8000, 1);

    short t23[23 * 2];
    for (int i = 0; i < 23; i++) {
        t23[2 * i] = (short)(i * 1000 - 11000);
        t23[2 * i + 1] = (short)(15000 - i * 1300);
    }
    dump_vector("t23_stereo", t23, 2, 44100, 23);

    short t21[21];
    for (int i = 0; i < 21; i++) { t21[i] = (short)(i * 300 - 3000); }
    dump_vector("t21", t21, 1, 8000, 21);
}

int main(int argc, char **argv) {
    if (argc > 1 && strcmp(argv[1], "vectors") == 0) {
        run_vectors();
        return 0;
    }

    Signal signals[4];
    signals[0].name = "mono_triangle_lcg";
    signals[0].channels = 1;
    signals[0].samplerate = 8000;
    signals[0].data = make_mono_triangle_lcg(&signals[0].samples);
    signals[1].name = "stereo_loud_quiet_peaks";
    signals[1].channels = 2;
    signals[1].samplerate = 44100;
    signals[1].data = make_stereo_loud_quiet_peaks(&signals[1].samples);
    signals[2].name = "silence_300";
    signals[2].channels = 1;
    signals[2].samplerate = 8000;
    signals[2].data = make_silence(&signals[2].samples);
    signals[3].name = "one_sample";
    signals[3].channels = 1;
    signals[3].samplerate = 8000;
    signals[3].data = make_one_sample(&signals[3].samples);

    FILE *meta = fopen("signals.txt", "wb");
    if (!meta) { fprintf(stderr, "cannot write signals.txt\n"); return 1; }

    for (int k = 0; k < 4; k++) {
        Signal *sig = &signals[k];
        qoa_desc enc_desc;
        memset(&enc_desc, 0, sizeof(enc_desc));
        enc_desc.channels = (unsigned int)sig->channels;
        enc_desc.samplerate = (unsigned int)sig->samplerate;
        enc_desc.samples = (unsigned int)sig->samples;

        unsigned int out_len = 0;
        unsigned char *encoded = (unsigned char *)qoa_encode(sig->data, &enc_desc, &out_len);
        if (!encoded) { fprintf(stderr, "encode failed for %s\n", sig->name); return 1; }

        char path[256];
        snprintf(path, sizeof(path), "%s.qoa", sig->name);
        write_bytes(path, encoded, out_len);

        qoa_desc dec_desc;
        memset(&dec_desc, 0, sizeof(dec_desc));
        short *decoded = qoa_decode(encoded, (int)out_len, &dec_desc);
        if (!decoded) { fprintf(stderr, "decode failed for %s\n", sig->name); return 1; }

        snprintf(path, sizeof(path), "%s.raw", sig->name);
        write_raw_s16(path, decoded, (size_t)dec_desc.samples * dec_desc.channels);

        fprintf(meta, "%s %d %d %d %u %u %u\n",
                sig->name, sig->channels, sig->samplerate, sig->samples,
                out_len, dec_desc.channels, dec_desc.samples);

        free(encoded);
        free(decoded);
        free(sig->data);
    }
    fclose(meta);
    return 0;
}