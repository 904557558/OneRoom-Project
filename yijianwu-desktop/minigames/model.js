const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const rules = {
  pvz: '你在玩植物大战僵尸。行列从 0 开始。根据阳光、卡片冷却、草地和各路僵尸，选择一次有效操作。优先处理快进家的僵尸，注意建立阳光收入。action 是 collect（收可收集的阳光）、plant（种植）或 wait（等待）。plant 填写 kind、row、col。collect 和 wait 填 kind=""、row=-1、col=-1。',
  bowling: '你在玩植物大战僵尸 1-5 坚果保龄球。传送带上的普通坚果和爆炸坚果都无需阳光，不种植物。选 packets 里一张现有的卡，从合法行和红线左侧的第 0、1、2 列向右滚出。选择能命中逼近左端的僵尸的发射点：坚果只能向右，发射列必须在威胁左边；僵尸在右边时通常选第 2 列缩短滚动距离。普通坚果命中会弹向相邻行，爆炸坚果优先留给扎堆或即将破防的僵尸。action 为 roll 时给出 packetId、row、col；无合适目标时用 wait，三个数填 -1。JSON 行列从 0 开始，comment 提到行列时用从 1 开始的序号。',
  birds: '你在玩愤怒的小鸟。根据剩余小鸟、绿猪、支撑物、可射目标和上次出手结果，选择一次射击。x 向右，y 向下；可试着击倒多只猪下方的支撑，或瞄准孤立的猪。只能使用 targets 里的 id。输出 {"action":"shoot","target":"目标id","comment":"理由"}。',
};

const moveFields = {
  pvz: {
    action: { type: 'string', enum: ['plant', 'collect', 'wait'] },
    kind: { type: 'string' }, row: { type: 'integer' }, col: { type: 'integer' }, comment: { type: 'string' },
  },
  bowling: {
    action: { type: 'string', enum: ['roll', 'wait'] },
    packetId: { type: 'integer' }, row: { type: 'integer' }, col: { type: 'integer' }, comment: { type: 'string' },
  },
  birds: {
    action: { type: 'string', enum: ['shoot'] }, target: { type: 'string' }, comment: { type: 'string' },
  },
};

function parseMove(game, text) {
  if (typeof text !== 'string') return null;
  const output = text.replace(/<think>[\s\S]*?<\/think>/g, '').replace(/^[\s\S]*?<\/think>/, '').trim();
  const fenced = output.match(/^```(?:json)?\s*([\s\S]*?)\s*```$/i);
  try {
    const move = JSON.parse(fenced ? fenced[1] : output);
    if (!move || !moveFields[game].action.enum.includes(move.action)) return null;
    if (move.action === 'shoot' && (typeof move.target !== 'string' || !move.target)) return null;
    if (move.action === 'plant' && (typeof move.kind !== 'string' || !move.kind ||
        !Number.isInteger(move.row) || !Number.isInteger(move.col))) return null;
    if (move.action === 'roll' && (!Number.isInteger(move.packetId) ||
        !Number.isInteger(move.row) || !Number.isInteger(move.col) || move.col < 0 || move.col > 2)) return null;
    return move;
  } catch {
    return null;
  }
}

function config() {
  const data = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
  let saved = {};
  try {
    saved = JSON.parse(fs.readFileSync(path.join(data, 'yijianwu', 'ai-config.json'), 'utf8')) || {};
  } catch (err) {
    if (err.code !== 'ENOENT' && !process.env.YIJIANWU_MINIGAME_BASE_URL) {
      throw new Error('无法读取一间屋 AI 配置');
    }
  }
  const override = process.env.YIJIANWU_MINIGAME_BASE_URL;
  // The existing desktop config can include unrelated cloud accounts.
  // A custom provider is only selected explicitly through the minigame env.
  const useSaved = !override && saved.provider === 'local';
  const base = override || (useSaved && saved.baseUrl) || 'http://127.0.0.1:30000/v1';
  const url = new URL(base.endsWith('/') ? base : base + '/');
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password || url.search || url.hash) {
    throw new Error('模型地址须为 HTTP(S) API 基址');
  }
  if (!override && !['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname)) {
    throw new Error('请显式设置小游戏模型地址');
  }
  return {
    url: new URL('chat/completions', url),
    modelsUrl: new URL('models', url),
    model: process.env.YIJIANWU_MINIGAME_MODEL || (useSaved && saved.model) || 'qwen3.8-flash-next',
    apiKey: process.env.YIJIANWU_MINIGAME_API_KEY || (useSaved && saved.apiKey) || '',
    discover: !override && !process.env.YIJIANWU_MINIGAME_MODEL,
  };
}

let discovery;
async function chooseModel(settings, headers) {
  if (!settings.discover) return settings.model;
  const key = settings.modelsUrl.href + '|' + settings.model;
  if (discovery?.key === key && discovery.until > Date.now()) return discovery.model;
  let model = settings.model;
  try {
    const response = await fetch(settings.modelsUrl, { headers, redirect: 'error', signal: AbortSignal.timeout(2000) });
    if (response.ok) {
      const ids = (await response.json()).data?.map(item => item.id);
      if (ids?.length === 1 && typeof ids[0] === 'string') model = ids[0];
    }
  } catch {
    // OpenAI-compatible servers may expose completions without a models endpoint.
  }
  discovery = { key, until: Date.now() + 60000, model };
  return model;
}

async function decide(game, state, closing) {
  if (!['pvz', 'birds'].includes(game) || !state || typeof state !== 'object') {
    throw new Error('未知的游戏局面');
  }
  const mode = game === 'pvz' && state.mode === 'bowling' ? 'bowling' : game;
  const board = JSON.stringify(state);
  if (board.length > 28000) throw new Error('游戏局面数据过大');
  const settings = config();
  const headers = { 'content-type': 'application/json' };
  if (settings.apiKey) headers.authorization = 'Bearer ' + settings.apiKey;
  const model = await chooseModel(settings, headers);
  const signal = AbortSignal.any([closing, AbortSignal.timeout(25000)]);
  const fields = moveFields[mode];
  const structured = {
    chat_template_kwargs: { enable_thinking: false },
    response_format: {
      type: 'json_schema',
      json_schema: {
        name: mode + '_move',
        strict: true,
        schema: { type: 'object', properties: fields, required: Object.keys(fields), additionalProperties: false },
      },
    },
  };
  const system = '你是大肥鱼。每回合直接返回一个 JSON 对象，不要 Markdown 或思考过程。comment 用中文说明出手理由。' + rules[mode];
  let options = structured;
  for (let attempt = 0; attempt < 2; attempt++) {
    let response;
    try {
      response = await fetch(settings.url, {
        method: 'POST', headers, redirect: 'error', signal,
        body: JSON.stringify({
          model, ...options, temperature: attempt ? 0 : 0.15,
          messages: [
            { role: 'system', content: attempt ? system + '请从左花括号开始输出，确保 JSON 完整闭合。' : system },
            { role: 'user', content: board },
          ],
        }),
      });
    } catch {
      throw new Error('模型服务未响应，请检查模型是否在线');
    }
    if (!response.ok) {
      if (attempt === 0 && [400, 422].includes(response.status) &&
          /response_format|json_schema|chat_template_kwargs|enable_thinking/i.test(await response.text())) {
        options = {};
        continue;
      }
      throw new Error('模型服务返回 HTTP ' + response.status);
    }
    const data = await response.json();
    const action = parseMove(mode, data.choices?.[0]?.message?.content);
    if (action?.action === 'roll' && (!state.rows?.includes(action.row) ||
        !state.packets?.some(packet => packet.id === action.packetId))) continue;
    if (action) return { model, action };
  }
  throw new Error('模型这回合未给出有效动作，已跳过');
}

module.exports = { decide };
