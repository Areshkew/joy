// More than 65535 sections: many_v<i> and the local many_w<i> are i, each i in a section of its own.
// Their section numbers do not all fit in the 2 bytes of a symbol, where 0xFF00 to 0xFFFF are special.
__asm__(
    ".altmacro\n"
    ".macro many_sect i\n"
    ".section .rodata.v\\i,\"a\"\n"
    ".globl many_v\\i\n"
    "many_v\\i: .long \\i\n"
    "many_w\\i: .long \\i\n"
    ".section .data.rel.ro.many,\"aw\"\n"
    ".quad many_v\\i, many_w\\i\n"
    ".endm\n"
    ".section .data.rel.ro.many,\"aw\"\n"
    ".balign 8\n"
    ".globl many_table\n"
    "many_table:\n"
    ".set n, 0\n"
    ".rept 66000\n"
    "many_sect %n\n"
    ".set n, n + 1\n"
    ".endr\n"
    ".text\n");
extern const int *const many_table[66000][2] __attribute__((visibility("hidden")));
extern int many_missing(void) __attribute__((weak));
int many_common;
int many_wrong(void) {
    int wrong = 0;
    for (int i = 0; i < 66000; i++) wrong += (*many_table[i][0] != i) + (*many_table[i][1] != i);
    return wrong;
}
int many_other(void) { many_common += 5; return many_common + (many_missing ? 100 : 0); }
