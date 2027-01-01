#pragma once
// Compute the first future preview if the current cycle's bonus falls next.
// A range is visible before the direction is chosen. The true rank is drawn
// afterwards, so the max is outside the sum over its possible ranks.
int bonusMin=22;
template<int depth>
float bonusReply(Board b,const Bag& bag){
    Candidates c;c.build(b);
    if(!c.n)return cfg.dead;
    if(c.initial[0]>90000)return 1900;
    int width=highest(b.x)-6;
    if(width<3||width>8)abort();
    int windows=width-2;
    float best[6]={cfg.dead,cfg.dead,cfg.dead,cfg.dead,cfg.dead,cfg.dead};
    for(int j=0;j<c.n;j++){
        if(c.initial[j]+replyCut<c.initial[0])continue;
        const auto &m=c.m[j];
        float sum[8]={};
        for(unsigned mask=m.mask;mask;mask&=mask-1){
            int lane=__builtin_ctz(mask);
            for(int v=0;v<width;v++){
                Board next=put(m.b,m.dir,lane,4+v);
                if constexpr(depth==3)sum[v]+=bottom(next);
                else sum[v]+=forecast<depth-2>(next,bag);
            }
        }
        float inv=1.f/(3*__builtin_popcount(m.mask));
        for(int k=0;k<windows;k++)best[k]=max(best[k],(sum[k]+sum[k+1]+sum[k+2])*inv);
    }
    float total=0;
    for(int k=0;k<windows;k++)total+=best[k];
    return total/windows;
}
template<int d> float special(const Move& m,const State& s){
    float sum=0;Bag bag(s);
    for(unsigned mask=m.mask;mask;mask&=mask-1)
        sum+=bonusReply<d>(put(m.b,m.dir,__builtin_ctz(mask),s.preview.lo),bag);
    return sum/__builtin_popcount(m.mask);
}
