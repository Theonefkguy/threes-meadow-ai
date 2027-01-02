#include <cstring>
#include "focus.h"
#include "stage.h"

// 7: 1536, 8-9: 3072 (two mass bands), 10: 6144, 11: with 3072, 12: triple.
void loadStages(){
    for(int i=0;i<5;i++){
        string env="PART"+to_string(i);
        string path=getenv(env.c_str())?string(getenv(env.c_str())):"part-"+to_string(i)+".dat";
        ifstream in(path,ios::binary);if(!in)abort();
        int idx=7+i+(i>1);
        banks[idx].read(in,i==0?1:2);
        if(i==1)banks[idx+1].read(in,2);
        if(!in||in.peek()!=EOF)abort();
        if(i>0){
            string option="PATCH"+to_string(i);
            string p=getenv(option.c_str())?string(getenv(option.c_str())):"zone-"+to_string(i)+".dat";
            if(p=="off")continue;
            ifstream z(p,ios::binary);
            if(!z)abort();
            if(z.peek()==EOF)continue;
            auto &g=geometry[i];g.init(i);
            z.read((char*)g.weight,sizeof g.weight);
            if(!z||z.peek()!=EOF)abort();
            active[i]=true;
        }
    }
}
struct Result{
    U seed;int top; B board;string history;int prefix;
};
int pivot=32000;float firstDeath=-1900;
INLINE void selectBank(const State& s){
    int h=highest(s.board.x);
    const Bank* which=&banks[max(0,h-11)];
#ifdef PIVOT
    if(h==13&&boardMass(s.board.x)>=pivot)which=&banks[3];
#endif
    if(h==14)which=&banks[4+(boardMass(s.board.x)>=climb.bankAt)];
    if(h==12)which=&banks[7];
    if(h==13)which=&banks[8+(boardMass(s.board.x)>=pivot)];
    if(h==14){
        int m=milestone(s.board.x,h);
        if(m<5)which=&banks[8+m];
    }
    float death=h==14?(boardMass(s.board.x)>=edgePlan.start?edgePlan.dead:plan.dead):firstDeath;
    if(current!=which||finalLeg!=(h==14)||cfg.dead!=death){
        finalLeg=(h==14);cfg.dead=death;
        current=which;
        int stage=milestone(s.board.x,h);
        supplement=stage>0&&stage<5&&active[stage]?&geometry[stage]:nullptr;
#ifdef POST
        memset(posts,0,sizeof posts);
#endif
#ifdef TRIPLE
        memset(thirds,0,sizeof thirds);
#ifdef QUAD
        memset(fourths,0,sizeof fourths);memset(fifths,0,sizeof fifths);
#endif
#endif
#ifdef MEMO
        memset(memoTable,0,sizeof memoTable);
#endif
#ifdef OUTER
        memset(replies,0,sizeof replies);
#endif
    }
}
INLINE int decide(const State& s){
    selectBank(s);
    return focus(s);
}
clock_t endTicks=0;
Result game(U seed){
    current=nullptr;
    Table table(seed);
    string hist;
    hist.reserve(3400);
    int prefix=-1;clock_t split=0;
    while(true){
        int d=decide(table.view());
        if(d<0)break;
        hist+="LRUD"[d];
        if(table.step(d))break;
        if(prefix<0&&highest(table.view().board.x)==14){
            prefix=int(hist.size());split=clock();
        }
        if(hist.size()>50000)abort();
    }
    B b=table.view().board.x;
    if(prefix>=0)endTicks+=clock()-split;
    return {seed,highest(b),b,std::move(hist),prefix};
}
#include "screen.h"
#ifdef COACH
#include "coach.h"
#endif
int main(int argc,char**argv){
    if(argc<3||argc==10||(argc>55&&argc!=63&&argc!=72&&argc!=77&&argc!=82&&argc!=88&&argc!=95))return 2;
    int n=atoi(argv[1]);U seed=strtoul(argv[2],0,10);
    if(argc>=6){cfg.early=atoi(argv[3]);cfg.mid=atoi(argv[4]);cfg.late=atoi(argv[5]);}
    if(argc>=8){cfg.cut=atof(argv[6]);cfg.cut2=atof(argv[7]);}
    if(argc>=9)cfg.split=atoi(argv[8]);
#ifdef RISK
    openRisk();if(argc>=37)for(int i=0;i<4;i++)mult[i]=atof(argv[33+i]);
#ifdef RESCUE
    lossCost=mult[0];missCost=mult[1];lowCost=mult[2];sideCost=mult[3];
#endif
#endif
    boardInit();
    const char *file=getenv("MODEL");
    loadBanks(file?file:"model.dat");
    if(argc>=14){smallGap=atof(argv[9]);middleGap=atof(argv[10]);lateGap=atof(argv[11]);replyCut=atof(argv[12]);leafCut=atof(argv[13]);}
    if(argc>=15)extraCut=atof(argv[14]);
    if(argc>=16)light=atoi(argv[15]);
    if(argc>=17)tight=atoi(argv[16]);
    if(argc>=18)cfg.dead=atof(argv[17]);
    if(argc>=19)safe=atoi(argv[18]);
    if(argc>=20)squeeze=atoi(argv[19]);
    loadPolicy();
    if(argc>=21)rate5=atof(argv[20]);
    if(argc>=22)rate6=atof(argv[21]);
    if(argc>=23)midScale=atof(argv[22]);
    if(argc>=24)breadth=atoi(argv[23]);
    if(argc>=25)limit6=atoi(argv[24]);
    if(argc>=26)bonusMin=atoi(argv[25]);
#ifdef ROUTE
    if(argc>=30)configure(atoi(argv[26]),atoi(argv[27]),atoi(argv[28]),atof(argv[29]));
    else configure(8,9,9,1);
    if(argc>=31)earlier=atof(argv[30]);
    if(argc>=32)earlyTight=atoi(argv[31]);
    if(argc>=33)lateTight=atoi(argv[32]);
#endif
#ifdef PHASE
    if(argc>=43)pivot=atoi(argv[42]);
    if(argc>=42){
        lateStart=atoi(argv[37]);lateFocus=atoi(argv[38]);fastScale=atof(argv[39]);
        peakScale=atof(argv[40]);coarse=atoi(argv[41]);
    }
#endif
#ifdef FUNNEL
    if(argc>=46){spreadCost=atof(argv[43]);thirdCap=atof(argv[44]);earlyFee=atof(argv[45]);}
#endif
#ifdef CURVE
    if(argc>=49){bend=atof(argv[46]);pivotScore=atof(argv[47]);spanScore=atof(argv[48]);}
#endif
#ifdef REOPEN
    if(argc>=46){revisit=atof(argv[43]);allowance=atof(argv[44]);stretch=atof(argv[45]);}
#endif
    firstDeath=cfg.dead;
    if(argc>=55)plan.set(argv+46);
    loadEnd(getenv("FINISH")?getenv("FINISH"):"finish.dat");
    if(argc==95)extra.set(argv+88);
    if(argc>=88)previewPlan.set(argv+82);
    if(argc>=82)spend.set(argv+77);
    if(argc>=77)more.set(argv+72);
    if(argc>=72)edgePlan.set(argv+63);
    if(argc>=63){
        climb.set(argv+55);
        if(climb.bankAt<20000)loadEnd(getenv("CLIMB")?getenv("CLIMB"):"climb.dat",5);
    }
    if(argc==95)probeMode=atoi(argv[94]);
    loadEnd(getenv("BRIDGE")?getenv("BRIDGE"):"bridge.dat",6);
    loadStages();
    loadForecast();
#ifdef COACH
    return trainCorrections(n);
#endif
    if(getenv("ARRIVALS"))return resumeGames(int(seed),n);
    vector<U> seeds(n);
    if(auto list=getenv("STARTS")){
        ifstream in(list);
        for(U &u:seeds)if(!(in>>u))abort();
        U tmp;if(in>>tmp)abort();
    }else for(int i=0;i<n;i++)seeds[i]=seed+U(i)*0x9e3779b9u;
    auto warm=game(777u);
    vector<clock_t> timing;timing.reserve(1+(n+63)/64);
    vector<Result> all;
    all.reserve(n);
    vector<clock_t> endings;endings.reserve(1+(n+63)/64);endings.push_back(0);endTicks=0;
    clock_t start=clock();
    timing.push_back(start);
    for(int i=0;i<n;i++){
        all.push_back(game(seeds[i]));
        if((i+1)%64==0||i+1==n){timing.push_back(clock());endings.push_back(endTicks);}
    }
    double elapsed=double(timing.back()-start)/CLOCKS_PER_SEC;
    if(auto path=getenv("CLOCKS")){
        ofstream file(path);file<<CLOCKS_PER_SEC<<"\n";
        for(size_t j=1;j<timing.size();j++)file<<timing[j]-timing[j-1]<<" "<<endings[j]-endings[j-1]<<"\n";
        file.close();if(!file)abort();
    }
    long steps=0,late=0,score=0;int mx[16]={};
    for(auto& r:all){
        steps+=r.history.size();
        if(r.prefix>=0)late+=r.history.size()-r.prefix;
        for(int j=0;j<16;j++)score+=pts[cell(r.board,j)];for(int j=0;j<=r.top;j++)mx[j]++;
    }
    printf("n=%d seed=%u depth=%d%d%d c=%.1f/%.1f stage=%d 768=%d 1536=%d 3072=%d 6144=%d 12288=%d win=%.3f%% cpu=%.4f steps=%ld us=%.4f\n",n,seed,cfg.early,cfg.mid,cfg.late,cfg.cut,cfg.cut2,cfg.split,mx[11],mx[12],mx[13],mx[14],mx[15],mx[15]*100./n,elapsed,steps,elapsed*1e6/steps);
    printf("avgScore=%.3f lateSteps=%ld lateCpu=%.6f\n",double(score)/n,late,double(endTicks)/CLOCKS_PER_SEC);
    if(auto path=getenv("LOG")){
        ofstream out(path);for(auto& r:all)out<<r.seed<<" "<<r.top<<" "<<r.board<<" "<<r.prefix<<" "<<r.history<<"\n";
    }
    return 0;
}
