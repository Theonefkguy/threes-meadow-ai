// Recompute the lower certificate using completed-bag mass and consumed cards.
// The native solver instead indexes by K and remaining cards. All numerators
// here are exact JS integers (< 21e9). Floors round failure awards downward.
import assert from 'node:assert/strict';

const mode=process.argv[2] || 'edge';
assert(['edge','gate15'].includes(mode));
const gate=mode==='gate15', round=gate?Math.ceil:Math.floor;
const unit = 1_000_000_000, target = 4096, start = 512;
const levels = 7, phases = 42, bagSize = 125;
const minBase = start - 8, bankSize = phases * bagSize, banks = 129;
const tables = Array.from({length:levels}, () => new Uint32Array((banks+1)*bankSize));
function address(base, a, b, c) {
  // The largest bonus raises base/2 by 128, the last slab stays zero.
  const page = base >= target ? banks : ((base-minBase)/2)%banks;
  return page*bankSize + (25*a+5*b+c)*phases;
}
const triples = [[0,1,4],[0,1,5],[0,2,5],[0,3,4],[0,3,5],[0,4,5],[1,2,5],[1,4,5]];
const bitCount = n => n.toString(2).replaceAll('0','').length;
const caps = [32,64,128,256,512,1024,2048];
let smallest = unit, greatest = 0, entries = 0;
for(let base=target-2; base>=minBase; base-=2) {
  const pageStart=address(base,0,0,0);
  for(const t of tables)t.fill(0,pageStart,pageStart+bankSize);
  for(let a=4;a>=0;a--)for(let b=4;b>=0;b--)for(let c=4;c>=0;c--){
    const left=12-a-b-c, k=base+Math.min(a,b)+c, imbalance=Math.abs(a-b);
    if(!left || k>=target)continue;
    const id=address(base,a,b,c), compact=bitCount(k)+imbalance;
    if(compact>=(gate?15:16)){
      for(const t of tables)t.fill(unit,id,id+phases);
      continue;
    }
    const nextNormal = left===1?Array(3).fill(address(base+8,0,0,0)):[id+25*phases,id+5*phases,id+phases];
    const nextBonus=Array.from({length:8},(_,i)=>address(base+2**(i+1),a,b,c));
    const possible=caps.map(cap=>cap<=k && Math.floor(k/cap)+bitCount(k%cap)+imbalance<=16);
    for(let offset=0;offset<21;offset++){
      const fresh=(offset+1)%21, spent=fresh===0?0:21+fresh;
      const values=[];
      for(let m=0;m<levels;m++){
        if(!possible[m])continue;
        const t=tables[m], n=m+2, length=Math.min(3,n), count=n-length+1;
        let weighted=0;
        const cost=Array(6).fill(0);
        for(let w=0;w<count;w++){
          let survivesAtLeast=unit;
          for(let j=w;j<w+length;j++){
            let next=t[nextBonus[j]+spent];
            if(!gate && compact===15 && !(k & (2<<j)))next=unit;
            weighted+=next;
            survivesAtLeast=Math.min(survivesAtLeast,unit-next);
          }
          if(!gate && compact===15 && length===3)cost[w]=survivesAtLeast;
        }
        if(!gate && compact===15) {
          const two=[...cost].sort((p,q)=>q-p);
          let saved=two[0]+two[1];
          for(const [x,y,z] of triples)saved=Math.max(saved,cost[x]+cost[y]+cost[z]);
          weighted+=cost.reduce((p,q)=>p+q,0)-saved;
        }
        values[m]=round(weighted/(length*count));
      }
      for(let m=0;m<levels;m++) {
        const t=tables[m];
        function normal(p) {
          const sum=(a<4?(4-a)*t[nextNormal[0]+p]:0)+(b<4?(4-b)*t[nextNormal[1]+p]:0)+(c<4?(4-c)*t[nextNormal[2]+p]:0);
          return round(sum/left);
        }
        let best=gate?0:unit;
        for(let h=m;h<levels;h++)if(possible[h])best=gate?Math.max(best,values[h]):Math.min(best,values[h]);
        t[id+21+offset]=normal(spent);
        t[id+offset]=round((best+(20-offset)*normal(fresh))/(21-offset));
      }
    }
    if(k>=start && k<start+276){
      entries++;
      smallest=Math.min(smallest,tables[0][id]);greatest=Math.max(greatest,tables[0][id]);
    }
  }
}
assert.deepEqual([entries,smallest,greatest],gate?[17112,47119364,47215287]:[17112,1085368,1098997]);
console.log(JSON.stringify({mode,entries,smallest,greatest,denominator:unit}));
