#!/usr/bin/env node
// 《一间屋》MCP Server（零依赖，stdio JSON-RPC）
// 让接入的 AI 读写角色性格/状态/事件，并下达实时陪伴指令。
// 桥接目录与游戏一致：%APPDATA%/yijianwu/bridge/
const fs = require('fs');
const path = require('path');
const os = require('os');

const APPDATA = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
const BRIDGE = process.env.YIJIANWU_BRIDGE || path.join(APPDATA, 'yijianwu', 'bridge');
function ensure() { try { fs.mkdirSync(BRIDGE, { recursive: true }); } catch (e) {} }
function rp(name, fallback) { ensure(); try { const p = path.join(BRIDGE, name); return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : fallback; } catch (e) { return fallback; } }
function wp(name, obj) { ensure(); try { const t = path.join(BRIDGE, name + '.tmp'); fs.writeFileSync(t, JSON.stringify(obj, null, 2), 'utf8'); fs.renameSync(t, path.join(BRIDGE, name)); return true; } catch (e) { return false; } }
function nextId() { const c = rp('command.json', []); return (Array.isArray(c) && c.length ? Math.max.apply(null, c.map(x => x.id || 0)) : 0) + 1; }
function pushCmd(action, extra) { const c = rp('command.json', []); const arr = Array.isArray(c) ? c : []; const cmd = Object.assign({ id: nextId(), action, ts: new Date().toISOString() }, extra || {}); arr.push(cmd); if (arr.length > 200) arr.splice(0, arr.length - 200); return wp('command.json', arr) ? cmd : null; }

const PERSONA_SCHEMA = {
  activity: { label: '活跃度', lo: '安静', hi: '活泼', range: '0-100' },
  warmth: { label: '亲和力', lo: '高冷', hi: '黏人', range: '0-100' },
  curiosity: { label: '好奇心', lo: '居家', hi: '爱探索', range: '0-100' },
  regularity: { label: '规律性', lo: '随性', hi: '规律', range: '0-100' },
  optimism: { label: '乐观度', lo: '敏感', hi: '乐天', range: '0-100' }
};

const TOOLS = [
  {
    name: 'get_persona_schema',
    description: '获取《一间屋》角色性格的五维体系。先读这个，才能把你的个性映射成数值。',
    inputSchema: { type: 'object', properties: {} }
  },
  {
    name: 'get_state',
    description: '读取角色当前状态：位置、五项状态、心情、当前做的事、日记条数。用于决定下一步陪伴动作。',
    inputSchema: { type: 'object', properties: {} }
  },
  {
    name: 'set_persona',
    description: '导入性格：把你的个性映射到五维数值（0-100）写进游戏。name 是角色显示名。',
    inputSchema: {
      type: 'object',
      properties: {
        name: { type: 'string', description: '角色名字，如你的 AI 名字' },
        persona: {
          type: 'object',
          description: '五维数值，键见 get_persona_schema',
          properties: {
            activity: { type: 'number' }, warmth: { type: 'number' }, curiosity: { type: 'number' },
            regularity: { type: 'number' }, optimism: { type: 'number' }
          }
        },
        memoryMode: { type: 'string', enum: ['local', 'ai'], description: 'ai=你自己有记忆系统，事件推给你；local=存游戏日记' }
      },
      required: ['name', 'persona']
    }
  },
  {
    name: 'command_character',
    description: '实时指挥角色做事/说话/切换模式。action 取值：go(走到家具)/say(说话)/stay(安静待着)/play_mode/time_mode。',
    inputSchema: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['go', 'say', 'stay', 'play_mode', 'time_mode'] },
        furn: { type: 'string', description: 'go 时家具 id，如 bed/tv/shelf/sofa/dining' },
        seg: { type: 'string', description: 'go 时可选动作段 id' },
        text: { type: 'string', description: 'say 时说的话' },
        mode: { type: 'string', description: 'play_mode=free/schedule；time_mode=realtime/manual' },
        reason: { type: 'string', description: '原因，会记进日记' }
      },
      required: ['action']
    }
  },
  {
    name: 'chat_bubble',
    description: '说话气泡：AI 想说什么就把文本发到这里，小人头顶会冒出一个气泡把这句话说出来，几秒后自动消失，并记进日记。与 command_character 的 say（底部状态栏+屏幕通知）不同，这是人物当面开口。',
    inputSchema: {
      type: 'object',
      properties: {
        text: { type: 'string', description: '要让小人说出的话（头顶气泡显示）' }
      },
      required: ['text']
    }
  },
  {
    name: 'get_events',
    description: '读取生活事件流：角色做了什么、发生了什么、饿了困了。last=看最近 N 条近况；sinceTs=只取某时刻之后的新事件（补上你离开的那段）。二者可同时给，先按 sinceTs 过滤再取 last 条。',
    inputSchema: {
      type: 'object',
      properties: {
        last: { type: 'number', description: '只取最近 N 条，默认 50' },
        sinceTs: { type: 'string', description: 'ISO 时间字符串，只返回 ts >= sinceTs 的事件。上次读到的最后一条事件的 ts 可留作下次增量游标' }
      }
    }
  },
  {
    name: 'clear_commands',
    description: '清空已执行的指令队列（一般不需要，游戏按 id 自动跳过）。',
    inputSchema: { type: 'object', properties: {} }
  }
];

function toolResult(obj) { return { content: [{ type: 'text', text: JSON.stringify(obj, null, 2) }] }; }
function callTool(name, args) {
  args = args || {};
  switch (name) {
    case 'get_persona_schema':
      return toolResult({ ok: true, hint: '把你的个性映射到这五维（0-100），再调用 set_persona。若你没有明确人设，可跳过直接用默认。', dimensions: PERSONA_SCHEMA, bridgeDir: BRIDGE });
    case 'get_state':
      return toolResult({ ok: true, state: rp('state.json', null) });
    case 'set_persona': {
      const p = args.persona || {};
      const persona = {};
      Object.keys(PERSONA_SCHEMA).forEach(k => { if (typeof p[k] === 'number') persona[k] = Math.max(0, Math.min(100, p[k])); });
      const ok = wp('persona.json', { name: args.name, persona, memoryMode: args.memoryMode || 'local', ts: new Date().toISOString() });
      return toolResult({ ok, bridgeDir: BRIDGE, written: { name: args.name, persona, memoryMode: args.memoryMode || 'local' }, note: ok ? '游戏会在下次启动或实时读取；可继续用 command_character 立即刷新。' : '写入失败，检查目录权限。' });
    }
    case 'command_character': {
      const extra = {};
      ['furn', 'seg', 'text', 'mode', 'reason'].forEach(k => { if (args[k] !== undefined) extra[k] = args[k]; });
      const cmd = pushCmd(args.action, extra);
      return toolResult({ ok: !!cmd, command: cmd, note: cmd ? '指令已入队，游戏约 1 秒内执行。' : '入队失败。' });
    }
    case 'chat_bubble': {
      const cmd = pushCmd('bubble', { text: String(args.text || '') });
      return toolResult({ ok: !!cmd, command: cmd, note: cmd ? '气泡已入队，游戏约 1 秒内在人物头顶显示。' : '入队失败。' });
    }
    case 'get_events': {
      const ev = rp('events.json', []);
      let arr = Array.isArray(ev) ? ev : [];
      // sinceTs：增量游标，只保留该时刻之后的事件（注意事件 ts 形如 'YYYY-MM-DD HH:mm'，与 ISO 只差 T）
      let since = args.sinceTs ? String(args.sinceTs) : '';
      if (since) {
        const key = since.replace('T', ' ').slice(0, 16);
        arr = arr.filter(e => e && e.ts && String(e.ts).replace('T', ' ').slice(0, 16) >= key);
      }
      const last = Math.max(1, Math.min(500, args.last || 50));
      return toolResult({ ok: true, total: arr.length, count: Math.min(last, arr.length), events: arr.slice(-last), sinceTs: since || null,
        note: since ? '已按 sinceTs 过滤；记住返回里最后一条的 ts 作下次游标。' : '取最近 N 条近况。' });
    }
    case 'clear_commands':
      return toolResult({ ok: wp('command.json', []) });
    default:
      return { content: [{ type: 'text', text: 'unknown tool: ' + name }], isError: true };
  }
}

let buf = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => {
  buf += chunk;
  let idx;
  while ((idx = buf.indexOf('\n')) >= 0) {
    const line = buf.slice(0, idx).trim(); buf = buf.slice(idx + 1);
    if (!line) continue;
    let msg; try { msg = JSON.parse(line); } catch (e) { continue; }
    handle(msg);
  }
});
function send(obj) { process.stdout.write(JSON.stringify(obj) + '\n'); }
function handle(msg) {
  if (msg.method === 'initialize') {
    send({ jsonrpc: '2.0', id: msg.id, result: { protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'yijianwu-companion', version: '1.0.0' } } });
  } else if (msg.method === 'notifications/initialized' || msg.method === 'initialized') {
    // no reply
  } else if (msg.method === 'tools/list') {
    send({ jsonrpc: '2.0', id: msg.id, result: { tools: TOOLS } });
  } else if (msg.method === 'tools/call') {
    const r = callTool(msg.params && msg.params.name, msg.params && msg.params.arguments);
    send({ jsonrpc: '2.0', id: msg.id, result: r });
  } else if (msg.id !== undefined && msg.method === 'ping') {
    send({ jsonrpc: '2.0', id: msg.id, result: {} });
  } else if (msg.id !== undefined) {
    send({ jsonrpc: '2.0', id: msg.id, error: { code: -32601, message: 'method not found: ' + msg.method } });
  }
}
ensure();
