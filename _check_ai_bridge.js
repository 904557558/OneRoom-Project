const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const readline = require('node:readline');
const { test } = require('node:test');

const mcpDir = path.join(__dirname, 'yijianwu-desktop', 'mcp');

async function callMcp(env, name, args = {}) {
  const child = spawn(process.execPath, [path.join(mcpDir, 'server.js')], { env, stdio: ['pipe', 'pipe', 'inherit'] });
  const exited = once(child, 'close');
  let output = '';
  child.stdout.setEncoding('utf8');
  child.stdout.on('data', chunk => { output += chunk; });
  child.stdin.end(JSON.stringify({
    jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name, arguments: args },
  }) + '\n');
  const [code] = await exited;
  assert.equal(code, 0);
  return JSON.parse(JSON.parse(output).result.content[0].text);
}

test('HTTP and MCP keep one command sequence across clearing and concurrent writes', { timeout: 15000 }, async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'oneroom-bridge-test-'));
  const bridge = path.join(root, 'custom-bridge');
  const env = { ...process.env, YIJIANWU_BRIDGE: bridge, APPDATA: path.join(root, 'unused-appdata'),
    YIJIANWU_HTTP_HOST: '127.0.0.1', YIJIANWU_HTTP_PORT: '0' };
  let http;
  try {
    await fs.mkdir(bridge);
    const queue = path.join(bridge, 'command.json');
    await fs.writeFile(queue, JSON.stringify([{ id: 42, action: 'stay' }]));
    http = spawn(process.execPath, ['-e', `
      const server = require(${JSON.stringify(path.join(mcpDir, 'http-bridge.js'))}).start();
      server.once('listening', () => console.log(server.address().port));
    `], { env, stdio: ['ignore', 'pipe', 'inherit'] });
    const lines = readline.createInterface({ input: http.stdout });
    const messages = lines[Symbol.asyncIterator]();
    await messages.next();
    const port = Number((await messages.next()).value);
    assert.ok(port > 0);
    const url = 'http://127.0.0.1:' + port;

    const health = await fetch(url + '/health').then(res => res.json());
    const schema = await callMcp(env, 'get_persona_schema');
    assert.equal(health.bridgeDir, bridge);
    assert.equal(schema.bridgeDir, bridge);

    async function postBubble() {
      const res = await fetch(url + '/bubble', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ text: 'hello' }),
      });
      assert.equal(res.status, 200);
      return res.json();
    }

    assert.equal((await callMcp(env, 'clear_commands')).ok, true);
    assert.deepEqual(JSON.parse(await fs.readFile(queue, 'utf8')), []);
    assert.equal((await postBubble()).command.id, 43);
    assert.equal((await callMcp(env, 'clear_commands')).ok, true);
    assert.equal((await callMcp(env, 'command_character', { action: 'stay' })).command.id, 44);

    const results = await Promise.all(Array.from({ length: 16 }, (_, idx) => idx % 2
      ? postBubble()
      : callMcp(env, 'chat_bubble', { text: 'hello' })));
    const ids = results.map(result => result.command.id).sort((a, b) => a - b);
    assert.deepEqual(ids, Array.from({ length: 16 }, (_, idx) => 45 + idx));
    assert.deepEqual(JSON.parse(await fs.readFile(queue, 'utf8')).map(command => command.id), [44, ...ids]);
    await assert.rejects(fs.access(env.APPDATA), { code: 'ENOENT' });
  } finally {
    if (http && http.exitCode === null && http.signalCode === null) {
      const exited = once(http, 'close');
      http.kill();
      await exited;
    }
    await fs.rm(root, { recursive: true, force: true });
  }
});
