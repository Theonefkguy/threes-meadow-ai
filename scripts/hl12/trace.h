// Capture root search diagnostics for the UI without a second search.
struct RootTrace {
    int depth, legal;
    float value[4];
    void clear(int d) {
        depth=d;
        for(float &v:value)v=-1e7f;
    }
    void put(const Candidates& c,int i,float score) {
        value[c.m[i].dir]=score;
    }
    void take(const Candidates& c,int d,const float* scores) {
        clear(d);
        for(int i=0;i<c.n;i++)put(c,i,scores[i]);
    }
    void start(const Candidates& c) {
        legal=0;
        for(int i=0;i<c.n;i++)legal|=1<<c.m[i].dir;
        take(c,1,c.initial);
    }
} trace;
extern "C" int hl_depth(){return trace.depth;}
extern "C" int hl_legal(){return trace.legal;}
extern "C" float hl_value(int i){return trace.value[i];}
