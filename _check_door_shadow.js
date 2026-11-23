const { chromium } = require('playwright-core');
const path=require('path'),fs=require('fs');
(async()=>{
 const exe=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(p=>fs.existsSync(p));
 const b=await chromium.launch({headless:true,executablePath:exe,args:['--no-sandbox','--enable-webgl','--use-gl=swiftshader']});
 const p=await b.newPage({viewport:{width:1440,height:900}});
 const errs=[];p.on('pageerror',e=>errs.push(String(e.message||e)));
 await p.goto('file:///'+path.resolve('room_full_layout.html').replace(/\\/g,'/'),{waitUntil:'load',timeout:180000});
 await p.waitForTimeout(800);
 // 把小人瞬移到门附近，触发开门动画，统计动画期间阴影重算
 const res=await p.evaluate(()=>new Promise(res=>{
   let dirty=0;const orig=markShadowDirty;window.markShadowDirty=function(){dirty++;orig();};
   const d=doorLeaves[0];
   spr.position.x=d.ox;spr.position.z=d.oz;  // 站到门前
   let frames=0;
   function t(){
     frames++;
     if(frames>=20){res({dirty,ang:d.ang,doorAnimating,err:0});return;}
     requestAnimationFrame(t);
   }
   requestAnimationFrame(t);
 }));
 // 动画结束后应恢复静止：再统计 20 帧
 const after=await p.evaluate(()=>new Promise(res=>{
   let dirty=0;const noop=()=>{}; // 复用已 hook 的计数需要重置：直接测 needsUpdate
   let needs=0,frames=0;
   const origR=renderer.render.bind(renderer);
   renderer.render=function(sc,cam){if(renderer.shadowMap.needsUpdate)needs++;frames++;origR(sc,cam);};
   function t(){if(frames>=20){res({needs,frames,ang:doorLeaves[0].ang});return;}requestAnimationFrame(t);}
   requestAnimationFrame(t);
 }));
 console.log(JSON.stringify({opening:res,settled:after,errors:errs},null,2));
 await b.close();
})().catch(e=>{console.error(e);process.exit(1);});
