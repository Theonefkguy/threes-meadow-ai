// DOM test double: exercises production event handlers and timer races, not visual rendering.
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
import { createGame, projectMove, score } from '../dist/engine.js';
import { t, locale, setLanguage } from '../dist/i18n.js';
import { initialCounts, observePreview, initialCycle, observeCycle } from '../dist/card-memory.js';

function setup() {
  setLanguage("zh-CN");
  let board, engine;
  class Element {
    constructor() {
      this.children = []; this.events = {}; this.attrs = {}; this.hidden = true;
      this.dataset = {}; this.captured = null; this.textContent = ''; this.className = '';
      const names = new Set();
      this.classList = {
        add: (...n) => n.forEach(s => names.add(s)),
        remove: (...n) => n.forEach(s => names.delete(s)),
        toggle: (n, on) => on ? names.add(n) : names.delete(n),
        contains: n => names.has(n)
      };
      this.style = { transform:'', setProperty: (k,v) => { this.style[k] = v; } };
    }
    setAttribute(k,v) { this.attrs[k] = v; }
    append(node) { this.children.push(node); }
    replaceChildren(...nodes) { this.children = nodes; this.textContent = nodes.map(n => typeof n === 'string' ? n : n.textContent).join(''); }
    focus() {}
    querySelector(selector) { return ((this.queried ||= {})[selector] ||= new Element()); }
    closest() { return null; }
    addEventListener(n, fn) { (this.events[n] ||= []).push(fn); }
    emit(n, e = {}) { for (const fn of this.events[n] || []) fn({ target:this, ...e }); }
    setPointerCapture(id) { this.captured = id; }
    hasPointerCapture(id) { return id === this.captured; }
    releasePointerCapture() { const pointerId = this.captured; this.captured = null; this.emit('lostpointercapture', { pointerId }); }
    getBoundingClientRect() {
      const i = board.children.flatMap(row => row.children).indexOf(this);
      return { left:(i % 4) * 100, top:Math.floor(i / 4) * 100, width:90, height:90 };
    }
  }
  const ids = Object.fromEntries(['board','next-tile','next-hint','score','best','game-over','move-status','final-score','play-again','new-game','ai-toggle','ai-status','ai-policy','over-kicker','over-title','ai-progress'].map(id => ['#'+id,new Element()]));
  ids['#ai-policy'].value='classic';
  board = ids['#board'];
  const document = new Element();
  document.hidden = false;
  document.querySelector = s => ids[s];
  document.querySelectorAll = () => [];
  document.createElement = () => new Element();
  const window = new Element();
  window.matchMedia = () => ({ matches:false });
  let serial = 0;
  const timers = new Map();
  const delays = new Map();
  const workers = [];
  class Worker {
    constructor() { this.messages = []; this.terminated = false; workers.push(this); }
    postMessage(message) { this.messages.push(message); }
    terminate() { this.terminated = true; }
    reply(direction) { this.onmessage({ data:{ id:this.messages.at(-1).id, direction } }); }
  }
  const context = vm.createContext({ document, window, Intl, console, Worker,
    localStorage: { getItem:() => { throw new Error('denied'); }, setItem:() => { throw new Error('denied'); } },
    t, locale, setLanguage, applyLanguage: () => {},
    createGame: () => (engine = createGame(() => .5)), projectMove, score, initialCounts, observePreview, initialCycle, observeCycle, createAnalysis: () => null,
    setTimeout: (fn, delay) => { timers.set(++serial,fn); delays.set(serial,delay); return serial; },
    clearTimeout: id => timers.delete(id)
  });
  const source = fs.readFileSync(new URL('../dist/game.js', import.meta.url), 'utf8').replace(/^import[^;]+;/gm, '');
  vm.runInContext(source, context);
  const flush = () => { const tasks = [...timers].filter(([id]) => delays.get(id) < 10000); tasks.forEach(([id]) => timers.delete(id)); tasks.forEach(([,fn]) => fn()); };
  const snapshot = () => JSON.stringify(engine);
  const setBoard = row => {
    engine.board = [row, [0,0,0,0], [0,0,0,0], [0,0,0,0]];
    engine.over = false;
    vm.runInContext('render()', context);
  };
  const pointer = (name, x, id = 1) => {
    const target = name === 'pointerup' || name === 'pointercancel' ? window : board;
    target.emit(name, { pointerId:id, clientX:x, clientY:100, button:0, isPrimary:true });
  };
  const cards = () => board.children.flatMap(row => row.children).flatMap(cell => cell.children);
  return { board, engine, ids, document, window, timers, context, flush, snapshot, setBoard, pointer, cards, workers };
}

test('drag cancel, committed swipe, hidden candidates, blocked swipe and restart race', () => {
  const { board, engine, ids, document, timers, context, flush, snapshot, setBoard, pointer } = setup();
  setBoard([0,3,0,0]);
  const before = snapshot();
  pointer('pointerdown',100); pointer('pointermove',50);
  assert.equal(snapshot(), before, 'preview must not mutate game');
  assert(board.children[0].children[1].children[0].style.transform.includes('-'));
  pointer('pointermove',98); pointer('pointerup',98); flush();
  assert.equal(snapshot(), before, 'pulling back cancels');
  pointer('pointerdown',100); pointer('pointermove',50); pointer('pointercancel',50); flush();
  assert.equal(snapshot(), before, 'OS cancellation cancels');
  pointer('pointerdown',100); pointer('pointerup',50); flush();
  assert.equal(engine.turns, 1);
  assert.equal(engine.board[0][0], 3);
  assert(engine.board[0][3] > 0);

  engine.next = { bonus:true, candidates:[12,24,48] };
  vm.runInContext('render()', context);
  assert.deepEqual(ids['#next-tile'].children.map(n => Number(n.textContent)), [12,24,48]);
  assert.equal(ids['#next-tile'].attrs['aria-label'], '下一张可能是 12、24、48');

  setBoard([1,1,1,1]);
  const blocked = snapshot();
  document.emit('keydown', { key:'ArrowLeft', preventDefault(){} }); flush();
  assert.equal(snapshot(), blocked);
  setBoard([0,3,0,0]);
  document.emit('keydown', { key:'ArrowLeft', preventDefault(){} });
  assert.equal(timers.size, 1);
  ids['#new-game'].emit('click');
  const restarted = snapshot(); flush();
  assert.equal(snapshot(), restarted, 'old animation cannot commit into new game');
  assert.equal(engine.turns, 0);
  assert.equal(ids['#game-over'].hidden, true);
});

test('interrupted gestures always clear preview without drawing a card', () => {
  for (const interruption of ['pointercancel', 'lostpointercapture', 'blur', 'pagehide', 'resize', 'visibilitychange']) {
    const { board, document, window, snapshot, setBoard, pointer, cards, flush } = setup();
    setBoard([0,3,0,0]);
    const before = snapshot();
    pointer('pointerdown',100); pointer('pointermove',50);
    assert(board.classList.contains('previewing'));
    assert(cards().some(card => card.style.transform !== ''));
    if (interruption === 'pointercancel') pointer(interruption,50);
    else if (interruption === 'lostpointercapture') board.emit(interruption, { pointerId:1 });
    else if (interruption === 'visibilitychange') { document.hidden = true; document.emit(interruption); }
    else window.emit(interruption);
    flush();
    assert.equal(snapshot(), before, interruption);
    assert(!board.classList.contains('previewing'), interruption);
    assert(cards().every(card => card.style.transform === ''), interruption);
    assert.equal(board.captured, null, interruption);
  }
});

test('release outside the board commits exactly once', () => {
  const { board, engine, window, setBoard, pointer, flush } = setup();
  setBoard([0,3,0,0]);
  pointer('pointerdown',100); pointer('pointermove',50);
  const release = { pointerId:1, clientX:-50, clientY:100 };
  window.emit('pointerup', release);
  window.emit('pointerup', release);
  board.emit('lostpointercapture', { pointerId:1 });
  flush();
  assert.equal(engine.turns, 1);
  assert.equal(engine.board[0][0], 3);
  assert(!board.classList.contains('previewing'));
  assert(!board.classList.contains('animating'));
});

test('late capture loss from an older touch cannot cancel the new touch', () => {
  const { board, engine, setBoard, pointer, flush } = setup();
  setBoard([0,3,0,0]);
  pointer('pointerdown',100,1); pointer('pointercancel',100,1);
  pointer('pointerdown',100,2); pointer('pointermove',50,2);
  board.emit('lostpointercapture', { pointerId:1 });
  assert(board.classList.contains('previewing'));
  assert.equal(board.captured, 2);
  pointer('pointerup',50,2); flush();
  assert.equal(engine.turns, 1);
});

test('focus loss during a committed slide preserves the pending move', () => {
  const { board, engine, window, setBoard, pointer, cards, flush } = setup();
  setBoard([0,3,0,0]);
  pointer('pointerdown',100); pointer('pointerup',50);
  const transforms = cards().map(card => card.style.transform);
  window.emit('blur');
  assert(board.classList.contains('animating'));
  assert.deepEqual(cards().map(card => card.style.transform), transforms);
  flush();
  assert.equal(engine.turns, 1);
  assert(cards().every(card => card.style.transform === ''));
});

test('AI starts from the current game, moves repeatedly, and stops without accepting stale replies', () => {
  const { engine, ids, setBoard, flush, workers, timers } = setup();
  setBoard([0,3,0,0]);
  const original = JSON.stringify(engine.board);
  ids['#ai-toggle'].emit('click'); flush();
  const worker = workers[0];
  assert.equal(JSON.stringify(engine.board), original);
  assert.equal(ids['#ai-toggle'].attrs['aria-pressed'], 'true');
  assert.deepEqual(Object.keys(worker.messages[0]).sort(), ['board','cycle','fresh','id','next','policy','remaining']);
  assert.equal(worker.messages[0].fresh, true);
  worker.reply('left'); flush();
  assert.equal(engine.turns,1);
  flush();
  assert.equal(worker.messages.length,2, 'automatically requests the next move');
  assert.equal(worker.messages[1].fresh, false, 'only the first request after a start is fresh');
  ids['#ai-toggle'].emit('click');
  worker.reply('right'); flush();
  assert.equal(engine.turns,1, 'stopped worker cannot move the board');
  assert(!worker.terminated, 'the worker is kept for reuse');
  assert.equal(timers.size,0);
  assert.equal(ids['#ai-toggle'].attrs['aria-pressed'], 'false');
});

test('manual input, new game, backgrounding and worker failure stop AI', () => {
  for (const action of ['manual','restart','hidden','failure']) {
    const { engine, ids, document, setBoard, flush, workers } = setup();
    setBoard([0,3,0,0]);
    ids['#ai-toggle'].emit('click'); flush();
    const worker = workers[0];
    if (action === 'manual') document.emit('keydown',{key:'ArrowLeft',preventDefault(){}});
    if (action === 'restart') ids['#new-game'].emit('click');
    if (action === 'hidden') { document.hidden = true; document.emit('visibilitychange'); }
    if (action === 'failure') worker.onerror();
    worker.reply('left'); flush();
    assert.equal(worker.terminated, action === 'failure', action);
    assert.equal(ids['#ai-toggle'].attrs['aria-pressed'],'false',action);
    assert.equal(engine.turns, action === 'manual' ? 1 : 0, action);
  }
});

test('AI automatically stops at game over', () => {
  const { engine, ids, context, flush, workers } = setup();
  engine.board = [[3,3,24,96],[12,48,192,6],[24,96,6,12],[48,192,12,24]];
  engine.next = { bonus:false,candidates:[1] };
  engine.over = false;
  vm.runInContext('render()',context);
  ids['#ai-toggle'].emit('click'); flush();
  workers[0].reply('left'); flush();
  assert(engine.over);
  assert(!workers[0].terminated);
  assert(ids['#ai-toggle'].disabled);
  assert.equal(ids['#ai-toggle'].attrs['aria-pressed'],'false');
});

test('manual play is counted before AI takeover and restart resets the visible memory', () => {
 const {engine,ids,document,flush,workers}=setup();
 for(let i=0;i<20&&!engine.over;i++){
  const dir=['left','right','up','down'].find(d=>projectMove(engine.board,d).changed);
  document.emit('keydown',{key:{left:'ArrowLeft',right:'ArrowRight',up:'ArrowUp',down:'ArrowDown'}[dir],preventDefault(){}});flush();
 }
 if(!engine.over){
  ids['#ai-toggle'].emit('click');flush();
  assert.deepEqual(Array.from(workers.at(-1).messages.at(-1).remaining),[1,2,3].map(n=>engine.deck.filter(v=>v===n).length));
  assert.equal(workers.at(-1).messages.at(-1).cycle.pos,(engine.draws-1)%21,'cycle position of the next draw');
 }
 ids['#new-game'].emit('click');ids['#ai-toggle'].emit('click');flush();
 assert.deepEqual(Array.from(workers.at(-1).messages.at(-1).remaining),[1,2,3].map(n=>engine.deck.filter(v=>v===n).length));
 assert.deepEqual({...workers.at(-1).messages.at(-1).cycle},{pos:0,used:0,excl:0});
});

test('the AI move line includes the search time, and later requests do not flash "thinking"',()=>{
 const {ids,flush,workers,setBoard}=setup();setBoard([0,3,0,0]);
 ids['#ai-toggle'].emit('click');flush();
 assert.match(ids['#ai-status'].textContent,/正在思考/);
 const worker=workers[0];
 worker.onmessage({data:{id:worker.messages.at(-1).id,direction:'left',policy:'rl-fast',stage:0,searchMs:12.6}});flush();
 assert.match(ids['#ai-status'].textContent,/AI 向左移动 · 前期策略 · 已完成 1 步 · 13 毫秒/);
 flush();assert.equal(worker.messages.length,2);
 assert.match(ids['#ai-status'].textContent,/13 毫秒/,'the next request keeps the last move line');
 worker.onmessage({data:{id:worker.messages.at(-1).id,direction:'right',policy:'rl-fast',stage:0,searchMs:4.25}});flush();
 assert.match(ids['#ai-status'].textContent,/已完成 2 步 · 4\.3 毫秒/);
});

test('switching learned policy stops old work, and failed model load visibly falls back',()=>{
 const {ids,engine,flush,workers,setBoard}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-v4';ids['#ai-policy'].emit('change');ids['#ai-toggle'].emit('click');flush();
 const worker=workers[0];assert.equal(worker.messages[0].policy,'rl-v4');
 ids['#ai-policy'].value='classic';ids['#ai-policy'].emit('change');worker.reply('left');flush();
 assert(!worker.terminated);assert.equal(engine.turns,0);
 ids['#ai-policy'].value='rl-v4';ids['#ai-toggle'].emit('click');flush();assert.equal(workers.length,1,'the worker is reused');
 worker.onmessage({data:{id:worker.messages.at(-1).id,direction:'left',policy:'classic',fallback:'load'}});
 assert.equal(ids['#ai-policy'].value,'classic');assert.match(ids['#ai-status'].textContent,/切换经典/);flush();assert.equal(engine.turns,1);
});

test('default takeover sends only visible information and load fallback keeps subsequent turns on V4',()=>{
 const {ids,workers,engine,flush,setBoard}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-fast';ids['#ai-toggle'].emit('click');flush();
 const worker=workers[0],message=worker.messages[0];
 assert.equal(message.policy,'rl-fast');assert(!('deck' in message));
 worker.onmessage({data:{id:message.id,direction:'left',policy:'rl-v4',fallback:'fast-load'}});
 assert.equal(ids['#ai-policy'].value,'rl-v4');assert.match(ids['#ai-status'].textContent,/切换第四版/);
 flush();assert.equal(engine.turns,1);
 flush();assert.equal(worker.messages.length,2);assert.equal(worker.messages.at(-1).policy,'rl-v4');
});

test('model download progress shows a bar, keeps the watchdog alive and clears on the first move',()=>{
 const {ids,workers,engine,flush,setBoard,timers}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-fast';ids['#ai-toggle'].emit('click');flush();
 const worker=workers[0],id=worker.messages[0].id,bar=ids['#ai-progress'].querySelector('progress');
 const watchdogs=()=>[...timers.keys()].length;
 assert.equal(ids['#ai-progress'].hidden,true);
 worker.onmessage({data:{id,type:'progress',loaded:8*1048576,total:32*1048576}});
 assert.equal(ids['#ai-progress'].hidden,false);assert.equal(bar.value,25);
 assert.match(ids['#ai-status'].textContent,/正在下载模型 8\.0 \/ 32\.0 MB（25%）/);
 const before=watchdogs();worker.onmessage({data:{id,type:'progress',loaded:16*1048576,total:32*1048576}});
 assert.equal(watchdogs(),before);assert.equal(bar.value,50);assert.equal(engine.turns,0);
 worker.onmessage({data:{id:id-1,type:'progress',loaded:32*1048576,total:32*1048576}});assert.equal(bar.value,50);
 worker.onmessage({data:{id,direction:'left',policy:'rl-fast',stage:0}});
 assert.equal(ids['#ai-progress'].hidden,true);flush();assert.equal(engine.turns,1);
});

test('a failed V31 download visibly falls back to the V23 model',()=>{
 const {ids,workers,engine,flush,setBoard}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-fast';ids['#ai-toggle'].emit('click');flush();
 const worker=workers[0];
 worker.onmessage({data:{id:worker.messages[0].id,direction:'left',policy:'rl-fast',fallback:'v31-load',stage:0}});
 assert.equal(ids['#ai-policy'].value,'rl-fast');assert.match(ids['#ai-status'].textContent,/已改用 V23/);flush();assert.equal(engine.turns,1);
});

test('hiding the page during a download keeps the worker, so the download continues and is reused',()=>{
 const {ids,workers,engine,flush,setBoard,document}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-fast';ids['#ai-toggle'].emit('click');flush();
 const worker=workers[0],first=worker.messages[0].id;
 worker.onmessage({data:{id:first,type:'progress',loaded:4*1048576,total:16*1048576}});
 document.hidden=true;document.emit('visibilitychange');
 assert(!worker.terminated);assert.equal(ids['#ai-progress'].hidden,true);assert.equal(ids['#ai-toggle'].attrs['aria-pressed'],'false');
 worker.onmessage({data:{id:first,type:'progress',loaded:8*1048576,total:16*1048576}});
 assert.match(ids['#ai-status'].textContent,/AI 已停止/);
 document.hidden=false;ids['#ai-toggle'].emit('click');flush();
 assert.equal(workers.length,1);const second=worker.messages.at(-1).id;assert(second>first);
 worker.onmessage({data:{id:second,type:'progress',loaded:12*1048576,total:16*1048576}});
 assert.equal(ids['#ai-progress'].querySelector('progress').value,75);
 worker.onmessage({data:{id:first,direction:'left',policy:'rl-fast',stage:0}});assert.equal(engine.turns,0,'stale reply ignored');
 worker.onmessage({data:{id:second,direction:'left',policy:'rl-fast',stage:0}});flush();assert.equal(engine.turns,1);
});

test('an unresponsive worker is terminated by the watchdog and replaced on the next start',()=>{
 const {ids,workers,flush,setBoard,timers,context}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-fast';ids['#ai-toggle'].emit('click');flush();
 const [id,fn]=[...timers].at(-1);timers.delete(id);fn();
 assert(workers[0].terminated);assert.equal(ids['#ai-toggle'].attrs['aria-pressed'],'false');
 ids['#ai-toggle'].emit('click');flush();assert.equal(workers.length,2);assert.equal(workers[1].messages.length,1);
});

test('HL-12 gets public inputs and visibly switches to V31 if the engine fails to load',()=>{
 const {ids,workers,engine,flush,setBoard}=setup();setBoard([0,3,0,0]);
 ids['#ai-policy'].value='rl-hl12';ids['#ai-toggle'].emit('click');flush();
 const worker=workers[0],message=worker.messages[0];
 assert.equal(message.policy,'rl-hl12');
 assert.equal(message.reset,true);
 assert.deepEqual(Object.keys(message).sort(),['board','cycle','fresh','id','next','policy','remaining','reset']);
 worker.onmessage({data:{id:message.id,direction:'left',policy:'rl-fast',fallback:'hl12-load',stage:0}});
 assert.equal(ids['#ai-policy'].value,'rl-fast');
 assert.match(ids['#ai-status'].textContent,/HL-12.*V31/);
 flush();assert.equal(engine.turns,1);
});
