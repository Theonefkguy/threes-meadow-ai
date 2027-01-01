#pragma once
#include "board.h"
constexpr int NP=26;
struct Params{
    double x[NP]={20,28,4,6,12,1,3,1,2,1,20,14,3,1,0,0,2,0,0,0,0,0,0,0,0,0};
    void load(const string &path){
        ifstream f(path);
        for(double &q:x)if(!(f>>q))abort();
    }
    void write(ostream&f)const{for(double q:x)f<<q<<' ';f<<'\n';}
} param;
double spread[NP]={12,12,5,8,9,3,4,3,2,1,13,12,6,6,5,5,5,3,7,8,9,14,5,7,4,7};
float evalLine(int k,bool side){
    const double *p=param.x;
    double v=0,up=0,down=0,du=0,dd=0;
    int h[4],r[4],mx=0;
    for(int i=0;i<4;i++){
        int a=r[i]=cell(k,i);
        h[i]=max(0,a-2);
        mx=max(mx,h[i]);
        if(!a)v+=50;
        else if(a<3)v-=p[3];
        if(a>=4)v+=p[14];
        if(side)v+=p[7]*max(a-4,0)+p[8]*.25*max(a-5,0)*max(a-5,0);
        if(!i)continue;
        int b=r[i-1],l=h[i],s=h[i-1],small=min(a,b),big=max(a,b);
        if(merge(a,b)){
            v+=big<3?p[0]:p[1]+p[2]*max(a-4,0);
            if(i>=2&&merge(b,r[i-2]))v-=p[10];
        }else if(small&&big<=2)v-=p[4];
        else if(small>=3&&big==small+1)v+=p[12]+p[13]*max(small-4,0);
        else if(!small)v+=p[15]*(big>0);
        else if(small<3&&big>=5)v-=p[16];
        if(a>=4&&b>=4)v+=p[17]*max(0,small-4);
        double delta=l*l-s*s;
        up+=max(delta,0.);down+=max(-delta,0.);
        du+=max(l-s,0);dd+=max(s-l,0);
        v-=p[5]*abs(l-s)+p[9]*abs(delta)*.25;
        if(i>=2){
            int t=r[i-2];
            if(merge(t,a)){
                if(!b)v+=a>=3?p[11]+p[22]*max(a-4,0):p[18];
                else if(max(a,t)>b)v-=p[19];
            }
            if(l>0&&h[i-2]>0&&s<min(l,h[i-2]))v-=p[20];
        }
    }
    v-=p[6]*min(up,down)+p[21]*min(du,dd);
    if(mx>3&&max(h[0],h[3])==mx)v+=p[23]*(mx-3);
    if(mx>=4){
        if((h[0]==mx&&h[1]+1==mx)||(h[3]==mx&&h[2]+1==mx))v+=p[24]*(mx-3);
        if((h[0]==mx&&h[1]+1==mx&&h[2]+2==mx)||(h[3]==mx&&h[2]+1==mx&&h[1]+2==mx))v+=p[25]*(mx-3);
    }
    return v;
}
struct Value{float outer,inner;};
Value base[65536];
void setup(){
    for(int k=0;k<65536;k++)base[k]={evalLine(k,true),evalLine(k,false)};
}
