// Offline: fit prediction errors of the frozen HL-10 table on exact triple afterstates.
#include "focus.h"
#include "stage.h"
#include "shapes-index.h"
#include <iomanip>
using V=float __attribute__((ext_vector_type(4)));
struct Item{
    B b;
    float old;
    int mass;
    int block()const{return clamp((mass-10752)/56,0,49);}
    int key()const{return block()*48+clamp(int((old+1550)/36),0,47);}
};
struct Summary{
    double n=0,sum=0,sq=0,hit=0;
    void add(float x,bool success){n++;sum+=x;sq+=x*x;hit+=success;}
    float q(float v)const{
        double mean=sum/max(1.,n);
        return clamp(float((v-mean)/sqrt(max(6400.,sq/max(1.,n)-mean*mean))),-3.5f,3.5f);
    }
    float chance(float prior=.35f,float strength=16)const{return (hit+strength*prior)/(n+strength);}
};
Summary pop[50],cal[50*48];
struct Case{vector<Item> steps;bool ok,test;};
vector<Case> cases;
struct Regression{Shapes desc;V y;bool test;};
vector<Regression> examples;
void collect(){
    unsigned seed;int top,prefix;B board;string hist;
    int games=0,goals=0,hold=0,heldGoals=0,labels=0,heldLabels=0;
    while(cin>>seed>>top>>board>>prefix>>hist){
        bool test=games++%5==0;
        if(prefix<0)continue;
        Table t(seed);Case c{{},false,test};bool reached=false;
        for(int j=0;j<(int)hist.size();j++){
            auto& s=t.view();
            int d=string("LRUD").find(hist[j]);
            B x=s.board.x;
            if(j>=prefix&&bridge(x)&&!secondLarge(x)){
                reached=true;
                auto m=swipe(s.board,d);
                if(!secondLarge(m.b.x)){
                    c.steps.push_back({m.b.x,eval(m.b),boardMass(x)});
                }
            }
            if(t.step(d))assert(j+1==hist.size());
            if(reached&&secondLarge(t.view().board.x))c.ok=true;
        }
        assert(t.view().board.x==board);
        if(!reached)continue;
        for(auto& r:c.steps)if(!test){pop[r.block()].add(r.old,c.ok);cal[r.key()].add(r.old,c.ok);}
        goals+=c.ok;hold+=test;heldGoals+=test&&c.ok;
        labels+=c.steps.size();if(test)heldLabels+=c.steps.size();
        cases.push_back(std::move(c));
    }
    assert(games==49152&&goals==1018+1339+1352);
    cout<<"games "<<games<<" eligible "<<cases.size()<<" successes "<<goals<<" heldGames "<<hold<<" heldGoals "<<heldGoals<<" afterstates "<<labels<<" held "<<heldLabels<<endl;
}
void targets(){
    // Separate overall success, smoothed future value, and near/far survival.
    for(auto &c:cases){
        float result=c.ok?1.f:0.f;
        V next={result,result,result,c.ok?2.4f:-3.8f};
        V weight={0.f,.12f,.032f,.085f};
        for(int j=int(c.steps.size())-1;j>=0;j--){
            auto r=c.steps[j];auto& g=pop[r.block()];float q=g.q(r.old);
            float prior=g.chance(),p=cal[r.key()].chance(prior,40.f);
            // Convert probability to a common local scale, clipping sparse extremes.
            float scale=1.f/max(.125f,p*(1.f-p));
            V task=(next-p)*scale;
            task[3]=clamp(next[3]-q,-3.5f,3.5f);
            for(int i=0;i<3;i++)task[i]=clamp(task[i],-4.f,4.f);
            examples.push_back({Shapes(Board(r.b)),task,c.test});
            next+=weight*(V{p,p,p,q}-next);
        }
    }
}
struct Bucket{V value{};float n=0;};
Bucket u[65536];V table[K][65536];
void report(int step){
    double sq[4]={};int n=0;
    for(auto &r:examples)if(r.test){
        n++;for(int i=0;i<4;i++)sq[i]+=r.y[i]*r.y[i];
    }
    cout<<"iteration "<<step<<" holdout "<<n<<" rmse";
    for(int i=0;i<4;i++)cout<<" "<<sqrt(sq[i]/n);
    cout<<endl;
}
void save(int a){
    for(int k=0;k<65536;k++){
        base[k]={table[0][ix[0][k]][a],table[1][ix[1][k]][a]};
        for(int f=2;f<K;f++)box[f-2][k]=table[f][ix[f][k]][a];
    }
    savePattern("work/residual-"+to_string(a)+".dat");
}
void fit(){
    report(0);
    for(int epoch=1;epoch<=6;epoch++){
        for(int f=0;f<K;f++){
            fill_n(u,65536,Bucket{});int n=f==4?1:4;
            for(auto& r:examples)if(!r.test){
                for(int j=f*4;j<f*4+n;j++){
                    auto &a=u[r.desc.u[j]];a.value+=r.y;a.n++;
                }
            }
            for(int k=0;k<65536;k++){
                auto &a=u[k];
                a.value*=V{.32f,.38f,.34f,.40f}*(n==1?1.80f:1.f)/(V{270.f,90.f,165.f,80.f}+a.n);
                table[f][k]+=a.value;
            }
            for(auto& r:examples)for(int j=f*4;j<f*4+n;j++)r.y-=u[r.desc.u[j]].value;
        }
        report(epoch);
        // Per-channel early stopping from the by-game validation split.
        constexpr int stop[]={1,3,1,2};
        for(int k=0;k<4;k++)if(epoch==stop[k])save(k);
    }
}
int main(){
    boardInit();openRisk();
    mult[0]=60;mult[1]=30;mult[2]=10;mult[3]=380;
    loadEnd("climb.dat",5);current=&banks[5];finalLeg=true;
    for(int f=0;f<K;f++)for(int k=0;k<65536;k++)ix[f][k]=canonical(f,k);
    collect();targets();fit();
}
