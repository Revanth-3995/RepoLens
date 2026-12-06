#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "codec.h"
#include "hash_util.h"

int compute_hash(int x) {
    return x * 31;
}

int mix_bits(int a, int b) {
    return compute_hash(a) ^ compute_hash(b);
}

static int local_helper(int v) {
    return v + 1;
}

static int accum(int n) {
    int s = 0;
    s += compute_hash(n);
    s += local_helper(n);
    s += mix_bits(n, s);
    return s;
}

int main(void) {
    int (*fp)(int) = compute_hash;
    int (*cb)(int, int) = mix_bits;
    int a = compute_hash(5);
    int b = local_helper(a);
    int c = mix_bits(a, b);
    int d = accum(c);
    int e = accum(d);
    int f = compute_hash(e);
    int g = codec_encode(f);
    int h = codec_safe_encode(g);
    int m = APPLY_MIX(a, h);
    void* buf = malloc(16);
    memset(buf, 0, 16);
    free(buf);
    printf("%d %d %d", fp(b), cb(f, m), h);
    return 0;
}
