import { t, locale, setLanguage, applyLanguage } from './i18n.js?v=37';
import { createGame, projectMove, score } from './engine.js?v=37';
import { initialCounts, observePreview, initialCycle, observeCycle } from './card-memory.js?v=37';
import { createAnalysis } from './analysis.js?v=37';

const boardEl = document.querySelector('#board');
const nextEl = document.querySelector('#next-tile');
const nextHint = document.querySelector('#next-hint');
const scoreEl = document.querySelector('#score');
const bestEl = document.querySelector('#best');
const overEl = document.querySelector('#game-over');
const liveEl = document.querySelector('#move-status');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const game = createGame();
let publicCounts = initialCounts(game.board, game.next);
let publicCycle = initialCycle();
const aiButton = document.querySelector('#ai-toggle');
const aiStatus = document.querySelector('#ai-status');
// The AI's move line: compact chips (direction, stage, move number, search time reported by the worker, model
// loading excluded) with fixed widths so the centered row does not shift; screen readers get the full sentence.
const directionArrows = { left:'←', right:'→', up:'↑', down:'↓' };
function showAIMove(data) {
  const stage = data.policy?.startsWith('rl') ? [t('前期'),t('中期'),t('后期'),t('冲刺 12288')][data.stage] : '';
  const timed = Number.isFinite(data.searchMs);
  const ms = !timed ? '' : data.searchMs < 0.05 ? '≈0' : data.searchMs.toLocaleString(locale(), { maximumFractionDigits: data.searchMs < 10 ? 1 : 0 });
  const values = { direction:t(directionNames[data.direction]), phase:stage ? t(' · {stage}策略', { stage }) : '', turns:game.turns+1, ms };
  const sentence = t(timed ? 'AI 向{direction}移动{phase} · 已完成 {turns} 步 · {ms} 毫秒' : 'AI 向{direction}移动{phase} · 已完成 {turns} 步', values);
  if (!aiStatus.replaceChildren) { aiStatus.textContent = sentence; return; }
  const el = (tag, className, text) => { const e = document.createElement(tag); e.className = className; e.textContent = text; return e; };
  const spoken = el('span', 'sr-only', sentence);
  const chips = el('span', 'ai-chips', '');
  chips.setAttribute('aria-hidden', 'true');
  chips.append(el('span', 'ai-chip ai-chip-dir', directionArrows[data.direction]));
  if (stage) chips.append(el('span', 'ai-chip ai-chip-stage', stage));
  chips.append(el('span', 'ai-chip ai-chip-turn', t('第 {turns} 步', values)));
  if (timed) chips.append(el('span', 'ai-chip ai-chip-ms', `${ms} ms`));
  aiStatus.replaceChildren(spoken, chips);
}
const aiPolicy = document.querySelector('#ai-policy');
const aiProgress = document.querySelector('#ai-progress');
const aiProgressBar = aiProgress.querySelector('progress');
let aiRunning = false, aiWorker = null, aiTimer = null, aiWatchdog = null, aiRequest = 0, aiFresh = false;
const directionNames = { left:'左', right:'右', up:'上', down:'下' };

// Model download progress.
const megabytes = n => (n / (aiPolicy.value.startsWith('rl-hl') ? 1000000 : 1048576)).toLocaleString(locale(), { minimumFractionDigits:1, maximumFractionDigits:1 });
function showProgress(loaded, total) {
  if (!total) return;
  const percent = Math.min(100, Math.floor(loaded / total * 100));
  aiProgress.hidden = false;
  aiProgressBar.value = percent;
  aiStatus.textContent = t('正在下载模型 {loaded} / {total} MB（{percent}%）', { loaded:megabytes(loaded), total:megabytes(total), percent });
}
function hideProgress() { aiProgress.hidden = true; aiProgressBar.value = 0; }
const watchdogMs = () => aiPolicy.value.startsWith('rl') ? 30000 : 10000;
function armWatchdog() {
  clearTimeout(aiWatchdog);
  aiWatchdog = setTimeout(() => stopAI(t('加载或思考超时，已停止。可以重试或手动继续。'), true), watchdogMs());
}

// Stopping keeps the worker (and any model download in progress) alive, so a later start or a
// return to the page reuses it; replies to old requests are ignored by id. Only a failed or
// unresponsive worker is terminated and recreated on the next start.
function stopAI(message = t('已停止，可以手动继续。'), terminate = false) {
  hideProgress();
  aiRunning = false;
  aiRequest++;
  clearTimeout(aiTimer); clearTimeout(aiWatchdog);
  aiTimer = aiWatchdog = null;
  if (terminate) { aiWorker?.terminate(); aiWorker = null; }
  aiButton.textContent = t('AI 自动玩');
  aiButton.setAttribute('aria-pressed', 'false');
  aiStatus.textContent = message;
}

function scheduleAI() {
  if (!aiRunning) return;
  if (game.over) { stopAI(t('本局结束。点击新一局后，可以再次开启 AI。')); return; }
  clearTimeout(aiTimer);
  aiTimer = setTimeout(() => {
    aiTimer = null;
    if (!aiRunning) return;
    if (busy) { scheduleAI(); return; }
    // Only the first request of a start says "thinking"; later ones keep the last move's line, so it does not flicker.
    if (aiFresh) aiStatus.textContent = aiPolicy.value.startsWith('rl')?t('强化学习 AI 正在思考…'):t('AI 正在思考…');
    const id = ++aiRequest;
    armWatchdog();
    // Send visible state only, never game.deck or the random generator.
    // fresh: first request after a start, so the worker may retry a model that failed to load earlier.
    aiWorker.postMessage({ id, board:game.board, next:game.next, remaining:publicCounts, cycle:publicCycle, policy:aiPolicy.value, fresh:aiFresh, ...(aiPolicy.value.startsWith('rl-hl') ? {reset:game.turns===0} : {}) });
    aiFresh = false;
  }, 230);
}

aiButton.addEventListener('click', () => {
  if (aiRunning) { stopAI(); analysis?.reset(); analysis?.update(); return; }
  if (game.over) { aiStatus.textContent = t('本局已结束，请先开始新一局。'); return; }
  cancelPreview();
  try {
    if (!aiWorker) createWorker();
    aiRunning = true;
    aiFresh = true;
    aiButton.textContent = t('停止 AI');
    aiButton.setAttribute('aria-pressed', 'true');
    aiStatus.textContent = aiPolicy.value.startsWith('rl')?t('正在加载强化学习模型…'):t('AI 已接手，正在观察棋盘…');
    scheduleAI();
  } catch { stopAI(t('当前浏览器无法启动 AI，可以继续手动玩。'), true); }
});
// Analysis mode (analysis.js): its requests share the AI worker and are marked data.analysis.
const analysis = createAnalysis({
  getState: () => ({ board: game.board, next: game.next, remaining: publicCounts, cycle: publicCycle, reset: game.turns===0, over: game.over, aiRunning, policy: aiPolicy.value }),
  send: message => { try { if (!aiWorker) createWorker(); aiWorker.postMessage(message); } catch { /* Analysis is optional. */ } }
});
function createWorker() {
    aiWorker = new Worker('./ai-worker.js?v=37', { type:'module' });
    aiWorker.onmessage = ({ data }) => {
      if (data.analysis) { analysis?.onReply(data); return; }
      if (!aiRunning || data.id !== aiRequest) return;
      // Download progress keeps the request alive: restart the watchdog while bytes arrive.
      if (data.type === 'progress') { showProgress(data.loaded, data.total); armWatchdog(); return; }
      clearTimeout(aiWatchdog); aiWatchdog = null;
      hideProgress();
      if (data.error || !directionNames[data.direction] || !projectMove(game.board,data.direction).changed) {
        stopAI(t('AI 暂时无法继续，可以手动操作或重新开启。')); return;
      }
      if(data.fallback) {
        aiPolicy.value=['rl-fast','rl-full','rl-v4'].includes(data.policy)?data.policy:'classic';
        aiStatus.textContent=data.fallback==='hl13-load'?t('HL-13 加载失败，已切换到 V31。'):data.fallback==='hl12-load'?t('HL-12 加载失败，已切换到 V31。'):data.fallback==='full-load'?t('完整精度模型暂时无法加载，已改用标准模型。'):data.fallback==='v31-load'?t('完整模型暂时无法加载，已改用 V23 模型。'):data.fallback==='fast-load'?t('剪枝搜索暂时无法加载，已切换第四版。'):data.fallback==='load'?t('模型暂时无法加载，已切换经典搜索。'):t('已超过模型训练范围，切换经典搜索。');
      } else showAIMove(data);
      analysis?.onAIReply(data);
      commitMove(data.direction);
    };
    const activeWorker = aiWorker;
    aiWorker.onerror = () => {
      if (aiWorker === activeWorker) stopAI(t('AI 加载失败，可以重试或手动继续。'), true);
    };
}
aiPolicy.addEventListener('change',()=>{
  if(aiRunning)stopAI(t('策略已切换，点击 AI 自动玩继续。'));
  else aiStatus.textContent=t('策略已切换，点击 AI 自动玩从当前棋盘开始。');
  analysis?.reset();
  analysis?.update();
});
let best = 0;
try { best = Number(localStorage.getItem('sumGardenBest')) || 0; } catch { /* Storage is optional. */ }
let cells = [], tiles = [];
let pointer = null, busy = false, animationTimer = null;
const format = n => new Intl.NumberFormat(locale()).format(n);
const tileClass = n => n === 1 ? 'tile-1' : n === 2 ? 'tile-2' : 'tile-white';

function renderNext() {
  nextEl.replaceChildren();
  if (!game.next) {
    nextHint.textContent = t('本局结束');
    nextEl.setAttribute('aria-label', t('本局结束'));
    return;
  }
  const { bonus, candidates } = game.next;
  nextHint.textContent = bonus ? (candidates.length > 1 ? t('其中一张') : t('奖励牌')) : t('下一张');
  nextEl.classList.toggle('bonus-preview', bonus);
  nextEl.setAttribute('aria-label', t('下一张{kind} {cards}',{kind:candidates.length>1?t('可能是'):t('是'),cards:candidates.join(locale()==='en'?', ':'、')}));
  candidates.forEach(n => {
    const tile = document.createElement('span');
    tile.className = `preview-card ${tileClass(n)}`;
    tile.textContent = String(n);
    nextEl.append(tile);
  });
}

function render(effects = {}) {
  aiButton.disabled = game.over;
  const currentScore = score(game.board);
  if (currentScore > best) {
    best = currentScore;
    try { localStorage.setItem('sumGardenBest', String(best)); } catch { /* Keep playing. */ }
  }
  scoreEl.textContent = format(currentScore);
  bestEl.textContent = format(best);
  analysis?.update();
  renderNext();
  boardEl.replaceChildren();
  cells = []; tiles = [];
  game.board.forEach((row, y) => {
    const rowEl = document.createElement('div');
    rowEl.className = 'board-row';
    rowEl.setAttribute('role', 'row');
    row.forEach((value, x) => {
      const index = y * 4 + x;
      const cell = document.createElement('div');
      cell.className = 'cell';
      cell.setAttribute('role', 'gridcell');
      cell.setAttribute('aria-label', t('第{row}行，第{col}列：{value}',{row:y+1,col:x+1,value:value||t('空')}));
      cells[index] = cell;
      if (value) {
        const tile = document.createElement('div');
        tile.className = `tile ${tileClass(value)}${value >= 1000 ? ' tile-large' : ''}`;
        if (effects.spawned === index) {
          tile.classList.add('arrive');
          const offsets = { left:[45,0], right:[-45,0], up:[0,45], down:[0,-45] };
          const [dx,dy] = offsets[effects.direction] || [0,0];
          tile.style.setProperty('--enter-x', `${dx}%`);
          tile.style.setProperty('--enter-y', `${dy}%`);
        }
        if (effects.merged?.includes(index)) tile.classList.add('merge');
        tile.textContent = String(value);
        cell.append(tile);
        tiles[index] = tile;
      }
      rowEl.append(cell);
    });
    boardEl.append(rowEl);
  });
  overEl.hidden = !game.over;
  if (game.over) {
    document.querySelector('#final-score').textContent = format(currentScore);
    const kicker = document.querySelector('#over-kicker'), title = document.querySelector('#over-title');
    if (kicker) kicker.textContent = game.cleared ? t('合出 12288') : t('无路可走');
    if (title) title.textContent = game.cleared ? t('通关！两张 6144 合成了最终的 12288') : t('这一局走到了尽头');
    document.querySelector('#play-again').focus({ preventScroll: true });
  }
}

function clearTransforms() {
  cells.forEach(cell => cell.classList.remove('moving-cell', 'merge-target'));
  tiles.forEach(tile => { tile.style.transform = ''; });
}

function shiftTiles(projection, fraction) {
  clearTransforms();
  const first = cells[0].getBoundingClientRect();
  const pitchX = cells[1].getBoundingClientRect().left - first.left;
  const pitchY = cells[4].getBoundingClientRect().top - first.top;
  projection.moves.forEach(({ from, to }) => {
    const dx = (to % 4 - from % 4) * pitchX * fraction;
    const dy = (Math.floor(to / 4) - Math.floor(from / 4)) * pitchY * fraction;
    tiles[from].style.transform = `translate(${dx}px, ${dy}px)`;
    cells[from].classList.add('moving-cell');
  });
  projection.merged.forEach(index => cells[index].classList.add('merge-target'));
}

function releasePointer() {
  const id = pointer?.id;
  pointer = null;
  if (id !== undefined && boardEl.hasPointerCapture?.(id)) boardEl.releasePointerCapture(id);
}

function cancelPreview() {
  releasePointer();
  // A late capture-loss event must not undo an already committed animation.
  if (busy) return;
  boardEl.classList.remove('previewing');
  clearTransforms();
}

function move(direction) {
  if (aiRunning) stopAI(t('已切回手动操作。'));
  if (busy || game.over) return;
  cancelPreview();
  commitMove(direction);
}

function commitMove(direction) {
  const projection = projectMove(game.board, direction);
  if (!projection.changed) {
    boardEl.classList.remove('previewing');
    clearTransforms();
    liveEl.textContent = t('这个方向无法移动。');
    return;
  }
  busy = true;
  boardEl.classList.remove('previewing');
  boardEl.classList.add('animating');
  void boardEl.offsetWidth;
  shiftTiles(projection, 1);
  animationTimer = setTimeout(() => {
    animationTimer = null;
    const result = game.move(direction);
    publicCounts = observePreview(publicCounts, game.next);
    publicCycle = observeCycle(publicCycle, game.next, game.board);
    boardEl.classList.remove('animating');
    busy = false;
    render({ ...result, direction });
    liveEl.textContent = game.over ? t('{cleared}本局结束，得分 {score}。',{cleared:game.cleared?t('通关，'):'',score:format(score(game.board))}) : t('第 {turns} 步，补入 {value}。',{turns:game.turns,value:result.value});
    scheduleAI();
  }, reducedMotion.matches ? 0 : 145);
}

function startGame() {
  stopAI(t('新的一局，可以点击 AI 自动玩。'));
  clearTimeout(animationTimer);
  animationTimer = null;
  releasePointer();
  busy = false;
  boardEl.classList.remove('animating', 'previewing');
  game.reset();
  publicCounts = initialCounts(game.board, game.next);
  publicCycle = initialCycle();
  analysis?.reset();
  render();
  liveEl.textContent = t('新的一局。开局九张牌已发好。');
  boardEl.focus({ preventScroll: true });
}

const keyDirections = { ArrowLeft:'left', ArrowRight:'right', ArrowUp:'up', ArrowDown:'down' };
document.addEventListener('keydown', event => {
  if (event.key === 'Escape') { if (aiRunning) stopAI(); cancelPreview(); return; }
  const direction = keyDirections[event.key];
  if (!direction || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest?.('input,textarea,select,[contenteditable="true"],summary,a')) return;
  event.preventDefault();
  if (!event.repeat) move(direction);
}, { passive: false });
document.querySelectorAll('[data-dir]').forEach(button => {
  button.addEventListener('click', () => move(button.dataset.dir));
});

function pointerDirection(event) {
  const dx = event.clientX - pointer.x, dy = event.clientY - pointer.y;
  const distance = Math.max(Math.abs(dx), Math.abs(dy));
  const direction = Math.abs(dx) > Math.abs(dy)
    ? (dx > 0 ? 'right' : 'left') : (dy > 0 ? 'down' : 'up');
  return { direction, distance };
}

boardEl.addEventListener('pointerdown', event => {
  if (aiRunning && event.isPrimary !== false && event.button === 0) stopAI(t('已切回手动操作。'));
  if (busy || game.over || pointer || event.isPrimary === false || event.button !== 0) return;
  pointer = { id:event.pointerId, x:event.clientX, y:event.clientY };
  boardEl.focus({ preventScroll: true });
  boardEl.setPointerCapture?.(event.pointerId);
  boardEl.classList.add('previewing');
  clearTransforms();
});
boardEl.addEventListener('pointermove', event => {
  if (!pointer || pointer.id !== event.pointerId) return;
  const { direction, distance } = pointerDirection(event);
  const cellSize = cells[0].getBoundingClientRect().width;
  shiftTiles(projectMove(game.board, direction), Math.min(.78, distance / cellSize));
});
// Listen at the window so releasing outside the board still ends the gesture,
// including hosts which lose pointer capture during an interrupted touch.
window.addEventListener('pointerup', event => {
  if (!pointer || pointer.id !== event.pointerId) return;
  const { direction, distance } = pointerDirection(event);
  const threshold = Math.max(24, Math.min(40, cells[0].getBoundingClientRect().width * .35));
  if (distance < threshold) { cancelPreview(); return; }
  releasePointer();
  commitMove(direction);
}, { capture: true });
window.addEventListener('pointercancel', event => {
  if (pointer?.id === event.pointerId) cancelPreview();
}, { capture: true });
boardEl.addEventListener('lostpointercapture', event => {
  if (pointer?.id === event.pointerId) cancelPreview();
});
window.addEventListener('blur', cancelPreview);
window.addEventListener('pagehide', cancelPreview);
window.addEventListener('pagehide', () => { if (aiRunning) stopAI(t('已离开页面，AI 已停止。')); });
window.addEventListener('resize', cancelPreview);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { cancelPreview(); if (aiRunning) stopAI(t('页面已切到后台，AI 已停止。')); }
});
document.querySelector('#new-game').addEventListener('click', startGame);
document.querySelector('#play-again').addEventListener('click', startGame);
applyLanguage();
document.querySelector('#language')?.addEventListener('change', event => {
  setLanguage(event.target.value);
  cancelPreview();
  applyLanguage();
  stopAI(t('语言已切换，可以继续游戏。'));
  analysis?.update();
  liveEl.textContent = '';
  if (!busy) render();
});
render();
