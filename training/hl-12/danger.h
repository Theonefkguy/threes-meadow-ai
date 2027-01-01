#pragma once
#include "signals.h"
#include "rescue.h"
struct Risk{
    int index[4];
    float adjust[4096][4];
    void load(ifstream &in,int h){
        in.read((char*)index,sizeof index);in.read((char*)adjust,sizeof adjust);
        if(!in||index[0]!=16||index[1]!=2||index[2]!=(h==12?13:0)||index[3]!=(h==12?17:12))abort();
    }
};
Risk risks[3]{};
constexpr int capacity=9*17*33*25;
float mult[4];
void openRisk(){
    risks[0].index[0]=16;risks[0].index[1]=2;risks[0].index[2]=13;risks[0].index[3]=17;
    ifstream in("danger.dat",ios::binary);
    for(int j=1;j<=2;j++)risks[j].load(in,j+11);
    if(!in||in.peek()!=EOF)abort();
}
// Combine four exact counts and the signed line rating in one machine word.
// The offset keeps the low part within [0,2^31) for eight lines.
inline B together(int k,bool edge,float value,const Risk& r){
    Signals s(k,edge);const int* f=r.index;
#ifdef RESCUE
    int key=safety(k);
#else
    int key=s.a[f[0]]+9*(s.a[f[1]]+17*(s.a[f[2]]+33*s.a[f[3]]));
#endif
    if(!(abs(value)<2048))abort();
    return (B(key)<<32)+U(lroundf(value*65536.f)+(1<<27));
}
