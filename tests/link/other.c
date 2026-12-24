// The second file of the library: it needs parts.c, and parts.c needs it.
int shared;
int other_number = 1000;
const char *const other_words[] = {"left", "right"};

int add(int a, int b);
const char *word(int i);
int other_side(int n) { return n ? word(2)[0] : add(1, 1); }

// The one in weak.c gives way to it.
int choice(void) { return 40000; }
