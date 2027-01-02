// Offline action-value distillation. Compare every plausible swipe from the same
// position before revealing any hidden draws. No changes to deployed search cost.
#include "shapes-index.h"
using Target=float __attribute__((ext_vector_type(4)));
struct Observation{Shapes shape; Target residual;bool held;};
struct Update{Target sum{};float count=0;};
Target change[K][65536];
Update binSum[65536];
static vector<Observation> rows;

static void teacher(const State& s,bool held){
    selectBank(s);
    Candidates c;c.build(s.board);
    if(c.n<2||c.initial[0]>90000)return;
    Target label[4]{},mean{};
    int count=0;
    bool keep[4]{};
    for(int i=0;i<c.n;i++){
        if(c.initial[i]<c.initial[0]-270)continue;
        const float raw=c.initial[i];
        const float shortTerm=propagate<3>(c.m[i],s);
        const float longer=propagate<4>(c.m[i],s);
        auto diff=[&](float f){return clamp(f-raw,-265.f,190.f);};
        // Preserve the scale of the parent value, robust to terminal outliers.
        label[i]={diff(shortTerm),diff(longer),diff(longer),diff(longer)};
        mean+=label[i];keep[i]=true;count++;
    }
    if(count<2)return;
    mean/=float(count);
    for(int i=0;i<c.n;i++)if(keep[i]){
        Target y=label[i];
        y[2]-=mean[2];y[3]=clamp(y[3]-mean[3],-75.f,75.f);
        rows.push_back({Shapes(c.m[i].b),y,held});
    }
}
static void outputTable(int phase,int channel){
    for(int k=0;k<65536;k++){
        base[k]={change[0][ix[0][k]][channel],change[1][ix[1][k]][channel]};
        for(int f=2;f<K;f++)box[f-2][k]=change[f][ix[f][k]][channel];
    }
    savePattern("work/delta-"+to_string(phase)+"-"+to_string(channel)+".dat");
}
int trainCorrections(int phase){
    assert(phase>=1&&phase<=4);
    for(int f=0;f<K;f++)for(int k=0;k<65536;k++)ix[f][k]=canonical(f,k);
    U seed;int top,prefix; B b;string hist;
    int games=0,sampled=0;
    constexpr int spacing[5]={0,9,8,4,2};
    while(cin>>seed>>top>>b>>prefix>>hist){
        bool held=games++%7==0;
        if(top<min(14,12+phase))continue;
        Table table(seed);
        for(int turn=0;turn<int(hist.size());turn++){
            const State& s=table.view();
            int where=stageOf(s.board.x);
            if(where>phase)break;
            if(where==phase&&(turn+seed)%spacing[phase]==0){teacher(s,held);sampled++;}
            if(table.step(string("LRUD").find(hist[turn])))break;
        }
    }
    assert(games==28672);
    cout<<"phase "<<phase<<" games "<<games<<" positions "<<sampled<<" examples "<<rows.size()<<endl;
    double best[4]={1e30,1e30,1e30,1e30};int chosen[4]{};
    for(int epoch=0;epoch<=7;epoch++){
        if(epoch)for(int f=0;f<K;f++){
            fill_n(binSum,65536,Update{});
            const int end=f==4?17:f*4+4;
            for(auto &r:rows)if(!r.held)for(int j=4*f;j<end;j++){
                auto &q=binSum[r.shape.u[j]];q.sum+=r.residual;q.count++;
            }
            for(int i=0;i<65536;i++){
                auto &q=binSum[i];
                q.sum*=float(f==4?.85:.38)/(q.count+Target{90,120,65,40});
                change[f][i]+=q.sum;
            }
            for(auto &r:rows)for(int j=4*f;j<end;j++)r.residual-=binSum[r.shape.u[j]].sum;
        }
        int n=0;double err[4]{};
        for(auto &r:rows)if(r.held){
            n++;for(int k=0;k<4;k++)err[k]+=r.residual[k]*r.residual[k];
        }
        assert(n);
        cout<<"epoch "<<epoch<<" held "<<n<<" rmse";
        for(int k=0;k<4;k++){
            cout<<" "<<sqrt(err[k]/n);
            if(epoch&&err[k]<best[k]){best[k]=err[k];chosen[k]=epoch;outputTable(phase,k);}
        }
        cout<<endl;
    }
    cout<<"selected";for(int e:chosen)cout<<" "<<e;cout<<endl;
    return 0;
}
