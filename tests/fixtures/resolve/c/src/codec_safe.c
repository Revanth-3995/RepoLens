#include "codec.h"

static int encode_step(int v) {
    return v * 17;
}

int codec_safe_encode(int x) {
    int s = encode_step(x);
    return mix_bits(s, compute_hash(x));
}
