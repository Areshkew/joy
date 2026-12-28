// C code that calls the program.
int joy_twice(int);
int call_back(int n) { return joy_twice(n) + 1; }

// Does Windows find the module with this code? joyc run has it in no file.
int in_a_module(void) {
#ifdef _WIN32
    __declspec(dllimport) int __stdcall GetModuleHandleExW(unsigned long, const void *, void **);
    static int here;
    void *module = 0;
    return GetModuleHandleExW(4 | 2, &here, &module) != 0 && module != 0;
#else
    return 1;
#endif
}
