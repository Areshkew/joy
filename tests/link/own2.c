// The other file of own.c.
#ifdef _WIN32
__declspec(thread) int shared = 7;
__declspec(thread) const char *text = "ok";
#else
__thread int shared = 7;
__thread const char *text = "ok";
#endif
int *shared_place(void) { return &shared; }
