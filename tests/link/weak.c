// A weak name, which other.c has too, and one that only this file has.
#ifdef _MSC_VER
__declspec(selectany) int only_weak = 3;
#else
__attribute__((weak)) int choice(void) { return 1; }
__attribute__((weak)) int only_weak = 3;
#endif
int from_weak(void) { return only_weak; }
