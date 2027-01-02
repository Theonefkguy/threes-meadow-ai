#pragma once
// Number of empty cells plus disjoint pairs in a line, and possible
// ordinary cards compatible with a hole. Two crossing lines see one hole.
constexpr int span=33*9*9*9;
float lossCost=0,missCost=0,lowCost=0,sideCost=0;
inline int safety(int k){
    Signals s(k,false);int need=0;
    for(int i=0;i<4;i++)if(!cell(k,i)){
        for(int j=i-1;j<=i+1;j+=2)if(j>=0&&j<4){
            int v=cell(k,j);if(v>=1&&v<=3)need|=1<<((v==3?3:3-v)-1);
        }
    }
    return s.a[0]+2*s.a[2]+33*((need&1)+9*((need>>1)&1)+81*(need>>2));
}
inline int support(int v){return (v%9?1:0)+(v/9%9?2:0)+(v/81?4:0);}
inline float offset(int i){
    int life=i%33,cover=__builtin_popcount(support(i/33));
    float d=1.f-cover/3.f;
    return life==2?-lossCost*d-missCost*(cover==0):life==4?-lowCost-sideCost*d:0;
}
