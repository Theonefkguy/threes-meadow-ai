#pragma once
#include "search.h"
float smallGap=64,middleGap=76,lateGap=95,leafCut=70,replyCut=120,tilt=0;
int light=0;
float extraCut=20;
#ifdef REOPEN
float revisit=0,allowance=0,stretch=0;
#endif
int tight=0;
int safe=17,squeeze=0;
static inline int freeCells(B b){
    B n=b|(b>>1);n|=n>>2;
    return 16-__builtin_popcountll(n&0x1111111111111111ULL);
}
struct Bag{
    int n[3],sum;
    explicit Bag(const State& s):n{s.bag[0],s.bag[1],s.bag[2]},sum(n[0]+n[1]+n[2]){
        if(!sum){n[0]=n[1]=n[2]=4;sum=12;}
    }
    INLINE Bag draw(int i)const{
        Bag next=*this;
        if(--next.sum==0){next.sum=12;for(int &x:next.n)x=4;}
        else next.n[i]--;
        return next;
    }
};
#include "branch.h"
#ifdef OUTER
// Exact memoization at depth two. The value for each possible normal
// preview is independent of its probability for a fixed set of possible ranks.
// The weakest supported reply affects pruning, so support must match exactly.
struct Responses {B key;float value[3];unsigned support;};
alignas(128) Responses replies[1<<OUTER];
#endif
// Remaining swipes including the one about to be made. The unknown preview
// is integrated *after* choosing its best direction, as it will be visible.
template<int depth> float forecast(Board b,const Bag &deck);
template<int depth> float uncached(Board b,const Bag &deck){
#ifdef OUTER
    unsigned support=0;
    Responses *cached=nullptr;
    if constexpr(depth==2){
        B y=b.x^(b.x>>23);
        cached=&replies[(y*0x9e3779b97f4a7c15ULL)>>(64-OUTER)];
        support=unsigned(deck.n[0]>0)+2*unsigned(deck.n[1]>0)+4*unsigned(deck.n[2]>0);
#ifdef REOPEN
        if(cached->key==b.x&&support==cached->support){
#else
        if(cached->key==b.x&&!(support&~cached->support)){
#endif
            auto v=cached->value;
            return (deck.n[0]*v[0]+deck.n[1]*v[1]+deck.n[2]*v[2])/deck.sum;
        }
    }
#endif
    Candidates h;h.build(b);
    if(!h.n)return cfg.dead;
    if(h.initial[0]>90000)return 1900;
    float best[3]={cfg.dead,cfg.dead,cfg.dead};
    float cut=depth==2?leafCut:depth==3?replyCut:cfg.cut2;
#ifdef PROBE
    const bool probe=h.n>1&&probing<depth>();
    long visits[4]={};float values[4][3];
    if(probe)for(auto &row:values)for(auto &x:row)x=cfg.dead;
#endif
#ifdef ROUTE
    const float* route=margins[min(depth,4)-2]+stem(h,freeCells(b.x));
#endif
#ifdef REOPEN
    float reference=h.initial[0];
#endif
    for(int i=0;i<h.n;i++){
#ifdef REOPEN
        bool skip=i && h.initial[i]+route[branch(0,h,i)]<reference;
#elif defined(ROUTE)
        bool skip=i && h.initial[i]+route[branch(0,h,i)]<h.initial[0];
#else
        bool skip=h.initial[i]+cut<h.initial[0];
#endif
#ifdef PROBE
        long before=leaves;
        if(skip&&(!probe||h.initial[i]+200<h.initial[0]))continue;
#else
        if(skip)continue;
#endif
        Move m=h.m[i];float val[3]={};
        for(unsigned mask=m.mask;mask;mask&=mask-1){
            int lane=__builtin_ctz(mask);
#ifdef FULLLEAF
            if constexpr(depth==2){
                val[0]+=bottom(put(m.b,m.dir,lane,1));
                val[1]+=bottom(put(m.b,m.dir,lane,2));
                val[2]+=bottom(put(m.b,m.dir,lane,3));
                continue;
            }
#endif
            for(int v=0;v<3;v++){
                if(!deck.n[v])continue;
                const Board z=put(m.b,m.dir,lane,v+1);
                if constexpr(depth==2)val[v]+=bottom(z);
                else val[v]+=forecast<depth-1>(z,deck.draw(v));
            }
        }
        float inv=1.f/__builtin_popcount(m.mask);
#ifdef PROBE
        if(probe){visits[i]=leaves-before;for(int v=0;v<3;v++)values[i][v]=val[v]*inv;}
        if(skip)continue;
#endif
        for(int v=0;v<3;v++)best[v]=max(best[v],val[v]*inv);
#ifdef REOPEN
        // The leading move may have a poor reply to just one possible card.
        if(i==0&&h.n>1){
            float weak=min(deck.n[0]?best[0]:1e7f,min(deck.n[1]?best[1]:1e7f,deck.n[2]?best[2]:1e7f));
            float correction=weak+allowance*(depth==2?1.f:1.4f)-h.initial[0];
            reference+=clamp(correction*revisit,-stretch,20.f);
        }
#endif
    }
#ifdef PROBE
    if(probe)registerMoves(depth,freeCells(b.x),h,deck,values,visits);
#endif
#ifdef OUTER
    if constexpr(depth==2)*cached={b.x,{best[0],best[1],best[2]},support};
#endif
    return (deck.n[0]*best[0]+deck.n[1]*best[1]+deck.n[2]*best[2])/deck.sum;
}
#ifdef TRIPLE
struct DeepKey{B board;int bag;float value;};
alignas(128) DeepKey thirds[1<<TRIPLE];
#ifdef QUAD
alignas(128) DeepKey fourths[1<<QUAD],fifths[1<<(QUAD-1)];
#endif
#endif
template<int depth> INLINE float forecast(Board b,const Bag& deck){
#ifdef TRIPLE
#ifdef QUAD
    if constexpr(depth==4||depth==5){
        int bag=deck.n[0]+8*deck.n[1]+64*deck.n[2];
        B mix=(b.x^(b.x>>23))^B(bag)*0x85ebca6bU;
        constexpr int bits=depth==4?QUAD:QUAD-1;
        auto &e=(depth==4?fourths:fifths)[(mix*0x9e3779b97f4a7c15ULL)>>(64-bits)];
        if(e.board==b.x&&e.bag==bag)return e.value;
        float v=uncached<depth>(b,deck);
        e={b.x,bag,v};return v;
    }
#endif
    if constexpr(depth==3){
        int bag=deck.n[0]+8*deck.n[1]+64*deck.n[2];
        B mix=(b.x^(b.x>>23))^B(bag)*0x85ebca6bU;
        auto& e=thirds[(mix*0x9e3779b97f4a7c15ULL)>>(64-TRIPLE)];
        if(e.board==b.x && e.bag==bag)return e.value;
        float v=uncached<3>(b,deck);
        e={b.x,bag,v};
        return v;
    }
#endif
    return uncached<depth>(b,deck);
}
template<int n> float propagate(const Move &m,const State& s){
    Bag deck(s);float val=0;
    for(unsigned mask=m.mask;mask;mask&=mask-1){
        int lane=__builtin_ctz(mask);
        for(int j=0;j<s.preview.n;j++)val+=forecast<n-1>(put(m.b,m.dir,lane,s.preview.lo+j),deck);
    }
    return val/(__builtin_popcount(m.mask)*s.preview.n);
}
#ifdef LEARNED
#include "gates.h"
#include "bonus.h"
#include "bonus-plan.h"
float efficiency[2][Features::count];
float rate5=0,rate6=0,midScale=0;
float earlier=0;int earlyTight=-1,lateTight=2;
int breadth=22,limit6=10;
#ifdef PHASE
int lateStart=0,lateFocus=0;
float fastScale=1,peakScale=1;
int coarse=4;
float spreadCost=0,thirdCap=0,earlyFee=0;
int boardMass(B x){
    int sum=0;
    for(int j=0;j<16;j++){
        int a=cell(x,j);sum+=a<3?a:3<<(a-3);
    }
    return sum;
}
#endif
void loadPolicy(){
    ifstream f("policy.dat",ios::binary);f.read((char*)efficiency,sizeof efficiency);
    if(!f||f.peek()!=EOF)abort();
}
#endif
struct Endgame{
    int start,finish,light,room;
    float early,mid,final,dead;
    int cutoff;
    void set(char **v){
        start=atoi(v[0]);finish=atoi(v[1]);light=atoi(v[2]);room=atoi(v[3]);
        early=atof(v[4]);mid=atof(v[5]);final=atof(v[6]);dead=atof(v[7]);cutoff=atoi(v[8]);
    }
};
Endgame plan={7600,9800,2,3,2.5f,1.25f,.95f,-1900,150};
struct Climb{
    int bankAt=20000,at=20000,room=3;
    float multiplier=1,wide=34,compare=15,gap=140;
    int bonus=18;
    bool specialDeep=false,previewDeep=false,place=false;
    void set(char **v){
        bankAt=atoi(v[0]);at=atoi(v[1]);room=atoi(v[2]);multiplier=atof(v[3]);
        wide=atof(v[4]);compare=atof(v[5]);gap=atof(v[6]);int flags=atoi(v[7]);
        bonus=flags%100;specialDeep=flags/100&1;previewDeep=flags/100&2;place=flags/100&4;
    }
} climb;
struct EdgePlan{
    int start=20000,bonus=16,flags=0;
    float cost=.31f,width=40,margin=19,bias=1,bonusMix=1,dead=-1780;
    void set(char**v){
        start=atoi(v[0]);cost=atof(v[1]);width=atof(v[2]);margin=atof(v[3]);
        bonus=atoi(v[4]);flags=atoi(v[5]);bias=atof(v[6]);bonusMix=atof(v[7]);dead=atof(v[8]);
    }
} edgePlan;
struct DecideMore{
    int from=30000,empty=1;
    float gap=0,top=0,special=0;
    void set(char**v){
        from=atoi(v[0]);empty=atoi(v[1]);gap=atof(v[2]);top=atof(v[3]);special=atof(v[4]);
    }
} more;
struct Spend{
    float begin=10000,end=10000,low=1,limit=10000;int from=20000;
    void set(char** v){
        begin=atof(v[0]);end=atof(v[1]);low=atof(v[2]);limit=atof(v[3]);from=atoi(v[4]);
    }
} spend;
struct PreviewPlan{
    int at=20000,second=22,deep=22,known=22,begin=20000,prior=18;
    void set(char **v){
        at=atoi(v[0]);second=atoi(v[1]);deep=atoi(v[2]);known=atoi(v[3]);begin=atoi(v[4]);prior=atoi(v[5]);
    }
} previewPlan;
struct Extra{
    int midStart=20000,empty=0,eight=20000,limit=0;
    float gap=0,tie=0;
    void set(char**v){
        midStart=atoi(v[0]);empty=atoi(v[1]);gap=atof(v[2]);eight=atoi(v[3]);limit=atoi(v[4]);tie=atof(v[5]);
    }
} extra;
// Root continuation following one ordinary preview, where the following
// preview may be a bonus. No changes to the ordinary-draw transposition keys.
float nextTwo(Board b,const Bag& bag,float p){
    Candidates c;c.build(b);
    if(!c.n)return cfg.dead;
    if(c.initial[0]>90000)return 1900;
    float best[3]={cfg.dead,cfg.dead,cfg.dead};
    for(int j=0;j<c.n;j++){
        if(c.initial[j]+replyCut<c.initial[0])continue;
        auto& m=c.m[j];
        float sum[3]={};
        for(unsigned mask=m.mask;mask;mask&=mask-1){
            int lane=__builtin_ctz(mask);
            for(int k=0;k<3;k++)if(bag.n[k]){
                auto deck=bag.draw(k);auto q=put(m.b,m.dir,lane,k+1);
                float ordinary=forecast<2>(q,deck),rare=bonusReply<3>(q,deck);
                sum[k]+=ordinary+p*(rare-ordinary);
            }
        }
        float scale=1.f/__builtin_popcount(m.mask);
        for(int k=0;k<3;k++)best[k]=max(best[k],sum[k]*scale);
    }
    return (bag.n[0]*best[0]+bag.n[1]*best[1]+bag.n[2]*best[2])/bag.sum;
}
float correction(const Move& m,const State& s){
    float sum=0;Bag bag(s);float p=1.f/(20-s.excluded);
    for(unsigned mask=m.mask;mask;mask&=mask-1){
        Board z=put(m.b,m.dir,__builtin_ctz(mask),s.preview.lo);
        sum+=nextTwo(z,bag,p)-forecast<3>(z,bag);
    }
    return sum/__builtin_popcount(m.mask);
}
int probeMode=0;
int focus(const State &s){
    Candidates c;c.build(s.board);
    if(!c.n)return -1;
    if(c.n==1||c.initial[0]>90000){
        // When either direction merges the first 6144, evaluate both landings
        // with the table used after that merge. No extra information is read.
        if(climb.place&&!finalLeg&&c.n>1&&c.initial[0]>90000){
            float best=-1e9f;int select=0;
            for(int j=0;j<c.n;j++)if(c.initial[j]>90000){
                float a=banks[4+(boardMass(c.m[j].b.x)>=climb.bankAt)].estimate(c.m[j].b);
                if(a>best){best=a;select=j;}
            }
            return c.m[select].dir;
        }
        return c.m[0].dir;
    }
    int h=highest(s.board.x);
    int depth=h>=13?cfg.late:h>=cfg.split?cfg.mid:cfg.early;
    float gap=h>=13?lateGap:h>=cfg.split?middleGap:smallGap;
#ifdef PHASE
    int mass=h>=12?boardMass(s.board.x):0;
    int relative=h==12?mass*2:mass;
    bool young=h>=12&&relative<lateStart;
    float frac=young?fastScale:h>=13&&relative>=lateFocus?peakScale:1.f;
    int roomy=young?coarse:safe;
    bool attack=h==14&&mass>=climb.at;
    bool close=h==14&&mass>=edgePlan.start;
    bool expanded=h==14&&mass>=previewPlan.at;
    bool middle=h==13&&mass>=previewPlan.begin;
    if(h==14){
        frac=mass<plan.start?plan.early:mass<plan.finish?plan.mid:plan.final;
        roomy=mass<plan.start?plan.light:plan.room;
        gap=plan.cutoff;
        if(attack){roomy=climb.room;frac=climb.multiplier;gap=climb.gap;}
        if(close){frac=edgePlan.cost;roomy=4;}
    }
#else
    float frac=1.f;
    int roomy=safe;
#endif
    const int period=h<13?0:h==13?1:current==&banks[10]?2:current==&banks[11]?3:current==&banks[12]?4:0;
    const auto &adjust=choices[period];
    frac*=adjust.threshold;
    const bool specialStage=current==&banks[12]&&probeMode;
    if(specialStage){
        frac*=probeMode==1?.72f:.55f;
        gap=218;roomy=5;
    }
    if(h<light)depth=2;
    if(h<=11&&more.top>0)gap=more.top;
    if(attack&&s.preview.n>1&&more.special>0){
        roomy=max(roomy,5);gap=more.special;
    }
    if(depth>=4){
        int n=freeCells(s.board.x);
        if(n>=roomy)depth=3;
        else if(squeeze&&n<=tight)gap+=squeeze;
    }
#ifdef ROUTE
    if(h==11&&earlyTight>=0&&freeCells(s.board.x)<=earlyTight)depth=4;
#endif
    int leader=0;float z[4];int count=0;
    for(int i=0;i<c.n;i++){
        if(c.initial[i]+cfg.cut<c.initial[0]){z[i]=-1e7;continue;}
        z[i]=last(c.m[i],s.preview);
        if(z[i]>z[leader])leader=i;
    }
    int root=leader;
    // Shallow evaluation averages the position after the visible next draw.
    // Reduce spending on comfortable positions; focus on the difficult ones.
    if(depth>=4){
        if(z[root]>(specialStage?90.f:h==14?spend.end:spend.begin))depth=3;
        else if(z[root]<spend.limit&&h==14&&mass>=spend.from)frac*=spend.low;
    }
    for(int i=0;i<c.n;i++)count+=z[i]+gap>=z[root];
#ifdef FUNNEL
    if(depth>=4&&count>1){
        int other=second(c,z,root);
        count=1;
        float leading=z[root];
        for(int i=0;i<c.n;i++)if(i!=root){
            int lanes=__builtin_popcount(c.m[i].mask);
            float ceiling=gap-spreadCost*(lanes-1)-(young?earlyFee:0);
            if(i!=other)ceiling=min(ceiling,thirdCap+10*(2-lanes));
            if(z[i]+max(12.f,ceiling)<leading)z[i]=-1e7;
            else count++;
        }
    }
#endif
    if(depth<=2||count<=1)return c.m[root].dir;
    float high=-1e8,v[4];
    bool shallow=depth==3;
#ifdef LEARNED
    bool specialNext=h>=12&&!s.seen&&s.preview.n==1&&s.excluded>=(middle?previewPlan.prior:close?edgePlan.bonus:h==14?climb.bonus:bonusMin);
    float chance=min(1.f,(close?edgePlan.bonusMix:1.f)/(21-s.excluded));
#endif
    // The full search prices late-cycle bonuses as before. Earlier in the
    // cycle, compute a cheap three-ply alternative only once, then reuse it
    // at all comparison depths. Never use the unseen location or actual draw.
    const bool added=!specialNext&&period&&!s.seen&&s.preview.n==1&&s.excluded>=adjust.minExcluded;
    const bool cachedBonus=added&&adjust.cheap;
    if(added){specialNext=true;chance=min(1.f,chance*adjust.scale);}
    float bonusScore[4]={};
    float corr[4]={};
    bool secondBonus=specialNext&&!shallow&&s.pos<20&&s.excluded<20&&
        (((expanded||middle)&&s.excluded>=previewPlan.second)||s.excluded>=adjust.lookTwo);
    bool deepBonus=(expanded||middle)&&specialNext&&s.excluded>=previewPlan.deep;
    for(int i=0;i<c.n;i++){
        if(z[i]+gap<z[root]){v[i]=-1e7;continue;}
        v[i]=(shallow?propagate<3>(c.m[i],s):propagate<4>(c.m[i],s))+tilt*z[i];
#ifdef LEARNED
        if(specialNext){
            if(secondBonus){corr[i]=correction(c.m[i],s);v[i]+=corr[i];}
            float f=(shallow||cachedBonus)?special<3>(c.m[i],s):special<4>(c.m[i],s);
            bonusScore[i]=f;
            v[i]+=chance*(f-v[i]);
        }
#endif
        if(v[i]>high)leader=i,high=v[i];
    }
#ifdef LEARNED
    if(specialNext&&!added&&!(expanded||middle)&&(!attack||!(close?(edgePlan.flags&1):climb.specialDeep)||s.excluded>=20))return c.m[leader].dir;
    if(rate5>0&&h>=12&&depth>=4&&(s.preview.n==1||expanded||middle||(attack&&(close?(edgePlan.flags&2):climb.previewDeep)))&&(h>=13||midScale>0)){
        int b=second(c,v,leader);
        int free=freeCells(s.board.x);
        if(v[b]+(close?edgePlan.width:attack?climb.wide:breadth)<high||free>tight)return c.m[leader].dir;
        Features x(s,c,v,leader,b);
        float threshold=rate5*(h>=13?1.f:midScale)*frac;
        if(efficiency[0][x.key()]<threshold)return c.m[leader].dir;
        int prev=leader;
        float w[4]={-1e7,-1e7,-1e7,-1e7};float best=-1e8;
        for(int i=0;i<c.n;i++)if(i==prev||i==b||v[i]+extraCut>=high){
            w[i]=propagate<5>(c.m[i],s);
            if(specialNext){
                w[i]+=corr[i];
                float rare=cachedBonus?bonusScore[i]:deepBonus?special<5>(c.m[i],s):special<4>(c.m[i],s);
                w[i]+=chance*(rare-w[i]);
            }
            if(w[i]>best)leader=i,best=w[i];
        }
        if(rate6>0&&(h>=13||earlier>0)&&free<=(h>=13?lateTight:1)){
            int other=second(c,w,leader);
            Features y(s,c,w,leader,other);
            y.phase=1;
            if(w[other]+(close?edgePlan.margin:attack?climb.compare:limit6)>=best&&efficiency[1][y.key()]>=rate6*(h>=13?1.f:earlier)*frac*(close?edgePlan.bias:1.f)){
                float a=propagate<6>(c.m[leader],s),t=propagate<6>(c.m[other],s);
                if(specialNext){
                    a+=corr[leader];t+=corr[other];
                    auto rare=[&](int i){
                        if(cachedBonus)return bonusScore[i];
                        if((expanded||middle)&&s.excluded>=previewPlan.known)return special<6>(c.m[i],s);
                        return deepBonus?special<5>(c.m[i],s):special<4>(c.m[i],s);
                    };
                    a+=chance*(rare(leader)-a);
                    t+=chance*(rare(other)-t);
                }
                bool finalSeven=h==14&&mass>=more.from&&free<=more.empty&&abs(t-a)<=(specialStage?42:more.gap);
                bool midSeven=h==13&&mass>=extra.midStart&&free<=extra.empty&&abs(t-a)<=extra.gap;
                if((finalSeven||midSeven)&&(!specialNext||cachedBonus)&&s.preview.n==1){
                    a=propagate<7>(c.m[leader],s);t=propagate<7>(c.m[other],s);
                    if(finalSeven&&((mass>=extra.eight&&free<=extra.limit&&abs(t-a)<=extra.tie)||(specialStage&&free<=1&&mass>=(probeMode==1?11520:10800)&&abs(t-a)<=(probeMode==1?12:19)))){
                        a=propagate<8>(c.m[leader],s);t=propagate<8>(c.m[other],s);
                    }
                }
                if(cachedBonus&&(finalSeven||midSeven)){
                    a+=corr[leader];t+=corr[other];
                    a+=chance*(bonusScore[leader]-a);t+=chance*(bonusScore[other]-t);
                }
                if(t>a)leader=other;
            }
        }
        return c.m[leader].dir;
    }
#endif
    if(depth>=5&&s.preview.n==1&&freeCells(s.board.x)<=tight){
        int n=0;for(int i=0;i<c.n;i++)n+=v[i]+extraCut>=high;
        if(n>1){
            float top=-1e8;
            for(int i=0;i<c.n;i++)if(v[i]+extraCut>=high){
                float a=propagate<5>(c.m[i],s);
                if(a>top)top=a,leader=i;
            }
        }
    }
    return c.m[leader].dir;
}
