#include <stdio.h>
#include "math_util.h"

static int scale(int x) {
    return x * 2;
}

int add_ints(int a, int b) {
    printf("%d", a);
    return scale(a) + b;
}
