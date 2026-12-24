#define OUTSIDE 5
typedef int OutsideNumber;
typedef struct Inner { int a; } Inner;
typedef struct Outside { Inner inner; struct Unused *unused; } Outside;
int outside(void);
struct NotUsed { int a; };
