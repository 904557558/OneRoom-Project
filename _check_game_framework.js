const { chromium } = require('playwright-core');
const path = require('path');
(async () => {
  const browser = await chromium.launch({
    executablePath: 'C://Program Files (x86)//Microsoft//Edge//Application//msedge.exe',
    headless: true, args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-webgl']
  });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERROR ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text().slice(0, 200)); });
  const url = 'file:///' + path.resolve('room_full_layout.html').replace(/\\/g, '/');
  await page.goto(url, { waitUntil: 'load', timeout: 180000 });
  await page.waitForTimeout(2500);

  const r = await page.evaluate(() => {
    const out = {};
    const has = (id) => !!document.getElementById(id);
    out.dom = {
      start: has('startScreen'), help: has('helpView'), ach: has('achView'),
      wallExit: has('wallExit'), btnHelp: has('btnHelp'), btnAch: has('btnAch'),
      qual: has('setQual'), uiScale: has('setUiScale'), full: has('setFullBtn'),
      vol: has('setVol'), speedBar: has('speedBar')
    };
    const fn = (n) => typeof window[n] === 'function';
    out.fn = {
      toggleHelp: fn('toggleHelp'), switchHelpPage: fn('switchHelpPage'),
      toggleAch: fn('toggleAch'), renderAchView: fn('renderAchView'),
      enterWallpaper: fn('enterWallpaper'), exitWallpaper: fn('exitWallpaper'),
      takeScreenshot: fn('takeScreenshot'), exportSave: fn('exportSave'), importSave: fn('importSave'),
      setQuality: fn('setQuality'), setUiScale: fn('setUiScale'), toggleFullscreen: fn('toggleFullscreen'),
      startGame: fn('startGame'), initStartScreen: fn('initStartScreen'),
      setGameSpeed: fn('setGameSpeed'), sfx: fn('sfx')
    };
    out.startHidden = getComputedStyle(document.getElementById('startScreen')).display === 'none';
    // 帮助：现在统一收进设置页签
    toggleHelp(true); out.helpOn = document.getElementById('settings').classList.contains('on') && document.querySelector('.set-page[data-sp=help]').classList.contains('on');
    switchHelpPage('keys'); out.helpKeysOn = document.querySelector('.set-page[data-sp=help] .help-page[data-hp=keys]').classList.contains('on');
    toggleHelp(false); out.helpOff = !document.getElementById('settings').classList.contains('on');
    // 成就：现在统一收进设置页签
    toggleAch(true); out.achOn = document.getElementById('settings').classList.contains('on') && document.querySelector('.set-page[data-sp=ach]').classList.contains('on');
    out.achGridHtml = document.getElementById('achGrid').innerHTML.length;
    out.achCount = document.getElementById('achCount').textContent;
    toggleAch(false);
    // 壁纸开关
    enterWallpaper(); out.wallOn = document.body.classList.contains('wallpaper');
    exitWallpaper(); out.wallOff = !document.body.classList.contains('wallpaper');
    // 设置偏好
    setQuality(2); out.qualLabel = document.getElementById('setQualVal').textContent;
    setUiScale(110); out.uiLabel = document.getElementById('setUiScaleVal').textContent;
    return out;
  });

  const err = [];
  if (!r.startHidden) err.push('开始菜单在浏览器版未自动跳过');
  if (r.dom.speedBar) err.push('倍速条仍存在（应已删除）');
  if (r.dom.vol) err.push('音量滑杆仍存在（应已删除）');
  ['start','help','ach','wallExit','qual','uiScale','full'].forEach(k => { if (!r.dom[k]) err.push('缺少DOM ' + k); });
  if (r.dom.btnHelp || r.dom.btnAch) err.push('底部成就/帮助按钮仍存在（应已收进设置）');
  ['toggleHelp','switchHelpPage','toggleAch','renderAchView','enterWallpaper','exitWallpaper','takeScreenshot','exportSave','importSave','setQuality','setUiScale','toggleFullscreen','startGame','initStartScreen'].forEach(k => { if (!r.fn[k]) err.push('缺少函数 ' + k); });
  if (r.fn.setGameSpeed) err.push('setGameSpeed 仍存在（倍速应删除）');
  if (r.fn.sfx) err.push('sfx 仍存在（音效应删除）');
  if (!r.helpOn || !r.helpKeysOn || !r.helpOff) err.push('帮助弹窗开关异常 ' + JSON.stringify([r.helpOn,r.helpKeysOn,r.helpOff]));
  if (!r.achOn || r.achGridHtml < 10) err.push('成就窗口异常 grid=' + r.achGridHtml);
  if (!r.wallOn || !r.wallOff) err.push('壁纸态切换异常 ' + JSON.stringify([r.wallOn,r.wallOff]));
  if (r.qualLabel !== '高清') err.push('画质档位异常 ' + r.qualLabel);
  if (r.uiLabel !== '110%') err.push('界面缩放异常 ' + r.uiLabel);
  errs.forEach(e => err.push(e));

  await browser.close();
  if (err.length) { console.log('FAIL\n' + err.join('\n')); process.exit(1); }
  console.log('OK 框架功能全部通过');
  console.log('成就:', r.achCount, '| 画质:', r.qualLabel, '| 缩放:', r.uiLabel);
})().catch(e => { console.error('FATAL', e); process.exit(1); });
