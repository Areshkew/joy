/* interp_c.c: interp.joy in C, for one experiment of ir-interp-1.5.md.
 *
 * It runs the flat code that "irrun <file.joy> dump <out.bin>" writes, with
 * the same operations and the same loop: a slot per value, a switch on the
 * operation. Built with tcc and with zig cc -O0 and -O2, it shows how much
 * of the interpreter's time is the quality of joy1's machine code.
 *
 *     interp_c <code.bin> [count]
 *
 * Prints what print_u64 prints, then "run <seconds> steps <n>". With
 * "count" it also prints how often each operation ran, on standard error.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <windows.h>

typedef struct { int32_t op, dst, a, b; } Code;
typedef struct { int64_t code, nslots, nparams, frame, builtin, kfirst, kcount; } Func;

enum {
    OP_COPY = 1, OP_CONST, OP_ADD, OP_LDF, OP_STF, OP_BR, OP_JMP, OP_LTU, OP_LTS, OP_EQ, OP_NE,
    OP_SUB, OP_MUL, OP_XOR, OP_AND, OP_OR, OP_SHL, OP_SHRU, OP_SHRS, OP_CALL, OP_RET,
    OP_LEU, OP_LES, OP_GTU, OP_GTS, OP_GEU, OP_GES, OP_DIVU, OP_DIVS, OP_REMU, OP_REMS,
    OP_NEG, OP_NOT, OP_EXT, OP_ZEROF,
    OP_BLTU = 58, OP_BLTS, OP_BEQ, OP_BNE, OP_BLEU = 72, OP_BLES, OP_BGTU, OP_BGTS, OP_BGEU, OP_BGES
};
enum { C_S8 = 1, C_S16, C_S32, C_S64, C_U8, C_U16, C_U32, C_U64, C_BOOL, C_PTR };

#define STACK_WORDS 4194304
static Code *code;
static int32_t *args;
static int64_t *kslot, *kval;
static Func *funcs;
static int64_t *stack, sp, steps, counts[128];
static int counting;

static void fail(const char *why) { fprintf(stderr, "interp_c: %s\n", why); exit(1); }

static int64_t normal(int64_t v, int64_t k) {
    switch (k) {
    case C_S8: return (int8_t) v;
    case C_S16: return (int16_t) v;
    case C_S32: return (int32_t) v;
    case C_U8: case C_BOOL: return v & 0xFF;
    case C_U16: return v & 0xFFFF;
    case C_U32: return v & 0xFFFFFFFF;
    }
    return v;
}

static int64_t load(uint8_t *p, int64_t k) {
    switch (k) {
    case C_S32: return *(int32_t *) p;
    case C_U32: return *(uint32_t *) p;
    case C_S16: return *(int16_t *) p;
    case C_U16: return *(uint16_t *) p;
    case C_S8: return *(int8_t *) p;
    case C_U8: case C_BOOL: return *p;
    }
    return *(int64_t *) p;
}

static void store(uint8_t *p, int64_t k, int64_t v) {
    switch (k) {
    case C_S32: case C_U32: *(int32_t *) p = (int32_t) v; break;
    case C_S16: case C_U16: *(int16_t *) p = (int16_t) v; break;
    case C_S8: case C_U8: case C_BOOL: *p = (uint8_t) v; break;
    default: *(int64_t *) p = v;
    }
}

static int64_t divide(int op, int64_t a, int64_t b) {
    if (b == 0) fail("division by zero");
    if (op == OP_DIVU) return (int64_t) ((uint64_t) a / (uint64_t) b);
    if (op == OP_REMU) return (int64_t) ((uint64_t) a % (uint64_t) b);
    if (b == -1) return op == OP_DIVS ? (int64_t) (0 - (uint64_t) a) : 0;
    return op == OP_DIVS ? a / b : a % b;
}

static int64_t exec(Func *f, int64_t *slots, uint8_t *fb);

static int64_t call(int64_t fi, int64_t *slots) {
    Func *f = &funcs[fi];
    if (f->builtin) { printf("%llu\n", (unsigned long long) slots[0]); return 0; }
    if (f->nslots < 0) fail("call to an unsupported procedure");
    int64_t words = f->nslots + (f->frame + 7) / 8;
    if (sp + words > STACK_WORDS) fail("the interpreter stack is full");
    sp += words;
    for (int64_t k = f->kfirst; k < f->kfirst + f->kcount; k++) slots[kslot[k]] = kval[k];
    int64_t r = exec(f, slots, (uint8_t *) &slots[f->nslots]);
    sp -= words;
    return r;
}

#define S(x) slots[x]
#define U(x) ((uint64_t) slots[x])

static int64_t exec(Func *f, int64_t *slots, uint8_t *fb) {
    int64_t pc = f->code;
    for (;;) {
        Code *c = &code[pc++];
        steps++;
        if (counting) counts[c->op & 127]++;
        switch (c->op) {
        case OP_COPY: S(c->dst) = S(c->a); break;
        case OP_CONST: S(c->dst) = ((int64_t) c->b << 32) | ((int64_t) c->a & 0xFFFFFFFF); break;
        case OP_ADD: S(c->dst) = (int64_t) (U(c->a) + U(c->b)); break;
        case OP_LDF: S(c->dst) = load(fb + c->a, c->b); break;
        case OP_STF: store(fb + c->a, c->dst, S(c->b)); break;
        case OP_BR: if (S(c->a)) pc = c->dst; break;
        case OP_JMP: pc = c->a; break;
        case OP_BLTU: if (U(c->a) < U(c->b)) pc = c->dst; break;
        case OP_BLTS: if (S(c->a) < S(c->b)) pc = c->dst; break;
        case OP_BEQ: if (S(c->a) == S(c->b)) pc = c->dst; break;
        case OP_BNE: if (S(c->a) != S(c->b)) pc = c->dst; break;
        case OP_BLEU: if (U(c->a) <= U(c->b)) pc = c->dst; break;
        case OP_BLES: if (S(c->a) <= S(c->b)) pc = c->dst; break;
        case OP_BGTU: if (U(c->a) > U(c->b)) pc = c->dst; break;
        case OP_BGTS: if (S(c->a) > S(c->b)) pc = c->dst; break;
        case OP_BGEU: if (U(c->a) >= U(c->b)) pc = c->dst; break;
        case OP_BGES: if (S(c->a) >= S(c->b)) pc = c->dst; break;
        case OP_LTU: S(c->dst) = U(c->a) < U(c->b); break;
        case OP_LTS: S(c->dst) = S(c->a) < S(c->b); break;
        case OP_EQ: S(c->dst) = S(c->a) == S(c->b); break;
        case OP_NE: S(c->dst) = S(c->a) != S(c->b); break;
        case OP_LEU: S(c->dst) = U(c->a) <= U(c->b); break;
        case OP_LES: S(c->dst) = S(c->a) <= S(c->b); break;
        case OP_GTU: S(c->dst) = U(c->a) > U(c->b); break;
        case OP_GTS: S(c->dst) = S(c->a) > S(c->b); break;
        case OP_GEU: S(c->dst) = U(c->a) >= U(c->b); break;
        case OP_GES: S(c->dst) = S(c->a) >= S(c->b); break;
        case OP_SUB: S(c->dst) = (int64_t) (U(c->a) - U(c->b)); break;
        case OP_MUL: S(c->dst) = (int64_t) (U(c->a) * U(c->b)); break;
        case OP_XOR: S(c->dst) = S(c->a) ^ S(c->b); break;
        case OP_AND: S(c->dst) = S(c->a) & S(c->b); break;
        case OP_OR: S(c->dst) = S(c->a) | S(c->b); break;
        /* x64 masks shift counts to 6 bits, like joy1's code. */
        case OP_SHL: S(c->dst) = (int64_t) (U(c->a) << (S(c->b) & 63)); break;
        case OP_SHRU: S(c->dst) = (int64_t) (U(c->a) >> (S(c->b) & 63)); break;
        case OP_SHRS: S(c->dst) = S(c->a) >> (S(c->b) & 63); break;
        case OP_CALL: {
            Func *g = &funcs[c->a];
            int64_t *dst = &stack[sp];
            for (int64_t i = 0; i < g->nparams; i++) dst[i] = slots[args[c->b + i]];
            S(c->dst) = call(c->a, dst);
            break;
        }
        case OP_RET: return c->a < 0 ? 0 : S(c->a);
        case OP_DIVU: case OP_DIVS: case OP_REMU: case OP_REMS:
            S(c->dst) = divide(c->op, S(c->a), S(c->b)); break;
        case OP_NEG: S(c->dst) = (int64_t) (0 - U(c->a)); break;
        case OP_NOT: S(c->dst) = ~S(c->a); break;
        case OP_EXT: S(c->dst) = normal(S(c->a), c->b); break;
        case OP_ZEROF: memset(fb + c->a, 0, (size_t) c->b); break;
        default: fail("unknown operation");
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 2) fail("usage: interp_c <code.bin> [count]");
    counting = argc > 2;
    FILE *in = fopen(argv[1], "rb");
    if (!in) fail("cannot read the code file");
    int64_t head[5];
    if (fread(head, 8, 5, in) != 5) fail("short file");
    funcs = malloc(head[0] * sizeof(Func));
    code = malloc(head[1] * sizeof(Code));
    args = malloc((head[2] + 1) * 4);
    if (fread(funcs, sizeof(Func), head[0], in) != (size_t) head[0] ||
        fread(code, sizeof(Code), head[1], in) != (size_t) head[1] ||
        fread(args, 4, head[2], in) != (size_t) head[2]) fail("short file");
    kslot = malloc((head[4] + 1) * 8);
    kval = malloc((head[4] + 1) * 8);
    if (fread(kslot, 8, head[4], in) != (size_t) head[4] ||
        fread(kval, 8, head[4], in) != (size_t) head[4]) fail("short file");
    fclose(in);
    stack = calloc(STACK_WORDS, 8);
    LARGE_INTEGER t0, t1, fq;
    QueryPerformanceFrequency(&fq);
    QueryPerformanceCounter(&t0);
    call(head[3], stack);
    QueryPerformanceCounter(&t1);
    printf("run %.6f steps %lld\n", (double) (t1.QuadPart - t0.QuadPart) / fq.QuadPart, (long long) steps);
    if (counting)
        for (int i = 0; i < 128; i++)
            if (counts[i]) fprintf(stderr, "op %d: %lld (%.1f%%)\n", i, (long long) counts[i], 100.0 * counts[i] / steps);
    return 0;
}
