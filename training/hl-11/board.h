#pragma once
#include <cstring>
#include <cstdint>
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <vector>
#include <string>
#include <fstream>
#include <iostream>
using namespace std;
using B=uint64_t;
using U=uint32_t;
using H=uint16_t;
#define INLINE inline __attribute__((always_inline))
INLINE int cell(B x,int i){return (x>>(4*i))&15;}
INLINE H line(B x,int i){return H(x>>(16*i));}
INLINE B tr(B x){
    B s=((x>>12)^x)&0x0000f0f00000f0f0ULL;
    x^=s^(s<<12);
    s=((x>>24)^x)&0x00000000ff00ff00ULL;
    return x^s^(s<<24);
}
INLINE int merge(int a,int b){
    if(a&&b&&a+b==3)return 3;
    return a==b&&a>=3?a+1:0;
}
H moved[65536][2];
#ifdef PAIR
B paired[65536];
#endif
int high[65536];
int pts[16];
INLINE int highest(B x){return max(max(high[line(x,0)],high[line(x,1)]),max(high[line(x,2)],high[line(x,3)]));}
void boardInit(){
    pts[3]=3;for(int i=4;i<16;i++)pts[i]=pts[i-1]*3;
    for(int k=0;k<65536;k++){
        for(int j=0;j<4;j++)high[k]=max(high[k],cell(k,j));
        for(int dir=0;dir<2;dir++){
            int q=k;
            for(int j=1;j<=3;j++){
                int i=dir?3-j:j,z=i+(dir?1:-1),a=cell(q,i),b=cell(q,z);
                if(!a)continue;
                int m=b?merge(a,b):a;
                if(m)q+=((m-b)<<(4*z))-(a<<(4*i));
            }
            moved[k][dir]=q;
#ifdef PAIR
            paired[k]|=B(H(q))<<(32*dir);
#endif
        }
    }
}
struct Board{
    B x,y;
    Board()=default;
    explicit Board(B a):x(a),y(tr(a)){}
    Board(B a,B b):x(a),y(b){}
};
struct Move{Board b;int dir;unsigned mask;};
INLINE B lanes(B x,int d){
    return B(moved[line(x,0)][d])|(B(moved[line(x,1)][d])<<16)|(B(moved[line(x,2)][d])<<32)|(B(moved[line(x,3)][d])<<48);
}
#ifdef PAIR
struct Twin{B lo,hi;};
INLINE Twin both(B x){
    B a=paired[line(x,0)]|(paired[line(x,1)]<<16);
    B b=paired[line(x,2)]|(paired[line(x,3)]<<16);
    return {(a&0xffffffffULL)|(b<<32),(a>>32)|(b&0xffffffff00000000ULL)};
}
#endif
INLINE unsigned changes(B ab){
#ifdef PACKMASK
    B z=ab|(ab>>8);z|=z>>4;z|=z>>2;z|=z>>1;
    return ((z&0x0001000100010001ULL)*0x0001000200040008ULL>>48)&15;
#else
    return int(bool(line(ab,0)))+2*int(bool(line(ab,1)))+4*int(bool(line(ab,2)))+8*int(bool(line(ab,3)));
#endif
}
INLINE Move swipe(Board b,int d){
    B x=(d<2?b.x:b.y);
    B z=lanes(x,d&1);
    return {d<2?Board(z,tr(z)):Board(tr(z),z),d,changes(x^z)};
}
INLINE int slot(int d,int j){
    int pos=(d&1)?0:3;
    return d<2?4*j+pos:4*pos+j;
}
INLINE Board put(Board b,int d,int lane,int rank){
    int edge=(d&1)?0:3;
    B v=B(rank)<<(4*(4*lane+edge)),w=B(rank)<<(4*(4*edge+lane));
    return {b.x|(d<2?v:w),b.y|(d<2?w:v)};
}
struct Card{int lo,n;};
struct State{
    Board board; Card preview;
    int bag[3],pos,seen,excluded;
};
struct Random{
    U v;
    int choose(int n){ v=1664525u*v+1013904223u;return (B(v)*n)>>32; }
    void shuffle(int *a,int n){for(int i=n-1;i>0;i--)swap(a[i],a[choose(i+1)]);}
};
class Table {
    Random rng;
    int deck[12],n=0,bonus=0;
    State t{};
    int deal(){
        if(!n){
            for(int i=0;i<12;i++)deck[i]=1+i/4;
            rng.shuffle(deck,12);n=12;
            t.bag[0]=t.bag[1]=t.bag[2]=4;
        }
        int k=deck[--n];--t.bag[k-1];return k;
    }
public:
    explicit Table(U seed):rng{seed}{
        int a[16]={};
        for(int i=0;i<9;i++)a[i]=deal();
        rng.shuffle(a,16);
        B x=0;for(int i=0;i<16;i++)x|=B(a[i])<<(4*i);
        t.board=Board(x);t.preview={deal(),1};
    }
    const State& view()const{return t;}
    bool step(int d){
        Move m=swipe(t.board,d);
        if(!m.mask)abort();
        if(highest(m.b.x)>=15){t.board=m.b;return true;}
        int pick=rng.choose(__builtin_popcount(m.mask));
        while(pick--)m.mask&=m.mask-1;
        int v=t.preview.lo+(t.preview.n>1?rng.choose(t.preview.n):0);
        t.board=put(m.b,d,__builtin_ctz(m.mask),v);
        int mx=highest(t.board.x);

        if(!t.pos)bonus=rng.choose(21);
        int width=mx-6;
        if(width>0&&bonus==t.pos){
            t.preview={4+rng.choose(max(1,width-2)),min(3,width)};t.seen=1;
        }else{
            t.preview={deal(),1};t.excluded+=(width>0);
        }
        if(++t.pos==21)t.pos=t.excluded=t.seen=0;
        return false;
    }
};
