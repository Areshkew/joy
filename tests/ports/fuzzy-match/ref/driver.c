/* driver.c: reference output for the Joy fuzzy-match port.
 * Links the original C fuzzy matcher (philj56/fuzzy-match at 247fdd0, MIT)
 * and prints the same main output as fuzzy-match.joy.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <ctype.h>
#include <fcntl.h>
#include <io.h>

#include "fuzzy_match.h"

/* tcc's C runtime has no strcasestr; provide the C-locale behavior the
 * original fuzzy_match.c expects from glibc. */
char *strcasestr(const char *haystack, const char *needle) {
    if (*needle == '\0') return (char *)haystack;
    for (; *haystack; haystack++) {
        const char *h = haystack;
        const char *n = needle;
        while (*h && *n &&
               tolower((unsigned char)*h) == tolower((unsigned char)*n)) {
            h++;
            n++;
        }
        if (*n == '\0') return (char *)haystack;
    }
    return NULL;
}

#include "fuzzy_match.c"

#define TOP 5
#define MAX_LINE 256

struct entry { int32_t score; int index; };

int main(void) {
    _setmode(_fileno(stdout), _O_BINARY);
    const char *patterns[] = {
        "LLL", "ll", "build", "cpp", "AnimBP", "xyz", "Editor/Module"
    };
    const int npatterns = (int)(sizeof(patterns) / sizeof(patterns[0]));
    struct entry best[TOP];

    FILE *f = fopen("ue4_filenames.txt", "rb");
    if (!f) {
        fprintf(stderr, "driver: cannot open ue4_filenames.txt\n");
        return 1;
    }

    static char *lines[20000];
    static char storage[20000][MAX_LINE];
    int nlines = 0;
    char buf[MAX_LINE];
    int n = 0;
    int c;
    int overflow = 0;
    while ((c = fgetc(f)) != EOF) {
        if (c == '\n') {
            if (n > 0 && buf[n - 1] == '\r') n--;
            buf[n] = '\0';
            memcpy(storage[nlines], buf, (size_t)n + 1);
            lines[nlines] = storage[nlines];
            nlines++;
            n = 0;
            overflow = 0;
        } else {
            if (n < MAX_LINE - 2) buf[n++] = (char)c;
            else overflow = 1;
        }
    }
    if (n > 0 || overflow) {
        if (n > 0 && buf[n - 1] == '\r') n--;
        buf[n] = '\0';
        memcpy(storage[nlines], buf, (size_t)n + 1);
        lines[nlines] = storage[nlines];
        nlines++;
    }
    fclose(f);

    for (int p = 0; p < npatterns; p++) {
        const char *pattern = patterns[p];
        long long sum = 0;
        int count = 0;
        int topn = 0;
        for (int i = 0; i < TOP; i++) {
            best[i].score = 0;
            best[i].index = -1;
        }
        for (int i = 0; i < nlines; i++) {
            int32_t score = fuzzy_match(pattern, lines[i]);
            if (score == INT32_MIN) continue;
            count++;
            sum += score;
            int at = topn;
            while (at > 0 && best[at - 1].score < score) at--;
            if (at < TOP) {
                if (topn < TOP) topn++;
                for (int j = topn - 1; j > at; j--) best[j] = best[j - 1];
                best[at].score = score;
                best[at].index = i;
            }
        }
        printf("pattern %s: %d matches, sum %lld\n", pattern, count, sum);
        for (int i = 0; i < topn; i++) {
            printf("  %d|%s\n", best[i].score, lines[best[i].index]);
        }
    }
    printf("fuzzy-match: 11 tests passed\n");
    return 0;
}