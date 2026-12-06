#include "codec.h"

static int encode_step(int v) {
    return compute_hash(v) + 7;
}

int codec_encode(int x) {
    int h = encode_step(x);
    return APPLY_MIX(h, x);
}
