// 综合检查：设置重构 / 成就帮助页签 / 拆除硬装 / Q-E视角 / 窗不可通行 / 人物抽屉清理
const { chromium } = require('playwright-core');
const path=require('path'),fs=require('fs');
(async()=>{
 const exe=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(p=>fs.existsSync(p));
 const b=await chromium.launch({headless:true,executablePath:exe,args:['--no-sandbox','--enable-webgl','--use-gl=swiftshader']});
 const p=await b.newPage({viewport:{width:1440,height:900}});
 const errs=[];p.on('pageerror',e=>errs.push(String(e.message||e)));
 await p.goto('file:///'+path.resolve('room_full_layout.html').replace(/\\/g,'/'),{waitUntil:'load',timeout:180000});
 await p.waitForTimeout(1000);
 const out={};

 // 1) 设置新结构：左侧导航5项 + 5个内容页
 out.setNav=await p.evaluate(()=>({
   navItems:document.querySelectorAll('.set-nav-item').length,
   pages:document.querySelectorAll('.set-page').length,
   hasAchGrid:!!document.getElementById('achGrid'),
   hasHelpTabs:!!document.querySelector('.set-page[data-sp=help] .help-tabs'),
   title:document.getElementById('setTitle').textContent
 }));
 // 切到成就页、帮助页
 out.tabs=await p.evaluate(()=>{
   switchSetPage('ach');const achOn=document.querySelector('.set-page[data-sp=ach]').classList.contains('on');
   switchSetPage('help');switchHelpPage('keys');
   const helpOn=document.querySelector('.set-page[data-sp=help]').classList.contains('on');
   const keysOn=document.querySelector('.set-page[data-sp=help] .help-page[data-hp=keys]').classList.contains('on');
   const title=document.getElementById('setTitle').textContent;
   toggleSettings(false);
   return {achOn,helpOn,keysOn,title};
 });
 // toggleHelp/toggleAch 跳设置
 out.jump=await p.evaluate(()=>{
   toggleHelp();const r1=document.getElementById('settings').classList.contains('on')&&document.querySelector('.set-page[data-sp=help]').classList.contains('on');
   toggleSettings(false);toggleAch();const r2=document.getElementById('settings').classList.contains('on')&&document.querySelector('.set-page[data-sp=ach]').classList.contains('on');
   toggleSettings(false);return {help:r1,ach:r2};
 });

 // 2) 人物抽屉：无关内容已移除
 out.panelClean=await p.evaluate(()=>({
   misslist:!document.getElementById('misslist'),
   achsum:!document.getElementById('achsum'),
   wanyiwan:(panel.innerHTML.indexOf('玩一玩')<0)
 }));

 // 3) 拆除硬装工具存在 + 只删门窗楼梯不删墙地板
 out.fixture=await p.evaluate(()=>{
   const btn=document.querySelector('#buildBox .btool[data-tool=fixtureErase]');
   const exists=!!btn, hint=bmToolHint('fixtureErase');
   // 造场景：一堵墙 + 一个门开口 + 一个楼梯
   bmFloor=0;SHELL_CFG.walls=[{x:0,z:0,w:4,d:0.14,h:2,k:'inner',wt:'full'}];
   SHELL_CFG.openings=[{x:0,z:0,w:0.9,d:0.14,h:2,floor:0,win:false}];
   SHELL_CFG.stairs=[{gx:6,gz:2,dir:'x'}];
   const wallsBefore=SHELL_CFG.walls.length, opsBefore=SHELL_CFG.openings.length, stairsBefore=SHELL_CFG.stairs.length;
   // 在门位置调用拆除硬装
   bmEraseFixtureOne({gx:5,gz:2,wx:0,wz:0});
   // 在楼梯位置调用
   bmEraseFixtureOne({gx:6,gz:2,wx:0.5,wz:-0.5});
   return {exists,hint:hint.slice(0,10),
     wallsKept:SHELL_CFG.walls.length===wallsBefore,
     opRemoved:SHELL_CFG.openings.length===opsBefore-1,
     stairRemoved:SHELL_CFG.stairs.length===stairsBefore-1};
 });

 // 4) 窗不可通行、门可通行（edgeOK）
 out.pass=await p.evaluate(()=>{
   // 竖直墙 x=0 (在 gx=5 与 gx=6 边界 bx=0)，沿 z 跨 z=-0.5..0.5
   SHELL_CFG.walls=[];
   SHELL_CFG.openings=[{x:0,z:0,w:0.14,d:1,h:2,floor:0,win:true}];  // 竖窗
   const winPass=edgeOK(5,2,6,2,0);  // 应为 false
   SHELL_CFG.openings=[{x:0,z:0,w:0.14,d:1,h:2,floor:0,win:false}]; // 门
   const doorPass=edgeOK(5,2,6,2,0); // 应为 true
   return {winBlocked:winPass===false, doorPass:doorPass===true};
 });

 // 5) Q/E 改为视角旋转：模拟按键，检查 az 变化且家具朝向不变
 out.qe=await p.evaluate(()=>{
   // 造一个家具并选中
   const f=FURN[0];editing=f;
   const rotBefore=f.rot, azBefore=az;
   const ev=new KeyboardEvent('keydown',{key:'e',bubbles:true});
   window.dispatchEvent(ev);
   return {azChanged:Math.abs(az-azBefore)>0.1, rotKept:f.rot===rotBefore};
 });

 console.log(JSON.stringify({out,errors:errs},null,2));
 await b.close();
})().catch(e=>{console.error('FATAL',e);process.exit(1);});
