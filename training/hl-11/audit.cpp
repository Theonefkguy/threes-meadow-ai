// Standalone replayer: no shared policy/board code. Explicit ranks and coordinates.
#include <array>
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <set>
#include <string>
#include <cassert>
using namespace std;
using Grid=array<int,16>;
struct RNG{
    uint32_t s;
    int next(int n){
        s=uint32_t(uint64_t(s)*1664525+1013904223);
        return int((uint64_t(s)*uint64_t(n))>>32);
    }
    template<typename T>void shuffle(T& b){
        for(int j=(int)b.size()-1;j>0;j--)swap(b[j],b[next(j+1)]);
    }
};
int main(){
    uint32_t seed;int top,prefix;uint64_t b;string history;
    long turns=0;set<uint32_t> seeds;
    int wins=0,small=0,mid=0,half=0;long late=0,points=0;
    while(cin>>seed>>top>>b>>prefix>>history){
        assert(seeds.insert(seed).second);
        RNG r{seed};
        array<int,12> bag{};int n=0;
        auto deal=[&](){
            if(n==0){bag={1,1,1,1,2,2,2,2,3,3,3,3};r.shuffle(bag);n=12;}
            return bag[--n];
        };
        Grid g{};
        for(int i=0;i<9;i++)g[i]=deal();
        r.shuffle(g);
        int lo=deal(),num=1,where=-1;
        auto project=[&](int dir,Grid &post,array<int,4>&entries){
            post=g;
            int z=0;
            for(int i=0;i<4;i++){
                int j=dir==0?i*4:dir==1?4*i+3:dir==2?i:i+12;
                int stride=dir==0?1:dir==1?-1:dir==2?4:-4;
                bool altered=false;
                for(int a=1;a<=3;a++){
                    int k=j+a*stride;int x=post[k],&dest=post[k-stride];
                    if(!x)continue;
                    if(dest==0)dest=x;
                    else if((x==1&&dest==2)||(x==2&&dest==1))dest=3;
                    else if(x==dest&&x>=3)dest++;
                    else continue;
                    post[k]=0;altered=true;
                }
                if(altered)entries[z++]=j+3*stride;
            }
            return z;
        };
        int t=0,mx=3,atHalf=-1;
        Grid after;array<int,4> edge;
        for(char c:history){
            assert(mx<15);
            int d=string("LRUD").find(c);assert(d>=0&&d<4);
            int total=project(d,after,edge);assert(total>0);
            if(*max_element(after.begin(),after.end())==15){
                g=after;mx=15;t++;assert(t==int(history.size()));break;
            }
            int at=edge[r.next(total)];assert(after[at]==0);
            after[at]=lo+(num==1?0:r.next(num));
            g=after;
            mx=*max_element(g.begin(),g.end());
            t++;
            if(mx==14&&atHalf<0)atHalf=t;
            if(t==(int)history.size())break;
            int q=(t-1)%21;
            if(q==0)where=r.next(21);
            if(q==where&&mx>=7){lo=4+r.next(max(1,mx-8));num=min(3,mx-6);}
            else{lo=deal();num=1;}
        }
        if(mx<15)for(int d=0;d<4;d++)assert(project(d,after,edge)==0);
        assert(mx==top&&t>0&&t<50000);
        for(int i=0;i<16;i++)assert(g[i]==int((b>>(i*4))&15));
        assert(atHalf==prefix);
        if(prefix>=0)late+=t-prefix;
        for(int k:g)if(k>=3){int value=3;for(int j=3;j<k;j++)value*=3;points+=value;}
        turns+=t;half+=(mx>=14);wins+=(mx>=15);small+=(mx>=12);mid+=(mx>=13);
    }
    assert(cin.eof());
    cout<<seeds.size()<<" "<<turns<<" "<<small<<" "<<mid<<" "<<half<<" "<<wins<<" "<<late<<" "<<points<<endl;
}
