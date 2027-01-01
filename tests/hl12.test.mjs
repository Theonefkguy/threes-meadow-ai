import test from 'node:test';
import assert from 'node:assert/strict';
import { gunzipSync } from 'node:zlib';
import { archive, makePlayer, read, replay } from '../scripts/hl12/replay.mjs';
import weights from '../dist/hl12-weights.js';

test('HL-12 web bundle reproduces every frozen table, including disabled stages', () => {
  const gzip=read('dist/models/hl12.bin.gz');
  assert.equal(gzip.length,weights.compressed);
  const raw=gunzipSync(gzip);
  assert.equal(raw.length,weights.bytes);
  const freeze=JSON.parse(read('training/hl-12/formal/freeze.json'));
  const names=Object.keys(freeze.sources).filter(name=>name.endsWith('.dat')).sort();
  assert.deepEqual(Object.keys(weights.tables).sort(),names);
  for (const [name,[offset,length]] of Object.entries(weights.tables)) {
    assert.ok(raw.subarray(offset,offset+length).equals(read('training/hl-12/'+name)),name);
  }
});

test('HL-12 WebAssembly plays the first loss and first win from A0 move for move', async () => {
  const choose=await makePlayer();
  const rows=archive('a0');
  for (const won of [false,true]) {
    assert.deepEqual(replay(choose,rows.find(row=>row.won===won)),[]);
  }
});
