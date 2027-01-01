#pragma once
#include "policy.h"
// Look ahead through the next ordinary draws, reducing work on decisive positions.
float outerCut=70,firstGap=20;
struct Deck{
    int left[3],sum;
    explicit Deck(const State &s):left{s.bag[0],s.bag[1],s.bag[2]},sum(left[0]+left[1]+left[2]){
        if(!sum){left[0]=left[1]=left[2]=4;sum=12;}
    }
};
INLINE float fourth(Board b,const Deck &deck,int used){
    Candidates h;h.build(b);
    if(!h.n)return cfg.dead;
    if(h.initial[0]>90000)return 1800;
    float best[3]={cfg.dead,cfg.dead,cfg.dead};
    for(int i=0;i<h.n;i++){
        if(i&&h.initial[i]+outerCut<h.initial[0])continue;
        Move m=h.m[i];float val[3]={};
        for(auto mask=m.mask;mask;mask&=mask-1){
            int lane=__builtin_ctz(mask);
            for(int v=0;v<3;v++)val[v]+=bottom(put(m.b,m.dir,lane,v+1));
        }
        float inv=1.f/__builtin_popcount(m.mask);
        for(int v=0;v<3;v++)best[v]=max(best[v],val[v]*inv);
    }
    if(deck.sum<2)return (best[0]+best[1]+best[2])/3;
    return (deck.left[0]*best[0]+deck.left[1]*best[1]+deck.left[2]*best[2]-best[used])/(deck.sum-1);
}
float extend(Board b,const Deck &deck){
    Candidates h;h.build(b);
    if(!h.n)return cfg.dead;
    if(h.initial[0]>90000)return 1800;
    float best[3]={cfg.dead,cfg.dead,cfg.dead};
    for(int i=0;i<h.n;i++){
        if(i&&h.initial[i]+cfg.cut2<h.initial[0])continue;
        Move m=h.m[i];float val[3]={};
        for(auto mask=m.mask;mask;mask&=mask-1){
            int lane=__builtin_ctz(mask);
            for(int v=0;v<3;v++)if(deck.left[v])val[v]+=fourth(put(m.b,m.dir,lane,v+1),deck,v);
        }
        float inv=1.f/__builtin_popcount(m.mask);
        for(int v=0;v<3;v++)best[v]=max(best[v],val[v]*inv);
    }
    return (deck.left[0]*best[0]+deck.left[1]*best[1]+deck.left[2]*best[2])/deck.sum;
}
int competitive(const State& s){
    Candidates c;c.build(s.board);
    if(!c.n)return -1;
    if(c.n==1||c.initial[0]>90000)return c.m[0].dir;
    int top=highest(s.board.x);
    int depth=top>=13?cfg.late:top>=cfg.split?cfg.mid:cfg.early;
    int best=0;float quick[4];
    for(int i=0;i<c.n;i++){
        quick[i]=c.initial[i]+cfg.cut>=c.initial[0]?last(c.m[i],s.preview):-1e7;
        if(quick[i]>quick[best])best=i;
    }
    if(depth<=2)return c.m[best].dir;
    float bestValue=-1e8,values[4];int lead=best;
    for(int i=0;i<c.n;i++){
        values[i]=quick[i]+cfg.cut2>=quick[best]?deep(c.m[i],s):-1e7;
        if(values[i]>bestValue){lead=i;bestValue=values[i];}
    }
    if(depth<4)return c.m[lead].dir;
    int count=0;for(int i=0;i<c.n;i++)count+=values[i]+firstGap>=bestValue;
    if(count<=1)return c.m[lead].dir;
    const Deck deck(s);float maxF=-1e8;
    for(int i=0;i<c.n;i++){
        if(values[i]+firstGap<bestValue)continue;
        const Move& m=c.m[i];float val=0;
        for(unsigned mask=m.mask;mask;mask&=mask-1){
            int lane=__builtin_ctz(mask);
            for(int j=0;j<s.preview.n;j++)val+=extend(put(m.b,m.dir,lane,s.preview.lo+j),deck);
        }
        val/=__builtin_popcount(m.mask)*s.preview.n;
        if(val>maxF){lead=i;maxF=val;}
    }
    return c.m[lead].dir;
}
