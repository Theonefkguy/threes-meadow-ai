#pragma once
// Restore each real arrival at the first simultaneous 6144 + 3072 + 1536.
// The policy receives only the public projection of that state.
struct Case{Table game;U seed;string prefix,tail;int half;};
int resumeGames(int skip,int limit){
    U seed;B finish;int half,top;string hist;
    vector<Case> all;
    int count=0;
    while(cin>>seed>>top>>finish>>half>>hist){
        if(half<0)continue;
        Table table(seed);
        for(int j=0;j<=int(hist.size());j++){
            B x=table.view().board.x;
            if(j>=half&&bridge(x)&&!secondLarge(x)){
                if(count++>=skip)all.push_back({table,seed,hist.substr(0,j),hist.substr(j),half});
                break;
            }
            if(j==(int)hist.size())break;
            table.step(string("LRUD").find(hist[j]));
        }
        if(int(all.size())==limit)break;
    }
    assert(!all.empty());
    int pairs=0,wins=0,changed=0;long turns=0;
    vector<string> traces;
    auto begin=clock();
    for(auto &e:all){
        auto& t=e.game;
        current=nullptr;
        bool paired=false;
        string play;
        while(true){
            auto &s=t.view();
            paired|=secondLarge(s.board.x);
            int d=decide(s);
            if(d<0)break;
            play+="LRUD"[d];turns++;
            if(t.step(d)){wins++;paired=true;break;}
            if(play.size()>50000)abort();
        }
        changed+=play!=e.tail;pairs+=paired;
        traces.push_back(play);
    }
    double sec=double(clock()-begin)/CLOCKS_PER_SEC;
    printf("games=%zu pairs=%d wins=%d changed=%d steps=%ld cpu=%.6f us=%.4f\n",all.size(),pairs,wins,changed,turns,sec,1.e6*sec/turns);
    ofstream out(getenv("LOG"));assert(out);
    for(size_t i=0;i<all.size();i++){
        auto &e=all[i];B b=e.game.view().board.x;
        out<<e.seed<<" "<<highest(b)<<" "<<b<<" "<<e.half<<" "<<e.prefix<<traces[i]<<"\n";
    }
    out.close();assert(out);return 0;
}
