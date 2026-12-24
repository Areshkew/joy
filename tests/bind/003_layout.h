// Members in places where Joy does not put them. Bit fields differ between
// Microsoft's compiler and the others.
#include <stdint.h>
struct Flags { unsigned a : 1, b : 3; unsigned : 4; unsigned c : 8; };
struct Crossing { unsigned a : 20; unsigned b : 20; unsigned c : 30; };
struct MixedBits { char a : 3; int b : 5; short c; unsigned long long d : 40; unsigned e : 10; };
struct AfterChar { char first; int a : 24; char last; };
struct ZeroWidth { int a : 4; int : 0; int b : 4; };
struct OneByte { uint8_t a : 4, b : 4; uint8_t c; };
union BitUnion { unsigned a : 5; unsigned char b; };
struct Named { int x; struct { unsigned lo : 16, hi : 16; } bits; };

#pragma pack(push, 1)
struct Packed { char a; int b; double c; short d; };
struct PackedEven { int a; int b; };
struct PackedBits { char a; unsigned b : 12; unsigned c : 4; };
#pragma pack(pop)
#pragma pack(push, 4)
struct Pack4 { int a; double b; char c; };
#pragma pack(pop)
struct NotPacked { char a; int b; struct Packed c; struct Packed *d; };
#pragma pack(2)
struct Pack2 { char a; int b; };
#pragma pack()
struct AfterPack { char a; int b; };

#if defined(_WIN32)
#define ALIGN16 __declspec(align(16))
#else
#define ALIGN16 __attribute__((aligned(16)))
#endif
struct ALIGN16 Aligned { float v[3]; };
struct WithAligned { int a; struct Aligned b; char c; };
struct MemberAligned { char a; _Alignas(8) int b; char c; };
#ifndef _WIN32
struct Attribute { char a; int b; } __attribute__((packed));
struct __attribute__((packed, aligned(4))) Both { char a; short b; };
#endif

#ifndef _WIN32
void both(struct Both *b);
#endif
void by_pointer(struct Packed *p, struct Aligned *a);
void by_value(struct Packed p);
struct Aligned gives_value(void);
struct Flags bits_by_value(struct Flags f);
