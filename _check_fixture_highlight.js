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
  await page.waitForTimeout(2000);

  const r = await page.evaluate(() => {
    const out = {};
    out.hasHitRay = typeof window.bmHitFixtureRay === 'function';
    out.hasPrevFix = typeof window.bmPrevFixture === 'function';
    // 造一扇窗 op，构造带 fixHit 的 cell，调用预览后检查高亮网格的 y 高度
    // 地板格高亮是扁的 (scale.y=0.02, y≈0.15)；门窗高亮是立起来的 (scale.y≈oh)
    try {
      var op = {x: 0, z: 0, w: 1, d: 0.16, h: 1.6, floor: 0, win: true};
      SHELL_CFG.openings = SHELL_CFG.openings || [];
      SHELL_CFG.openings.push(op);
      bmFloor = 0;
      clearBmPreview();
      var n = bmPrevFixture({gx: 5, gz: 2, wx: 0, wz: 0, fixHit: {kind: 'op', op: op, index: SHELL_CFG.openings.length - 1}});
      out.prevCount = n;
      // 在预览池里找可见的 box，量它的 scale.y
      var tall = 0, flat = 0;
      for (var i = 0; i < _bmPool.box.length; i++) {
        var m = _bmPool.box[i];
        if (!m.visible) continue;
        if (m.scale.y > 0.5) tall++; else flat++;
      }
      out.tallBoxes = tall; out.flatBoxes = flat;
      // 删除动作确实移除这条 opening
      var before = SHELL_CFG.openings.length;
      var removed = bmEraseFixtureOne({gx: 5, gz: 2, wx: 0, wz: 0, fixHit: {kind: 'op', op: op, index: before - 1}});
      out.removed = removed; out.afterLen = SHELL_CFG.openings.length; out.beforeLen = before;
    } catch (e) { out.err = String(e && e.message || e); }
    return out;
  });

  const err = [];
  errs.forEach(e => err.push(e));
  if (!r.hasHitRay) err.push('缺少 bmHitFixtureRay');
  if (!r.hasPrevFix) err.push('缺少 bmPrevFixture');
  if (r.err) err.push('执行异常 ' + r.err);
  if (r.tallBoxes < 1) err.push('门窗高亮未立体显示 tall=' + r.tallBoxes);
  if (r.flatBoxes > 0) err.push('仍画了地板格高亮 flat=' + r.flatBoxes);
  if (r.removed !== 1 || r.afterLen !== r.beforeLen - 1) err.push('拆硬装删除异常 removed=' + r.removed + ' len=' + r.afterLen + ' before=' + r.beforeLen);

  await browser.close();
  if (err.length) { console.log('FAIL\n' + err.join('\n')); process.exit(1); }
  console.log('OK 拆硬装高亮=门窗本体 删除=命中本体 通过');
})().catch(e => { console.error('FATAL', e); process.exit(1); });
