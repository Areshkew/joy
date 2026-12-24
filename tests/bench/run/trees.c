#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct Node Node;
struct Node { Node *left, *right; };

static Node *grow(int64_t depth) {
    Node *t = malloc(sizeof(Node));
    t->left = t->right = NULL;
    if (depth > 0) { t->left = grow(depth - 1); t->right = grow(depth - 1); }
    return t;
}

static int64_t count(const Node *t) { return t->left == NULL ? 1 : 1 + count(t->left) + count(t->right); }

static void drop(Node *t) {
    if (t->left != NULL) { drop(t->left); drop(t->right); }
    free(t);
}

int main(int argc, char **argv) {
    int64_t n = argc > 1 ? atoll(argv[1]) : 8;
    Node *old = grow(n);
    int64_t all = 0;
    for (int64_t depth = 4; depth <= n; depth += 2) {
        for (int64_t i = 0; i < (int64_t)1 << (n - depth + 4); i++) {
            Node *t = grow(depth);
            all += count(t);
            drop(t);
        }
    }
    printf("%lld %lld\n", (long long)all, (long long)count(old));
    drop(old);
    return 0;
}
