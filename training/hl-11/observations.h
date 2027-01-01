#pragma once
#include "shapes-index.h"
using V = float __attribute__((ext_vector_type(4)));
struct Sample{ B x; float rating; unsigned mass; };
struct Obs {B b; int group; int trial; V target;};
struct Avg {double n=0,sum=0,ss=0;};
struct Bucket {V sum{}; float n=0;};
constexpr int nm=256,ng=nm*32;
vector<Obs> obs;
void readGames(string fname,int stride,int cutoff){
    ifstream in(fname,ios::binary|ios::ate);
    if(!in)abort();
    size_t n=in.tellg()/sizeof(Sample);
    vector<Sample> rows(n);in.seekg(0);in.read((char*)rows.data(),n*sizeof(Sample));if(!in)abort();
    Avg dist[nm]={};
    for(auto x:rows)if(x.x){auto& a=dist[min(nm-1,int(x.mass/32))];a.n++;a.sum+=x.rating;a.ss+=x.rating*x.rating;}
    V y{},rho={1.f/6,1.f/32,1.f/115,1.f/40};
    int g=0,turn=0;
    Bucket mu[ng]={};
    size_t offset=obs.size();
    for(int i=int(n)-1;i>=0;i--){
        auto x=rows[i];if(!x.x){g++;turn=0;y=x.rating?V{2,2,2,0}:V{-5,-5,-5,-1};continue;}
        int bin=min(nm-1,int(x.mass/32));auto a=dist[bin];
        double mean=a.sum/a.n,sig=sqrt(max(8100.,a.ss/a.n-mean*mean));
        float q=clamp(float((x.rating-mean)/sig),-4.f,3.f);
        int band=clamp(int(16+5*q),0,31),group=32*bin+band;
        if((turn++ + g)%stride==0&&int(x.mass)>=cutoff){
            V v=y; v[0]=clamp(float(y[0]-q),-3.f,3.f);
            obs.push_back({x.x,group,g,v});
            if(g%5!=0){auto& r=mu[group];r.sum+=v;r.n++;}
        }
        V scores={q,q,q,0};y+=rho*(scores-y);
    }
    for(size_t i=offset;i<obs.size();i++){
        auto& x=obs[i];auto a=mu[x.group];
        V z=a.sum/max(a.n,1.f);
        z[0]=0;
        x.target-=z;
    }
    printf("input %s observations %zu games %d\n",fname.c_str(),obs.size()-offset,g);
}
struct Fit {V sum{};float n=0;};
inline void add(Fit& m,V v){m.sum+=v;m.n+=1;}
V smooth(Fit t,float lambda){return t.sum/(t.n+lambda);}
void outvec(ostream &f,V a){for(int l=0;l<4;l++)f<<" "<<a[l];}
