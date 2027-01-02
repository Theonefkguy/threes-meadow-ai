#pragma once
#include "policy.h"
#include <random>
constexpr int K=5;
int ix[K][65536];
H rev4(H k){return flipH(flipV(k));}
H color(H k){
    int v=0;
    for(int j=0;j<4;j++){
        int a=cell(k,j);if(a==1||a==2)a=3-a;
        v|=a<<(4*j);
    }
    return v;
}
H canonical(int f,H k){
    H u=65535;
    for(H t:{k,color(k)}){
        if(f<=1)u=min({u,t,rev4(t)});
        if(f==2)u=min({u,t,flipD(t)});
        if(f==3)u=min({u,t,flipH(t)});
        if(f==4)for(H j:{t,flipD(t)})u=min({u,j,flipH(j),flipV(j),rev4(j)});
    }
    return u;
}
struct Shapes{
    H u[17];
    explicit Shapes(Board b){
        B x=b.x,y=b.y;
        H p[17]={line(x,0),line(x,3),line(y,0),line(y,3),
                line(x,1),line(x,2),line(y,1),line(y,2),
                H(square(x)),flipH(square(x>>8)),flipV(square(x>>32)),flipV(flipH(square(x>>40))),
                H(square(x>>4)),flipV(square(x>>36)),H(square(y>>4)),flipV(square(y>>36)),H(square(x>>20))};
        for(int i=0;i<17;i++)u[i]=ix[i/4][p[i]];
    }
};
