// Bit fields with #pragma pack: in a union several integers for them would all start at byte 0,
// and with any number a field can cross a unit of its type.
#pragma pack(push, 1)
union Three { unsigned long long a : 19; };
union Seven { unsigned a : 3; unsigned long long b : 49; char c; };
union Nine { unsigned long long a : 33; char b[9]; };
struct Holds { char a; union Three b; union Seven c; union Nine d; char e; };
#pragma pack(pop)
#pragma pack(push, 8)
struct Crosses { unsigned a : 20; unsigned b : 20; unsigned long long c : 50; };
#pragma pack(pop)
struct Around { short a; union Three b; int c; };
union Three by_value(union Three a);
