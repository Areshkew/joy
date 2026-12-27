// Variables of the library, and other names for them.
typedef void (*Clear)(unsigned int mask);
typedef struct { int x, y; } Point;
struct Hidden;
extern int count, *first;
extern const char *const title;
extern char name[16];
extern const char version[];
extern Point origin, corners[4];
extern Clear lib_clear;
#define clear lib_clear
extern int (*hook)(int a, char **names);
extern struct Hidden hidden;
extern struct Hidden *current;
extern int in;
int defined_here = 5;
extern int count;
static int own_one;
extern _Thread_local int own_error;
extern __thread int own_error2;
#ifdef _WIN32
#define THREAD __declspec(thread)
#else
#define THREAD __thread
#endif
THREAD extern int own_error3;
#undef THREAD
int after(void);
