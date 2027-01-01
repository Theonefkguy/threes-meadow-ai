#pragma once
// The board, both move masks, direction relation, and initial score are
// available before any hidden preview or insertion has been resolved.
constexpr int BranchCount=4*4*4*4*2;
INLINE int stem(const Candidates &c,int empty){
    int zone=int(c.initial[0]<-100)+int(c.initial[0]<-370)+int(c.initial[0]<-700);
    return ((min(empty,3)*4+zone)*4+__builtin_popcount(c.m[0].mask)-1)*8;
}
INLINE int branch(int base,const Candidates& c,int i){
    return base+2*(__builtin_popcount(c.m[i].mask)-1)+((c.m[i].dir^c.m[0].dir)==1);
}
#ifdef PROBE
struct Cell{double n=0,miss=0,visits=0,changes=0;};
Cell sampleTable[2][3][BranchCount][40];
int held=0;unsigned long long serial[8]={};
template<int d> bool probing(){
    constexpr int p=d==2?43:d==3?11:4;
    return ++serial[d]%p==1;
}
void registerMoves(int d,int empty,const Candidates& c,const Bag& deck,float v[4][3],long *cost){
    int base=stem(c,empty);
    for(int i=1;i<c.n;i++){
        int b=int((c.initial[0]-c.initial[i])/5);
        if(b<0||b>=40)continue;
        auto& a=sampleTable[held][min(4,d)-2][branch(base,c,i)][b];
        a.n++;a.visits+=cost[i]+1;
        for(int j=0;j<3;j++)if(deck.n[j]){
            float best=cfg.dead;
            for(int k=0;k<c.n;k++)if(k!=i)best=max(best,v[k][j]);
            float err=v[i][j]-best;
            if(err>0){
                double p=double(deck.n[j])/deck.sum;
                a.miss+=p*min(220.f,err);a.changes+=p;
            }
        }
    }
}
#endif
#ifdef ROUTE
alignas(128) float margins[3][BranchCount];
void configure(int a,int b,int c,float mix){
    ifstream in("branch.dat",ios::binary);
    int index[3]={a,b,c};
    for(int d=0;d<3;d++){
        if(index[d]<0||index[d]>14)abort();
        in.seekg((index[d]*3+d)*sizeof margins[d]);
        in.read((char*)margins[d],sizeof margins[d]);if(!in)abort();
        float old=d==0?leafCut:d==1?replyCut:cfg.cut2;
        for(auto &x:margins[d])x=old+(x-old)*mix;
    }
}
#endif
