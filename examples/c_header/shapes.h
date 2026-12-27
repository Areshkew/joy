/* A header of a C library. */
#define MAX_SHAPES 64

typedef enum { CIRCLE, SQUARE } Kind;

typedef struct {
    Kind kind;
    float x, y;
    const char *name;
} Shape;

/* Returns 0 when there is no room. */
int add_shape(const Shape *shape);
double total_area(void);
