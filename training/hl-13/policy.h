#pragma once
#include "board.h"
struct Config{
    int early=2,mid=3,late=3,split=11;
    float cut=155,cut2=105,dead=-2200;
} cfg;
#include "patterns.h"
INLINE float parts(B x){
    return (base[line(x,0)].outer+base[line(x,3)].outer)+(base[line(x,1)].inner+base[line(x,2)].inner);
}
#ifdef STAGED
#include "banks.h"
#elif defined(QUICK)
#include "quick.h"
INLINE float eval(Board b){return parts(b.x)+parts(b.y)+quicker(b.x,b.y);}
#else
INLINE float eval(Board b){return parts(b.x)+parts(b.y)+boxes(b.x,b.y);}
#endif
#ifdef COUNT
long leaves=0;
#endif
#ifdef CURVE
float bend=0,pivotScore=-650.f,spanScore=450.f;
#endif
INLINE float rawBottom(Board b){
#ifdef COUNT
    leaves++;
#endif
    float v=cfg.dead;
#ifdef PAIR
#ifdef BATCH
    Twin rl=both(b.x),ud=both(b.y);
    if(rl.lo!=b.x)v=max(v,eval(Board(rl.lo)));
    if(rl.hi!=b.x)v=max(v,eval(Board(rl.hi)));
    if(ud.lo!=b.y)v=max(v,eval(Board(ud.lo)));
    if(ud.hi!=b.y)v=max(v,eval(Board(ud.hi)));
#else
    for(B x:{b.x,b.y}){
        auto a=both(x);
        if(x!=a.lo)v=max(v,eval(Board(a.lo)));
        if(x!=a.hi)v=max(v,eval(Board(a.hi)));
    }
#endif
#else
    for(int d=0;d<4;d++){
        B x=d<2?b.x:b.y;B z=lanes(x,d&1);
        if(x!=z)v=max(v,eval(Board(z)));
    }
#endif
#ifdef CURVE
    if(v>cfg.dead){
        float d=clamp((v-pivotScore)/spanScore,-1.f,1.f);
        v+=bend*d*d;
    }
#endif
    return v;
}
#ifdef MEMO
struct Cached {B key;float value;};
alignas(128) Cached memoTable[1<<MEMO];
INLINE float bottom(Board b){
    B y=b.x^(b.x>>23);
    auto &hit=memoTable[(y*0x9e3779b97f4a7c15ULL)>>(64-MEMO)];
    if(hit.key==b.x)return hit.value;
    float value=rawBottom(b);
    hit={b.x,value};
    return value;
}
#else
INLINE float bottom(Board b){return rawBottom(b);}
#endif
INLINE float last(const Move &m,Card c){
    float sum=0;
    for(unsigned mask=m.mask;mask;mask&=mask-1){
        int j=__builtin_ctz(mask);
        for(int v=c.lo;v<c.lo+c.n;v++)
            sum+=bottom(put(m.b,m.dir,j,v));
    }
    return sum/(__builtin_popcount(m.mask)*c.n);
}
// Preserve the old subgoal until it has actually been achieved.
bool finalLeg=false;
struct Candidates{
    Move m[4];
    float initial[4];
    int n=0;
    INLINE void build(Board b){
#ifdef PAIRLIST
        Twin l=both(b.x),r=both(b.y);
        B z[4]={l.lo,l.hi,r.lo,r.hi};
#endif
        for(int i=0;i<4;i++){
#ifdef PAIRLIST
            B orig=i<2?b.x:b.y;
            if(orig==z[i])continue;
            Board out=i<2?Board(z[i]):Board(tr(z[i]),z[i]);
            Move p={out,i,changes(z[i]^orig)};
#else
            Move p=swipe(b,i);
#endif
            if(!p.mask)continue;
            B x=p.b.x;
            bool win=((finalLeg?x:~B(0))&(x>>1)&(x>>2)&(x>>3)&0x1111111111111111ull)!=0;
            float f=win?100000:eval(p.b);
            if(n&&f>initial[0]){m[n]=m[0];initial[n]=initial[0];m[0]=p;initial[0]=f;}
            else {m[n]=p;initial[n]=f;}
            n++;
        }
    }
};
INLINE float afterEntry(Board b,const State &s){
    Candidates next;next.build(b);
    if(!next.n)return cfg.dead;
    if(next.initial[0]>90000)return 1800;
    int n=next.n;
    float val[3]={cfg.dead,cfg.dead,cfg.dead};
    for(int i=0;i<n;i++){
        if(next.initial[i]+cfg.cut2<next.initial[0])continue;
        const Move& m=next.m[i];
        float score[3]={};
        for(unsigned mask=m.mask;mask;mask&=mask-1){
            int j=__builtin_ctz(mask);
            for(int v=1;v<=3;v++)score[v-1]+=bottom(put(m.b,m.dir,j,v));
        }
        float inv=1.f/__builtin_popcount(m.mask);
        for(int v=0;v<3;v++)val[v]=max(val[v],score[v]*inv);
    }
    int size=s.bag[0]+s.bag[1]+s.bag[2];
    float mean=size?(val[0]*s.bag[0]+val[1]*s.bag[1]+val[2]*s.bag[2])/size:(val[0]+val[1]+val[2])/3;
    return mean;
}
INLINE float deep(const Move& m,const State &s){
    float sum=0;
    Card c=s.preview;
    for(unsigned mask=m.mask;mask;mask&=mask-1){
        int j=__builtin_ctz(mask);
        for(int v=c.lo;v<c.lo+c.n;v++)
            sum+=afterEntry(put(m.b,m.dir,j,v),s);
    }
    return sum/(__builtin_popcount(m.mask)*c.n);
}
int play(const State &s){
    Candidates a;a.build(s.board);
    if(!a.n)return -1;
    if(a.n==1||a.initial[0]>90000)return a.m[0].dir;
    int top=highest(s.board.x);
    int depth=top>=13?cfg.late:top>=cfg.split?cfg.mid:cfg.early;
    if(depth<=1)return a.m[0].dir;
    int best=0;float high=-1e8;
    for(int i=0;i<a.n;i++){
        if(a.initial[i]+cfg.cut<a.initial[0])continue;
        float f=depth==2?last(a.m[i],s.preview):deep(a.m[i],s);
        if(f>high){high=f;best=i;}
    }
    return a.m[best].dir;
}
