// The shared HL-12 / HL-13 adapter runs inside the AI worker. Its entire input is the visible board,
// the preview, and the bag and bonus counts inferred from public play.
import { DIRECTIONS } from './engine.js?v=37';
import { gunzipIfNeeded, readBody, stageForRanks } from './rl-model.js?v=37';
import weights from './hl12-weights.js?v=37';

const ranks = new Map([0,1,2,...Array.from({length:13}, (_,i) => 3 << i)].map((face,i) => [face,i]));
const rank = face => {
  const value = ranks.get(face);
  if (value === undefined || value >= 15) throw new Error('Invalid HL-12 card');
  return value;
};

export async function initHL12(engine, packed, policy='rl-hl12') {
  const buffer = await gunzipIfNeeded(packed);
  if (buffer.byteLength !== weights.bytes) throw new Error('Incomplete HL-12 tables');
  if (globalThis.crypto?.subtle) {
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
    const hex = Array.from(digest, b => b.toString(16).padStart(2,'0')).join('');
    if (hex !== weights.sha256) throw new Error('HL-12 table mismatch');
  }
  for (const [name, [offset, size]] of Object.entries(weights.tables)) {
    engine.FS.writeFile(name, new Uint8Array(buffer, offset, size));
  }
  if (engine._hl_init() !== 0) throw new Error('Invalid HL-12 parameters');
  for (const name of Object.keys(weights.tables)) engine.FS.unlink(name);

  return ({board, next, remaining, cycle, reset}) => {
    const cells = board.flat().map(rank);
    const cards = next.candidates.map(rank);
    if (cells.length !== 16 || !cards.length || cards.length > 3 ||
        cards.some((v,i) => v !== cards[0]+i) || remaining.length !== 3 ||
        remaining.some(n => !Number.isInteger(n) || n<0 || n>4) ||
        ![cycle.pos, cycle.used, cycle.excl].every(Number.isInteger) ||
        cycle.pos<0 || cycle.pos>=21 || cycle.excl<0 || cycle.excl>cycle.pos ||
        ![0,1].includes(cycle.used)) throw new Error('Invalid HL-12 observation');
    let lo=0, hi=0;
    for (let i=0; i<8; i++) {
      lo |= cells[i] << (4*i);
      hi |= cells[i+8] << (4*i);
    }
    const move = engine._hl_move(lo, hi, cards[0], cards.length, ...remaining,
      cycle.pos, cycle.used, cycle.excl, reset ? 1 : 0);
    const legal = engine._hl_legal();
    const values = DIRECTIONS.map((_, i) => {
      const v = engine._hl_value(i);
      return v > -1e7 ? v : null;
    });
    return {direction:DIRECTIONS[move] ?? null, stage:stageForRanks(cells,4),
      depth:engine._hl_depth(), values, legal, policy};
  };
}

let pending, activePolicy;
const listeners = new Set();
async function download() {
  const response = await fetch(new URL('./models/hl12.bin.gz?v=37', import.meta.url));
  if (!response.ok) throw new Error('HL-12 download failed');
  let loaded = 0;
  const total = Number(response.headers.get('Content-Length')) || weights.compressed;
  return readBody(response, n => {
    loaded += n;
    for (const notify of listeners) notify({loaded,total});
  });
}

export async function loadHL(policy, onProgress) {
  if (onProgress) listeners.add(onProgress);
  try {
    if (!pending || policy !== activePolicy) {
      activePolicy = policy;
      pending = Promise.all([
        (policy === 'rl-hl13' ? import('./hl13-engine.js?v=37') : import('./hl12-engine.js?v=37')).then(({default:factory}) =>
          factory({locateFile: file => new URL('./'+file+'?v=37',import.meta.url).href})),
        download()
      ]).then(([engine, packed]) => initHL12(engine, packed, policy))
        .catch(error => { if (activePolicy === policy) pending = null; throw error; });
    }
    return await pending;
  } finally {
    listeners.delete(onProgress);
  }
}
