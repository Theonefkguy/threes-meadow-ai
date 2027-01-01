#pragma once
#include "board.h"
namespace geo {
constexpr int length=1<<18;
struct Model {
    // Compress a row to two 3-cell strips, each read from the nearer corner.
    B strips[65536]{};
    float weight[length]{};
    void init(int phase){
        int ladder=phase==1?13:14;
        for(int line=0;line<65536;line++){
            B code=0;
            for(int lane=0;lane<2;lane++)for(int j=0;j<3;j++){
                int a=cell(line,lane?3-j:j);
                int u=a==0?0:a<=2?1:a<=4?2:a<=7?3:a<ladder-3?4:a<ladder-1?5:a==ladder-1?6:7;
                code|=B(u)<<(32*lane+3*j);
            }
            strips[line]=code;
        }
    }
    INLINE B key(B x,int i,int j)const{
        return strips[line(x,i)]|(strips[line(x,j)]<<9);
    }
    INLINE float pair(B k)const{return weight[U(k)]+weight[k>>32];}
    INLINE float score(Board b)const{
        return (pair(key(b.x,0,1))+pair(key(b.x,3,2)))+
               (pair(key(b.y,0,1))+pair(key(b.y,3,2)));
    }
};
}
