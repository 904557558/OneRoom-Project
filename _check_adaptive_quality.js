const { chromium } = require('playwright-core');
const path=require('path'),fs=require('fs');
(async()=>{
 const exe=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(p=>fs.existsSync(p));
 const b=await chromium.launch({headless:true,executablePath:exe,args:['--no-sandbox','--enable-webgl','--use-gl=swiftshader']});
 const p=await b.newPage({viewport:{width:1440,height:900}});
 const errs=[];p.on('pageerror',e=>errs.push(String(e.message||e)));
 await p.goto('file:///'+path.resolve('room_full_layout.html').replace(/\\/g,'/'),{waitUntil:'load',timeout:180000});
 await p.waitForTimeout(500);
 // 场景1：默认画质(qual=1)，强制高DPR=2，等待自适应评估(>4s)，应降到1
 await p.evaluate(()=>{PREFS.qual=1;_autoQualityDone=false;t0=performance.now()-5000;frameCount=5;renderer.setPixelRatio(2);});
 await p.waitForTimeout(600);
 const auto=await p.evaluate(()=>({dpr:renderer.getPixelRatio(),done:_autoQualityDone}));
 // 场景2：手动高清(qual=2)，强制高DPR，不应被降级
 await p.evaluate(()=>{PREFS.qual=2;_autoQualityDone=false;t0=performance.now()-5000;frameCount=5;renderer.setPixelRatio(2);});
 await p.waitForTimeout(600);
 const manual=await p.evaluate(()=>({dpr:renderer.getPixelRatio(),done:_autoQualityDone}));
 console.log(JSON.stringify({auto,manual,errors:errs},null,2));
 await b.close();
})().catch(e=>{console.error(e);process.exit(1);});
