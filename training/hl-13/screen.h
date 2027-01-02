#pragma once
// Replay a real game to first entry into the specified stage, then run only until its goal or death.
struct Case{Table game;U seed;string tail;};
int stageOf(B x){return milestone(x,highest(x));}
int resumeGames(int skip,int limit){
    int goal=atoi(getenv("ARRIVALS"));
    assert(goal>=0&&goal<5);
    U seed;B finish;int half,top;string hist;
    vector<Case> all;
    int count=0;
    while(cin>>seed>>top>>finish>>half>>hist){
        if(top<min(14,12+goal))continue;
        Table t(seed);
        for(int j=0;j<=int(hist.size());j++){
            int st=stageOf(t.view().board.x);
            if(st==goal){
                if(count++>=skip)all.push_back({t,seed,hist.substr(j)});
                break;
            }
            if(st>goal||j==int(hist.size()))break;
            t.step(string("LRUD").find(hist[j]));
        }
        if(int(all.size())==limit)break;
    }
    assert(int(all.size())==limit);
    int wins=0,changed=0;long turns=0;
    vector<string> traces;
    auto begin=clock();
    ofstream out(getenv("LOG"));assert(out);
    for(auto &e:all){
        auto& t=e.game;
        current=nullptr;
        string play;
        while(stageOf(t.view().board.x)==goal){
            int d=decide(t.view());
            if(d<0)break;
            play+="LRUD"[d];turns++;
            if(t.step(d))break;
            if(play.size()>50000)abort();
        }
        bool success=stageOf(t.view().board.x)>goal;
        changed+=e.tail.substr(0,play.size())!=play||(!success&&e.tail.size()!=play.size());
        wins+=success;
        out<<e.seed<<" "<<success<<" "<<t.view().board.x<<" "<<play<<"\n";
    }
    double sec=double(clock()-begin)/CLOCKS_PER_SEC;
    printf("games=%zu wins=%d changed=%d steps=%ld cpu=%.6f us=%.4f\n",all.size(),wins,changed,turns,sec,1.e6*sec/turns);
    out.close();assert(out);return 0;
}
