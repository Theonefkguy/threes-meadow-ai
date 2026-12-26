// Recheck concrete witnesses directly with the published JavaScript engine.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {DIRECTIONS, bonusPreviews, entryCell, hasMoves, isCleared, projectMove} from '../../dist/engine.js';

function decode(hex) {
  assert.match(hex,/^[0-9a-e]{16}$/);
  const tiles=[...hex].map(c=>parseInt(c,16)).map(r=>r<3?r:3*2**(r-3));
  return Array.from({length:4},(_,i)=>tiles.slice(4*i,4*i+4));
}
function material(board) {
  const tiles=board.flat(), n1=tiles.filter(x=>x===1).length, n2=tiles.filter(x=>x===2).length;
  const k=Math.min(n1,n2)+tiles.reduce((t,x)=>t+(x>=3?x/3:0),0);
  const difference=n1-n2, compact=k.toString(2).replaceAll('0','').length+Math.abs(difference);
  return {tiles,k,difference,compact};
}
function entered(move,direction,lane,x) {
  const after=move.board.map(row=>row.slice());
  const [r,c]=entryCell(direction,lane);
  assert.equal(after[r][c],0);
  after[r][c]=x;
  return after;
}
function survives(start,depth,bonuses,chargeGate) {
  const cache=new Map();
  function visit(board,remaining,budget) {
    const {tiles,k,difference,compact}=material(board);
    if(isCleared(board) || (chargeGate && (k>=4096 || compact>=15)))return true;
    if(tiles.filter(x=>!x).length>remaining)return true;
    if(!remaining)return hasMoves(board);
    const key=remaining+'/'+budget+'/'+tiles.join(',');
    if(cache.has(key))return cache.get(key);
    const windows=[];
    if(difference<4)windows.push([1]);
    if(difference>-4)windows.push([2]);
    windows.push([3]);
    if(budget)windows.push(...bonusPreviews(Math.max(...tiles)).map(w=>w.candidates));
    const moves=DIRECTIONS.map(d=>[d,projectMove(board,d)]).filter(([,move])=>move.changed);
    const win=windows.every(window=>moves.some(([d,move])=>isCleared(move.board) ||
      move.lanes.every(lane=>window.every(x=>visit(entered(move,d,lane,x),remaining-1,budget-Number(x>=6))))));
    cache.set(key,win);
    return win;
  }
  return visit(start,depth,bonuses);
}
const input=readFileSync(new URL('./layout-witnesses.tsv',import.meta.url),'utf8').trim().split('\n').slice(1);
const counts=[0,0], keys=new Set();
for(const line of input) {
  const [kk,dd,ordinary,oneBonus]=line.split('\t'), k=Number(kk), difference=Number(dd);
  assert(!keys.has(kk+'/'+dd));keys.add(kk+'/'+dd);
  for(const [i,hex] of [ordinary,oneBonus].entries()){
    if(hex==='-')continue;
    const board=decode(hex), state=material(board);
    assert.deepEqual([state.k,state.difference,state.compact],[k,difference,14]);
    assert(survives(board,i?6:7,i,true),'invalid witness: '+line);
    counts[i]++;
  }
}
assert.deepEqual([keys.size,...counts],[158,158,88]);

// Same multiset, different actual fate. This check has no optimistic exits.
// Losing board: V46 seed 46100182, decision with move index 1859, visible 3.
const safe=decode('2436242c809eb72a');
const losing=decode('49ac37be26842202');
assert.deepEqual(safe.flat().sort((a,b)=>a-b),losing.flat().sort((a,b)=>a-b));
assert.equal(material(losing).compact,14);
assert(survives(safe,6,0,false));
const legal=[];
for(const d of DIRECTIONS){
  const m=projectMove(losing,d);
  if(!m.changed)continue;
  legal.push(d);
  for(const lane of m.lanes){
    const after=entered(m,d,lane,3);
    assert(!isCleared(after) && !hasMoves(after));
    assert.equal(material(after).compact,14);
  }
}
assert.deepEqual(legal,['left','right','down']);
console.log(JSON.stringify({ordinary7:counts[0],atMostOneBonus6:counts[1],forcedLossDirections:legal}));
