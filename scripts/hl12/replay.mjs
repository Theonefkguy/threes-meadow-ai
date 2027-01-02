// Reconstruct public observations with the browser's own game and card counters.
// After a disagreement continue with the archived move to keep the input paired.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { pathToFileURL } from 'node:url';
import { createGame, DIRECTIONS, projectMove } from '../../dist/engine.js';
import { initialCounts, observePreview, initialCycle, observeCycle } from '../../dist/card-memory.js';
import { initHL12 } from '../../dist/hl12.js';
import factory from '../../dist/hl12-engine.js';

export const read = path => readFileSync(new URL('../../'+path, import.meta.url));
export const makePlayer = async () => initHL12(await factory(), read('dist/models/hl12.bin.gz'));
export function archive(block, wide=false) {
  const dir=wide?'training/hl-1ms/games/wide/':'training/hl-12/formal/new/';
  return gunzipSync(read(dir+block+'.txt.gz'))
    .toString().trim().split('\n').map(line => {
      const [seed, top, finalBoard, , moves] = line.split(' ');
      return {seed:Number(seed), won:top==='15', finalBoard:BigInt(finalBoard), moves};
    });
}

export function replay(choose, {seed, won, finalBoard, moves}) {
  let state=seed;
  const game=createGame(() => ((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296));
  let remaining=initialCounts(game.board,game.next), cycle=initialCycle();
  const disagreements=[];
  for (const action of moves) {
    const expected=DIRECTIONS['LRUD'.indexOf(action)];
    const result=choose({board:game.board, next:game.next, remaining, cycle, reset:game.turns===0});
    const {direction,values,depth,legal}=result;
    assert.ok(depth>=1 && depth<=8);
    assert.equal(values[DIRECTIONS.indexOf(direction)],Math.max(...values.filter(v=>v!==null)));
    for (const [i,d] of DIRECTIONS.entries()) {
      assert.equal(Boolean(legal & (1<<i)),projectMove(game.board,d).changed);
      if (values[i]!==null) assert.ok(legal & (1<<i));
    }
    if (direction!==expected) disagreements.push({seed, turn:game.turns+1, expected, direction});
    assert.ok(game.move(expected).changed);
    remaining=observePreview(remaining,game.next);
    cycle=observeCycle(cycle,game.next,game.board);
  }
  assert.ok(game.over);
  assert.equal(game.cleared,won);
  const packed=game.board.flat().reverse().reduce((acc,v) =>
    (acc<<4n) | BigInt(v<3 ? v : 3+Math.log2(v/3)),0n);
  assert.equal(packed,finalBoard);
  return disagreements;
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const choose=await makePlayer();
  let games=0, identical=0, positions=0;
  const differences=[];
  for (const side of ['a','b']) for (let i=0;i<8;i++) {
    for (const row of archive(side+i).slice(0,8)) {
      const changes=replay(choose,row);
      games++;
      if (!changes.length) identical++;
      positions+=row.moves.length;
      differences.push(...changes);
    }
  }
  console.log(JSON.stringify({games,identical,positions,matching:positions-differences.length,differences},null,2));
}
