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
// The public progress reached in the current game. Stages are nondecreasing.
inline int milestone(B b,int h){
    if(h<=11)return -1;
    if(h==12)return 0;
    if(h==13)return 1;
    if(h>=15||secondLarge(b))return 5;
    if(bridge(b))return 4;
    B q=(b>>2)&(b>>3)&b&~(b>>1)&0x1111111111111111ULL;
    return q?3:2;
}
