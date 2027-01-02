#pragma once
// Every move stays in the same public information set. Four stage-specific
// settings control how early to account for new bonus previews.
struct BonusPlan {
    int minExcluded=21;
    int lookTwo=21;
    float scale=1.f;
    float threshold=1.f;
    int cheap=0;
    void read(const char* p){
        if(p && sscanf(p,"%d,%d,%f,%f,%d",&minExcluded,&lookTwo,&scale,&threshold,&cheap)!=5)abort();
    }
};
BonusPlan choices[5];
void loadForecast(){
    for(int i=1;i<=4;i++)choices[i].read(getenv(("FORECAST"+to_string(i)).c_str()));
}
