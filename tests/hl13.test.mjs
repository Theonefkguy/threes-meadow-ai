import test from 'node:test';
import assert from 'node:assert/strict';
import { archive, read, replay } from '../scripts/hl12/replay.mjs';
import factory from '../dist/hl13-engine.js';
import { initHL12 } from '../dist/hl12.js';

test('HL-13 wider search uses the shared tables and replays a native 12288 win',async()=>{
  const profile=JSON.parse(read('training/hl-1ms/freeze.json')).profiles.wide;
  const freeze=JSON.parse(read('training/hl-13/formal/freeze.json'));
  assert.equal(profile.program,freeze.new);
  for(const name of Object.keys(freeze.sources).filter(n=>n.endsWith('.dat'))){
    assert.ok(read('training/hl-13/'+name).equals(read('training/hl-12/'+name)));
  }
  const choose=await initHL12(await factory(),read('dist/models/hl12.bin.gz'),'rl-hl13');
  const row=archive('a0',true).find(x=>x.won);
  assert.equal(row.seed,1691961675);
  assert.deepEqual(replay(choose,row),[]);
});
