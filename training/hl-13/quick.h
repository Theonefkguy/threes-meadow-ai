#pragma once
#include "patterns.h"
alignas(128) float orbit[3][65536];
void prepare(){
    for(int k=0;k<65536;k++){
        orbit[0][k]=box[0][flipH(k)];
        orbit[1][k]=box[0][flipV(k)];
        orbit[2][k]=box[0][flipV(flipH(k))];
    }
}
INLINE float quicker(B x,B y){
    return (box[0][square(x)]+orbit[0][square(x>>8)]+orbit[1][square(x>>32)]+orbit[2][square(x>>40)])
        +(box[1][square(x>>4)]+box[1][flipV(square(x>>36))]+box[1][square(y>>4)]+box[1][flipV(square(y>>36))])+box[2][square(x>>20)];
}
