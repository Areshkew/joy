// What Joy cannot have is left out and listed; the rest stays.
// clang: no
#include <stdio.h>
#include <missing.h>
static inline int doubled(int a) { if (a) { return a * 2; } return 0; }
extern int variable;
extern const char *const table[];
static int private_one(void);
Unknown *uses_unknown(int a);
struct HasUnknown { int a; Unknown b; };
void pointer_to_it(struct HasUnknown *h);
void value_of_it(struct HasUnknown h);
_Complex double complex_one(void);
int array_of(int a[sizeof(struct HasUnknown)]);
typedef int Bad[nobody];
void prints(FILE *out);
long double precise(long double a);
struct Precise { char a; long double b; };
#define MAXIMUM(a, b) ((a) > (b) ? (a) : (b))
#define KEYWORDS extern int
#define CALLS doubled(4)
#define WIDE_TEXT L"wide"
int stays(int a);
typedef struct { int a } Broken;
int stays_too(int a);
