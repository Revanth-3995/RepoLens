#ifndef CODEC_H
#define CODEC_H

#include "hash_util.h"

int codec_encode(int x);
int codec_safe_encode(int x);

#define APPLY_MIX(x, y) mix_bits((x), (y))

#endif
