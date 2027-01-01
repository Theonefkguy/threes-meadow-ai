#pragma once
#include "board.h"
// Integer contributions from both orientations of each line.
constexpr int nf=18;
const char* names[nf]={"spaces","merges","usable pairs","pair across hole","long runs","blocked small","accessible line","broken ladder","large ladder","isolated low","weak center","stuck copies","large pair","crowded edge","near ladder","middle pairs","sealed line","gap at end"};
struct Signals{
    int a[nf]{};
    Signals(int k,bool edge){
        bool pair=false,hole=false;
        for(int j=0;j<4;j++){
            int x=cell(k,j),y=j?cell(k,j-1):-1,z=j>=2?cell(k,j-2):-1;
            if(!x){a[0]++;hole=true;a[17]+=(j==0||j==3);}
            if(x>=1&&x<=3){
                int r=j<3?cell(k,j+1):10;
                a[9]+=(j==0||y>=5)&&r>=5;
                a[10]+=(!edge&&j&&j<3);
            }
            if(!j)continue;
            int m=max(x,y),l=min(x,y);
            if(merge(x,y)){
                pair=true;a[1]++;a[2]+=!(j>=2&&merge(y,z));
                a[12]+=m>=6;a[15]+=m>=3&&m<=5;
            }
            if(l>=4&&m-l==1)a[8]++;
            if(l>=3&&m-l<=2)a[14]++;
            if(l>0&&m>=7&&m-l>=4)a[7]++;
            if(l&&m<=2&&l==m)a[5]++;
            if(edge&&m>=7&&l>=6)a[13]++;
            if(j<2)continue;
            if(merge(x,z)){
                a[3]+=!y;
                a[11]+=(y!=0&&y!=x);
            }
            if(x>=3&&z>=3&&abs(x-y)<=1&&abs(y-z)<=1)a[4]++;
        }
        a[6]=pair||hole;
        a[16]=!pair&&!hole;
    }
};
