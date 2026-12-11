const { app, BrowserWindow, Menu, shell, Tray, dialog, ipcMain, nativeImage, globalShortcut, screen } = require('electron');
const path = require('path');
const fs = require('fs');
const { execFile } = require('child_process');
const bridgeDir = require('./mcp/bridge-path');
const minigames = require('./minigames/window');

let win = null;
let tray = null;
let wallpaperOn = false;
let forceQuit = false;

// 退出时把桥接状态标记为离线，让接入的 AI 能区分"游戏关了"和"角色在发呆"
function markOffline() {
  try {
    const f = path.join(bridgeDir, 'state.json');
    if (!fs.existsSync(f)) return;
    const st = JSON.parse(fs.readFileSync(f, 'utf8'));
    st.online = false;
    st.heartbeat = Date.now();
    const t = f + '.tmp';
    fs.writeFileSync(t, JSON.stringify(st, null, 2), 'utf8');
    fs.renameSync(t, f);
  } catch (e) {}
}

function createWindow() {
  win = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 640,
    title: '一间屋',
    icon: path.join(__dirname, 'build', 'icon.png'),
    backgroundColor: '#141a17',
    show: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: false,
      preload: path.join(__dirname, 'preload.js'),
      additionalArguments: process.argv.includes('--watch-minigames') ? ['--yjw-watch-minigames'] : [],
      webSecurity: false,
      spellcheck: false,
      backgroundThrottling: false
    }
  });

  Menu.setApplicationMenu(null);

  win.loadFile(path.join(__dirname, 'game', 'index.html'));

  win.once('ready-to-show', () => {
    win.show();
    win.focus();
  });

  // 禁止页面内跳到外部网址，外链交给系统浏览器
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });

  // 退出确认：点关闭先问一句，避免误关；壁纸/托盘态下 behave 一致
  win.on('close', (e) => {
    if (forceQuit) return;
    e.preventDefault();
    const r = dialog.showMessageBoxSync(win, {
      type: 'question',
      buttons: ['退出游戏', '缩到右下角托盘', '取消'],
      defaultId: 0, cancelId: 2,
      title: '一间屋',
      message: '要退出吗？',
      detail: '进度已自动保存。也可以缩到右下角托盘，让小人继续过日子。'
    });
    if (r === 0) { forceQuit = true; app.quit(); }
    else if (r === 1) { win.hide(); }
  });

  win.on('closed', () => { win = null; });
}

// 右下角系统托盘：点击恢复窗口，右键菜单含壁纸模式 / 截图 / 退出
function refreshTrayMenu() {
  if (!tray) return;
  const menu = Menu.buildFromTemplate([
    { label: '显示主窗口', click: () => restoreWindow() },
    { label: wallpaperOn ? '退出壁纸模式' : '设为桌面壁纸', click: () => {
        if (wallpaperOn) setWallpaperMode(false);
        else if (win) win.webContents.executeJavaScript("if(typeof enterWallpaper==='function')enterWallpaper();");
      } },
    { label: '截图', click: () => { if (win) win.webContents.executeJavaScript("if(typeof takeScreenshot==='function')takeScreenshot();"); } },
    { type: 'separator' },
    { label: '退出', click: () => { forceQuit = true; app.quit(); } }
  ]);
  tray.setContextMenu(menu);
}
function createTray() {
  try {
    if (tray) return;
    const iconPath = path.join(__dirname, 'build', 'icon.png');
    let img = nativeImage.createFromPath(iconPath);
    if (img.isEmpty()) img = nativeImage.createEmpty();
    else img = img.resize({ width: 16, height: 16 });
    tray = new Tray(img);
    tray.setToolTip('一间屋 · 点我回到屋子');
    refreshTrayMenu();
    tray.on('click', () => restoreWindow());
  } catch (e) { console.error('[一间屋] 托盘创建失败：' + ((e && e.message) || e)); }
}

function restoreWindow() {
  if (!win) { createWindow(); return; }
  if (wallpaperOn) setWallpaperMode(false);   // 先还原 Win32 桌面嵌入状态
  wallpaperOn = false;
  win.show();
  win.focus();
  if (win.isFullScreen()) win.setFullScreen(false);
  win.setAlwaysOnTop(false);
  win.setIgnoreMouseEvents(false);
  win.setOpacity(1.0);
}

// ===== 真·桌面壁纸：把窗口嵌入 Windows 桌面层（Progman/WorkerW），
// 桌面图标和所有其他窗口都显示在游戏之上；鼠标事件穿透给桌面。
// 用 PowerShell + Win32 P/Invoke 实现，不引入任何原生依赖。
// 失败时自动退回"全屏置底"降级模式，保证功能始终可用 =====
function runPs(script, cb) {
  try {
    execFile('powershell.exe',
      ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command', script],
      { windowsHide: true, timeout: 15000 },
      (err, stdout, stderr) => cb && cb(err, stdout, stderr));
  } catch (e) { cb && cb(e); }
}

// mode: 'on' 挂到桌面底层；'off' 还原为普通顶层窗口
function wallpaperWin32(mode, cb) {
  if (process.platform !== 'win32') return cb && cb(new Error('桌面嵌入仅在 Windows 上可用'));
  if (!win) return cb && cb(new Error('no window'));
  const hbuf = win.getNativeWindowHandle();
  const hwnd = process.arch === 'x64' ? hbuf.readBigUInt64LE(0).toString() : hbuf.readUInt32LE(0).toString();
  const ps = `
$ErrorActionPreference='Stop'
try {
  Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class YjwWp {
  [DllImport("user32.dll", SetLastError=true, CharSet=CharSet.Auto)] public static extern IntPtr FindWindow(string c, string n);
  [DllImport("user32.dll", SetLastError=true, CharSet=CharSet.Auto)] public static extern IntPtr FindWindowEx(IntPtr p, IntPtr a, string c, string n);
  [DllImport("user32.dll", SetLastError=true)] public static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, string l, uint f, uint t, out IntPtr r);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr p);
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll", SetLastError=true)] public static extern IntPtr SetParent(IntPtr c, IntPtr p);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool RedrawWindow(IntPtr h, IntPtr rc, IntPtr rgn, uint flags);
  [DllImport("user32.dll", CharSet=CharSet.Auto, SetLastError=true)] public static extern bool SystemParametersInfo(uint a, uint b, System.Text.StringBuilder s, uint f);
  [DllImport("user32.dll", CharSet=CharSet.Auto, SetLastError=true)] public static extern bool SystemParametersInfo(uint a, uint b, string s, uint f);
}
"@
  $hwnd=[IntPtr][int64]'${hwnd}'
  $mode='${mode}'
  if ($mode -eq 'on') {
    $progman=[YjwWp]::FindWindow('Progman','Program Manager')
    if ($progman -eq [IntPtr]::Zero) { throw 'no progman' }
    $res=[IntPtr]::Zero
    [void][YjwWp]::SendMessageTimeout($progman,0x052C,[IntPtr]::Zero,$null,0x0002,1000,[ref]$res)
    Start-Sleep -Milliseconds 150
    $worker=[IntPtr]::Zero
    $script:found=[IntPtr]::Zero
    $cb=[YjwWp+EnumProc]{ param($h,$p)
      $dv=[YjwWp]::FindWindowEx($h,[IntPtr]::Zero,'SHELLDLL_DefView',$null)
      if ($dv -ne [IntPtr]::Zero) { $script:found=[YjwWp]::FindWindowEx([IntPtr]::Zero,$h,'WorkerW',$null) }
      return $true
    }
    [void][YjwWp]::EnumWindows($cb,[IntPtr]::Zero)
    if ($script:found -ne [IntPtr]::Zero) { $worker=$script:found }
    if ($worker -eq [IntPtr]::Zero) { $worker=$progman }
    [void][YjwWp]::SetParent($hwnd,$worker)
    # HWND_BOTTOM=1, SWP_NOSIZE|SWP_NOMOVE|SWP_NOACTIVATE=0x0001|0x0002|0x0010
    [void][YjwWp]::SetWindowPos($hwnd,[IntPtr]1,0,0,0,0,0x0013)
    Write-Output ('OK:'+$worker.ToInt64())
  } else {
    [void][YjwWp]::SetParent($hwnd,[IntPtr]::Zero)
    # 关键：0x052C 把 explorer 的壁纸绘制层迁到了 WorkerW，游戏窗口退出后
    # explorer 不会自动重绘 → 桌面变黑。读回当前壁纸路径并重设一次，强制恢复桌面背景。
    # SPI_GETDESKWALLPAPER=0x0073, SPI_SETDESKWALLPAPER=0x0014, SPIF_UPDATEINIFILE|SENDCHANGE=0x03
    $wp=[System.Text.StringBuilder]::new(512)
    $okGet=[YjwWp]::SystemParametersInfo([uint32]0x0073,[uint32]512,$wp,[uint32]0)
    if($okGet -and $wp.Length -gt 0){
      $path=$wp.ToString()
      if(Test-Path -LiteralPath $path){ [void][YjwWp]::SystemParametersInfo([uint32]0x0014,[uint32]0,$path,[uint32]0x03) }
    }
    # 兜底：强制重绘 Progman / WorkerW 桌面层（RDW_INVALIDATE|ERASE|ALLCHILDREN|UPDATENOW=0x0185）
    $progman=[YjwWp]::FindWindow('Progman','Program Manager')
    if($progman -ne [IntPtr]::Zero){ [void][YjwWp]::RedrawWindow($progman,[IntPtr]::Zero,[IntPtr]::Zero,[uint32]0x0185) }
    Write-Output 'OK:restore'
  }
} catch { Write-Output ('ERR:'+$_.Exception.Message); exit 1 }
`;
  runPs(ps, cb);
}

let savedBounds = null;   // 进入壁纸前的窗口位置，退出时还原
function setWallpaperMode(on) {
  if (!win) return;
  wallpaperOn = on;
  refreshTrayMenu();
  if (on) {
    // 先记下原窗口尺寸，退出壁纸时还原
    try { savedBounds = win.getBounds(); } catch (e) { savedBounds = null; }
    // 先退出全屏并铺满整个主屏（含任务栏区域，边缘不露），再交给 Win32 嵌入桌面层
    if (win.isFullScreen()) win.setFullScreen(false);
    const area = screen.getPrimaryDisplay().bounds;
    win.setBounds({ x: area.x - 2, y: area.y - 2, width: area.width + 4, height: area.height + 4 });
    win.show();
    wallpaperWin32('on', (err, out) => {
      const ok = !err && out && String(out).indexOf('OK:') >= 0;
      if (ok) {
        // 真壁纸：鼠标穿透给桌面，这样能点桌面图标/其他窗口
        win.setIgnoreMouseEvents(true, { forward: false });
        // 沉到桌面层后强制重绘一帧，避免 Chromium 判定遮挡而不绘制导致黑屏
        try { win.webContents.invalidate(); win.webContents.executeJavaScript("if(typeof markShadowDirty==='function')markShadowDirty();"); } catch (e) {}
        console.log('[一间屋] 真桌面壁纸已启用 ' + String(out).trim());
      } else {
        // 降级：全屏置底（仍隐藏界面，但会盖住桌面）
        console.warn('[一间屋] 桌面嵌入失败，退回全屏置底模式：' + ((err && err.message) || out || ''));
        win.setAlwaysOnTop(false);
        win.setFullScreen(true);
        win.setIgnoreMouseEvents(false);
      }
      try { win.webContents.executeJavaScript("if(typeof showToast==='function')showToast('🖼','壁纸模式'," + JSON.stringify(ok ? '已成为桌面壁纸 · Ctrl+Alt+W 或托盘退出' : '已全屏显示 · Esc 退出') + ",false);"); } catch (e) {}
    });
  } else {
    wallpaperWin32('off', () => {
      try {
        win.setIgnoreMouseEvents(false);
        if (win.isFullScreen()) win.setFullScreen(false);
        win.setAlwaysOnTop(false);
        win.setOpacity(1.0);
        if (savedBounds) { win.setBounds(savedBounds); savedBounds = null; }
        if (!win.isVisible()) win.show();
        win.focus();
      } catch (e) {}
    });
  }
}

function bindBridgeIpc() {
  ipcMain.on('yjw-wallpaper-on', () => setWallpaperMode(true));
  ipcMain.on('yjw-wallpaper-off', () => setWallpaperMode(false));
  ipcMain.on('yjw-minimize-tray', () => { if (win) { setWallpaperMode(false); win.hide(); } });
  ipcMain.on('yjw-restore-tray', () => restoreWindow());
}

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    // 再开一次程序时完整唤回窗口：壁纸态/托盘态/最小化态都走 restoreWindow，
    // 否则只 focus 一个嵌在桌面或已隐藏的窗口，看起来就像"双击没反应"。
    restoreWindow();
  });

  app.whenReady().then(() => {
    // 壁纸态窗口沉到桌面层后会被 Chromium 判定为"被遮挡窗口"而暂停渲染导致黑屏。
    // 必须在 app 就绪后加这几个开关，保证 WebGL 在桌面层照常逐帧绘制。
    try {
      app.commandLine.appendSwitch('disable-backgrounding-occluded-windows');
      app.commandLine.appendSwitch('disable-renderer-backgrounding');
      app.commandLine.appendSwitch('disable-background-timer-throttling');
    } catch (e) {}
    createWindow();
    minigames.install(() => win?.webContents);
    createTray();
    bindBridgeIpc();
    // 全局快捷键：壁纸态鼠标穿透，用 Ctrl+Alt+W 随时退出（托盘也能退）
    try {
      globalShortcut.register('Ctrl+Alt+W', () => {
        if (wallpaperOn) {
          setWallpaperMode(false);
          if (win) win.webContents.executeJavaScript("document.body.classList.remove('wallpaper');if(typeof WALL_MODE!=='undefined')WALL_MODE='normal';");
        }
      });
    } catch (e) { console.warn('[一间屋] 快捷键注册失败：' + ((e && e.message) || e)); }
    // 本地 HTTP 桥：让任何 AI（不要求 MCP 宿主）按说明书第 14 节直接接入
    try { require('./mcp/http-bridge.js').start(); } catch (e) { console.error('[一间屋] HTTP 桥未启动：' + ((e && e.message) || e)); }
  });

  app.on('before-quit', () => { try { globalShortcut.unregisterAll(); } catch (e) {} markOffline(); if (tray) tray.destroy(); });

  app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') app.quit();
  });

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
}
