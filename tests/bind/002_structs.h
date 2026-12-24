// Structs, unions, and types that C does not describe.
typedef struct Point { int x, y; } Point;
typedef struct { Point from; Point to; } Line;
struct Tagged { char name[16]; struct Tagged *next, **all; };
typedef struct Tagged Tagged2;
typedef struct Hidden Hidden;
typedef struct Hidden_T *HiddenPointer;
struct OnlyNamed;

typedef struct Node {
    int kind;
    union { int number; const char *text; struct { short low, high; }; };
    union { float f; int i; } value;
    struct { int a; } list[2], *pointer;
    struct Node *next;
} Node;

typedef union { unsigned char bytes[8]; double number; Point point; } Mixed;
struct Buffer { int count; char data[]; };
struct OldBuffer { short count; double data[0]; };
struct Empty {};
typedef struct { int unused; } *Opaque;
typedef struct { struct Buffer *buffer; struct Empty *empty; struct OnlyNamed *named; } Holder;
typedef Point Points[3], *PointPointer;
struct Arrays { Points points; int grid[2][3]; Hidden *hidden[4]; };
typedef struct Twice Twice;
typedef struct Twice Twice;
struct Twice { int once; };
