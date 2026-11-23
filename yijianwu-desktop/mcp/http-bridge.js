#!/usr/bin/env node
// 《一间屋》本地 HTTP 桥（零依赖）
// 目的：不要求对方是 MCP 宿主。任何能发 HTTP 的 AI 客户端，读第 14 节说明书就能接入。
// 与 MCP server 共用同一套桥接文件：%APPDATA%\yijianwu\bridge\
// 启动：node mcp/http-bridge.js   （Electron 主进程启动时会自动拉起）
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const APPDATA = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
const BRIDGE = process.env.YIJIANWU_BRIDGE || path.join(APPDATA, 'yijianwu', 'bridge');
const HOST = process.env.YIJIANWU_HTTP_HOST || '127.0.0.1';
const PORT = Number(process.env.YIJIANWU_HTTP_PORT || 39391);

function ensure() { try { fs.mkdirSync(BRIDGE, { recursive: true }); } catch (e) {} }
function rp(name, fallback) {
  ensure();
  try {
    const p = path.join(BRIDGE, name);
    return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : fallback;
  } catch (e) { return fallback; }
}
function wp(name, obj) {
  ensure();
  try {
    const t = path.join(BRIDGE, name + '.tmp');
    fs.writeFileSync(t, JSON.stringify(obj, null, 2), 'utf8');
    fs.renameSync(t, path.join(BRIDGE, name));
    return true;
  } catch (e) { return false; }
}
function nextId() {
  const c = rp('command.json', []);
  return (Array.isArray(c) && c.length ? Math.max.apply(null, c.map((x) => x.id || 0)) : 0) + 1;
}
function pushCmd(action, extra) {
  const c = rp('command.json', []);
  const arr = Array.isArray(c) ? c : [];
  const cmd = Object.assign({ id: nextId(), action, ts: new Date().toISOString() }, extra || {});
  arr.push(cmd);
  if (arr.length > 200) arr.splice(0, arr.length - 200);
  return wp('command.json', arr) ? cmd : null;
}

function json(res, code, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(code, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'content-type',
    'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
    'Cache-Control': 'no-store'
  });
  res.end(body);
}

function readBody(req, limit = 64 * 1024) {
  return new Promise((resolve) => {
    let n = 0;
    const chunks = [];
    req.on('data', (c) => {
      n += c.length;
      if (n > limit) { req.destroy(); resolve(null); return; }
      chunks.push(c);
    });
    req.on('end', () => {
      const raw = Buffer.concat(chunks).toString('utf8').trim();
      if (!raw) return resolve({});
      try { resolve(JSON.parse(raw)); } catch (e) { resolve(null); }
    });
    req.on('error', () => resolve(null));
  });
}

const HELP = [
  '《一间屋》HTTP 桥',
  'GET  /health            在线状态（online / heartbeat / realtime）',
  'GET  /state             角色当前状态（state.json）',
  'GET  /persona           当前性格（persona.json）',
  'GET  /events?n=10       最近 n 条日记/事件',
  'POST /command           {action:"go",furn:"computer",seg:"pc_game"} / {action:"say",text:"…"}',
  'POST /bubble            {text:"…"} 头顶气泡说话',
  '说明：指令一次一动作，游戏约 1 秒执行，60 秒未消费会丢弃。'
].join('\n');

const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://' + HOST + ':' + PORT);
  const p = u.pathname.replace(/\/+$/, '') || '/';

  if (req.method === 'OPTIONS') return json(res, 204, {});

  try {
    if (req.method === 'GET' && p === '/') {
      res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8', 'Access-Control-Allow-Origin': '*' });
      return res.end(HELP);
    }
    if (req.method === 'GET' && p === '/health') {
      const st = rp('state.json', null);
      return json(res, 200, {
        ok: true,
        bridgeDir: BRIDGE,
        online: !!(st && st.online),
        heartbeat: st && st.heartbeat,
        realtime: st && st.realtime
      });
    }
    if (req.method === 'GET' && p === '/state') {
      const st = rp('state.json', null);
      return st ? json(res, 200, st) : json(res, 503, { ok: false, error: '屋子没开：还没有 state.json' });
    }
    if (req.method === 'GET' && p === '/persona') {
      return json(res, 200, rp('persona.json', {}));
    }
    if (req.method === 'GET' && p === '/events') {
      const n = Math.max(1, Math.min(100, Number(u.searchParams.get('n')) || 10));
      const ev = rp('events.json', []);
      return json(res, 200, { ok: true, n, events: Array.isArray(ev) ? ev.slice(-n) : [] });
    }
    if (req.method === 'POST' && (p === '/command' || p === '/bubble')) {
      const body = (await readBody(req)) || {};
      let cmd = null;
      if (p === '/bubble') {
        const text = String(body.text || '').slice(0, 200);
        if (!text) return json(res, 400, { ok: false, error: '缺 text' });
        cmd = pushCmd('bubble', { text });
      } else {
        const action = String(body.action || '');
        const allowed = ['go', 'say', 'stay', 'play_mode', 'time_mode'];
        if (allowed.indexOf(action) < 0) {
          return json(res, 400, { ok: false, error: 'action 只能是 ' + allowed.join(' / ') });
        }
        const extra = {};
        if (body.furn) extra.furn = String(body.furn).slice(0, 40);
        if (body.seg) extra.seg = String(body.seg).slice(0, 40);
        if (body.text) extra.text = String(body.text).slice(0, 200);
        if (body.mode) extra.mode = String(body.mode).slice(0, 20);
        cmd = pushCmd(action, extra);
      }
      return cmd ? json(res, 200, { ok: true, command: cmd }) : json(res, 500, { ok: false, error: '写 command.json 失败' });
    }
    return json(res, 404, { ok: false, error: 'no route: ' + req.method + ' ' + p });
  } catch (e) {
    return json(res, 500, { ok: false, error: String((e && e.message) || e) });
  }
});

let started = false;
function start() {
  if (started) return server;
  started = true;
  server.on('error', (e) => {
    // 端口被占（比如已经手动起了一个）不算致命，别影响游戏本体
    console.error('[一间屋 HTTP 桥] 启动失败：' + ((e && e.message) || e));
  });
  server.listen(PORT, HOST, () => {
    console.log('[一间屋 HTTP 桥] http://' + HOST + ':' + PORT + '  桥接目录 ' + BRIDGE);
  });
  return server;
}

module.exports = { start, server, PORT, HOST, BRIDGE };
if (require.main === module) start();
