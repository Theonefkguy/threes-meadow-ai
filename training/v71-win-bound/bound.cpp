// Certificate for standard-opening Threes. Build with: c++ -std=c++17 -O3 bound.cpp -o /tmp/threes-bound
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using Weight = std::uint64_t;
constexpr Weight ONE = 1000000000;
constexpr int TARGET = 4096, START = 512, JUMP = 256;
constexpr int LEVELS = 7, PHASES = 42, BAGS = 125;
constexpr int STRIDE = PHASES * LEVELS, SLAB = BAGS * STRIDE;
constexpr int population(int k) { return __builtin_popcount(static_cast<unsigned>(k)); }

struct Options {
    std::string mode;
    bool roundUp;
    int threshold;
};

class Certificate {
    Options options;
    // A bonus raises K by at most 256. The last slab represents immediate success.
    std::vector<std::uint32_t> dp = std::vector<std::uint32_t>((JUMP + 2) * SLAB);
    static int index(int k, int a, int b, int c) {
        return (k >= TARGET ? JUMP + 1 : k % (JUMP + 1)) * SLAB + (a * 25 + b * 5 + c) * STRIDE;
    }
    Weight divide(Weight x, int y) const { return (x + (options.roundUp ? y - 1 : 0)) / y; }
    static bool containsBonus(int k, int j) { return (k & (2 << j)) != 0; }

    // A missed rank in a window contributes at least the smallest remaining
    // success probability of its three outcomes. The feasible triples are
    // an overapproximation of the actual direction patterns (contact.py).
    Weight extraMiss(int k, int n, const std::array<Weight, 8>& q) const {
        constexpr int triples[][3]={{0,1,4},{0,1,5},{0,2,5},{0,3,4},
                                    {0,3,5},{0,4,5},{1,2,5},{1,4,5}};
        std::array<Weight,6> cost{};
        Weight total=0, largest=0, second=0;
        for(int w=0;w+2<n;++w){
            if(!(containsBonus(k,w) && containsBonus(k,w+1) && containsBonus(k,w+2)))continue;
            cost[w]=ONE-std::max({q[w],q[w+1],q[w+2]});
            total+=cost[w];
            if(cost[w]>=largest){second=largest; largest=cost[w];}
            else second=std::max(second,cost[w]);
        }
        Weight saved=largest+second;
        for(const auto& windows:triples)
            saved=std::max(saved,cost[windows[0]]+cost[windows[1]]+cost[windows[2]]);
        return total-saved;
    }

    void fill(int k, int a, int b, int c) {
        const int id = index(k,a,b,c), left = a+b+c;
        const int difference = std::abs(a-b), compact = population(k) + difference;
        if (compact >= options.threshold) {
            std::fill_n(dp.begin()+id, STRIDE, ONE);
            return;
        }
        const bool edge = options.mode == "edge" && compact == 15;
        const std::array<int,3> copies{a,b,c};
        const std::array<int,3> gain{int(a>b),int(b>a),1};
        std::array<int,3> ordinaryRows{};
        for (int i=0; i<3; ++i) if (copies[i])
            ordinaryRows[i] = left == 1 ? index(k+gain[i],4,4,4) :
                index(k+gain[i],a-(i==0),b-(i==1),c-(i==2));
        std::array<int,8> bonusRows{};
        for (int j=0;j<8;++j) bonusRows[j]=index(k+(2<<j),a,b,c);
        std::array<bool,LEVELS> possible{};
        for(int h=0;h<LEVELS;++h){
            const int cap=32<<h; // in units of 3: highest 96, 192, ..., 6144
            possible[h]=cap<=k && k/cap+population(k%cap)+difference<=16;
        }
        for(int pos=0;pos<21;++pos){
            const int next=(pos+1)%21, used=next ? 21+next : 0;
            const bool maximize=options.mode=="gate-max";
            Weight bestBonus=maximize?0:ONE;
            for(int h=LEVELS-1;h>=0;--h){
                Weight unusedTotal=0, usedTotal=0;
                for(int j=0;j<3;++j) if(copies[j]){
                    unusedTotal+=Weight(copies[j])*dp[ordinaryRows[j]+next*LEVELS+h];
                    usedTotal+=Weight(copies[j])*dp[ordinaryRows[j]+used*LEVELS+h];
                }
                const Weight ordinary=divide(unusedTotal,left);
                dp[id+(21+pos)*LEVELS+h]=divide(usedTotal,left);
                if(possible[h]){
                    const int n=h+2, width=std::min(n,3), windows=n-width+1;
                    std::array<Weight,8> q{};
                    Weight bonus=0;
                    for(int j=0;j<n;++j){
                        q[j]=dp[bonusRows[j]+used*LEVELS+h];
                        if(edge && !containsBonus(k,j)) q[j]=ONE;
                        const int weight=std::min({j+1,n-j,width,windows});
                        bonus+=weight*q[j];
                    }
                    const int denom=windows*width;
                    if(edge)bonus+=extraMiss(k,n,q);
                    const Weight option=divide(bonus,denom);
                    bestBonus=maximize?std::max(bestBonus,option):std::min(bestBonus,option);
                }
                // 'h' remembers the minimum level set by a past bonus. Unreachable
                // states above all possible levels can be assigned any value.
                const Weight total=bestBonus+(20-pos)*ordinary;
                dp[id+pos*LEVELS+h]=divide(total,21-pos);
            }
        }
    }

public:
    explicit Certificate(Options opts):options(std::move(opts)){}
    void run(){
        Weight low=ONE,high=0; int entries=0;
        for(int k=TARGET-1;k>=START;--k){
            std::fill_n(dp.begin()+index(k,0,0,0),SLAB,0);
            for(int a=0;a<=4;++a) for(int b=0;b<=4;++b) for(int c=0;c<=4;++c){
                if(a+b+c==0) continue;
                // Each complete ordinary bag contributes 8 units; bonuses
                // contribute even units. Filter impossible partial-bag parity.
                if((k-std::min(4-a,4-b)-(4-c))%2) continue;
                fill(k,a,b,c);
                if(k<START+276){
                    Weight q=dp[index(k,a,b,c)];
                    low=std::min(low,q); high=std::max(high,q); ++entries;
                }
            }
        }
        std::cout<<"{\"mode\":\""<<options.mode<<"\",\"rounding\":\""<<(options.roundUp?"up":"down")
                 <<"\",\"threshold\":"<<options.threshold<<",\"denominator\":"<<ONE
                 <<",\"entryStates\":"<<entries<<",\"minEntry\":"<<low<<",\"maxEntry\":"<<high<<"}\n";
    }
};

int main(int argc,char** argv){
    if(argc!=4){std::cerr<<"usage: bound mass|edge|gate-min|gate-max down|up threshold\n";return 2;}
    Options opt{argv[1],std::string(argv[2])=="up",std::stoi(argv[3])};
    if((std::string(argv[2])!="up" && std::string(argv[2])!="down") ||
       (opt.mode!="mass" && opt.mode!="edge" && opt.mode!="gate-min" && opt.mode!="gate-max") ||
       opt.threshold<14 || opt.threshold>16 ||
       ((opt.mode=="edge" || opt.mode=="mass") && opt.threshold!=16)) return 2;
    Certificate(opt).run();
}
