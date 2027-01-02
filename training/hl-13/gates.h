#pragma once
// Features observable after searching to the preceding depth. Compare the
// first two candidates under the same preview and without the random stream.
struct Features{
    int phase,space,gap,lanes,bag,risk,conflict;
    Features(const State& s,const Candidates& c,const float *v,int a,int b){
        phase=highest(s.board.x)>=13;
        space=min(freeCells(s.board.x),5);
        float z=v[a]-v[b];
        gap=int(z>=4)+int(z>=9)+int(z>=15)+int(z>=24)+int(z>=38)+int(z>=65);
        lanes=__builtin_popcount(c.m[a].mask)+__builtin_popcount(c.m[b].mask)-2;
        int size=s.bag[0]+s.bag[1]+s.bag[2];
        int m=(s.bag[0]>0)+(s.bag[1]>0)+(s.bag[2]>0);
        bag=m==1?0:m==2?1:(size&&size<=5)?2:3;
        risk=int(v[a]<-100)+int(v[a]<-350)+int(v[a]<-600)+int(v[a]<-850);
        conflict=c.initial[a]<c.initial[b];
    }
    static constexpr int count=2*6*7*7*4*5*2;
    int key()const{return (((((phase*6+space)*7+gap)*7+lanes)*4+bag)*5+risk)*2+conflict;}
};
inline int second(const Candidates &c,const float *v,int a){
    int b=a==0?1:0;
    for(int j=0;j<c.n;j++)if(j!=a&&v[j]>v[b])b=j;
    return b;
}
