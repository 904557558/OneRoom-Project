// 建模台只读写与游戏共用的建模配置。
const { contextBridge } = require('electron');
const fs = require('fs');
const path = require('path');
const os = require('os');

contextBridge.exposeInMainWorld('aiBridge', {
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
