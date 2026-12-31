// Where Microsoft's compiler has rules of its own: bit fields of 0 bits, bit fields in a union,
// and an alignment that the source asks for in a packed struct.
#ifdef _WIN32
struct ZeroAfterMember { unsigned a; int : 0; unsigned b : 29; };
struct ZeroAfterLong { unsigned long long a; unsigned b; int : 0; unsigned c : 29; };
struct ZeroFirst { long long : 0; char a; };
struct ZeroAtOddByte { char a; int : 0; unsigned b : 3; };
struct ZeroAfterBits { char a : 5; long long : 0; char b; };
struct ZeroLast { char a : 5; int : 0; };
struct ZeroTwice { char a : 5; int : 0; long long : 0; char b : 3; };
#endif

union BitsAndByte { unsigned a : 5; unsigned char b; };
struct HasBitUnion { char a; union BitsAndByte b; char c; };
#ifdef _WIN32
union NoName { long long : 7; char a; };
union ZeroInUnion { char a : 5; long long : 0; char b; };
union ZeroAfterByte { char a; long long : 0; };
struct HasUnions { char a; union NoName b; union ZeroInUnion c; union ZeroAfterByte d; };

#define ALIGN(n) __declspec(align(n))
#else
#define ALIGN(n) __attribute__((aligned(n)))
#endif
struct ALIGN(16) Asked16 { int x; };
struct Holds16 { struct Asked16 a; };
#pragma pack(push, 1)
struct PackedAsked { char a; struct Asked16 b; };
struct PackedArray { char a; struct Asked16 b[2]; };
struct PackedInner { char a; struct Holds16 b; };
struct PackedMember { char a; _Alignas(8) char b; };
struct PackedTwice { char a; struct PackedMember b; };
#pragma pack(pop)
