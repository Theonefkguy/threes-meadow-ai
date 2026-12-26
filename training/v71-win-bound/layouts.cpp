// Search for layouts refuting a uniform short-horizon loss charge at compact count 14.
// Uses the project's row movement. Bonus previews use the current engine's windows.
#include "../ntuple.h"
#include <iostream>
#include <random>
#include <string>
using threes::Board;

struct Window { int first, width; };
enum class Draws { ordinary, any };
std::vector<Window> windows(const Board& b, int difference, Draws draws) {
    std::vector<Window> result;
    if(difference<4)result.push_back({1,1});
    if(difference>-4)result.push_back({2,1});
    result.push_back({3,1});
    if(draws==Draws::any){
        int n=threes::high(b)-6, width=std::min(n,3);
        for(int w=0;w<std::max(1,n-width+1) && width>0;++w)result.push_back({4+w,width});
    }
    return result;
}
bool safe(const Board& b,int diff,Draws first,Draws second,int depth,int bonusBudget,bool freeGate) {
    if(freeGate){
        int ones=0,twos=0,k=0;
        for(auto r:b){
            if(r==1)++ones;
            if(r==2)++twos;
            if(r>=3)k+=1<<(r-3);
        }
        k+=std::min(ones,twos);
        if(k>=4096 || __builtin_popcount(static_cast<unsigned>(k))+std::abs(diff)>=15)return true;
    }
    if(threes::high(b)>=15)return true;
    if(std::count(b.begin(),b.end(),0)>depth)return true;
    if(depth==0)return threes::legal(b);
    std::array<threes::Projection,4> moves{};
    for(int i=0;i<4;++i)moves[i]=threes::move(b,i);
    for(auto w:windows(b,diff,bonusBudget ? first : Draws::ordinary)){
        bool found=false;
        for(auto &m:moves){
            if(!m.size)continue;
            if(threes::high(m.b)>=15){found=true;break;}
            bool ok=true;
            for(int j=0;j<m.size && ok;++j)for(int tile=w.first;tile<w.first+w.width;++tile){
                auto after=m.b;
                after[m.entries[j]]=tile;
                if(!safe(after,diff+(tile==1)-(tile==2),second,second,depth-1,bonusBudget-(tile>=4),freeGate)){ok=false;break;}
            }
            if(ok){found=true;break;}
        }
        if(!found)return false;
    }
    return true;
}
Board candidate(int k,int diff,int variant,std::mt19937& rng) {
    std::vector<int> tiles;
    for(int bit=0;bit<12;++bit)if(k&(1<<bit))tiles.push_back(3+bit);
    for(int i=0;i<std::abs(diff);++i)tiles.push_back(diff>0?1:2);
    for(int i=0;i<variant;++i){
        std::vector<int> splittable;
        for(int j=0;j<(int)tiles.size();++j)if(tiles[j]>=3)splittable.push_back(j);
        const int index=splittable[rng()%splittable.size()], r=tiles[index];
        tiles[index]=r==3?1:r-1;tiles.push_back(r==3?2:r-1);
    }
    tiles.resize(16);
    std::shuffle(tiles.begin(),tiles.end(),rng);
    Board b{};std::copy(tiles.begin(),tiles.end(),b.begin());return b;
}
int main(int argc,char** argv){
    if(argc!=7){std::cerr<<"usage: layouts ordinary|any ordinary|any trials depth max-bonuses gate|real\n";return 2;}
    auto kind=[](std::string arg){if(arg=="any")return Draws::any;if(arg=="ordinary")return Draws::ordinary;throw std::invalid_argument("draw type");};
    const int budget=std::stoi(argv[5]);const bool freeGate=std::string(argv[6])=="gate";
    const auto first=kind(argv[1]), second=kind(argv[2]); const int trials=std::stoi(argv[3]), depth=std::stoi(argv[4]);
    if(trials<=0 || depth<1 || budget<0 || (std::string(argv[6])!="gate" && std::string(argv[6])!="real"))return 2;
    std::mt19937 rng(7114095);
    threes::init();
    for(int k=0;k<4096;++k)for(int diff=-4;diff<=4;++diff){
        if(__builtin_popcount(static_cast<unsigned>(k))+std::abs(diff)!=14)continue;
        Board witness{};int tried=0;bool found=false;
        for(;tried<trials;++tried){
            auto b=candidate(k,diff,tried%3,rng);
            if(safe(b,diff,first,second,depth,budget,freeGate)){found=true;witness=b;break;}
        }
        std::cout<<k<<" "<<diff<<" ";
        if(found)for(int r:witness)std::cout<<"0123456789abcdef"[r];
        else std::cout<<"-";
        std::cout<<"\n";
    }
}
