const { app, ipcMain, shell } = require('electron');
const { randomBytes } = require('node:crypto');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');
const { decide } = require('./model');

const root = path.join(__dirname, '..');
const pluginPaths = new Set(['pvz-fish', 'angrybirds-fish']);
const contentTypes = {
  '.html': 'text/html', '.htm': 'text/html', '.js': 'text/javascript',
  '.css': 'text/css', '.json': 'application/json', '.webmanifest': 'application/manifest+json',
  '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg',
  '.wav': 'audio/wav', '.woff': 'font/woff', '.woff2': 'font/woff2',
};

function asset(name) {
  const parts = name.slice(1).split('/');
  if (parts.some(part => part === '..' || part.includes('\\') || part.includes('\0'))) return null;
  if (parts.length === 2 && parts[0] === 'minigames' &&
      ['index.html', 'watch.css', 'watch.js'].includes(parts[1])) {
    return path.join(root, ...parts);
  }
  if (parts[0] === 'plugins' && pluginPaths.has(parts[1]) &&
      (parts[2] === 'vendor' || (parts.length === 3 && parts[2] === 'bridge.js'))) {
    return path.join(root, ...parts);
  }
  return null;
}

function json(res, status, value) {
  res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' });
  res.end(JSON.stringify(value));
}

async function readBoard(req) {
  const chunks = [];
  let size = 0;
  for await (const data of req) {
    size += data.length;
    if (size > 64000) return null;
    chunks.push(data);
  }
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}

function install(parent) {
  const token = randomBytes(24).toString('hex');
  const stopping = new AbortController();
  const port = Number(process.env.YIJIANWU_MINIGAME_PORT || 0);
  let server;
  let origin;
  let starting;
  let pending = false;
  let avatar = null;

  async function handle(req, res) {
    if (req.headers.host !== new URL(origin).host) return res.writeHead(403).end();
    const name = decodeURIComponent(new URL(req.url, origin).pathname);
    if (name === '/watch-avatar' || name === '/watch-move') {
      if (req.headers.authorization !== 'Bearer ' + token) return res.writeHead(403).end();
      if (name === '/watch-avatar' && req.method === 'GET') return json(res, 200, avatar);
      if (req.method !== 'POST' || req.headers.origin !== origin) return res.writeHead(403).end();
      if (pending) return json(res, 429, { error: '上一局面正在处理' });
      pending = true;
      try {
        const body = await readBoard(req);
        if (!body) return json(res, 400, { error: '游戏局面数据过大' });
        return json(res, 200, await decide(body.game, body.board, stopping.signal));
      } catch (error) {
        return json(res, 502, { error: error.message });
      } finally {
        pending = false;
      }
    }
    const file = req.method === 'GET' && asset(name);
    if (!file) return res.writeHead(404).end();
    const data = await fs.readFile(file);
    res.writeHead(200, {
      'content-type': contentTypes[path.extname(file)] || 'application/octet-stream',
      ...(name.startsWith('/minigames/') || name.endsWith('/bridge.js') ? { 'cache-control': 'no-store' } : {}),
      'referrer-policy': 'no-referrer',
      'content-security-policy': "connect-src 'self' blob: data:; frame-src 'self'; object-src 'none'; frame-ancestors 'self'",
    });
    res.end(data);
  }

  function serve() {
    if (!starting) starting = new Promise((resolve, reject) => {
      server = http.createServer((req, res) => {
        handle(req, res).catch(() => {
          if (!res.headersSent && !res.destroyed) res.writeHead(404).end();
        });
      });
      server.once('error', reject);
      server.listen(port, '127.0.0.1', () => {
        origin = 'http://127.0.0.1:' + server.address().port;
        server.unref();
        resolve(origin);
      });
    }).catch(error => { starting = null; throw error; });
    return starting;
  }

  ipcMain.on('yjw-minigames-open', async (event, image) => {
    if (event.sender !== parent() || event.senderFrame !== event.sender.mainFrame) return;
    if (typeof image === 'string' && /^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(image) && image.length < 300000) {
      avatar = image;
    }
    try {
      const address = await serve();
      await shell.openExternal(address + '/minigames/index.html#' + token);
    } catch (error) {
      console.error('[大肥鱼游戏] ' + error.message);
    }
  });
  app.on('before-quit', () => {
    stopping.abort();
    server?.close();
  });
}

module.exports = { install };
