// args: -I outside -D EXTRA=2 -D SHOW -DTWO=4
// Files of the header's folder are part of it; of others only the types
// that it uses are.
#include "parts/part.h"
#include <outside.h>
#include "parts/part.h"
#ifdef SHOW
int shown(int a[EXTRA], Outside *o, OutsideNumber n);
#endif
#define FROM_COMMAND (EXTRA + TWO)
