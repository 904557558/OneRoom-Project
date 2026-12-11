const assert = require('node:assert/strict');
const http = require('node:http');
const { once } = require('node:events');
const { test } = require('node:test');
const { decide } = require('./yijianwu-desktop/minigames/model');

async function withModel(t, fixtures, run) {
  const bodies = [];
  const server = http.createServer(async (req, res) => {
    let text = '';
    for await (const chunk of req) text += chunk;
    bodies.push(JSON.parse(text));
    const fixture = fixtures.shift();
    res.writeHead(fixture?.status || 200, { 'content-type': 'application/json' });
    res.end(JSON.stringify(fixture?.body || {}));
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(() => { server.closeAllConnections(); server.close(); });
  const previous = [process.env.YIJIANWU_MINIGAME_BASE_URL, process.env.YIJIANWU_MINIGAME_MODEL];
  process.env.YIJIANWU_MINIGAME_BASE_URL = 'http://127.0.0.1:' + server.address().port + '/v1';
  process.env.YIJIANWU_MINIGAME_MODEL = 'test-model';
  try {
    const result = await run(new AbortController().signal);
    return { result, bodies };
  } finally {
    for (const [index, key] of ['YIJIANWU_MINIGAME_BASE_URL', 'YIJIANWU_MINIGAME_MODEL'].entries()) {
      if (previous[index] === undefined) delete process.env[key];
      else process.env[key] = previous[index];
    }
  }
}

function completion(content, finish_reason = 'stop') {
  return { body: { choices: [{ message: { content }, finish_reason }] } };
}

test('retries a truncated move using the game schema without reasoning', async t => {
  const { result, bodies } = await withModel(t, [
    completion('{"action":"plant",', 'length'),
    completion('{"action":"plant","kind":"peashooter","row":2,"col":1,"comment":"补一株"}'),
  ], signal => decide('pvz', { sun: 100 }, signal));

  assert.equal(result.action.kind, 'peashooter');
  assert.equal(bodies.length, 2);
  for (const body of bodies) {
    assert.equal(body.chat_template_kwargs.enable_thinking, false);
    assert.equal(body.response_format.type, 'json_schema');
    assert.deepEqual(body.response_format.json_schema.schema.properties.action.enum, ['plant', 'collect', 'wait']);
    assert.equal(Object.hasOwn(body, 'max_tokens'), false);
    assert.equal(Object.hasOwn(body, 'max_completion_tokens'), false);
  }
});

test('retries once for a provider that rejects structured output', async t => {
  const { result, bodies } = await withModel(t, [
    { status: 400, body: { error: { message: 'json_schema response_format unsupported' } } },
    completion('```json\n{"action":"shoot","target":"e:500,178"}\n```'),
  ], signal => decide('birds', { targets: [{ id: 'e:500,178' }] }, signal));

  assert.equal(result.action.target, 'e:500,178');
  assert.equal(bodies.length, 2);
  assert.equal(bodies[1].response_format, undefined);
  for (const body of bodies) {
    assert.equal(Object.hasOwn(body, 'max_tokens'), false);
    assert.equal(Object.hasOwn(body, 'max_completion_tokens'), false);
  }
});

test('bowling uses the conveyor packet ID and permits only launch columns', async t => {
  const { result, bodies } = await withModel(t, [
    completion('{"action":"roll","packetId":7,"row":2,"col":4}'),
    completion('{"action":"roll","packetId":7,"row":2,"col":1,"comment":"从僵尸左边滚出"}'),
  ], signal => decide('pvz', {
    mode: 'bowling', rows: [0, 1, 2, 3, 4], packets: [{ id: 7, kind: 'wallnut' }],
  }, signal));

  assert.equal(result.action.col, 1);
  assert.equal(result.action.packetId, 7);
  for (const body of bodies) {
    assert.deepEqual(body.response_format.json_schema.schema.properties.action.enum, ['roll', 'wait']);
    assert.match(body.messages[0].content, /无需阳光/);
    assert.equal(Object.hasOwn(body, 'max_tokens'), false);
  }
});
