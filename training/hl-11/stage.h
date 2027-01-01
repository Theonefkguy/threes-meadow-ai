#pragma once
#include "board.h"
inline bool bridge(B x){
    B q=(x>>2)&(x>>3)&0x1111111111111111ULL; // cells of rank 12,13,14 or 15
    B y=x>>1;
    return (q&~x&~y) && (q&x&~y) && (q&~x&y);
}
inline bool secondLarge(B x){
    B q=(x>>2)&(x>>3)&0x1111111111111111ULL;
    return __builtin_popcountll(q&x&~(x>>1))>=2 || __builtin_popcountll(q&(x>>1))>=2 || (q&x&(x>>1));
}
