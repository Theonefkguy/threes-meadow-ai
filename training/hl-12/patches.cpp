// Five separate next-milestone models fitted offline to frozen HL-11 afterstates.
#include "focus.h"
#include "stage.h"
#include "geometry.h"
#include "shapes-index.h"
#include <iomanip>
using V=float __attribute__((ext_vector_type(4)));
int phase;
constexpr int minMass[]={1536,3072,6144,9216,10752};
constexpr int delta[]={36,48,60,44,48};
struct Item{
    B b;
    float old;
    int mass;
    int block()const{return clamp((mass-minMass[phase])/delta[phase],0,95);}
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
Summary pop[96],cal[96*48];
struct Case{vector<Item> steps;bool ok,test;};
vector<Case> cases;
geo::Model geom;
struct Context{
    U index[8];
    explicit Context(Board b){
        B a[4]={geom.key(b.x,0,1),geom.key(b.x,3,2),geom.key(b.y,0,1),geom.key(b.y,3,2)};
        for(int j=0;j<4;j++){index[j*2]=U(a[j]);index[j*2+1]=a[j]>>32;}
    }
};
struct Regression{Shapes desc;V y;bool test;Context zone;};
vector<Regression> examples;
void collect(){
    unsigned seed;int top,prefix;B board;string hist;
    int games=0,goals=0,hold=0,heldGoals=0,labels=0,heldLabels=0;
    while(cin>>seed>>top>>board>>prefix>>hist){
        bool test=games++%5==0;
        if(prefix<0&&phase>=2)continue;
        if(top<min(14,phase+12))continue;
        Table t(seed);Case c{{},false,test};bool reached=false;
        for(int j=0;j<int(hist.size());j++){
            auto& s=t.view();int d=string("LRUD").find(hist[j]);
            B x=s.board.x;int h=highest(x);int m=milestone(x,h);
            if(m>phase)break;
            if(m==phase){
                reached=true;
                auto a=swipe(s.board,d);
                B after=a.b.x;
                if(milestone(after,highest(after))>phase){c.ok=true;break;}
                int z=boardMass(x);
                int id=phase==0?1:phase==1?2+(z>=4940):phase==4?6:5;
                current=&banks[id];
                c.steps.push_back({after,eval(a.b),z});
            }
            bool win=t.step(d);assert(!win);
        }
        if(reached)assert(c.ok==(phase==0?top>=13:phase==1?top>=14:c.ok));
        if(!reached)continue;
        for(auto& r:c.steps)if(!test){pop[r.block()].add(r.old,c.ok);cal[r.key()].add(r.old,c.ok);}
        goals+=c.ok;hold+=test;heldGoals+=test&&c.ok;
        labels+=c.steps.size();if(test)heldLabels+=c.steps.size();
        cases.push_back(std::move(c));
    }
    assert(games==63488&&hold>0&&goals>0&&goals<int(cases.size()));
    cout<<"games "<<games<<" eligible "<<cases.size()<<" successes "<<goals<<" heldGames "<<hold<<" heldGoals "<<heldGoals<<" afterstates "<<labels<<" held "<<heldLabels<<endl;
}
void targets(){
    // Separate overall success, smoothed future value, and near/far survival.
    for(auto &c:cases){
        float result=c.ok?1.f:0.f;
        V next={result,result,result,c.ok?2.4f:-3.8f};
        V weight={.015f,.12f,.028f,.085f};
        for(int j=int(c.steps.size())-1;j>=0;j--){
            auto r=c.steps[j];auto& g=pop[r.block()];float q=g.q(r.old);
            float prior=g.chance(),p=cal[r.key()].chance(prior,40.f);
            // Convert probability to a common local scale, clipping sparse extremes.
            float scale=1.f/max(.125f,p*(1.f-p));
            V task=(next-p)*scale;
            task[3]=clamp(next[3]-q,-3.5f,3.5f);
            for(int i=0;i<3;i++)task[i]=clamp(task[i],-4.f,4.f);
            // Moderate thinning in the very long phases only after computing every target.
            if((int(c.steps.size())-1-j)%(phase<2?3:phase==2?2:1)==0)
                examples.push_back({Shapes(Board(r.b)),task,c.test,Context(Board(r.b))});
            next+=weight*(V{p,p,p,q}-next);
        }
    }
}
struct Bucket{V value{};float n=0;};
Bucket u[65536];V table[K][65536];
double low[4]={1e5,1e5,1e5,1e5};
int stop[4];
void save(int a);
void report(int step){
    double sq[4]={};int n=0;
    for(auto &r:examples)if(r.test){
        n++;for(int i=0;i<4;i++)sq[i]+=r.y[i]*r.y[i];
    }
    cout<<"iteration "<<step<<" holdout "<<n<<" rmse";
    for(int i=0;i<4;i++)cout<<" "<<sqrt(sq[i]/n);
    cout<<endl;
    for(int i=0;i<4;i++)if(step&&low[i]>sq[i]/n){
        stop[i]=step;low[i]=sq[i]/n;save(i);
    }
}
Bucket zoneSum[geo::length];V addition[geo::length]{};
void save(int a){
    for(int i=0;i<geo::length;i++)geom.weight[i]=addition[i][a];
    ofstream f("work/patch-"+to_string(phase)+"-"+to_string(a)+".dat",ios::binary);
    f.write((char*)geom.weight,sizeof geom.weight);f.close();assert(f);
}
void fit(){
    cases.clear();
    report(0);
    for(int epoch=1;epoch<=2;epoch++){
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
    }
    report(0);
    for(int epoch=1;epoch<=4;epoch++){
        fill_n(zoneSum,geo::length,Bucket{});
        for(auto& r:examples)if(!r.test){
            for(auto k:r.zone.index){zoneSum[k].value+=r.y;zoneSum[k].n++;}
        }
        for(int j=0;j<geo::length;j++){
            auto& v=zoneSum[j];
            v.value*=.28f/(V{180.f,65.f,130.f,60.f}+v.n);
            addition[j]+=v.value;
        }
        for(auto& r:examples)for(auto k:r.zone.index)r.y-=zoneSum[k].value;
        report(epoch);
    }
    cout<<"best";for(auto epoch:stop)cout<<" "<<epoch;cout<<endl;
}
int main(int argc,char**argv){
    assert(argc==2);phase=atoi(argv[1]);assert(phase>=0&&phase<5);
    boardInit();openRisk();
    mult[0]=60;mult[1]=30;mult[2]=10;mult[3]=380;
    loadBanks("model.dat");loadEnd("climb.dat",5);loadEnd("bridge.dat",6);finalLeg=phase>=2;
    for(int f=0;f<K;f++)for(int k=0;k<65536;k++)ix[f][k]=canonical(f,k);
    geom.init(phase);collect();targets();fit();
}
