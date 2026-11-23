// 《一间屋》AI 文件桥接：在隔离的渲染进程与本地 bridge 目录之间安全传话
// 桥接目录与存档同根：%APPDATA%/yijianwu/bridge/
const { contextBridge, ipcRenderer } = require('electron');
const fs = require('fs');
const path = require('path');
const os = require('os');

function bridgeDir() {
  // 与 Electron userData 一致：Windows %APPDATA%/yijianwu
  const appdata = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
  return path.join(appdata, 'yijianwu', 'bridge');
}
function ensureDir() { try { fs.mkdirSync(bridgeDir(), { recursive: true }); } catch (e) {} }
function readJSON(name, fallback) {
  ensureDir();
  try {
    const p = path.join(bridgeDir(), name);
    if (!fs.existsSync(p)) return fallback;
    return JSON.parse(fs.readFileSync(p, 'utf8'));
  } catch (e) { return fallback; }
}
function writeJSON(name, obj) {
  ensureDir();
  try {
    const tmp = path.join(bridgeDir(), name + '.tmp');
    fs.writeFileSync(tmp, JSON.stringify(obj, null, 2), 'utf8');
    fs.renameSync(tmp, path.join(bridgeDir(), name));
    return true;
  } catch (e) { return false; }
}
function appendJSONLines(name, entries) {
  ensureDir();
  try {
    const p = path.join(bridgeDir(), name);
    let arr = [];
    if (fs.existsSync(p)) { try { arr = JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { arr = []; } }
    arr = arr.concat(entries);
    if (arr.length > 500) arr = arr.slice(-500);
    writeJSON(name, arr);
    return true;
  } catch (e) { return false; }
}

contextBridge.exposeInMainWorld('aiBridge', {
  // AI 写 persona.json → 游戏启动/实时读
  readPersona: () => readJSON('persona.json', null),
  // AI 往 command.json 追加指令数组，游戏按 id 顺序执行
  readCommands: (sinceId) => {
    const all = readJSON('command.json', []);
    return (Array.isArray(all) ? all : []).filter(c => (c.id || 0) > (sinceId || 0)).sort((a, b) => (a.id || 0) - (b.id || 0));
  },
  // 游戏写出当前状态/事件供 AI 读
  writeState: (obj) => writeJSON('state.json', obj),
  appendEvent: (ev) => appendJSONLines('events.json', [ev]),
  // 存档镜像：写在 %APPDATA%/yijianwu/bridge/ 的普通 JSON，避免 LocalStorage 损坏/被重建时整屋回档
  readSaveMirror: (slot) => readJSON(slot === 2 ? 'save-mirror-2.json' : 'save-mirror.json', null),
  writeSaveMirror: (obj, slot) => writeJSON(slot === 2 ? 'save-mirror-2.json' : 'save-mirror.json', obj),
  // 供说明书/调试：返回桥接目录绝对路径
  dir: () => bridgeDir(),
  // 截图：把 dataURL 存到「图片/一间屋」目录
  saveScreenshot: (dataUrl, name) => {
    try {
      const pics = path.join(os.homedir(), 'Pictures', '一间屋');
      fs.mkdirSync(pics, { recursive: true });
      const buf = Buffer.from(String(dataUrl).split(',')[1] || '', 'base64');
      fs.writeFileSync(path.join(pics, path.basename(name || 'shot.png')), buf);
      return true;
    } catch (e) { return false; }
  },
  // 壁纸三态：全屏置底 / 缩到托盘 / 恢复（主进程处理窗口）
  wallpaperOn: () => ipcRenderer.send('yjw-wallpaper-on'),
  wallpaperOff: () => ipcRenderer.send('yjw-wallpaper-off'),
  minimizeToTray: () => ipcRenderer.send('yjw-minimize-tray'),
  restoreFromTray: () => ipcRenderer.send('yjw-restore-tray'),
  // 建模台 ↔ 游戏 共享配置（%APPDATA%/yijianwu/modeling-config.json）
  readModelCfg: () => {
    try {
      const appdata = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
      const p = path.join(appdata, 'yijianwu', 'modeling-config.json');
      if (!fs.existsSync(p)) return null;
      return JSON.parse(fs.readFileSync(p, 'utf8'));
    } catch (e) { return null; }
  },
  writeModelCfg: (obj) => {
    try {
      const appdata = process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming');
      const dir = path.join(appdata, 'yijianwu');
      fs.mkdirSync(dir, { recursive: true });
      const p = path.join(dir, 'modeling-config.json');
      const tmp = p + '.tmp';
      fs.writeFileSync(tmp, JSON.stringify(obj, null, 2), 'utf8');
      fs.renameSync(tmp, p);
      return true;
    } catch (e) { return false; }
  }
});
