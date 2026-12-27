// args: parts/second.h
// The second header is translated too, though this one does not include it.
#ifndef TWO_HEADERS_H
#define TWO_HEADERS_H
typedef struct Pair { int a; long long b; } Pair;
int first_of(Pair *p);
#define FIRST 1
#endif
