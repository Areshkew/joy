// C code that is on the stack when the program stops.
int deep_read(int *p, int n) {
    volatile char b[300];
    b[n] = 1;
    if (n > 0) return deep_read(p, n - 1) + b[n];
    return *p;
}
int through(int (*f)(int), int n) { volatile int x = n; return f(x) + x; }
