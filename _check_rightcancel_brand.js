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
    // 1) 人物抽屉：标题栏 sticky + 关闭按钮在 brand 内
    const brand = document.querySelector('#panel .brand');
    out.brandSticky = brand ? getComputedStyle(brand).position === 'sticky' : false;
    out.brandTop = brand ? getComputedStyle(brand).top : '';
    out.closeInBrand = !!(brand && brand.querySelector('.drawer-close'));
    // 面板滚动后 brand 是否仍贴顶（相对 panel 可视区）
    const panel = document.getElementById('panel');
    panel.classList.add('on');
    panel.scrollTop = 400;
    out.brandRectTop = brand ? brand.getBoundingClientRect().top : null;
    out.panelRectTop = panel.getBoundingClientRect().top;
    panel.scrollTop = 0; panel.classList.remove('on');

    // 2) 右键取消：构造建造态 + 拆除工具，派发 contextmenu（未拖动 rmoved=false）
    out.hasBmTool = typeof window.bmTool_ === 'function';
    try {
      enterBuildCore();
      bmTool_('wallErase');
      out.toolBefore = bmTool;
      const ev = new MouseEvent('contextmenu', {bubbles:true, cancelable:true, button:2, clientX:400, clientY:300});
      window.dom.dispatchEvent(ev);
      out.toolAfter = bmTool;
      stopBuildCore();
    } catch (e) { out.buildErr = String(e && e.message || e); }

    // 3) 软装放置：pendingPlaceId 存在时右键取消
    out.hasCancel = typeof window.cancelPlace === 'function';
    return out;
  });

  const err = [];
  errs.forEach(e => err.push(e));
  if (!r.brandSticky) err.push('人物标题栏非 sticky');
  if (r.brandTop !== '0px') err.push('标题栏 top 不是 0: ' + r.brandTop);
  if (!r.closeInBrand) err.push('关闭按钮不在 brand 内（滚动会跟着跑）');
  if (Math.abs((r.brandRectTop - r.panelRectTop)) > 2) err.push('滚动后标题栏未贴顶 brand=' + r.brandRectTop + ' panel=' + r.panelRectTop);
  if (!r.hasBmTool) err.push('缺少 bmTool_');
  if (r.buildErr) err.push('建造测试异常 ' + r.buildErr);
  if (r.toolBefore !== 'wallErase') err.push('未能切到拆除工具 ' + r.toolBefore);
  if (r.toolAfter !== 'select') err.push('右键未取消工具回选择 toolAfter=' + r.toolAfter);
  if (!r.hasCancel) err.push('缺少 cancelPlace');

  await browser.close();
  if (err.length) { console.log('FAIL\n' + err.join('\n')); process.exit(1); }
  console.log('OK 右键取消工具 + 人物标题固定 通过');
})().catch(e => { console.error('FATAL', e); process.exit(1); });
