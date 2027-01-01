#pragma once
#include "shape.h"
// Local 2x2 windows, oriented towards the nearest corner or edge.
float box[3][65536];
INLINE unsigned square(B x){return (x&255)|((x>>8)&0xff00);}
INLINE H flipH(H u){return H((u&0xf0f)*16+(u&0xf0f0)/16);}
INLINE H flipV(H u){return H((u<<8)|(u>>8));}
INLINE H flipD(H u){return H((u&0xf00f)+((u>>4)&240)+((u<<4)&3840));}
INLINE float boxes(B x,B y){
    return (box[0][square(x)]+box[0][flipH(square(x>>8))]+
            box[0][flipV(square(x>>32))]+box[0][flipV(flipH(square(x>>40)))])
        + (box[1][square(x>>4)]+box[1][flipV(square(x>>36))]+
           box[1][square(y>>4)]+box[1][flipV(square(y>>36))])+box[2][square(x>>20)];
}
void loadPattern(const string &file){
    ifstream in(file,ios::binary);
    in.read((char*)base,sizeof base);in.read((char*)box,sizeof box);
    if(!in||in.peek()!=EOF)abort();
}
void savePattern(const string &file){
    ofstream out(file,ios::binary);
    out.write((char*)base,sizeof base);out.write((char*)box,sizeof box);if(!out)abort();
}
