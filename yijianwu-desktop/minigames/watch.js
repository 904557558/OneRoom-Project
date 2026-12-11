const games = {
  pvz: { plugin: 'pvz-fish', bridge: window.__yjwPluginBridge_pvz_fish, title: '植物大战僵尸' },
  birds: { plugin: 'angrybirds-fish', bridge: window.__yjwPluginBridge_angrybirds_fish, title: '愤怒的小鸟' },
};
const selector = id => document.getElementById(id);
const moves = selector('moves');
const fish = document.querySelector('.fish');
const tabs = document.querySelectorAll('[data-game]');
const authorization = 'Bearer ' + location.hash.slice(1);
let active;

function log(text, error = false) {
  const li = document.createElement('li');
  li.textContent = String(text);
  li.dataset.error = error;
  moves.prepend(li);
  if (moves.children.length > 24) moves.lastElementChild.remove();
}

function setRunning(run) {
  if (!active) return;
  active.run = run;
  active.generation++;
  selector('toggle').textContent = run ? '暂停代打' : '继续代打';
  selector('status').textContent = run ? '等待游戏局面' : '已暂停代打 · 可手动玩';
  fish.dataset.thinking = false;
  active.bridge.onRun(run, active.api);
}

function open(name) {
  if (active) {
    setRunning(false);
    active.bridge.onClose();
  }
  const game = games[name];
  const frame = document.createElement('iframe');
  frame.src = '../plugins/' + game.plugin + '/vendor/loader.html';
  frame.title = game.title;
  // Let the bridge observe the initial document before it swaps the frame to the game.
  selector('screen').replaceChildren(frame);
  moves.replaceChildren();
  selector('model').hidden = true;
  tabs.forEach(tab => tab.setAttribute('aria-pressed', String(tab.dataset.game === name)));
  const current = { name, bridge: game.bridge, run: true, generation: 0 };
  active = current;
  let lastError = '';
  const api = {
    frame: () => frame,
    running: () => active === current && current.run,
    speak: text => { if (api.running()) log(text); },
    gesture: kind => {
      if (!api.running()) return;
      fish.dataset.gesture = kind;
      setTimeout(() => {
        if (active === current && fish.dataset.gesture === kind) delete fish.dataset.gesture;
      }, 1400);
    },
    report: (text, error) => { if (api.running()) log(text, error); },
    decide: async (board) => {
      if (!api.running()) return null;
      const generation = current.generation;
      fish.dataset.thinking = true;
      selector('status').textContent = '大肥鱼在看局面…';
      const result = await fetch('/watch-move', {
        method: 'POST',
        headers: { authorization, 'content-type': 'application/json' },
        body: JSON.stringify({ game: name, board }),
      }).then(res => res.json()).catch(() => ({ error: '模型调用失败' }));
      if (!api.running() || generation !== current.generation) return null;
      fish.dataset.thinking = false;
      if (result.error) {
        selector('status').textContent = result.error;
        if (lastError !== result.error) log(result.error, true);
        lastError = result.error;
        return null;
      }
      lastError = '';
      selector('status').textContent = '模型已给出动作';
      selector('model').textContent = result.model;
      selector('model').hidden = false;
      return result.action;
    },
  };
  current.api = api;
  game.bridge.onReady(api);
  game.bridge.onMode('normal');
  game.bridge.onRole('fish');
  game.bridge.onOpen(api);
  setRunning(true);
}

tabs.forEach(tab => tab.addEventListener('click', () => {
  if (active?.name !== tab.dataset.game) open(tab.dataset.game);
}));
selector('toggle').addEventListener('click', () => setRunning(!active.run));
selector('restart').addEventListener('click', () => open(active.name));
fetch('/watch-avatar', { headers: { authorization } }).then(res => res.json()).then(src => {
  if (!src) return;
  selector('avatar').src = src;
  selector('avatar').hidden = false;
}).catch(() => {});
open('pvz');
