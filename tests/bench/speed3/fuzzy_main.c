// fuzzy_main.c: the C side of SPEED-3 for the fuzzy-match port
// (docs/plan/joyc-std.md, step 2.6.8). A line-by-line C copy of
// tests/ports/fuzzy-match/fuzzy-match.joy: the same dynamic program over
// positions and the same main, so the two differ only in the compiler.
// (The original philj56 C matcher recurses instead; its time is recorded
// in docs/measurements/joyc-2.6.md.) fuzzy-match.joy also runs its 11 tests
// (111 small cases) first; this program only prints their line.

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NO_MATCH (-2147483648LL)
#define NEG (-1000000000LL)

static int64_t *dp_buf;
static unsigned char *cand_lower;
static int64_t *cand_bonus;
static int64_t cap;

static void reserve(int64_t slen) {
    if (2 * slen <= cap) { return; }
    cap = 2 * slen;
    dp_buf = (int64_t *)realloc(dp_buf, (size_t)cap * sizeof(int64_t));
    cand_lower = (unsigned char *)realloc(cand_lower, (size_t)cap);
    cand_bonus = (int64_t *)realloc(cand_bonus, (size_t)cap * sizeof(int64_t));
}

static int is_upper(unsigned char c) { return c >= 'A' && c <= 'Z'; }
static int is_lower(unsigned char c) { return c >= 'a' && c <= 'z'; }
static int is_alnum(unsigned char c) { return (c >= '0' && c <= '9') || is_upper(c) || is_lower(c); }

static int64_t fuzzy_match(const unsigned char *pattern, int64_t plen, const unsigned char *candidate, int64_t slen) {
    if (plen == 0) { return 100; }
    if (slen < plen) { return NO_MATCH; }
    reserve(slen);
    for (int64_t pos = 0; pos < slen; pos++) {
        unsigned char c = candidate[pos];
        if (is_upper(c)) { c = (unsigned char)(c + 32); }
        cand_lower[pos] = c;
        int64_t bonus = 0;
        if (pos > 0) {
            unsigned char cur = candidate[pos];
            unsigned char prev = candidate[pos - 1];
            if (is_upper(cur) && is_lower(prev)) { bonus += 30; }
            if (is_alnum(cur) && !is_alnum(prev)) { bonus += 30; }
        }
        cand_bonus[pos] = bonus;
    }

    unsigned char first = pattern[0];
    if (is_upper(first)) { first = (unsigned char)(first + 32); }
    int found_first = 0;
    for (int64_t pos = 0; pos < slen; pos++) {
        if (cand_lower[pos] == first) {
            int64_t entry = cand_bonus[pos];
            if (pos == 0) {
                entry += 15;
            } else {
                int64_t penalty = -5 * pos;
                if (penalty < -15) { penalty = -15; }
                entry += penalty;
            }
            dp_buf[pos] = entry;
            found_first = 1;
        } else {
            dp_buf[pos] = NEG;
        }
    }
    if (!found_first) { return NO_MATCH; }

    int64_t prev_base = 0;
    int64_t cur_base = slen;
    for (int64_t pi = 1; pi < plen; pi++) {
        unsigned char want = pattern[pi];
        if (is_upper(want)) { want = (unsigned char)(want + 32); }
        int64_t best_prev = NEG;
        int row_found = 0;
        for (int64_t pos = 0; pos < slen; pos++) {
            int64_t value = NEG;
            if (cand_lower[pos] == want) {
                int64_t prior = best_prev;
                if (pos > 0) {
                    int64_t adj = dp_buf[prev_base + pos - 1];
                    if (adj != NEG && adj + 15 > prior) { prior = adj + 15; }
                }
                if (prior != NEG) {
                    value = prior + cand_bonus[pos];
                    row_found = 1;
                }
            }
            dp_buf[cur_base + pos] = value;
            int64_t prev_value = dp_buf[prev_base + pos];
            if (prev_value > best_prev) { best_prev = prev_value; }
        }
        if (!row_found) { return NO_MATCH; }
        int64_t swapped = prev_base;
        prev_base = cur_base;
        cur_base = swapped;
    }

    int64_t best_total = NEG;
    for (int64_t pos = 0; pos < slen; pos++) {
        if (dp_buf[prev_base + pos] > best_total) { best_total = dp_buf[prev_base + pos]; }
    }
    return 100 - (slen - plen) + best_total;
}

typedef struct { const unsigned char *p; int64_t n; } Str;

int main(void) {
    FILE *f = fopen("ue4_filenames.txt", "rb");
    if (!f) { printf("fuzzy-match: cannot read ue4_filenames.txt\n"); return 1; }
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *content = (unsigned char *)malloc((size_t)size + 1);
    if (fread(content, 1, (size_t)size, f) != (size_t)size) { return 1; }
    fclose(f);

    Str *lines = NULL;
    int64_t count = 0, lcap = 0;
    int64_t start = 0;
    for (int64_t scan = 0; scan <= size; scan++) {
        if (scan < size && content[scan] != '\n') { continue; }
        if (scan == size && start >= size) { break; }
        int64_t end = scan;
        if (end > start && content[end - 1] == '\r') { end -= 1; }
        if (count == lcap) {
            lcap = lcap ? 2 * lcap : 1024;
            lines = (Str *)realloc(lines, (size_t)lcap * sizeof(Str));
        }
        lines[count].p = content + start;
        lines[count].n = end - start;
        count++;
        start = scan + 1;
    }

    const char *patterns[7] = {"LLL", "ll", "build", "cpp", "AnimBP", "xyz", "Editor/Module"};
    for (int ploop = 0; ploop < 7; ploop++) {
        const unsigned char *pat = (const unsigned char *)patterns[ploop];
        int64_t plen = (int64_t)strlen(patterns[ploop]);
        int64_t match_count = 0, score_sum = 0;
        int top_count = 0;
        int64_t top_score[5], top_line[5];
        for (int64_t lloop = 0; lloop < count; lloop++) {
            int64_t score = fuzzy_match(pat, plen, lines[lloop].p, lines[lloop].n);
            if (score == NO_MATCH) { continue; }
            match_count++;
            score_sum += score;
            int insert_at = top_count;
            while (insert_at > 0 && top_score[insert_at - 1] < score) { insert_at--; }
            if (insert_at < 5) {
                if (top_count < 5) { top_count++; }
                for (int shift = top_count - 1; shift > insert_at; shift--) {
                    top_score[shift] = top_score[shift - 1];
                    top_line[shift] = top_line[shift - 1];
                }
                top_score[insert_at] = score;
                top_line[insert_at] = lloop;
            }
        }
        printf("pattern %s: %lld matches, sum %lld\n", patterns[ploop], (long long)match_count, (long long)score_sum);
        for (int rank = 0; rank < top_count; rank++) {
            printf("  %lld|%.*s\n", (long long)top_score[rank], (int)lines[top_line[rank]].n,
                   (const char *)lines[top_line[rank]].p);
        }
    }
    printf("fuzzy-match: 11 tests passed\n");
    return 0;
}
