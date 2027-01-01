#pragma once
// Root stage stays fixed for all descendants of one decision.
#ifdef RISK
#include "danger.h"
#endif
struct alignas(128) Bank{
    float outside[65536],inside[65536],corner[4][65536],edge[2][65536],center[65536];
#ifdef RISK
    B rim[65536],core[65536];float correction[capacity];
    INLINE B joint(B x)const{return rim[line(x,0)]+rim[line(x,3)]+core[line(x,1)]+core[line(x,2)];}
#endif
    void read(ifstream &s,int stage){
#ifdef RISK
        const Risk& r=risks[stage];
#ifdef RESCUE
        for(int a=0;a<span;a++)correction[a]=offset(a)*(stage==0?.33f:stage==1?.70f:1.f);
#else
        for(int a=0;a<capacity;a++){
            int group=0,v=a;
            for(int j=0;j<4;j++){
                constexpr int sizes[4]={9,17,33,25};int n=sizes[j];
                int m=v%n;v/=n;
                if(!r.index[j])m/=2;
                group=8*group+min(7,m);
            }
            float val=0;for(int j=0;j<4;j++)val+=mult[j]*r.adjust[group][j];
            correction[a]=stage==1?val*.72f:val;
        }
#endif
#endif
        s.read((char*)base,sizeof base);s.read((char*)box,sizeof box);if(!s)abort();
        for(int i=0;i<65536;i++){
            outside[i]=base[i].outer;inside[i]=base[i].inner;
#ifdef RISK
            rim[i]=together(i,true,outside[i],r);
            core[i]=together(i,false,inside[i],r);
#endif
            corner[0][i]=box[0][i];corner[1][i]=box[0][flipH(i)];
            corner[2][i]=box[0][flipV(i)];corner[3][i]=box[0][flipV(flipH(i))];
            edge[0][i]=box[1][i];edge[1][i]=box[1][flipV(i)];center[i]=box[2][i];
        }
    }
    INLINE float lines(B x)const{
        return (outside[line(x,0)]+outside[line(x,3)])+(inside[line(x,1)]+inside[line(x,2)]);
    }
    INLINE float estimate(Board b)const{
        B x=b.x,y=b.y;
#ifdef PACT
        // Load the row, column and square scores using precomputed line contributions.
        B v=joint(x)+joint(y);
        float score=float(int(U(v))-(1<<30))*(1.f/65536);
        float left=score+correction[v>>32];
#endif
        float a=corner[0][square(x)]+corner[1][square(x>>8)]+corner[2][square(x>>32)]+corner[3][square(x>>40)];
        float c=edge[0][square(x>>4)]+edge[1][square(x>>36)]+edge[0][square(y>>4)]+edge[1][square(y>>36)];
#ifdef PACT
        return left+((a+c)+center[square(x>>20)]);
#elif defined(RISK)
        B v=joint(x)+joint(y);
        float score=float(int(U(v))-(1<<30))*(1.f/65536);
        return (score+correction[v>>32])+((a+c)+center[square(x>>20)]);
#else
        return (lines(x)+lines(y))+((a+c)+center[square(x>>20)]);
#endif
    }
};
#include "geometry.h"
geo::Model geometry[5];
const geo::Model* supplement=nullptr;
bool active[5]{};
Bank banks[13];const Bank* current=nullptr;
void loadBanks(const char* path){
    ifstream file(path,ios::binary);
    for(int idx=0;idx<3;idx++)banks[idx].read(file,idx);
#ifdef PIVOT
    if(file.peek()!=EOF)banks[3].read(file,2);
    else banks[3]=banks[2];
#endif
    if(file.peek()!=EOF)abort();
}
void loadEnd(const char* name,int idx=4){
    ifstream in(name,ios::binary);
    banks[idx].read(in,2);
    if(!in||in.peek()!=EOF)abort();
}
#ifdef POST
struct PostCache{B key;float value;};
alignas(128) PostCache posts[1<<POST];
INLINE float eval(Board b){
    B mix=(b.x^(b.x>>21))*0x9e3779b97f4a7c15ULL;
    auto &e=posts[mix>>(64-POST)];
    if(e.key==b.x)return e.value;
    float s=current->estimate(b);e={b.x,s};return s;
}
#else
INLINE float eval(Board b){
    float v=current->estimate(b);
    if(supplement)v+=supplement->score(b);
    return v;
}
#endif
